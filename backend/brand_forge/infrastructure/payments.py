from __future__ import annotations

import hashlib
import hmac
import json
import os

from brand_forge.application.ports import PaymentGateway
from brand_forge.domain.errors import PaymentVerificationError, ValidationError


class StripeGateway(PaymentGateway):
    provider = "stripe"

    def __init__(self, webhook_secret: str | None = None):
        self.webhook_secret = (webhook_secret or os.environ.get("STRIPE_WEBHOOK_SECRET") or "stripe_dev_secret").encode()

    def create_topup(self, tenant_id: str, amount_minor: int, currency: str) -> dict:
        if amount_minor <= 0:
            raise ValidationError("Amount must be positive.")
        return {
            "provider": self.provider,
            "mode": "checkout",
            "tenant_id": tenant_id,
            "amount_minor": amount_minor,
            "currency": currency.lower(),
            "checkout_url": f"https://checkout.stripe.com/pay/mock_{tenant_id}_{amount_minor}",
        }

    def verify_webhook(self, payload: bytes, headers: dict[str, str]) -> dict:
        signature = headers.get("stripe-signature", "")
        expected = hmac.new(self.webhook_secret, payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise PaymentVerificationError("Invalid Stripe webhook signature.")
        data = json.loads(payload)
        return {
            "type": data["type"],
            "provider": self.provider,
            "tenant_id": data["tenant_id"],
            "amount_minor": data["amount_minor"],
            "currency": data["currency"],
            "reference": data.get("reference", data.get("id", "stripe_mock")),
        }


class RazorpayGateway(PaymentGateway):
    provider = "razorpay"

    def __init__(self, webhook_secret: str | None = None):
        self.webhook_secret = (webhook_secret or os.environ.get("RAZORPAY_WEBHOOK_SECRET") or "razorpay_dev_secret").encode()

    def create_topup(self, tenant_id: str, amount_minor: int, currency: str) -> dict:
        if currency.lower() != "inr":
            raise ValidationError("Razorpay top-ups must be INR.")
        if amount_minor <= 0:
            raise ValidationError("Amount must be positive.")
        return {
            "provider": self.provider,
            "mode": "order",
            "tenant_id": tenant_id,
            "amount_minor": amount_minor,
            "currency": "inr",
            "order_id": f"order_mock_{tenant_id}_{amount_minor}",
        }

    def verify_webhook(self, payload: bytes, headers: dict[str, str]) -> dict:
        signature = headers.get("x-razorpay-signature", "")
        expected = hmac.new(self.webhook_secret, payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise PaymentVerificationError("Invalid Razorpay webhook signature.")
        data = json.loads(payload)
        return {
            "type": data["type"],
            "provider": self.provider,
            "tenant_id": data["tenant_id"],
            "amount_minor": data["amount_minor"],
            "currency": data["currency"],
            "reference": data.get("reference", data.get("id", "razorpay_mock")),
        }

