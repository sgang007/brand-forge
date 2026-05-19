from brand_forge.domain.entities import Persona, Platform, Tenant


NESTAFAR_PERSONAS = [
    Persona(
        key="solo_traveller",
        name="Solo Traveller",
        description="Urban Indian professional aged 25-35 researching safe remote travel.",
        preferred_platforms=(Platform.INSTAGRAM, Platform.REDDIT, Platform.LINKEDIN),
        conversion_triggers=("safety proof", "curated itineraries", "authentic local stories"),
    ),
    Persona(
        key="workationist",
        name="Workationist",
        description="Remote-work professional seeking WiFi, scenery, and 1-4 week stays.",
        preferred_platforms=(Platform.LINKEDIN, Platform.INSTAGRAM),
        conversion_triggers=("connectivity specs", "monthly rates", "work-from-hills stories"),
    ),
    Persona(
        key="international_adventure_tourist",
        name="International Adventure Tourist",
        description="Foreign traveller researching safe, curated India beyond mainstream routes.",
        preferred_platforms=(Platform.LINKEDIN, Platform.INSTAGRAM, Platform.FACEBOOK),
        conversion_triggers=("safety narrative", "curated properties", "host profiles"),
    ),
    Persona(
        key="weekend_escapee",
        name="Weekend Escapee",
        description="Metro-based couple or group planning short getaways one to three weeks ahead.",
        preferred_platforms=(Platform.INSTAGRAM, Platform.FACEBOOK),
        conversion_triggers=("drive distance", "weekend packages", "food and amenity proof"),
    ),
    Persona(
        key="travel_creator",
        name="Travel Content Creator",
        description="Creator seeking unique visually compelling destinations and amplification.",
        preferred_platforms=(Platform.INSTAGRAM, Platform.X),
        conversion_triggers=("exclusive access", "photogenic angles", "partnership framing"),
    ),
]


def default_nestafar_tenant() -> Tenant:
    return Tenant(
        id="tenant_nestafar",
        name="Nestafar",
        slug="nestafar",
        personas=NESTAFAR_PERSONAS,
        brand_voice={
            "voice": "Curious explorer + Responsible guide",
            "tone": "Warm, knowledgeable, never corporate, never salesy",
            "avoid": [
                "generic travel cliches",
                "unverified superlatives",
                "vague CTAs",
                "specific property claims from AI-generated imagery",
            ],
            "founder_voice": "Analytical, mission-driven, direct, data-aware",
        },
        llm_margin_percent=35.0,
        auto_approve_rules={"deal_graphic": True, "video": False, "destination_spotlight": False},
    )

