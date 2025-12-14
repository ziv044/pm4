"""Entity models for PM4 multi-agent system."""

from enum import Enum
from typing import Optional, Literal
from pydantic import BaseModel, Field
import uuid


class EntityType(str, Enum):
    """Primary type classification for entities."""
    SECURITY = "security"      # IDF, Mossad, Shabak, Police
    FOREIGN = "foreign"        # Hamas, USA, etc.
    POLITICAL = "political"    # Parties
    INSTITUTIONAL = "institutional"  # Media, Courts, etc.


class EntityCategory(str, Enum):
    """Secondary category for more specific classification."""
    # Security subtypes
    MILITARY = "military"
    INTELLIGENCE = "intelligence"
    LAW_ENFORCEMENT = "law_enforcement"
    # Foreign subtypes
    HOSTILE = "hostile"
    ALLY = "ally"
    NEUTRAL = "neutral"
    # Political subtypes
    COALITION = "coalition"
    OPPOSITION = "opposition"
    # Institutional subtypes
    MEDIA = "media"
    JUDICIAL = "judicial"


class EntityTool(BaseModel):
    """An action capability an entity possesses."""
    name: str
    description: str
    requires_pm_approval: bool = False
    cooldown_days: int = 0


class Entity(BaseModel):
    """Core schema for autonomous entities in PM4."""

    # Identity
    id: str
    name: str
    type: EntityType
    category: EntityCategory

    # Behavioral Core
    agenda: str                          # Long-term goal (1 sentence)
    objectives: list[str]                # Current goals (2-4 items)
    guardrails: list[str]                # Hard limits (2-4 items)
    tools: list[EntityTool]              # Available actions

    # State
    stance_toward_pm: int = 50           # 0-100 (50 = neutral)

    # Political specifics (optional)
    mandates: Optional[int] = None       # Knesset seats
    in_coalition: Optional[bool] = None  # Coalition status
    portfolio: Optional[str] = None      # Ministry held

    # Leadership (optional)
    leaders: Optional[list[str]] = None  # Named leaders

    def get_tool(self, name: str) -> Optional[EntityTool]:
        """Get a tool by name."""
        for tool in self.tools:
            if tool.name == name:
                return tool
        return None

    def has_tool(self, name: str) -> bool:
        """Check if entity has a specific tool."""
        return self.get_tool(name) is not None


class ActionType(str, Enum):
    """Types of actions entities can take toward PM or others."""
    REQUEST = "request"        # Polite ask
    DEMAND = "demand"          # Strong request with consequences
    INFORM = "inform"          # Share intel/information
    THREATEN = "threaten"      # Coalition/foreign threat
    SUPPORT = "support"        # Public/private support
    OPPOSE = "oppose"          # Public/private opposition
    EXECUTE = "execute"        # Independent action


class EntityAction(BaseModel):
    """An action taken by an entity."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    entity_id: str
    action_type: ActionType
    tool_used: str                       # Name of tool from entity's tools

    target: Literal["pm", "public", "entity", "world"]
    target_entity_id: Optional[str] = None

    # Content
    message: str                         # What they say/do
    details: dict = Field(default_factory=dict)

    # Metadata
    urgency: Literal["low", "medium", "high", "critical"] = "medium"
    public: bool = True                  # Is this publicly visible?
    requires_response: bool = False      # Does PM need to respond?
    deadline_days: Optional[int] = None  # Days to respond


class EntityEvaluation(BaseModel):
    """Result of an entity evaluating an event."""

    entity_id: str
    relevance: float                     # 0-1, how relevant to entity
    threat_level: float = 0              # 0-1, how threatening
    opportunity_level: float = 0         # 0-1, how opportune

    reasoning: str                       # Brief reasoning
    actions: list[EntityAction] = Field(default_factory=list)
    stance_change: int = 0               # Change in stance toward PM (-10 to +10)
