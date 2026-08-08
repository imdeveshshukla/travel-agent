"""
LLM Client — Multi-provider abstraction layer.
Supports Gemini, OpenAI, and Anthropic with a unified interface.

Each provider adapter:
  1. Converts universal tool definitions → provider-native format
  2. Converts universal message history → provider-native format
  3. Calls the provider API
  4. Converts the response → universal LLMResponse
"""

import json
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from agent.config import TEMPERATURE, MAX_OUTPUT_TOKENS


# ── Universal Response Types ────────────────────────────────

@dataclass
class ToolCallInfo:
    """A single tool/function call requested by the LLM."""
    id: str
    name: str
    arguments: dict


@dataclass
class LLMResponse:
    """Unified response from any LLM provider."""
    tool_calls: list[ToolCallInfo] = field(default_factory=list)
    text: str | None = None
    message: dict = field(default_factory=dict)   # Universal-format message to store in history


# ── Universal Message Format ────────────────────────────────
#
# All providers convert to/from this format:
#
# User:       {"role": "user", "content": "text"}
# Assistant:  {"role": "assistant", "content": "text"}
# Tool call:  {"role": "assistant", "content": null,
#              "tool_calls": [{"id": "x", "name": "fn", "arguments": {...}}]}
# Tool result:{"role": "tool", "tool_call_id": "x", "name": "fn", "content": "{...}"}
#


# ── Base Client ─────────────────────────────────────────────

class BaseLLMClient(ABC):
    """Abstract base class for LLM providers."""

    def __init__(self, model: str):
        self.model = model

    @abstractmethod
    def generate(
        self,
        messages: list[dict],
        system_prompt: str,
        tools: list[dict],
    ) -> LLMResponse:
        """
        Generate a response given conversation history, system prompt, and tools.

        Args:
            messages:      List of universal-format message dicts.
            system_prompt: The system instruction string.
            tools:         List of universal tool definition dicts.

        Returns:
            LLMResponse with tool_calls, text, and the message to store.
        """
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider name."""
        pass


# ═══════════════════════════════════════════════════════════
#  GEMINI
# ═══════════════════════════════════════════════════════════

class GeminiClient(BaseLLMClient):
    """Google Gemini via the google-genai SDK."""

    def __init__(self, api_key: str, model: str):
        super().__init__(model)
        from google import genai
        from google.genai import types
        self.client = genai.Client(api_key=api_key)
        self._types = types

    @property
    def provider_name(self) -> str:
        return "Gemini"

    def generate(self, messages, system_prompt, tools):
        types = self._types

        # Convert to native formats
        gemini_tools = self._convert_tools(tools)
        contents = self._convert_messages(messages)

        # Build config
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=TEMPERATURE,
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )
        if gemini_tools:
            config.tools = gemini_tools

        # Call API
        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=config,
        )

        return self._convert_response(response)

    # ── Conversions ─────────────────────────────────────────

    def _convert_tools(self, tools: list[dict]):
        types = self._types
        if not tools:
            return None

        declarations = []
        for tool in tools:
            params = tool.get("parameters", {})
            schema = self._dict_to_schema(params)
            declarations.append(
                types.FunctionDeclaration(
                    name=tool["name"],
                    description=tool["description"],
                    parameters=schema,
                )
            )
        return [types.Tool(function_declarations=declarations)]

    def _dict_to_schema(self, d: dict):
        """Recursively convert a JSON Schema dict to a Gemini Schema object."""
        types = self._types

        type_map = {
            "string": types.Type.STRING,
            "integer": types.Type.INTEGER,
            "number": types.Type.NUMBER,
            "boolean": types.Type.BOOLEAN,
            "object": types.Type.OBJECT,
            "array": types.Type.ARRAY,
        }

        schema_type = type_map.get(d.get("type", "string"), types.Type.STRING)
        kwargs: dict[str, Any] = {"type": schema_type}

        if "description" in d:
            kwargs["description"] = d["description"]
        if "properties" in d:
            kwargs["properties"] = {
                k: self._dict_to_schema(v) for k, v in d["properties"].items()
            }
        if "required" in d and d["required"]:
            kwargs["required"] = d["required"]
        if "items" in d:
            kwargs["items"] = self._dict_to_schema(d["items"])
        if "enum" in d:
            kwargs["enum"] = d["enum"]

        return types.Schema(**kwargs)

    def _convert_messages(self, messages: list[dict]):
        types = self._types
        contents = []

        for msg in messages:
            role = msg["role"]

            if role == "user":
                contents.append(
                    types.Content(
                        role="user",
                        parts=[types.Part.from_text(text=msg["content"])],
                    )
                )

            elif role == "assistant":
                parts = []
                if msg.get("content"):
                    parts.append(types.Part.from_text(text=msg["content"]))
                if msg.get("tool_calls"):
                    for tc in msg["tool_calls"]:
                        parts.append(
                            types.Part.from_function_call(
                                name=tc["name"],
                                args=tc["arguments"],
                            )
                        )
                if parts:
                    contents.append(types.Content(role="model", parts=parts))

            elif role == "tool":
                result_data = msg["content"]
                if isinstance(result_data, str):
                    try:
                        result_data = json.loads(result_data)
                    except json.JSONDecodeError:
                        result_data = {"result": result_data}
                contents.append(
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_function_response(
                                name=msg["name"],
                                response=result_data,
                            )
                        ],
                    )
                )

        return contents

    def _convert_response(self, response) -> LLMResponse:
        candidate = response.candidates[0]
        content = candidate.content

        tool_calls = []
        text_parts = []

        for part in content.parts:
            if part.function_call:
                fc = part.function_call
                tool_calls.append(
                    ToolCallInfo(
                        id=str(uuid.uuid4())[:8],
                        name=fc.name,
                        arguments=dict(fc.args) if fc.args else {},
                    )
                )
            if part.text:
                text_parts.append(part.text)

        text = "\n".join(text_parts) if text_parts else None

        # Build universal message
        if tool_calls:
            message = {
                "role": "assistant",
                "content": text,
                "tool_calls": [
                    {"id": tc.id, "name": tc.name, "arguments": tc.arguments}
                    for tc in tool_calls
                ],
            }
        else:
            message = {"role": "assistant", "content": text or ""}

        return LLMResponse(tool_calls=tool_calls, text=text, message=message)


# ═══════════════════════════════════════════════════════════
#  OPENAI
# ═══════════════════════════════════════════════════════════

class OpenAIClient(BaseLLMClient):
    """OpenAI GPT models via the openai SDK."""

    def __init__(self, api_key: str, model: str):
        super().__init__(model)
        from openai import OpenAI
        self.client = OpenAI(api_key=api_key)

    @property
    def provider_name(self) -> str:
        return "OpenAI"

    def generate(self, messages, system_prompt, tools):
        # Build messages with system prompt first
        openai_messages = [{"role": "system", "content": system_prompt}]
        openai_messages.extend(self._convert_messages(messages))

        # Build tools
        openai_tools = self._convert_tools(tools) if tools else None

        # Call API
        kwargs = {
            "model": self.model,
            "messages": openai_messages,
            "temperature": TEMPERATURE,
            "max_tokens": MAX_OUTPUT_TOKENS,
        }
        if openai_tools:
            kwargs["tools"] = openai_tools

        response = self.client.chat.completions.create(**kwargs)

        return self._convert_response(response)

    # ── Conversions ─────────────────────────────────────────

    def _convert_tools(self, tools: list[dict]):
        return [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["parameters"],
                },
            }
            for t in tools
        ]

    def _convert_messages(self, messages: list[dict]):
        openai_msgs = []

        for msg in messages:
            role = msg["role"]

            if role == "user":
                openai_msgs.append({"role": "user", "content": msg["content"]})

            elif role == "assistant":
                m: dict[str, Any] = {
                    "role": "assistant",
                    "content": msg.get("content") or "",
                }
                if msg.get("tool_calls"):
                    m["tool_calls"] = [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": json.dumps(tc["arguments"]),
                            },
                        }
                        for tc in msg["tool_calls"]
                    ]
                    m["content"] = None
                openai_msgs.append(m)

            elif role == "tool":
                content = msg["content"]
                if not isinstance(content, str):
                    content = json.dumps(content)
                openai_msgs.append({
                    "role": "tool",
                    "tool_call_id": msg["tool_call_id"],
                    "content": content,
                })

        return openai_msgs

    def _convert_response(self, response) -> LLMResponse:
        choice = response.choices[0]
        message = choice.message

        tool_calls = []
        if message.tool_calls:
            for tc in message.tool_calls:
                try:
                    args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    args = {}
                tool_calls.append(
                    ToolCallInfo(
                        id=tc.id,
                        name=tc.function.name,
                        arguments=args,
                    )
                )

        text = message.content

        if tool_calls:
            universal_msg = {
                "role": "assistant",
                "content": text,
                "tool_calls": [
                    {"id": tc.id, "name": tc.name, "arguments": tc.arguments}
                    for tc in tool_calls
                ],
            }
        else:
            universal_msg = {"role": "assistant", "content": text or ""}

        return LLMResponse(tool_calls=tool_calls, text=text, message=universal_msg)


# ═══════════════════════════════════════════════════════════
#  ANTHROPIC
# ═══════════════════════════════════════════════════════════

class AnthropicClient(BaseLLMClient):
    """Anthropic Claude models via the anthropic SDK."""

    def __init__(self, api_key: str, model: str):
        super().__init__(model)
        from anthropic import Anthropic
        self.client = Anthropic(api_key=api_key)

    @property
    def provider_name(self) -> str:
        return "Anthropic"

    def generate(self, messages, system_prompt, tools):
        # Convert to Anthropic format
        anthropic_messages = self._convert_messages(messages)
        anthropic_tools = self._convert_tools(tools) if tools else None

        # Call API
        kwargs: dict[str, Any] = {
            "model": self.model,
            "system": system_prompt,
            "messages": anthropic_messages,
            "max_tokens": MAX_OUTPUT_TOKENS,
            "temperature": TEMPERATURE,
        }
        if anthropic_tools:
            kwargs["tools"] = anthropic_tools

        response = self.client.messages.create(**kwargs)

        return self._convert_response(response)

    # ── Conversions ─────────────────────────────────────────

    def _convert_tools(self, tools: list[dict]):
        return [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["parameters"],
            }
            for t in tools
        ]

    def _convert_messages(self, messages: list[dict]):
        anthropic_msgs: list[dict] = []

        for msg in messages:
            role = msg["role"]

            if role == "user":
                anthropic_msgs.append({
                    "role": "user",
                    "content": msg["content"],
                })

            elif role == "assistant":
                content_blocks = []
                if msg.get("content"):
                    content_blocks.append({
                        "type": "text",
                        "text": msg["content"],
                    })
                if msg.get("tool_calls"):
                    for tc in msg["tool_calls"]:
                        content_blocks.append({
                            "type": "tool_use",
                            "id": tc["id"],
                            "name": tc["name"],
                            "input": tc["arguments"],
                        })
                if content_blocks:
                    anthropic_msgs.append({
                        "role": "assistant",
                        "content": content_blocks,
                    })

            elif role == "tool":
                content_data = msg["content"]
                if not isinstance(content_data, str):
                    content_data = json.dumps(content_data)

                tool_result_block = {
                    "type": "tool_result",
                    "tool_use_id": msg["tool_call_id"],
                    "content": content_data,
                }

                # Anthropic: tool results are user messages.
                # Merge consecutive tool results into one user message.
                if (
                    anthropic_msgs
                    and anthropic_msgs[-1]["role"] == "user"
                    and isinstance(anthropic_msgs[-1]["content"], list)
                ):
                    anthropic_msgs[-1]["content"].append(tool_result_block)
                else:
                    anthropic_msgs.append({
                        "role": "user",
                        "content": [tool_result_block],
                    })

        return anthropic_msgs

    def _convert_response(self, response) -> LLMResponse:
        tool_calls = []
        text_parts = []

        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append(
                    ToolCallInfo(
                        id=block.id,
                        name=block.name,
                        arguments=block.input if isinstance(block.input, dict) else {},
                    )
                )

        text = "\n".join(text_parts) if text_parts else None

        if tool_calls:
            universal_msg = {
                "role": "assistant",
                "content": text,
                "tool_calls": [
                    {"id": tc.id, "name": tc.name, "arguments": tc.arguments}
                    for tc in tool_calls
                ],
            }
        else:
            universal_msg = {"role": "assistant", "content": text or ""}

        return LLMResponse(tool_calls=tool_calls, text=text, message=universal_msg)


# ═══════════════════════════════════════════════════════════
#  FACTORY
# ═══════════════════════════════════════════════════════════

_PROVIDERS = {
    "gemini": GeminiClient,
    "openai": OpenAIClient,
    "anthropic": AnthropicClient,
}


def create_llm_client(
    provider: str, api_key: str, model: str
) -> BaseLLMClient:
    """
    Create an LLM client for the specified provider.

    Args:
        provider: One of 'gemini', 'openai', 'anthropic'.
        api_key:  The API key for the provider.
        model:    The model identifier.

    Returns:
        A BaseLLMClient instance.
    """
    client_class = _PROVIDERS.get(provider.lower())
    if not client_class:
        raise ValueError(
            f"Unknown provider '{provider}'. "
            f"Supported: {', '.join(_PROVIDERS.keys())}"
        )

    return client_class(api_key=api_key, model=model)
