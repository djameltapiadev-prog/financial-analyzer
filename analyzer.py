from pathlib import Path

import pandas as pd
import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from lib.categorizer import categorize_expenses
from lib.analyzer import analyze, generate_insights
from lib.report_generator import build_dashboard, build_executive_report


load_dotenv()
console = Console()
app = typer.Typer(help="AI-powered financial analyzer for small businesses.")


@app.command()
def run(
    csv_path: Path = typer.Argument(
        Path("data/transactions.csv"),
        help="Path to the CSV of transactions (cols: fecha, concepto, tipo, categoria, importe)",
    ),
    dashboard_path: Path = typer.Option(
        Path("output/dashboard.html"),
        "--dashboard",
        help="Output HTML dashboard path",
    ),
    report_path: Path = typer.Option(
        Path("output/informe_ejecutivo.html"),
        "--report",
        help="Output executive report path",
    ),
    skip_ai: bool = typer.Option(
        False,
        "--skip-ai",
        help="Skip the AI categorization and insights (use already-categorized CSV)",
    ),
):
    """Analyze a company's transactions and produce a dashboard + executive AI report."""

    if not csv_path.exists():
        console.print(f"[red]CSV not found:[/red] {csv_path}")
        raise typer.Exit(code=1)

    console.print(Panel.fit(
        f"[bold cyan]Financial Analyzer[/bold cyan]\nLoading transactions from {csv_path}",
        border_style="cyan",
    ))

    df = pd.read_csv(csv_path)
    console.print(f"[green]Cargadas {len(df)} transacciones[/green]")

    if not skip_ai:
        df = categorize_expenses(df)
        df.to_csv(csv_path.parent / "transactions_categorized.csv", index=False)
        console.print(f"[green]Categorias guardadas en {csv_path.parent}/transactions_categorized.csv[/green]")

    console.print("\n[bold]Calculando metricas financieras...[/bold]")
    summary = analyze(df)

    metrics_table = Table(title="Resumen ejecutivo", border_style="cyan")
    metrics_table.add_column("Metrica", style="bold")
    metrics_table.add_column("Valor", justify="right")
    metrics_table.add_row("Total ingresos", f"[green]{summary.total_ingresos:,.2f} EUR[/green]")
    metrics_table.add_row("Total gastos", f"[red]{summary.total_gastos:,.2f} EUR[/red]")
    beneficio_color = "green" if summary.beneficio_neto >= 0 else "red"
    metrics_table.add_row("Beneficio neto", f"[{beneficio_color}]{summary.beneficio_neto:,.2f} EUR[/{beneficio_color}]")
    metrics_table.add_row("Margen", f"{summary.margen_pct}%")
    metrics_table.add_row("Clientes", str(summary.n_clientes))
    metrics_table.add_row("Transacciones", str(summary.n_transacciones))
    console.print(metrics_table)

    console.print("\n[bold]Generando dashboard interactivo...[/bold]")
    dash_path = build_dashboard(summary, dashboard_path)
    console.print(f"[green]Dashboard:[/green] {dash_path}")

    if not skip_ai:
        console.print("\n[bold]Generando recomendaciones con IA...[/bold]")
        insights = generate_insights(summary)
        console.print("[green]Insights generados[/green]")
    else:
        insights = "(IA omitida con --skip-ai)"

    rep_path = build_executive_report(summary, insights, report_path)
    console.print(f"[green]Informe ejecutivo:[/green] {rep_path}")

    console.print(Panel.fit(
        f"[bold green]Listo[/bold green]\n"
        f"Dashboard: [cyan]{dash_path}[/cyan]\n"
        f"Informe ejecutivo: [cyan]{rep_path}[/cyan]",
        border_style="green",
    ))


if __name__ == "__main__":
    app()
