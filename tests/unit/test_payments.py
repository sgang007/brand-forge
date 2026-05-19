import hashlib
import hmac
import json
import tempfile
import unittest

from brand_forge.domain.errors import PaymentVerificationError
from brand_forge.infrastructure.bootstrap import Container


class PaymentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=True)
        self.container = Container(self.tmp.name)

    def test_stripe_signed_webhook_tops_up_credits(self):
        payload = json.dumps(
            {
                "type": "credit_topup.succeeded",
                "tenant_id": "tenant_nestafar",
                "amount_minor": 2500,
                "currency": "usd",
                "reference": "evt_test",
            }
        ).encode()
        signature = hmac.new(b"stripe_dev_secret", payload, hashlib.sha256).hexdigest()
        before = self.container.credits.balance("tenant_nestafar")

        result = self.container.stripe.handle_webhook(payload, {"stripe-signature": signature})

        self.assertTrue(result["handled"])
        self.assertEqual(result["credits"], 2500)
        self.assertEqual(self.container.credits.balance("tenant_nestafar"), before + 2500)

    def test_razorpay_rejects_bad_signature(self):
        payload = b'{"type":"credit_topup.succeeded"}'

        with self.assertRaises(PaymentVerificationError):
            self.container.razorpay.handle_webhook(payload, {"x-razorpay-signature": "bad"})


if __name__ == "__main__":
    unittest.main()

