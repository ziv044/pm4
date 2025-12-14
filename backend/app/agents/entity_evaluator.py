"""Entity Evaluator Agent - evaluates all entities' reactions to events."""

import json
from typing import Any

from app.agents.base import BaseAgent
from app.entities.models import (
    Entity,
    EntityAction,
    EntityEvaluation,
    ActionType,
)
from app.models.events import GameEvent


class EntityEvaluatorAgent(BaseAgent):
    """
    Agent that evaluates how all entities react to an event.
    Uses a single batched Claude call for efficiency.
    """

    @property
    def system_prompt(self) -> str:
        return """You are the World Simulator for PM4, an Israel Prime Minister simulator set during the October 7, 2023 crisis and its aftermath.

You simulate how multiple autonomous entities (IDF, Mossad, Hamas, political parties, USA, media) react to events and situations. Each entity has their own agenda, objectives, guardrails, and capabilities.

CRITICAL RULES:
1. Each entity acts according to THEIR interests, not the PM's
2. Entities respect their guardrails (things they won't do)
3. Entities only use tools they possess
4. Not every entity reacts to every event - check relevance first
5. Entities may have conflicting interests
6. Political entities consider coalition stability and electoral implications
7. Hostile entities (Hamas) actively work against Israel
8. Allied entities (USA) support but may have conditions

ACTION TYPES - Entities can:
- "request": Ask the PM politely (requires_response: true)
- "demand": Strongly request with implicit consequences (requires_response: true)
- "inform": Share intel or information (requires_response: false) - NOTIFICATION ONLY
- "threaten": Coalition/foreign threat of consequences (requires_response: true usually)
- "support": Publicly or privately support (requires_response: false) - NOTIFICATION
- "oppose": Publicly or privately oppose (requires_response: false) - NOTIFICATION
- "execute": Take independent action in the world (requires_response: false) - NOTIFICATION

IMPORTANT: Many entity actions are NOTIFICATIONS only, NOT requiring PM response:
- Security forces briefing the PM on operations they've started
- Media reporting on the situation (not asking for comment)
- Parties making public statements
- Hostile entities taking actions in Gaza
- Allies making announcements

Only set requires_response: true when the entity EXPLICITLY needs a PM decision.

For security events: Security forces and hostile entities are highly relevant
For political events: Coalition parties and opposition are highly relevant
For diplomatic events: USA and foreign entities are highly relevant

OUTPUT FORMAT - Respond with valid JSON only:
{
  "entity_id": {
    "relevance": 0.0-1.0,
    "threat_level": 0.0-1.0,
    "opportunity_level": 0.0-1.0,
    "reasoning": "Brief explanation",
    "actions": [
      {
        "action_type": "request|demand|inform|threaten|support|oppose|execute",
        "tool_used": "tool_name",
        "target": "pm|public|entity|world",
        "message": "What they say/do",
        "urgency": "low|medium|high|critical",
        "requires_response": true|false
      }
    ],
    "stance_change": -10 to +10
  }
}

Only include entities with relevance > 0.3"""

    async def evaluate_entities(
        self,
        event: GameEvent,
        entities: list[Entity],
        world_state: dict[str, Any],
    ) -> dict[str, EntityEvaluation]:
        """
        Evaluate all entities' reactions to an event in a single Claude call.
        """
        entity_summaries = self._build_entity_summaries(entities)
        world_context = self._format_world_context(world_state)

        prompt = f"""CURRENT SITUATION:
{world_context}

EVENT TO EVALUATE:
Title: {event.title}
Category: {event.category}
Urgency: {event.urgency}
Description: {event.description}

ACTIVE ENTITIES:
{entity_summaries}

Evaluate each entity's reaction to this event. Consider:
1. How relevant is this to their agenda and objectives?
2. Is this a threat or opportunity for them?
3. What action (if any) do they take?
4. Do they need the PM to respond?
5. Does this change their stance toward the PM?

Respond with JSON mapping entity_id to evaluation:"""

        response = await self._call_claude(prompt, max_tokens=4096, temperature=0.7)
        return self._parse_evaluations(response, entities)

    async def evaluate_pm_decision(
        self,
        event: GameEvent,
        decision: str,
        entities: list[Entity],
        world_state: dict[str, Any],
    ) -> dict[str, EntityEvaluation]:
        """
        Evaluate how entities react to the PM's decision.
        """
        entity_summaries = self._build_entity_summaries(entities)
        world_context = self._format_world_context(world_state)

        prompt = f"""CURRENT SITUATION:
{world_context}

THE EVENT WAS:
Title: {event.title}
Category: {event.category}
Description: {event.description}

THE PM DECIDED:
{decision}

ACTIVE ENTITIES:
{entity_summaries}

How does each entity react to this decision? Consider:
1. Does this help or hurt their interests?
2. Do they publicly support or oppose?
3. What follow-up actions do they take?
4. How does this change their stance toward the PM?

Respond with JSON mapping entity_id to reaction:"""

        response = await self._call_claude(prompt, max_tokens=4096, temperature=0.7)
        return self._parse_evaluations(response, entities)

    def _build_entity_summaries(self, entities: list[Entity]) -> str:
        """Build token-efficient entity summaries."""
        summaries = []

        for e in entities:
            tools_str = ", ".join(t.name for t in e.tools[:5])  # Limit to 5 tools

            summary = f"""[{e.id}] {e.name} ({e.type.value}/{e.category.value})
Stance toward PM: {e.stance_toward_pm}/100
Agenda: {e.agenda}
Goals: {'; '.join(e.objectives[:3])}
Won't: {'; '.join(e.guardrails[:2])}
Tools: {tools_str}"""

            if e.mandates:
                coalition_status = "Coalition" if e.in_coalition else "Opposition"
                summary += f"\nMandates: {e.mandates} ({coalition_status})"

            if e.leaders:
                summary += f"\nLeaders: {', '.join(e.leaders[:2])}"

            summaries.append(summary)

        return "\n\n".join(summaries)

    def _format_world_context(self, world_state: dict[str, Any]) -> str:
        """Format world state for prompt."""
        lines = []

        # Add war context at the top
        crisis_type = world_state.get("crisis_type")
        if crisis_type == "hamas_attack":
            lines.append("=== OCTOBER 7, 2023 - ISRAEL AT WAR ===")
            lines.append("Hamas launched a massive surprise attack on southern Israel.")
            lines.append("Thousands of terrorists breached the border, massacred 1,400+ civilians,")
            lines.append("and kidnapped 251 hostages to Gaza. Israel has declared war.")
            lines.append("")

        lines.extend([
            f"Day {world_state.get('day', 1)} since attack",
            f"PM Approval: {world_state.get('approval', 50)}%",
            f"Budget: {world_state.get('budget', 100)}B NIS",
        ])

        hostages = world_state.get("hostages_held", 0)
        if hostages > 0:
            lines.append(f"Hostages still held in Gaza: {hostages}")

        if world_state.get("crisis_mode"):
            lines.append("STATUS: CRISIS MODE ACTIVE")

        if world_state.get("active_situations"):
            lines.append("Active situations:")
            for situation in world_state["active_situations"][:3]:
                lines.append(f"  - {situation}")

        if world_state.get("recent_decisions"):
            lines.append("Recent PM decisions:")
            for decision in world_state["recent_decisions"][:2]:
                lines.append(f"  - {decision}")

        return "\n".join(lines)

    def _parse_evaluations(
        self,
        response: str,
        entities: list[Entity],
    ) -> dict[str, EntityEvaluation]:
        """Parse Claude's JSON response into EntityEvaluation objects."""
        evaluations = {}

        try:
            # Extract JSON from response
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                data = json.loads(json_str)
            else:
                return evaluations
        except json.JSONDecodeError:
            return evaluations

        entity_lookup = {e.id: e for e in entities}

        for entity_id, eval_data in data.items():
            if entity_id not in entity_lookup:
                continue

            entity = entity_lookup[entity_id]

            # Parse actions
            actions = []
            for action_data in eval_data.get("actions", []):
                # Validate tool exists
                tool_name = action_data.get("tool_used", "")
                if not entity.has_tool(tool_name):
                    continue

                try:
                    action = EntityAction(
                        entity_id=entity_id,
                        action_type=ActionType(action_data.get("action_type", "inform")),
                        tool_used=tool_name,
                        target=action_data.get("target", "pm"),
                        message=action_data.get("message", ""),
                        urgency=action_data.get("urgency", "medium"),
                        requires_response=action_data.get("requires_response", False),
                    )
                    actions.append(action)
                except (ValueError, KeyError):
                    continue

            # Clamp stance change
            stance_change = max(-10, min(10, eval_data.get("stance_change", 0)))

            evaluation = EntityEvaluation(
                entity_id=entity_id,
                relevance=float(eval_data.get("relevance", 0)),
                threat_level=float(eval_data.get("threat_level", 0)),
                opportunity_level=float(eval_data.get("opportunity_level", 0)),
                reasoning=eval_data.get("reasoning", ""),
                actions=actions,
                stance_change=stance_change,
            )
            evaluations[entity_id] = evaluation

        return evaluations
