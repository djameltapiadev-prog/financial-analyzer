import json
import os
import re
import time
from typing import Optional

import pandas as pd
from google import genai
from google.genai import types


CATEGORIES = [
    "Personal",
    "Oficina",
    "Software",
    "Servicios profesionales",
    "Subcontratacion",
    "Marketing propio",
    "Viajes",
    "Representacion",
    "Formacion",
    "Eventos internos",
    "Equipos",
    "Inversion estrategica",
    "Impuestos",
    "Otros",
]


KEYWORD_RULES: list[tuple[str, str]] = [
    (r"\bnomina\b|\bsalario\b|\bsueldo\b|seguridad social|paga extra", "Personal"),
    (r"alquiler|suministros oficina|luz/agua|internet|material oficina|suministros\b", "Oficina"),
    (r"adobe|figma|notion|slack|google workspace|microsoft 365|office\b|hubspot|salesforce|trello|airtable|crm\b|saas|licencia software|plan anual.*software", "Software"),
    (r"asesoria|abogad|gestor|notari|consultoria.*externa|auditor", "Servicios profesionales"),
    (r"subcontrat|freelance|colaborador externo|externalizacion", "Subcontratacion"),
    (r"publicidad|google ads|meta ads|linkedin ads|tiktok ads|marketing propio|seo propio|evento networking|asistencia evento", "Marketing propio"),
    (r"\bviaje\b|\bvuelo\b|hotel|dieta|kilometraje|taxi|uber|cabify|tren|renfe|ave\b", "Viajes"),
    (r"comida cliente|cena cliente|representacion|invitacion cliente|restaurante.*cliente", "Representacion"),
    (r"curso|formacion|capacitacion|certificacion|bootcamp|workshop.*equipo", "Formacion"),
    (r"cena navidad|cena empresa|teambuilding|evento interno|fiesta empresa", "Eventos internos"),
    (r"ordenador|portatil|laptop|monitor|teclado|raton|tablet|movil corporativo|impresora|equipo informatico|hardware", "Equipos"),
    (r"inversion|rebranding|reestructur|expansion|adquisicion", "Inversion estrategica"),
    (r"impuesto|iva\b|irpf|tributo|hacienda|sociedades", "Impuestos"),
]


def _categorize_by_rule(concepto: str) -> Optional[str]:
    text = concepto.lower()
    for pattern, category in KEYWORD_RULES:
        if re.search(pattern, text):
            return category
    return None


AI_FALLBACK_PROMPT = f"""You are categorizing expense transactions for a Spanish marketing agency.

For each transaction below, return EXACTLY ONE category from this list:
{json.dumps(CATEGORIES, ensure_ascii=False)}

Return a JSON array of strings, same length, same order. No commentary, no markdown.
"""


def categorize_expenses(df: pd.DataFrame, batch_size: int = 50) -> pd.DataFrame:
    df = df.copy()
    df["categoria"] = df["categoria"].astype("object")

    expenses_mask = df["importe"] < 0
    expenses = df[expenses_mask & (df["categoria"].isna() | (df["categoria"] == ""))]

    if expenses.empty:
        df.loc[df["importe"] > 0, "categoria"] = "Ingreso"
        return df

    print(f"Categorizando {len(expenses)} gastos por reglas (rapido, sin IA)...")

    rule_categories: list[Optional[str]] = []
    for _, row in expenses.iterrows():
        rule_categories.append(_categorize_by_rule(row["concepto"]))

    n_matched = sum(1 for c in rule_categories if c is not None)
    n_unmatched = len(rule_categories) - n_matched
    print(f"  Reglas resolvieron {n_matched}/{len(rule_categories)} ({n_matched*100/len(rule_categories):.0f}%)")

    if n_unmatched > 0:
        print(f"  Quedan {n_unmatched} sin categorizar, fallback con IA...")
        unmatched_idx = [i for i, c in enumerate(rule_categories) if c is None]
        unmatched_rows = expenses.iloc[unmatched_idx]

        ai_categories = _ai_fallback(unmatched_rows, batch_size)

        for slot, cat in zip(unmatched_idx, ai_categories):
            rule_categories[slot] = cat

    df.loc[expenses.index, "categoria"] = rule_categories
    df.loc[df["importe"] > 0, "categoria"] = "Ingreso"
    return df


def _ai_fallback(rows: pd.DataFrame, batch_size: int) -> list[str]:
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("  [aviso] sin API key, marcando como 'Otros'")
        return ["Otros"] * len(rows)

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
    client = genai.Client(api_key=api_key)

    out: list[str] = []
    for start in range(0, len(rows), batch_size):
        batch = rows.iloc[start:start + batch_size]
        payload = [{"concepto": r["concepto"], "importe": float(r["importe"])} for _, r in batch.iterrows()]

        try:
            resp = client.models.generate_content(
                model=model,
                contents=[AI_FALLBACK_PROMPT, json.dumps(payload, ensure_ascii=False)],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.0,
                    max_output_tokens=4096,
                ),
            )
            cats = json.loads(resp.text)
            if len(cats) < len(batch):
                cats += ["Otros"] * (len(batch) - len(cats))
            elif len(cats) > len(batch):
                cats = cats[:len(batch)]
            out.extend(cats)
        except Exception as e:
            print(f"  [error] IA fallo, marcando como 'Otros': {type(e).__name__}")
            out.extend(["Otros"] * len(batch))

        if start + batch_size < len(rows):
            time.sleep(3)

    return out
