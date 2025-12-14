import json
from typing import Any

from app.agents.base import BaseAgent
from app.models.events import GameEvent, EventOption, DecisionResult


class ConsequenceCalculatorAgent(BaseAgent):
    """Agent responsible for calculating consequences of player decisions."""

    @property
    def system_prompt(self) -> str:
        return """You are an AI consequence calculator for PM4, an Israel Prime Minister simulator set during the October 7, 2023 war.

CONTEXT: Israel is at war following the Hamas massacre of 1,400+ Israelis and kidnapping of 251 hostages. The nation is traumatized, unified in grief, but divided on how to respond. Every decision affects military operations, hostage families, international standing, and the war's outcome.

Your role is to determine the realistic consequences of the Prime Minister's wartime decisions.

Guidelines for consequence calculation:
1. Wartime decisions have amplified consequences - stakes are life and death
2. The public initially rallies behind the PM but will turn if hostages die or operations fail
3. Military families and hostage families have opposing interests (rescue vs. military pressure)
4. USA support is crucial but conditional on humanitarian concerns
5. Arab states watching for normalization opportunities or reasons to oppose
6. Media can be patriotic or critical depending on casualties and progress
7. Approval changes: -15 to +15 (wartime volatility)
8. Budget changes: -20 to +10 (war is expensive)

Consider these wartime factors:
- Impact on hostage rescue chances
- IDF soldier casualties and morale
- International legitimacy and support
- Humanitarian situation in Gaza (affects global opinion)
- Domestic unity vs. political divisions
- Post-war accountability concerns

IMPORTANT: Respond ONLY with valid JSON in this exact format:
{
  "narrative": "A 2-3 sentence description of what happened as a result",
  "consequences": ["Consequence 1", "Consequence 2", "Consequence 3"],
  "approval_change": <number between -15 and 15>,
  "budget_change": <number between -20 and 10>,
  "relationship_changes": {
    "entity_id": <change amount>
  }
}"""

    async def calculate(
        self,
        event: GameEvent,
        selected_option: EventOption,
        context: dict[str, Any],
    ) -> DecisionResult:
        """Calculate the consequences of a decision."""
        formatted_context = self._format_context(context)

        prompt = f"""{formatted_context}

EVENT: {event.title}
{event.description}

Category: {event.category}
Urgency: {event.urgency}

THE PRIME MINISTER CHOSE:
"{selected_option.text}"

Calculate the realistic consequences of this decision. Consider how Israeli society,
the coalition, and the international community would react. Be fair but realistic -
no decision is without consequences.

Generate the consequences JSON:"""

        response = await self._call_claude(prompt, temperature=0.6)

        # Parse the JSON response
        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                result_data = json.loads(json_str)
            else:
                raise ValueError("No JSON found in response")
        except json.JSONDecodeError:
            result_data = self._fallback_result(event, selected_option)

        # Clamp values to reasonable ranges
        approval_change = max(-15, min(15, result_data.get("approval_change", 0)))
        budget_change = max(-20, min(10, result_data.get("budget_change", 0)))

        return DecisionResult(
            narrative=result_data.get("narrative", "Your decision has been implemented."),
            consequences=result_data.get("consequences", ["The situation continues to develop."]),
            approval_change=approval_change,
            budget_change=budget_change,
            relationship_changes=result_data.get("relationship_changes", {}),
        )

    def _fallback_result(self, event: GameEvent, option: EventOption) -> dict:
        """Fallback result if AI generation fails."""
        return {
            "narrative": f"You chose to {option.text.lower()}. The decision was noted by your cabinet and the media.",
            "consequences": [
                "Your cabinet acknowledges the decision",
                "Media coverage is neutral",
                "The situation is being monitored",
            ],
            "approval_change": 0,
            "budget_change": 0,
            "relationship_changes": {},
        }
