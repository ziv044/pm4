import axios from 'axios';
import { GameEvent } from '../store/gameStore.js';

const API_BASE_URL = process.env.PM4_API_URL || 'http://localhost:8000';

console.log(`[API] Connecting to: ${API_BASE_URL}`);

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000, // 120s timeout for AI responses
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add request/response logging
client.interceptors.request.use((config) => {
  console.log(`[API] >>> ${config.method?.toUpperCase()} ${config.url}`);
  return config;
});

client.interceptors.response.use(
  (response) => {
    console.log(`[API] <<< ${response.status} ${response.config.url}`);
    return response;
  },
  (error) => {
    console.log(`[API] !!! ERROR: ${error.message}`);
    if (error.code === 'ECONNREFUSED') {
      console.log(`[API] !!! Backend not running at ${API_BASE_URL}`);
    }
    throw error;
  }
);

export interface DecisionResult {
  success: boolean;
  message: string;
  consequences: string[];
  entity_reactions: string[];
  newApproval: number;
  newBudget: number;
  newDay: number;
  hostagesHeld: number;
}

export interface GameSession {
  sessionId: string;
  playerName: string;
  day: number;
  approval: number;
  budget: number;
  crisisMode: boolean;
  crisisType: string | null;
  hostagesHeld: number;
  activeSituations: string[];
}

export const api = {
  async startNewGame(playerName: string, scenario: string = 'october_7'): Promise<GameSession> {
    const response = await client.post<GameSession>('/game/new', {
      playerName,
      scenario,
    });
    return response.data;
  },

  async getNextEvent(): Promise<GameEvent> {
    const response = await client.get<GameEvent>('/game/event');
    return response.data;
  },

  async makeDecision(eventId: string, optionId: string): Promise<DecisionResult> {
    const response = await client.post<DecisionResult>('/game/decision', {
      eventId,
      optionId,
    });
    return response.data;
  },

  async saveGame(): Promise<{ success: boolean }> {
    const response = await client.post('/game/save');
    return response.data;
  },

  async loadGame(saveId: string): Promise<GameSession> {
    const response = await client.get<GameSession>(`/game/load/${saveId}`);
    return response.data;
  },

  async getGameState(): Promise<GameSession> {
    const response = await client.get<GameSession>('/game/state');
    return response.data;
  },

  async getEntities(): Promise<{ entities: any[] }> {
    const response = await client.get('/game/entities');
    return response.data;
  },
};
