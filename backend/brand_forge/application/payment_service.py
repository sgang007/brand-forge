from __future__ import annotations

from brand_forge.application.credit_service import CreditService
from brand_forge.application.ports import PaymentGateway
from brand_forge.domain.pricing import credits_from_minor_units


class PaymentService:
    def __init__(self, gateway: PaymentGateway, credits: CreditService):
        self.gateway = gateway
        self.credits = credits

    def create_topup(self, tenant_id: str, amount_minor: int, currency: str) -> dict:
        return self.gateway.create_topup(tenant_id, amount_minor, currency)

    def handle_webhook(self, payload: bytes, headers: dict[str, str]) -> dict:
        event = self.gateway.verify_webhook(payload, headers)
        if event.get("type") != "credit_topup.succeeded":
            return {"handled": False}
        credits = credits_from_minor_units(int(event["amount_minor"]), event["currency"])
        self.credits.top_up(
            tenant_id=event["tenant_id"],
            credits=credits,
            description=f"{event['provider']} top-up",
            provider_reference=event["reference"],
        )
        return {"handled": True, "credits": credits}

