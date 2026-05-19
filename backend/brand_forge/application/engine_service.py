from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, is_dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any

from brand_forge.application.campaign_service import CampaignService
from brand_forge.application.content_service import ContentService
from brand_forge.application.ports import DraftRepository, EngineRecordRepository, TenantRepository
from brand_forge.domain.engine_entities import (
    CalendarPost,
    ContentIdea,
    EngagementEvent,
    JobStatus,
    MediaAsset,
    MediaType,
    PostStatus,
    ReplySuggestion,
    SocialSignal,
    TrendingTopic,
    VideoJob,
)
from brand_forge.domain.entities import Platform, Tenant, new_id, utc_now
from brand_forge.domain.errors import ValidationError


TRAVEL_KEYWORDS = {
    "spiti",
    "ladakh",
    "manali",
    "rishikesh",
    "himalayan",
    "workation",
    "homestay",
    "trek",
    "monastery",
    "ghats",
    "chopta",
    "solo",
    "travel",
}

COMPETITOR_WORDS = ("makemytrip", "booking.com", "cleartrip", "goibibo", "airbnb")
POSITIVE_WORDS = {"safe", "stunning", "beautiful", "authentic", "warm", "calm", "trust", "wonder"}
NEGATIVE_WORDS = {"unsafe", "delay", "cancelled", "flood", "closure", "risk", "fear", "frustrating"}


def _jsonify(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {k: _jsonify(v) for k, v in asdict(value).items()}
    if isinstance(value, list):
        return [_jsonify(v) for v in value]
    if isinstance(value, dict):
        return {k: _jsonify(v) for k, v in value.items()}
    return value


def _parse_dt(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class EngineService:
    def __init__(
        self,
        tenants: TenantRepository,
        drafts: DraftRepository,
        records: EngineRecordRepository,
        content: ContentService,
        campaign_service: CampaignService,
    ):
        self.tenants = tenants
        self.drafts = drafts
        self.records = records
        self.content = content
        self.campaign_service = campaign_service

    def ingest_signal(self, tenant_id: str, payload: dict) -> dict:
        self._ensure_tenant(tenant_id)
        content = payload.get("content_text", "").strip()
        if not content:
            raise ValidationError("content_text is required.")
        source = payload.get("source", "manual")
        url = payload.get("url", f"https://signal.local/{new_id('s')}")
        dedup_hash = hashlib.sha256(f"{content}|{url}".encode()).hexdigest()

        existing = self.records.list_for_tenant("signals", tenant_id)
        for item in existing:
            if item["dedup_hash"] == dedup_hash:
                return {"duplicate": True, "signal": item}

        language = "hi" if re.search(r"[\u0900-\u097f]", content) else "en"
        entities = self._extract_entities(content)
        sentiment = self._score_sentiment(content)
        emotion = self._infer_emotion(content, sentiment)
        signal = SocialSignal(
            id=new_id("signal"),
            tenant_id=tenant_id,
            source=source,
            content_text=content,
            author=payload.get("author", "unknown"),
            url=url,
            timestamp=_parse_dt(payload.get("timestamp")) or utc_now(),
            raw_engagement_counts=payload.get("raw_engagement_counts", {"likes": 0, "shares": 0, "comments": 0, "views": 0}),
            media_urls=payload.get("media_urls", []),
            dedup_hash=dedup_hash,
            language=language,
            entities=entities,
            sentiment=sentiment,
            emotion=emotion,
        )
        self.records.upsert("signals", signal.id, tenant_id, _jsonify(signal))
        topics = self.recompute_topics(tenant_id)
        return {"duplicate": False, "signal": _jsonify(signal), "topics_updated": len(topics)}

    def recompute_topics(self, tenant_id: str) -> list[dict]:
        self._ensure_tenant(tenant_id)
        signals = self.records.list_for_tenant("signals", tenant_id)
        if not signals:
            return []

        grouped: dict[str, list[dict]] = {}
        for signal in signals:
            topic_key = self._topic_key(signal["content_text"])
            grouped.setdefault(topic_key, []).append(signal)

        topics: list[dict] = []
        all_names = list(grouped.keys())
        for topic_name, items in grouped.items():
            count = len(items)
            source_counts: dict[str, int] = {}
            sentiment_totals = {"positive": 0.0, "neutral": 0.0, "negative": 0.0}
            recent_count = 0
            now = _now_utc()
            for item in items:
                source_counts[item["source"]] = source_counts.get(item["source"], 0) + 1
                s = item["sentiment"]
                for key in sentiment_totals:
                    sentiment_totals[key] += float(s.get(key, 0))
                ts = datetime.fromisoformat(item["timestamp"])
                if ts >= now - timedelta(hours=24):
                    recent_count += 1

            avg_sentiment = {k: round(v / count, 3) for k, v in sentiment_totals.items()}
            engagement = sum(
                int(item["raw_engagement_counts"].get("likes", 0))
                + int(item["raw_engagement_counts"].get("shares", 0)) * 2
                + int(item["raw_engagement_counts"].get("comments", 0)) * 2
                for item in items
            )
            trend_score = min(100.0, 35.0 + count * 12.0 + min(30.0, engagement / 8.0))
            velocity = "rising" if recent_count >= max(1, count // 3) else "stable"
            if recent_count == 0 and count > 2:
                velocity = "declining"
            intensity = "high" if trend_score >= 75 else "medium" if trend_score >= 45 else "low"
            relevance = self._relevance_score(topic_name)
            coverage = self._competitor_coverage(items)
            white_space = round(trend_score * (1 - coverage), 2)
            persona_scores = self._persona_scores(topic_name)
            top_sources = [k for k, _ in sorted(source_counts.items(), key=lambda t: t[1], reverse=True)[:3]]
            topic = TrendingTopic(
                id=f"topic_{hashlib.sha1(topic_name.encode()).hexdigest()[:10]}",
                tenant_id=tenant_id,
                topic=topic_name,
                trend_score=round(trend_score, 2),
                velocity=velocity,
                sentiment=avg_sentiment,
                intensity=intensity,
                top_sources=top_sources,
                sample_posts=[item["content_text"][:220] for item in items[:3]],
                related_topics=[name for name in all_names if name != topic_name][:3],
                first_seen=min(datetime.fromisoformat(item["timestamp"]) for item in items),
                peak_at=max(datetime.fromisoformat(item["timestamp"]) for item in items),
                nestafar_relevance_score=relevance,
                competitor_coverage=round(coverage, 3),
                white_space_score=white_space,
                persona_scores=persona_scores,
            )
            packed = _jsonify(topic)
            self.records.upsert("topics", topic.id, tenant_id, packed)
            topics.append(packed)

        return sorted(topics, key=lambda t: t["trend_score"], reverse=True)

    def get_trending_topics(self, tenant_id: str, min_score: float = 0, persona: str | None = None) -> list[dict]:
        topics = self.recompute_topics(tenant_id)
        filtered = [topic for topic in topics if float(topic["trend_score"]) >= min_score]
        if persona:
            filtered = sorted(filtered, key=lambda t: t["persona_scores"].get(persona, 0), reverse=True)
        return filtered

    def generate_content_ideas(self, tenant_id: str, topic: str, persona: str, platform: str, count: int = 3) -> list[dict]:
        self._ensure_tenant(tenant_id)
        if count <= 0:
            raise ValidationError("count must be > 0")
        ideas: list[dict] = []
        platform_enum = Platform(platform)
        for index in range(count):
            angle = self._idea_angle(topic, persona, index)
            hook = self._idea_hook(topic, persona, index)
            visual_brief = {
                "subject": f"{topic} scene with real traveler context #{index + 1}",
                "style": "photorealistic travel photography",
                "mood": "safety, wonder, local authenticity",
                "colour_palette": "golden hour, deep sky, earthy stone",
                "text_overlay": f"{topic} | Nestafar",
            }
            idea = ContentIdea(
                id=new_id("idea"),
                tenant_id=tenant_id,
                topic=topic,
                persona=persona,
                platform=platform_enum,
                angle=angle,
                hook=hook,
                visual_brief=visual_brief,
            )
            packed = _jsonify(idea)
            self.records.upsert("ideas", idea.id, tenant_id, packed)
            ideas.append(packed)
        return ideas

    def generate_post_draft(
        self,
        tenant_id: str,
        campaign_id: str,
        brief: dict,
        platform: str,
        include_visual: bool = True,
    ) -> dict:
        draft, priced = self.content.generate_draft(
            tenant_id,
            {
                "campaign_id": campaign_id,
                "platform": platform,
                "persona": brief.get("persona", "solo_traveller"),
                "topic": brief.get("topic", "Safe remote destination spotlight"),
                "provider": brief.get("provider", "anthropic"),
                "model": brief.get("model", "claude-sonnet-4-6"),
                "provider_cost_usd": float(brief.get("provider_cost_usd", 0.03)),
                "cta_url": brief.get("cta_url"),
                "hashtags": brief.get("hashtags"),
            },
        )
        result = {"draft": _jsonify(draft), "pricing": _jsonify(priced)}
        if include_visual:
            asset = self.generate_image(
                tenant_id=tenant_id,
                visual_brief=_jsonify(draft.visual_brief),
                platform=platform,
                style=draft.visual_brief.style,
            )
            result["visual_asset"] = asset
        return result

    def generate_image(self, tenant_id: str, visual_brief: dict, platform: str, style: str) -> dict:
        self._ensure_tenant(tenant_id)
        asset = MediaAsset(
            id=new_id("asset"),
            tenant_id=tenant_id,
            media_type=MediaType.IMAGE,
            source_engine="vge",
            prompt=f"{visual_brief.get('subject', '')} | style={style}",
            platform=Platform(platform),
            status=JobStatus.READY,
            url=f"s3://brand-forge-assets/{tenant_id}/images/{new_id('img')}.png",
            metadata={"visual_brief": visual_brief, "model": "flux-1.1-pro-ultra"},
        )
        packed = _jsonify(asset)
        self.records.upsert("assets", asset.id, tenant_id, packed)
        return {"asset_id": asset.id, "s3_url": asset.url, "status": asset.status.value}

    def generate_video(self, tenant_id: str, video_brief: dict, platform: str) -> dict:
        self._ensure_tenant(tenant_id)
        job = VideoJob(
            id=new_id("videojob"),
            tenant_id=tenant_id,
            platform=Platform(platform),
            brief=video_brief,
            status=JobStatus.PROCESSING,
        )
        self.records.upsert("video_jobs", job.id, tenant_id, _jsonify(job))
        asset = MediaAsset(
            id=new_id("asset"),
            tenant_id=tenant_id,
            media_type=MediaType.VIDEO,
            source_engine="vgen",
            prompt=video_brief.get("type", "destination_reveal"),
            platform=Platform(platform),
            status=JobStatus.READY,
            url=f"s3://brand-forge-assets/{tenant_id}/videos/{new_id('vid')}.mp4",
            metadata={"video_brief": video_brief, "model": "kling-v2"},
        )
        self.records.upsert("assets", asset.id, tenant_id, _jsonify(asset))
        job.status = JobStatus.READY
        job.output_asset_id = asset.id
        job.updated_at = utc_now()
        self.records.upsert("video_jobs", job.id, tenant_id, _jsonify(job))
        return {"job_id": job.id, "status": job.status.value, "asset_id": asset.id}

    def schedule_post(
        self,
        tenant_id: str,
        campaign_id: str,
        platform: str,
        copy: str,
        hashtags: list[str],
        when_iso: str,
        media_asset_ids: list[str] | None = None,
    ) -> dict:
        self._ensure_tenant(tenant_id)
        when = datetime.fromisoformat(when_iso)
        post = CalendarPost(
            id=new_id("post"),
            tenant_id=tenant_id,
            campaign_id=campaign_id,
            platform=Platform(platform),
            copy=copy,
            hashtags=hashtags,
            media_asset_ids=media_asset_ids or [],
            status=PostStatus.SCHEDULED,
            scheduled_at=when,
        )
        packed = _jsonify(post)
        self.records.upsert("calendar_posts", post.id, tenant_id, packed)
        return {"post_id": post.id, "status": post.status.value}

    def publish_now(self, tenant_id: str, post_id: str) -> dict:
        post = self._get_post(tenant_id, post_id)
        if post["status"] == PostStatus.CANCELLED.value:
            raise ValidationError("Cancelled post cannot be published.")
        post["status"] = PostStatus.PUBLISHED.value
        post["platform_post_id"] = f"{post['platform']}_{hashlib.sha1(post_id.encode()).hexdigest()[:10]}"
        post["published_at"] = utc_now().isoformat()
        self.records.upsert("calendar_posts", post_id, tenant_id, post)
        self._seed_engagement_for_post(tenant_id, post)
        return {"platform_post_id": post["platform_post_id"], "published_at": post["published_at"]}

    def get_page_analytics(self, tenant_id: str, platforms: list[str], days: int = 30) -> dict:
        posts = self.records.list_for_tenant("calendar_posts", tenant_id)
        events = self.records.list_for_tenant("engagement_events", tenant_id)
        since = _now_utc() - timedelta(days=days)
        result: dict[str, dict] = {}
        for platform in platforms:
            platform_posts = [
                post
                for post in posts
                if post["platform"] == platform
                and post["status"] == PostStatus.PUBLISHED.value
                and _parse_dt(post.get("published_at")) is not None
                and _parse_dt(post.get("published_at")) >= since
            ]
            ids = {post["id"] for post in platform_posts}
            platform_events = [evt for evt in events if evt["platform"] == platform and evt["post_id"] in ids]
            likes = sum(int(evt["likes"]) for evt in platform_events)
            comments = sum(int(evt["comments"]) for evt in platform_events)
            shares = sum(int(evt["shares"]) for evt in platform_events)
            impressions = sum(int(evt["impressions"]) for evt in platform_events)
            eng_rate = ((likes + comments + shares) / impressions * 100) if impressions else 0.0
            top_posts = sorted(
                platform_events,
                key=lambda evt: int(evt["likes"]) + int(evt["comments"]) * 2 + int(evt["shares"]) * 2,
                reverse=True,
            )[:3]
            result[platform] = {
                "followers": 1000 + len(platform_posts) * 25,
                "impressions": impressions,
                "eng_rate": round(eng_rate, 3),
                "top_posts": top_posts,
            }
        return result

    def get_trending_performance(self, tenant_id: str, content_type: str | None = None, persona: str | None = None) -> dict:
        drafts = self.drafts.list_for_tenant(tenant_id)
        posts = self.records.list_for_tenant("calendar_posts", tenant_id)
        events = self.records.list_for_tenant("engagement_events", tenant_id)
        performance_by_post = {
            evt["post_id"]: int(evt["likes"]) + int(evt["comments"]) * 2 + int(evt["shares"]) * 2 for evt in events
        }

        hook_counts = {"specific_number": 0, "question": 0, "bold_claim": 0}
        hook_scores = {"specific_number": 0, "question": 0, "bold_claim": 0}
        lengths: list[int] = []
        for post in posts:
            if persona and persona not in post["copy"].lower():
                continue
            score = performance_by_post.get(post["id"], 0)
            first = post["copy"].splitlines()[0] if post["copy"] else ""
            hook_type = self._hook_type(first)
            hook_counts[hook_type] += 1
            hook_scores[hook_type] += score
            lengths.append(len(post["copy"]))

        best_hook = max(hook_scores, key=lambda key: hook_scores[key] / max(1, hook_counts[key]))
        best_length = round(sum(lengths) / len(lengths), 0) if lengths else 750
        return {
            "performance_patterns": {
                "best_hook_type": best_hook,
                "samples_analyzed": len(posts),
                "content_type": content_type or "all",
                "persona": persona or "all",
            },
            "best_hooks": hook_scores,
            "optimal_length": best_length,
            "draft_count": len(drafts),
        }

    def list_content_calendar(
        self,
        tenant_id: str,
        from_date: str | None = None,
        to_date: str | None = None,
        status: str | None = None,
    ) -> list[dict]:
        posts = self.records.list_for_tenant("calendar_posts", tenant_id)
        start = _parse_dt(from_date) if from_date else None
        end = _parse_dt(to_date) if to_date else None
        filtered: list[dict] = []
        for post in posts:
            when = datetime.fromisoformat(post["scheduled_at"])
            if start and when < start:
                continue
            if end and when > end:
                continue
            if status and post["status"] != status:
                continue
            filtered.append(post)
        return sorted(filtered, key=lambda item: item["scheduled_at"])

    def cancel_post(self, tenant_id: str, post_id: str) -> dict:
        post = self._get_post(tenant_id, post_id)
        if post["status"] == PostStatus.PUBLISHED.value:
            raise ValidationError("Published post cannot be cancelled.")
        post["status"] = PostStatus.CANCELLED.value
        self.records.upsert("calendar_posts", post_id, tenant_id, post)
        return {"success": True}

    def update_brand_context(
        self,
        tenant_id: str,
        voice_updates: dict | None,
        style_updates: dict | None,
        persona_updates: list[dict] | None,
    ) -> dict:
        tenant = self._ensure_tenant(tenant_id)
        if voice_updates:
            tenant.brand_voice.update(voice_updates)
        if style_updates:
            tenant.brand_voice.setdefault("visual_style", {}).update(style_updates)
        if persona_updates:
            tenant.brand_voice["persona_overrides"] = persona_updates
        self.tenants.save(tenant)
        return {"success": True}

    def get_agent_status(self) -> dict:
        posts = self.records.list_all("calendar_posts")
        videos = self.records.list_all("video_jobs")
        signals = self.records.list_all("signals")
        queue_depth = {
            "scheduled_posts": sum(1 for post in posts if post["status"] == PostStatus.SCHEDULED.value),
            "video_processing": sum(1 for job in videos if job["status"] == JobStatus.PROCESSING.value),
            "signals": len(signals),
        }
        published = [post for post in posts if post.get("published_at")]
        published_at = max((post["published_at"] for post in published), default=None)
        return {
            "queue_depth": queue_depth,
            "dlq_count": 0,
            "last_published": published_at,
            "token_health": {"linkedin": "ok", "instagram": "ok", "x": "unknown", "facebook": "ok"},
            "sle_last_run": utc_now().isoformat(),
        }

    def run_repurposing_scan(self, tenant_id: str, lookback_days: int = 90) -> list[dict]:
        posts = self.records.list_for_tenant("calendar_posts", tenant_id)
        events = self.records.list_for_tenant("engagement_events", tenant_id)
        since = _now_utc() - timedelta(days=lookback_days)
        scored = []
        perf = {evt["post_id"]: int(evt["likes"]) + int(evt["comments"]) * 2 + int(evt["shares"]) * 2 for evt in events}
        for post in posts:
            when = _parse_dt(post.get("published_at"))
            if not when or when < since:
                continue
            score = perf.get(post["id"], 0)
            scored.append((score, post))
        if not scored:
            return []
        scored.sort(key=lambda item: item[0], reverse=True)
        cutoff = max(1, len(scored) // 5)
        candidates = []
        for score, post in scored[:cutoff]:
            candidate = {
                "post_id": post["id"],
                "performance_score": score,
                "suggested_variants": [
                    f"linkedin_longform::{post['copy'][:120]}",
                    f"instagram_caption::{post['copy'][:90]}",
                    f"x_thread::{post['copy'][:80]}",
                ],
            }
            record_id = new_id("repurpose")
            self.records.upsert("repurposing_candidates", record_id, tenant_id, candidate)
            candidates.append(candidate)
        return candidates

    def create_ad_campaign(self, tenant_id: str, objective: str, budget_inr: int, audience_spec: dict, creative_id: str) -> dict:
        self._ensure_tenant(tenant_id)
        campaign = {
            "id": new_id("ad"),
            "tenant_id": tenant_id,
            "objective": objective,
            "budget_inr": budget_inr,
            "audience_spec": audience_spec,
            "creative_id": creative_id,
            "status": "pending_mdp_approval",
            "created_at": utc_now().isoformat(),
        }
        self.records.upsert("ad_campaigns", campaign["id"], tenant_id, campaign)
        return {"ad_campaign_id": campaign["id"]}

    def generate_reply_suggestion(self, tenant_id: str, platform: str, context_post_text: str) -> dict:
        self._ensure_tenant(tenant_id)
        suggestion = ReplySuggestion(
            id=new_id("comment"),
            tenant_id=tenant_id,
            platform=Platform(platform),
            context_post_text=context_post_text,
            suggested_reply=(
                "Useful context. For travelers planning this route, verify road and weather windows before locking dates, "
                "and prioritize hosts with recent safety feedback."
            ),
            relevance_score=0.81,
        )
        packed = _jsonify(suggestion)
        self.records.upsert("reply_suggestions", suggestion.id, tenant_id, packed)
        return packed

    def mcp_dispatch(self, tool_name: str, payload: dict) -> dict:
        tool = tool_name.strip()
        if tool == "create_campaign":
            from_date = datetime.fromisoformat(payload["start_date"])
            to_date = datetime.fromisoformat(payload["end_date"])
            created = self.campaign_service.create(
                payload["tenant_id"], payload["name"], payload["objective"], payload["platforms"], from_date, to_date
            )
            return {"campaign_id": created.id}
        if tool == "get_trending_topics":
            return {"topics": self.get_trending_topics(payload["tenant_id"], float(payload.get("min_score", 0)), payload.get("persona"))}
        if tool == "generate_content_ideas":
            return {
                "ideas": self.generate_content_ideas(
                    payload["tenant_id"],
                    payload["topic"],
                    payload["persona"],
                    payload["platform"],
                    int(payload.get("count", 3)),
                )
            }
        if tool == "generate_post_draft":
            return self.generate_post_draft(
                tenant_id=payload["tenant_id"],
                campaign_id=payload["campaign_id"],
                brief=payload.get("brief", {}),
                platform=payload["platform"],
                include_visual=bool(payload.get("include_visual", True)),
            )
        if tool == "generate_image":
            return self.generate_image(payload["tenant_id"], payload["visual_brief"], payload["platform"], payload.get("style", "photorealistic"))
        if tool == "generate_video":
            return self.generate_video(payload["tenant_id"], payload["video_brief"], payload["platform"])
        if tool == "schedule_post":
            return self.schedule_post(
                payload["tenant_id"],
                payload["campaign_id"],
                payload["platform"],
                payload["copy"],
                payload.get("hashtags", []),
                payload["datetime"],
                payload.get("media_asset_ids", []),
            )
        if tool == "publish_now":
            return self.publish_now(payload["tenant_id"], payload["post_id"])
        if tool == "get_page_analytics":
            return self.get_page_analytics(payload["tenant_id"], payload["platforms"], int(payload.get("days", 30)))
        if tool == "get_trending_performance":
            return self.get_trending_performance(payload["tenant_id"], payload.get("content_type"), payload.get("persona"))
        if tool == "list_content_calendar":
            return {
                "posts": self.list_content_calendar(
                    payload["tenant_id"],
                    payload.get("from_date"),
                    payload.get("to_date"),
                    payload.get("status"),
                )
            }
        if tool == "cancel_post":
            return self.cancel_post(payload["tenant_id"], payload["post_id"])
        if tool == "update_brand_context":
            return self.update_brand_context(
                payload["tenant_id"],
                payload.get("voice_updates"),
                payload.get("style_updates"),
                payload.get("persona_updates"),
            )
        if tool == "get_agent_status":
            return self.get_agent_status()
        if tool == "run_repurposing_scan":
            return {"repurposing_candidates": self.run_repurposing_scan(payload["tenant_id"], int(payload.get("lookback_days", 90)))}
        if tool == "create_ad_campaign":
            return self.create_ad_campaign(
                payload["tenant_id"],
                payload["objective"],
                int(payload["budget_inr"]),
                payload.get("audience_spec", {}),
                payload["creative_id"],
            )
        raise ValidationError(f"Unknown MCP tool: {tool}")

    def _ensure_tenant(self, tenant_id: str) -> Tenant:
        tenant = self.tenants.get(tenant_id)
        if tenant is None:
            raise ValidationError("Unknown tenant.")
        return tenant

    def _extract_entities(self, text: str) -> list[str]:
        named = re.findall(r"\b[A-Z][a-z]{2,}\b", text)
        travel_hits = [word.title() for word in TRAVEL_KEYWORDS if word in text.lower()]
        merged = list(dict.fromkeys(named + travel_hits))
        return merged[:8]

    def _score_sentiment(self, text: str) -> dict[str, float]:
        words = re.findall(r"[a-zA-Z]+", text.lower())
        positives = sum(1 for word in words if word in POSITIVE_WORDS)
        negatives = sum(1 for word in words if word in NEGATIVE_WORDS)
        total = max(1, positives + negatives + 4)
        pos = max(0.05, (positives + 2) / total)
        neg = max(0.05, (negatives + 1) / total)
        neu = max(0.05, 1 - pos - neg)
        norm = pos + neg + neu
        return {"positive": round(pos / norm, 3), "neutral": round(neu / norm, 3), "negative": round(neg / norm, 3)}

    def _infer_emotion(self, text: str, sentiment: dict[str, float]) -> str:
        lowered = text.lower()
        if any(word in lowered for word in ("unsafe", "risk", "warning", "storm", "closure")):
            return "fear"
        if "?" in text:
            return "curiosity"
        if sentiment["positive"] > 0.58:
            return "excitement"
        return "neutral"

    def _topic_key(self, text: str) -> str:
        tokens = [token.lower() for token in re.findall(r"[a-zA-Z]{4,}", text)]
        useful = [token for token in tokens if token not in {"with", "that", "this", "from", "have", "your", "into", "they", "about"}]
        if not useful:
            return "travel_signal_misc"
        chosen = useful[:3]
        return " ".join(chosen)

    def _relevance_score(self, topic: str) -> float:
        hits = sum(1 for keyword in TRAVEL_KEYWORDS if keyword in topic.lower())
        return round(min(100.0, 45.0 + hits * 11.5), 2)

    def _competitor_coverage(self, items: list[dict]) -> float:
        if not items:
            return 0.0
        covered = 0
        for item in items:
            combined = f"{item['source']} {item['content_text']}".lower()
            if any(word in combined for word in COMPETITOR_WORDS):
                covered += 1
        return covered / len(items)

    def _persona_scores(self, topic: str) -> dict[str, int]:
        lowered = topic.lower()
        base = {
            "solo_traveller": 55,
            "workationist": 55,
            "international_adventure_tourist": 55,
            "weekend_escapee": 55,
            "travel_creator": 55,
        }
        if any(word in lowered for word in ("safe", "solo", "permit", "road")):
            base["solo_traveller"] += 35
            base["international_adventure_tourist"] += 20
        if any(word in lowered for word in ("wifi", "workation", "remote", "monthly")):
            base["workationist"] += 40
        if any(word in lowered for word in ("weekend", "drive", "couple", "escape")):
            base["weekend_escapee"] += 35
        if any(word in lowered for word in ("photo", "reel", "creator", "cinematic")):
            base["travel_creator"] += 35
        if any(word in lowered for word in ("ladakh", "spiti", "himalayan")):
            base["international_adventure_tourist"] += 30
            base["travel_creator"] += 18
        return {key: min(100, value) for key, value in base.items()}

    def _idea_angle(self, topic: str, persona: str, index: int) -> str:
        angles = [
            f"Decision-first: what {persona.replace('_', ' ')} should know before planning {topic}",
            f"Trust-first: local proof points and safety signals around {topic}",
            f"Discovery-first: why {topic} is peaking now and what to do next",
        ]
        return angles[index % len(angles)]

    def _idea_hook(self, topic: str, persona: str, index: int) -> str:
        hooks = [
            f"{index + 3} things most {persona.replace('_', ' ')} miss about {topic}",
            f"Would you still pick {topic} if this one constraint changed?",
            f"{topic} is trending, but the smart move is different from the obvious one.",
        ]
        return hooks[index % len(hooks)]

    def _hook_type(self, line: str) -> str:
        stripped = line.strip()
        if re.search(r"\b\d+\b", stripped):
            return "specific_number"
        if "?" in stripped:
            return "question"
        return "bold_claim"

    def _get_post(self, tenant_id: str, post_id: str) -> dict:
        post = self.records.get("calendar_posts", post_id)
        if post is None or post["tenant_id"] != tenant_id:
            raise ValidationError("Post not found.")
        return post

    def _seed_engagement_for_post(self, tenant_id: str, post: dict) -> None:
        event = EngagementEvent(
            id=new_id("eng"),
            tenant_id=tenant_id,
            post_id=post["id"],
            platform=Platform(post["platform"]),
            likes=45,
            comments=8,
            shares=6,
            impressions=2300,
            views=3900 if post["platform"] in {Platform.INSTAGRAM.value, Platform.FACEBOOK.value} else 1200,
        )
        self.records.upsert("engagement_events", event.id, tenant_id, _jsonify(event))
