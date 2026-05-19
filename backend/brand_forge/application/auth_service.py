from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta, timezone

from brand_forge.application.ports import TenantRepository, UserRepository
from brand_forge.domain.entities import User, new_id
from brand_forge.domain.errors import AuthenticationError, ValidationError


class AuthService:
    def __init__(self, users: UserRepository, tenants: TenantRepository, secret: str | None = None):
        self.users = users
        self.tenants = tenants
        self.secret = (secret or os.environ.get("BRAND_FORGE_SECRET") or "dev-secret-change-me").encode()

    def signup(self, tenant_slug: str, email: str, password: str) -> tuple[User, str]:
        tenant = self.tenants.get_by_slug(tenant_slug)
        if tenant is None:
            raise ValidationError("Unknown tenant.")
        if self.users.get_by_email(email):
            raise ValidationError("Email already registered.")
        user = User(
            id=new_id("user"),
            tenant_id=tenant.id,
            email=email.lower().strip(),
            password_hash=self._hash_password(password),
        )
        self.users.save(user)
        return user, self.issue_token(user)

    def login(self, email: str, password: str) -> tuple[User, str]:
        user = self.users.get_by_email(email.lower().strip())
        if user is None or not hmac.compare_digest(user.password_hash, self._hash_password(password)):
            raise AuthenticationError("Invalid credentials.")
        return user, self.issue_token(user)

    def issue_token(self, user: User) -> str:
        payload = {
            "sub": user.id,
            "tenant_id": user.tenant_id,
            "email": user.email,
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=12)).timestamp()),
        }
        body = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
        sig = hmac.new(self.secret, body.encode(), hashlib.sha256).digest()
        signature = base64.urlsafe_b64encode(sig).decode().rstrip("=")
        return f"{body}.{signature}"

    def verify_token(self, token: str) -> dict:
        try:
            body, signature = token.split(".", 1)
        except ValueError as exc:
            raise AuthenticationError("Malformed token.") from exc
        expected = base64.urlsafe_b64encode(hmac.new(self.secret, body.encode(), hashlib.sha256).digest()).decode().rstrip("=")
        if not hmac.compare_digest(signature, expected):
            raise AuthenticationError("Invalid token signature.")
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if payload["exp"] < int(datetime.now(timezone.utc).timestamp()):
            raise AuthenticationError("Token expired.")
        return payload

    def _hash_password(self, password: str) -> str:
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters.")
        return hashlib.pbkdf2_hmac("sha256", password.encode(), self.secret, 120_000).hex()

