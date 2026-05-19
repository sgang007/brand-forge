import json
import os
import tempfile
import threading
import time
import unittest
from http.client import HTTPConnection


class HttpApiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.NamedTemporaryFile(delete=True)
        os.environ["BRAND_FORGE_DB"] = cls.tmp.name
        os.environ["PORT"] = "8099"
        from brand_forge.interfaces.http.server import Handler
        from http.server import ThreadingHTTPServer

        cls.server = ThreadingHTTPServer(("127.0.0.1", 8099), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def request(self, method, path, payload=None, token=None):
        conn = HTTPConnection("127.0.0.1", 8099, timeout=5)
        headers = {"content-type": "application/json"}
        if token:
            headers["authorization"] = f"Bearer {token}"
        body = json.dumps(payload or {})
        conn.request(method, path, body=body if method != "GET" else None, headers=headers)
        response = conn.getresponse()
        data = json.loads(response.read())
        return response.status, data

    def test_health_signup_campaign_and_draft(self):
        status, health = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(health["ok"])

        status, signup = self.request(
            "POST",
            "/api/auth/signup",
            {"tenant_slug": "nestafar", "email": "api@example.com", "password": "password123"},
        )
        self.assertEqual(status, 201)
        token = signup["token"]

        now = "2026-05-18T00:00:00+00:00"
        end = "2026-06-18T00:00:00+00:00"
        status, campaign = self.request(
            "POST",
            "/api/campaigns",
            {
                "name": "Smoke Campaign",
                "objective": "Validate API",
                "platforms": ["linkedin"],
                "start_at": now,
                "end_at": end,
            },
            token,
        )
        self.assertEqual(status, 201)

        status, draft_response = self.request(
            "POST",
            "/api/drafts/generate",
            {
                "campaign_id": campaign["id"],
                "platform": "linkedin",
                "persona": "solo_traveller",
                "topic": "Spiti smoke test",
                "provider_cost_usd": 0.03,
            },
            token,
        )
        self.assertEqual(status, 201)
        self.assertEqual(draft_response["draft"]["platform"], "linkedin")

        status, ingested = self.request(
            "POST",
            "/api/signals/ingest",
            {
                "source": "reddit:r/solotravel",
                "content_text": "Spiti roads are safer this month and demand is rising.",
                "author": "smoke",
                "url": "https://smoke.local/signal",
                "raw_engagement_counts": {"likes": 15, "shares": 4, "comments": 3, "views": 120},
                "media_urls": [],
            },
            token,
        )
        self.assertEqual(status, 201)
        self.assertIn("topics_updated", ingested)

        status, topics = self.request("GET", "/api/topics/trending?min_score=0", token=token)
        self.assertEqual(status, 200)
        self.assertIn("topics", topics)

        status, ideas = self.request(
            "POST",
            "/api/ideas/generate",
            {"topic": "spiti travel demand", "persona": "solo_traveller", "platform": "linkedin", "count": 2},
            token,
        )
        self.assertEqual(status, 201)
        self.assertEqual(len(ideas["ideas"]), 2)

        status, scheduled = self.request(
            "POST",
            "/api/calendar/schedule",
            {
                "campaign_id": campaign["id"],
                "platform": "linkedin",
                "copy": "Safety-first spotlight for Spiti.",
                "hashtags": ["#Nestafar"],
                "datetime": "2026-05-18T10:00:00+00:00",
                "media_asset_ids": [],
            },
            token,
        )
        self.assertEqual(status, 201)

        status, published = self.request("POST", "/api/calendar/publish", {"post_id": scheduled["post_id"]}, token)
        self.assertEqual(status, 200)
        self.assertIn("platform_post_id", published)

        status, analytics = self.request("GET", "/api/analytics/page?platforms=linkedin&days=30", token=token)
        self.assertEqual(status, 200)
        self.assertIn("linkedin", analytics)


if __name__ == "__main__":
    unittest.main()
