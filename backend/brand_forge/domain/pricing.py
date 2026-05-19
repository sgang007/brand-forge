from __future__ import annotations

from math import ceil

from brand_forge.domain.entities import PricedUsage, ProviderUsage
from brand_forge.domain.errors import ValidationError


USD_PER_CREDIT = 0.01


def price_usage(usage: ProviderUsage, margin_percent: float) -> PricedUsage:
    if usage.provider_cost_usd < 0:
        raise ValidationError("Provider cost cannot be negative.")
    if margin_percent < 0:
        raise ValidationError("Margin percent cannot be negative.")

    billable_usd = usage.provider_cost_usd * (1 + margin_percent / 100)
    credits_to_debit = max(1, ceil(billable_usd / USD_PER_CREDIT)) if billable_usd > 0 else 0
    return PricedUsage(
        usage=usage,
        margin_percent=margin_percent,
        billable_usd=round(billable_usd, 6),
        credits_to_debit=credits_to_debit,
    )


def credits_from_minor_units(amount_minor: int, currency: str) -> int:
    if amount_minor <= 0:
        raise ValidationError("Top-up amount must be positive.")

    normalized = currency.lower()
    if normalized == "usd":
        return amount_minor
    if normalized == "inr":
        # Temporary local policy: 1 credit = INR 1 for Razorpay top-ups.
        return amount_minor // 100
    raise ValidationError(f"Unsupported credit currency: {currency}")

