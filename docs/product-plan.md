# Brand Forge Product Plan

## Product Intent

Brand Forge is a reusable marketing operating system for Nestafar, Meridian, and future ventures. It should not be a Nestafar-only content bot. The platform stores each brand as a tenant with its own voice, personas, content pillars, provider credentials, visual references, approval rules, and daily budget gates.

## Core Modules

1. Social Listening Engine: collects social, search, RSS, news, and competitor signals into normalized events.
2. Context Segmentation Engine: maps signals to personas, whitespace, campaign objectives, and trend urgency.
3. Content Production Engine: creates platform-specific copy, hashtags, CTAs, visual briefs, video briefs, and quality checks.
4. Visual Generation Engine: generates or post-processes original brand-safe image assets.
5. Video Generation Engine: creates reels, reveal videos, end cards, voiceover, and assembly jobs.
6. Timed Content Posting Engine: approval, schedule, retries, publishing, and DLQs.
7. Content Engagement Engine: analytics monitoring, comment drafts, KPI logging, and feedback into future prompts.
8. MCP/API Layer: exposes campaign and engine actions to external assistants and internal UI.

## Commercial Model

Credits are the customer-facing balance. Provider costs are measured in USD, then marked up by tenant-specific margin percentage and converted into credits. Payment top-ups enter the ledger via Stripe or Razorpay webhooks. All generation and publishing operations must debit through the ledger before execution.

Current local policy:

- USD: 1 cent = 1 credit.
- INR: 1 rupee = 1 credit.
- Default LLM margin: 35%.

## TDD Roadmap

Phase 1 tests:

- Pricing math and margin rounding.
- Auth signup, login, token verification, and invalid credentials.
- Credit ledger top-up/debit/insufficient balance.
- Payment webhook signature verification.
- Campaign and draft workflow.
- API smoke tests for health, auth, campaign creation, draft creation, and credit balance.

Phase 2 tests:

- Provider adapter contract tests with Stripe/Razorpay sandbox fixtures.
- LLM prompt assembly regression snapshots.
- Brand safety filters and hallucination checks.
- Publishing retries and DLQ handling.
- Tenant isolation.

## Clarifying Questions

- What should the production credit policy be: INR-only, USD-only, or tenant currency?
- Should Nestafar use Cognito from day one, or should local auth remain until AWS migration?
- Which LLMs should be enabled first: Anthropic only, OpenAI, or a router?
- Should generated AI imagery require a visible disclosure in published posts, or only internal UI disclaimers?
- What are Meridian's brand voice, personas, platforms, and content pillars?

