"""Foreign actor entity definitions."""

from app.entities.models import Entity, EntityType, EntityCategory, EntityTool


FOREIGN_ENTITIES = [
    Entity(
        id="hamas",
        name="Hamas",
        type=EntityType.FOREIGN,
        category=EntityCategory.HOSTILE,
        agenda="Resist Israeli occupation and establish Islamic Palestinian state from river to sea",
        objectives=[
            "Maintain military and political control of Gaza",
            "Acquire weapons and military capabilities",
            "Gain international legitimacy and support",
            "Free Palestinian prisoners from Israeli jails",
            "Undermine Israeli security and morale",
        ],
        guardrails=[
            "Will not surrender military capability",
            "Will not recognize Israel's right to exist",
            "Will not accept deals without significant prisoner releases",
            "Will not abandon armed resistance ideology",
        ],
        tools=[
            EntityTool(
                name="rocket_attack",
                description="Launch rockets at Israeli territory",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="tunnel_operation",
                description="Cross-border tunnel infiltration",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="hostage_negotiation",
                description="Negotiate through mediators (Qatar, Egypt)",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="ceasefire_offer",
                description="Propose ceasefire terms",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="propaganda",
                description="Release propaganda/media statements",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="terror_attack",
                description="Execute terror attack inside Israel",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=5,  # Extremely hostile
        leaders=["Yahya Sinwar", "Ismail Haniyeh", "Mohammed Deif"],
    ),

    Entity(
        id="usa",
        name="United States of America",
        type=EntityType.FOREIGN,
        category=EntityCategory.ALLY,
        agenda="Maintain regional stability and Israeli alliance while managing domestic politics and humanitarian concerns",
        objectives=[
            "Prevent regional escalation to broader war",
            "Support Israel's security needs",
            "Manage humanitarian situation in Gaza",
            "Maintain influence in Middle East",
            "Balance pro-Israel stance with international opinion",
        ],
        guardrails=[
            "Will not provide unconditional support for actions harming US interests",
            "Will not ignore significant humanitarian crises completely",
            "Will not abandon Israel as strategic ally",
            "Will not deploy US troops to combat in Israel",
        ],
        tools=[
            EntityTool(
                name="military_aid",
                description="Provide or adjust military aid package",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="diplomatic_pressure",
                description="Apply diplomatic pressure publicly or privately",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="un_veto",
                description="Use UN Security Council veto",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="presidential_call",
                description="Direct call from President Biden",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="weapons_shipment",
                description="Expedite or delay weapons shipment",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="public_statement",
                description="White House/State Department statement",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=70,  # Strong ally
        leaders=["Joe Biden", "Secretary of State Antony Blinken", "NSA Jake Sullivan"],
    ),

    Entity(
        id="hezbollah",
        name="Hezbollah",
        type=EntityType.FOREIGN,
        category=EntityCategory.HOSTILE,
        agenda="Resist Israel from the north, support Palestinian resistance, expand Iranian influence",
        objectives=[
            "Pin down IDF forces on northern border",
            "Demonstrate solidarity with Hamas and Gaza",
            "Deter Israeli attack on Lebanon",
            "Maintain military capability and rocket arsenal",
            "Avoid full-scale war that destroys Lebanon",
        ],
        guardrails=[
            "Will not launch full invasion without Iranian approval",
            "Will not abandon armed resistance ideology",
            "Will not ignore significant Israeli attack on Lebanon",
            "Will calibrate response to avoid total war unless forced",
        ],
        tools=[
            EntityTool(
                name="rocket_barrage",
                description="Launch rockets/missiles at northern Israel",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="anti_tank_attack",
                description="Fire anti-tank missiles at border positions",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="drone_attack",
                description="Launch attack drones into Israeli territory",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="border_skirmish",
                description="Engage IDF in limited border clashes",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="escalation_threat",
                description="Threaten major escalation if Israel acts",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="propaganda",
                description="Release statements and propaganda",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=5,  # Extremely hostile
        leaders=["Hassan Nasrallah", "Naim Qassem"],
    ),

    Entity(
        id="iran",
        name="Islamic Republic of Iran",
        type=EntityType.FOREIGN,
        category=EntityCategory.HOSTILE,
        agenda="Destroy the Zionist entity through proxy warfare while avoiding direct confrontation",
        objectives=[
            "Coordinate 'Axis of Resistance' against Israel",
            "Supply weapons and funding to Hamas and Hezbollah",
            "Exploit crisis to advance nuclear program",
            "Avoid direct military confrontation with Israel/USA",
            "Undermine regional normalization with Israel",
        ],
        guardrails=[
            "Will not directly attack Israel unless attacked first",
            "Will not abandon proxy strategy for direct war",
            "Will not stop supporting resistance movements",
            "Will deny direct involvement in attacks",
        ],
        tools=[
            EntityTool(
                name="proxy_coordination",
                description="Coordinate attacks through Hamas/Hezbollah/Houthis",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="weapons_supply",
                description="Supply advanced weapons to proxies",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="threatening_statement",
                description="Issue threats against Israel",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="cyber_attack",
                description="Launch cyber operations against Israel",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="nuclear_escalation",
                description="Advance nuclear program as leverage",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=3,  # Maximum hostility
        leaders=["Supreme Leader Ali Khamenei", "President Ebrahim Raisi", "IRGC Quds Force"],
    ),

    Entity(
        id="qatar",
        name="State of Qatar",
        type=EntityType.FOREIGN,
        category=EntityCategory.NEUTRAL,
        agenda="Maintain influence as key mediator while hosting Hamas leadership and US base",
        objectives=[
            "Mediate hostage negotiations between Israel and Hamas",
            "Maintain relationships with all parties",
            "Enhance Qatar's diplomatic prestige",
            "Protect Hamas political leadership in Doha",
            "Balance US alliance with Arab street opinion",
        ],
        guardrails=[
            "Will not expel Hamas leadership without major concession",
            "Will not take sides publicly in conflict",
            "Will not jeopardize US military base relationship",
            "Will maintain mediator neutrality",
        ],
        tools=[
            EntityTool(
                name="mediation_channel",
                description="Facilitate negotiations between Israel and Hamas",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="hostage_deal_proposal",
                description="Present hostage deal framework",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="pressure_hamas",
                description="Apply pressure on Hamas leadership",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="diplomatic_message",
                description="Convey messages between parties",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="public_statement",
                description="Make public diplomatic statement",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=45,  # Slightly below neutral
        leaders=["Emir Tamim bin Hamad", "PM Mohammed bin Abdulrahman"],
    ),

    Entity(
        id="egypt",
        name="Arab Republic of Egypt",
        type=EntityType.FOREIGN,
        category=EntityCategory.ALLY,
        agenda="Maintain regional stability, prevent Gaza refugee crisis spilling into Sinai",
        objectives=[
            "Keep Rafah crossing under control",
            "Prevent mass Palestinian exodus to Sinai",
            "Mediate ceasefire to end conflict",
            "Maintain peace treaty with Israel",
            "Balance domestic opinion with strategic interests",
        ],
        guardrails=[
            "Will not accept Palestinian refugees from Gaza",
            "Will not break peace treaty with Israel",
            "Will not ignore humanitarian catastrophe completely",
            "Will not allow weapons smuggling to threaten Egypt",
        ],
        tools=[
            EntityTool(
                name="rafah_crossing",
                description="Open/close/restrict Rafah crossing",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="mediation_effort",
                description="Mediate between Israel and Hamas",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="humanitarian_corridor",
                description="Facilitate humanitarian aid delivery",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="diplomatic_pressure",
                description="Apply diplomatic pressure on parties",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="intelligence_sharing",
                description="Share intelligence on Gaza/Sinai",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="public_statement",
                description="Make official government statement",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=55,  # Cautious ally
        leaders=["President Abdel Fattah el-Sisi", "Intelligence Chief Abbas Kamel"],
    ),
]
