from pydantic import BaseModel, Field
from typing import Optional, Literal
import uuid


class EventOption(BaseModel):
    """A choice the player can make in response to an event."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    text: str
    preview: Optional[str] = None  # Optional hint about consequences


class GameEvent(BaseModel):
    """An event that requires the player's attention and decision."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    options: list[EventOption]
    urgency: Literal["low", "medium", "high", "critical"]
    category: Literal["security", "economy", "diplomacy", "domestic", "coalition"]

    # Entity-initiated events track their source
    source_entity: Optional[str] = None  # Entity ID if initiated by entity
    source_entity_name: Optional[str] = None


class EntityInitiatedEvent(BaseModel):
    """An event initiated by an entity based on their agenda/interests/triggers."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))

    # Who initiated
    entity_id: str
    entity_name: str

    # Why this triggered
    trigger_type: Literal["agenda", "objective", "threshold", "situation"]
    trigger_reason: str

    # Event content
    title: str
    description: str
    category: Literal["security", "economy", "diplomacy", "domestic", "coalition"]
    urgency: Literal["low", "medium", "high", "critical"]

    # Options for PM
    options: list[EventOption]

    # Entity's desired outcome
    entity_preference: Optional[int] = None  # Index of preferred option (0, 1, 2)
    consequence_if_ignored: Optional[str] = None  # What happens if PM ignores

    def to_game_event(self) -> GameEvent:
        """Convert to a standard GameEvent for the engine."""
        return GameEvent(
            id=self.id,
            title=self.title,
            description=self.description,
            options=self.options,
            urgency=self.urgency,
            category=self.category,
            source_entity=self.entity_id,
            source_entity_name=self.entity_name,
        )


class DecisionResult(BaseModel):
    """The result of a player's decision."""

    narrative: str  # Story description of what happened
    consequences: list[str]  # List of specific consequences
    approval_change: int  # Change in approval rating
    budget_change: int  # Change in budget
    relationship_changes: dict[str, int] = Field(default_factory=dict)
    new_situations: list[dict] = Field(default_factory=list)  # New ongoing situations
    resolved_situations: list[str] = Field(default_factory=list)  # IDs of resolved situations
