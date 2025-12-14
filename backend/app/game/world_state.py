"""World State - comprehensive game state model."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Any


# === KNESSET DATA (25th Knesset, 2022) ===
KNESSET_SEATS = {
    "likud": 32,
    "yesh_atid": 24,
    "religious_zionism": 7,
    "national_unity": 12,  # Gantz - joined war cabinet Oct 11
    "shas": 11,
    "united_torah_judaism": 7,
    "yisrael_beiteinu": 6,
    "otzma_yehudit": 6,
    "labor": 4,
    "hadash_taal": 5,
    "raam": 5,
    "noam": 1,
}

# Coalition as of October 2023 (before Oct 7)
INITIAL_COALITION = {
    "likud", "religious_zionism", "shas",
    "united_torah_judaism", "otzma_yehudit", "noam"
}

# War cabinet additions (Oct 11, 2023)
WAR_CABINET_ADDITIONS = {"national_unity"}

MAJORITY_THRESHOLD = 61
TOTAL_SEATS = 120


class PartyStance(Enum):
    """Party stance toward government."""
    COALITION = "coalition"
    WAR_CABINET = "war_cabinet"  # Emergency unity
    OPPOSITION = "opposition"
    CONDITIONAL_SUPPORT = "conditional_support"


@dataclass
class CoalitionState:
    """Tracks Knesset coalition and political stability."""

    # Seat counts per party
    seats: dict[str, int] = field(default_factory=lambda: KNESSET_SEATS.copy())

    # Coalition membership
    coalition_parties: set[str] = field(default_factory=lambda: INITIAL_COALITION.copy())
    war_cabinet_parties: set[str] = field(default_factory=lambda: WAR_CABINET_ADDITIONS.copy())

    # Party satisfaction (0-100, below 30 = withdrawal risk)
    party_satisfaction: dict[str, int] = field(default_factory=dict)

    # Withdrawal warnings issued
    withdrawal_warnings: dict[str, int] = field(default_factory=dict)  # party -> day warned

    @property
    def coalition_seats(self) -> int:
        """Total seats held by coalition parties."""
        return sum(
            self.seats.get(p, 0)
            for p in self.coalition_parties | self.war_cabinet_parties
        )

    @property
    def has_majority(self) -> bool:
        """Check if coalition has Knesset majority."""
        return self.coalition_seats >= MAJORITY_THRESHOLD

    @property
    def margin(self) -> int:
        """Seats above/below majority threshold."""
        return self.coalition_seats - MAJORITY_THRESHOLD

    def party_threatens_withdrawal(self, party_id: str) -> bool:
        """Check if party is threatening to leave."""
        satisfaction = self.party_satisfaction.get(party_id, 50)
        return satisfaction < 30

    def withdraw_party(self, party_id: str) -> int:
        """Remove party from coalition, return seats lost."""
        seats_lost = 0
        if party_id in self.coalition_parties:
            self.coalition_parties.remove(party_id)
            seats_lost = self.seats.get(party_id, 0)
        elif party_id in self.war_cabinet_parties:
            self.war_cabinet_parties.remove(party_id)
            seats_lost = self.seats.get(party_id, 0)
        return seats_lost


@dataclass
class ResourceState:
    """Tracks military and economic resources."""

    # Budget in billions NIS
    budget: int = 100

    # Military resources
    weapon_stockpile: int = 100  # 0-100, affects operation effectiveness
    iron_dome_interceptors: int = 100  # 0-100
    reserve_troops_mobilized: int = 0  # thousands
    reserve_troops_available: int = 360  # thousands (total reserve capacity)

    # Equipment from allies
    us_weapons_flowing: bool = True
    us_aid_package: int = 0  # billions USD

    # Economic indicators
    war_cost_daily: int = 1  # billions NIS per day
    gdp_impact: float = 0.0  # percentage GDP loss

    def consume_daily(self) -> None:
        """Daily resource consumption during war."""
        self.budget = max(0, self.budget - self.war_cost_daily)
        if not self.us_weapons_flowing:
            self.weapon_stockpile = max(0, self.weapon_stockpile - 2)
        self.iron_dome_interceptors = max(0, self.iron_dome_interceptors - 1)


@dataclass
class HostageState:
    """Tracks hostage situation."""

    # Initial: 251 taken on Oct 7
    total_taken: int = 251

    # Current status
    alive: int = 251
    rescued_military: int = 0
    rescued_negotiation: int = 0
    deceased: int = 0
    escaped: int = 0

    # Negotiation state
    active_negotiation: bool = False
    negotiation_phase: str = ""  # "initial", "advanced", "final"
    deal_on_table: Optional[dict] = None  # proposed deal terms

    # Known locations (intelligence)
    known_locations: dict[str, int] = field(default_factory=dict)  # region -> count

    @property
    def held(self) -> int:
        """Hostages currently held."""
        return self.alive

    @property
    def rescued(self) -> int:
        """Total rescued."""
        return self.rescued_military + self.rescued_negotiation

    @property
    def accounted_for(self) -> int:
        """All hostages accounted for."""
        return self.rescued + self.deceased + self.escaped + self.alive

    def rescue(self, count: int, method: str = "military") -> None:
        """Record hostages rescued."""
        actual = min(count, self.alive)
        self.alive -= actual
        if method == "military":
            self.rescued_military += actual
        else:
            self.rescued_negotiation += actual

    def killed(self, count: int) -> None:
        """Record hostages killed."""
        actual = min(count, self.alive)
        self.alive -= actual
        self.deceased += actual


@dataclass
class InternationalState:
    """Tracks international relations and standing."""

    # Key relationships (0-100)
    us_stance: int = 80  # Strong initial support
    eu_stance: int = 60  # Supportive but concerned
    un_stance: int = 40  # Critical
    arab_league_stance: int = 30  # Hostile
    egypt_stance: int = 50  # Complicated (border)
    qatar_stance: int = 35  # Hamas mediator

    # UN resolutions
    un_resolutions_against: int = 0
    us_vetoes_used: int = 0

    # Diplomatic status
    ambassadors_recalled: list[str] = field(default_factory=list)
    sanctions_active: list[str] = field(default_factory=list)

    # Normalization (Abraham Accords)
    normalization_status: str = "frozen"  # "active", "frozen", "collapsed"

    # International pressure
    ceasefire_demands: int = 0  # count of demands
    humanitarian_corridor_demanded: bool = False

    @property
    def isolated(self) -> bool:
        """Check if Israel is internationally isolated."""
        return (
            self.us_stance < 30 and
            self.eu_stance < 30 and
            self.un_stance < 20
        )


@dataclass
class MilitaryState:
    """Tracks IDF state and operations."""

    # IDF morale and readiness
    morale: int = 85  # High after Oct 7 (rally effect)
    readiness: int = 70  # Scrambling initially

    # Casualties
    soldiers_kia: int = 0
    soldiers_wounded: int = 0

    # Operational status
    ground_invasion_started: bool = False
    ground_invasion_day: Optional[int] = None

    # Northern front
    hezbollah_escalation: str = "skirmishes"  # "none", "skirmishes", "limited", "full_war"
    northern_evacuees: int = 60000  # civilians evacuated

    # Southern front
    southern_evacuees: int = 200000  # civilians evacuated from Gaza envelope

    @property
    def effective_strength(self) -> float:
        """Combat effectiveness multiplier."""
        morale_factor = self.morale / 100
        readiness_factor = self.readiness / 100
        return morale_factor * readiness_factor


@dataclass
class DomesticState:
    """Tracks domestic Israeli situation."""

    # Public opinion
    approval: int = 55  # PM approval
    rally_effect: int = 20  # Temporary boost from crisis
    approval_floor: int = 0  # Days below critical threshold

    # Protests
    protest_intensity: int = 0  # 0-100 (pre-war judicial reform protests paused)
    hostage_family_pressure: int = 50  # 0-100

    # Economy
    unemployment_rate: float = 3.5
    inflation_rate: float = 4.0

    # Civil resilience
    home_front_morale: int = 70

    @property
    def effective_approval(self) -> int:
        """Approval including temporary rally effect."""
        return min(100, self.approval + self.rally_effect)

    def decay_rally_effect(self) -> None:
        """Rally effect decays over time."""
        self.rally_effect = max(0, self.rally_effect - 1)


@dataclass
class WorldState:
    """Master container for all game state."""

    # Core state components
    coalition: CoalitionState = field(default_factory=CoalitionState)
    resources: ResourceState = field(default_factory=ResourceState)
    hostages: HostageState = field(default_factory=HostageState)
    international: InternationalState = field(default_factory=InternationalState)
    military: MilitaryState = field(default_factory=MilitaryState)
    domestic: DomesticState = field(default_factory=DomesticState)

    # Game state
    day: int = 1
    game_over: bool = False
    game_over_reason: Optional[str] = None
    victory: bool = False
    victory_type: Optional[str] = None

    # Active situations (imported from situations.py)
    situations: list = field(default_factory=list)

    # Geography (imported from geography.py)
    regions: dict = field(default_factory=dict)
    operations: list = field(default_factory=list)

    # History
    consequence_history: list = field(default_factory=list)

    def advance_day(self) -> list:
        """Advance to next day, return any triggered consequences."""
        from app.game.rules_engine import RulesEngine

        self.day += 1

        # Daily consumption
        self.resources.consume_daily()
        self.domestic.decay_rally_effect()

        # Tick all situations
        consequences = []
        for situation in self.situations:
            situation_consequences = situation.tick(self.day)
            consequences.extend(situation_consequences)

        # Check rules
        engine = RulesEngine()
        rule_consequences = engine.check_all(self)
        consequences.extend(rule_consequences)

        # Record history
        self.consequence_history.extend(consequences)

        return consequences

    def to_context(self) -> dict:
        """Convert to context dict for AI agents."""
        return {
            "day": self.day,
            "approval": self.domestic.effective_approval,
            "budget": self.resources.budget,
            "crisis_mode": True,
            "crisis_type": "hamas_attack",
            "hostages_held": self.hostages.held,
            "hostages_rescued": self.hostages.rescued,
            "hostages_deceased": self.hostages.deceased,
            "coalition_seats": self.coalition.coalition_seats,
            "coalition_majority": self.coalition.has_majority,
            "coalition_margin": self.coalition.margin,
            "weapon_stockpile": self.resources.weapon_stockpile,
            "us_weapons_flowing": self.resources.us_weapons_flowing,
            "us_stance": self.international.us_stance,
            "ground_invasion": self.military.ground_invasion_started,
            "idf_morale": self.military.morale,
            "soldiers_kia": self.military.soldiers_kia,
            "active_situations": [s.to_dict() for s in self.situations],
            "active_operations": [op.to_dict() for op in self.operations] if self.operations else [],
            "game_over": self.game_over,
            "game_over_reason": self.game_over_reason,
        }


def create_october_7_world_state() -> WorldState:
    """Create initial world state for October 7, 2023 scenario."""
    state = WorldState()

    # Initialize coalition with war cabinet
    state.coalition.war_cabinet_parties.add("national_unity")

    # Initialize party satisfaction (unity moment)
    for party in state.coalition.coalition_parties:
        state.coalition.party_satisfaction[party] = 70
    for party in state.coalition.war_cabinet_parties:
        state.coalition.party_satisfaction[party] = 65

    # High initial support
    state.domestic.approval = 55
    state.domestic.rally_effect = 20

    # International support surge
    state.international.us_stance = 85
    state.international.eu_stance = 70

    # Military mobilization
    state.resources.reserve_troops_mobilized = 300  # 300,000 called up
    state.military.readiness = 60  # Still organizing
    state.military.morale = 90  # High motivation

    return state
