"""Situation lifecycle system for ongoing events that require attention."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Callable
import uuid


class SituationType(Enum):
    """Types of ongoing situations."""
    MILITARY_OPERATION = "military_operation"
    HOSTAGE_NEGOTIATION = "hostage_negotiation"
    HOSTAGE_ULTIMATUM = "hostage_ultimatum"
    DIPLOMATIC_DEMAND = "diplomatic_demand"
    COALITION_CRISIS = "coalition_crisis"
    DOMESTIC_PROTEST = "domestic_protest"
    HUMANITARIAN_CRISIS = "humanitarian_crisis"
    INTERNATIONAL_PRESSURE = "international_pressure"
    RESOURCE_SHORTAGE = "resource_shortage"
    NORTHERN_ESCALATION = "northern_escalation"
    CEASEFIRE_NEGOTIATION = "ceasefire_negotiation"


class SituationSeverity(Enum):
    """Severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SituationStatus(Enum):
    """Status of a situation."""
    ACTIVE = "active"
    ESCALATING = "escalating"
    IMPROVING = "improving"
    RESOLVED = "resolved"
    EXPIRED = "expired"
    FAILED = "failed"


@dataclass
class EscalationStep:
    """What happens when a situation escalates."""
    day_threshold: int  # Days ignored before this triggers
    severity: SituationSeverity
    description: str
    consequences: list = field(default_factory=list)  # Consequence objects


@dataclass
class Situation:
    """An ongoing situation requiring PM attention."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: SituationType = SituationType.DIPLOMATIC_DEMAND
    title: str = ""
    description: str = ""
    severity: SituationSeverity = SituationSeverity.MEDIUM
    status: SituationStatus = SituationStatus.ACTIVE

    # Timing
    started_day: int = 1
    deadline_day: Optional[int] = None  # Day by which it must be addressed
    days_ignored: int = 0

    # Progress (for resolvable situations)
    progress: float = 0.0  # 0.0 to 1.0 toward resolution
    resolution_requirements: list[str] = field(default_factory=list)

    # Escalation
    escalation_path: list[EscalationStep] = field(default_factory=list)
    current_escalation: int = 0  # Index in escalation path

    # Failure consequences
    failure_consequences: list = field(default_factory=list)

    # Resolution options
    can_resolve_with: list[str] = field(default_factory=list)  # Action types

    # Related entities
    source_entity: Optional[str] = None  # Who created this situation
    target_entity: Optional[str] = None  # Who it affects

    # Region (if applicable)
    region_id: Optional[str] = None

    # Hostage-specific
    hostages_at_risk: int = 0

    def tick(self, current_day: int) -> list:
        """Advance situation by one day, return consequences."""
        from app.game.consequences import (
            SituationEscalated, SituationResolved, HostagesDied, Notification
        )

        consequences = []

        if self.status not in [SituationStatus.ACTIVE, SituationStatus.ESCALATING]:
            return consequences

        self.days_ignored += 1

        # Check deadline
        if self.deadline_day and current_day >= self.deadline_day:
            if self.status != SituationStatus.RESOLVED:
                self.status = SituationStatus.EXPIRED
                consequences.extend(self.failure_consequences)

                # Special handling for hostage situations
                if self.type == SituationType.HOSTAGE_ULTIMATUM and self.hostages_at_risk > 0:
                    consequences.append(HostagesDied(
                        count=self.hostages_at_risk,
                        cause="deadline_expired",
                        message=f"{self.hostages_at_risk} hostages killed - ultimatum deadline passed",
                        severity="critical"
                    ))

                consequences.append(SituationResolved(
                    situation_id=self.id,
                    resolution="expired",
                    message=f"Situation expired: {self.title}",
                    severity="high"
                ))

                return consequences

        # Check escalation
        if self.escalation_path and self.current_escalation < len(self.escalation_path):
            next_step = self.escalation_path[self.current_escalation]
            if self.days_ignored >= next_step.day_threshold:
                self.current_escalation += 1
                self.severity = next_step.severity
                self.status = SituationStatus.ESCALATING

                consequences.append(SituationEscalated(
                    situation_id=self.id,
                    new_severity=next_step.severity.value,
                    message=next_step.description,
                    severity="high"
                ))
                consequences.extend(next_step.consequences)

        return consequences

    def resolve(self, resolution: str = "success") -> list:
        """Mark situation as resolved."""
        from app.game.consequences import SituationResolved

        self.status = SituationStatus.RESOLVED
        return [SituationResolved(
            situation_id=self.id,
            resolution=resolution,
            message=f"Resolved: {self.title}",
            severity="low"
        )]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type.value,
            "title": self.title,
            "description": self.description,
            "severity": self.severity.value,
            "status": self.status.value,
            "deadline_day": self.deadline_day,
            "days_ignored": self.days_ignored,
            "progress": self.progress,
            "hostages_at_risk": self.hostages_at_risk,
            "source_entity": self.source_entity,
            "region_id": self.region_id,
        }


def create_october_7_situations() -> list[Situation]:
    """Create initial situations for October 7 scenario."""
    from app.game.consequences import (
        StanceChange, ResourceChange, CoalitionWithdrawal,
        DiplomaticPressure, Notification
    )

    return [
        # Immediate crisis situations
        Situation(
            type=SituationType.MILITARY_OPERATION,
            title="Hamas Ground Infiltration",
            description="Thousands of Hamas terrorists have infiltrated southern Israel. IDF forces are responding.",
            severity=SituationSeverity.CRITICAL,
            started_day=1,
            source_entity="hamas",
            region_id="gaza_envelope",
            can_resolve_with=["military_response", "full_mobilization"],
        ),

        Situation(
            type=SituationType.HUMANITARIAN_CRISIS,
            title="Mass Evacuation - South",
            description="200,000 residents of the Gaza envelope need evacuation and temporary housing.",
            severity=SituationSeverity.HIGH,
            started_day=1,
            region_id="gaza_envelope",
            escalation_path=[
                EscalationStep(
                    day_threshold=3,
                    severity=SituationSeverity.CRITICAL,
                    description="Evacuees becoming restless, temporary housing insufficient",
                    consequences=[
                        StanceChange(entity_id="public", delta=-5, message="Evacuee frustration growing")
                    ]
                ),
            ],
        ),

        Situation(
            type=SituationType.NORTHERN_ESCALATION,
            title="Hezbollah Border Tensions",
            description="Hezbollah firing rockets and anti-tank missiles at northern Israel. Risk of second front.",
            severity=SituationSeverity.HIGH,
            started_day=1,
            source_entity="hezbollah",
            region_id="northern_border",
            escalation_path=[
                EscalationStep(
                    day_threshold=7,
                    severity=SituationSeverity.CRITICAL,
                    description="Hezbollah escalation - full war imminent if not deterred",
                    consequences=[
                        Notification(title="IDF Chief warns: Two-front war capability strained", message="")
                    ]
                ),
            ],
        ),

        Situation(
            type=SituationType.INTERNATIONAL_PRESSURE,
            title="International Community Response",
            description="World leaders calling Israel to express support, but also asking about response plans.",
            severity=SituationSeverity.MEDIUM,
            started_day=1,
            source_entity="usa",
            can_resolve_with=["diplomatic_communication", "ally_coordination"],
        ),

        Situation(
            type=SituationType.HOSTAGE_NEGOTIATION,
            title="Hostage Crisis - Initial Assessment",
            description="251 hostages taken to Gaza. Families demanding government action. No contact with Hamas yet.",
            severity=SituationSeverity.CRITICAL,
            started_day=1,
            hostages_at_risk=251,
            escalation_path=[
                EscalationStep(
                    day_threshold=5,
                    severity=SituationSeverity.CRITICAL,
                    description="Hostage families organizing protests, demanding negotiation",
                    consequences=[
                        StanceChange(entity_id="public", delta=-3, message="Hostage families pressure mounting")
                    ]
                ),
                EscalationStep(
                    day_threshold=14,
                    severity=SituationSeverity.CRITICAL,
                    description="Hamas releases hostage video - public pressure intensifies",
                    consequences=[
                        StanceChange(entity_id="public", delta=-5, message="Hostage video shocks nation")
                    ]
                ),
            ],
        ),
    ]


def create_us_pressure_situation(demand: str, deadline_days: int) -> Situation:
    """Factory for US diplomatic pressure situations."""
    from app.game.consequences import StanceChange, WeaponsEmbargo

    return Situation(
        type=SituationType.DIPLOMATIC_DEMAND,
        title=f"US Demands: {demand}",
        description=f"The Biden administration is demanding Israel {demand}. Failure to comply may affect military aid.",
        severity=SituationSeverity.HIGH,
        source_entity="usa",
        deadline_day=deadline_days,
        escalation_path=[
            EscalationStep(
                day_threshold=3,
                severity=SituationSeverity.HIGH,
                description="US publicly expresses 'concern' about Israeli actions",
                consequences=[
                    StanceChange(entity_id="usa", delta=-10, message="US concern growing")
                ]
            ),
            EscalationStep(
                day_threshold=5,
                severity=SituationSeverity.CRITICAL,
                description="US threatens to delay weapons shipments",
                consequences=[
                    StanceChange(entity_id="usa", delta=-10, message="US threatening weapons delay")
                ]
            ),
        ],
        failure_consequences=[
            StanceChange(entity_id="usa", delta=-20, message="US relations damaged"),
            WeaponsEmbargo(source="usa", message="US pausing certain weapons deliveries")
        ],
        can_resolve_with=["comply_with_demand", "negotiate_compromise", "provide_assurances"],
    )


def create_coalition_crisis_situation(party_id: str, party_name: str, issue: str) -> Situation:
    """Factory for coalition crisis situations."""
    from app.game.consequences import CoalitionWithdrawal

    return Situation(
        type=SituationType.COALITION_CRISIS,
        title=f"{party_name} Threatens Withdrawal",
        description=f"{party_name} is threatening to leave the coalition over {issue}.",
        severity=SituationSeverity.HIGH,
        source_entity=party_id,
        deadline_day=7,  # One week to address
        escalation_path=[
            EscalationStep(
                day_threshold=3,
                severity=SituationSeverity.HIGH,
                description=f"{party_name} leader makes public statement criticizing PM",
                consequences=[]
            ),
            EscalationStep(
                day_threshold=5,
                severity=SituationSeverity.CRITICAL,
                description=f"{party_name} ministers skip cabinet meeting",
                consequences=[]
            ),
        ],
        failure_consequences=[
            CoalitionWithdrawal(
                party_id=party_id,
                reason=issue,
                message=f"{party_name} withdraws from coalition"
            )
        ],
        can_resolve_with=["negotiate_with_party", "policy_concession", "leadership_meeting"],
    )


def create_hostage_ultimatum(hostage_count: int, deadline_days: int, demand: str) -> Situation:
    """Factory for hostage ultimatum situations."""
    return Situation(
        type=SituationType.HOSTAGE_ULTIMATUM,
        title=f"Hamas Ultimatum: {demand}",
        description=f"Hamas threatens to execute {hostage_count} hostages unless Israel {demand}.",
        severity=SituationSeverity.CRITICAL,
        source_entity="hamas",
        deadline_day=deadline_days,
        hostages_at_risk=hostage_count,
        can_resolve_with=["negotiate", "military_rescue", "comply_with_demand"],
    )
