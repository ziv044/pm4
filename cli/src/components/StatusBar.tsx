import React from 'react';
import { Box, Text } from 'ink';

interface StatusBarProps {
  day: number;
  approval: number;
  budget: number;
  playerName: string;
  crisisMode?: boolean;
  hostagesHeld?: number;
}

export function StatusBar({
  day,
  approval,
  budget,
  playerName,
  crisisMode,
  hostagesHeld,
}: StatusBarProps) {
  const getApprovalColor = (value: number) => {
    if (value >= 60) return 'green';
    if (value >= 40) return 'yellow';
    return 'red';
  };

  const getBudgetColor = (value: number) => {
    if (value >= 70) return 'green';
    if (value >= 40) return 'yellow';
    return 'red';
  };

  return (
    <Box flexDirection="column">
      {crisisMode && (
        <Box
          borderStyle="double"
          borderColor="red"
          paddingX={2}
          marginBottom={1}
          justifyContent="center"
        >
          <Text color="red" bold>
            CRISIS MODE - NATIONAL EMERGENCY
          </Text>
        </Box>
      )}
      <Box
        borderStyle="single"
        borderColor="gray"
        paddingX={2}
        paddingY={0}
        justifyContent="space-between"
      >
        <Box>
          <Text color="white" bold>
            PM {playerName}
          </Text>
        </Box>
        <Box>
          <Text color="cyan">Day </Text>
          <Text color="white" bold>
            {day}
          </Text>
        </Box>
        <Box>
          <Text color="gray">Approval: </Text>
          <Text color={getApprovalColor(approval)} bold>
            {approval}%
          </Text>
        </Box>
        <Box>
          <Text color="gray">Budget: </Text>
          <Text color={getBudgetColor(budget)} bold>
            {budget}B
          </Text>
        </Box>
        {hostagesHeld !== undefined && hostagesHeld > 0 && (
          <Box>
            <Text color="gray">Hostages: </Text>
            <Text color="red" bold>
              {hostagesHeld}
            </Text>
          </Box>
        )}
      </Box>
    </Box>
  );
}
