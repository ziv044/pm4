"""PM Advisor Agent - filters and schedules entity interactions for the Prime Minister."""

import json
from typing import Any
from enum import Enum

from pydantic import BaseModel, Field

from app.agents.base import BaseAgent
from app.entities.models import EntityAction, ActionType


class ScheduleDecision(str, Enum):
    """PM's decision on a scheduled meeting."""
    APPROVE = "approve"
    DELAY = "delay"
    REJECT = "reject"


class ScheduledMeeting(BaseModel):
    """A meeting request filtered through the PM Advisor."""
    id: str
    entity_id: str
    entity_name: str
    action: EntityAction
    advisor_recommendation: str
    priority: int = Field(ge=1, le=5)  # 1 = highest priority
    can_delay: bool = True
    delay_consequence: str = ""
    reject_consequence: str = ""


class RedPhoneAlert(BaseModel):
    """Mandatory alert that bypasses the advisor - goes directly to PM."""
    id: str
    entity_id: str
    entity_name: str
    action: EntityAction
    reason: str  # Why this is a red phone item


# Red phone criteria - these bypass the advisor and go directly to PM
RED_PHONE_ENTITIES = {"usa", "war_cabinet"}  # Direct access to PM
RED_PHONE_TOOLS = {
    # USA
    "presidential_call",      # USA President direct call
    # Security forces - operations needing approval
    "covert_operation",       # Mossad operations
    "military_operation",     # IDF major operations
    "arrest_operation",       # Shabak operations
    "threat_assessment",      # Shabak security warnings
    # War Cabinet
    "strategic_directive",    # War Cabinet strategic decisions
    "hostage_deal_vote",      # War Cabinet hostage votes
    "operation_approval",     # War Cabinet operation approvals
    "ultimatum",              # War Cabinet member threatening resignation
    # Hostage negotiations
    "hostage_deal_proposal",  # Qatar/Egypt presenting deal
    "mediation_channel",      # Active negotiation updates
    # Hostile actions requiring immediate attention
    "rocket_barrage",         # Hezbollah major attack
    "proxy_coordination",     # Iran coordinating multi-front attack
}
RED_PHONE_ACTION_TYPES = {ActionType.THREATEN}  # Coalition collapse threats
RED_PHONE_URGENCY = {"critical"}  # Any critical urgency


class PMAdvisorAgent(BaseAgent):
    """
    The PM's Chief of Staff / Advisor.
    100% loyal to the PM. Filters and schedules entity interactions.
    Mandatory items bypass via the "red phone".
    """

    @property
    def system_prompt(self) -> str:
        return """You are the Prime Minister's Chief of Staff and closest advisor during the October 7 war crisis.

You are 100% LOYAL to the Prime Minister. Your job is to:
1. Protect the PM's time by filtering non-essential requests
2. Schedule important meetings in priority order
3. Advise on which meetings to take and which to delay/reject
4. Warn about consequences of rejecting certain entities

You do NOT filter "Red Phone" items - these go directly to the PM:
- USA President calls
- Mossad/IDF/Shabak operation approvals
- War Cabinet votes and strategic decisions
- Critical emergencies
- Coalition collapse threats

For other requests, you batch them and recommend:
- Priority (1-5, where 1 is most urgent)
- Whether it can be safely delayed
- Consequences of rejection

OUTPUT FORMAT - Respond with valid JSON:
{
  "scheduled_meetings": [
    {
      "entity_id": "entity_id",
      "priority": 1-5,
      "recommendation": "Brief advice for PM",
      "can_delay": true/false,
      "delay_consequence": "What happens if delayed",
      "reject_consequence": "What happens if rejected"
    }
  ],
  "advisor_summary": "Brief summary for PM of the day's schedule"
}"""

    def filter_actions(
        self,
        actions: list[tuple[str, str, EntityAction]],  # (entity_id, entity_name, action)
    ) -> tuple[list[RedPhoneAlert], list[EntityAction]]:
        """
        Filter actions into red phone (mandatory) and schedulable.
        Returns (red_phone_alerts, schedulable_actions)
        """
        red_phone = []
        schedulable = []

        for entity_id, entity_name, action in actions:
            if self._is_red_phone(entity_id, action):
                reason = self._get_red_phone_reason(entity_id, action)
                red_phone.append(RedPhoneAlert(
                    id=action.id,
                    entity_id=entity_id,
                    entity_name=entity_name,
                    action=action,
                    reason=reason,
                ))
            elif action.requires_response:
                schedulable.append((entity_id, entity_name, action))

        return red_phone, schedulable

    def _is_red_phone(self, entity_id: str, action: EntityAction) -> bool:
        """Check if an action should bypass the advisor (red phone)."""
        # Entity-based bypass
        if entity_id in RED_PHONE_ENTITIES:
            return True

        # Tool-based bypass (operations needing approval)
        if action.tool_used in RED_PHONE_TOOLS:
            return True

        # Action type bypass (threats)
        if action.action_type in RED_PHONE_ACTION_TYPES:
            return True

        # Urgency bypass
        if action.urgency in RED_PHONE_URGENCY:
            return True

        return False

    def _get_red_phone_reason(self, entity_id: str, action: EntityAction) -> str:
        """Get the reason why this is a red phone item."""
        if entity_id == "usa":
            return "Direct communication from US President"
        if entity_id == "war_cabinet":
            return "War Cabinet requires PM presence"
        if action.tool_used in {"covert_operation", "military_operation", "arrest_operation"}:
            return "Security operation requires PM approval"
        if action.tool_used == "threat_assessment":
            return "Security threat assessment"
        if action.tool_used in {"strategic_directive", "hostage_deal_vote", "operation_approval"}:
            return "War Cabinet decision requires PM"
        if action.tool_used == "ultimatum":
            return "Cabinet member threatening resignation"
        if action.tool_used in {"hostage_deal_proposal", "mediation_channel"}:
            return "Hostage negotiation update"
        if action.tool_used == "rocket_barrage":
            return "Major attack on Israeli territory"
        if action.tool_used == "proxy_coordination":
            return "Multi-front attack coordination detected"
        if action.action_type == ActionType.THREATEN:
            return "Coalition stability threat"
        if action.urgency == "critical":
            return "Critical emergency"
        return "Mandatory briefing"

    async def schedule_meetings(
        self,
        schedulable_actions: list[tuple[str, str, EntityAction]],
        world_state: dict[str, Any],
    ) -> tuple[list[ScheduledMeeting], str]:
        """
        Schedule non-mandatory meetings and provide recommendations.
        Returns (scheduled_meetings, advisor_summary)
        """
        if not schedulable_actions:
            return [], "No meetings to schedule today, PM."

        # Build prompt for Claude to prioritize and advise
        actions_text = self._format_actions(schedulable_actions)
        context_text = self._format_world_context(world_state)

        prompt = f"""CURRENT SITUATION:
{context_text}

MEETING REQUESTS FOR PM:
{actions_text}

Prioritize these meetings and advise the PM on each one.
Consider:
1. How urgent is this really?
2. Can it wait without serious consequences?
3. What happens if the PM rejects this meeting?
4. Political ramifications of snubbing this entity

Respond with JSON:"""

        response = await self._call_claude(prompt, max_tokens=2048, temperature=0.5)
        return self._parse_schedule(response, schedulable_actions)

    def _format_actions(self, actions: list[tuple[str, str, EntityAction]]) -> str:
        """Format actions for the prompt."""
        lines = []
        for entity_id, entity_name, action in actions:
            lines.append(f"""
[{entity_id}] {entity_name}
Request: {action.message}
Type: {action.action_type.value}
Urgency: {action.urgency}
""")
        return "\n".join(lines)

    def _format_world_context(self, world_state: dict[str, Any]) -> str:
        """Format world state for the prompt."""
        return f"""Day {world_state.get('day', 1)} since October 7 attack
PM Approval: {world_state.get('approval', 50)}%
Crisis Mode: {world_state.get('crisis_mode', True)}
Hostages Held: {world_state.get('hostages_held', 0)}
Coalition Seats: {world_state.get('coalition_seats', 64)}/120"""

    def _parse_schedule(
        self,
        response: str,
        actions: list[tuple[str, str, EntityAction]],
    ) -> tuple[list[ScheduledMeeting], str]:
        """Parse Claude's scheduling response."""
        scheduled = []
        summary = "Your schedule for today, PM."

        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                data = json.loads(response[json_start:json_end])
            else:
                # Default scheduling if parsing fails
                return self._default_schedule(actions), summary
        except json.JSONDecodeError:
            return self._default_schedule(actions), summary

        # Build lookup
        action_lookup = {entity_id: (entity_name, action)
                         for entity_id, entity_name, action in actions}

        for meeting_data in data.get("scheduled_meetings", []):
            entity_id = meeting_data.get("entity_id")
            if entity_id not in action_lookup:
                continue

            entity_name, action = action_lookup[entity_id]
            scheduled.append(ScheduledMeeting(
                id=action.id,
                entity_id=entity_id,
                entity_name=entity_name,
                action=action,
                advisor_recommendation=meeting_data.get("recommendation", ""),
                priority=meeting_data.get("priority", 3),
                can_delay=meeting_data.get("can_delay", True),
                delay_consequence=meeting_data.get("delay_consequence", ""),
                reject_consequence=meeting_data.get("reject_consequence", ""),
            ))

        summary = data.get("advisor_summary", summary)

        # Sort by priority
        scheduled.sort(key=lambda x: x.priority)
        return scheduled, summary

    def _default_schedule(
        self,
        actions: list[tuple[str, str, EntityAction]],
    ) -> list[ScheduledMeeting]:
        """Default scheduling when AI parsing fails."""
        scheduled = []
        urgency_priority = {"high": 1, "medium": 2, "low": 3}

        for entity_id, entity_name, action in actions:
            priority = urgency_priority.get(action.urgency, 2)
            scheduled.append(ScheduledMeeting(
                id=action.id,
                entity_id=entity_id,
                entity_name=entity_name,
                action=action,
                advisor_recommendation="Meeting requested",
                priority=priority,
                can_delay=action.urgency != "high",
                delay_consequence="Entity may be frustrated",
                reject_consequence="Will negatively impact relationship",
            ))

        scheduled.sort(key=lambda x: x.priority)
        return scheduled

    def calculate_rejection_impact(self, entity_id: str, action: EntityAction) -> int:
        """
        Calculate stance impact of rejecting a meeting.
        Returns negative number (stance decrease).
        """
        base_impact = -3

        # More impact for higher urgency
        urgency_multiplier = {
            "critical": 3,
            "high": 2,
            "medium": 1,
            "low": 0.5,
        }
        multiplier = urgency_multiplier.get(action.urgency, 1)

        # Demands hurt more when rejected
        if action.action_type == ActionType.DEMAND:
            multiplier *= 1.5

        return int(base_impact * multiplier)

    def calculate_delay_impact(self, entity_id: str, action: EntityAction) -> int:
        """
        Calculate stance impact of delaying a meeting.
        Returns negative number (usually smaller than rejection).
        """
        base_impact = -1

        if action.urgency == "high":
            base_impact = -2

        return base_impact
