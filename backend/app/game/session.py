"""Game session management with robust world state."""

from dataclasses import dataclass, field
from typing import Optional, Any
import uuid

from fastapi import HTTPException
from app.config import get_settings
from app.game.world_state import WorldState, create_october_7_world_state
from app.game.geography import create_october_7_regions, create_initial_operations
from app.game.situations import create_october_7_situations
from app.game.rules_engine import RulesEngine, apply_consequences
from app.game.scenario_manager import ScenarioManager
from app.utils.llm_logger import set_current_session, get_logger

settings = get_settings()

# In-memory session storage (replace with database in production)
_sessions: dict[str, "GameSession"] = {}
_current_session_id: Optional[str] = None


@dataclass
class EntityState:
    """Runtime state for an entity during the game."""
    entity_id: str
    stance_toward_pm: int = 50
    last_action_day: int = 0
    pending_demands: list[dict] = field(default_factory=list)
    cooldowns: dict[str, int] = field(default_factory=dict)


@dataclass
class GameSession:
    """Represents a game session state with robust world state."""

    session_id: str
    player_name: str

    # === NEW: Robust World State ===
    world: WorldState = field(default_factory=WorldState)
    rules_engine: RulesEngine = field(default_factory=RulesEngine)
    scenario_manager: ScenarioManager = field(default_factory=ScenarioManager)

    # === Legacy fields (for backward compatibility, delegate to world state) ===
    crisis_mode: bool = True
    crisis_type: Optional[str] = "hamas_attack"

    # Game history
    events_history: list[dict] = field(default_factory=list)
    decisions_history: list[dict] = field(default_factory=list)

    # Entity states (entity_id -> EntityState) - kept for entity system
    entity_states: dict[str, EntityState] = field(default_factory=dict)

    # Pending entity actions directed at PM
    pending_entity_actions: list[dict] = field(default_factory=list)

    # === Properties that delegate to world state ===
    @property
    def day(self) -> int:
        return self.world.day

    @property
    def approval(self) -> int:
        return self.world.domestic.effective_approval

    @property
    def budget(self) -> int:
        return self.world.resources.budget

    @property
    def hostages_held(self) -> int:
        return self.world.hostages.held

    @property
    def hostages_released(self) -> int:
        return self.world.hostages.rescued

    @property
    def hostages_deceased(self) -> int:
        return self.world.hostages.deceased

    @property
    def active_situations(self) -> list[dict]:
        return [s.to_dict() for s in self.world.situations]

    @property
    def game_over(self) -> bool:
        return self.world.game_over

    @property
    def game_over_reason(self) -> Optional[str]:
        return self.world.game_over_reason

    # === State Update Methods ===
    def update_approval(self, delta: int) -> None:
        """Update approval rating."""
        self.world.domestic.approval = max(0, min(100, self.world.domestic.approval + delta))

    def update_budget(self, delta: int) -> None:
        """Update budget."""
        self.world.resources.budget = max(0, self.world.resources.budget + delta)

    def advance_day(self, days: int = 1) -> list:
        """Advance the game day and process rules."""
        consequences = []
        for _ in range(days):
            day_consequences = self.world.advance_day()
            consequences.extend(day_consequences)

        # Update LLM logger with new day
        logger = get_logger()
        if logger:
            logger.set_day(self.day)

        return consequences

    def add_event_to_history(self, event: dict) -> None:
        """Record an event in history."""
        self.events_history.append(event)

    def add_decision_to_history(self, decision: dict) -> None:
        """Record a decision in history."""
        self.decisions_history.append(decision)

    # === Entity Methods ===
    def get_entity_state(self, entity_id: str) -> EntityState:
        """Get or create entity state."""
        if entity_id not in self.entity_states:
            from app.entities.registry import get_registry
            registry = get_registry()
            entity = registry.get(entity_id)
            initial_stance = entity.stance_toward_pm if entity else 50
            self.entity_states[entity_id] = EntityState(
                entity_id=entity_id,
                stance_toward_pm=initial_stance,
            )
        return self.entity_states[entity_id]

    def update_entity_stance(self, entity_id: str, delta: int) -> None:
        """Update entity's stance toward PM."""
        state = self.get_entity_state(entity_id)
        state.stance_toward_pm = max(0, min(100, state.stance_toward_pm + delta))
        state.last_action_day = self.day

        # Also update world state for key entities
        if entity_id == "usa":
            self.world.international.us_stance = max(0, min(100, self.world.international.us_stance + delta))

    def add_pending_action(self, action: dict) -> None:
        """Add a pending entity action for PM to address."""
        self.pending_entity_actions.append(action)

    def clear_pending_action(self, action_id: str) -> None:
        """Remove a pending action after PM addresses it."""
        self.pending_entity_actions = [
            a for a in self.pending_entity_actions if a.get("id") != action_id
        ]

    # === Coalition Methods ===
    def get_coalition_seats(self) -> int:
        """Get current coalition seat count."""
        return self.world.coalition.coalition_seats

    def has_majority(self) -> bool:
        """Check if coalition has majority."""
        return self.world.coalition.has_majority

    def update_party_satisfaction(self, party_id: str, delta: int) -> None:
        """Update a party's satisfaction."""
        current = self.world.coalition.party_satisfaction.get(party_id, 50)
        self.world.coalition.party_satisfaction[party_id] = max(0, min(100, current + delta))

    # === Military Methods ===
    def start_ground_invasion(self) -> None:
        """Start the ground invasion."""
        self.world.military.ground_invasion_started = True
        self.world.military.ground_invasion_day = self.day

    def update_military_morale(self, delta: int) -> None:
        """Update IDF morale."""
        self.world.military.morale = max(0, min(100, self.world.military.morale + delta))

    def add_casualties(self, kia: int = 0, wounded: int = 0) -> None:
        """Record military casualties."""
        self.world.military.soldiers_kia += kia
        self.world.military.soldiers_wounded += wounded

    # === Hostage Methods ===
    def rescue_hostages(self, count: int, method: str = "military") -> None:
        """Record hostages rescued."""
        self.world.hostages.rescue(count, method)

    def kill_hostages(self, count: int) -> None:
        """Record hostages killed."""
        self.world.hostages.killed(count)

    # === Resource Methods ===
    def update_weapons(self, delta: int) -> None:
        """Update weapon stockpile."""
        self.world.resources.weapon_stockpile = max(0, min(100, self.world.resources.weapon_stockpile + delta))

    def set_us_weapons_flowing(self, flowing: bool) -> None:
        """Set whether US weapons are flowing."""
        self.world.resources.us_weapons_flowing = flowing

    # === Check Rules ===
    def check_rules(self) -> list:
        """Check all game rules and return consequences."""
        consequences = self.rules_engine.check_all(self.world)
        apply_consequences(self.world, consequences)
        return consequences

    # === Context for AI Agents ===
    def get_world_state(self) -> dict[str, Any]:
        """Build world state dict for agents (legacy format + new fields)."""
        return {
            # Legacy fields
            "day": self.day,
            "approval": self.approval,
            "budget": self.budget,
            "crisis_mode": self.crisis_mode,
            "crisis_type": self.crisis_type,
            "hostages_held": self.hostages_held,

            # New robust fields
            "hostages_rescued": self.hostages_released,
            "hostages_deceased": self.hostages_deceased,
            "coalition_seats": self.world.coalition.coalition_seats,
            "coalition_majority": self.world.coalition.has_majority,
            "coalition_margin": self.world.coalition.margin,
            "weapon_stockpile": self.world.resources.weapon_stockpile,
            "us_weapons_flowing": self.world.resources.us_weapons_flowing,
            "us_stance": self.world.international.us_stance,
            "ground_invasion": self.world.military.ground_invasion_started,
            "idf_morale": self.world.military.morale,
            "soldiers_kia": self.world.military.soldiers_kia,

            # Situations
            "active_situations": [s.to_dict() for s in self.world.situations],

            # Operations
            "active_operations": [op.to_dict() for op in self.world.operations],

            # Regions summary
            "regions": {rid: r.to_dict() for rid, r in self.world.regions.items()},

            # Recent history
            "recent_decisions": [
                d.get("result", {}).get("narrative", "")[:100]
                for d in self.decisions_history[-3:]
            ],

            # Game state
            "game_over": self.game_over,
            "game_over_reason": self.game_over_reason,
        }

    def get_full_context(self) -> dict[str, Any]:
        """Get full context including entity stances for AI agents."""
        context = self.get_world_state()
        context["entity_stances"] = {
            entity_id: state.stance_toward_pm
            for entity_id, state in self.entity_states.items()
        }
        context["player_name"] = self.player_name
        return context


async def create_session(player_name: str, scenario: str = "october_7") -> GameSession:
    """Create a new game session with specified scenario."""
    global _current_session_id

    session_id = str(uuid.uuid4())

    # Initialize LLM logger for this game session
    llm_logger = set_current_session(session_id)
    llm_logger.log_event("game_start", {
        "player_name": player_name,
        "scenario": scenario,
    })

    if scenario == "october_7":
        session = _create_october_7_session(session_id, player_name)
    else:
        session = GameSession(
            session_id=session_id,
            player_name=player_name,
        )

    _sessions[session_id] = session
    _current_session_id = session_id

    return session


def _create_october_7_session(session_id: str, player_name: str) -> GameSession:
    """Create session for October 7, 2023 scenario with robust world state."""

    # Create robust world state
    world = create_october_7_world_state()
    world.regions = create_october_7_regions()
    world.operations = create_initial_operations()
    world.situations = create_october_7_situations()

    session = GameSession(
        session_id=session_id,
        player_name=player_name,
        world=world,
        crisis_mode=True,
        crisis_type="hamas_attack",
    )

    # Initialize entity states for October 7 scenario
    from app.entities.registry import get_registry
    registry = get_registry()

    for entity in registry.get_all():
        state = session.get_entity_state(entity.id)
        # Adjust initial stances for crisis
        if entity.id == "hamas":
            state.stance_toward_pm = 0  # Maximum hostility
        elif entity.id in ["idf", "mossad", "shabak"]:
            state.stance_toward_pm = 70  # Rally around flag
        elif entity.id == "usa":
            state.stance_toward_pm = 85  # Strong support
            session.world.international.us_stance = 85
        elif entity.category.value == "coalition":
            state.stance_toward_pm = 75  # Unity moment
        elif entity.category.value == "opposition":
            state.stance_toward_pm = 60  # Temporary unity

    return session


async def get_current_session() -> GameSession:
    """Get the current active session."""
    global _current_session_id

    if not _current_session_id or _current_session_id not in _sessions:
        raise HTTPException(status_code=404, detail="No active game session")

    return _sessions[_current_session_id]


def get_session(session_id: str) -> Optional[GameSession]:
    """Get a specific session by ID."""
    return _sessions.get(session_id)
