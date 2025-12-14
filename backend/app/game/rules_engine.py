"""Rules Engine - deterministic game rules that trigger consequences."""

from typing import TYPE_CHECKING
from app.game.consequences import (
    Consequence, GameOver, GameOverReason, ResourceChange, StanceChange,
    WeaponsEmbargo, DiplomaticPressure, OperationDegraded, HostagesDied,
    CoalitionWithdrawal, Notification, SituationCreated
)
from app.game.situations import (
    create_us_pressure_situation, create_coalition_crisis_situation
)

if TYPE_CHECKING:
    from app.game.world_state import WorldState


class RulesEngine:
    """
    Deterministic rules engine that checks game state and triggers consequences.

    Rules are checked after every action/decision and at the start of each day.
    """

    def __init__(self):
        # Track which rules have already fired (to prevent spam)
        self.fired_rules: set[str] = set()
        # Track consecutive days for threshold rules
        self.consecutive_counters: dict[str, int] = {}

    def check_all(self, state: "WorldState") -> list[Consequence]:
        """Check all rules and return triggered consequences."""
        consequences = []

        # === GAME OVER CONDITIONS ===
        consequences.extend(self._check_coalition_collapse(state))
        consequences.extend(self._check_pm_removal(state))
        consequences.extend(self._check_all_hostages_dead(state))
        consequences.extend(self._check_military_mutiny(state))
        consequences.extend(self._check_international_isolation(state))

        # === RESOURCE RULES ===
        consequences.extend(self._check_weapons_shortage(state))
        consequences.extend(self._check_budget_crisis(state))

        # === INTERNATIONAL RULES ===
        consequences.extend(self._check_us_relations(state))
        consequences.extend(self._check_un_pressure(state))

        # === COALITION RULES ===
        consequences.extend(self._check_party_satisfaction(state))

        # === MILITARY RULES ===
        consequences.extend(self._check_operation_effectiveness(state))

        return consequences

    # === GAME OVER CHECKS ===

    def _check_coalition_collapse(self, state: "WorldState") -> list[Consequence]:
        """Coalition loses majority = game over."""
        if state.game_over:
            return []

        if not state.coalition.has_majority:
            state.game_over = True
            state.game_over_reason = "coalition_collapse"
            return [GameOver(
                reason=GameOverReason.COALITION_COLLAPSE,
                message=f"Coalition collapsed! Only {state.coalition.coalition_seats} seats remain (need {61}).",
                data={"seats": state.coalition.coalition_seats}
            )]
        return []

    def _check_pm_removal(self, state: "WorldState") -> list[Consequence]:
        """PM approval below 15% for 10 consecutive days = removed."""
        if state.game_over:
            return []

        key = "pm_removal_counter"
        if state.domestic.effective_approval < 15:
            self.consecutive_counters[key] = self.consecutive_counters.get(key, 0) + 1
            if self.consecutive_counters[key] >= 10:
                state.game_over = True
                state.game_over_reason = "pm_removed"
                return [GameOver(
                    reason=GameOverReason.PM_REMOVED,
                    message="Public confidence lost. The Knesset has voted no-confidence.",
                    data={"approval": state.domestic.effective_approval, "days_critical": 10}
                )]
            elif self.consecutive_counters[key] == 5:
                return [Notification(
                    title="Warning: Approval Critical",
                    message=f"Approval at {state.domestic.effective_approval}% for 5 days. Coalition partners restless.",
                    severity="high"
                )]
        else:
            self.consecutive_counters[key] = 0
        return []

    def _check_all_hostages_dead(self, state: "WorldState") -> list[Consequence]:
        """All hostages dead = game over (failed)."""
        if state.game_over:
            return []

        if state.hostages.alive == 0 and state.hostages.total_taken > 0:
            state.game_over = True
            state.game_over_reason = "all_hostages_dead"
            return [GameOver(
                reason=GameOverReason.ALL_HOSTAGES_DEAD,
                message="All hostages have perished. The nation mourns. Your government cannot survive.",
                data={"deceased": state.hostages.deceased}
            )]
        return []

    def _check_military_mutiny(self, state: "WorldState") -> list[Consequence]:
        """IDF morale below 20 = refuses orders."""
        if state.game_over:
            return []

        if state.military.morale < 20:
            state.game_over = True
            state.game_over_reason = "military_mutiny"
            return [GameOver(
                reason=GameOverReason.MILITARY_MUTINY,
                message="IDF commanders refuse to execute orders. Military leadership demands your resignation.",
                data={"morale": state.military.morale}
            )]
        elif state.military.morale < 40 and "low_morale_warning" not in self.fired_rules:
            self.fired_rules.add("low_morale_warning")
            return [Notification(
                title="IDF Chief: Morale Dangerously Low",
                message="Military leadership warns that troop morale is critically low.",
                severity="high"
            )]
        return []

    def _check_international_isolation(self, state: "WorldState") -> list[Consequence]:
        """US, EU, and UN all hostile = isolated."""
        if state.game_over:
            return []

        if state.international.isolated:
            state.game_over = True
            state.game_over_reason = "international_isolation"
            return [GameOver(
                reason=GameOverReason.INTERNATIONAL_ISOLATION,
                message="Israel completely isolated. Sanctions crippling economy. Government cannot continue.",
                data={
                    "us_stance": state.international.us_stance,
                    "eu_stance": state.international.eu_stance,
                    "un_stance": state.international.un_stance
                }
            )]
        return []

    # === RESOURCE RULES ===

    def _check_weapons_shortage(self, state: "WorldState") -> list[Consequence]:
        """Low weapon stockpile degrades operations."""
        consequences = []

        if state.resources.weapon_stockpile < 20:
            # Critical shortage - all operations degraded
            for op in state.operations:
                op.effectiveness *= 0.5
            if "weapons_critical" not in self.fired_rules:
                self.fired_rules.add("weapons_critical")
                consequences.append(Notification(
                    title="Critical Weapons Shortage",
                    message="Ammunition reserves critical. Operations significantly degraded.",
                    severity="critical"
                ))
        elif state.resources.weapon_stockpile < 40:
            # Low - operations slightly degraded
            for op in state.operations:
                op.effectiveness *= 0.8
            if "weapons_low" not in self.fired_rules:
                self.fired_rules.add("weapons_low")
                consequences.append(Notification(
                    title="Weapons Running Low",
                    message="IDF logistics report ammunition reserves running low.",
                    severity="high"
                ))

        return consequences

    def _check_budget_crisis(self, state: "WorldState") -> list[Consequence]:
        """Budget depletion affects operations."""
        if state.resources.budget <= 0:
            if "budget_depleted" not in self.fired_rules:
                self.fired_rules.add("budget_depleted")
                return [Notification(
                    title="Budget Depleted",
                    message="War budget exhausted. Emergency measures required.",
                    severity="critical"
                )]
        elif state.resources.budget < 20:
            if "budget_low" not in self.fired_rules:
                self.fired_rules.add("budget_low")
                return [Notification(
                    title="Budget Running Low",
                    message="Finance Ministry warns: War budget nearly depleted.",
                    severity="high"
                )]
        return []

    # === INTERNATIONAL RULES ===

    def _check_us_relations(self, state: "WorldState") -> list[Consequence]:
        """US stance affects weapons flow."""
        consequences = []
        stance = state.international.us_stance

        # Weapons embargo at very low relations
        if stance < 30 and state.resources.us_weapons_flowing:
            state.resources.us_weapons_flowing = False
            consequences.append(WeaponsEmbargo(
                source="usa",
                message="United States suspends weapons deliveries to Israel.",
                severity="critical",
                weapon_types=["artillery", "precision_munitions", "aircraft_parts"]
            ))

        # Resume weapons if relations improve
        elif stance >= 40 and not state.resources.us_weapons_flowing:
            state.resources.us_weapons_flowing = True
            consequences.append(Notification(
                title="US Weapons Flow Resumed",
                message="United States resumes military aid to Israel.",
                severity="medium"
            ))

        # Warning at medium-low relations
        elif stance < 50 and "us_concern_warning" not in self.fired_rules:
            self.fired_rules.add("us_concern_warning")
            consequences.append(Notification(
                title="US Expresses Concern",
                message="State Department spokesperson expresses 'deep concern' about Israeli actions.",
                severity="medium"
            ))

        return consequences

    def _check_un_pressure(self, state: "WorldState") -> list[Consequence]:
        """UN resolutions create pressure."""
        if state.international.un_resolutions_against >= 3:
            if "un_pressure_high" not in self.fired_rules:
                self.fired_rules.add("un_pressure_high")
                return [Notification(
                    title="UN Pressure Mounting",
                    message=f"{state.international.un_resolutions_against} UN resolutions against Israel. International legitimacy eroding.",
                    severity="high"
                )]
        return []

    # === COALITION RULES ===

    def _check_party_satisfaction(self, state: "WorldState") -> list[Consequence]:
        """Low party satisfaction = withdrawal risk."""
        consequences = []

        for party_id in list(state.coalition.coalition_parties):
            satisfaction = state.coalition.party_satisfaction.get(party_id, 50)

            # Critical dissatisfaction
            if satisfaction < 20:
                # Party withdraws
                seats_lost = state.coalition.withdraw_party(party_id)
                consequences.append(CoalitionWithdrawal(
                    party_id=party_id,
                    seats_lost=seats_lost,
                    remaining_seats=state.coalition.coalition_seats,
                    reason="policy_disagreement",
                    message=f"{party_id} withdraws from coalition! {seats_lost} seats lost.",
                    severity="critical"
                ))

            # Warning at low satisfaction
            elif satisfaction < 35:
                warning_key = f"party_warning_{party_id}"
                if warning_key not in self.fired_rules:
                    self.fired_rules.add(warning_key)
                    consequences.append(Notification(
                        title=f"{party_id} Threatens Withdrawal",
                        message=f"Coalition partner {party_id} expressing serious concerns.",
                        severity="high"
                    ))

        return consequences

    # === MILITARY RULES ===

    def _check_operation_effectiveness(self, state: "WorldState") -> list[Consequence]:
        """Check if operations should fail due to low effectiveness."""
        consequences = []

        for op in state.operations:
            if op.effectiveness < 0.3:
                if f"op_failing_{op.id}" not in self.fired_rules:
                    self.fired_rules.add(f"op_failing_{op.id}")
                    consequences.append(OperationDegraded(
                        operation_id=op.id,
                        effectiveness_multiplier=op.effectiveness,
                        reason="resource_shortage",
                        message=f"Operation '{op.name}' severely degraded due to resource shortages.",
                        severity="high"
                    ))

        return consequences

    def reset_fired_rules(self) -> None:
        """Reset fired rules for new game or testing."""
        self.fired_rules.clear()
        self.consecutive_counters.clear()


# === CONSEQUENCE APPLIER ===

def apply_consequences(state: "WorldState", consequences: list[Consequence]) -> None:
    """Apply a list of consequences to the world state."""

    for c in consequences:
        if isinstance(c, StanceChange):
            if c.entity_id == "usa":
                state.international.us_stance = max(0, min(100, state.international.us_stance + c.delta))
            elif c.entity_id == "eu":
                state.international.eu_stance = max(0, min(100, state.international.eu_stance + c.delta))
            elif c.entity_id == "public":
                state.domestic.approval = max(0, min(100, state.domestic.approval + c.delta))
            # For party satisfaction
            elif c.entity_id in state.coalition.party_satisfaction:
                current = state.coalition.party_satisfaction[c.entity_id]
                state.coalition.party_satisfaction[c.entity_id] = max(0, min(100, current + c.delta))

        elif isinstance(c, ResourceChange):
            if hasattr(state.resources, c.resource):
                current = getattr(state.resources, c.resource)
                setattr(state.resources, c.resource, max(0, current + c.delta))

        elif isinstance(c, HostagesDied):
            state.hostages.killed(c.count)

        elif isinstance(c, CoalitionWithdrawal):
            # Already handled in the check, but update remaining seats
            pass

        elif isinstance(c, WeaponsEmbargo):
            if c.source == "usa":
                state.resources.us_weapons_flowing = False

        elif isinstance(c, GameOver):
            state.game_over = True
            state.game_over_reason = c.reason.value
