from abc import ABC, abstractmethod
from typing import Any, Optional
import time
import anthropic

from app.config import get_settings
from app.utils.llm_logger import get_logger


class BaseAgent(ABC):
    """Base class for all Claude-powered agents."""

    def __init__(self):
        settings = get_settings()
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.claude_model

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """System prompt that defines the agent's role and behavior."""
        pass

    @property
    def agent_name(self) -> str:
        """Return the agent's class name for logging."""
        return self.__class__.__name__

    async def _call_claude(
        self,
        user_message: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        metadata: Optional[dict] = None,
    ) -> str:
        """Make a call to Claude API with logging."""
        start_time = time.time()
        prompt_chars = len(user_message)
        system_chars = len(self.system_prompt)
        print(f"  [LLM] {self.agent_name} calling Claude...")
        print(f"  [LLM]   Model: {self.model}")
        print(f"  [LLM]   Prompt: {prompt_chars:,} chars, System: {system_chars:,} chars")
        print(f"  [LLM]   max_tokens={max_tokens}, temperature={temperature}")

        message = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=self.system_prompt,
            messages=[{"role": "user", "content": user_message}],
            temperature=temperature,
        )

        duration_ms = (time.time() - start_time) * 1000
        response_text = message.content[0].text
        print(f"  [LLM] {self.agent_name} completed in {duration_ms:.0f}ms")
        print(f"  [LLM]   Tokens: {message.usage.input_tokens} in, {message.usage.output_tokens} out")

        # Log the call
        logger = get_logger()
        if logger:
            logger.log_call(
                agent_name=self.agent_name,
                prompt=user_message,
                response=response_text,
                model=self.model,
                tokens_in=message.usage.input_tokens,
                tokens_out=message.usage.output_tokens,
                temperature=temperature,
                duration_ms=duration_ms,
                metadata=metadata,
            )

        return response_text

    def _format_context(self, context: dict[str, Any]) -> str:
        """Format game context for inclusion in prompts."""
        # Build war context header
        war_context = ""
        crisis_type = context.get('crisis_type')
        if crisis_type == "hamas_attack":
            hostages_held = context.get('hostages_held', 251)
            hostages_rescued = context.get('hostages_rescued', 0)
            hostages_deceased = context.get('hostages_deceased', 0)
            war_context = f"""
=== OCTOBER 7, 2023 - ISRAEL AT WAR ===
Hamas launched a massive surprise attack on southern Israel on October 7, 2023.
Thousands of terrorists breached the border fence, massacred 1,400+ civilians,
and kidnapped 251 hostages to Gaza. Israel has declared war on Hamas.

HOSTAGE STATUS:
- Held in Gaza: {hostages_held}
- Rescued/Released: {hostages_rescued}
- Confirmed Dead: {hostages_deceased}
"""

        # Coalition status
        coalition_info = ""
        coalition_seats = context.get('coalition_seats', 64)
        coalition_majority = context.get('coalition_majority', True)
        coalition_margin = context.get('coalition_margin', 3)
        coalition_status = "STABLE" if coalition_majority else "⚠️ NO MAJORITY - GOVERNMENT AT RISK"
        coalition_info = f"""
COALITION STATUS: {coalition_status}
- Coalition Seats: {coalition_seats}/120 (need 61 for majority)
- Majority Margin: {'+' if coalition_margin > 0 else ''}{coalition_margin} seats
"""

        # Military status
        military_info = ""
        ground_invasion = context.get('ground_invasion', False)
        idf_morale = context.get('idf_morale', 70)
        soldiers_kia = context.get('soldiers_kia', 0)
        military_info = f"""
MILITARY STATUS:
- Ground Operation: {'ACTIVE' if ground_invasion else 'Not yet launched'}
- IDF Morale: {idf_morale}%
- Soldiers KIA: {soldiers_kia}
"""

        # Resources
        resources_info = ""
        weapon_stockpile = context.get('weapon_stockpile', 100)
        us_weapons_flowing = context.get('us_weapons_flowing', True)
        resources_info = f"""
RESOURCES:
- Weapon Stockpile: {weapon_stockpile}%
- US Weapons Supply: {'FLOWING' if us_weapons_flowing else '⚠️ SUSPENDED'}
- Budget: {context.get('budget', 100)}B NIS
"""

        # International relations
        international_info = ""
        us_stance = context.get('us_stance', 85)
        us_status = "Strong Support" if us_stance >= 70 else "Supportive" if us_stance >= 50 else "Concerned" if us_stance >= 30 else "⚠️ HOSTILE"
        international_info = f"""
INTERNATIONAL:
- US Stance: {us_stance}/100 ({us_status})
"""

        # Build active situations
        situations = ""
        if context.get('active_situations'):
            situations = "\nACTIVE SITUATIONS:\n"
            for s in context.get('active_situations', [])[:5]:
                if isinstance(s, dict):
                    severity = s.get('severity', 'medium')
                    icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(severity, "⚪")
                    title = s.get('title', s.get('description', str(s)))
                    deadline = f" [Deadline: Day {s.get('deadline_day')}]" if s.get('deadline_day') else ""
                    situations += f"{icon} {title}{deadline}\n"
                else:
                    situations += f"- {s}\n"

        # Active operations
        operations = ""
        if context.get('active_operations'):
            operations = "\nMILITARY OPERATIONS:\n"
            for op in context.get('active_operations', [])[:3]:
                if isinstance(op, dict):
                    progress = int(op.get('progress', 0) * 100)
                    operations += f"- {op.get('name', 'Operation')}: {progress}% complete\n"

        # Regions summary (just contested areas)
        regions = ""
        if context.get('regions'):
            contested = [r for r in context.get('regions', {}).values()
                        if isinstance(r, dict) and r.get('control') in ['contested', 'hamas']]
            if contested:
                regions = "\nCONTESTED REGIONS:\n"
                for r in contested[:4]:
                    regions += f"- {r.get('name', 'Region')}: {r.get('control', 'unknown')} control\n"

        return f"""{war_context}
{coalition_info}
{military_info}
{resources_info}
{international_info}
Current Game State:
- Prime Minister: {context.get('player_name', 'Unknown')}
- Day {context.get('day', 1)} since attack began
- Public Approval: {context.get('approval', 50)}%
{situations}
{operations}
{regions}
Entity Stances:
{self._format_entity_stances(context.get('entity_stances', {}))}

Recent Events:
{self._format_recent_events(context.get('recent_events', []))}

Recent Decisions:
{self._format_recent_decisions(context.get('recent_decisions', []))}
"""

    def _format_relationships(self, relationships: dict[str, int]) -> str:
        """Format party relationships for prompt."""
        if not relationships:
            return "- No relationship data"

        lines = []
        party_names = {
            "likud": "Likud",
            "yesh_atid": "Yesh Atid",
            "shas": "Shas",
            "labor": "Labor",
            "religious_zionism": "Religious Zionism",
            "united_torah_judaism": "United Torah Judaism",
            "meretz": "Meretz",
            "joint_list": "Joint List",
            "yisrael_beiteinu": "Yisrael Beiteinu",
            "new_hope": "New Hope",
        }
        for party_id, standing in relationships.items():
            name = party_names.get(party_id, party_id)
            lines.append(f"- {name}: {standing}/100")
        return "\n".join(lines)

    def _format_recent_events(self, events: list[dict]) -> str:
        """Format recent events for prompt."""
        if not events:
            return "- No recent events"

        lines = []
        for event in events[-3:]:
            lines.append(f"- {event.get('title', 'Unknown event')}")
        return "\n".join(lines)

    def _format_recent_decisions(self, decisions: list[dict]) -> str:
        """Format recent decisions for prompt."""
        if not decisions:
            return "- No recent decisions"

        lines = []
        for decision in decisions[-3:]:
            result = decision.get("result", {})
            lines.append(f"- Day {decision.get('day', '?')}: {result.get('narrative', 'Unknown decision')[:100]}...")
        return "\n".join(lines)

    def _format_entity_stances(self, stances: dict[str, int]) -> str:
        """Format entity stances for prompt."""
        if not stances:
            return "- No entity stance data"

        entity_names = {
            "idf": "IDF (Military)",
            "mossad": "Mossad (Intelligence)",
            "shabak": "Shin Bet (Security)",
            "usa": "United States",
            "hamas": "Hamas (Hostile)",
            "likud": "Likud Party",
            "yesh_atid": "Yesh Atid",
            "media": "Israeli Media",
        }

        lines = []
        for entity_id, stance in list(stances.items())[:8]:  # Limit to 8 most important
            name = entity_names.get(entity_id, entity_id)
            if stance < 30:
                status = "Hostile"
            elif stance < 45:
                status = "Critical"
            elif stance < 55:
                status = "Neutral"
            elif stance < 70:
                status = "Supportive"
            else:
                status = "Strong Ally"
            lines.append(f"- {name}: {stance}/100 ({status})")
        return "\n".join(lines)
