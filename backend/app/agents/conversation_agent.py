"""Conversation Agent - handles PM-entity conversations with refusal logic."""

import json
from typing import Any, Optional

from app.agents.base import BaseAgent
from app.entities.models import Entity, EntityTool
from app.models.conversations import (
    Conversation, ConversationMessage, ConversationStatus,
    ActionRequest, ActionResponse, RefusalReason, MessageTone,
    PM_CONTACTABLE_ENTITIES, PM_NON_CONTACTABLE,
)


class ConversationAgent(BaseAgent):
    """
    Handles multi-turn conversations between PM and entities.
    Implements refusal logic based on entity guardrails, authority, and stance.
    """

    @property
    def system_prompt(self) -> str:
        return """You are simulating an entity (character) in PM4, an Israel Prime Minister simulator during the October 7, 2023 war.

You MUST roleplay as the entity, speaking in first person. Stay completely in character.
Consider the entity's:
- Agenda (their long-term goal)
- Objectives (current priorities)
- Guardrails (things they WILL NOT do under any circumstances)
- Stance toward PM (0-100, affects willingness to cooperate)
- Tools/capabilities (what they CAN actually do)

CRITICAL RULES:
1. If the PM asks for something that violates your guardrails - REFUSE clearly
2. If the PM asks for something you cannot do (no tool/authority) - explain you can't
3. If your stance toward PM is very low (<30) - be reluctant, make demands
4. If the request conflicts with your agenda - negotiate conditions
5. Some actions require multiple parties - indicate if others must agree
6. Be realistic about timelines and consequences

TONE GUIDELINES:
- Security forces: Professional, direct, focused on mission
- Politicians: Political calculation, what's in it for them/their party
- Foreign allies: Diplomatic but with their own interests
- Hostile entities: Cannot be contacted directly (refuse)

OUTPUT FORMAT - Respond with valid JSON:
{
    "response_message": "Your in-character response to the PM",
    "tone": "formal|friendly|hostile|demanding|supportive|informative|threatening",
    "willing_to_help": true|false,
    "refusal_reason": "no_capability|violates_guardrails|low_stance|conflicts_agenda|requires_others|not_authorized|null",
    "conditions": ["condition 1", "condition 2"],  // What you want in return
    "requires_others": ["entity_id1", "entity_id2"],  // Other parties needed
    "action_offered": "What you'll do if conditions met (or null)",
    "stance_change": -5 to +5,  // How this interaction affects your view of PM
    "follow_up_needed": true|false,  // Does PM need to respond?
    "additional_info": "Any extra context you want to share"
}"""

    def check_contactable(self, entity_id: str) -> tuple[bool, str]:
        """Check if PM can contact this entity."""
        if entity_id in PM_NON_CONTACTABLE:
            return False, f"Cannot contact {entity_id} directly. Must use mediators."
        if entity_id not in PM_CONTACTABLE_ENTITIES:
            return False, f"No direct channel to {entity_id}."
        return True, ""

    def check_authority(
        self,
        entity: Entity,
        requested_action: Optional[str],
    ) -> tuple[bool, str, Optional[EntityTool]]:
        """
        Check if entity has authority/capability to do what's requested.
        Returns (has_authority, reason, tool_if_found)
        """
        if not requested_action:
            return True, "", None

        # Find matching tool
        matching_tool = None
        for tool in entity.tools:
            if tool.name.lower() in requested_action.lower() or \
               requested_action.lower() in tool.name.lower() or \
               requested_action.lower() in tool.description.lower():
                matching_tool = tool
                break

        if not matching_tool:
            return False, f"{entity.name} does not have that capability.", None

        return True, "", matching_tool

    def check_guardrails(
        self,
        entity: Entity,
        pm_message: str,
        requested_action: Optional[str],
    ) -> tuple[bool, str]:
        """
        Check if the request violates entity's guardrails.
        Returns (violates, guardrail_violated)
        """
        # This is a simplified check - the AI will do deeper analysis
        message_lower = pm_message.lower() + " " + (requested_action or "").lower()

        # Check each guardrail for obvious violations
        for guardrail in entity.guardrails:
            guardrail_lower = guardrail.lower()

            # Direct contradiction checks
            if "won't" in guardrail_lower or "will not" in guardrail_lower:
                # Extract what they won't do
                if "target civilians" in guardrail_lower and "civilian" in message_lower:
                    if "target" in message_lower or "attack" in message_lower:
                        return True, guardrail

                if "without authorization" in guardrail_lower:
                    # They need authorization - PM providing it is fine
                    continue

        return False, ""

    def check_stance_willingness(
        self,
        entity: Entity,
        stance: int,
    ) -> tuple[bool, str]:
        """
        Check if entity's stance is high enough to cooperate.
        Returns (willing, reason)
        """
        if stance < 20:
            return False, f"{entity.name} is hostile and refuses to cooperate."
        if stance < 30:
            return True, "Very reluctant - will make significant demands."
        if stance < 50:
            return True, "Hesitant - may require some conditions."
        return True, ""

    async def start_conversation(
        self,
        entity: Entity,
        entity_stance: int,
        pm_message: str,
        world_state: dict[str, Any],
        requested_action: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Start a conversation with an entity.
        Returns the entity's response and conversation state.
        """
        # Pre-checks
        contactable, contact_reason = self.check_contactable(entity.id)
        if not contactable:
            return {
                "success": False,
                "error": contact_reason,
                "conversation": None,
            }

        has_authority, auth_reason, tool = self.check_authority(entity, requested_action)
        violates_guardrails, guardrail = self.check_guardrails(entity, pm_message, requested_action)
        willing, stance_reason = self.check_stance_willingness(entity, entity_stance)

        # Build prompt for Claude
        context = self._build_entity_context(entity, entity_stance, world_state)
        pre_check_hints = self._build_pre_check_hints(
            has_authority, auth_reason,
            violates_guardrails, guardrail,
            willing, stance_reason,
        )

        prompt = f"""YOU ARE: {entity.name}

{context}

PRE-CHECK RESULTS (consider these in your response):
{pre_check_hints}

PM MESSAGE:
"{pm_message}"

{f'PM IS REQUESTING: {requested_action}' if requested_action else ''}

Respond as {entity.name}. Stay completely in character.
Consider your agenda, objectives, guardrails, and current stance toward PM.
"""

        response = await self._call_claude(
            prompt,
            max_tokens=1024,
            temperature=0.7,
            metadata={"entity_id": entity.id, "conversation_type": "start"},
        )

        return self._parse_conversation_response(response, entity, pm_message)

    async def continue_conversation(
        self,
        entity: Entity,
        entity_stance: int,
        conversation: Conversation,
        pm_message: str,
        world_state: dict[str, Any],
    ) -> dict[str, Any]:
        """Continue an existing conversation."""
        context = self._build_entity_context(entity, entity_stance, world_state)

        # Build conversation history
        history = "\n".join([
            f"{'PM' if msg.speaker == 'pm' else entity.name}: {msg.message}"
            for msg in conversation.messages[-6:]  # Last 6 messages
        ])

        prompt = f"""YOU ARE: {entity.name}

{context}

CONVERSATION SO FAR:
{history}

PM NOW SAYS:
"{pm_message}"

Continue the conversation as {entity.name}. Stay in character.
"""

        response = await self._call_claude(
            prompt,
            max_tokens=1024,
            temperature=0.7,
            metadata={"entity_id": entity.id, "conversation_id": conversation.id},
        )

        return self._parse_conversation_response(response, entity, pm_message)

    async def evaluate_action_request(
        self,
        entity: Entity,
        entity_stance: int,
        request: ActionRequest,
        world_state: dict[str, Any],
    ) -> ActionResponse:
        """
        Evaluate a direct action request from PM.
        Returns whether entity accepts and under what conditions.
        """
        context = self._build_entity_context(entity, entity_stance, world_state)

        prompt = f"""YOU ARE: {entity.name}

{context}

PM REQUESTS:
Action: {request.requested_action}
Urgency: {request.urgency}
Reason: {request.reason or 'Not specified'}
{f'Tool Required: {request.tool_required}' if request.tool_required else ''}

Evaluate this request. Consider:
1. Do you have the capability to do this?
2. Does it violate any of your guardrails?
3. Does it align with or conflict with your agenda?
4. Is your relationship with PM good enough to cooperate?
5. Do other parties need to be involved?

Respond with JSON:
{{
    "accepted": true/false,
    "response_message": "Your response to PM",
    "reason": "Why you accept/refuse",
    "refusal_reason": "no_capability|violates_guardrails|low_stance|conflicts_agenda|requires_others|not_authorized|null",
    "conditions": ["what you want in return"],
    "requires_others": ["entity_ids needed"],
    "coordination_reason": "why others are needed",
    "stance_change": -5 to +5,
    "estimated_time_days": number or null,
    "alternative_suggestion": "what you might do instead if refusing"
}}"""

        response = await self._call_claude(
            prompt,
            max_tokens=1024,
            temperature=0.6,
            metadata={"entity_id": entity.id, "request_id": request.id},
        )

        return self._parse_action_response(response, entity, request)

    def _build_entity_context(
        self,
        entity: Entity,
        stance: int,
        world_state: dict[str, Any],
    ) -> str:
        """Build context about the entity for the prompt."""
        tools_str = "\n".join([
            f"  - {t.name}: {t.description} {'(requires PM approval)' if t.requires_pm_approval else ''}"
            for t in entity.tools
        ])

        stance_desc = "hostile" if stance < 30 else "skeptical" if stance < 50 else "neutral" if stance < 60 else "supportive" if stance < 80 else "loyal ally"

        return f"""ENTITY PROFILE:
Name: {entity.name}
Type: {entity.type.value} / {entity.category.value}
Stance toward PM: {stance}/100 ({stance_desc})

AGENDA (your long-term goal):
{entity.agenda}

CURRENT OBJECTIVES:
{chr(10).join('- ' + obj for obj in entity.objectives)}

GUARDRAILS (you will NOT do these under any circumstances):
{chr(10).join('- ' + g for g in entity.guardrails)}

YOUR CAPABILITIES (tools):
{tools_str}

{f'Leaders: {", ".join(entity.leaders)}' if entity.leaders else ''}
{f'Knesset Seats: {entity.mandates}' if entity.mandates else ''}
{f'Coalition Status: {"In coalition" if entity.in_coalition else "Opposition"}' if entity.in_coalition is not None else ''}

CURRENT SITUATION:
Day {world_state.get('day', 1)} since October 7 attack
Hostages held: {world_state.get('hostages_held', 0)}
PM Approval: {world_state.get('approval', 50)}%
Coalition Seats: {world_state.get('coalition_seats', 64)}/120
"""

    def _build_pre_check_hints(
        self,
        has_authority: bool,
        auth_reason: str,
        violates_guardrails: bool,
        guardrail: str,
        willing: bool,
        stance_reason: str,
    ) -> str:
        """Build hints from pre-checks for the AI."""
        hints = []

        if not has_authority:
            hints.append(f"AUTHORITY CHECK: FAILED - {auth_reason}")
        if violates_guardrails:
            hints.append(f"GUARDRAIL VIOLATION: {guardrail}")
        if not willing:
            hints.append(f"STANCE CHECK: {stance_reason}")
        elif stance_reason:
            hints.append(f"STANCE NOTE: {stance_reason}")

        if not hints:
            hints.append("All pre-checks passed. Entity has capability and is willing to engage.")

        return "\n".join(hints)

    def _parse_conversation_response(
        self,
        response: str,
        entity: Entity,
        pm_message: str,
    ) -> dict[str, Any]:
        """Parse Claude's conversation response."""
        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                data = json.loads(response[json_start:json_end])
            else:
                data = {}
        except json.JSONDecodeError:
            data = {}

        # Extract or use defaults
        response_message = data.get("response_message", response[:500])
        tone_str = data.get("tone", "formal")
        try:
            tone = MessageTone(tone_str)
        except ValueError:
            tone = MessageTone.FORMAL

        return {
            "success": True,
            "entity_response": response_message,
            "tone": tone,
            "willing_to_help": data.get("willing_to_help", True),
            "refusal_reason": data.get("refusal_reason"),
            "conditions": data.get("conditions", []),
            "requires_others": data.get("requires_others", []),
            "action_offered": data.get("action_offered"),
            "stance_change": max(-5, min(5, data.get("stance_change", 0))),
            "follow_up_needed": data.get("follow_up_needed", True),
            "additional_info": data.get("additional_info"),
        }

    def _parse_action_response(
        self,
        response: str,
        entity: Entity,
        request: ActionRequest,
    ) -> ActionResponse:
        """Parse Claude's action evaluation response."""
        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                data = json.loads(response[json_start:json_end])
            else:
                data = {"accepted": False, "reason": "Failed to parse response"}
        except json.JSONDecodeError:
            data = {"accepted": False, "reason": "Failed to parse response"}

        refusal_reason = None
        if not data.get("accepted") and data.get("refusal_reason"):
            try:
                refusal_reason = RefusalReason(data["refusal_reason"])
            except ValueError:
                refusal_reason = None

        return ActionResponse(
            request_id=request.id,
            entity_id=entity.id,
            entity_name=entity.name,
            accepted=data.get("accepted", False),
            reason=data.get("reason", data.get("response_message", "")),
            conditions=data.get("conditions", []),
            requires_others=data.get("requires_others", []),
            coordination_reason=data.get("coordination_reason"),
            stance_impact=max(-5, min(5, data.get("stance_change", 0))),
            estimated_time_days=data.get("estimated_time_days"),
            refusal_reason=refusal_reason,
            alternative_suggestion=data.get("alternative_suggestion"),
        )
