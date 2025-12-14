import React, { useState, useEffect, useCallback } from 'react';
import { Box, Text, useInput } from 'ink';
import Spinner from 'ink-spinner';
import TextInput from 'ink-text-input';
import SelectInput from 'ink-select-input';
import { useGameStore } from '../store/gameStore.js';
import { StatusBar } from '../components/StatusBar.js';
import { EventPanel } from '../components/EventPanel.js';
import { api } from '../utils/api.js';

// Static items to prevent re-renders
const INTRO_ITEMS = [
  { label: '▶ Begin', value: 'begin' },
  { label: '← Back to Menu', value: 'exit' },
];

interface GameProps {
  onExit: () => void;
  initialName?: string;
}

type GamePhase = 'intro' | 'naming' | 'loading' | 'playing' | 'paused';

export function Game({ onExit, initialName }: GameProps) {
  // Start in loading phase - naming is handled by App.tsx
  const [phase, setPhase] = useState<GamePhase>('loading');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Use individual selectors to prevent unnecessary re-renders
  const playerName = useGameStore((s) => s.playerName);
  const setPlayerName = useGameStore((s) => s.setPlayerName);
  const startGame = useGameStore((s) => s.startGame);
  const currentEvent = useGameStore((s) => s.currentEvent);
  const setCurrentEvent = useGameStore((s) => s.setCurrentEvent);
  const updateStats = useGameStore((s) => s.updateStats);
  const setCrisisState = useGameStore((s) => s.setCrisisState);
  const day = useGameStore((s) => s.day);
  const approval = useGameStore((s) => s.approval);
  const budget = useGameStore((s) => s.budget);
  const crisisMode = useGameStore((s) => s.crisisMode);
  const hostagesHeld = useGameStore((s) => s.hostagesHeld);

  // Handle escape key to exit from any phase - disabled to prevent re-render issues
  // useInput((input, key) => {
  //   if (key.escape) {
  //     onExit();
  //   }
  // });

  useEffect(() => {
    console.log(`[Game] Initial mount, initialName=${initialName}`);
    if (initialName) {
      initializeGame(initialName);
    }
  }, []);

  useEffect(() => {
    console.log(`[Game] State changed: phase=${phase}, currentEvent=${!!currentEvent}, loading=${loading}`);
    if (phase === 'playing' && !currentEvent && !loading) {
      console.log(`[Game] Triggering fetchNextEvent...`);
      fetchNextEvent();
    }
  }, [phase, currentEvent, loading]);

  const fetchNextEvent = async () => {
    console.log(`[Game] fetchNextEvent() called`);
    setLoading(true);
    setError(null);
    try {
      console.log(`[Game] Calling api.getNextEvent()...`);
      const event = await api.getNextEvent();
      console.log(`[Game] Got event: ${event.title}`);
      setCurrentEvent(event);
    } catch (err) {
      console.log(`[Game] Error fetching event:`, err);
      setError(err instanceof Error ? err.message : 'Failed to connect to backend');
    } finally {
      setLoading(false);
    }
  };

  const handleDecision = async (optionId: string) => {
    if (!currentEvent) return;

    setLoading(true);
    try {
      const result = await api.makeDecision(currentEvent.id, optionId);
      updateStats({
        approval: result.newApproval,
        budget: result.newBudget,
        day: result.newDay,
        hostagesHeld: result.hostagesHeld,
      });
      setCurrentEvent(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to process decision');
    } finally {
      setLoading(false);
    }
  };

  const handleNameSubmit = (name: string) => {
    setPlayerName(name);
    setPhase('loading');
    initializeGame(name);
  };

  const initializeGame = async (name: string) => {
    console.log(`[Game] initializeGame() called with name=${name}`);
    setLoading(true);
    try {
      console.log(`[Game] Calling api.startNewGame()...`);
      const session = await api.startNewGame(name);
      console.log(`[Game] Got session:`, session.sessionId);
      setCrisisState({
        crisisMode: session.crisisMode,
        crisisType: session.crisisType,
        hostagesHeld: session.hostagesHeld,
        activeSituations: session.activeSituations,
      });
      updateStats({
        approval: session.approval,
        budget: session.budget,
        day: session.day,
      });
      startGame();
      console.log(`[Game] Setting phase to 'playing'`);
      setPhase('playing');
    } catch (err) {
      console.log(`[Game] Error starting game:`, err);
      setError(err instanceof Error ? err.message : 'Failed to start game');
    } finally {
      setLoading(false);
    }
  };

  // Stable callback for intro selection
  const handleIntroSelect = useCallback((item: { value: string }) => {
    if (item.value === 'begin') {
      setPhase('naming');
    } else {
      onExit();
    }
  }, [onExit]);

  if (phase === 'intro') {
    return (
      <Box flexDirection="column" padding={1}>
        <Box borderStyle="double" borderColor="red" paddingX={2} marginBottom={1}>
          <Text color="red" bold>
            PM4 - OCTOBER 7, 2023
          </Text>
        </Box>
        <Box marginTop={1}>
          <Text color="yellow" bold>
            06:30 AM - Southern Israel
          </Text>
        </Box>
        <Box marginTop={1}>
          <Text color="white">
            Thousands of rockets are being launched from Gaza.
          </Text>
        </Box>
        <Box marginTop={1}>
          <Text color="white">
            Hamas operatives have breached the border fence.
          </Text>
        </Box>
        <Box marginTop={1}>
          <Text color="white">
            Reports of mass casualties are coming in from multiple communities.
          </Text>
        </Box>
        <Box marginTop={1}>
          <Text color="white">
            As Prime Minister, you must lead Israel through its darkest hour.
          </Text>
        </Box>
        <Box marginTop={2}>
          <SelectInput items={INTRO_ITEMS} onSelect={handleIntroSelect} />
        </Box>
      </Box>
    );
  }

  if (phase === 'naming') {
    return (
      <Box flexDirection="column" padding={1}>
        <NameInput onSubmit={handleNameSubmit} />
      </Box>
    );
  }

  if (phase === 'loading' || (loading && !currentEvent)) {
    return (
      <Box padding={1}>
        <Text color="cyan">
          <Spinner type="dots" />
        </Text>
        <Text> Initializing crisis response systems...</Text>
      </Box>
    );
  }

  if (error) {
    return (
      <Box flexDirection="column" padding={1}>
        <Text color="red">Error: {error}</Text>
        <Text color="gray" dimColor>
          Make sure the backend server is running:
        </Text>
        <Text color="gray" dimColor>
          cd backend && python -m uvicorn app.main:app --reload
        </Text>
        <Box marginTop={1}>
          <Text color="cyan">Press Escape to return to menu</Text>
        </Box>
      </Box>
    );
  }

  return (
    <Box flexDirection="column">
      <StatusBar
        day={day}
        approval={approval}
        budget={budget}
        playerName={playerName}
        crisisMode={crisisMode}
        hostagesHeld={hostagesHeld}
      />
      <Box marginTop={1}>
        {loading ? (
          <Box>
            <Text color="cyan">
              <Spinner type="dots" />
            </Text>
            <Text> Processing decision...</Text>
          </Box>
        ) : currentEvent ? (
          <EventPanel event={currentEvent} onDecision={handleDecision} />
        ) : (
          <Box>
            <Text color="cyan">
              <Spinner type="dots" />
            </Text>
            <Text> Awaiting intelligence reports...</Text>
          </Box>
        )}
      </Box>
    </Box>
  );
}

function NameInput({ onSubmit }: { onSubmit: (name: string) => void }) {
  const [name, setName] = useState('');

  return (
    <Box flexDirection="column">
      <Text color="yellow">Enter your name, Prime Minister TEST:</Text>
      <Box marginTop={1}>
        <Text color="cyan">&gt; </Text>
        <TextInput
          value={name}
          onChange={setName}
          onSubmit={() => name.trim() && onSubmit(name.trim())}
          placeholder="Your name..."
        />
      </Box>
    </Box>
  );
}
