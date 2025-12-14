import React from 'react';
import { Box, Text } from 'ink';
import BigText from 'ink-big-text';
import SelectInput from 'ink-select-input';

interface MainMenuProps {
  onNewGame: () => void;
  onContinue: () => void;
}

export function MainMenu({ onNewGame, onContinue }: MainMenuProps) {
  const items = [
    { label: 'New Game', value: 'new' },
    { label: 'Continue', value: 'continue' },
    { label: 'Settings', value: 'settings' },
    { label: 'Exit', value: 'exit' },
  ];

  const handleSelect = (item: { label: string; value: string }) => {
    switch (item.value) {
      case 'new':
        onNewGame();
        break;
      case 'continue':
        onContinue();
        break;
      case 'exit':
        process.exit(0);
    }
  };

  return (
    <Box flexDirection="column" alignItems="center">
      <BigText text="PM4" font="block" />
      <Text color="cyan" bold>
        Israel Prime Minister Simulator
      </Text>
      <Text color="gray" dimColor>
        Powered by Claude AI Agents
      </Text>
      <Box marginTop={2}>
        <SelectInput items={items} onSelect={handleSelect} />
      </Box>
      <Box marginTop={2}>
        <Text color="gray">Use arrow keys to navigate, Enter to select</Text>
      </Box>
    </Box>
  );
}
