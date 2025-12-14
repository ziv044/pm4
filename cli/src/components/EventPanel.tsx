import React from 'react';
import { Box, Text } from 'ink';
import SelectInput from 'ink-select-input';
import { GameEvent, EntityContext } from '../store/gameStore.js';

interface EventPanelProps {
  event: GameEvent;
  onDecision: (optionId: string) => void;
}

export function EventPanel({ event, onDecision }: EventPanelProps) {
  const getUrgencyColor = (urgency: string) => {
    switch (urgency) {
      case 'critical':
        return 'red';
      case 'high':
        return 'yellow';
      case 'medium':
        return 'cyan';
      default:
        return 'gray';
    }
  };

  const getCategoryIcon = (category: GameEvent['category']) => {
    switch (category) {
      case 'security':
        return '[SEC]';
      case 'economy':
        return '[ECO]';
      case 'diplomacy':
        return '[DIP]';
      case 'domestic':
        return '[DOM]';
      case 'coalition':
        return '[COA]';
      default:
        return '[EVT]';
    }
  };

  const getStanceColor = (stance: number) => {
    if (stance >= 70) return 'green';
    if (stance >= 40) return 'yellow';
    return 'red';
  };

  const items = event.options.map((option) => ({
    label: option.text,
    value: option.id,
  }));

  const entityContext = event.entity_context || [];
  const activeSituations = event.active_situations || [];

  return (
    <Box flexDirection="column">
      {/* Active Situations */}
      {activeSituations.length > 0 && (
        <Box flexDirection="column" marginBottom={1} borderStyle="single" borderColor="red" padding={1}>
          <Text color="red" bold>Active Situations:</Text>
          {activeSituations.slice(0, 3).map((situation, i) => (
            <Text key={i} color="yellow">• {situation}</Text>
          ))}
        </Box>
      )}

      {/* Main Event */}
      <Box flexDirection="column" borderStyle="round" borderColor="cyan" padding={1}>
        <Box marginBottom={1}>
          <Text color="cyan">
            {getCategoryIcon(event.category)}{' '}
          </Text>
          <Text color={getUrgencyColor(event.urgency)} bold>
            [{event.urgency.toUpperCase()}]
          </Text>
          <Text color="white" bold>
            {' '}{event.title}
          </Text>
        </Box>

        <Box marginBottom={1} paddingX={1}>
          <Text color="white">{event.description}</Text>
        </Box>

        {/* Entity Context */}
        {entityContext.length > 0 && (
          <Box flexDirection="column" marginTop={1} marginBottom={1}>
            <Text color="magenta" bold>Entity Positions:</Text>
            {entityContext.slice(0, 5).map((entity) => (
              <Box key={entity.id} marginLeft={1} flexDirection="column">
                <Box>
                  <Text color={getStanceColor(entity.stance)}>
                    [{entity.stance}]
                  </Text>
                  <Text color="white" bold> {entity.name}: </Text>
                  <Text color="gray">{entity.reasoning}</Text>
                </Box>
                {entity.actions.map((action, i) => (
                  <Box key={i} marginLeft={2}>
                    <Text color={getUrgencyColor(action.urgency)}>
                      → {action.type.toUpperCase()}:
                    </Text>
                    <Text color="white"> {action.message}</Text>
                    {action.requires_response && (
                      <Text color="red"> [RESPONSE REQUIRED]</Text>
                    )}
                  </Box>
                ))}
              </Box>
            ))}
          </Box>
        )}

        <Box flexDirection="column" marginTop={1}>
          <Text color="cyan" bold>
            Your decision:
          </Text>
          <Box marginTop={1}>
            <SelectInput
              items={items}
              onSelect={(item) => onDecision(item.value)}
            />
          </Box>
        </Box>
      </Box>
    </Box>
  );
}
