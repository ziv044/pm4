"""Main game engine that orchestrates gameplay with multi-agent entities and rules."""

import json
import uuid
import time
from typing import Any

from app.game.session import GameSession
from app.game.rules_engine import RulesEngine, apply_consequences
from app.game.consequences import Consequence, GameOver, ConsequenceType
from app.agents.event_generator import EventGeneratorAgent
from app.agents.consequence_calculator import ConsequenceCalculatorAgent
from app.agents.entity_evaluator import EntityEvaluatorAgent
from app.agents.entity_initiator import EntityInitiatorAgent
from app.agents.pm_advisor import PMAdvisorAgent, ScheduleDecision, ScheduledMeeting, RedPhoneAlert
from app.entities.registry import get_registry
from app.entities.models import Entity, EntityEvaluation, EntityAction
from app.models.events import GameEvent, EventOption, DecisionResult


class GameEngine:
    """Main game engine that orchestrates gameplay with multi-agent entities."""

    def __init__(self, session: GameSession):
        self.session = session
        # Pass scenario manager from session to event generator
        self.event_generator = EventGeneratorAgent(
            scenario_manager=session.scenario_manager
        )
        self.consequence_calculator = ConsequenceCalculatorAgent()
        self.entity_evaluator = EntityEvaluatorAgent()
        self.entity_initiator = EntityInitiatorAgent()  # NEW: Entity-initiated events
        self.pm_advisor = PMAdvisorAgent()
        self.registry = get_registry()
        self._pending_events: dict[str, GameEvent] = {}
        self._pending_evaluations: dict[str, dict[str, EntityEvaluation]] = {}
        # PM Advisor managed queues
        self._red_phone_alerts: list[RedPhoneAlert] = []
        self._scheduled_meetings: list[ScheduledMeeting] = []
        self._advisor_summary: str = ""

    async def generate_event(self) -> dict[str, Any]:
        """Generate a new event and collect entity reactions."""
        total_start = time.time()
        print(f"\n{'='*60}")
        print(f"[TIMING] generate_event() started - Day {self.session.day}")
        print(f"{'='*60}")

        # Check if game is over
        if self.session.game_over:
            return self._build_game_over_response()

        step_start = time.time()
        context = self._build_context()
        print(f"[TIMING] _build_context: {(time.time() - step_start)*1000:.0f}ms")

        # 1. Check for entity-initiated events first (NEW)
        step_start = time.time()
        entity_event = await self._check_entity_initiatives()
        print(f"[TIMING] _check_entity_initiatives: {(time.time() - step_start)*1000:.0f}ms")

        # 2. Generate base event (entity-initiated, fixed initial, or AI-generated)
        step_start = time.time()
        if entity_event:
            # Entity is initiating an event based on their agenda/triggers
            event = entity_event.to_game_event()
            print(f"[TIMING] Entity-initiated event from {entity_event.entity_name}: {(time.time() - step_start)*1000:.0f}ms")
        elif self.session.day == 1 and len(self.session.events_history) == 0:
            event = self._get_initial_event()
            print(f"[TIMING] _get_initial_event (no LLM): {(time.time() - step_start)*1000:.0f}ms")
        else:
            event = await self.event_generator.generate(context)
            print(f"[TIMING] event_generator.generate (LLM): {(time.time() - step_start)*1000:.0f}ms")

        # 2. Get relevant entities for this event
        step_start = time.time()
        relevant_entities = self._get_relevant_entities(event)
        print(f"[TIMING] _get_relevant_entities ({len(relevant_entities)} entities): {(time.time() - step_start)*1000:.0f}ms")

        # 3. Evaluate entity reactions (batched)
        step_start = time.time()
        print(f"[TIMING] Starting entity_evaluator.evaluate_entities for {len(relevant_entities)} entities...")
        world_state = self.session.get_world_state()
        evaluations = await self.entity_evaluator.evaluate_entities(
            event=event,
            entities=relevant_entities,
            world_state=world_state,
        )
        print(f"[TIMING] entity_evaluator.evaluate_entities (LLM): {(time.time() - step_start)*1000:.0f}ms")

        # 4. Process entity actions through PM Advisor
        step_start = time.time()
        pm_actions_raw = []
        for entity_id, evaluation in evaluations.items():
            entity = self.registry.get(entity_id)
            entity_name = entity.name if entity else entity_id
            for action in evaluation.actions:
                if action.target == "pm":
                    pm_actions_raw.append((entity_id, entity_name, action))
                    self.session.add_pending_action(action.model_dump())

        # 4a. Filter through PM Advisor - separate red phone from schedulable
        red_phone_alerts, schedulable_actions = self.pm_advisor.filter_actions(pm_actions_raw)
        self._red_phone_alerts = red_phone_alerts
        print(f"[TIMING] filter_actions ({len(pm_actions_raw)} actions -> {len(red_phone_alerts)} red phone, {len(schedulable_actions)} schedulable): {(time.time() - step_start)*1000:.0f}ms")

        # 4b. Schedule non-mandatory meetings
        step_start = time.time()
        if schedulable_actions:
            print(f"[TIMING] Starting pm_advisor.schedule_meetings for {len(schedulable_actions)} actions...")
            scheduled, summary = await self.pm_advisor.schedule_meetings(
                schedulable_actions, world_state
            )
            self._scheduled_meetings = scheduled
            self._advisor_summary = summary
            print(f"[TIMING] pm_advisor.schedule_meetings (LLM): {(time.time() - step_start)*1000:.0f}ms")
        else:
            self._scheduled_meetings = []
            self._advisor_summary = "No scheduled meetings today, PM."
            print(f"[TIMING] No schedulable actions - skipped LLM call")

        # 5. Store for later reference
        self._pending_events[event.id] = event
        self._pending_evaluations[event.id] = evaluations
        self.session.add_event_to_history(event.model_dump())

        total_time = time.time() - total_start
        print(f"{'='*60}")
        print(f"[TIMING] generate_event() TOTAL: {total_time*1000:.0f}ms ({total_time:.1f}s)")
        print(f"{'='*60}\n")

        # 6. Build response with entity context and world state
        return {
            "id": event.id,
            "title": event.title,
            "description": event.description,
            "options": [
                {"id": opt.id, "text": opt.text, "preview": opt.preview}
                for opt in event.options
            ],
            "urgency": event.urgency,
            "category": event.category,
            "entity_context": self._build_entity_context(evaluations),
            "pending_demands": self._get_pending_demands(),
            "crisis_mode": self.session.crisis_mode,
            "active_situations": self._format_situations(),
            # New world state fields
            "world_state": self._get_world_state_summary(),
            "game_over": self.session.game_over,
            # PM Advisor managed schedule
            "red_phone_alerts": self._format_red_phone_alerts(),
            "scheduled_meetings": self._format_scheduled_meetings(),
            "advisor_summary": self._advisor_summary,
        }

    async def process_decision(self, event_id: str, option_id: str) -> dict[str, Any]:
        """Process a player's decision and calculate consequences."""
        # Check if game is over
        if self.session.game_over:
            return self._build_game_over_response()

        # Get the event
        event = self._pending_events.get(event_id)
        if not event:
            for hist_event in self.session.events_history:
                if hist_event.get("id") == event_id:
                    event = GameEvent(**hist_event)
                    break
        if not event:
            raise ValueError(f"Event {event_id} not found")

        # Find the selected option
        selected_option = None
        for opt in event.options:
            if opt.id == option_id:
                selected_option = opt
                break
        if not selected_option:
            raise ValueError(f"Option {option_id} not found")

        # Calculate consequences using AI
        context = self._build_context()
        result = await self.consequence_calculator.calculate(
            event=event,
            selected_option=selected_option,
            context=context,
        )

        # Evaluate entity reactions to the decision
        relevant_entities = self._get_relevant_entities(event)
        world_state = self.session.get_world_state()
        decision_reactions = await self.entity_evaluator.evaluate_pm_decision(
            event=event,
            decision=selected_option.text,
            entities=relevant_entities,
            world_state=world_state,
        )

        # Apply entity stance changes
        entity_reactions = []
        for entity_id, evaluation in decision_reactions.items():
            if evaluation.stance_change != 0:
                self.session.update_entity_stance(entity_id, evaluation.stance_change)
                entity = self.registry.get(entity_id)
                if entity:
                    direction = "+" if evaluation.stance_change > 0 else ""
                    entity_reactions.append(
                        f"{entity.name}: {direction}{evaluation.stance_change} ({evaluation.reasoning[:50]}...)"
                    )

        # Apply AI-calculated consequences to session
        self.session.update_approval(result.approval_change)
        self.session.update_budget(result.budget_change)

        # Advance day and process rules
        day_consequences = self.session.advance_day()

        # Check rules after decision
        rule_consequences = self.session.check_rules()
        all_consequences = day_consequences + rule_consequences

        # Format consequences for response
        consequence_messages = self._format_consequences(all_consequences)

        # Record decision
        self.session.add_decision_to_history({
            "event_id": event_id,
            "option_id": option_id,
            "option_text": selected_option.text,
            "result": result.model_dump(),
            "entity_reactions": entity_reactions,
            "rule_consequences": [c.message for c in all_consequences],
            "day": self.session.day,
        })

        # Clean up
        if event_id in self._pending_events:
            del self._pending_events[event_id]
        if event_id in self._pending_evaluations:
            del self._pending_evaluations[event_id]

        # Check for game over
        game_over_consequence = next(
            (c for c in all_consequences if isinstance(c, GameOver)),
            None
        )

        return {
            "success": True,
            "message": result.narrative,
            "consequences": result.consequences + consequence_messages,
            "entity_reactions": entity_reactions,
            "newApproval": self.session.approval,
            "newBudget": self.session.budget,
            "newDay": self.session.day,
            "hostagesHeld": self.session.hostages_held,
            # New fields
            "world_state": self._get_world_state_summary(),
            "rule_consequences": consequence_messages,
            "game_over": self.session.game_over,
            "game_over_reason": self.session.game_over_reason,
            "game_over_message": game_over_consequence.message if game_over_consequence else None,
        }

    def _format_consequences(self, consequences: list[Consequence]) -> list[str]:
        """Format consequences into human-readable messages."""
        messages = []
        for c in consequences:
            if c.message:
                severity_prefix = {
                    "critical": "🚨 CRITICAL: ",
                    "high": "⚠️ ",
                    "medium": "📢 ",
                    "low": "",
                }.get(c.severity, "")
                messages.append(f"{severity_prefix}{c.message}")
        return messages

    def _format_situations(self) -> list[str]:
        """Format active situations for display."""
        situations = []
        for s in self.session.world.situations[:5]:
            severity_icon = {
                "critical": "🔴",
                "high": "🟠",
                "medium": "🟡",
                "low": "🟢",
            }.get(s.severity.value, "⚪")
            deadline = f" (Day {s.deadline_day})" if s.deadline_day else ""
            situations.append(f"{severity_icon} {s.title}{deadline}")
        return situations

    def _get_world_state_summary(self) -> dict[str, Any]:
        """Get a summary of world state for the client."""
        world = self.session.world
        return {
            # Coalition
            "coalition_seats": world.coalition.coalition_seats,
            "coalition_majority": world.coalition.has_majority,
            "coalition_margin": world.coalition.margin,
            # Resources
            "weapon_stockpile": world.resources.weapon_stockpile,
            "us_weapons_flowing": world.resources.us_weapons_flowing,
            # International
            "us_stance": world.international.us_stance,
            "un_resolutions": world.international.un_resolutions_against,
            # Military
            "ground_invasion": world.military.ground_invasion_started,
            "idf_morale": world.military.morale,
            "soldiers_kia": world.military.soldiers_kia,
            # Hostages
            "hostages_held": world.hostages.held,
            "hostages_rescued": world.hostages.rescued,
            "hostages_deceased": world.hostages.deceased,
            # Operations
            "active_operations": len(world.operations),
        }

    def _build_game_over_response(self) -> dict[str, Any]:
        """Build response for game over state."""
        return {
            "game_over": True,
            "game_over_reason": self.session.game_over_reason,
            "final_stats": {
                "days_survived": self.session.day,
                "final_approval": self.session.approval,
                "hostages_rescued": self.session.hostages_released,
                "hostages_deceased": self.session.hostages_deceased,
                "soldiers_kia": self.session.world.military.soldiers_kia,
                "coalition_seats": self.session.world.coalition.coalition_seats,
            },
        }

    def _get_initial_event(self) -> GameEvent:
        """Return the fixed first event - Hamas Attack on October 7."""
        return GameEvent(
            id=str(uuid.uuid4()),
            title="Hamas Launches Devastating Attack",
            description="At dawn, thousands of Hamas terrorists have infiltrated southern Israel from Gaza. Reports are flooding in of massacres in kibbutzim, a music festival attack near Re'im, and hostages being dragged into Gaza. The IDF is mobilizing and the nation looks to you for leadership. 251 Israelis have been taken hostage.",
            options=[
                EventOption(
                    id=str(uuid.uuid4()),
                    text="Order immediate full military mobilization and prepare for ground operation",
                    preview="Maximum force, quick response - but risks hostage lives"
                ),
                EventOption(
                    id=str(uuid.uuid4()),
                    text="Focus on evacuating civilians and securing the border before counterattack",
                    preview="Saves Israeli lives, but slower military response"
                ),
                EventOption(
                    id=str(uuid.uuid4()),
                    text="Convene emergency War Cabinet to coordinate unified response",
                    preview="Unified decision-making, but delays immediate action"
                ),
            ],
            urgency="critical",
            category="security",
        )

    def _get_relevant_entities(self, event: GameEvent) -> list[Entity]:
        """Get entities relevant to this event based on category."""
        all_entities = self.registry.get_all()

        # Category to entity type mapping - security entities included in most categories during wartime
        category_relevance = {
            "security": ["security", "foreign"],
            "diplomacy": ["foreign", "security", "political"],  # Security agencies involved in diplomatic decisions
            "economy": ["political", "institutional", "security"],  # Military needs affect budget
            "domestic": ["security", "political", "institutional"],  # Security first during war
            "coalition": ["political", "security"],  # War cabinet includes security chiefs
        }

        # Always include these high-interest entities (security-focused during wartime)
        always_include = {"usa", "hamas", "idf", "mossad", "shabak", "media"}

        relevant_types = category_relevance.get(event.category, [])
        relevant = []

        for entity in all_entities:
            # Always include high-interest entities
            if entity.id in always_include:
                relevant.append(entity)
                continue

            # Include if entity type matches event category
            if entity.type.value in relevant_types:
                relevant.append(entity)
                continue

            # Include entities with extreme stances (very invested)
            state = self.session.get_entity_state(entity.id)
            if state.stance_toward_pm < 30 or state.stance_toward_pm > 80:
                relevant.append(entity)

        return relevant

    async def _check_entity_initiatives(self):
        """
        Check if any entity should initiate an event based on their agenda,
        objectives, world state thresholds, or active situations.

        Returns an EntityInitiatedEvent if triggered, None otherwise.
        """
        from app.models.events import EntityInitiatedEvent

        entities = self.registry.get_all()
        world_state = self.session.get_world_state()
        situations = self.session.world.situations

        return await self.entity_initiator.check_entity_initiatives(
            entities=entities,
            world_state=world_state,
            active_situations=situations,
        )

    def _build_entity_context(self, evaluations: dict[str, EntityEvaluation]) -> list[dict]:
        """Build entity context for display to player."""
        context = []

        for entity_id, evaluation in evaluations.items():
            if evaluation.relevance < 0.3:
                continue

            entity = self.registry.get(entity_id)
            if not entity:
                continue

            state = self.session.get_entity_state(entity_id)

            entity_info = {
                "id": entity_id,
                "name": entity.name,
                "stance": state.stance_toward_pm,
                "relevance": evaluation.relevance,
                "reasoning": evaluation.reasoning,
                "actions": [
                    {
                        "type": a.action_type.value,
                        "message": a.message,
                        "urgency": a.urgency,
                        "requires_response": a.requires_response,
                    }
                    for a in evaluation.actions
                    if a.target == "pm"
                ],
            }
            context.append(entity_info)

        # Sort by relevance
        context.sort(key=lambda x: x["relevance"], reverse=True)
        return context

    def _get_pending_demands(self) -> list[dict]:
        """Get pending entity demands that require PM response."""
        demands = []
        for action in self.session.pending_entity_actions:
            if action.get("requires_response"):
                entity = self.registry.get(action.get("entity_id", ""))
                demands.append({
                    "id": action.get("id"),
                    "entity": entity.name if entity else "Unknown",
                    "message": action.get("message", ""),
                    "urgency": action.get("urgency", "medium"),
                    "deadline_days": action.get("deadline_days"),
                })
        return demands

    def _build_context(self) -> dict[str, Any]:
        """Build context object for AI agents."""
        # Use the full context from session
        context = self.session.get_full_context()

        # Add recent history
        context["recent_events"] = self.session.events_history[-5:]
        context["recent_decisions"] = self.session.decisions_history[-5:]

        # Include world_state for scenario manager
        context["world_state"] = self.session.get_world_state()

        return context

    # === PM Advisor Integration ===

    def _format_red_phone_alerts(self) -> list[dict]:
        """Format red phone alerts for the client."""
        return [
            {
                "id": alert.id,
                "entity_id": alert.entity_id,
                "entity_name": alert.entity_name,
                "message": alert.action.message,
                "action_type": alert.action.action_type.value,
                "urgency": alert.action.urgency,
                "reason": alert.reason,
                "tool_used": alert.action.tool_used,
            }
            for alert in self._red_phone_alerts
        ]

    def _format_scheduled_meetings(self) -> list[dict]:
        """Format scheduled meetings for the client."""
        return [
            {
                "id": meeting.id,
                "entity_id": meeting.entity_id,
                "entity_name": meeting.entity_name,
                "message": meeting.action.message,
                "action_type": meeting.action.action_type.value,
                "urgency": meeting.action.urgency,
                "priority": meeting.priority,
                "advisor_recommendation": meeting.advisor_recommendation,
                "can_delay": meeting.can_delay,
                "delay_consequence": meeting.delay_consequence,
                "reject_consequence": meeting.reject_consequence,
            }
            for meeting in self._scheduled_meetings
        ]

    async def process_meeting_decision(
        self,
        meeting_id: str,
        decision: str,  # "approve", "delay", "reject"
    ) -> dict[str, Any]:
        """
        Process PM's decision on a scheduled meeting.
        Returns the result of the decision.
        """
        # Find the meeting
        meeting = None
        for m in self._scheduled_meetings:
            if m.id == meeting_id:
                meeting = m
                break

        if not meeting:
            raise ValueError(f"Meeting {meeting_id} not found")

        decision_enum = ScheduleDecision(decision)
        result = {
            "meeting_id": meeting_id,
            "entity_id": meeting.entity_id,
            "entity_name": meeting.entity_name,
            "decision": decision,
            "message": "",
            "stance_change": 0,
        }

        if decision_enum == ScheduleDecision.APPROVE:
            # Meeting happens - remove from scheduled
            self._scheduled_meetings = [m for m in self._scheduled_meetings if m.id != meeting_id]
            result["message"] = f"Meeting with {meeting.entity_name} scheduled."
            # The actual meeting content is the action message
            result["meeting_content"] = meeting.action.message

        elif decision_enum == ScheduleDecision.DELAY:
            # Meeting delayed - small stance impact
            stance_change = self.pm_advisor.calculate_delay_impact(
                meeting.entity_id, meeting.action
            )
            self.session.update_entity_stance(meeting.entity_id, stance_change)
            result["stance_change"] = stance_change
            result["message"] = f"Meeting with {meeting.entity_name} delayed. {meeting.delay_consequence}"
            # Keep in scheduled list but mark as delayed (could track this)

        elif decision_enum == ScheduleDecision.REJECT:
            # Meeting rejected - larger stance impact
            stance_change = self.pm_advisor.calculate_rejection_impact(
                meeting.entity_id, meeting.action
            )
            self.session.update_entity_stance(meeting.entity_id, stance_change)
            self._scheduled_meetings = [m for m in self._scheduled_meetings if m.id != meeting_id]
            result["stance_change"] = stance_change
            result["message"] = f"Meeting with {meeting.entity_name} rejected. {meeting.reject_consequence}"

        # Get updated stance
        state = self.session.get_entity_state(meeting.entity_id)
        result["new_stance"] = state.stance_toward_pm

        return result

    async def process_red_phone_response(
        self,
        alert_id: str,
        response: str,
    ) -> dict[str, Any]:
        """
        Process PM's response to a red phone alert.
        Red phone items are mandatory - PM must respond.
        """
        # Find the alert
        alert = None
        for a in self._red_phone_alerts:
            if a.id == alert_id:
                alert = a
                break

        if not alert:
            raise ValueError(f"Red phone alert {alert_id} not found")

        # Remove from alerts
        self._red_phone_alerts = [a for a in self._red_phone_alerts if a.id != alert_id]

        # Process the response based on the action type
        result = {
            "alert_id": alert_id,
            "entity_id": alert.entity_id,
            "entity_name": alert.entity_name,
            "pm_response": response,
            "processed": True,
        }

        # The actual consequence calculation would depend on the response
        # This is a simplified version - could integrate with consequence calculator
        return result

    def get_pending_schedule(self) -> dict[str, Any]:
        """Get the current PM schedule (red phone + scheduled meetings)."""
        return {
            "red_phone_alerts": self._format_red_phone_alerts(),
            "scheduled_meetings": self._format_scheduled_meetings(),
            "advisor_summary": self._advisor_summary,
            "total_red_phone": len(self._red_phone_alerts),
            "total_scheduled": len(self._scheduled_meetings),
        }
