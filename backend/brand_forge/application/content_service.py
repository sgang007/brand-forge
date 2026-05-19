from __future__ import annotations

from datetime import datetime

from brand_forge.application.credit_service import CreditService
from brand_forge.application.ports import CampaignRepository, ContentGenerator, DraftRepository, TenantRepository
from brand_forge.domain.entities import DraftStatus, ProviderUsage
from brand_forge.domain.errors import ValidationError
from brand_forge.domain.pricing import price_usage


class ContentService:
    def __init__(
        self,
        tenants: TenantRepository,
        campaigns: CampaignRepository,
        drafts: DraftRepository,
        credits: CreditService,
        generator: ContentGenerator,
    ):
        self.tenants = tenants
        self.campaigns = campaigns
        self.drafts = drafts
        self.credits = credits
        self.generator = generator

    def generate_draft(self, tenant_id: str, brief: dict):
        tenant = self.tenants.get(tenant_id)
        if tenant is None:
            raise ValidationError("Unknown tenant.")
        draft, provider_cost_usd = self.generator.generate(tenant, brief)
        priced = price_usage(
            ProviderUsage(
                provider=brief.get("provider", "mock-llm"),
                model=brief.get("model", "brand-forge-local-draft"),
                input_tokens=int(brief.get("input_tokens", 1000)),
                output_tokens=int(brief.get("output_tokens", 800)),
                provider_cost_usd=provider_cost_usd,
            ),
            tenant.llm_margin_percent,
        )
        self.credits.debit(tenant.id, priced.credits_to_debit, f"Generated draft {draft.platform}")
        self.drafts.save(draft)
        return draft, priced

    def approve(self, draft_id: str):
        draft = self.drafts.get(draft_id)
        if draft is None:
            raise ValidationError("Unknown draft.")
        draft.status = DraftStatus.APPROVED
        self.drafts.save(draft)
        return draft

    def schedule(self, draft_id: str, scheduled_at: datetime):
        draft = self.drafts.get(draft_id)
        if draft is None:
            raise ValidationError("Unknown draft.")
        if draft.status != DraftStatus.APPROVED:
            raise ValidationError("Only approved drafts can be scheduled.")
        draft.status = DraftStatus.SCHEDULED
        draft.scheduled_at = scheduled_at
        self.drafts.save(draft)
        return draft

    def list_for_tenant(self, tenant_id: str):
        return self.drafts.list_for_tenant(tenant_id)

