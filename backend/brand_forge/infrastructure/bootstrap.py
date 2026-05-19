from __future__ import annotations

import os

from brand_forge.application.auth_service import AuthService
from brand_forge.application.campaign_service import CampaignService
from brand_forge.application.content_service import ContentService
from brand_forge.application.credit_service import CreditService
from brand_forge.application.engine_service import EngineService
from brand_forge.application.payment_service import PaymentService
from brand_forge.domain.spec_defaults import default_nestafar_tenant
from brand_forge.infrastructure.content_generator import SpecAlignedContentGenerator
from brand_forge.infrastructure.payments import RazorpayGateway, StripeGateway
from brand_forge.infrastructure.sqlite_repositories import (
    SQLiteCampaignRepository,
    SQLiteCreditLedgerRepository,
    SQLiteDraftRepository,
    SQLiteEngineRecordRepository,
    SQLiteStore,
    SQLiteTenantRepository,
    SQLiteUserRepository,
)


class Container:
    def __init__(self, db_path: str | None = None):
        self.store = SQLiteStore(db_path or os.environ.get("BRAND_FORGE_DB", "brand_forge.db"))
        self.tenants = SQLiteTenantRepository(self.store)
        self.users = SQLiteUserRepository(self.store)
        self.campaigns = SQLiteCampaignRepository(self.store)
        self.drafts = SQLiteDraftRepository(self.store)
        self.ledger = SQLiteCreditLedgerRepository(self.store)
        self.engine_records = SQLiteEngineRecordRepository(self.store)
        self.credits = CreditService(self.ledger)
        self.auth = AuthService(self.users, self.tenants)
        self.campaign_service = CampaignService(self.campaigns, self.tenants)
        self.content = ContentService(
            self.tenants,
            self.campaigns,
            self.drafts,
            self.credits,
            SpecAlignedContentGenerator(),
        )
        self.engines = EngineService(
            tenants=self.tenants,
            drafts=self.drafts,
            records=self.engine_records,
            content=self.content,
            campaign_service=self.campaign_service,
        )
        self.stripe = PaymentService(StripeGateway(), self.credits)
        self.razorpay = PaymentService(RazorpayGateway(), self.credits)
        self.seed()

    def seed(self) -> None:
        if self.tenants.get("tenant_nestafar") is None:
            tenant = default_nestafar_tenant()
            self.tenants.save(tenant)
            self.credits.top_up(tenant.id, 2500, "Initial development credits")
