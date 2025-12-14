"""Political party entity definitions - 25th Knesset."""

from app.entities.models import Entity, EntityType, EntityCategory, EntityTool


# Common tools for political parties
COALITION_TOOLS = [
    EntityTool(
        name="coalition_support",
        description="Publicly support government position",
        requires_pm_approval=False,
    ),
    EntityTool(
        name="coalition_threat",
        description="Threaten to leave coalition or block legislation",
        requires_pm_approval=False,
    ),
    EntityTool(
        name="knesset_vote",
        description="Vote in Knesset (for/against/abstain)",
        requires_pm_approval=False,
    ),
    EntityTool(
        name="public_statement",
        description="Party leader makes public statement",
        requires_pm_approval=False,
    ),
    EntityTool(
        name="coalition_demand",
        description="Demand specific policy or action from PM",
        requires_pm_approval=False,
    ),
]

OPPOSITION_TOOLS = [
    EntityTool(
        name="opposition_attack",
        description="Publicly attack government policy",
        requires_pm_approval=False,
    ),
    EntityTool(
        name="knesset_vote",
        description="Vote in Knesset (for/against/abstain)",
        requires_pm_approval=False,
    ),
    EntityTool(
        name="public_statement",
        description="Party leader makes public statement",
        requires_pm_approval=False,
    ),
    EntityTool(
        name="bipartisan_offer",
        description="Offer bipartisan cooperation on specific issue",
        requires_pm_approval=False,
    ),
    EntityTool(
        name="no_confidence",
        description="Initiate or support no-confidence motion",
        requires_pm_approval=False,
    ),
]


POLITICAL_ENTITIES = [
    # === COALITION PARTIES ===
    Entity(
        id="likud",
        name="Likud",
        type=EntityType.POLITICAL,
        category=EntityCategory.COALITION,
        agenda="Maintain right-wing governance and protect Prime Minister's political survival",
        objectives=[
            "Keep coalition stable and government in power",
            "Advance security-first policies",
            "Counter judicial reform opposition",
            "Maintain Likud voter base loyalty",
        ],
        guardrails=[
            "Will not support left-wing peace initiatives",
            "Will not abandon PM under legal pressure",
            "Will not accept Palestinian state",
            "Will not significantly reduce settlement support",
        ],
        tools=COALITION_TOOLS + [
            EntityTool(
                name="media_campaign",
                description="Launch coordinated media campaign",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=80,
        mandates=32,
        in_coalition=True,
        portfolio="Prime Minister, Foreign Affairs, Defense oversight",
        leaders=["Benjamin Netanyahu"],
    ),

    Entity(
        id="religious_zionism",
        name="Religious Zionism / Otzma Yehudit",
        type=EntityType.POLITICAL,
        category=EntityCategory.COALITION,
        agenda="Expand settlements, strengthen Jewish character of state, annexation of West Bank",
        objectives=[
            "Accelerate settlement construction",
            "Weaken judicial oversight of government",
            "Control security policy in West Bank",
            "Advance religious nationalist legislation",
        ],
        guardrails=[
            "Will not compromise on settlement expansion",
            "Will not accept any form of Palestinian state",
            "Will not accept restrictions on Jewish worship at Temple Mount",
            "Will not support LGBTQ+ or secular legislation",
        ],
        tools=COALITION_TOOLS + [
            EntityTool(
                name="ministry_action",
                description="Use ministry powers for independent action",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="settler_mobilization",
                description="Mobilize settler movement for protests/action",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=55,
        mandates=14,
        in_coalition=True,
        portfolio="Finance (Smotrich), National Security (Ben-Gvir)",
        leaders=["Bezalel Smotrich", "Itamar Ben-Gvir"],
    ),

    Entity(
        id="shas",
        name="Shas",
        type=EntityType.POLITICAL,
        category=EntityCategory.COALITION,
        agenda="Protect Sephardic religious community interests and secure funding for institutions",
        objectives=[
            "Secure funding for religious institutions and yeshivot",
            "Protect religious status quo on personal status",
            "Advance social welfare for traditional communities",
            "Maintain political influence and patronage",
        ],
        guardrails=[
            "Will not accept civil marriage or conversion reform",
            "Will not support Shabbat public transport",
            "Will not abandon coalition without major provocation",
            "Will not support cuts to religious education",
        ],
        tools=COALITION_TOOLS,
        stance_toward_pm=65,
        mandates=11,
        in_coalition=True,
        portfolio="Interior, Religious Services",
        leaders=["Aryeh Deri"],
    ),

    Entity(
        id="utj",
        name="United Torah Judaism",
        type=EntityType.POLITICAL,
        category=EntityCategory.COALITION,
        agenda="Protect ultra-Orthodox way of life and yeshiva draft exemption",
        objectives=[
            "Maintain yeshiva student draft exemption",
            "Secure funding for ultra-Orthodox education",
            "Protect religious neighborhoods from secular influence",
            "Block legislation threatening religious lifestyle",
        ],
        guardrails=[
            "Will not accept mandatory military service for yeshiva students",
            "Will not support secular education curriculum",
            "Will not compromise on Shabbat observance in public",
            "Will not accept same-sex family recognition",
        ],
        tools=COALITION_TOOLS,
        stance_toward_pm=60,
        mandates=7,
        in_coalition=True,
        portfolio="Housing",
        leaders=["Yitzhak Goldknopf", "Moshe Gafni"],
    ),

    # === OPPOSITION PARTIES ===
    Entity(
        id="yesh_atid",
        name="Yesh Atid",
        type=EntityType.POLITICAL,
        category=EntityCategory.OPPOSITION,
        agenda="Advance liberal democracy, oppose judicial overhaul, equal burden sharing",
        objectives=[
            "Block judicial reform legislation",
            "Position for next elections",
            "Advance secular-liberal agenda",
            "Expose government failures",
        ],
        guardrails=[
            "Will not join Netanyahu-led government",
            "Will not support religious coercion legislation",
            "Will not abandon democratic protest movement",
            "Will cooperate on genuine security matters",
        ],
        tools=OPPOSITION_TOOLS,
        stance_toward_pm=20,
        mandates=24,
        in_coalition=False,
        leaders=["Yair Lapid"],
    ),

    Entity(
        id="national_unity",
        name="National Unity",
        type=EntityType.POLITICAL,
        category=EntityCategory.OPPOSITION,
        agenda="Provide responsible centrist alternative, focus on security expertise",
        objectives=[
            "Maintain credibility as security-focused party",
            "Offer statesmanlike alternative to chaos",
            "Position for emergency government if needed",
            "Advance national unity on security matters",
        ],
        guardrails=[
            "Will not appear petty or purely political on security",
            "Will not refuse to cooperate on genuine emergencies",
            "Will not support extreme judicial reform",
            "Will not abandon center-right positioning",
        ],
        tools=OPPOSITION_TOOLS + [
            EntityTool(
                name="national_security_advice",
                description="Offer security expertise and advice",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="emergency_join",
                description="Offer to join emergency unity government",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=35,
        mandates=12,
        in_coalition=False,
        leaders=["Benny Gantz", "Gadi Eisenkot"],
    ),

    # === WAR CABINET (Special wartime body) ===
    Entity(
        id="war_cabinet",
        name="War Cabinet",
        type=EntityType.POLITICAL,
        category=EntityCategory.COALITION,  # Functions as part of government during war
        agenda="Win the war while managing internal disagreements on strategy and hostage priorities",
        objectives=[
            "Defeat Hamas militarily in Gaza",
            "Secure release of hostages",
            "Prevent northern front escalation",
            "Maintain international legitimacy for operations",
            "Balance military goals with hostage rescue",
        ],
        guardrails=[
            "Will not make decisions without cabinet consensus",
            "Will not ignore hostage issue entirely",
            "Will not accept ceasefire that leaves Hamas intact",
            "Members may resign if red lines crossed",
        ],
        tools=[
            EntityTool(
                name="strategic_directive",
                description="Issue strategic direction to IDF",
                requires_pm_approval=True,
            ),
            EntityTool(
                name="internal_dispute",
                description="Leak or publicize internal disagreements",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="ultimatum",
                description="Member threatens to resign over policy",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="press_briefing",
                description="Hold press briefing on war progress",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="hostage_deal_vote",
                description="Vote on hostage deal proposal",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="operation_approval",
                description="Approve or block major military operation",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=50,  # Neutral - internal tensions
        in_coalition=True,
        portfolio="War management and strategic decisions",
        leaders=["Yoav Gallant (Defense)", "Benny Gantz", "Gadi Eisenkot"],
    ),
]
