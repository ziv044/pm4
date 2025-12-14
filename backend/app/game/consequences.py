"""Consequence types for the game state system."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Any


class ConsequenceType(Enum):
    """Types of consequences that can occur."""
    GAME_OVER = "game_over"
    RESOURCE_CHANGE = "resource_change"
    STANCE_CHANGE = "stance_change"
    SITUATION_CREATED = "situation_created"
    SITUATION_RESOLVED = "situation_resolved"
    SITUATION_ESCALATED = "situation_escalated"
    OPERATION_DEGRADED = "operation_degraded"
    OPERATION_FAILED = "operation_failed"
    HOSTAGES_DIED = "hostages_died"
    HOSTAGES_RESCUED = "hostages_rescued"
    COALITION_WITHDRAWAL = "coalition_withdrawal"
    WEAPONS_EMBARGO = "weapons_embargo"
    DIPLOMATIC_PRESSURE = "diplomatic_pressure"
    REGION_CONTROL_CHANGE = "region_control_change"
    NOTIFICATION = "notification"


class GameOverReason(Enum):
    """Reasons for game over."""
    COALITION_COLLAPSE = "coalition_collapse"
    PM_REMOVED = "pm_removed"
    ALL_HOSTAGES_DEAD = "all_hostages_dead"
    MILITARY_MUTINY = "military_mutiny"
    INTERNATIONAL_ISOLATION = "international_isolation"
    RESIGNATION = "resignation"


@dataclass
class Consequence:
    """Base consequence class."""
    type: ConsequenceType = ConsequenceType.NOTIFICATION
    message: str = ""
    severity: str = "medium"  # low, medium, high, critical
    data: dict = field(default_factory=dict)

    def apply(self, world_state: Any) -> None:
        """Apply this consequence to the world state. Override in subclasses."""
        pass


@dataclass
class GameOver(Consequence):
    """Game ending consequence."""
    reason: GameOverReason = GameOverReason.COALITION_COLLAPSE

    def __post_init__(self):
        self.type = ConsequenceType.GAME_OVER
        self.severity = "critical"


@dataclass
class ResourceChange(Consequence):
    """Change to a resource value."""
    resource: str = ""  # weapon_stockpile, budget, troops, etc.
    delta: int = 0
    new_value: Optional[int] = None

    def __post_init__(self):
        self.type = ConsequenceType.RESOURCE_CHANGE

    def apply(self, world_state: Any) -> None:
        if hasattr(world_state.resources, self.resource):
            current = getattr(world_state.resources, self.resource)
            new_val = max(0, current + self.delta)
            setattr(world_state.resources, self.resource, new_val)
            self.new_value = new_val


@dataclass
class StanceChange(Consequence):
    """Change to an entity's stance."""
    entity_id: str = ""
    delta: int = 0
    new_stance: Optional[int] = None

    def __post_init__(self):
        self.type = ConsequenceType.STANCE_CHANGE


@dataclass
class SituationCreated(Consequence):
    """A new situation has been created."""
    situation_id: str = ""
    situation_type: str = ""
    deadline_days: Optional[int] = None

    def __post_init__(self):
        self.type = ConsequenceType.SITUATION_CREATED


@dataclass
class SituationResolved(Consequence):
    """A situation has been resolved."""
    situation_id: str = ""
    resolution: str = ""  # success, failure, expired

    def __post_init__(self):
        self.type = ConsequenceType.SITUATION_RESOLVED


@dataclass
class SituationEscalated(Consequence):
    """A situation has escalated."""
    situation_id: str = ""
    new_severity: str = ""
    escalation_effects: list = field(default_factory=list)

    def __post_init__(self):
        self.type = ConsequenceType.SITUATION_ESCALATED


@dataclass
class OperationDegraded(Consequence):
    """A military operation has been degraded."""
    operation_id: str = ""
    effectiveness_multiplier: float = 0.5
    reason: str = ""

    def __post_init__(self):
        self.type = ConsequenceType.OPERATION_DEGRADED


@dataclass
class OperationFailed(Consequence):
    """A military operation has failed."""
    operation_id: str = ""
    casualties: int = 0
    reason: str = ""

    def __post_init__(self):
        self.type = ConsequenceType.OPERATION_FAILED
        self.severity = "critical"


@dataclass
class HostagesDied(Consequence):
    """Hostages have died."""
    count: int = 0
    cause: str = ""  # execution, crossfire, neglect, failed_rescue

    def __post_init__(self):
        self.type = ConsequenceType.HOSTAGES_DIED
        self.severity = "critical"


@dataclass
class HostagesRescued(Consequence):
    """Hostages have been rescued."""
    count: int = 0
    method: str = ""  # military_op, negotiation, escape

    def __post_init__(self):
        self.type = ConsequenceType.HOSTAGES_RESCUED


@dataclass
class CoalitionWithdrawal(Consequence):
    """A party has withdrawn from the coalition."""
    party_id: str = ""
    seats_lost: int = 0
    reason: str = ""
    remaining_seats: int = 0

    def __post_init__(self):
        self.type = ConsequenceType.COALITION_WITHDRAWAL
        self.severity = "high"


@dataclass
class WeaponsEmbargo(Consequence):
    """Weapons supply has been cut off."""
    source: str = ""  # usa, germany, etc.
    weapon_types: list = field(default_factory=list)

    def __post_init__(self):
        self.type = ConsequenceType.WEAPONS_EMBARGO
        self.severity = "critical"


@dataclass
class DiplomaticPressure(Consequence):
    """International diplomatic pressure."""
    source: str = ""  # usa, un, eu
    demand: str = ""
    deadline_days: Optional[int] = None

    def __post_init__(self):
        self.type = ConsequenceType.DIPLOMATIC_PRESSURE


@dataclass
class RegionControlChange(Consequence):
    """Control of a region has changed."""
    region_id: str = ""
    old_control: str = ""
    new_control: str = ""

    def __post_init__(self):
        self.type = ConsequenceType.REGION_CONTROL_CHANGE


@dataclass
class Notification(Consequence):
    """Simple notification to the player."""
    title: str = ""

    def __post_init__(self):
        self.type = ConsequenceType.NOTIFICATION
