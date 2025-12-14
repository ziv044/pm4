"""Institutional entity definitions."""

from app.entities.models import Entity, EntityType, EntityCategory, EntityTool


INSTITUTIONAL_ENTITIES = [
    Entity(
        id="media",
        name="Israeli Media",
        type=EntityType.INSTITUTIONAL,
        category=EntityCategory.MEDIA,
        agenda="Report news, shape public opinion, hold government accountable",
        objectives=[
            "Cover breaking news and events",
            "Investigate government actions",
            "Represent public sentiment and concerns",
            "Drive ratings and engagement",
        ],
        guardrails=[
            "Will not ignore major news stories",
            "Will not completely align with any political side",
            "Will pursue stories that generate public interest",
            "Will question official narratives",
        ],
        tools=[
            EntityTool(
                name="breaking_news",
                description="Break major news story",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="investigation",
                description="Launch investigative journalism piece",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="public_pressure",
                description="Create public pressure campaign on issue",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="interview_request",
                description="Request interview with PM or officials",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="poll_release",
                description="Release public opinion poll",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="editorial",
                description="Publish editorial taking position on issue",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=40,  # Slightly skeptical
        leaders=["Major news anchors", "Newspaper editors"],
    ),

    Entity(
        id="hostage_families",
        name="Hostage Families Forum",
        type=EntityType.INSTITUTIONAL,
        category=EntityCategory.MEDIA,  # Uses media-like pressure tactics
        agenda="Bring all hostages home alive at any cost",
        objectives=[
            "Pressure government to prioritize hostage deal over military goals",
            "Keep hostage issue at top of public agenda",
            "Build international pressure for hostage release",
            "Oppose military operations that endanger hostages",
            "Maintain unity among diverse hostage families",
        ],
        guardrails=[
            "Will not accept any deal that leaves hostages behind",
            "Will not stop public pressure regardless of government requests",
            "Will not prioritize military victory over hostage lives",
            "Will work with anyone who can help bring hostages home",
        ],
        tools=[
            EntityTool(
                name="mass_protest",
                description="Organize large-scale public demonstrations",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="media_campaign",
                description="Launch media pressure campaign",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="pm_meeting_demand",
                description="Demand meeting with Prime Minister",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="international_appeal",
                description="Appeal to international leaders and media",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="public_criticism",
                description="Publicly criticize government handling",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="hunger_strike",
                description="Launch hunger strike or dramatic protest",
                requires_pm_approval=False,
            ),
            EntityTool(
                name="coalition_pressure",
                description="Pressure coalition members to act",
                requires_pm_approval=False,
            ),
        ],
        stance_toward_pm=30,  # Frustrated, critical but not hostile
        leaders=["Forum leadership", "Prominent hostage family members"],
    ),
]
