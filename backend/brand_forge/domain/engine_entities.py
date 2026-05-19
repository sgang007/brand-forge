from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from brand_forge.domain.entities import Platform, utc_now


class MediaType(StrEnum):
    IMAGE = "image"
    VIDEO = "video"


class JobStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class PostStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class SocialSignal:
    id: str
    tenant_id: str
    source: str
    content_text: str
    author: str
    url: str
    timestamp: datetime
    raw_engagement_counts: dict[str, int]
    media_urls: list[str]
    dedup_hash: str
    language: str
    entities: list[str]
    sentiment: dict[str, float]
    emotion: str
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class TrendingTopic:
    id: str
    tenant_id: str
    topic: str
    trend_score: float
    velocity: str
    sentiment: dict[str, float]
    intensity: str
    top_sources: list[str]
    sample_posts: list[str]
    related_topics: list[str]
    first_seen: datetime
    peak_at: datetime
    nestafar_relevance_score: float
    competitor_coverage: float
    white_space_score: float
    persona_scores: dict[str, int]
    updated_at: datetime = field(default_factory=utc_now)


@dataclass
class ContentIdea:
    id: str
    tenant_id: str
    topic: str
    persona: str
    platform: Platform
    angle: str
    hook: str
    visual_brief: dict
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class MediaAsset:
    id: str
    tenant_id: str
    media_type: MediaType
    source_engine: str
    prompt: str
    platform: Platform
    status: JobStatus
    url: str
    metadata: dict
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class VideoJob:
    id: str
    tenant_id: str
    platform: Platform
    brief: dict
    status: JobStatus
    output_asset_id: str | None = None
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)


@dataclass
class CalendarPost:
    id: str
    tenant_id: str
    campaign_id: str
    platform: Platform
    copy: str
    hashtags: list[str]
    media_asset_ids: list[str]
    status: PostStatus
    scheduled_at: datetime
    platform_post_id: str | None = None
    published_at: datetime | None = None
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class EngagementEvent:
    id: str
    tenant_id: str
    post_id: str
    platform: Platform
    likes: int
    comments: int
    shares: int
    impressions: int
    views: int
    recorded_at: datetime = field(default_factory=utc_now)


@dataclass
class ReplySuggestion:
    id: str
    tenant_id: str
    platform: Platform
    context_post_text: str
    suggested_reply: str
    relevance_score: float
    requires_human_approval: bool = True
    created_at: datetime = field(default_factory=utc_now)

