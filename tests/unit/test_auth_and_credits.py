import tempfile
import unittest

from brand_forge.domain.errors import AuthenticationError, InsufficientCreditsError
from brand_forge.infrastructure.bootstrap import Container


class AuthAndCreditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=True)
        self.container = Container(self.tmp.name)

    def test_signup_login_and_verify_token(self):
        user, token = self.container.auth.signup("nestafar", "founder@example.com", "password123")
        self.assertEqual(user.tenant_id, "tenant_nestafar")

        _, login_token = self.container.auth.login("founder@example.com", "password123")
        payload = self.container.auth.verify_token(login_token)

        self.assertEqual(payload["email"], "founder@example.com")
        self.assertTrue(token)

    def test_invalid_login_fails(self):
        self.container.auth.signup("nestafar", "founder@example.com", "password123")

        with self.assertRaises(AuthenticationError):
            self.container.auth.login("founder@example.com", "wrongpass123")

    def test_credit_debit_requires_balance(self):
        tenant_id = "tenant_nestafar"
        before = self.container.credits.balance(tenant_id)
        self.container.credits.debit(tenant_id, 10, "test")
        self.assertEqual(self.container.credits.balance(tenant_id), before - 10)

        with self.assertRaises(InsufficientCreditsError):
            self.container.credits.debit(tenant_id, 999999, "too much")


if __name__ == "__main__":
    unittest.main()

