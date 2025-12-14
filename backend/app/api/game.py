"""Game API endpoints."""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Any
import uuid

from app.game.session import GameSession, get_current_session, create_session
from app.game.engine import GameEngine

router = APIRouter()


class NewGameRequest(BaseModel):
    playerName: str
    scenario: str = "october_7"


class DecisionRequest(BaseModel):
    eventId: str
    optionId: str


class WorldStateResponse(BaseModel):
    """Detailed world state for client."""
    coalition_seats: int = 64
    coalition_majority: bool = True
    coalition_margin: int = 3
    weapon_stockpile: int = 100
    us_weapons_flowing: bool = True
    us_stance: int = 85
    un_resolutions: int = 0
    ground_invasion: bool = False
    idf_morale: int = 70
    soldiers_kia: int = 0
    hostages_held: int = 251
    hostages_rescued: int = 0
    hostages_deceased: int = 0
    active_operations: int = 0


class GameSessionResponse(BaseModel):
    sessionId: str
    playerName: str
    day: int
    approval: int
    budget: int
    crisisMode: bool = False
    crisisType: Optional[str] = None
    hostagesHeld: int = 0
    activeSituations: list[str] = []
    # New fields
    gameOver: bool = False
    gameOverReason: Optional[str] = None
    worldState: Optional[WorldStateResponse] = None


class EventOption(BaseModel):
    id: str
    text: str
    preview: Optional[str] = None


class EntityAction(BaseModel):
    type: str
    message: str
    urgency: str
    requires_response: bool = False


class EntityContext(BaseModel):
    id: str
    name: str
    stance: int
    relevance: float
    reasoning: str
    actions: list[EntityAction] = []


class PendingDemand(BaseModel):
    id: str
    entity: str
    message: str
    urgency: str
    deadline_days: Optional[int] = None


class GameEventResponse(BaseModel):
    id: str
    title: str
    description: str
    options: list[EventOption]
    urgency: str
    category: str
    entity_context: list[EntityContext] = []
    pending_demands: list[PendingDemand] = []
    crisis_mode: bool = False
    active_situations: list[str] = []


class DecisionResponse(BaseModel):
    success: bool
    message: str
    consequences: list[str]
    entity_reactions: list[str] = []
    newApproval: int
    newBudget: int
    newDay: int
    hostagesHeld: int = 0
    # New fields
    worldState: Optional[WorldStateResponse] = None
    ruleConsequences: list[str] = []
    gameOver: bool = False
    gameOverReason: Optional[str] = None
    gameOverMessage: Optional[str] = None


def _build_world_state_response(session: GameSession) -> WorldStateResponse:
    """Build WorldStateResponse from session."""
    world = session.world
    return WorldStateResponse(
        coalition_seats=world.coalition.coalition_seats,
        coalition_majority=world.coalition.has_majority,
        coalition_margin=world.coalition.margin,
        weapon_stockpile=world.resources.weapon_stockpile,
        us_weapons_flowing=world.resources.us_weapons_flowing,
        us_stance=world.international.us_stance,
        un_resolutions=world.international.un_resolutions_against,
        ground_invasion=world.military.ground_invasion_started,
        idf_morale=world.military.morale,
        soldiers_kia=world.military.soldiers_kia,
        hostages_held=world.hostages.held,
        hostages_rescued=world.hostages.rescued,
        hostages_deceased=world.hostages.deceased,
        active_operations=len(world.operations),
    )


@router.post("/new", response_model=GameSessionResponse)
async def new_game(request: NewGameRequest):
    """Start a new game session."""
    session = await create_session(request.playerName, request.scenario)
    return GameSessionResponse(
        sessionId=session.session_id,
        playerName=session.player_name,
        day=session.day,
        approval=session.approval,
        budget=session.budget,
        crisisMode=session.crisis_mode,
        crisisType=session.crisis_type,
        hostagesHeld=session.hostages_held,
        activeSituations=[s.get("title", s.get("description", "")) for s in session.active_situations],
        gameOver=session.game_over,
        gameOverReason=session.game_over_reason,
        worldState=_build_world_state_response(session),
    )


@router.get("/event")
async def get_event(session: GameSession = Depends(get_current_session)):
    """Get the next event for the player to respond to."""
    engine = GameEngine(session)
    event = await engine.generate_event()
    return event


@router.post("/decision")
async def make_decision(
    request: DecisionRequest,
    session: GameSession = Depends(get_current_session),
):
    """Process a player's decision."""
    engine = GameEngine(session)
    result = await engine.process_decision(request.eventId, request.optionId)
    return result


@router.get("/state", response_model=GameSessionResponse)
async def get_state(session: GameSession = Depends(get_current_session)):
    """Get current game state."""
    return GameSessionResponse(
        sessionId=session.session_id,
        playerName=session.player_name,
        day=session.day,
        approval=session.approval,
        budget=session.budget,
        crisisMode=session.crisis_mode,
        crisisType=session.crisis_type,
        hostagesHeld=session.hostages_held,
        activeSituations=[s.get("title", s.get("description", "")) for s in session.active_situations],
        gameOver=session.game_over,
        gameOverReason=session.game_over_reason,
        worldState=_build_world_state_response(session),
    )


@router.get("/entities")
async def get_entities(session: GameSession = Depends(get_current_session)):
    """Get all entity states."""
    from app.entities.registry import get_registry
    registry = get_registry()

    entities = []
    for entity in registry.get_all():
        state = session.get_entity_state(entity.id)
        entities.append({
            "id": entity.id,
            "name": entity.name,
            "type": entity.type.value,
            "category": entity.category.value,
            "stance": state.stance_toward_pm,
            "mandates": entity.mandates,
            "inCoalition": entity.in_coalition,
        })

    return {"entities": entities}


@router.get("/world")
async def get_world_state(session: GameSession = Depends(get_current_session)):
    """Get detailed world state."""
    world = session.world
    return {
        "day": session.day,
        "game_over": session.game_over,
        "game_over_reason": session.game_over_reason,
        # Coalition
        "coalition": {
            "seats": world.coalition.coalition_seats,
            "has_majority": world.coalition.has_majority,
            "margin": world.coalition.margin,
            "parties": list(world.coalition.coalition_parties),
            "party_satisfaction": world.coalition.party_satisfaction,
        },
        # Resources
        "resources": {
            "budget": world.resources.budget,
            "weapon_stockpile": world.resources.weapon_stockpile,
            "us_weapons_flowing": world.resources.us_weapons_flowing,
            "reserve_troops": world.resources.reserve_troops_mobilized,
        },
        # Hostages
        "hostages": {
            "held": world.hostages.held,
            "rescued": world.hostages.rescued,
            "deceased": world.hostages.deceased,
            "alive": world.hostages.alive,
            "total_taken": world.hostages.total_taken,
        },
        # International
        "international": {
            "us_stance": world.international.us_stance,
            "eu_stance": world.international.eu_stance,
            "un_resolutions_against": world.international.un_resolutions_against,
            "isolated": world.international.isolated,
        },
        # Military
        "military": {
            "ground_invasion_started": world.military.ground_invasion_started,
            "ground_invasion_day": world.military.ground_invasion_day,
            "morale": world.military.morale,
            "soldiers_kia": world.military.soldiers_kia,
            "soldiers_wounded": world.military.soldiers_wounded,
        },
        # Domestic
        "domestic": {
            "approval": world.domestic.approval,
            "protest_intensity": world.domestic.protest_intensity,
            "media_sentiment": world.domestic.media_sentiment,
        },
        # Operations
        "operations": [op.to_dict() for op in world.operations],
        # Situations
        "situations": [s.to_dict() for s in world.situations],
        # Regions
        "regions": {rid: r.to_dict() for rid, r in world.regions.items()},
    }


@router.get("/coalition")
async def get_coalition(session: GameSession = Depends(get_current_session)):
    """Get detailed coalition information."""
    from app.game.world_state import KNESSET_SEATS, MAJORITY_THRESHOLD

    coalition = session.world.coalition
    return {
        "majority_threshold": MAJORITY_THRESHOLD,
        "coalition_seats": coalition.coalition_seats,
        "opposition_seats": coalition.opposition_seats,
        "has_majority": coalition.has_majority,
        "margin": coalition.margin,
        "coalition_parties": list(coalition.coalition_parties),
        "party_satisfaction": coalition.party_satisfaction,
        "all_parties": {
            party: {
                "seats": seats,
                "in_coalition": party in coalition.coalition_parties,
                "satisfaction": coalition.party_satisfaction.get(party, 50),
            }
            for party, seats in KNESSET_SEATS.items()
        },
    }


@router.post("/save")
async def save_game(session: GameSession = Depends(get_current_session)):
    """Save current game."""
    # TODO: Implement save functionality
    return {"success": True, "saveId": session.session_id}


@router.get("/load/{save_id}", response_model=GameSessionResponse)
async def load_game(save_id: str):
    """Load a saved game."""
    # TODO: Implement load functionality
    raise HTTPException(status_code=404, detail="Save not found")


# === CONVERSATION ENDPOINTS ===

class ConversationStartRequest(BaseModel):
    """Request to start a conversation with an entity."""
    entity_id: str
    initial_message: str
    requested_action: Optional[str] = None


class ConversationMessageRequest(BaseModel):
    """Request to continue a conversation."""
    message: str


class ActionRequestModel(BaseModel):
    """Request for PM to ask an entity to take action."""
    entity_id: str
    action: str
    urgency: str = "medium"
    reason: Optional[str] = None


class PMActionRequest(BaseModel):
    """Request for PM to take a direct action."""
    action_type: str
    target_entity_id: Optional[str] = None
    details: dict = {}


# In-memory conversation storage (per session)
_active_conversations: dict[str, "Conversation"] = {}


@router.get("/contactable-entities")
async def get_contactable_entities(session: GameSession = Depends(get_current_session)):
    """Get list of entities PM can directly contact."""
    from app.models.conversations import PM_CONTACTABLE_ENTITIES, PM_NON_CONTACTABLE
    from app.entities.registry import get_registry

    registry = get_registry()
    entities = []

    for entity in registry.get_all():
        state = session.get_entity_state(entity.id)
        contactable = entity.id in PM_CONTACTABLE_ENTITIES
        entities.append({
            "id": entity.id,
            "name": entity.name,
            "type": entity.type.value,
            "category": entity.category.value,
            "contactable": contactable,
            "non_contactable_reason": "Must use mediators" if entity.id in PM_NON_CONTACTABLE else None,
            "stance": state.stance_toward_pm,
        })

    return {"entities": entities}


@router.post("/conversation/start")
async def start_conversation(
    request: ConversationStartRequest,
    session: GameSession = Depends(get_current_session),
):
    """Start a conversation with an entity."""
    from app.agents.conversation_agent import ConversationAgent
    from app.entities.registry import get_registry
    from app.models.conversations import Conversation, ConversationStatus

    registry = get_registry()
    entity = registry.get(request.entity_id)

    if not entity:
        raise HTTPException(status_code=404, detail=f"Entity {request.entity_id} not found")

    # Get entity's current stance
    entity_state = session.get_entity_state(request.entity_id)
    stance = entity_state.stance_toward_pm

    # Get world state
    world_state = session.get_world_state()

    # Start conversation via agent
    agent = ConversationAgent()
    result = await agent.start_conversation(
        entity=entity,
        entity_stance=stance,
        pm_message=request.initial_message,
        world_state=world_state,
        requested_action=request.requested_action,
    )

    if not result["success"]:
        return {
            "success": False,
            "error": result.get("error"),
            "conversation_id": None,
        }

    # Create conversation record
    conversation = Conversation(
        entity_id=entity.id,
        entity_name=entity.name,
        started_day=session.day,
        status=ConversationStatus.ACTIVE if result.get("follow_up_needed") else ConversationStatus.ENDED,
    )

    # Add messages
    conversation.add_message("pm", request.initial_message)
    conversation.add_message(
        "entity",
        result["entity_response"],
        tone=result.get("tone"),
        action_offered=result.get("action_offered"),
        conditions_stated=result.get("conditions"),
    )

    # Apply stance change
    if result.get("stance_change", 0) != 0:
        session.update_entity_stance(entity.id, result["stance_change"])

    # Store conversation
    _active_conversations[conversation.id] = conversation

    return {
        "success": True,
        "conversation_id": conversation.id,
        "entity_name": entity.name,
        "entity_response": result["entity_response"],
        "tone": result.get("tone", "formal"),
        "willing_to_help": result.get("willing_to_help", True),
        "refusal_reason": result.get("refusal_reason"),
        "conditions": result.get("conditions", []),
        "requires_others": result.get("requires_others", []),
        "action_offered": result.get("action_offered"),
        "stance_change": result.get("stance_change", 0),
        "new_stance": session.get_entity_state(entity.id).stance_toward_pm,
        "follow_up_needed": result.get("follow_up_needed", True),
    }


@router.post("/conversation/{conversation_id}/message")
async def continue_conversation(
    conversation_id: str,
    request: ConversationMessageRequest,
    session: GameSession = Depends(get_current_session),
):
    """Continue an existing conversation."""
    from app.agents.conversation_agent import ConversationAgent
    from app.entities.registry import get_registry

    conversation = _active_conversations.get(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    registry = get_registry()
    entity = registry.get(conversation.entity_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")

    entity_state = session.get_entity_state(conversation.entity_id)
    world_state = session.get_world_state()

    # Continue via agent
    agent = ConversationAgent()
    result = await agent.continue_conversation(
        entity=entity,
        entity_stance=entity_state.stance_toward_pm,
        conversation=conversation,
        pm_message=request.message,
        world_state=world_state,
    )

    # Add messages to conversation
    conversation.add_message("pm", request.message)
    conversation.add_message(
        "entity",
        result["entity_response"],
        tone=result.get("tone"),
        action_offered=result.get("action_offered"),
        conditions_stated=result.get("conditions"),
    )

    # Apply stance change
    if result.get("stance_change", 0) != 0:
        session.update_entity_stance(conversation.entity_id, result["stance_change"])
        conversation.stance_change += result["stance_change"]

    # Check if conversation should end
    if not result.get("follow_up_needed", True):
        from app.models.conversations import ConversationStatus
        conversation.status = ConversationStatus.ENDED

    return {
        "success": True,
        "entity_response": result["entity_response"],
        "tone": result.get("tone", "formal"),
        "willing_to_help": result.get("willing_to_help", True),
        "conditions": result.get("conditions", []),
        "action_offered": result.get("action_offered"),
        "stance_change": result.get("stance_change", 0),
        "new_stance": entity_state.stance_toward_pm,
        "follow_up_needed": result.get("follow_up_needed", True),
        "conversation_ended": conversation.status.value == "ended",
    }


@router.post("/conversation/{conversation_id}/end")
async def end_conversation(
    conversation_id: str,
    session: GameSession = Depends(get_current_session),
):
    """End a conversation."""
    from app.models.conversations import ConversationStatus

    conversation = _active_conversations.get(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conversation.status = ConversationStatus.ENDED
    return {
        "success": True,
        "outcome": conversation.outcome,
        "total_stance_change": conversation.stance_change,
    }


@router.post("/action/request")
async def request_entity_action(
    request: ActionRequestModel,
    session: GameSession = Depends(get_current_session),
):
    """Request an entity to take a specific action."""
    from app.agents.conversation_agent import ConversationAgent
    from app.entities.registry import get_registry
    from app.models.conversations import ActionRequest

    registry = get_registry()
    entity = registry.get(request.entity_id)

    if not entity:
        raise HTTPException(status_code=404, detail=f"Entity {request.entity_id} not found")

    entity_state = session.get_entity_state(request.entity_id)
    world_state = session.get_world_state()

    # Create action request
    action_request = ActionRequest(
        entity_id=entity.id,
        entity_name=entity.name,
        requested_action=request.action,
        urgency=request.urgency,
        reason=request.reason,
        requested_day=session.day,
    )

    # Evaluate via agent
    agent = ConversationAgent()
    response = await agent.evaluate_action_request(
        entity=entity,
        entity_stance=entity_state.stance_toward_pm,
        request=action_request,
        world_state=world_state,
    )

    # Apply stance change
    if response.stance_impact != 0:
        session.update_entity_stance(entity.id, response.stance_impact)

    return {
        "success": True,
        "accepted": response.accepted,
        "reason": response.reason,
        "conditions": response.conditions,
        "requires_others": response.requires_others,
        "coordination_reason": response.coordination_reason,
        "stance_change": response.stance_impact,
        "new_stance": session.get_entity_state(entity.id).stance_toward_pm,
        "estimated_time_days": response.estimated_time_days,
        "refusal_reason": response.refusal_reason.value if response.refusal_reason else None,
        "alternative_suggestion": response.alternative_suggestion,
    }


@router.get("/pm/actions")
async def get_pm_actions(session: GameSession = Depends(get_current_session)):
    """Get available PM actions."""
    from app.models.conversations import PM_ACTIONS

    return {"actions": PM_ACTIONS}


@router.post("/pm/action")
async def execute_pm_action(
    request: PMActionRequest,
    session: GameSession = Depends(get_current_session),
):
    """Execute a PM-initiated action."""
    from app.models.conversations import PM_ACTIONS, PMAction
    from app.game.engine import GameEngine

    if request.action_type not in PM_ACTIONS:
        raise HTTPException(status_code=400, detail=f"Unknown action type: {request.action_type}")

    action_config = PM_ACTIONS[request.action_type]

    # Validate entity requirement
    if action_config.get("requires_entity") and not request.target_entity_id:
        raise HTTPException(status_code=400, detail="This action requires a target entity")

    # Validate valid entities
    valid_entities = action_config.get("valid_entities")
    if valid_entities and request.target_entity_id:
        if request.target_entity_id not in valid_entities:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid entity for this action. Valid: {valid_entities}"
            )

    # Create PM action record
    pm_action = PMAction(
        action_type=request.action_type,
        target_entity_id=request.target_entity_id,
        details=request.details,
        initiated_day=session.day,
    )

    # Process through game engine for consequences
    engine = GameEngine(session)

    # For now, return basic acknowledgment
    # Full implementation would process through consequence calculator
    return {
        "success": True,
        "action_id": pm_action.id,
        "action_type": request.action_type,
        "description": action_config["description"],
        "target_entity": request.target_entity_id,
        "message": f"Action initiated: {action_config['description']}",
    }
