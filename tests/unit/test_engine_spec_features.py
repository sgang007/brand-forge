from datetime import datetime, timedelta, timezone
import tempfile
import unittest

from brand_forge.infrastructure.bootstrap import Container


class EngineSpecFeatureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=True)
        self.container = Container(self.tmp.name)
        self.container.auth.signup("nestafar", "engine@example.com", "password123")
        now = datetime.now(timezone.utc)
        self.campaign = self.container.campaign_service.create(
            "tenant_nestafar",
            "Engine Spec Campaign",
            "Validate all engine modules",
            ["linkedin", "instagram"],
            now,
            now + timedelta(days=45),
        )

    def test_signal_to_topic_to_idea_pipeline(self):
        self.container.engines.ingest_signal(
            "tenant_nestafar",
            {
                "source": "reddit:r/solotravel",
                "content_text": "Spiti road update looks safer this week and solo travel demand is rising.",
                "author": "traveler_a",
                "url": "https://reddit.local/a",
                "raw_engagement_counts": {"likes": 70, "shares": 12, "comments": 15, "views": 600},
                "media_urls": [],
            },
        )
        self.container.engines.ingest_signal(
            "tenant_nestafar",
            {
                "source": "linkedin:travel_creator",
                "content_text": "Workation in Manali is peaking again with stronger WiFi options and safer routes.",
                "author": "traveler_b",
                "url": "https://linkedin.local/b",
                "raw_engagement_counts": {"likes": 45, "shares": 8, "comments": 7, "views": 420},
                "media_urls": [],
            },
        )

        topics = self.container.engines.get_trending_topics("tenant_nestafar", min_score=20)
        self.assertGreaterEqual(len(topics), 1)
        self.assertIn("white_space_score", topics[0])

        ideas = self.container.engines.generate_content_ideas(
            tenant_id="tenant_nestafar",
            topic=topics[0]["topic"],
            persona="solo_traveller",
            platform="linkedin",
            count=3,
        )
        self.assertEqual(len(ideas), 3)
        self.assertIn("visual_brief", ideas[0])

    def test_publishing_and_engagement_cycle(self):
        scheduled = self.container.engines.schedule_post(
            tenant_id="tenant_nestafar",
            campaign_id=self.campaign.id,
            platform="linkedin",
            copy="Safety-first Spiti spotlight with real route and weather context.",
            hashtags=["#Nestafar", "#SpitiValley"],
            when_iso=(datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
            media_asset_ids=[],
        )
        publish = self.container.engines.publish_now("tenant_nestafar", scheduled["post_id"])
        self.assertIn("platform_post_id", publish)

        analytics = self.container.engines.get_page_analytics("tenant_nestafar", ["linkedin"], 30)
        self.assertGreater(analytics["linkedin"]["impressions"], 0)

        repurpose = self.container.engines.run_repurposing_scan("tenant_nestafar", 90)
        self.assertGreaterEqual(len(repurpose), 1)


if __name__ == "__main__":
    unittest.main()

