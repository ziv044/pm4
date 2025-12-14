import json
import uuid
from typing import Any, Optional

from app.agents.base import BaseAgent
from app.models.events import GameEvent, EventOption
from app.game.scenario_manager import (
    ScenarioManager,
    ScenarioTrigger,
    EventCategory,
    map_category_to_event_category,
)


class EventGeneratorAgent(BaseAgent):
    """Agent responsible for generating dynamic game events."""

    def __init__(self, scenario_manager: Optional[ScenarioManager] = None):
        super().__init__()
        self.scenario_manager = scenario_manager or ScenarioManager()

    @property
    def system_prompt(self) -> str:
        return """You are an AI game master for PM4, an Israel Prime Minister simulator game.

SETTING: The game begins on October 7, 2023. Hamas has launched a devastating surprise attack on Israel - the deadliest day in the nation's history. Over 1,400 Israelis were massacred and 251 hostages were taken to Gaza. Israel has declared war.

Your role is to generate realistic, engaging events that the player (as Prime Minister) must respond to during this crisis.

Guidelines for event generation:
1. Events should reflect the reality of wartime Israel - military operations, hostage negotiations, international pressure, domestic unity and tensions, economic strain
2. Early game events should focus on the immediate crisis: IDF mobilization, securing borders, hostage situation, international support
3. Later events can include: ground invasion decisions, humanitarian concerns, coalition pressures, ceasefire negotiations
4. Every decision has trade-offs - hawkish vs dovish approaches both have consequences
5. Consider the ongoing hostage crisis in every security decision
6. International actors (USA, UN, Arab states) react to Israeli actions

Categories:
- security: Military operations, Gaza invasion, hostage rescue, border defense
- economy: War funding, reserve mobilization impact, international aid
- diplomacy: US relations, UN pressure, hostage negotiations, Arab states
- domestic: Evacuee crisis, protests, national unity, bereaved families
- coalition: War cabinet decisions, political unity, post-war accountability

Urgency levels:
- low: Can be addressed over time
- medium: Needs attention soon
- high: Requires immediate response
- critical: Emergency - lives at stake

IMPORTANT: Respond ONLY with valid JSON in this exact format:
{
  "title": "Event Title",
  "description": "Detailed description of the situation (2-3 sentences)",
  "category": "security|economy|diplomacy|domestic|coalition",
  "urgency": "low|medium|high|critical",
  "options": [
    {"text": "Option 1 description", "preview": "Brief hint of consequences"},
    {"text": "Option 2 description", "preview": "Brief hint of consequences"},
    {"text": "Option 3 description", "preview": "Brief hint of consequences"}
  ]
}"""

    async def generate(self, context: dict[str, Any]) -> GameEvent:
        """Generate a new event based on current game context."""
        formatted_context = self._format_context(context)

        # Get scenario hints from manager
        current_day = context.get("day", 1)
        world_state = context.get("world_state", {})
        if not world_state:
            world_state = {
                "approval": context.get("approval", 50),
                "budget": context.get("budget", 100),
                "coalition_seats": context.get("coalition_seats", 64),
                "hostages_held": context.get("hostages_held", 0),
            }

        hints = self.scenario_manager.get_next_scenario_hint(current_day, world_state)

        # Build scenario guidance
        scenario_guidance = self._build_scenario_guidance(hints)

        prompt = f"""{formatted_context}

{scenario_guidance}

Based on this game state and guidance, generate the next wartime event for the Prime Minister to handle.
In the early days of the war (days 1-14), prioritize SECURITY and MILITARY events - the hostage crisis and IDF operations should dominate.
Consider the recent events and decisions to create a coherent narrative.
The event should be challenging but fair, with no clearly "correct" answer.

Generate a JSON event now:"""

        response = await self._call_claude(prompt, temperature=0.8)

        # Record the generated category for anti-repetition
        self._record_generated_event(response, hints)

        # Parse the JSON response
        try:
            # Find JSON in response (in case there's extra text)
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                event_data = json.loads(json_str)
            else:
                raise ValueError("No JSON found in response")
        except json.JSONDecodeError as e:
            # Fallback event if parsing fails
            event_data = self._fallback_event()

        # Build the event model
        options = [
            EventOption(
                id=str(uuid.uuid4()),
                text=opt.get("text", "Unknown option"),
                preview=opt.get("preview"),
            )
            for opt in event_data.get("options", [])
        ]

        if len(options) < 2:
            options = self._fallback_options()

        return GameEvent(
            id=str(uuid.uuid4()),
            title=event_data.get("title", "Urgent Matter"),
            description=event_data.get("description", "An urgent matter requires your attention."),
            options=options,
            urgency=event_data.get("urgency", "medium"),
            category=event_data.get("category", "domestic"),
        )

    def _fallback_event(self) -> dict:
        """Fallback event if AI generation fails."""
        return {
            "title": "Cabinet Meeting Required",
            "description": "Your cabinet is requesting an emergency meeting to discuss pressing matters. Several ministers have concerns they wish to raise.",
            "category": "coalition",
            "urgency": "medium",
            "options": [
                {"text": "Hold the meeting immediately", "preview": "Shows leadership"},
                {"text": "Delay until you gather more information", "preview": "May frustrate ministers"},
                {"text": "Send your deputy to handle it", "preview": "Saves time but may seem dismissive"},
            ],
        }

    def _fallback_options(self) -> list[EventOption]:
        """Fallback options if parsing fails."""
        return [
            EventOption(text="Take decisive action", preview="Bold but risky"),
            EventOption(text="Proceed cautiously", preview="Safe but slow"),
            EventOption(text="Defer the decision", preview="Buys time"),
        ]

    def _build_scenario_guidance(self, hints: dict[str, Any]) -> str:
        """Build scenario guidance for the prompt based on hints."""
        lines = ["SCENARIO GUIDANCE:"]

        # If there's a triggered scenario, use it
        triggered: Optional[ScenarioTrigger] = hints.get("triggered_scenario")
        if triggered:
            lines.append(f"\n*** IMPORTANT: Generate this specific scenario ***")
            lines.append(f"Title: {triggered.title}")
            lines.append(f"Description: {triggered.description}")
            lines.append(f"Category: {map_category_to_event_category(triggered.category)}")
            lines.append("This is a key narrative moment - make it impactful.")
            return "\n".join(lines)

        # Otherwise, provide category guidance
        suggested = hints.get("suggested_category")
        if suggested:
            lines.append(f"Suggested focus: {suggested.value.replace('_', ' ').title()}")

        # Recurring template if available
        template = hints.get("recurring_template")
        if template:
            lines.append(f"\nConsider this scenario framework:")
            lines.append(f"  Title idea: {template.get('title', '')}")
            lines.append(f"  Description idea: {template.get('description', '')}")
            lines.append("(You can modify these or create something similar)")

        # Categories to avoid
        avoid = hints.get("avoid_categories", [])
        if avoid:
            avoid_str = ", ".join(c.value.replace("_", " ") for c in avoid)
            lines.append(f"\nAvoid: {avoid_str} (these have appeared recently)")

        # Context notes
        notes = hints.get("context_notes", [])
        if notes:
            lines.append("\nContext notes:")
            for note in notes:
                lines.append(f"  - {note}")

        return "\n".join(lines)

    def _record_generated_event(self, response: str, hints: dict[str, Any]) -> None:
        """Record the generated event for anti-repetition tracking."""
        triggered: Optional[ScenarioTrigger] = hints.get("triggered_scenario")

        if triggered:
            # Record the triggered scenario
            self.scenario_manager.record_event(triggered.category, triggered.id)
        else:
            # Try to extract category from response
            try:
                json_start = response.find("{")
                json_end = response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    data = json.loads(response[json_start:json_end])
                    category_str = data.get("category", "domestic")
                    # Map back to EventCategory
                    category_map = {
                        "security": EventCategory.MILITARY_CRISIS,
                        "economy": EventCategory.DOMESTIC_UNREST,
                        "diplomacy": EventCategory.INTERNATIONAL_PRESSURE,
                        "domestic": EventCategory.DOMESTIC_UNREST,
                        "coalition": EventCategory.COALITION_POLITICS,
                    }
                    category = category_map.get(category_str, EventCategory.DOMESTIC_UNREST)
                    self.scenario_manager.record_event(category)
            except (json.JSONDecodeError, KeyError):
                pass
