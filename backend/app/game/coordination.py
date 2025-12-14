"""Multi-entity coordination system for complex actions."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Any
from datetime import datetime
import uuid


class CoordinationStatus(str, Enum):
    """Status of a coordinated action."""
    PENDING = "pending"          # Waiting for approvals
    APPROVED = "approved"        # All parties agreed
    REJECTED = "rejected"        # At least one party refused
    EXPIRED = "expired"          # Deadline passed
    EXECUTING = "executing"      # Action in progress
    COMPLETED = "completed"      # Action finished


class CoordinationType(str, Enum):
    """Types of coordinated actions."""
    HOSTAGE_DEAL = "hostage_deal"
    MILITARY_OPERATION = "military_operation"
    GROUND_INVASION = "ground_invasion"
    COALITION_VOTE = "coalition_vote"
    CEASEFIRE = "ceasefire"
    PRISONER_EXCHANGE = "prisoner_exchange"
    INTERNATIONAL_RESPONSE = "international_response"


@dataclass
class PartyApproval:
    """Approval status of one party in coordination."""
    entity_id: str
    entity_name: str
    required: bool = True  # Is this party's approval required?
    approved: Optional[bool] = None  # None = pending, True/False = decided
    conditions: list[str] = field(default_factory=list)
    rejection_reason: Optional[str] = None
    decided_at: Optional[datetime] = None


@dataclass
class CoordinatedAction:
    """A complex action requiring multiple parties to agree."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    action_type: CoordinationType = CoordinationType.MILITARY_OPERATION
    title: str = ""
    description: str = ""

    # Who's involved
    initiated_by: str = "pm"  # Usually PM
    parties: list[PartyApproval] = field(default_factory=list)

    # Status
    status: CoordinationStatus = CoordinationStatus.PENDING
    created_day: int = 1
    created_at: datetime = field(default_factory=datetime.now)
    deadline_day: Optional[int] = None

    # Results
    final_conditions: list[str] = field(default_factory=list)  # Merged conditions
    result_message: Optional[str] = None

    @property
    def required_parties(self) -> list[PartyApproval]:
        """Get required parties only."""
        return [p for p in self.parties if p.required]

    @property
    def pending_parties(self) -> list[PartyApproval]:
        """Get parties that haven't decided yet."""
        return [p for p in self.parties if p.approved is None]

    @property
    def is_approved(self) -> bool:
        """Check if all required parties approved."""
        return all(p.approved for p in self.required_parties)

    @property
    def is_rejected(self) -> bool:
        """Check if any required party rejected."""
        return any(p.approved is False for p in self.required_parties)

    def add_party(
        self,
        entity_id: str,
        entity_name: str,
        required: bool = True,
    ) -> None:
        """Add a party to the coordination."""
        self.parties.append(PartyApproval(
            entity_id=entity_id,
            entity_name=entity_name,
            required=required,
        ))

    def record_decision(
        self,
        entity_id: str,
        approved: bool,
        conditions: list[str] = None,
        rejection_reason: str = None,
    ) -> bool:
        """
        Record a party's decision.
        Returns True if this changes the overall status.
        """
        for party in self.parties:
            if party.entity_id == entity_id:
                party.approved = approved
                party.conditions = conditions or []
                party.rejection_reason = rejection_reason
                party.decided_at = datetime.now()

                # Update overall status
                if self.is_rejected:
                    self.status = CoordinationStatus.REJECTED
                    self.result_message = f"Rejected by {party.entity_name}: {rejection_reason}"
                    return True
                elif self.is_approved:
                    self.status = CoordinationStatus.APPROVED
                    # Merge all conditions
                    self.final_conditions = []
                    for p in self.parties:
                        self.final_conditions.extend(p.conditions)
                    return True

                return False

        return False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for API response."""
        return {
            "id": self.id,
            "action_type": self.action_type.value,
            "title": self.title,
            "description": self.description,
            "status": self.status.value,
            "deadline_day": self.deadline_day,
            "parties": [
                {
                    "entity_id": p.entity_id,
                    "entity_name": p.entity_name,
                    "required": p.required,
                    "approved": p.approved,
                    "conditions": p.conditions,
                    "rejection_reason": p.rejection_reason,
                }
                for p in self.parties
            ],
            "final_conditions": self.final_conditions,
            "result_message": self.result_message,
        }


# Coordination requirements for different action types
COORDINATION_REQUIREMENTS = {
    CoordinationType.HOSTAGE_DEAL: {
        "required": ["war_cabinet"],  # Cabinet must approve
        "negotiate_with": ["hamas"],  # Must negotiate (through mediator)
        "mediators": ["qatar", "egypt"],  # Possible mediators
        "description": "Hostage release deal requires War Cabinet approval and Hamas agreement through mediators.",
    },
    CoordinationType.GROUND_INVASION: {
        "required": ["idf", "war_cabinet"],
        "optional": ["mossad", "shabak"],  # For intel support
        "description": "Major ground operation requires IDF readiness and War Cabinet approval.",
    },
    CoordinationType.MILITARY_OPERATION: {
        "required": ["idf"],
        "optional": ["mossad", "shabak"],
        "description": "Standard military operation requires IDF execution.",
    },
    CoordinationType.COALITION_VOTE: {
        "required": ["likud", "shas", "religious_zionism", "utj"],
        "description": "Coalition vote requires all coalition parties.",
    },
    CoordinationType.CEASEFIRE: {
        "required": ["war_cabinet"],
        "negotiate_with": ["hamas"],
        "mediators": ["qatar", "egypt", "usa"],
        "international": ["usa"],  # May need US backing
        "description": "Ceasefire requires War Cabinet approval and Hamas agreement.",
    },
    CoordinationType.PRISONER_EXCHANGE: {
        "required": ["war_cabinet", "shabak"],  # Shabak vets prisoner lists
        "negotiate_with": ["hamas"],
        "mediators": ["qatar", "egypt"],
        "description": "Prisoner exchange requires security review and cabinet approval.",
    },
    CoordinationType.INTERNATIONAL_RESPONSE: {
        "required": ["war_cabinet"],
        "coordinate_with": ["usa"],  # Keep US informed
        "description": "Major international response should be coordinated with allies.",
    },
}


def create_coordination(
    action_type: CoordinationType,
    title: str,
    description: str,
    current_day: int,
    deadline_days: int = 7,
) -> CoordinatedAction:
    """
    Create a new coordinated action with the required parties.
    """
    requirements = COORDINATION_REQUIREMENTS.get(action_type, {})

    coord = CoordinatedAction(
        action_type=action_type,
        title=title,
        description=description,
        created_day=current_day,
        deadline_day=current_day + deadline_days,
    )

    # Add required parties
    for entity_id in requirements.get("required", []):
        coord.add_party(
            entity_id=entity_id,
            entity_name=entity_id.replace("_", " ").title(),
            required=True,
        )

    # Add optional parties
    for entity_id in requirements.get("optional", []):
        coord.add_party(
            entity_id=entity_id,
            entity_name=entity_id.replace("_", " ").title(),
            required=False,
        )

    return coord


def get_required_parties(action_type: CoordinationType) -> list[str]:
    """Get list of required party entity IDs for an action type."""
    requirements = COORDINATION_REQUIREMENTS.get(action_type, {})
    return requirements.get("required", [])


def get_mediators(action_type: CoordinationType) -> list[str]:
    """Get list of possible mediator entity IDs for an action type."""
    requirements = COORDINATION_REQUIREMENTS.get(action_type, {})
    return requirements.get("mediators", [])


def needs_coordination(action_type: str) -> bool:
    """Check if an action type requires coordination."""
    try:
        coord_type = CoordinationType(action_type)
        return coord_type in COORDINATION_REQUIREMENTS
    except ValueError:
        return False
