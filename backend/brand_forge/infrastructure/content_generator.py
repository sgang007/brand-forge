from __future__ import annotations

from brand_forge.application.ports import ContentGenerator
from brand_forge.domain.entities import ContentDraft, Platform, Tenant, VideoBrief, VisualBrief, new_id


class SpecAlignedContentGenerator(ContentGenerator):
    """Local deterministic generator used until provider adapters are configured."""

    def generate(self, tenant: Tenant, brief: dict) -> tuple[ContentDraft, float]:
        platform = Platform(brief.get("platform", "linkedin"))
        persona = brief.get("persona", tenant.personas[0].key)
        topic = brief.get("topic", "safe AI-guided travel to remote Indian destinations")
        campaign_id = brief["campaign_id"]
        cta_url = brief.get("cta_url")
        body = (
            f"{topic}\n\n"
            f"{tenant.name} should sound like a curious explorer and a responsible guide: specific, grounded, "
            "and useful before it asks for attention.\n\n"
            "Angle: turn live travel context into a clear decision for the reader, pair it with original visuals, "
            "and keep the claim safe for human approval."
        )
        visual = VisualBrief(
            subject=brief.get("visual_subject", f"Traveller experiencing {topic}"),
            style=brief.get("visual_style", "photorealistic travel photography"),
            mood=brief.get("mood", "wonder, safety, warmth"),
            colour_palette=brief.get("colour_palette", "golden tones, natural greens, deep sky blue"),
            text_overlay=brief.get("text_overlay"),
            brand_safe_notes="Aspirational illustration only; do not imply a specific property unless verified.",
        )
        video = VideoBrief(
            type="destination_reveal",
            duration_seconds=15,
            hook_frame="Close-up environmental detail that feels local and tactile",
            reveal_frame="Wide cinematic reveal of destination and traveller context",
            end_card=f"Explore with {tenant.name}",
        )
        draft = ContentDraft(
            id=new_id("draft"),
            tenant_id=tenant.id,
            campaign_id=campaign_id,
            platform=platform,
            target_persona=persona,
            body_copy=body,
            hashtags=brief.get("hashtags") or [f"#{tenant.name}", "#TravelTech", "#ResponsibleTravel"],
            cta_text=brief.get("cta_text", f"Explore with {tenant.name}"),
            cta_url=cta_url,
            visual_brief=visual,
            video_brief=video if brief.get("include_video", False) else None,
        )
        return draft, float(brief.get("provider_cost_usd", 0.03))
