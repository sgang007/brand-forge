from datetime import datetime, timedelta, timezone
import tempfile
import unittest

from brand_forge.domain.entities import DraftStatus
from brand_forge.infrastructure.bootstrap import Container


class ContentWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=True)
        self.container = Container(self.tmp.name)
        self.user, self.token = self.container.auth.signup("nestafar", "editor@example.com", "password123")
        now = datetime.now(timezone.utc)
        self.campaign = self.container.campaign_service.create(
            "tenant_nestafar",
            "Launch Authority",
            "Build audience before OTA launch",
            ["linkedin", "instagram"],
            now,
            now + timedelta(days=30),
        )

    def test_generate_approve_and_schedule_draft(self):
        draft, priced = self.container.content.generate_draft(
            "tenant_nestafar",
            {
                "campaign_id": self.campaign.id,
                "platform": "linkedin",
                "persona": "solo_traveller",
                "topic": "Safe solo travel in Spiti",
                "provider_cost_usd": 0.03,
            },
        )

        self.assertGreater(priced.credits_to_debit, 0)
        self.assertEqual(draft.status, DraftStatus.DRAFT)

        approved = self.container.content.approve(draft.id)
        self.assertEqual(approved.status, DraftStatus.APPROVED)

        scheduled = self.container.content.schedule(draft.id, datetime.now(timezone.utc) + timedelta(days=1))
        self.assertEqual(scheduled.status, DraftStatus.SCHEDULED)


if __name__ == "__main__":
    unittest.main()

