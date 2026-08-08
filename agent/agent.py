"""
Travel Agent — Core agent loop (orchestrator).

Provider-agnostic: works with Gemini, OpenAI, or Anthropic.
The LLM provider is selected via the LLM_PROVIDER env var.

Loop:
1. Receives user messages
2. Builds context (system prompt + conversation + tools)
3. Calls the LLM (via the universal BaseLLMClient interface)
4. If the LLM wants to call a tool → executes it → sends result back → loops
5. If the LLM returns text → returns it to the user
6. Records everything in the execution trace
"""

import time
from datetime import datetime

from agent.llm import create_llm_client
from agent.tools import TOOL_DEFINITIONS
from agent.tool_executor import ToolExecutor
from agent.instructions import get_system_prompt
from agent.memory import ConversationMemory, UserMemory
from agent.guardrails import Guardrails
from agent.trace import ExecutionTrace
from agent.config import get_active_config, MAX_TOOL_ITERATIONS


class TravelAgent:
    """
    The AI Travel Agent.

    Architecture:
        User Message
            ↓
        Agent (this class)
            ├── LLM (Gemini / OpenAI / Anthropic)
            ├── Tools (search_trips, get_booking, etc.)
            ├── Memory (conversation + user prefs)
            ├── Knowledge (RAG policy search)
            ├── Guardrails (human-in-the-loop)
            └── Trace (observability)
            ↓
        Response
    """

    def __init__(self):
        # Resolve active provider
        provider, api_key, model = get_active_config()
        self.provider = provider
        self.model = model

        # Core components
        self.llm = create_llm_client(provider, api_key, model)
        self.tool_executor = ToolExecutor()

        # Memory
        self.conversation = ConversationMemory()
        self.user_memory = UserMemory()

        # Safety & observability
        self.guardrails = Guardrails()
        self.trace = ExecutionTrace()

        # Callbacks for real-time UI updates
        self.on_tool_call = None     # Called when a tool is invoked
        self.on_tool_result = None   # Called when a tool returns

    def chat(self, user_message: str) -> str:
        """
        Process a user message and return the agent's response.

        This is the main agent loop:
        1. Add user message to conversation
        2. Build system prompt with date + user preferences
        3. Call LLM with conversation + tools
        4. If tool calls → execute → add results → loop back to 3
        5. If text response → return to user

        Args:
            user_message: The user's input.

        Returns:
            The agent's text response.
        """
        # Start tracing
        self.trace.start_turn(user_message)

        # Add user message to conversation memory
        self.conversation.add_user_message(user_message)

        # Build system prompt
        current_date = datetime.now().strftime("%A, %B %d, %Y")
        system_prompt = get_system_prompt(current_date)

        # Inject user preferences if any
        user_prefs = self.user_memory.get_context_string()
        if user_prefs:
            system_prompt += f"\n\n## USER PREFERENCES\n{user_prefs}"

        # Agent loop — keep calling the LLM until we get a text response
        iterations = 0

        while iterations < MAX_TOOL_ITERATIONS:
            iterations += 1

            # Call the LLM
            self.trace.log_llm_call(f"{self.llm.provider_name}/{self.model}")

            try:
                response = self.llm.generate(
                    messages=self.conversation.get_messages(),
                    system_prompt=system_prompt,
                    tools=TOOL_DEFINITIONS,
                )
            except Exception as e:
                error_msg = f"LLM call failed: {str(e)}"
                self.trace.log_error(error_msg)
                return f"I'm sorry, I encountered an error: {str(e)}"

            # Add the model's response to conversation memory
            self.conversation.add_assistant_message(response.message)

            # If there are function calls, execute them
            if response.tool_calls:
                for tc in response.tool_calls:
                    tool_name = tc.name
                    arguments = tc.arguments

                    # Notify UI
                    if self.on_tool_call:
                        self.on_tool_call(tool_name, arguments)

                    # Check if approval is needed
                    approved = True
                    if self.guardrails.requires_approval(tool_name):
                        approved = self.guardrails.request_approval(
                            tool_name, arguments
                        )

                    if approved:
                        # Execute the tool
                        start_time = time.time()
                        result = self.tool_executor.execute(tool_name, arguments)
                        duration_ms = (time.time() - start_time) * 1000

                        # Log to trace
                        self.trace.log_tool_call(
                            tool_name, arguments, result, duration_ms
                        )
                    else:
                        # User rejected the action
                        result = {
                            "status": "rejected",
                            "message": "The user declined this action.",
                        }
                        self.trace.log_tool_call(
                            tool_name, arguments, result, 0, approved=False
                        )

                    # Notify UI
                    if self.on_tool_result:
                        self.on_tool_result(tool_name, result)

                    # Add tool result to conversation
                    self.conversation.add_tool_result(tc.id, tool_name, result)

                # Continue the loop — the LLM needs to process tool results
                continue

            # No function calls — we have a text response
            if response.text:
                self.trace.log_response(response.text)
                return response.text

            # Edge case: no function calls and no text
            self.trace.log_error("Empty response from LLM")
            return "I'm sorry, I wasn't able to generate a response. Could you try rephrasing?"

        # Max iterations reached
        self.trace.log_error(f"Max tool iterations ({MAX_TOOL_ITERATIONS}) reached")
        return (
            "I've been working on your request but it's taking too many steps. "
            "Could you try a more specific question?"
        )

    def clear_conversation(self):
        """Reset the conversation history."""
        self.conversation.clear()

    def get_trace(self) -> str:
        """Get the formatted trace for the last turn."""
        return self.trace.format_last_turn()

    def save_trace(self) -> str:
        """Save the full execution trace to disk."""
        path = self.trace.save()
        return str(path)
