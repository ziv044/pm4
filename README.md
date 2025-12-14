# PM4 - Israel Prime Minister Simulator

A CLI-based political simulation game where you take on the role of Israel's Prime Minister. Powered by Claude AI agents for dynamic, realistic gameplay.

## Architecture

```
pm4/
├── cli/          # Ink-based CLI interface (TypeScript/React)
└── backend/      # FastAPI backend with Claude agents (Python)
```

## Quick Start

### 1. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start the server
uvicorn app.main:app --reload
```

### 2. CLI Setup

```bash
cd cli
npm install
npm run dev
```

## Configuration

Create a `.env` file in the project root:

```
ANTHROPIC_API_KEY=your-api-key-here
```

## Gameplay

- Navigate complex political scenarios
- Manage coalition relationships with Israeli political parties
- Handle security, economic, diplomatic, and domestic crises
- Make decisions with real consequences powered by AI

## Tech Stack

- **CLI**: Ink (React for CLIs), TypeScript
- **Backend**: FastAPI, Python 3.11+
- **AI**: Claude (Anthropic)
