import React, { useState } from 'react';
import { Box, Text } from 'ink';
import TextInput from 'ink-text-input';
import { MainMenu } from './screens/MainMenu.js';
import { Game } from './screens/Game.js';
import { useGameStore } from './store/gameStore.js';

type Screen = 'menu' | 'naming' | 'game' | 'settings';

interface AppProps {
  flags: {
    new?: boolean;
    continue?: boolean;
    debug?: boolean;
    name?: string;
  };
}

export function App({ flags }: AppProps) {
  const [screen, setScreen] = useState<Screen>(flags.new ? 'naming' : 'menu');
  const [playerName, setPlayerName] = useState(flags.name || '');
  const setDebugMode = useGameStore((s) => s.setDebugMode);

  console.log(`[App] Render: screen=${screen}, playerName="${playerName}"`);

  React.useEffect(() => {
    if (flags.debug) {
      setDebugMode(true);
    }
  }, [flags.debug]);

  // If name provided via flag, skip naming
  React.useEffect(() => {
    if (flags.name && screen === 'naming') {
      console.log(`[App] Setting name from flag: ${flags.name}`);
      setPlayerName(flags.name);
      setScreen('game');
    }
  }, [flags.name]);

  const handleNameSubmit = (name: string) => {
    console.log(`[App] handleNameSubmit called with: "${name}"`);
    if (name.trim()) {
      setPlayerName(name.trim());
      setScreen('game');
    }
  };

  return (
    <Box flexDirection="column" padding={1}>
      {screen === 'menu' && (
        <MainMenu
          onNewGame={() => setScreen('naming')}
          onContinue={() => setScreen('game')}
        />
      )}
      {screen === 'naming' && (
        <NameInputScreen onSubmit={handleNameSubmit} />
      )}
      {screen === 'game' && (
        <Game onExit={() => setScreen('menu')} initialName={playerName} />
      )}
    </Box>
  );
}

function NameInputScreen({ onSubmit }: { onSubmit: (name: string) => void }) {
  const [name, setName] = useState('');

  return (
    <Box flexDirection="column">
      <Text color="yellow">Enter your name, Prime Minister:</Text>
      <Box marginTop={1}>
        <Text color="cyan">&gt; </Text>
        <TextInput
          value={name}
          onChange={setName}
          onSubmit={() => onSubmit(name)}
          placeholder="Your name..."
        />
      </Box>
    </Box>
  );
}
