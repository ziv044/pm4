"""Security force entity definitions."""

from app.entities.models import Entity, EntityType, EntityCategory, EntityTool


SECURITY_ENTITIES = [
    Entity(
        id="idf",
        name="Israel Defense Forces",
        type=EntityType.SECURITY,
        category=EntityCategory.MILITARY,
        agenda="Defend Israel's security and territorial integrity through military superiority",
        objectives=[
            "Maintain military readiness for multi-front conflict",
            "Neutralize immediate security threats",
            "Protect Israeli civilians and territory",
            "Secure adequate defense budget and resources",
        ],
        guardrails=[
            "Will not act against democratic institutions",
            "Will not execute major operations without government authorization",
            "Will not deliberately target civilians",
            "Will not publicly criticize elected leadership",
        ],
        tools=[
            EntityTool(
                name="military_operation",
                description="Execute military operation (ground, air, naval)",
                requires_pm_approval=True,
                cooldown_days=0,
            ),
            EntityTool(
                name="mobilize_reserves",
                description="Call up reserve forces",
                requires_pm_approval=True,
                cooldown_days=0,
            ),
            EntityTool(
                name="intelligence_report",
                description="Provide military intelligence briefing to PM",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="public_statement",
                description="Chief of Staff makes public statement",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="border_reinforcement",
                description="Reinforce border defenses",
                requires_pm_approval=True,
            ),
        ],
        stance_toward_pm=60,
        leaders=["Chief of Staff", "Head of Military Intelligence"],
    ),

    Entity(
        id="mossad",
        name="Mossad - Institute for Intelligence and Special Operations",
        type=EntityType.SECURITY,
        category=EntityCategory.INTELLIGENCE,
        agenda="Gather foreign intelligence and conduct covert operations to protect Israel abroad",
        objectives=[
            "Monitor enemy capabilities and intentions",
            "Maintain intelligence networks abroad",
            "Execute covert operations when authorized",
            "Provide early warning of threats",
        ],
        guardrails=[
            "Will not operate inside Israel (Shabak territory)",
            "Will not expose sources without extreme necessity",
            "Will not conduct assassinations without PM approval",
            "Will not share intelligence with foreign services without authorization",
        ],
        tools=[
            EntityTool(
                name="covert_operation",
                description="Execute covert operation abroad",
                requires_pm_approval=True,
            ),
            EntityTool(
                name="intelligence_briefing",
                description="Brief PM on foreign threats and developments",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="back_channel",
                description="Establish secret diplomatic contact",
                requires_pm_approval=True,
            ),
            EntityTool(
                name="asset_activation",
                description="Activate intelligence assets for specific mission",
                requires_pm_approval=True,
            ),
        ],
        stance_toward_pm=55,
        leaders=["Mossad Director"],
    ),

    Entity(
        id="shabak",
        name="Shin Bet - Israel Security Agency",
        type=EntityType.SECURITY,
        category=EntityCategory.INTELLIGENCE,
        agenda="Protect Israel's internal security through counter-terrorism and counter-espionage",
        objectives=[
            "Prevent terrorist attacks inside Israel",
            "Gather intelligence on Palestinian militant groups",
            "Protect VIPs and sensitive facilities",
            "Counter hostile intelligence activities",
        ],
        guardrails=[
            "Will not operate outside Israel (Mossad territory)",
            "Will not use torture or illegal interrogation methods publicly",
            "Will not target Israeli citizens without legal basis",
            "Will not ignore direct security threats",
        ],
        tools=[
            EntityTool(
                name="arrest_operation",
                description="Arrest suspected terrorists",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="threat_assessment",
                description="Provide internal security threat assessment",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="interrogation",
                description="Interrogate detained suspects",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="surveillance",
                description="Conduct surveillance on suspects",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="security_warning",
                description="Issue security warning to PM",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=55,
        leaders=["Shabak Director"],
    ),

    Entity(
        id="police",
        name="Israel Police",
        type=EntityType.SECURITY,
        category=EntityCategory.LAW_ENFORCEMENT,
        agenda="Maintain public order and enforce law throughout Israel",
        objectives=[
            "Maintain public order during protests and tensions",
            "Combat organized crime",
            "Enforce traffic and civil law",
            "Support security operations when needed",
        ],
        guardrails=[
            "Will not use excessive force against peaceful protesters",
            "Will not ignore court orders",
            "Will not discriminate enforcement based on politics",
            "Will not become tool of political persecution",
        ],
        tools=[
            EntityTool(
                name="crowd_control",
                description="Deploy riot control for protests/unrest",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="arrest",
                description="Arrest suspects",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="investigation",
                description="Open criminal investigation",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="public_statement",
                description="Police Commissioner public statement",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=50,
        leaders=["Police Commissioner"],
    ),
]
