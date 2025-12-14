"""Geographic model for PM4 simulation."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import uuid


class RegionType(Enum):
    """Types of regions."""
    GAZA = "gaza"
    ISRAEL = "israel"
    WEST_BANK = "west_bank"
    BORDER = "border"


class ControlStatus(Enum):
    """Who controls a region."""
    ISRAEL = "israel"
    HAMAS = "hamas"
    PA = "palestinian_authority"
    CONTESTED = "contested"
    CLEARED = "cleared"  # IDF cleared but not holding


class ThreatType(Enum):
    """Types of threats in a region."""
    ROCKETS = "rockets"
    TUNNELS = "tunnels"
    MILITANTS = "militants"
    HOSTAGE_LOCATION = "hostage_location"
    COMMAND_CENTER = "command_center"
    WEAPONS_CACHE = "weapons_cache"
    HEZBOLLAH = "hezbollah"


class OperationType(Enum):
    """Types of military operations."""
    AIR_STRIKE = "air_strike"
    GROUND_ASSAULT = "ground_assault"
    TUNNEL_DESTRUCTION = "tunnel_destruction"
    HOSTAGE_RESCUE = "hostage_rescue"
    DEFENSIVE = "defensive"
    HUMANITARIAN_CORRIDOR = "humanitarian_corridor"


class OperationStatus(Enum):
    """Status of an operation."""
    PLANNED = "planned"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    ABORTED = "aborted"


@dataclass
class Region:
    """A geographic region in the simulation."""

    id: str
    name: str
    type: RegionType
    control: ControlStatus

    # Strategic importance
    strategic_value: str = "medium"  # low, medium, high, critical

    # Military presence
    idf_troops: int = 0
    enemy_fighters: int = 0

    # Civilian population
    civilian_population: int = 0
    evacuated: int = 0

    # Threats present
    threats: list[ThreatType] = field(default_factory=list)

    # Infrastructure
    has_hospital: bool = False
    has_border_crossing: bool = False
    has_refugee_camp: bool = False

    # Intel confidence (0-100)
    intel_confidence: int = 50

    # Hostages believed to be here
    hostages_believed: int = 0

    @property
    def civilians_remaining(self) -> int:
        return max(0, self.civilian_population - self.evacuated)

    @property
    def threat_level(self) -> str:
        if len(self.threats) >= 4:
            return "extreme"
        elif len(self.threats) >= 2:
            return "high"
        elif len(self.threats) >= 1:
            return "medium"
        return "low"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value,
            "control": self.control.value,
            "strategic_value": self.strategic_value,
            "idf_troops": self.idf_troops,
            "threat_level": self.threat_level,
            "civilians_remaining": self.civilians_remaining,
            "hostages_believed": self.hostages_believed,
        }


@dataclass
class MilitaryOperation:
    """A military operation in progress."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    type: OperationType = OperationType.GROUND_ASSAULT
    status: OperationStatus = OperationStatus.PLANNED

    # Location
    region_id: str = ""
    target_regions: list[str] = field(default_factory=list)

    # Progress
    started_day: Optional[int] = None
    progress: float = 0.0  # 0.0 to 1.0
    estimated_days: int = 7

    # Resources committed
    troops_committed: int = 0
    daily_cost: int = 5  # budget cost per day

    # Casualties
    idf_casualties: int = 0
    enemy_casualties: int = 0
    civilian_casualties: int = 0

    # Effectiveness (affected by resources, morale, etc.)
    effectiveness: float = 1.0

    # Objectives
    objectives: list[str] = field(default_factory=list)
    objectives_completed: list[str] = field(default_factory=list)

    # Hostage impact
    hostages_at_risk: int = 0
    hostages_rescued: int = 0

    def tick(self, day: int) -> dict:
        """Advance operation one day, return status update."""
        if self.status != OperationStatus.ACTIVE:
            return {"changed": False}

        # Progress based on effectiveness
        daily_progress = (1 / self.estimated_days) * self.effectiveness
        self.progress = min(1.0, self.progress + daily_progress)

        # Check completion
        if self.progress >= 1.0:
            self.status = OperationStatus.COMPLETED

        return {
            "changed": True,
            "progress": self.progress,
            "status": self.status.value,
            "casualties": self.idf_casualties,
        }

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value,
            "status": self.status.value,
            "region_id": self.region_id,
            "progress": self.progress,
            "effectiveness": self.effectiveness,
            "idf_casualties": self.idf_casualties,
            "objectives": self.objectives,
            "objectives_completed": self.objectives_completed,
        }


def create_october_7_regions() -> dict[str, Region]:
    """Create initial regional map for October 7 scenario."""
    return {
        # Gaza Strip (Hamas controlled)
        "gaza_north": Region(
            id="gaza_north",
            name="Northern Gaza",
            type=RegionType.GAZA,
            control=ControlStatus.HAMAS,
            strategic_value="critical",
            enemy_fighters=8000,
            civilian_population=400000,
            threats=[ThreatType.ROCKETS, ThreatType.TUNNELS, ThreatType.MILITANTS, ThreatType.HOSTAGE_LOCATION],
            has_hospital=True,
            hostages_believed=80,
        ),
        "gaza_city": Region(
            id="gaza_city",
            name="Gaza City",
            type=RegionType.GAZA,
            control=ControlStatus.HAMAS,
            strategic_value="critical",
            enemy_fighters=10000,
            civilian_population=700000,
            threats=[ThreatType.ROCKETS, ThreatType.TUNNELS, ThreatType.MILITANTS, ThreatType.COMMAND_CENTER, ThreatType.HOSTAGE_LOCATION],
            has_hospital=True,
            has_refugee_camp=True,
            hostages_believed=100,
        ),
        "gaza_central": Region(
            id="gaza_central",
            name="Central Gaza",
            type=RegionType.GAZA,
            control=ControlStatus.HAMAS,
            strategic_value="high",
            enemy_fighters=5000,
            civilian_population=300000,
            threats=[ThreatType.TUNNELS, ThreatType.MILITANTS, ThreatType.WEAPONS_CACHE],
            has_refugee_camp=True,
            hostages_believed=30,
        ),
        "khan_yunis": Region(
            id="khan_yunis",
            name="Khan Yunis",
            type=RegionType.GAZA,
            control=ControlStatus.HAMAS,
            strategic_value="high",
            enemy_fighters=7000,
            civilian_population=400000,
            threats=[ThreatType.TUNNELS, ThreatType.MILITANTS, ThreatType.COMMAND_CENTER, ThreatType.HOSTAGE_LOCATION],
            has_hospital=True,
            hostages_believed=25,
        ),
        "rafah": Region(
            id="rafah",
            name="Rafah",
            type=RegionType.GAZA,
            control=ControlStatus.HAMAS,
            strategic_value="critical",
            enemy_fighters=4000,
            civilian_population=300000,
            threats=[ThreatType.TUNNELS, ThreatType.MILITANTS, ThreatType.HOSTAGE_LOCATION],
            has_border_crossing=True,  # Egypt border
            hostages_believed=16,
        ),

        # Israeli regions
        "gaza_envelope": Region(
            id="gaza_envelope",
            name="Gaza Envelope Communities",
            type=RegionType.ISRAEL,
            control=ControlStatus.ISRAEL,
            strategic_value="high",
            idf_troops=5000,
            civilian_population=70000,
            evacuated=60000,
            threats=[ThreatType.ROCKETS],
            intel_confidence=90,
        ),
        "sderot": Region(
            id="sderot",
            name="Sderot",
            type=RegionType.ISRAEL,
            control=ControlStatus.ISRAEL,
            strategic_value="medium",
            idf_troops=1000,
            civilian_population=30000,
            evacuated=25000,
            threats=[ThreatType.ROCKETS],
            intel_confidence=95,
        ),
        "ashkelon": Region(
            id="ashkelon",
            name="Ashkelon",
            type=RegionType.ISRAEL,
            control=ControlStatus.ISRAEL,
            strategic_value="medium",
            idf_troops=500,
            civilian_population=150000,
            threats=[ThreatType.ROCKETS],
            intel_confidence=95,
        ),
        "northern_border": Region(
            id="northern_border",
            name="Northern Border (Lebanon)",
            type=RegionType.BORDER,
            control=ControlStatus.ISRAEL,
            strategic_value="critical",
            idf_troops=10000,
            civilian_population=80000,
            evacuated=60000,
            threats=[ThreatType.HEZBOLLAH, ThreatType.ROCKETS],
            intel_confidence=70,
        ),

        # West Bank
        "west_bank_north": Region(
            id="west_bank_north",
            name="Northern West Bank",
            type=RegionType.WEST_BANK,
            control=ControlStatus.PA,
            strategic_value="medium",
            idf_troops=2000,
            civilian_population=500000,
            threats=[ThreatType.MILITANTS],
            intel_confidence=60,
        ),
        "west_bank_south": Region(
            id="west_bank_south",
            name="Southern West Bank",
            type=RegionType.WEST_BANK,
            control=ControlStatus.PA,
            strategic_value="medium",
            idf_troops=1500,
            civilian_population=400000,
            threats=[ThreatType.MILITANTS],
            intel_confidence=65,
        ),
    }


def create_initial_operations() -> list[MilitaryOperation]:
    """Create initial military operations for October 7."""
    return [
        MilitaryOperation(
            name="Iron Swords - Air Campaign",
            type=OperationType.AIR_STRIKE,
            status=OperationStatus.ACTIVE,
            region_id="gaza_city",
            target_regions=["gaza_north", "gaza_city", "khan_yunis"],
            started_day=1,
            estimated_days=30,
            troops_committed=0,  # Air force
            daily_cost=3,
            objectives=[
                "Destroy Hamas command centers",
                "Eliminate rocket launch sites",
                "Degrade tunnel network",
            ],
        ),
    ]
