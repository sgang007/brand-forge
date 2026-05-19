# Spec Implementation Matrix

This matrix maps the Nestafar Content Engine Spec v2.0 and Post AI principles to concrete implementation in this repository.

## 1) Social Listening Engine (SLE)

Implemented in:

- `backend/brand_forge/application/engine_service.py`
- `backend/brand_forge/domain/engine_entities.py`
- `backend/brand_forge/infrastructure/sqlite_repositories.py` (`engine_records` collection)

Implemented capabilities:

- Raw signal ingestion with schema fields: source, content text, author, URL, timestamp, engagement counts, media URLs.
- Deduplication using SHA-256 over content + URL.
- Language detection heuristic (`en`/`hi`).
- Lightweight entity extraction for destinations and named terms.
- Sentiment and emotion classification heuristics.
- Topic clustering and trend computation.
- Trend output includes: trend score, velocity, intensity, sentiment distribution, sources, sample posts, related topics, relevance score.

APIs:

- `POST /api/signals/ingest`
- `GET /api/topics/trending`

## 2) Context Segmentation Engine (CSE)

Implemented in:

- `backend/brand_forge/application/engine_service.py`
- `backend/brand_forge/domain/spec_defaults.py`

Implemented capabilities:

- Persona score matrix per trend topic (`solo_traveller`, `workationist`, `international_adventure_tourist`, `weekend_escapee`, `travel_creator`).
- White-space scoring based on trend score and competitor coverage signal.
- Persona-ranked topic retrieval.

APIs:

- `GET /api/topics/trending?persona=...`
- `POST /api/ideas/generate`

## 3) Content Production Engine (CPE)

Implemented in:

- `backend/brand_forge/application/content_service.py`
- `backend/brand_forge/infrastructure/content_generator.py`
- `backend/brand_forge/application/engine_service.py`

Implemented capabilities:

- Platform-aware draft generation with visual/video brief support.
- Draft lifecycle: draft → approved → scheduled.
- Credit charging with provider cost + margin pricing model.
- Content idea generation (`angle`, `hook`, `visual_brief`).
- Repurposing scan over top-performing published posts.

APIs:

- `POST /api/drafts/generate`
- `POST /api/drafts/{id}/approve`
- `POST /api/drafts/{id}/schedule`
- `POST /api/posts/generate`
- `POST /api/ideas/generate`
- `POST /api/repurposing/scan`

## 4) Visual Generation Engine (VGE)

Implemented in:

- `backend/brand_forge/application/engine_service.py`
- `backend/brand_forge/domain/engine_entities.py`

Implemented capabilities:

- Visual asset job creation and persistence.
- Spec-aligned metadata: style, prompt, platform, model attribution, asset URL.
- Brand-safe brief transport from CPE to media generation.

API:

- `POST /api/media/image`

## 5) Video Generation Engine (VGEN)

Implemented in:

- `backend/brand_forge/application/engine_service.py`
- `backend/brand_forge/domain/engine_entities.py`

Implemented capabilities:

- Async-like video job lifecycle (processing → ready).
- Output video asset linking for downstream publishing.
- Video brief capture and platform routing.

API:

- `POST /api/media/video`

## 6) Timed Content Posting Engine (TCPE)

Implemented in:

- `backend/brand_forge/application/engine_service.py`
- `backend/brand_forge/domain/engine_entities.py`

Implemented capabilities:

- Calendar post scheduling.
- Immediate publish with synthetic platform post IDs.
- Cancellation rules.
- Content calendar query filters.

APIs:

- `POST /api/calendar/schedule`
- `POST /api/calendar/publish`
- `POST /api/calendar/cancel`
- `GET /api/calendar`

## 7) Content Engagement Engine (CEE)

Implemented in:

- `backend/brand_forge/application/engine_service.py`
- `backend/brand_forge/domain/engine_entities.py`

Implemented capabilities:

- Engagement event logging on publish.
- Per-platform analytics rollups (followers, impressions, engagement rate, top posts).
- Trending performance patterns and hook analysis.
- Reply suggestion generation with human-approval default.

APIs:

- `GET /api/analytics/page`
- `GET /api/performance/trending`
- `POST /api/engagement/reply-suggestion`

## 8) MCP Tool Registry

Implemented in:

- `backend/brand_forge/application/engine_service.py` (`mcp_dispatch`)
- `backend/brand_forge/interfaces/http/server.py`

Implemented tool handlers:

- `create_campaign`
- `get_trending_topics`
- `generate_content_ideas`
- `generate_post_draft`
- `generate_image`
- `generate_video`
- `schedule_post`
- `publish_now`
- `get_page_analytics`
- `get_trending_performance`
- `list_content_calendar`
- `cancel_post`
- `update_brand_context`
- `get_agent_status`
- `run_repurposing_scan`
- `create_ad_campaign`

API:

- `POST /api/mcp/{tool_name}`

## 9) Multi-Tenant + Commercial Model

Implemented in:

- `backend/brand_forge/domain/spec_defaults.py`
- `backend/brand_forge/application/credit_service.py`
- `backend/brand_forge/domain/pricing.py`
- `backend/brand_forge/application/payment_service.py`
- `backend/brand_forge/infrastructure/payments.py`

Implemented capabilities:

- Tenant-scoped data handling.
- Brand voice and persona context per tenant.
- Credit ledger accounting.
- Usage pricing with margin.
- Stripe and Razorpay top-up flow + webhook verification.

## 10) Infrastructure and Deployment

Implemented in:

- `infra/aws/brand-forge-cloudformation.yml`
- `scripts/deploy_aws.sh`

Provisioned foundations:

- S3 (frontend + assets), DynamoDB table, SQS queues, Cognito, Secrets Manager.
- Local workflow scripts for deployment and testing.

