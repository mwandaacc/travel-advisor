from src.agents.state import AgentState
from src.agents.budget import build_budget_table


def formatter(state: AgentState) -> dict:
    """
    Renders the final trip report to the CLI using Rich.
    Falls back to plain text if Rich is not installed.
    """
    prefs = state["preferences"]
    recommendations = state.get("recommendations", [])
    budget_obj = state.get("budget")
    days = prefs.days or 1

    try:
        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel
        from rich import box

        console = Console()

        console.print("\n")
        console.print(Panel(
            f"[bold blue]Travel Advisor — Trip Report[/bold blue]",
            expand=False,
        ))

        console.print(f"\n[bold]Destination:[/bold] {prefs.destination}")
        console.print(f"[bold]Travellers:[/bold] {prefs.travellers} person(s), {prefs.days} days")
        console.print(f"[bold]Style:[/bold] {prefs.style}  |  [bold]Food:[/bold] {prefs.food_preference}  |  [bold]Budget:[/bold] {prefs.budget_tier}")

        # Recommendations table
        console.print(f"\n[bold yellow]TOP RECOMMENDATIONS[/bold yellow]\n")
        rec_table = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
        rec_table.add_column("#", width=3)
        rec_table.add_column("Attraction", min_width=30)
        rec_table.add_column("Category", width=12)
        rec_table.add_column("Match", width=8)
        rec_table.add_column("Tip", min_width=20)

        for i, rec in enumerate(recommendations, 1):
            rec_table.add_row(
                str(i),
                f"[bold]{rec.name}[/bold]\n[dim]{rec.description}[/dim]",
                rec.category,
                f"{int(rec.match_score * 100)}%",
                rec.tips or "—",
            )
        console.print(rec_table)

                # Budget table
        currency_conversion = state.get("currency_conversion")
        if budget_obj:
            console.print(f"\n[bold yellow]BUDGET ESTIMATE[/bold yellow] "
                          f"([dim]{prefs.travellers} person(s), {days} days[/dim])\n")

            if currency_conversion:
                console.print(f"[dim]Exchange rate: 1 {currency_conversion.from_currency} = {currency_conversion.exchange_rate:.2f} PLN[/dim]\n")

            budget_table = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
            budget_table.add_column("Category", min_width=20)
            budget_table.add_column(f"{budget_obj.currency} per day", width=16, justify="right")
            budget_table.add_column("PLN per day", width=14, justify="right") if currency_conversion else None
            budget_table.add_column(f"{budget_obj.currency} total", width=16, justify="right")
            budget_table.add_column("PLN total", width=14, justify="right") if currency_conversion else None

            df = build_budget_table(budget_obj, days)
            for _, row in df.iterrows():
                is_total = row["Category"] == "TOTAL"
                style = "bold" if is_total else ""

                if currency_conversion:
                    rate = currency_conversion.exchange_rate
                    pln_per_day = f"[{style}]PLN {row['Per day'] * rate:.0f}[/{style}]" if style else f"PLN {row['Per day'] * rate:.0f}"
                    pln_total = f"[{style}]PLN {row['Total'] * rate:.0f}[/{style}]" if style else f"PLN {row['Total'] * rate:.0f}"
                    budget_table.add_row(
                        f"[{style}]{row['Category']}[/{style}]" if style else row["Category"],
                        f"{budget_obj.currency} {row['Per day']:.0f}",
                        pln_per_day,
                        f"[{style}]{budget_obj.currency} {row['Total']:.0f}[/{style}]" if style else f"{budget_obj.currency} {row['Total']:.0f}",
                        pln_total,
                    )
                else:
                    budget_table.add_row(
                        f"[{style}]{row['Category']}[/{style}]" if style else row["Category"],
                        f"{budget_obj.currency} {row['Per day']:.0f}",
                        f"[{style}]{budget_obj.currency} {row['Total']:.0f}[/{style}]" if style else f"{budget_obj.currency} {row['Total']:.0f}",
                    )
            console.print(budget_table)

    except ImportError:
        _plain_output(prefs, recommendations, budget_obj, days)

    return {}


def _plain_output(prefs, recommendations, budget_obj, days):
    """Plain text fallback when Rich is not installed."""
    print(f"\n{'='*55}")
    print(f"  TRAVEL ADVISOR — {prefs.destination} Report")
    print(f"{'='*55}")
    print(f"  {prefs.travellers} person(s)  |  {days} days  |  {prefs.budget_tier}")

    print(f"\nTOP RECOMMENDATIONS:")
    for i, rec in enumerate(recommendations, 1):
        print(f"  {i}. {rec.name} [{rec.category}] — match: {int(rec.match_score * 100)}%")
        print(f"     {rec.description}")
        if rec.tips:
            print(f"     Tip: {rec.tips}")

    if budget_obj:
        from src.agents.budget import build_budget_table
        df = build_budget_table(budget_obj, days)
        print(f"\nBUDGET ESTIMATE ({budget_obj.currency}):")
        print(df.to_string(index=False))

    print(f"\n{'='*55}\n")