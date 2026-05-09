# RealEstateAI — Agentic AI Broker Platform

A full-stack agentic AI application for real estate brokers featuring multiple specialized AI agents that help with property search, market analysis, client management, and listing generation.

## Tech Stack
- **Backend**: Python 3.11+ / FastAPI / SQLAlchemy / SQLite
- **Frontend**: React 19 / Vite / react-icons / react-markdown
- **AI**: OpenAI GPT (with graceful fallback when no API key is set)

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        React Dashboard                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │Dashboard │ │ AI Chat  │ │Properties│ │ Clients  │ Insights  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST API
┌────────────────────────────┴────────────────────────────────────┐
│                      FastAPI Backend                             │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    Orchestrator Agent                      │  │
│  │  (Intent Classification → Route to Specialist)            │  │
│  └──┬────────────┬────────────┬────────────┬────────────────┘  │
│     │            │            │            │                    │
│  ┌──┴───┐  ┌────┴───┐  ┌────┴───┐  ┌────┴────┐              │
│  │Prop. │  │Market  │  │Client  │  │Listing  │              │
│  │Agent │  │Agent   │  │Agent   │  │Agent    │              │
│  └──────┘  └────────┘  └────────┘  └─────────┘              │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              SQLite Database                               │  │
│  │  Properties | Clients | Conversations | Messages          │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## AI Agents

| Agent | Capabilities |
|-------|-------------|
| **Orchestrator** | Intent classification, request routing, context management |
| **PropertyAgent** | Natural language property search, filtering, recommendations |
| **MarketAgent** | Market trends, comparable analysis, valuations, insights |
| **ClientAgent** | Client matching, follow-up drafts, preference management |
| **ListingAgent** | MLS descriptions, social media posts, listing improvements |

## Quick Start

### 1. Backend

```bash
cd backend
pip install -r requirements.txt

# Optional: Set OpenAI API key for full AI capabilities
# Without it, agents use intelligent fallback responses
set OPENAI_API_KEY=sk-your-key-here

uvicorn main:app --reload --port 8000
```

Backend runs at http://localhost:8000 — API docs at http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at http://localhost:5173 (proxies API to backend)

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat` | Send message to AI orchestrator |
| GET | `/api/conversations` | List conversations |
| GET | `/api/conversations/{id}/messages` | Get conversation history |
| POST | `/api/conversations` | Create new conversation |
| GET | `/api/properties` | List/filter properties |
| GET | `/api/properties/stats` | Property statistics |
| POST | `/api/properties` | Create property |
| PUT | `/api/properties/{id}` | Update property |
| DELETE | `/api/properties/{id}` | Delete property |
| GET | `/api/clients` | List clients |
| GET | `/api/clients/{id}/matches` | Get property matches |
| POST | `/api/clients` | Create client |

## Sample Prompts

Try these in the AI Chat:
- "Find 3-bedroom homes under $500K in Atlanta"
- "What's the market trend in Austin?"
- "Draft a follow-up email for my buyer Sarah Johnson"
- "Generate a compelling listing for 742 Evergreen Terrace"
- "Compare condos in Chicago and San Francisco"
- "Which of my clients might like the Scottsdale property?"

## Seed Data

The app seeds 10 diverse properties ($250K–$1.75M) across US cities and 5 client profiles on first startup.

## License

MIT
