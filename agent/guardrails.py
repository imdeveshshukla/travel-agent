"""
Guardrails — Human-in-the-loop approval for write operations.
"""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Confirm

from agent.tools import TOOLS_REQUIRING_APPROVAL

console = Console()


class Guardrails:
    """
    Manages approval flow for dangerous/write operations.
    Pauses execution and asks the user for confirmation before
    executing tools that modify data.
    """

    def requires_approval(self, tool_name: str) -> bool:
        """Check if a tool requires human approval."""
        return tool_name in TOOLS_REQUIRING_APPROVAL

    def request_approval(self, tool_name: str, arguments: dict) -> bool:
        """
        Display the pending action and ask the user for confirmation.

        Args:
            tool_name: The tool being called.
            arguments: The arguments for the tool.

        Returns:
            True if the user approves, False otherwise.
        """
        console.print()

        # Build action summary
        if tool_name == "create_booking":
            title = "🎫 CREATE BOOKING"
            details = self._format_create_booking(arguments)
        elif tool_name == "cancel_booking":
            title = "❌ CANCEL BOOKING"
            details = self._format_cancel_booking(arguments)
        else:
            title = f"⚠️  ACTION: {tool_name}"
            details = self._format_generic(arguments)

        # Display the approval panel
        panel = Panel(
            details,
            title=f"[bold yellow]{title}[/bold yellow]",
            subtitle="[dim]Requires your approval[/dim]",
            border_style="yellow",
            padding=(1, 2),
        )
        console.print(panel)

        # Ask for confirmation
        approved = Confirm.ask(
            "[bold yellow]  Do you approve this action?[/bold yellow]",
            default=False,
        )

        if approved:
            console.print("  [green]✓ Approved[/green]\n")
        else:
            console.print("  [red]✗ Rejected[/red]\n")

        return approved

    def _format_create_booking(self, args: dict) -> str:
        """Format create_booking action details."""
        lines = [
            f"[bold]Trip:[/bold]       {args.get('trip_id', 'N/A')}",
            f"[bold]Customer:[/bold]   {args.get('customer_id', 'N/A')}",
            f"[bold]Seats:[/bold]      {args.get('seats', 1)}",
        ]
        if args.get("special_requests"):
            lines.append(
                f"[bold]Requests:[/bold]   {args['special_requests']}"
            )
        return "\n".join(lines)

    def _format_cancel_booking(self, args: dict) -> str:
        """Format cancel_booking action details."""
        lines = [
            f"[bold]Booking:[/bold]    {args.get('booking_id', 'N/A')}",
        ]
        if args.get("reason"):
            lines.append(f"[bold]Reason:[/bold]     {args['reason']}")
        return "\n".join(lines)

    def _format_generic(self, args: dict) -> str:
        """Format generic action details."""
        lines = []
        for key, value in args.items():
            lines.append(f"[bold]{key}:[/bold]  {value}")
        return "\n".join(lines) if lines else "No arguments"
