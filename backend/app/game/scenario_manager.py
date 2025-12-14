"""Scenario Manager - provides event variety and prevents repetition."""

import random
from dataclasses import dataclass, field
from typing import Optional, Any
from enum import Enum


class EventCategory(str, Enum):
    """Event categories with specific focus areas."""
    MILITARY_CRISIS = "military_crisis"
    HOSTAGE_DEVELOPMENT = "hostage_development"
    COALITION_POLITICS = "coalition_politics"
    INTERNATIONAL_PRESSURE = "international_pressure"
    DOMESTIC_UNREST = "domestic_unrest"
    INTELLIGENCE_REPORT = "intelligence_report"
    HUMANITARIAN = "humanitarian"
    MEDIA_CRISIS = "media_crisis"


# Category weights - how likely each category is to be selected
CATEGORY_WEIGHTS = {
    EventCategory.MILITARY_CRISIS: 0.22,
    EventCategory.HOSTAGE_DEVELOPMENT: 0.20,
    EventCategory.COALITION_POLITICS: 0.14,
    EventCategory.INTERNATIONAL_PRESSURE: 0.14,
    EventCategory.DOMESTIC_UNREST: 0.10,
    EventCategory.INTELLIGENCE_REPORT: 0.10,
    EventCategory.HUMANITARIAN: 0.05,
    EventCategory.MEDIA_CRISIS: 0.05,
}


@dataclass
class ScenarioTrigger:
    """A triggered scenario for specific conditions."""
    id: str
    title: str
    category: EventCategory
    description: str
    trigger_day: Optional[int] = None  # Triggers on specific day
    trigger_condition: Optional[str] = None  # Condition to check
    one_time: bool = True  # Only triggers once
    priority: int = 1  # Higher = more important


# Day-specific triggers for narrative moments
DAY_TRIGGERS: dict[int, list[ScenarioTrigger]] = {
    3: [
        ScenarioTrigger(
            id="first_burial",
            title="First Mass Funeral",
            category=EventCategory.DOMESTIC_UNREST,
            description="The first mass funeral for October 7 victims. Grief turns to anger. Families demand action.",
        ),
    ],
    5: [
        ScenarioTrigger(
            id="reserves_strain",
            title="Reserve Mobilization Strain",
            category=EventCategory.DOMESTIC_UNREST,
            description="300,000 reservists mobilized. Economy feels the strain. Businesses demand timeline.",
        ),
    ],
    7: [
        ScenarioTrigger(
            id="us_secretary_call",
            title="US Secretary of State Call",
            category=EventCategory.INTERNATIONAL_PRESSURE,
            description="Blinken requests call. US wants to discuss humanitarian corridor and ground operation plans.",
        ),
    ],
    10: [
        ScenarioTrigger(
            id="first_hostage_video",
            title="Hamas Releases Hostage Video",
            category=EventCategory.HOSTAGE_DEVELOPMENT,
            description="Hamas releases propaganda video of hostages. Families demand immediate action. Public outraged.",
        ),
    ],
    14: [
        ScenarioTrigger(
            id="ground_invasion_pressure",
            title="Ground Invasion Decision Point",
            category=EventCategory.MILITARY_CRISIS,
            description="IDF reports readiness for ground operation. War Cabinet split. World watches.",
        ),
    ],
    21: [
        ScenarioTrigger(
            id="coalition_ultimatum",
            title="Coalition Partner Ultimatum",
            category=EventCategory.COALITION_POLITICS,
            description="Ben Gvir threatens to leave coalition unless ground operation proceeds immediately.",
        ),
    ],
    28: [
        ScenarioTrigger(
            id="hostage_deadline",
            title="Hamas Issues Deadline",
            category=EventCategory.HOSTAGE_DEVELOPMENT,
            description="Hamas sets 72-hour deadline. Threatens to execute hostages if ground operation continues.",
        ),
    ],
    30: [
        ScenarioTrigger(
            id="un_resolution",
            title="UN Security Council Vote",
            category=EventCategory.INTERNATIONAL_PRESSURE,
            description="UN Security Council votes on ceasefire resolution. US considering abstention.",
        ),
    ],
    45: [
        ScenarioTrigger(
            id="hostage_deal_offer",
            title="Major Hostage Deal Proposal",
            category=EventCategory.HOSTAGE_DEVELOPMENT,
            description="Qatar mediates significant deal: 50 hostages for 150 prisoners and 5-day pause.",
        ),
    ],
    60: [
        ScenarioTrigger(
            id="rafah_decision",
            title="Rafah Operation Decision",
            category=EventCategory.MILITARY_CRISIS,
            description="IDF requests approval for Rafah operation. Last Hamas stronghold. Maximum international pressure.",
        ),
    ],
}


# Conditional triggers - check world state
CONDITIONAL_TRIGGERS: list[ScenarioTrigger] = [
    ScenarioTrigger(
        id="approval_crisis",
        title="Public Confidence Crisis",
        category=EventCategory.DOMESTIC_UNREST,
        description="Your approval rating has plummeted. Media calls for accountability. Opposition smells blood.",
        trigger_condition="approval < 30",
        priority=2,
    ),
    ScenarioTrigger(
        id="coalition_collapse_risk",
        title="Coalition on the Brink",
        category=EventCategory.COALITION_POLITICS,
        description="Multiple coalition partners threaten to leave. Government stability at risk.",
        trigger_condition="coalition_seats < 61",
        priority=3,
    ),
    ScenarioTrigger(
        id="budget_crisis",
        title="War Budget Crisis",
        category=EventCategory.DOMESTIC_UNREST,
        description="War costs spiraling. Treasury warns of deficit. Must cut domestic programs or seek emergency aid.",
        trigger_condition="budget < 50",
        priority=2,
    ),
    ScenarioTrigger(
        id="hostage_breakthrough",
        title="Hostage Negotiation Breakthrough",
        category=EventCategory.HOSTAGE_DEVELOPMENT,
        description="Qatar signals Hamas flexibility. Window for deal. But military opposes pause.",
        trigger_condition="hostages_held > 100 and day > 20",
        priority=2,
    ),
    ScenarioTrigger(
        id="international_isolation",
        title="Growing International Isolation",
        category=EventCategory.INTERNATIONAL_PRESSURE,
        description="Multiple countries recall ambassadors. UN votes escalating. Even allies distance themselves.",
        trigger_condition="international_standing < 30",
        priority=2,
    ),
]


# Unique scenario bank - one-time events
UNIQUE_SCENARIOS: list[ScenarioTrigger] = [
    # Military
    ScenarioTrigger(
        id="friendly_fire",
        title="Friendly Fire Incident",
        category=EventCategory.MILITARY_CRISIS,
        description="IDF unit accidentally fires on hostages during rescue attempt. 3 killed. Media firestorm.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="tunnel_discovery",
        title="Major Tunnel Network Found",
        category=EventCategory.INTELLIGENCE_REPORT,
        description="Mossad reveals tunnel under Israeli town. Planned October 7-style attack. Public terrified.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="hezbollah_escalation",
        title="Hezbollah Major Attack",
        category=EventCategory.MILITARY_CRISIS,
        description="Hezbollah fires 100+ rockets at northern Israel. 5 killed. IDF requests approval for Lebanon response.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="iran_threat",
        title="Iranian Threat Intelligence",
        category=EventCategory.INTELLIGENCE_REPORT,
        description="Mossad intercepts Iranian plans to attack Israel directly. IRGC mobilizing. US offering coordination.",
        one_time=True,
    ),

    # Hostages
    ScenarioTrigger(
        id="hostage_escape",
        title="Hostage Escapes Gaza",
        category=EventCategory.HOSTAGE_DEVELOPMENT,
        description="Israeli hostage escapes captivity. Provides crucial intelligence. Hamas threatens remaining hostages.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="hostage_death_confirmed",
        title="Hostage Deaths Confirmed",
        category=EventCategory.HOSTAGE_DEVELOPMENT,
        description="IDF confirms 5 hostages killed in captivity. Families devastated. Pressure for deal intensifies.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="secret_channel",
        title="Secret Hamas Channel Opens",
        category=EventCategory.HOSTAGE_DEVELOPMENT,
        description="Shabak establishes secret communication with Hamas moderate faction. Potential breakthrough.",
        one_time=True,
    ),

    # Political
    ScenarioTrigger(
        id="minister_resignation",
        title="Key Minister Resigns",
        category=EventCategory.COALITION_POLITICS,
        description="Cabinet minister resigns in protest over war conduct. Takes 4 MKs with him. Coalition shaken.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="opposition_cooperation",
        title="Opposition Offers Unity",
        category=EventCategory.COALITION_POLITICS,
        description="Gantz offers emergency unity government. Would strengthen war effort but dilute your power.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="corruption_leak",
        title="Corruption Investigation Leak",
        category=EventCategory.MEDIA_CRISIS,
        description="Media leaks ongoing investigation of cabinet member. War or not, scandal erupts.",
        one_time=True,
    ),

    # International
    ScenarioTrigger(
        id="us_arms_pause",
        title="US Pauses Arms Shipment",
        category=EventCategory.INTERNATIONAL_PRESSURE,
        description="Biden administration pauses 2000lb bomb shipment. Signals displeasure with Rafah plans.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="icc_warrant",
        title="ICC Arrest Warrant Threat",
        category=EventCategory.INTERNATIONAL_PRESSURE,
        description="ICC prosecutor announces investigation. May seek arrest warrants for Israeli officials.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="arab_peace_offer",
        title="Arab States Peace Initiative",
        category=EventCategory.INTERNATIONAL_PRESSURE,
        description="Saudi-led initiative: normalization in exchange for Palestinian state timeline. Historic opportunity.",
        one_time=True,
    ),

    # Humanitarian
    ScenarioTrigger(
        id="hospital_strike",
        title="Hospital Strike Controversy",
        category=EventCategory.HUMANITARIAN,
        description="IDF strikes hospital compound. Gaza claims 500 dead. Evidence unclear. Global condemnation.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="aid_worker_deaths",
        title="Aid Workers Killed",
        category=EventCategory.HUMANITARIAN,
        description="IDF strike kills 7 international aid workers. Organizations threaten to withdraw. Allies furious.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="famine_warning",
        title="UN Famine Declaration",
        category=EventCategory.HUMANITARIAN,
        description="UN declares famine conditions in northern Gaza. Demands immediate humanitarian access.",
        one_time=True,
    ),

    # Domestic
    ScenarioTrigger(
        id="hostage_family_protest",
        title="Hostage Families Storm Knesset",
        category=EventCategory.DOMESTIC_UNREST,
        description="Hostage families break into Knesset plenum. Demand meeting. Live on TV. Nation watching.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="reservist_protest",
        title="Reservists Refuse Orders",
        category=EventCategory.DOMESTIC_UNREST,
        description="Group of reservists announce refusal to serve in Gaza. Cite moral concerns. Media frenzy.",
        one_time=True,
    ),
    ScenarioTrigger(
        id="tech_sector_warning",
        title="Tech Sector Economic Warning",
        category=EventCategory.DOMESTIC_UNREST,
        description="Major tech companies threaten to relocate. Reservist call-up devastating startups.",
        one_time=True,
    ),
]


# Recurring scenario templates (can happen multiple times with variations)
RECURRING_TEMPLATES: dict[EventCategory, list[dict[str, Any]]] = {
    EventCategory.MILITARY_CRISIS: [
        {
            "title_template": "IDF Operation in {location}",
            "description_template": "IDF requests approval for {operation_type} in {location}. {intel_source} confirms {target_type} presence.",
            "variables": {
                "location": ["Khan Yunis", "Jabaliya", "Rafah", "Nuseirat", "Shejaiya"],
                "operation_type": ["targeted strike", "ground assault", "tunnel destruction", "weapons depot raid"],
                "intel_source": ["Mossad", "Shabak", "Unit 8200", "Drone surveillance"],
                "target_type": ["Hamas command", "rocket launchers", "hostage holding site", "tunnel network"],
            },
        },
        {
            "title_template": "Rocket Barrage from {source}",
            "description_template": "{count} rockets fired at {target}. Iron Dome intercepts most. {casualties} casualties reported.",
            "variables": {
                "source": ["Gaza", "Lebanon", "Syria"],
                "count": ["50+", "100+", "200+"],
                "target": ["Tel Aviv", "Beer Sheva", "Haifa", "northern communities"],
                "casualties": ["No", "Minor", "Several", "Multiple"],
            },
        },
    ],
    EventCategory.COALITION_POLITICS: [
        {
            "title_template": "{party} Demands {demand}",
            "description_template": "{leader} threatens coalition exit unless {demand}. Claims {justification}.",
            "variables": {
                "party": ["Shas", "UTJ", "Religious Zionism", "Otzma Yehudit"],
                "leader": ["Deri", "Goldknopf", "Smotrich", "Ben Gvir"],
                "demand": ["harder Gaza response", "yeshiva funding increase", "settlement expansion", "judicial reform continuation"],
                "justification": ["voters demand action", "coalition agreement", "national security requires it", "we kept our word, now you keep yours"],
            },
        },
    ],
    EventCategory.INTERNATIONAL_PRESSURE: [
        {
            "title_template": "{country} {action}",
            "description_template": "{leader} {action}. Cites {reason}. {consequence}.",
            "variables": {
                "country": ["France", "UK", "Germany", "EU", "UN"],
                "leader": ["Foreign Minister", "Ambassador", "Prime Minister", "Secretary-General"],
                "action": ["demands immediate ceasefire", "threatens sanctions", "recalls ambassador", "proposes resolution"],
                "reason": ["humanitarian concerns", "civilian casualties", "proportionality questions", "international law"],
                "consequence": ["Diplomatic pressure mounting", "Alliance strain evident", "Media amplifies criticism"],
            },
        },
    ],
    EventCategory.HOSTAGE_DEVELOPMENT: [
        {
            "title_template": "Hostage {development}",
            "description_template": "{source} reports {development}. Families {reaction}. {implication}.",
            "variables": {
                "development": ["health concerns", "new video released", "proof of life demanded", "negotiation progress"],
                "source": ["Qatar mediators", "Red Cross", "Egyptian intelligence", "Hamas statement"],
                "reaction": ["demand immediate action", "plead for deal", "criticize government pace", "organize protest"],
                "implication": ["Window may be closing", "Pressure for deal mounts", "Military timeline complicated"],
            },
        },
    ],
}


@dataclass
class ScenarioManager:
    """Manages scenario variety and prevents repetition."""

    recent_categories: list[EventCategory] = field(default_factory=list)
    used_unique_scenarios: set[str] = field(default_factory=set)
    used_day_triggers: set[str] = field(default_factory=set)
    triggered_conditions: set[str] = field(default_factory=set)
    max_recent: int = 5  # Track last 5 categories

    def get_next_scenario_hint(
        self,
        current_day: int,
        world_state: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Get hints for the next scenario to generate.
        Returns category, any triggered scenarios, and context.
        """
        hints = {
            "suggested_category": None,
            "triggered_scenario": None,
            "avoid_categories": [],
            "context_notes": [],
            "recurring_template": None,
        }

        # Check day triggers first (highest priority)
        triggered = self._check_day_triggers(current_day)
        if triggered:
            hints["triggered_scenario"] = triggered
            hints["suggested_category"] = triggered.category
            return hints

        # Check conditional triggers
        conditional = self._check_conditional_triggers(world_state, current_day)
        if conditional:
            hints["triggered_scenario"] = conditional
            hints["suggested_category"] = conditional.category
            return hints

        # Maybe use a unique scenario (20% chance if available)
        if random.random() < 0.20:
            unique = self._get_available_unique_scenario(current_day)
            if unique:
                hints["triggered_scenario"] = unique
                hints["suggested_category"] = unique.category
                return hints

        # Regular category selection with anti-repetition
        hints["avoid_categories"] = self._get_overused_categories()
        hints["suggested_category"] = self._weighted_category_selection(
            hints["avoid_categories"]
        )

        # Add recurring template if applicable
        if hints["suggested_category"] in RECURRING_TEMPLATES:
            hints["recurring_template"] = self._get_recurring_template(
                hints["suggested_category"]
            )

        # Add context notes based on world state
        hints["context_notes"] = self._generate_context_notes(world_state, current_day)

        return hints

    def record_event(self, category: EventCategory, scenario_id: Optional[str] = None):
        """Record that an event was generated."""
        self.recent_categories.append(category)
        if len(self.recent_categories) > self.max_recent:
            self.recent_categories.pop(0)

        if scenario_id:
            self.used_unique_scenarios.add(scenario_id)

    def _check_day_triggers(self, current_day: int) -> Optional[ScenarioTrigger]:
        """Check for day-specific triggers."""
        if current_day not in DAY_TRIGGERS:
            return None

        for trigger in DAY_TRIGGERS[current_day]:
            if trigger.id not in self.used_day_triggers:
                self.used_day_triggers.add(trigger.id)
                return trigger

        return None

    def _check_conditional_triggers(
        self,
        world_state: dict[str, Any],
        current_day: int,
    ) -> Optional[ScenarioTrigger]:
        """Check conditional triggers against world state."""
        for trigger in CONDITIONAL_TRIGGERS:
            if trigger.id in self.triggered_conditions:
                continue

            if self._evaluate_condition(trigger.trigger_condition, world_state, current_day):
                self.triggered_conditions.add(trigger.id)
                return trigger

        return None

    def _evaluate_condition(
        self,
        condition: str,
        world_state: dict[str, Any],
        current_day: int,
    ) -> bool:
        """Evaluate a condition string against world state."""
        if not condition:
            return False

        # Build evaluation context
        context = {
            "approval": world_state.get("approval", 50),
            "budget": world_state.get("budget", 100),
            "coalition_seats": world_state.get("coalition_seats", 64),
            "hostages_held": world_state.get("hostages_held", 0),
            "international_standing": world_state.get("international_standing", 50),
            "day": current_day,
        }

        try:
            # Safe evaluation with limited context
            return eval(condition, {"__builtins__": {}}, context)
        except Exception:
            return False

    def _get_available_unique_scenario(
        self,
        current_day: int,
    ) -> Optional[ScenarioTrigger]:
        """Get an unused unique scenario appropriate for current day."""
        available = [
            s for s in UNIQUE_SCENARIOS
            if s.id not in self.used_unique_scenarios
        ]

        if not available:
            return None

        # Filter by appropriateness for current day
        # Some scenarios make more sense later in the game
        late_game_ids = {"rafah_decision", "us_arms_pause", "icc_warrant", "famine_warning"}
        if current_day < 30:
            available = [s for s in available if s.id not in late_game_ids]

        return random.choice(available) if available else None

    def _get_overused_categories(self) -> list[EventCategory]:
        """Get categories that have been used too recently."""
        if len(self.recent_categories) < 3:
            return []

        # Count recent occurrences
        from collections import Counter
        counts = Counter(self.recent_categories)

        # Categories used 2+ times in last 5 events
        return [cat for cat, count in counts.items() if count >= 2]

    def _weighted_category_selection(
        self,
        avoid: list[EventCategory],
    ) -> EventCategory:
        """Select category using weights, avoiding overused ones."""
        # Adjust weights
        adjusted = {}
        for cat, weight in CATEGORY_WEIGHTS.items():
            if cat in avoid:
                adjusted[cat] = weight * 0.3  # Reduce but don't eliminate
            else:
                adjusted[cat] = weight

        # Normalize
        total = sum(adjusted.values())
        normalized = {k: v / total for k, v in adjusted.items()}

        # Random selection
        r = random.random()
        cumulative = 0
        for cat, weight in normalized.items():
            cumulative += weight
            if r <= cumulative:
                return cat

        return EventCategory.MILITARY_CRISIS  # Fallback

    def _get_recurring_template(
        self,
        category: EventCategory,
    ) -> Optional[dict[str, Any]]:
        """Get a recurring template with randomized variables."""
        templates = RECURRING_TEMPLATES.get(category, [])
        if not templates:
            return None

        template = random.choice(templates)

        # Fill in random variables
        filled = {
            "title": template["title_template"],
            "description": template["description_template"],
        }

        for var_name, options in template.get("variables", {}).items():
            value = random.choice(options)
            filled["title"] = filled["title"].replace(f"{{{var_name}}}", value)
            filled["description"] = filled["description"].replace(f"{{{var_name}}}", value)

        return filled

    def _generate_context_notes(
        self,
        world_state: dict[str, Any],
        current_day: int,
    ) -> list[str]:
        """Generate context notes for the event generator."""
        notes = []

        approval = world_state.get("approval", 50)
        if approval < 35:
            notes.append("PM approval is critically low - consider domestic pressure events")
        elif approval > 70:
            notes.append("PM has strong support - can take bolder action")

        hostages = world_state.get("hostages_held", 0)
        if hostages > 100:
            notes.append(f"Still {hostages} hostages - this should factor into decisions")

        coalition = world_state.get("coalition_seats", 64)
        if coalition < 62:
            notes.append("Coalition unstable - political events more impactful")

        if current_day > 60:
            notes.append("War has lasted 2+ months - fatigue and international pressure high")
        elif current_day > 30:
            notes.append("One month into war - initial unity fading, criticism growing")
        elif current_day < 7:
            notes.append("First week - focus on immediate crisis response and mobilization")

        return notes

    def to_dict(self) -> dict[str, Any]:
        """Serialize manager state."""
        return {
            "recent_categories": [c.value for c in self.recent_categories],
            "used_unique_scenarios": list(self.used_unique_scenarios),
            "used_day_triggers": list(self.used_day_triggers),
            "triggered_conditions": list(self.triggered_conditions),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ScenarioManager":
        """Deserialize manager state."""
        manager = cls()
        manager.recent_categories = [
            EventCategory(c) for c in data.get("recent_categories", [])
        ]
        manager.used_unique_scenarios = set(data.get("used_unique_scenarios", []))
        manager.used_day_triggers = set(data.get("used_day_triggers", []))
        manager.triggered_conditions = set(data.get("triggered_conditions", []))
        return manager


def map_category_to_event_category(scenario_category: EventCategory) -> str:
    """Map scenario category to event generator category."""
    mapping = {
        EventCategory.MILITARY_CRISIS: "security",
        EventCategory.HOSTAGE_DEVELOPMENT: "security",
        EventCategory.COALITION_POLITICS: "coalition",
        EventCategory.INTERNATIONAL_PRESSURE: "diplomacy",
        EventCategory.DOMESTIC_UNREST: "domestic",
        EventCategory.INTELLIGENCE_REPORT: "security",
        EventCategory.HUMANITARIAN: "diplomacy",
        EventCategory.MEDIA_CRISIS: "domestic",
    }
    return mapping.get(scenario_category, "domestic")
