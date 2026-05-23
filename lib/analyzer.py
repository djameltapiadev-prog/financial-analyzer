import json
import os
from dataclasses import dataclass, asdict

import pandas as pd
from google import genai
from google.genai import types


@dataclass
class FinancialSummary:
    total_ingresos: float
    total_gastos: float
    beneficio_neto: float
    margen_pct: float
    ingreso_medio_mensual: float
    gasto_medio_mensual: float

    n_transacciones: int
    n_clientes: int

    gastos_por_categoria: dict
    ingresos_por_cliente: dict
    pyl_mensual: list

    top_5_gastos: list
    top_5_clientes_ingresos: list


def analyze(df: pd.DataFrame) -> FinancialSummary:
    df = df.copy()
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["mes"] = df["fecha"].dt.to_period("M").astype(str)

    ingresos_df = df[df["importe"] > 0]
    gastos_df = df[df["importe"] < 0]

    total_ingresos = float(ingresos_df["importe"].sum())
    total_gastos = float(gastos_df["importe"].sum())
    beneficio = total_ingresos + total_gastos
    margen = (beneficio / total_ingresos * 100) if total_ingresos else 0

    gastos_por_cat = (
        gastos_df.groupby("categoria")["importe"].sum()
        .abs().sort_values(ascending=False)
    )

    ingresos_df = ingresos_df.copy()
    ingresos_df["cliente"] = ingresos_df["concepto"].apply(
        lambda c: c.split(" - ")[-1] if " - " in c else c
    )
    ingresos_por_cliente = (
        ingresos_df.groupby("cliente")["importe"].sum()
        .sort_values(ascending=False)
    )

    pyl_mensual = []
    for mes, group in df.groupby("mes"):
        ing = float(group[group["importe"] > 0]["importe"].sum())
        gas = float(group[group["importe"] < 0]["importe"].sum())
        pyl_mensual.append({
            "mes": mes,
            "ingresos": ing,
            "gastos": gas,
            "beneficio": ing + gas,
        })

    top_gastos = (
        gastos_df.nsmallest(5, "importe")[["fecha", "concepto", "categoria", "importe"]]
    )
    top_gastos_list = top_gastos.assign(
        fecha=top_gastos["fecha"].dt.date.astype(str)
    ).to_dict(orient="records")

    top_clientes = ingresos_por_cliente.head(5).reset_index()
    top_clientes_list = [
        {"cliente": row["cliente"], "ingreso_total": float(row["importe"])}
        for _, row in top_clientes.iterrows()
    ]

    n_months = max(1, df["mes"].nunique())

    return FinancialSummary(
        total_ingresos=round(total_ingresos, 2),
        total_gastos=round(total_gastos, 2),
        beneficio_neto=round(beneficio, 2),
        margen_pct=round(margen, 2),
        ingreso_medio_mensual=round(total_ingresos / n_months, 2),
        gasto_medio_mensual=round(total_gastos / n_months, 2),
        n_transacciones=len(df),
        n_clientes=int(ingresos_df["cliente"].nunique()),
        gastos_por_categoria={k: round(float(v), 2) for k, v in gastos_por_cat.items()},
        ingresos_por_cliente={k: round(float(v), 2) for k, v in ingresos_por_cliente.items()},
        pyl_mensual=pyl_mensual,
        top_5_gastos=top_gastos_list,
        top_5_clientes_ingresos=top_clientes_list,
    )


INSIGHTS_PROMPT = """You are a senior business consultant for a small Spanish marketing agency.

Analyze the JSON financial summary below and write a CONCISE advisory report in Spanish. The CEO has 5 minutes - every word must add value. Use BULLETS, not paragraphs. Use concrete numbers from the data.

Required structure (use exactly these Markdown headers, no others):

## 1. Diagnostico
- 3-4 bullets max: estado, ratios criticos, biggest red flags. NO paragraphs.

## 2. Top 5 areas de recorte
1-5 numbered items. Each: "**Categoria/concepto** - importe actual: X EUR. Recortar Y%. Ahorro: Z EUR. Razon: 1 frase."

## 3. Top 3 oportunidades de crecimiento
1-3 numbered items. Each: "**Cliente/servicio** - razon en 1 frase. Accion concreta."

## 4. Sectores que valen / no valen
Two short bulleted lists: VALEN (3 items) y NO VALEN (3 items). 1 linea por item.

## 5. Acciones inmediatas (esta semana)
5 bullets max. Cada uno: 1 verbo + 1 accion concreta + impacto esperado.

Reglas estrictas:
- Maximo 700 palabras en total
- Sin parrafos de mas de 2 lineas
- Cada afirmacion debe llevar un numero del JSON adjunto
- En Espanol (es-ES)
- Sin disclaimers ni introducciones (empezar directamente con "## 1. Diagnostico")

Financial summary:
"""


def generate_insights(summary: FinancialSummary) -> str:
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        return _rule_based_insights(summary, reason="No GOOGLE_API_KEY configured")

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    client = genai.Client(api_key=api_key)
    payload = json.dumps(asdict(summary), ensure_ascii=False, indent=2)

    try:
        response = client.models.generate_content(
            model=model,
            contents=[INSIGHTS_PROMPT, payload],
            config=types.GenerateContentConfig(
                temperature=0.3,
                max_output_tokens=65536,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        text = response.text.strip() if response.text else ""
        finish_reason = response.candidates[0].finish_reason if response.candidates else None
        print(f"  [info] respuesta IA: {len(text)} chars, finish_reason={finish_reason}")

        if not text or len(text) < 500:
            print(f"  [aviso] respuesta sospechosamente corta, usando fallback de reglas")
            return _rule_based_insights(summary, reason="AI returned truncated response")
        return text
    except Exception as exc:
        print(f"  [aviso] IA fallo ({type(exc).__name__}), generando insights por reglas")
        return _rule_based_insights(summary, reason=str(exc)[:200])


def _rule_based_insights(summary: FinancialSummary, reason: str = "") -> str:
    perdida = summary.beneficio_neto < 0
    top_cat = list(summary.gastos_por_categoria.items())[:5]
    top_clientes = summary.top_5_clientes_ingresos[:3]
    cliente_low = [
        c for c in summary.ingresos_por_cliente.items()
        if c[1] < summary.ingreso_medio_mensual * 0.5
    ]

    lines = [
        "## Diagnostico",
        "",
    ]

    if perdida:
        lines.append(
            f"La empresa cierra con **perdida neta de {summary.beneficio_neto:,.2f} EUR** "
            f"(margen {summary.margen_pct}%). Los gastos superan los ingresos por un factor de "
            f"{abs(summary.total_gastos)/summary.total_ingresos:.2f}x. **Situacion critica** - "
            f"sin acciones inmediatas la empresa no es viable a 12 meses."
        )
    else:
        lines.append(
            f"La empresa cierra con beneficio de {summary.beneficio_neto:,.2f} EUR "
            f"(margen {summary.margen_pct}%). El estado es {'saludable' if summary.margen_pct > 15 else 'mejorable'}."
        )

    lines.extend([
        "",
        f"- Ingresos totales: {summary.total_ingresos:,.2f} EUR ({summary.ingreso_medio_mensual:,.2f} EUR/mes)",
        f"- Gastos totales: {summary.total_gastos:,.2f} EUR ({summary.gasto_medio_mensual:,.2f} EUR/mes)",
        f"- Clientes activos: {summary.n_clientes}",
        "",
        "## Top 5 areas de recorte",
        "",
    ])

    for i, (cat, amount) in enumerate(top_cat, 1):
        pct = amount / abs(summary.total_gastos) * 100
        lines.append(
            f"{i}. **{cat}** - {amount:,.2f} EUR ({pct:.1f}% del gasto total). "
            f"Recortar un 15% aqui ahorraria {amount * 0.15:,.2f} EUR."
        )

    lines.extend([
        "",
        "## Top 3 clientes a amplificar",
        "",
    ])
    for i, c in enumerate(top_clientes, 1):
        lines.append(f"{i}. **{c['cliente']}** - {c['ingreso_total']:,.2f} EUR de facturacion. Considerar upselling o aumento de tarifas.")

    lines.extend([
        "",
        "## Clientes de bajo retorno",
        "",
    ])
    if cliente_low:
        for cliente, importe in cliente_low[:5]:
            lines.append(f"- {cliente}: {importe:,.2f} EUR/anuales. Evaluar si compensa el tiempo dedicado.")
    else:
        lines.append("- Todos los clientes generan ingresos por encima del 50% de la media. Cartera equilibrada.")

    lines.extend([
        "",
        "## Acciones inmediatas esta semana",
        "",
        "1. Auditar las nominas: revisar si el coste de personal es proporcional a los ingresos generados.",
        "2. Renegociar el alquiler y los suministros: estos costes son fijos y rebajables.",
        f"3. {'Subir tarifas un 10-15% a los clientes top.' if perdida else 'Mantener la estrategia actual y monitorizar mensualmente.'}",
        "4. Cancelar suscripciones de software no utilizadas: revisar cada licencia y eliminar las que no se usan al menos semanalmente.",
        "5. Establecer un objetivo mensual de margen minimo del 15%.",
        "",
        "---",
        "",
        f"*Insights generados con fallback de reglas (IA no disponible: {reason}).*",
    ])

    return "\n".join(lines)
