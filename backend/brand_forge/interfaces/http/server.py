from __future__ import annotations

import json
import os
from datetime import datetime
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from brand_forge.domain.errors import AuthenticationError, BrandForgeError
from brand_forge.infrastructure.bootstrap import Container
from brand_forge.infrastructure.serialization import to_jsonable


ROOT = Path(__file__).resolve().parents[4]
FRONTEND = ROOT / "frontend" / "public"
container = Container(os.environ.get("BRAND_FORGE_DB", str(ROOT / "brand_forge.db")))


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        parsed = urlparse(path)
        route = parsed.path
        if route.startswith("/api/"):
            return str(FRONTEND / "index.html")
        if route == "/":
            route = "/index.html"
        return str(FRONTEND / route.lstrip("/"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self.handle_api("GET", parsed.path, None, parse_qs(parsed.query))
            return
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("content-length", "0"))
        body = self.rfile.read(length) if length else b"{}"
        self.handle_api("POST", parsed.path, body, parse_qs(parsed.query))

    def handle_api(self, method: str, path: str, body: bytes | None, query: dict) -> None:
        try:
            payload = json.loads(body or b"{}")
            if isinstance(payload, dict):
                payload = {k: v for k, v in payload.items() if v is not None}
            if method == "GET" and path == "/api/health":
                self.respond({"ok": True, "service": "brand-forge"})
            elif method == "POST" and path == "/api/auth/signup":
                user, token = container.auth.signup(payload["tenant_slug"], payload["email"], payload["password"])
                self.respond({"user": to_jsonable(user), "token": token}, HTTPStatus.CREATED)
            elif method == "POST" and path == "/api/auth/login":
                user, token = container.auth.login(payload["email"], payload["password"])
                self.respond({"user": to_jsonable(user), "token": token})
            elif method == "GET" and path == "/api/me":
                auth = self.current_auth()
                tenant = container.tenants.get(auth["tenant_id"])
                self.respond({"auth": auth, "tenant": to_jsonable(tenant), "credits": container.credits.balance(auth["tenant_id"])})
            elif method == "POST" and path == "/api/campaigns":
                auth = self.current_auth()
                campaign = container.campaign_service.create(
                    tenant_id=auth["tenant_id"],
                    name=payload["name"],
                    objective=payload["objective"],
                    platforms=payload["platforms"],
                    start_at=datetime.fromisoformat(payload["start_at"]),
                    end_at=datetime.fromisoformat(payload["end_at"]),
                )
                self.respond(to_jsonable(campaign), HTTPStatus.CREATED)
            elif method == "GET" and path == "/api/campaigns":
                auth = self.current_auth()
                self.respond(to_jsonable(container.campaign_service.list_for_tenant(auth["tenant_id"])))
            elif method == "POST" and path == "/api/drafts/generate":
                auth = self.current_auth()
                payload["tenant_id"] = auth["tenant_id"]
                draft, priced = container.content.generate_draft(auth["tenant_id"], payload)
                self.respond({"draft": to_jsonable(draft), "priced_usage": to_jsonable(priced)}, HTTPStatus.CREATED)
            elif method == "GET" and path == "/api/drafts":
                auth = self.current_auth()
                self.respond(to_jsonable(container.content.list_for_tenant(auth["tenant_id"])))
            elif method == "POST" and path.startswith("/api/drafts/") and path.endswith("/approve"):
                draft_id = path.split("/")[3]
                self.respond(to_jsonable(container.content.approve(draft_id)))
            elif method == "POST" and path.startswith("/api/drafts/") and path.endswith("/schedule"):
                draft_id = path.split("/")[3]
                scheduled_at = datetime.fromisoformat(payload["scheduled_at"])
                self.respond(to_jsonable(container.content.schedule(draft_id, scheduled_at)))
            elif method == "POST" and path == "/api/signals/ingest":
                auth = self.current_auth()
                self.respond(container.engines.ingest_signal(auth["tenant_id"], payload), HTTPStatus.CREATED)
            elif method == "GET" and path == "/api/topics/trending":
                auth = self.current_auth()
                min_score = float((query.get("min_score") or ["0"])[0])
                persona = (query.get("persona") or [None])[0]
                self.respond({"topics": container.engines.get_trending_topics(auth["tenant_id"], min_score, persona)})
            elif method == "POST" and path == "/api/ideas/generate":
                auth = self.current_auth()
                ideas = container.engines.generate_content_ideas(
                    tenant_id=auth["tenant_id"],
                    topic=payload["topic"],
                    persona=payload["persona"],
                    platform=payload["platform"],
                    count=int(payload.get("count", 3)),
                )
                self.respond({"ideas": ideas}, HTTPStatus.CREATED)
            elif method == "POST" and path == "/api/posts/generate":
                auth = self.current_auth()
                self.respond(
                    container.engines.generate_post_draft(
                        tenant_id=auth["tenant_id"],
                        campaign_id=payload["campaign_id"],
                        brief=payload.get("brief", {}),
                        platform=payload["platform"],
                        include_visual=bool(payload.get("include_visual", True)),
                    ),
                    HTTPStatus.CREATED,
                )
            elif method == "POST" and path == "/api/media/image":
                auth = self.current_auth()
                self.respond(
                    container.engines.generate_image(
                        tenant_id=auth["tenant_id"],
                        visual_brief=payload["visual_brief"],
                        platform=payload["platform"],
                        style=payload.get("style", "photorealistic"),
                    ),
                    HTTPStatus.CREATED,
                )
            elif method == "POST" and path == "/api/media/video":
                auth = self.current_auth()
                self.respond(
                    container.engines.generate_video(
                        tenant_id=auth["tenant_id"],
                        video_brief=payload["video_brief"],
                        platform=payload["platform"],
                    ),
                    HTTPStatus.CREATED,
                )
            elif method == "POST" and path == "/api/calendar/schedule":
                auth = self.current_auth()
                self.respond(
                    container.engines.schedule_post(
                        tenant_id=auth["tenant_id"],
                        campaign_id=payload["campaign_id"],
                        platform=payload["platform"],
                        copy=payload["copy"],
                        hashtags=payload.get("hashtags", []),
                        when_iso=payload["datetime"],
                        media_asset_ids=payload.get("media_asset_ids", []),
                    ),
                    HTTPStatus.CREATED,
                )
            elif method == "POST" and path == "/api/calendar/publish":
                auth = self.current_auth()
                self.respond(container.engines.publish_now(auth["tenant_id"], payload["post_id"]))
            elif method == "GET" and path == "/api/calendar":
                auth = self.current_auth()
                self.respond(
                    {
                        "posts": container.engines.list_content_calendar(
                            tenant_id=auth["tenant_id"],
                            from_date=(query.get("from_date") or [None])[0],
                            to_date=(query.get("to_date") or [None])[0],
                            status=(query.get("status") or [None])[0],
                        )
                    }
                )
            elif method == "POST" and path == "/api/calendar/cancel":
                auth = self.current_auth()
                self.respond(container.engines.cancel_post(auth["tenant_id"], payload["post_id"]))
            elif method == "GET" and path == "/api/analytics/page":
                auth = self.current_auth()
                platforms = (query.get("platforms") or ["linkedin,instagram"])[0].split(",")
                days = int((query.get("days") or ["30"])[0])
                self.respond(container.engines.get_page_analytics(auth["tenant_id"], platforms, days))
            elif method == "GET" and path == "/api/performance/trending":
                auth = self.current_auth()
                self.respond(
                    container.engines.get_trending_performance(
                        auth["tenant_id"],
                        (query.get("content_type") or [None])[0],
                        (query.get("persona") or [None])[0],
                    )
                )
            elif method == "POST" and path == "/api/engagement/reply-suggestion":
                auth = self.current_auth()
                self.respond(
                    container.engines.generate_reply_suggestion(
                        tenant_id=auth["tenant_id"],
                        platform=payload["platform"],
                        context_post_text=payload["context_post_text"],
                    ),
                    HTTPStatus.CREATED,
                )
            elif method == "POST" and path == "/api/repurposing/scan":
                auth = self.current_auth()
                self.respond(
                    {
                        "repurposing_candidates": container.engines.run_repurposing_scan(
                            auth["tenant_id"],
                            int(payload.get("lookback_days", 90)),
                        )
                    }
                )
            elif method == "POST" and path == "/api/brand-context/update":
                auth = self.current_auth()
                self.respond(
                    container.engines.update_brand_context(
                        auth["tenant_id"],
                        payload.get("voice_updates"),
                        payload.get("style_updates"),
                        payload.get("persona_updates"),
                    )
                )
            elif method == "POST" and path == "/api/ads/create":
                auth = self.current_auth()
                self.respond(
                    container.engines.create_ad_campaign(
                        tenant_id=auth["tenant_id"],
                        objective=payload["objective"],
                        budget_inr=int(payload["budget_inr"]),
                        audience_spec=payload.get("audience_spec", {}),
                        creative_id=payload["creative_id"],
                    ),
                    HTTPStatus.CREATED,
                )
            elif method == "GET" and path == "/api/agent/status":
                self.respond(container.engines.get_agent_status())
            elif method == "POST" and path.startswith("/api/mcp/"):
                auth = self.current_auth()
                tool_name = path.removeprefix("/api/mcp/")
                if "tenant_id" not in payload:
                    payload["tenant_id"] = auth["tenant_id"]
                self.respond(container.engines.mcp_dispatch(tool_name, payload))
            elif method == "POST" and path == "/api/payments/stripe/topups":
                auth = self.current_auth()
                self.respond(container.stripe.create_topup(auth["tenant_id"], int(payload["amount_minor"]), payload["currency"]))
            elif method == "POST" and path == "/api/payments/razorpay/topups":
                auth = self.current_auth()
                self.respond(container.razorpay.create_topup(auth["tenant_id"], int(payload["amount_minor"]), payload["currency"]))
            elif method == "POST" and path == "/api/webhooks/stripe":
                self.respond(container.stripe.handle_webhook(body or b"{}", {k.lower(): v for k, v in self.headers.items()}))
            elif method == "POST" and path == "/api/webhooks/razorpay":
                self.respond(container.razorpay.handle_webhook(body or b"{}", {k.lower(): v for k, v in self.headers.items()}))
            else:
                self.respond({"error": "Not found"}, HTTPStatus.NOT_FOUND)
        except AuthenticationError as exc:
            self.respond({"error": str(exc)}, HTTPStatus.UNAUTHORIZED)
        except (BrandForgeError, KeyError, ValueError) as exc:
            self.respond({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def current_auth(self) -> dict:
        header = self.headers.get("authorization", "")
        if not header.startswith("Bearer "):
            raise AuthenticationError("Missing bearer token.")
        return container.auth.verify_token(header.removeprefix("Bearer ").strip())

    def respond(self, payload: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(payload, default=str).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def main() -> None:
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Brand Forge running at http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
