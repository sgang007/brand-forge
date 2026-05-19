# Brand Forge

Brand Forge is a multi-tenant AI marketing platform for Nestafar, Meridian, and future ventures. It turns social signals into brand-aligned campaign drafts, enriches them with visual/video briefs, routes them through approval, and publishes them with a credits-based commercial model.

## Principles From The Specs

- Multi-engine pipeline: social listening, context segmentation, content production, visual generation, video generation, timed publishing, and engagement feedback.
- Platform adapters at the edge: core strategy is platform-agnostic; LinkedIn, Instagram, X, Facebook, and future channels are adapters.
- Human approval by default: auto-approval is opt-in per tenant and content type.
- Feedback loop as the moat: analytics and engagement data feed back into future prompt context.
- Proprietary brand context: tenant voice, visual style, prohibited claims, personas, and content pillars are first-class domain data.
- Credits-based SaaS model: customers top up credits, and every LLM/media action debits actual provider cost plus configured margin.

## Stack

- Backend: Python 3 standard library, onion architecture, SQLite for local development.
- Frontend: static HTML/CSS/JS app shell.
- Tests: `unittest` smoke, unit, and regression tests.
- AWS: CloudFormation template plus deployment helper scripts.

## Implemented Engine Surface

- Social Listening Engine (ingest, dedup, sentiment, trend scoring)
- Context Segmentation Engine (persona mapping, whitespace scoring)
- Content Production Engine (ideas, drafts, approval, scheduling, repurposing)
- Visual Generation Engine (image asset jobs)
- Video Generation Engine (video job lifecycle + asset linking)
- Timed Content Posting Engine (calendar, publish, cancel, status)
- Content Engagement Engine (analytics, performance patterns, reply suggestions)
- MCP-compatible tool router (`/api/mcp/{tool_name}`) with the 16-tool registry from the spec

Detailed mapping: `docs/spec-implementation-matrix.md`

## Local Run

```bash
python3 -m brand_forge.interfaces.http.server
```

Then open `http://127.0.0.1:8080`.

## Test

```bash
PYTHONPATH=backend python3 -m unittest discover -s tests
```
