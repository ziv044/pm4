import { create } from 'zustand';

export interface GameState {
  // Game status
  isRunning: boolean;
  isPaused: boolean;
  debugMode: boolean;

  // Player state
  playerName: string;
  approval: number;
  budget: number;
  day: number;

  // Crisis state
  crisisMode: boolean;
  crisisType: string | null;
  hostagesHeld: number;
  activeSituations: string[];

  // Current events/messages
  currentEvent: GameEvent | null;
  notifications: Notification[];

  // Actions
  setDebugMode: (debug: boolean) => void;
  setPlayerName: (name: string) => void;
  startGame: () => void;
  pauseGame: () => void;
  resumeGame: () => void;
  setCurrentEvent: (event: GameEvent | null) => void;
  addNotification: (notification: Notification) => void;
  updateStats: (stats: Partial<GameStats>) => void;
  setCrisisState: (crisis: CrisisState) => void;
  resetGame: () => void;
}

export interface GameStats {
  approval: number;
  budget: number;
  day: number;
  hostagesHeld?: number;
}

export interface CrisisState {
  crisisMode: boolean;
  crisisType: string | null;
  hostagesHeld: number;
  activeSituations: string[];
}

export interface EntityAction {
  type: string;
  message: string;
  urgency: string;
  requires_response: boolean;
}

export interface EntityContext {
  id: string;
  name: string;
  stance: number;
  relevance: number;
  reasoning: string;
  actions: EntityAction[];
}

export interface PendingDemand {
  id: string;
  entity: string;
  message: string;
  urgency: string;
  deadline_days?: number;
}

export interface GameEvent {
  id: string;
  title: string;
  description: string;
  options: EventOption[];
  urgency: 'low' | 'medium' | 'high' | 'critical';
  category: 'security' | 'economy' | 'diplomacy' | 'domestic' | 'coalition';
  entity_context?: EntityContext[];
  pending_demands?: PendingDemand[];
  crisis_mode?: boolean;
  active_situations?: string[];
}

export interface EventOption {
  id: string;
  text: string;
  preview?: string;
}

export interface Notification {
  id: string;
  message: string;
  type: 'info' | 'success' | 'warning' | 'error';
  timestamp: Date;
}

const initialState = {
  isRunning: false,
  isPaused: false,
  debugMode: false,
  playerName: '',
  approval: 50,
  budget: 100,
  day: 1,
  crisisMode: false,
  crisisType: null,
  hostagesHeld: 0,
  activeSituations: [],
  currentEvent: null,
  notifications: [],
};

export const useGameStore = create<GameState>((set) => ({
  ...initialState,

  setDebugMode: (debug) => set({ debugMode: debug }),

  setPlayerName: (name) => set({ playerName: name }),

  startGame: () => set({ isRunning: true, isPaused: false }),

  pauseGame: () => set({ isPaused: true }),

  resumeGame: () => set({ isPaused: false }),

  setCurrentEvent: (event) => set({ currentEvent: event }),

  addNotification: (notification) =>
    set((state) => ({
      notifications: [...state.notifications.slice(-9), notification],
    })),

  updateStats: (stats) => set((state) => ({
    ...state,
    ...stats,
    hostagesHeld: stats.hostagesHeld ?? state.hostagesHeld,
  })),

  setCrisisState: (crisis) => set({
    crisisMode: crisis.crisisMode,
    crisisType: crisis.crisisType,
    hostagesHeld: crisis.hostagesHeld,
    activeSituations: crisis.activeSituations,
  }),

  resetGame: () => set(initialState),
}));
