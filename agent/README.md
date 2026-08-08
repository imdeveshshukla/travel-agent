# 🧠 How to Build an AI Agent — The Modular Blueprint

This guide breaks down an AI agent into its **building blocks**.
It doesn't matter what LLM you pick — these modules stay the same.

---

## The Simplest Possible Agent

At its absolute minimum, an agent is just this:

```
User → Instructions + LLM + Tools → Response
```

That's it. Everything else is an enhancement.

---

## 🔴 Mandatory Modules (Every Agent Needs These)

These are the **non-negotiable** building blocks. Without any one of these,
you don't have an agent — you have a chatbot.

---

### 1. `instructions.py` — The Brain's Rules

**What:** A system prompt that tells the LLM who it is and how to behave.

**Why mandatory:** Without instructions, the LLM is a general chatbot.
Instructions turn it into a *specific* agent with a *specific* job.

```
"You are a travel assistant.
 Use tools for live data.
 Never invent information."
```

**Key decisions:**
- What can the agent do?
- What should it refuse to do?
- What tone should it use?

> **Rule of thumb:** If you removed the instructions and the agent
> still works the same — your instructions are too vague.

---

### 2. `llm.py` — The Thinking Engine

**What:** A wrapper around whatever LLM you're using (Gemini, OpenAI, Claude, local model).

**Why mandatory:** The LLM is what *reasons* about user input and decides what to do.

**What it does:**
```
Takes in:   conversation + tools + instructions
Gives back: text response  OR  tool call request
```

**Key design principle:** Make this a **thin adapter**. The rest of your code
should never know or care which LLM is behind it.

```python
# Good — provider agnostic
response = llm.generate(messages, system_prompt, tools)

# Bad — tied to one provider
response = genai.Client().models.generate_content(...)
```

---

### 3. `tools.py` — What the Agent Can Do

**What:** A list of tool/function definitions that tell the LLM what actions are available.

**Why mandatory:** Without tools, the LLM can only talk. It can't *do* anything.
Tools are what make an agent different from a chatbot.

**Each tool needs:**
```python
{
    "name": "search_trips",           # What to call
    "description": "Search for...",    # When to use it (LLM reads this!)
    "parameters": {                    # What inputs it needs
        "origin": {"type": "string"},
        "destination": {"type": "string"}
    }
}
```

> **Critical:** The LLM decides which tool to call based on the `description`.
> Bad descriptions = wrong tool calls. Write them like you're explaining to a new employee.

---

### 4. `tool_executor.py` — The Hands

**What:** The code that actually *runs* the tool when the LLM asks for it.

**Why mandatory:** The LLM only *decides* to call a tool. It can't execute code.
Your application must execute it and return the result.

```
LLM says:  "Call search_trips with origin=Mumbai"
           ↓
Executor:  runs the actual search
           ↓
Returns:   results back to the LLM
```

**The LLM never touches your database/API directly.**
The executor is the controlled gateway.

---

### 5. `agent.py` — The Loop (Orchestrator)

**What:** The main loop that ties everything together.

**Why mandatory:** This is the core "agent" behavior — the loop that keeps
going until the job is done.

```
┌──→ User message
│         ↓
│    Send to LLM (with instructions + tools)
│         ↓
│    LLM responds with:
│         ├── Text?     → Return to user. Done.
│         └── Tool call? → Execute tool
│                              ↓
│                         Send result back to LLM
│                              ↓
└─────────────────────── Loop again
```

**This loop is what makes it an agent, not a chatbot.**

A chatbot: User → LLM → Response (one shot)
An agent:  User → LLM → Tool → LLM → Tool → LLM → Response (multi-step)

---

### 6. The Interface (CLI / API / Web UI)

**What:** How the user talks to the agent. Could be a terminal, REST API, or web app.

**Why mandatory:** The agent needs a way to receive input and return output.

In our project: `cli.py` (Rich-powered terminal)

---

## The Mandatory Stack Visualized

```
┌─────────────────────────────────┐
│          INTERFACE              │  ← cli.py / API / web UI
├─────────────────────────────────┤
│          AGENT LOOP             │  ← agent.py (the orchestrator)
├────────┬────────┬───────────────┤
│  LLM   │ TOOLS  │ INSTRUCTIONS  │  ← llm.py, tools.py, instructions.py
├────────┴────────┴───────────────┤
│       TOOL EXECUTOR             │  ← tool_executor.py (runs the tools)
├─────────────────────────────────┤
│    DATA SOURCE (API / DB)       │  ← whatever your tools talk to
└─────────────────────────────────┘
```

**That's 6 modules. That's your minimum viable agent.**

---

## 🟢 Enhancement Modules (Add to Make it Better)

These are **optional** but make the agent significantly more useful,
reliable, and production-ready. Add them one by one.

---

### 7. `memory.py` — Remember the Conversation

**What:** Stores the conversation history so the agent has context.

**Why it helps:**
```
Without memory:
  User: "I'm going to Goa"       → Agent: "Great!"
  User: "Find me a trip"          → Agent: "Where to?" (forgot!)

With memory:
  User: "I'm going to Goa"       → Agent: "Great!"
  User: "Find me a trip"          → Agent: searches trips to Goa ✓
```

**Two types:**
| Type | What | Lifetime |
|------|------|----------|
| **Short-term** | Conversation messages | This session only |
| **Long-term** | User preferences, past interactions | Persists across sessions |

**Start with short-term.** Long-term is harder and usually not needed at first.

---

### 8. `knowledge.py` — Give it a Brain Library (RAG)

**What:** Lets the agent search through documents (policies, FAQs, manuals)
to answer questions that aren't in the database.

**Why it helps:** Your API has *data* (trips, bookings). But the agent also
needs *knowledge* (refund policy, luggage rules, company info).

```
User: "Can I cancel 3 hours before departure?"
       ↓
Agent can't find this in the trips database
       ↓
Agent searches knowledge base
       ↓
Finds: "Cancellation within 4 hours = no refund"
       ↓
Agent: "Unfortunately, tickets within 4 hours of departure are non-refundable."
```

**How it works (RAG):**
```
Documents → Split into chunks → Convert to vectors → Store in vector DB
                                                          ↓
User question → Convert to vector → Find similar chunks → Return to LLM
```

---

### 9. `guardrails.py` — Safety & Approval

**What:** Rules that prevent the agent from doing dangerous things without permission.

**Why it helps:** Read-only is safe. But once your agent can *write* data
(create bookings, cancel orders, send emails), you need guardrails.

**Pattern: Human-in-the-Loop**
```
Agent wants to cancel booking
       ↓
Show user: "I'm about to cancel BKG001. Approve? [Y/N]"
       ↓
User approves → Execute
User rejects  → Skip, inform LLM
```

**When to add:** The moment your agent has any *write* action.

---

### 10. `trace.py` — See What the Agent Did (Observability)

**What:** Records every step the agent takes — which tools it called,
what arguments it used, what results it got, how long it took.

**Why it helps:**
- **Debugging:** "Why did the agent give a wrong answer?" → Check the trace.
- **Trust:** Show users *how* the agent arrived at the answer.
- **Performance:** Find slow tools or unnecessary LLM calls.

```
📝 User: "Find trips to Goa"
🧠 LLM call → Gemini/gemini-2.0-flash
🔧 Tool: search_trips (origin=Mumbai, destination=Goa) [42ms]
   Result: 3 trips found
✅ Response generated (1.2s total)
```

**When to add:** Before going to production. Essential for debugging.

---

### 11. `config.py` — Centralized Settings

**What:** One place for all configuration — API keys, model names, paths, limits.

**Why it helps:** Without this, settings are scattered across files.
Changing a model name or API key means editing 5 files.

```python
# config.py — one source of truth
LLM_PROVIDER = "gemini"
MAX_TOOL_ITERATIONS = 10
TEMPERATURE = 0.3
```

---

## The Enhancement Priority Order

Add them in this order for maximum impact:

```
Priority 1 (add immediately):
  ✦ memory.py        — Without it, every message is standalone
  ✦ config.py        — Without it, your code is hard to maintain

Priority 2 (add when needed):
  ✦ guardrails.py    — When you add write/action tools
  ✦ knowledge.py     — When users ask questions your API can't answer

Priority 3 (add for production):
  ✦ trace.py         — When you need to debug/monitor
  ✦ context engineering — When context gets too large/expensive
```

---

## Quick Reference: Agent Module Checklist

```
MUST HAVE (not an agent without these):
  ☐ instructions.py    — What the agent is and does
  ☐ llm.py             — The LLM wrapper (provider-agnostic)
  ☐ tools.py           — Tool definitions (JSON Schema)
  ☐ tool_executor.py   — Runs the tools
  ☐ agent.py           — The agent loop (orchestrator)
  ☐ Interface           — CLI / API / Web UI

SHOULD HAVE (significantly better with these):
  ☐ memory.py          — Conversation history
  ☐ config.py          — Centralized settings
  ☐ guardrails.py      — Safety for write actions

NICE TO HAVE (for production / advanced use):
  ☐ knowledge.py       — RAG for document search
  ☐ trace.py           — Execution observability
  ☐ Context engineering — Smart context management
  ☐ Sandbox            — Code execution for complex tasks
  ☐ Multi-agent        — Multiple specialized agents working together
```

---

## The Golden Rules

1. **The LLM decides, your code executes.** The LLM never directly touches your DB or API.
2. **Start read-only.** Add write actions only after the read path works perfectly.
3. **Instructions matter more than you think.** 80% of agent bugs are bad instructions.
4. **Tools need great descriptions.** The LLM picks tools based on descriptions alone.
5. **Don't dump everything into context.** More context ≠ better answers. Be selective.
6. **The agent loop is simple.** Don't overcomplicate it. It's just: LLM → Tool → LLM → Done.
7. **Test with real questions.** Not "search trips" but "I want to go to Goa this weekend, what's cheap?"
