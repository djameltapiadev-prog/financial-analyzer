from dataclasses import asdict
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots
from .analyzer import FinancialSummary


CHART_BG = "#0D1117"
PAPER_BG = "#0D1117"
TEXT_COLOR = "#E6EDF3"
ACCENT = "#58A6FF"
GREEN = "#3FB950"
RED = "#F85149"
GREY = "#30363D"


def _layout(title: str) -> dict:
    return dict(
        title=dict(text=title, font=dict(color=TEXT_COLOR, size=18)),
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=CHART_BG,
        font=dict(color=TEXT_COLOR, family="Consolas, monospace"),
        xaxis=dict(gridcolor=GREY, color=TEXT_COLOR),
        yaxis=dict(gridcolor=GREY, color=TEXT_COLOR),
        margin=dict(l=60, r=40, t=60, b=60),
    )


def build_dashboard(summary: FinancialSummary, output_path: Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    months = [m["mes"] for m in summary.pyl_mensual]
    ingresos = [m["ingresos"] for m in summary.pyl_mensual]
    gastos = [abs(m["gastos"]) for m in summary.pyl_mensual]
    beneficio = [m["beneficio"] for m in summary.pyl_mensual]

    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            "P&L mensual (ingresos vs gastos)",
            "Beneficio neto mensual",
            "Gastos por categoria",
            "Top 5 clientes (ingresos)",
        ),
        specs=[
            [{"type": "xy"}, {"type": "xy"}],
            [{"type": "domain"}, {"type": "xy"}],
        ],
        vertical_spacing=0.15,
        horizontal_spacing=0.12,
    )

    fig.add_trace(
        go.Bar(name="Ingresos", x=months, y=ingresos, marker_color=GREEN),
        row=1, col=1,
    )
    fig.add_trace(
        go.Bar(name="Gastos", x=months, y=gastos, marker_color=RED),
        row=1, col=1,
    )

    colors_ben = [GREEN if b >= 0 else RED for b in beneficio]
    fig.add_trace(
        go.Bar(name="Beneficio", x=months, y=beneficio, marker_color=colors_ben, showlegend=False),
        row=1, col=2,
    )

    cat_names = list(summary.gastos_por_categoria.keys())
    cat_values = list(summary.gastos_por_categoria.values())
    fig.add_trace(
        go.Pie(
            labels=cat_names,
            values=cat_values,
            hole=0.4,
            marker=dict(colors=[
                "#58A6FF", "#F85149", "#3FB950", "#D29922", "#A371F7",
                "#FF7B72", "#79C0FF", "#FFA657", "#7EE787", "#BC8CFF",
                "#FF9492", "#56D364", "#FFBA42", "#8DDB8C",
            ][:len(cat_names)]),
            textinfo="percent",
            insidetextfont=dict(color="white", size=11),
            showlegend=True,
        ),
        row=2, col=1,
    )

    top_clients = summary.top_5_clientes_ingresos
    fig.add_trace(
        go.Bar(
            x=[c["ingreso_total"] for c in top_clients],
            y=[c["cliente"] for c in top_clients],
            orientation="h",
            marker_color=ACCENT,
            showlegend=False,
        ),
        row=2, col=2,
    )

    fig.update_layout(
        title=dict(
            text=f"<b>Dashboard financiero AcmeMarketing SL</b>  -  Beneficio neto: {summary.beneficio_neto:,.2f} EUR  -  Margen: {summary.margen_pct}%",
            font=dict(color=TEXT_COLOR, size=20),
            x=0.5, xanchor="center",
        ),
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=CHART_BG,
        font=dict(color=TEXT_COLOR, family="Consolas, monospace"),
        height=900,
        barmode="group",
        showlegend=True,
        legend=dict(bgcolor=CHART_BG, bordercolor=GREY, borderwidth=1),
    )
    fig.update_xaxes(gridcolor=GREY, color=TEXT_COLOR)
    fig.update_yaxes(gridcolor=GREY, color=TEXT_COLOR)

    fig.write_html(str(output_path), include_plotlyjs="cdn")
    return output_path


def build_executive_report(
    summary: FinancialSummary,
    ai_insights: str,
    output_path: Path,
) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    insights_html = ai_insights.replace("\n", "<br>")
    for level, tag in [("####", "h4"), ("###", "h3"), ("##", "h2"), ("#", "h1")]:
        lines = []
        for line in insights_html.split("<br>"):
            stripped = line.strip()
            if stripped.startswith(f"{level} "):
                content = stripped[len(level) + 1:]
                lines.append(f"<{tag}>{content}</{tag}>")
            else:
                lines.append(line)
        insights_html = "<br>".join(lines)
    insights_html = insights_html.replace("**", "")

    summary_rows = "".join(
        f"<tr><td>{label}</td><td class='value'>{value}</td></tr>"
        for label, value in [
            ("Total ingresos", f"{summary.total_ingresos:,.2f} EUR"),
            ("Total gastos", f"{summary.total_gastos:,.2f} EUR"),
            ("Beneficio neto", f"<b style='color:{'#3FB950' if summary.beneficio_neto >= 0 else '#F85149'}'>{summary.beneficio_neto:,.2f} EUR</b>"),
            ("Margen", f"{summary.margen_pct}%"),
            ("Ingreso medio mensual", f"{summary.ingreso_medio_mensual:,.2f} EUR"),
            ("Gasto medio mensual", f"{summary.gasto_medio_mensual:,.2f} EUR"),
            ("Numero de clientes", f"{summary.n_clientes}"),
            ("Numero de transacciones", f"{summary.n_transacciones}"),
        ]
    )

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Informe ejecutivo financiero - AcmeMarketing SL</title>
<style>
  body {{ font-family: -apple-system, 'Segoe UI', sans-serif; background: #0D1117; color: #E6EDF3; max-width: 950px; margin: 30px auto; padding: 30px; line-height: 1.6; }}
  h1 {{ color: #58A6FF; border-bottom: 2px solid #30363D; padding-bottom: 10px; }}
  h2 {{ color: #58A6FF; margin-top: 2em; }}
  h3 {{ color: #79C0FF; }}
  h4 {{ color: #FFA657; }}
  table.summary {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
  table.summary td {{ padding: 10px 14px; border-bottom: 1px solid #30363D; }}
  table.summary td.value {{ text-align: right; font-family: Consolas, monospace; color: #79C0FF; }}
  .ai-block {{ background: #161B22; border-left: 4px solid #58A6FF; padding: 25px 30px; margin: 25px 0; border-radius: 6px; }}
  hr {{ border: none; border-top: 1px solid #30363D; margin: 30px 0; }}
  .footer {{ margin-top: 40px; color: #8B949E; font-size: 12px; text-align: center; }}
</style>
</head>
<body>

<h1>Informe ejecutivo financiero<br><span style="color: #8B949E; font-size: 0.6em;">AcmeMarketing SL - Cierre 2025</span></h1>

<h2>Resumen de cifras</h2>
<table class="summary">{summary_rows}</table>

<hr>

<h2>Diagnostico y recomendaciones (analisis IA)</h2>
<div class="ai-block">
{insights_html}
</div>

<hr>

<div class="footer">
Generado automaticamente por Financial Analyzer - MMK Studios<br>
Powered by Google Gemini AI + Python
</div>

</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")
    return output_path
