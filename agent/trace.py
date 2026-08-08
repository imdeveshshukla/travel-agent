"""
Execution Trace — Structured observability for agent actions.
Records every step of the agent's reasoning and tool execution.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from agent.config import TRACES_DIR


class TraceEvent:
    """A single event in the execution trace."""

    def __init__(
        self,
        event_type: str,
        data: dict,
        timestamp: Optional[float] = None,
    ):
        self.event_type = event_type
        self.data = data
        self.timestamp = timestamp or time.time()
        self.duration_ms: Optional[float] = None

    def to_dict(self) -> dict:
        result = {
            "type": self.event_type,
            "timestamp": datetime.fromtimestamp(self.timestamp).isoformat(),
            "data": self.data,
        }
        if self.duration_ms is not None:
            result["duration_ms"] = round(self.duration_ms, 2)
        return result


class ExecutionTrace:
    """
    Records a structured trace of the agent's execution.
    Each conversation turn produces one trace with all events.
    """

    def __init__(self):
        self.events: list[TraceEvent] = []
        self.turn_count = 0
        self._current_turn_events: list[TraceEvent] = []
        self._turn_start_time: float = 0

    def start_turn(self, user_message: str):
        """Begin tracing a new conversation turn."""
        self.turn_count += 1
        self._current_turn_events = []
        self._turn_start_time = time.time()
        self._add_event("user_message", {"content": user_message})

    def log_llm_call(self, model: str):
        """Record an LLM API call."""
        self._add_event("llm_call", {"model": model})

    def log_tool_call(
        self,
        tool_name: str,
        arguments: dict,
        result: dict,
        duration_ms: float,
        approved: Optional[bool] = None,
    ):
        """Record a tool execution."""
        data = {
            "tool": tool_name,
            "arguments": arguments,
            "result_summary": self._summarize_result(result),
        }
        if approved is not None:
            data["approval_required"] = True
            data["approved"] = approved

        event = TraceEvent("tool_call", data)
        event.duration_ms = duration_ms
        self._current_turn_events.append(event)
        self.events.append(event)

    def log_response(self, response_text: str):
        """Record the agent's final response."""
        self._add_event("agent_response", {
            "content": response_text[:500],  # Truncate for trace
            "turn_duration_ms": round(
                (time.time() - self._turn_start_time) * 1000, 2
            ),
        })

    def log_error(self, error: str):
        """Record an error."""
        self._add_event("error", {"message": error})

    def _add_event(self, event_type: str, data: dict):
        """Add an event to the current turn and global list."""
        event = TraceEvent(event_type, data)
        self._current_turn_events.append(event)
        self.events.append(event)

    def _summarize_result(self, result: dict) -> str:
        """Create a brief summary of a tool result (avoid huge JSON in trace)."""
        result_str = json.dumps(result, default=str)
        if len(result_str) > 300:
            return result_str[:300] + "..."
        return result_str

    def get_current_turn_events(self) -> list[dict]:
        """Get events for the current turn."""
        return [e.to_dict() for e in self._current_turn_events]

    def get_all_events(self) -> list[dict]:
        """Get all trace events."""
        return [e.to_dict() for e in self.events]

    def save(self, filename: Optional[str] = None):
        """Save the trace to a JSON file."""
        TRACES_DIR.mkdir(parents=True, exist_ok=True)

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"trace_{timestamp}.json"

        filepath = TRACES_DIR / filename

        trace_data = {
            "total_turns": self.turn_count,
            "total_events": len(self.events),
            "events": self.get_all_events(),
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(trace_data, f, indent=2, ensure_ascii=False)

        return filepath

    def format_last_turn(self) -> str:
        """Format the last turn's events as a readable string for CLI display."""
        if not self._current_turn_events:
            return "No events in current turn."

        lines = []
        for event in self._current_turn_events:
            e = event.to_dict()
            event_type = e["type"]
            data = e["data"]

            if event_type == "user_message":
                lines.append(f"📝 User: {data['content'][:100]}")
            elif event_type == "llm_call":
                lines.append(f"🧠 LLM call → {data['model']}")
            elif event_type == "tool_call":
                duration = f" ({e.get('duration_ms', '?')}ms)" if 'duration_ms' in e else ""
                lines.append(f"🔧 Tool: {data['tool']}{duration}")
                lines.append(f"   Args: {json.dumps(data['arguments'])}")
                lines.append(f"   Result: {data['result_summary'][:150]}")
            elif event_type == "agent_response":
                dur = data.get('turn_duration_ms', '?')
                lines.append(f"✅ Response generated ({dur}ms total)")
            elif event_type == "error":
                lines.append(f"❌ Error: {data['message']}")

        return "\n".join(lines)
