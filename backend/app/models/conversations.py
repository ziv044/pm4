"""Conversation models for PM-Entity interactions."""

from datetime import datetime
from enum import Enum
from typing import Optional, Literal
from pydantic import BaseModel, Field
import uuid


class ConversationStatus(str, Enum):
    """Status of a conversation."""
    ACTIVE = "active"
    ENDED = "ended"
    REFUSED = "refused"
    PENDING_RESPONSE = "pending_response"


class MessageTone(str, Enum):
    """Tone of a message in conversation."""
    FORMAL = "formal"
    FRIENDLY = "friendly"
    HOSTILE = "hostile"
    DEMANDING = "demanding"
    PLEADING = "pleading"
    INFORMATIVE = "informative"
    THREATENING = "threatening"
    SUPPORTIVE = "supportive"


class RefusalReason(str, Enum):
    """Reasons an entity might refuse a request."""
    NO_CAPABILITY = "no_capability"
    VIOLATES_GUARDRAILS = "violates_guardrails"
    LOW_STANCE = "low_stance"
    CONFLICTS_AGENDA = "conflicts_agenda"
    REQUIRES_OTHERS = "requires_others"
    NOT_AUTHORIZED = "not_authorized"
    BUSY = "busy"
    POLITICAL_RISK = "political_risk"


class ConversationMessage(BaseModel):
    """A single message in a conversation."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    speaker: Literal["pm", "entity"]
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)
    tone: MessageTone = MessageTone.FORMAL

    # For entity messages - what they're doing/offering
    action_offered: Optional[str] = None
    conditions_stated: Optional[list[str]] = None


class Conversation(BaseModel):
    """A conversation between PM and an entity."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    entity_id: str
    entity_name: str
    status: ConversationStatus = ConversationStatus.ACTIVE

    # Messages in order
    messages: list[ConversationMessage] = Field(default_factory=list)

    # Timing
    started_day: int
    started_at: datetime = Field(default_factory=datetime.now)
    ended_at: Optional[datetime] = None

    # Outcome
    outcome: Optional[str] = None  # Summary of what was achieved
    stance_change: int = 0  # Total stance change from this conversation

    # Context
    initiated_by: Literal["pm", "entity"] = "pm"
    topic: Optional[str] = None

    def add_message(
        self,
        speaker: Literal["pm", "entity"],
        message: str,
        tone: MessageTone = MessageTone.FORMAL,
        action_offered: Optional[str] = None,
        conditions_stated: Optional[list[str]] = None,
    ) -> ConversationMessage:
        """Add a message to the conversation."""
        msg = ConversationMessage(
            speaker=speaker,
            message=message,
            tone=tone,
            action_offered=action_offered,
            conditions_stated=conditions_stated,
        )
        self.messages.append(msg)
        return msg

    def end(self, outcome: str, stance_change: int = 0) -> None:
        """End the conversation with an outcome."""
        self.status = ConversationStatus.ENDED
        self.ended_at = datetime.now()
        self.outcome = outcome
        self.stance_change = stance_change


class ActionRequest(BaseModel):
    """A request from PM for an entity to take action."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    entity_id: str
    entity_name: str
    requested_action: str  # What PM wants entity to do
    tool_required: Optional[str] = None  # Which entity tool would be used

    # Context
    urgency: Literal["low", "medium", "high", "critical"] = "medium"
    reason: Optional[str] = None  # Why PM wants this

    # Timing
    requested_day: int
    requested_at: datetime = Field(default_factory=datetime.now)
    deadline_day: Optional[int] = None


class ActionResponse(BaseModel):
    """Entity's response to an action request."""
    request_id: str
    entity_id: str
    entity_name: str

    # Decision
    accepted: bool
    reason: str  # Why accepted/refused

    # If accepted with conditions
    conditions: list[str] = Field(default_factory=list)  # What entity wants in return

    # If requires coordination
    requires_others: list[str] = Field(default_factory=list)  # Other entity IDs needed
    coordination_reason: Optional[str] = None  # Why others are needed

    # Impact
    stance_impact: int = 0  # How this affects relationship
    estimated_time_days: Optional[int] = None  # How long the action takes

    # Refusal details (if not accepted)
    refusal_reason: Optional[RefusalReason] = None
    alternative_suggestion: Optional[str] = None  # What entity might do instead


class PMAction(BaseModel):
    """An action the PM can initiate."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    action_type: str  # From PM_ACTIONS dict
    target_entity_id: Optional[str] = None  # Entity involved, if any

    # Details
    details: dict = Field(default_factory=dict)  # Action-specific parameters

    # Timing
    initiated_day: int
    initiated_at: datetime = Field(default_factory=datetime.now)

    # Result
    result: Optional[str] = None
    consequences: list[str] = Field(default_factory=list)
    stance_changes: dict[str, int] = Field(default_factory=dict)  # entity_id -> change


# PM actions that can be initiated
PM_ACTIONS = {
    # Communication
    "summon_entity": {
        "description": "Request meeting with entity",
        "requires_entity": True,
        "category": "communication",
    },
    "call_cabinet": {
        "description": "Emergency cabinet meeting",
        "requires_entity": False,
        "category": "political",
    },
    "public_address": {
        "description": "Address the nation",
        "requires_entity": False,
        "category": "communication",
    },
    "press_conference": {
        "description": "Hold press conference",
        "requires_entity": False,
        "category": "communication",
    },

    # Diplomatic
    "call_ally": {
        "description": "Phone call with foreign leader",
        "requires_entity": True,
        "category": "diplomatic",
        "valid_entities": ["usa", "egypt", "qatar"],
    },
    "send_envoy": {
        "description": "Send diplomatic envoy",
        "requires_entity": True,
        "category": "diplomatic",
    },
    "accept_mediator": {
        "description": "Accept mediation offer",
        "requires_entity": True,
        "category": "diplomatic",
        "valid_entities": ["qatar", "egypt"],
    },

    # Military (through IDF)
    "order_operation": {
        "description": "Order military operation",
        "requires_entity": True,
        "category": "military",
        "valid_entities": ["idf"],
    },
    "change_roe": {
        "description": "Modify rules of engagement",
        "requires_entity": True,
        "category": "military",
        "valid_entities": ["idf"],
    },
    "approve_target": {
        "description": "Approve specific target",
        "requires_entity": True,
        "category": "military",
        "valid_entities": ["idf", "mossad"],
    },

    # Political
    "coalition_concession": {
        "description": "Offer concession to party",
        "requires_entity": True,
        "category": "political",
    },
    "fire_minister": {
        "description": "Remove minister from position",
        "requires_entity": True,
        "category": "political",
    },
    "emergency_powers": {
        "description": "Invoke emergency authority",
        "requires_entity": False,
        "category": "political",
    },

    # Hostage-related
    "authorize_rescue": {
        "description": "Authorize rescue operation",
        "requires_entity": True,
        "category": "hostage",
        "valid_entities": ["idf", "shabak"],
    },
    "approve_deal_terms": {
        "description": "Approve hostage deal terms",
        "requires_entity": False,
        "category": "hostage",
    },
    "family_meeting": {
        "description": "Meet with hostage families",
        "requires_entity": True,
        "category": "hostage",
        "valid_entities": ["hostage_families"],
    },
}


# Which entities the PM can directly contact
PM_CONTACTABLE_ENTITIES = {
    # Security - direct access
    "idf", "mossad", "shabak", "police",
    # Political - coalition partners
    "likud", "shas", "religious_zionism", "utj", "war_cabinet",
    # Opposition - can request meetings
    "yesh_atid", "national_unity",
    # Foreign - through diplomatic channels
    "usa", "egypt", "qatar",
    # Institutional
    "media", "hostage_families",
}

# Entities PM cannot directly contact
PM_NON_CONTACTABLE = {
    "hamas",  # Hostile - must go through mediators
    "hezbollah",  # Hostile
    "iran",  # Hostile
}
