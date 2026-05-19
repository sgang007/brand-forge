from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:16]}"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Platform(StrEnum):
    LINKEDIN = "linkedin"
    INSTAGRAM = "instagram"
    X = "x"
    FACEBOOK = "facebook"
    REDDIT = "reddit"


class DraftStatus(StrEnum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"


class LedgerEntryType(StrEnum):
    CREDIT_TOPUP = "credit_topup"
    CREDIT_DEBIT = "credit_debit"
    CREDIT_REFUND = "credit_refund"


@dataclass(frozen=True)
class Persona:
    key: str
    name: str
    description: str
    preferred_platforms: tuple[Platform, ...]
    conversion_triggers: tuple[str, ...]


@dataclass
class Tenant:
    id: str
    name: str
    slug: str
    brand_voice: dict[str, Any]
    personas: list[Persona]
    llm_margin_percent: float = 35.0
    auto_approve_rules: dict[str, bool] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class User:
    id: str
    tenant_id: str
    email: str
    password_hash: str
    role: str = "owner"
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class Campaign:
    id: str
    tenant_id: str
    name: str
    objective: str
    platforms: list[Platform]
    start_at: datetime
    end_at: datetime
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class VisualBrief:
    subject: str
    style: str
    mood: str
    colour_palette: str
    text_overlay: str | None = None
    brand_safe_notes: str | None = None


@dataclass
class VideoBrief:
    type: str
    duration_seconds: int
    hook_frame: str
    reveal_frame: str
    end_card: str


@dataclass
class ContentDraft:
    id: str
    tenant_id: str
    campaign_id: str
    platform: Platform
    target_persona: str
    body_copy: str
    hashtags: list[str]
    cta_text: str
    cta_url: str | None
    visual_brief: VisualBrief
    video_brief: VideoBrief | None
    status: DraftStatus = DraftStatus.DRAFT
    scheduled_at: datetime | None = None
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class CreditLedgerEntry:
    id: str
    tenant_id: str
    entry_type: LedgerEntryType
    credits: int
    description: str
    provider_reference: str | None = None
    created_at: datetime = field(default_factory=utc_now)


@dataclass(frozen=True)
class ProviderUsage:
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    media_units: int = 0
    provider_cost_usd: float = 0.0


@dataclass(frozen=True)
class PricedUsage:
    usage: ProviderUsage
    margin_percent: float
    billable_usd: float
    credits_to_debit: int

