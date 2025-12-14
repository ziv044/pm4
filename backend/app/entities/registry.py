"""Entity registry - loads and manages all game entities."""

from typing import Optional
from functools import lru_cache

from app.entities.models import Entity, EntityType, EntityCategory


class EntityRegistry:
    """Central registry for all game entities."""

    def __init__(self):
        self._entities: dict[str, Entity] = {}
        self._load_all_entities()

    def _load_all_entities(self) -> None:
        """Load all entity definitions."""
        from app.entities.definitions.security import SECURITY_ENTITIES
        from app.entities.definitions.foreign import FOREIGN_ENTITIES
        from app.entities.definitions.political import POLITICAL_ENTITIES
        from app.entities.definitions.institutional import INSTITUTIONAL_ENTITIES

        for entity in SECURITY_ENTITIES:
            self._entities[entity.id] = entity
        for entity in FOREIGN_ENTITIES:
            self._entities[entity.id] = entity
        for entity in POLITICAL_ENTITIES:
            self._entities[entity.id] = entity
        for entity in INSTITUTIONAL_ENTITIES:
            self._entities[entity.id] = entity

    def get(self, entity_id: str) -> Optional[Entity]:
        """Get entity by ID."""
        return self._entities.get(entity_id)

    def get_all(self) -> list[Entity]:
        """Get all entities."""
        return list(self._entities.values())

    def get_by_type(self, entity_type: EntityType) -> list[Entity]:
        """Get all entities of a specific type."""
        return [e for e in self._entities.values() if e.type == entity_type]

    def get_by_category(self, category: EntityCategory) -> list[Entity]:
        """Get all entities of a specific category."""
        return [e for e in self._entities.values() if e.category == category]

    def get_coalition_parties(self) -> list[Entity]:
        """Get all coalition parties."""
        return [
            e for e in self._entities.values()
            if e.type == EntityType.POLITICAL and e.in_coalition is True
        ]

    def get_opposition_parties(self) -> list[Entity]:
        """Get all opposition parties."""
        return [
            e for e in self._entities.values()
            if e.type == EntityType.POLITICAL and e.in_coalition is False
        ]

    def get_security_forces(self) -> list[Entity]:
        """Get all security force entities."""
        return self.get_by_type(EntityType.SECURITY)

    def get_hostile_entities(self) -> list[Entity]:
        """Get all hostile foreign entities."""
        return self.get_by_category(EntityCategory.HOSTILE)

    def get_allied_entities(self) -> list[Entity]:
        """Get all allied foreign entities."""
        return self.get_by_category(EntityCategory.ALLY)

    def calculate_coalition_mandates(self) -> int:
        """Calculate total coalition mandates."""
        return sum(e.mandates or 0 for e in self.get_coalition_parties())

    def calculate_opposition_mandates(self) -> int:
        """Calculate total opposition mandates."""
        return sum(e.mandates or 0 for e in self.get_opposition_parties())


@lru_cache
def get_registry() -> EntityRegistry:
    """Get the singleton entity registry."""
    return EntityRegistry()
