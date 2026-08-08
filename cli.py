"""
Travel Agent CLI — Rich-powered terminal interface.

Commands:
    /quit, /exit    — Exit the agent
    /clear          — Clear conversation history
    /trace          — Show execution trace for the last turn
    /save           — Save the full trace to disk
    /help           — Show this help
"""

import sys
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.text import Text
from rich.live import Live
from rich.spinner import Spinner
from rich.theme import Theme

from agent.config import validate_config, get_active_config, LLM_PROVIDER
from agent.agent import TravelAgent


# ── Theme ───────────────────────────────────────────────────

custom_theme = Theme({
    "info": "cyan",
    "warning": "yellow",
    "error": "bold red",
    "success": "bold green",
    "tool": "magenta",
    "agent": "bold bright_green",
    "user": "bold bright_cyan",
})

console = Console(theme=custom_theme)


# ── Banner ──────────────────────────────────────────────────

BANNER = """
[bold bright_green]
  ╔══════════════════════════════════════════════════╗
  ║          🚌  TravelWay India Agent  🚌          ║
  ║                                                  ║
  ║   Your AI-powered travel operations assistant    ║
  ╚══════════════════════════════════════════════════╝
[/bold bright_green]
"""

HELP_TEXT = """
[bold]Available Commands:[/bold]

  [cyan]/help[/cyan]     — Show this help message
  [cyan]/clear[/cyan]    — Clear conversation history
  [cyan]/trace[/cyan]    — Show execution trace for the last turn
  [cyan]/save[/cyan]     — Save full execution trace to disk
  [cyan]/quit[/cyan]     — Exit the agent

[bold]Try asking:[/bold]

  [dim]• "What trips are available from Mumbai to Goa tomorrow?"
  • "Tell me more about TRIP001"
  • "Find booking BKG001"
  • "What is the cancellation policy?"
  • "Can I carry 25 kg of luggage?"
  • "Compare trips from Delhi to Jaipur"[/dim]
"""


# ── Callbacks ───────────────────────────────────────────────

def on_tool_call(tool_name: str, arguments: dict):
    """Display when a tool is being called."""
    args_str = ", ".join(f"{k}={v}" for k, v in arguments.items())
    console.print(
        f"  [tool]🔧 Calling[/tool] [bold]{tool_name}[/bold]"
        f"[dim]({args_str})[/dim]"
    )


def on_tool_result(tool_name: str, result: dict):
    """Display when a tool returns."""
    if "error" in result:
        console.print(f"  [error]   ✗ Error: {result['error']}[/error]")
    else:
        # Show a brief summary
        if "count" in result:
            console.print(
                f"  [success]   ✓ Got {result['count']} result(s)[/success]"
            )
        elif "status" in result:
            console.print(
                f"  [success]   ✓ Status: {result['status']}[/success]"
            )
        else:
            console.print(f"  [success]   ✓ Done[/success]")


# ── Main Loop ──────────────────────────────────────────────

def main():
    """Run the Travel Agent CLI."""

    # Validate config
    errors = validate_config()
    if errors:
        console.print("\n[error]Configuration Error:[/error]\n")
        for err in errors:
            console.print(f"  [error]• {err}[/error]")
        console.print(
            "\n[dim]Fix the issues above and try again.[/dim]\n"
        )
        sys.exit(1)

    # Get active config for display
    provider, _, model = get_active_config()

    # Print banner
    console.print(BANNER)
    console.print(
        f"  [dim]Provider: {provider.capitalize()} │ "
        f"Model: {model} │ "
        f"Type /help for commands[/dim]\n"
    )

    # Create agent
    agent = TravelAgent()
    agent.on_tool_call = on_tool_call
    agent.on_tool_result = on_tool_result

    # Main loop
    while True:
        try:
            # Get user input
            console.print("[user]You:[/user] ", end="")
            user_input = input().strip()

            if not user_input:
                continue

            # Handle commands
            if user_input.startswith("/"):
                command = user_input.lower().split()[0]

                if command in ("/quit", "/exit"):
                    console.print("\n[dim]Goodbye! Safe travels. 🚌[/dim]\n")
                    break

                elif command == "/clear":
                    agent.clear_conversation()
                    console.print(
                        "  [success]✓ Conversation cleared[/success]\n"
                    )
                    continue

                elif command == "/trace":
                    trace_text = agent.get_trace()
                    trace_panel = Panel(
                        trace_text,
                        title="[bold]Execution Trace[/bold]",
                        border_style="cyan",
                        padding=(1, 2),
                    )
                    console.print(trace_panel)
                    console.print()
                    continue

                elif command == "/save":
                    path = agent.save_trace()
                    console.print(
                        f"  [success]✓ Trace saved to {path}[/success]\n"
                    )
                    continue

                elif command == "/help":
                    console.print(HELP_TEXT)
                    continue

                else:
                    console.print(
                        f"  [warning]Unknown command: {command}. "
                        f"Type /help for available commands.[/warning]\n"
                    )
                    continue

            # Process the message
            console.print()  # Blank line before tool calls

            # Call the agent (tool callbacks will print during this)
            response = agent.chat(user_input)

            # Display the response
            console.print()
            response_panel = Panel(
                Markdown(response),
                title="[agent]🤖 Agent[/agent]",
                border_style="bright_green",
                padding=(1, 2),
            )
            console.print(response_panel)
            console.print()

        except KeyboardInterrupt:
            console.print("\n\n[dim]Interrupted. Type /quit to exit.[/dim]\n")
            continue

        except EOFError:
            console.print("\n[dim]Goodbye! Safe travels. 🚌[/dim]\n")
            break

        except Exception as e:
            console.print(f"\n[error]Error: {str(e)}[/error]\n")
            continue


if __name__ == "__main__":
    main()
