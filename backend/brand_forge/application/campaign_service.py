from __future__ import annotations

from datetime import datetime

from brand_forge.application.ports import CampaignRepository, TenantRepository
from brand_forge.domain.entities import Campaign, Platform, new_id
from brand_forge.domain.errors import ValidationError


class CampaignService:
    def __init__(self, campaigns: CampaignRepository, tenants: TenantRepository):
        self.campaigns = campaigns
        self.tenants = tenants

    def create(self, tenant_id: str, name: str, objective: str, platforms: list[str], start_at: datetime, end_at: datetime) -> Campaign:
        if self.tenants.get(tenant_id) is None:
            raise ValidationError("Unknown tenant.")
        if end_at <= start_at:
            raise ValidationError("Campaign end must be after start.")
        campaign = Campaign(
            id=new_id("campaign"),
            tenant_id=tenant_id,
            name=name,
            objective=objective,
            platforms=[Platform(p) for p in platforms],
            start_at=start_at,
            end_at=end_at,
        )
        self.campaigns.save(campaign)
        return campaign

    def list_for_tenant(self, tenant_id: str) -> list[Campaign]:
        return self.campaigns.list_for_tenant(tenant_id)

