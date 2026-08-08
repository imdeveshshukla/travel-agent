"""
Memory — Conversation history and user preference tracking.
Uses universal message format (provider-agnostic).
"""

import json
from pathlib import Path
from typing import Optional


class ConversationMemory:
    """
    Manages the conversation history in a universal message format.

    Universal format:
        User:        {"role": "user", "content": "text"}
        Assistant:   {"role": "assistant", "content": "text"}
        Tool call:   {"role": "assistant", "content": null,
                      "tool_calls": [{"id": "x", "name": "fn", "arguments": {...}}]}
        Tool result: {"role": "tool", "tool_call_id": "x", "name": "fn", "content": "{...}"}
    """

    def __init__(self, max_turns: int = 50):
        self.max_turns = max_turns
        self.messages: list[dict] = []
        self._turn_count = 0

    def add_user_message(self, text: str):
        """Add a user message to the conversation."""
        self.messages.append({"role": "user", "content": text})
        self._turn_count += 1

    def add_assistant_message(self, message: dict):
        """Add the universal-format message from LLMResponse."""
        self.messages.append(message)

    def add_tool_result(self, tool_call_id: str, name: str, result: dict):
        """Add a tool result to the conversation."""
        self.messages.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "name": name,
            "content": json.dumps(result, default=str),
        })

    def get_messages(self) -> list[dict]:
        """
        Get the conversation messages for the next API call.
        Trims old messages if the conversation is too long.
        """
        if self._turn_count > self.max_turns:
            # Keep the most recent messages (roughly half)
            keep = self.max_turns // 2
            cut_index = max(0, len(self.messages) - keep * 3)

            # Must start with a user text message (not a tool result)
            while cut_index < len(self.messages):
                msg = self.messages[cut_index]
                if msg["role"] == "user" and isinstance(msg.get("content"), str):
                    break
                cut_index += 1

            self.messages = self.messages[cut_index:]

        return self.messages

    def clear(self):
        """Clear all conversation history."""
        self.messages = []
        self._turn_count = 0

    @property
    def message_count(self) -> int:
        return len(self.messages)


class UserMemory:
    """
    Persistent memory for user preferences extracted from conversations.
    Stores preferences like preferred origin, seat choice, etc.
    """

    def __init__(self, storage_path: Optional[Path] = None):
        self.storage_path = storage_path or Path("user_memory.json")
        self.preferences: dict = {}
        self._load()

    def _load(self):
        """Load preferences from disk."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    self.preferences = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.preferences = {}

    def _save(self):
        """Persist preferences to disk."""
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(self.preferences, f, indent=2, ensure_ascii=False)

    def set(self, key: str, value: str):
        """Store a preference."""
        self.preferences[key] = value
        self._save()

    def get(self, key: str, default: str = "") -> str:
        """Retrieve a preference."""
        return self.preferences.get(key, default)

    def get_all(self) -> dict:
        """Get all stored preferences."""
        return dict(self.preferences)

    def clear(self):
        """Clear all preferences."""
        self.preferences = {}
        self._save()

    def get_context_string(self) -> str:
        """
        Format preferences as a string for injection into the system prompt.
        Only returns non-empty preferences.
        """
        if not self.preferences:
            return ""

        lines = ["Known user preferences:"]
        for key, value in self.preferences.items():
            lines.append(f"  - {key}: {value}")

        return "\n".join(lines)
