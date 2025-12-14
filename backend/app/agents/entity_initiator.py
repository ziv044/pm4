"""Entity Initiator Agent - determines if entities should proactively create events."""

import json
from typing import Any, Optional
from dataclasses import dataclass

from app.agents.base import BaseAgent
from app.entities.models import Entity, EntityType, EntityCategory
from app.models.events import EntityInitiatedEvent, EventOption


# Entity priority for competing events (higher = more important)
ENTITY_PRIORITY = {
    # Critical threats first
    "hamas": 10,
    "hezbollah": 9,
    "iran": 9,

    # Allied demands next
    "usa": 8,
    "war_cabinet": 7,

    # Coalition politics
    "likud": 6,
    "religious_zionism": 5,
    "shas": 5,
    "utj": 5,
    "otzma_yehudit": 5,

    # Security briefings
    "idf": 4,
    "mossad": 4,
    "shabak": 4,

    # Other
    "media": 3,
    "qatar": 3,
    "egypt": 3,
}

URGENCY_MULTIPLIER = {
    "critical": 2.0,
    "high": 1.5,
    "medium": 1.0,
    "low": 0.5,
}


@dataclass
class EntityTrigger:
    """A trigger condition that may cause an entity to initiate an event."""
    entity_id: str
    entity_name: str
    trigger_type: str  # "agenda", "objective", "threshold", "situation"
    trigger_reason: str
    urgency: str
    priority_score: float


class EntityInitiatorAgent(BaseAgent):
    """
    Determines if entities should proactively initiate events based on:
    - Their agenda and objectives
    - World state thresholds
    - Active situation escalations
    """

    @property
    def system_prompt(self) -> str:
        return """You are the Entity Initiative System for PM4, an Israel Prime Minister simulator during the October 7, 2023 crisis.

Your role is to determine when entities should PROACTIVELY create events that the PM must respond to.

Entities act based on their own interests, not waiting for the PM:
- Hamas escalates when deadlines approach or military pressure increases
- USA demands action when ally behavior crosses their red lines
- Coalition parties threaten when their objectives are ignored
- Security forces brief when situations change significantly

CRITICAL: Entities are AUTONOMOUS. They pursue their agendas regardless of PM wishes.

For each triggered entity, generate a realistic event with:
1. A compelling title (what's happening)
2. Vivid description (first-person urgency, consequences clear)
3. 3 meaningful options for the PM (no obviously "correct" choice)
4. Entity's preferred outcome
5. Consequence if PM doesn't act

OUTPUT FORMAT - Valid JSON only:
{
    "should_trigger": true/false,
    "entity_id": "entity_id",
    "entity_name": "Entity Name",
    "trigger_type": "agenda|objective|threshold|situation",
    "trigger_reason": "Why this is triggering now",
    "title": "Event Title",
    "description": "Detailed description from entity perspective (2-3 sentences)",
    "category": "security|diplomacy|coalition|domestic|economy",
    "urgency": "low|medium|high|critical",
    "options": [
        {"text": "Option 1", "preview": "Consequence hint"},
        {"text": "Option 2", "preview": "Consequence hint"},
        {"text": "Option 3", "preview": "Consequence hint"}
    ],
    "entity_preference": 0,  // Index of option entity wants
    "consequence_if_ignored": "What happens if PM doesn't respond"
}

If no entity should trigger, return: {"should_trigger": false}"""

    def _check_threshold_triggers(
        self,
        entity: Entity,
        world_state: dict[str, Any],
    ) -> Optional[EntityTrigger]:
        """Check if world state thresholds trigger this entity."""

        # Security entities
        if entity.id == "idf":
            # Two-front war risk
            if world_state.get("hezbollah_escalation") == "limited":
                return EntityTrigger(
                    entity_id=entity.id,
                    entity_name=entity.name,
                    trigger_type="threshold",
                    trigger_reason="Hezbollah escalation reaching dangerous levels",
                    urgency="high",
                    priority_score=self._calculate_priority(entity.id, "high"),
                )
            # Weapons shortage
            if world_state.get("weapon_stockpile", 100) < 30:
                return EntityTrigger(
                    entity_id=entity.id,
                    entity_name=entity.name,
                    trigger_type="threshold",
                    trigger_reason="Critical weapons shortage",
                    urgency="critical",
                    priority_score=self._calculate_priority(entity.id, "critical"),
                )
            # High casualties
            if world_state.get("soldiers_kia", 0) > 100:
                return EntityTrigger(
                    entity_id=entity.id,
                    entity_name=entity.name,
                    trigger_type="threshold",
                    trigger_reason="Significant military casualties mounting",
                    urgency="high",
                    priority_score=self._calculate_priority(entity.id, "high"),
                )

        # Hostile entities
        if entity.id == "hamas":
            # If ground invasion started, Hamas may escalate
            if world_state.get("ground_invasion", False):
                invasion_day = world_state.get("day", 1) - world_state.get("ground_invasion_day", 0)
                if invasion_day > 0 and invasion_day % 7 == 0:  # Weekly escalation
                    return EntityTrigger(
                        entity_id=entity.id,
                        entity_name=entity.name,
                        trigger_type="threshold",
                        trigger_reason=f"Ground invasion day {invasion_day} - Hamas responds",
                        urgency="critical",
                        priority_score=self._calculate_priority(entity.id, "critical"),
                    )
            # Hostage pressure
            hostages = world_state.get("hostages_held", 0)
            if hostages > 200:
                return EntityTrigger(
                    entity_id=entity.id,
                    entity_name=entity.name,
                    trigger_type="objective",
                    trigger_reason="Hamas leveraging large hostage count",
                    urgency="high",
                    priority_score=self._calculate_priority(entity.id, "high"),
                )

        if entity.id == "hezbollah":
            # If IDF is stretched, Hezbollah may escalate
            morale = world_state.get("idf_morale", 100)
            if morale < 60:
                return EntityTrigger(
                    entity_id=entity.id,
                    entity_name=entity.name,
                    trigger_type="threshold",
                    trigger_reason="IDF stretched thin - opportunity for escalation",
                    urgency="high",
                    priority_score=self._calculate_priority(entity.id, "high"),
                )

        # USA
        if entity.id == "usa":
            # Ground invasion extended
            if world_state.get("ground_invasion", False):
                invasion_day = world_state.get("day", 1) - world_state.get("ground_invasion_day", 0)
                if invasion_day > 7 and invasion_day % 7 == 0:
                    return EntityTrigger(
                        entity_id=entity.id,
                        entity_name=entity.name,
                        trigger_type="threshold",
                        trigger_reason=f"Ground invasion week {invasion_day // 7} - humanitarian concerns",
                        urgency="high",
                        priority_score=self._calculate_priority(entity.id, "high"),
                    )
            # US stance dropping
            us_stance = world_state.get("us_stance", 80)
            if us_stance < 50:
                return EntityTrigger(
                    entity_id=entity.id,
                    entity_name=entity.name,
                    trigger_type="threshold",
                    trigger_reason="US relationship deteriorating significantly",
                    urgency="critical",
                    priority_score=self._calculate_priority(entity.id, "critical"),
                )

        # Coalition parties
        if entity.type == EntityType.POLITICAL and entity.in_coalition:
            coalition_margin = world_state.get("coalition_margin", 3)
            party_satisfaction = world_state.get("party_satisfaction", {})
            satisfaction = party_satisfaction.get(entity.id, 50)

            if coalition_margin < 3 and satisfaction < 40:
                return EntityTrigger(
                    entity_id=entity.id,
                    entity_name=entity.name,
                    trigger_type="threshold",
                    trigger_reason="Coalition fragile and party unsatisfied",
                    urgency="high",
                    priority_score=self._calculate_priority(entity.id, "high"),
                )

        # Opposition
        if entity.type == EntityType.POLITICAL and entity.in_coalition is False:
            approval = world_state.get("approval", 50)
            if approval < 35:
                return EntityTrigger(
                    entity_id=entity.id,
                    entity_name=entity.name,
                    trigger_type="threshold",
                    trigger_reason="PM approval critically low - political opportunity",
                    urgency="medium",
                    priority_score=self._calculate_priority(entity.id, "medium"),
                )

        return None

    def _check_situation_triggers(
        self,
        entity: Entity,
        situations: list[Any],
        current_day: int,
    ) -> Optional[EntityTrigger]:
        """Check if active situations trigger this entity."""
        for situation in situations:
            # Check if entity is source of situation
            source = getattr(situation, 'source_entity', None)
            if source != entity.id:
                continue

            # Check deadline approaching
            deadline = getattr(situation, 'deadline_day', None)
            if deadline:
                days_left = deadline - current_day
                if days_left <= 2 and days_left > 0:
                    return EntityTrigger(
                        entity_id=entity.id,
                        entity_name=entity.name,
                        trigger_type="situation",
                        trigger_reason=f"Deadline for '{situation.title}' in {days_left} days",
                        urgency="critical",
                        priority_score=self._calculate_priority(entity.id, "critical"),
                    )

            # Check escalation status
            status = getattr(situation, 'status', None)
            if status and status.value == "escalating":
                return EntityTrigger(
                    entity_id=entity.id,
                    entity_name=entity.name,
                    trigger_type="situation",
                    trigger_reason=f"Situation '{situation.title}' is escalating",
                    urgency="high",
                    priority_score=self._calculate_priority(entity.id, "high"),
                )

        return None

    def _calculate_priority(self, entity_id: str, urgency: str) -> float:
        """Calculate priority score for an entity trigger."""
        base = ENTITY_PRIORITY.get(entity_id, 1)
        multiplier = URGENCY_MULTIPLIER.get(urgency, 1.0)
        return base * multiplier

    def _build_triggers_summary(
        self,
        triggers: list[EntityTrigger],
        world_state: dict[str, Any],
    ) -> str:
        """Build summary of triggered entities for Claude."""
        lines = []
        for t in triggers:
            lines.append(f"- {t.entity_name} ({t.entity_id}): {t.trigger_type} - {t.trigger_reason} [urgency: {t.urgency}]")
        return "\n".join(lines) if lines else "No triggers detected."

    async def check_entity_initiatives(
        self,
        entities: list[Entity],
        world_state: dict[str, Any],
        active_situations: list[Any],
    ) -> Optional[EntityInitiatedEvent]:
        """
        Check if any entity should initiate an event.
        Returns the highest-priority entity event, or None.
        """
        current_day = world_state.get("day", 1)

        # Skip on day 1 - let the hardcoded initial event play
        if current_day == 1:
            return None

        # Collect all triggers
        triggers: list[EntityTrigger] = []

        for entity in entities:
            # Check threshold triggers
            threshold_trigger = self._check_threshold_triggers(entity, world_state)
            if threshold_trigger:
                triggers.append(threshold_trigger)

            # Check situation triggers
            situation_trigger = self._check_situation_triggers(
                entity, active_situations, current_day
            )
            if situation_trigger:
                triggers.append(situation_trigger)

        if not triggers:
            return None

        # Sort by priority (highest first)
        triggers.sort(key=lambda t: t.priority_score, reverse=True)

        # Take top trigger (or could do probabilistic selection)
        top_trigger = triggers[0]

        # Get the entity for context
        entity = next((e for e in entities if e.id == top_trigger.entity_id), None)
        if not entity:
            return None

        # Ask Claude to generate the event
        return await self._generate_entity_event(top_trigger, entity, world_state)

    async def _generate_entity_event(
        self,
        trigger: EntityTrigger,
        entity: Entity,
        world_state: dict[str, Any],
    ) -> Optional[EntityInitiatedEvent]:
        """Use Claude to generate a detailed entity-initiated event."""

        prompt = f"""TRIGGERED ENTITY: {entity.name} ({entity.id})
Type: {entity.type.value} / {entity.category.value}

ENTITY PROFILE:
Agenda: {entity.agenda}
Objectives: {'; '.join(entity.objectives[:3])}
Guardrails: {'; '.join(entity.guardrails[:2])}

TRIGGER:
Type: {trigger.trigger_type}
Reason: {trigger.trigger_reason}
Urgency: {trigger.urgency}

CURRENT WORLD STATE:
Day: {world_state.get('day', 1)}
PM Approval: {world_state.get('approval', 50)}%
Hostages Held: {world_state.get('hostages_held', 0)}
Coalition Margin: {world_state.get('coalition_margin', 3)} seats
Ground Invasion: {'Yes' if world_state.get('ground_invasion') else 'No'}
US Stance: {world_state.get('us_stance', 80)}/100
IDF Morale: {world_state.get('idf_morale', 80)}/100

Generate an event that {entity.name} initiates based on this trigger.
The event should feel like {entity.name} is taking action to advance their agenda.
Make it dramatic and consequential - this entity is forcing the PM to respond.

Respond with JSON only:"""

        response = await self._call_claude(
            prompt,
            max_tokens=1024,
            temperature=0.8,
            metadata={"entity_id": entity.id, "trigger_type": trigger.trigger_type},
        )

        return self._parse_entity_event(response)

    def _parse_entity_event(self, response: str) -> Optional[EntityInitiatedEvent]:
        """Parse Claude's response into an EntityInitiatedEvent."""
        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                data = json.loads(response[json_start:json_end])
            else:
                return None
        except json.JSONDecodeError:
            return None

        if not data.get("should_trigger", True):
            return None

        # Build options
        options = []
        for opt_data in data.get("options", []):
            options.append(EventOption(
                text=opt_data.get("text", "Unknown option"),
                preview=opt_data.get("preview"),
            ))

        if len(options) < 2:
            # Fallback options
            options = [
                EventOption(text="Accept the demand", preview="Compliance"),
                EventOption(text="Negotiate terms", preview="Delay"),
                EventOption(text="Refuse outright", preview="Confrontation"),
            ]

        return EntityInitiatedEvent(
            entity_id=data.get("entity_id", "unknown"),
            entity_name=data.get("entity_name", "Unknown"),
            trigger_type=data.get("trigger_type", "threshold"),
            trigger_reason=data.get("trigger_reason", "Conditions triggered action"),
            title=data.get("title", "Entity Action Required"),
            description=data.get("description", "An entity requires your attention."),
            category=data.get("category", "domestic"),
            urgency=data.get("urgency", "medium"),
            options=options,
            entity_preference=data.get("entity_preference"),
            consequence_if_ignored=data.get("consequence_if_ignored"),
        )
