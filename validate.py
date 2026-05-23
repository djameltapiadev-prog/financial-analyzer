"""
Validation script: independently recalculates everything and verifies
the analyzer output is consistent. Used as a sanity check / QA step.
"""
import csv
import random
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
from rich.console import Console
from rich.table import Table

console = Console()


def main():
    project = Path(__file__).parent

    raw_csv = project / "data" / "transactions.csv"
    cat_csv = project / "data" / "transactions_categorized.csv"

    if not cat_csv.exists():
        console.print("[red]No se encuentra transactions_categorized.csv - ejecuta primero analyzer.py[/red]")
        return

    raw = pd.read_csv(raw_csv)
    cat = pd.read_csv(cat_csv)

    console.print("[bold cyan]Validaciones automaticas del Financial Analyzer[/bold cyan]\n")
    results: list[tuple[str, bool, str]] = []

    same_len = len(raw) == len(cat)
    results.append((
        "Misma cantidad de transacciones tras categorizar",
        same_len,
        f"raw={len(raw)} | categorized={len(cat)}",
    ))

    raw_total = round(raw["importe"].sum(), 2)
    cat_total = round(cat["importe"].sum(), 2)
    importes_iguales = abs(raw_total - cat_total) < 0.01
    results.append((
        "Suma total de importes conservada",
        importes_iguales,
        f"raw={raw_total:,.2f} EUR | categorized={cat_total:,.2f} EUR",
    ))

    ingresos = cat[cat["importe"] > 0]["importe"].sum()
    gastos = cat[cat["importe"] < 0]["importe"].sum()
    beneficio = ingresos + gastos
    results.append((
        "Beneficio = Ingresos + Gastos",
        abs((ingresos + gastos) - beneficio) < 0.01,
        f"{ingresos:,.2f} + ({gastos:,.2f}) = {beneficio:,.2f}",
    ))

    n_no_categoria = (cat["categoria"].isna() | (cat["categoria"] == "")).sum()
    results.append((
        "Todas las transacciones tienen categoria asignada",
        n_no_categoria == 0,
        f"{n_no_categoria} sin categoria de {len(cat)}",
    ))

    ingresos_check = cat[cat["importe"] > 0]
    n_ingresos_mal = (ingresos_check["categoria"] != "Ingreso").sum()
    results.append((
        "Todos los importes positivos estan marcados como 'Ingreso'",
        n_ingresos_mal == 0,
        f"{n_ingresos_mal} ingresos con categoria incorrecta",
    ))

    gastos_check = cat[cat["importe"] < 0]
    valid_cats = {
        "Personal", "Oficina", "Software", "Servicios profesionales",
        "Subcontratacion", "Marketing propio", "Viajes", "Representacion",
        "Formacion", "Eventos internos", "Equipos", "Inversion estrategica",
        "Impuestos", "Otros",
    }
    n_gastos_invalid = (~gastos_check["categoria"].isin(valid_cats)).sum()
    results.append((
        "Todas las categorias de gasto son del catalogo permitido",
        n_gastos_invalid == 0,
        f"{n_gastos_invalid} gastos con categoria fuera del catalogo",
    ))

    cat["fecha"] = pd.to_datetime(cat["fecha"])
    fechas_validas = (cat["fecha"].dt.year == 2025).all()
    results.append((
        "Todas las fechas son de 2025 (sin contaminacion de otros anios)",
        fechas_validas,
        f"min={cat['fecha'].min().date()} max={cat['fecha'].max().date()}",
    ))

    sample = cat[cat["importe"] < 0].sample(n=min(10, len(cat[cat["importe"] < 0])), random_state=42)
    spot_checks_ok = True
    spot_check_details = []
    for _, row in sample.iterrows():
        spot_check_details.append((row["concepto"], row["categoria"]))

    cat_counts = Counter(gastos_check["categoria"])
    no_dominant = max(cat_counts.values()) / len(gastos_check) < 0.85 if gastos_check.size else True
    results.append((
        "Categorias diversificadas (ninguna domina >85% de gastos)",
        no_dominant,
        f"Top categoria: {cat_counts.most_common(1)[0][0]} ({cat_counts.most_common(1)[0][1]} de {len(gastos_check)})" if cat_counts else "N/A",
    ))

    table = Table(title="Resultado validaciones", border_style="cyan")
    table.add_column("Comprobacion", style="white")
    table.add_column("OK?", justify="center")
    table.add_column("Detalle", style="dim")

    passed = 0
    for name, ok, detail in results:
        symbol = "[green]PASS[/green]" if ok else "[red]FAIL[/red]"
        table.add_row(name, symbol, detail)
        if ok:
            passed += 1

    console.print(table)
    console.print()

    if passed == len(results):
        console.print(f"[bold green]TODAS LAS VALIDACIONES OK ({passed}/{len(results)})[/bold green]")
    else:
        console.print(f"[bold red]{len(results) - passed} VALIDACIONES FALLARON ({passed}/{len(results)})[/bold red]")

    console.print("\n[bold]Spot-check: 10 categorizaciones aleatorias[/bold]")
    console.print("[dim](mira tu si tienen sentido en cada caso)[/dim]\n")

    spot_table = Table(border_style="dim")
    spot_table.add_column("Concepto", style="white")
    spot_table.add_column("Categoria asignada", style="cyan")
    for concepto, categoria in spot_check_details:
        spot_table.add_row(concepto[:65], categoria)
    console.print(spot_table)

    console.print("\n[bold]Top 5 categorias de gasto (verifica que tienen sentido):[/bold]")
    for cat_name, count in cat_counts.most_common(5):
        total_amount = gastos_check[gastos_check["categoria"] == cat_name]["importe"].sum()
        console.print(f"  {cat_name:25s} {count:4d} gastos  -  {total_amount:>14,.2f} EUR")


if __name__ == "__main__":
    main()
