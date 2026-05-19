import unittest

from brand_forge.domain.entities import ProviderUsage
from brand_forge.domain.pricing import credits_from_minor_units, price_usage


class PricingTests(unittest.TestCase):
    def test_price_usage_adds_margin_and_rounds_to_credits(self):
        priced = price_usage(ProviderUsage(provider="anthropic", model="sonnet", provider_cost_usd=0.03), 35)

        self.assertEqual(priced.billable_usd, 0.0405)
        self.assertEqual(priced.credits_to_debit, 5)

    def test_credit_topup_policy_supports_usd_and_inr(self):
        self.assertEqual(credits_from_minor_units(2500, "usd"), 2500)
        self.assertEqual(credits_from_minor_units(250000, "inr"), 2500)


if __name__ == "__main__":
    unittest.main()

