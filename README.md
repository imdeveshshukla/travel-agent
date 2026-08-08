# 🚌 TravelWay India — AI Travel Agent

An AI-powered travel operations assistant built with Python. Supports **Gemini**, **OpenAI**, and **Anthropic** — switch providers by changing one line in `.env`.

## Architecture

```
                    USER
                     │
                     ▼
                  AGENT
                     │
             ┌───────┴───────┐
             │               │
           MODEL           TOOLS
     (Gemini/OpenAI/       │
      Anthropic)     ┌─────┼──────┐
             │       │     │      │
             │     Trips Bookings Knowledge
             │       │     │      │
             │       ▼     ▼      ▼
             │    Database    RAG (ChromaDB)
             │
             └──────────┬────────────
                        ▼
                    RESPONSE
```

## Features

- 🔍 **Search trips** between Indian cities
- 📋 **Get trip details** (operator, price, amenities, seats)
- 🎫 **Search & view bookings** by customer, trip, or booking ID
- 📚 **Knowledge search** (refund policy, luggage rules, travel guidelines)
- 🧠 **Conversation memory** — remembers context within a session
- ✅ **Human-in-the-loop** — approval required for booking/cancellation
- 📊 **Execution trace** — full observability of agent actions
- 🔄 **Multi-provider** — switch between Gemini, OpenAI, and Anthropic

## Quick Start

### 1. Create virtual environment

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate    # macOS/Linux
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure your provider

Edit `.env` and set your provider + API key:

```env
# Choose: gemini, openai, or anthropic
LLM_PROVIDER=gemini

# Then set the matching API key:
GEMINI_API_KEY=your-key-here
# OPENAI_API_KEY=your-key-here
# ANTHROPIC_API_KEY=your-key-here
```

**Get free/trial keys:**
- Gemini: [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
- OpenAI: [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
- Anthropic: [console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys)

### 4. Run the agent

```bash
python cli.py
```

### 5. Try these queries

```
You: What trips are available from Mumbai to Goa tomorrow?
You: Tell me more about TRIP001
You: Find booking BKG001
You: What is the cancellation policy?
You: Can I carry 25 kg of luggage?
You: Cancel booking BKG002
```

## Switching Providers

Just change two values in `.env`:

```env
# Switch to OpenAI
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...

# Switch to Anthropic
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

No code changes needed — restart `cli.py` and the agent uses the new provider.

## CLI Commands

| Command  | Description                              |
|----------|------------------------------------------|
| `/help`  | Show available commands                  |
| `/clear` | Clear conversation history               |
| `/trace` | Show execution trace for the last turn   |
| `/save`  | Save full execution trace to disk        |
| `/quit`  | Exit the agent                           |

## Project Structure

```
travel-agent/
├── cli.py                    # Terminal chat interface
├── requirements.txt          # Python dependencies
├── .env                      # Provider & API key config
│
├── agent/                    # AI Agent core
│   ├── agent.py              # Main agent loop (orchestrator)
│   ├── llm.py                # Multi-provider LLM abstraction
│   │                         #   ├── GeminiClient
│   │                         #   ├── OpenAIClient
│   │                         #   └── AnthropicClient
│   ├── tools.py              # Tool schemas (JSON Schema, universal)
│   ├── tool_executor.py      # Tool dispatch & execution
│   ├── instructions.py       # System prompt
│   ├── memory.py             # Conversation & user memory
│   ├── knowledge.py          # RAG: ChromaDB + multi-provider embeddings
│   ├── guardrails.py         # Human-in-the-loop approval
│   ├── trace.py              # Execution trace / observability
│   └── config.py             # Multi-provider settings
│
├── api/                      # Internal Travel API
│   ├── server.py             # FastAPI REST endpoints
│   ├── models.py             # Pydantic data models
│   └── database.py           # JSON-file data layer
│
└── data/                     # Sample data & knowledge
    ├── trips.json            # 15 sample trips
    ├── bookings.json         # 8 sample bookings
    ├── customers.json        # 6 sample customers
    └── knowledge/            # Policy documents (RAG)
        ├── refund-policy.txt
        ├── luggage-policy.txt
        └── travel-rules.txt
```

## Optional: Run the REST API

```bash
python -m api.server
```

Then visit `http://localhost:8000/docs` for the interactive API docs.

## Tech Stack

- **LLM**: Gemini / OpenAI / Anthropic (switchable)
- **RAG**: ChromaDB + auto-detected embeddings
- **API**: FastAPI + Uvicorn
- **CLI**: Rich (terminal formatting)
- **Data**: JSON files (no external database needed)
