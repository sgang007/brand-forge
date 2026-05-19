from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Protocol

from brand_forge.domain.entities import Campaign, ContentDraft, CreditLedgerEntry, Tenant, User


class TenantRepository(Protocol):
    def save(self, tenant: Tenant) -> None: ...
    def get(self, tenant_id: str) -> Tenant | None: ...
    def get_by_slug(self, slug: str) -> Tenant | None: ...


class UserRepository(Protocol):
    def save(self, user: User) -> None: ...
    def get_by_email(self, email: str) -> User | None: ...


class CampaignRepository(Protocol):
    def save(self, campaign: Campaign) -> None: ...
    def list_for_tenant(self, tenant_id: str) -> list[Campaign]: ...


class DraftRepository(Protocol):
    def save(self, draft: ContentDraft) -> None: ...
    def get(self, draft_id: str) -> ContentDraft | None: ...
    def list_for_tenant(self, tenant_id: str) -> list[ContentDraft]: ...


class CreditLedgerRepository(Protocol):
    def append(self, entry: CreditLedgerEntry) -> None: ...
    def list_for_tenant(self, tenant_id: str) -> list[CreditLedgerEntry]: ...


class EngineRecordRepository(Protocol):
    def upsert(self, collection: str, record_id: str, tenant_id: str, data: dict) -> None: ...
    def get(self, collection: str, record_id: str) -> dict | None: ...
    def list_for_tenant(self, collection: str, tenant_id: str) -> list[dict]: ...
    def list_all(self, collection: str) -> list[dict]: ...
    def delete(self, collection: str, record_id: str) -> None: ...


class PaymentGateway(ABC):
    @abstractmethod
    def create_topup(self, tenant_id: str, amount_minor: int, currency: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def verify_webhook(self, payload: bytes, headers: dict[str, str]) -> dict:
        raise NotImplementedError


class ContentGenerator(ABC):
    @abstractmethod
    def generate(self, tenant: Tenant, brief: dict) -> tuple[ContentDraft, float]:
        raise NotImplementedError


class Clock(Protocol):
    def now(self) -> datetime: ...
