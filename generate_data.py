import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

OUTPUT = Path(__file__).parent / "data" / "transactions.csv"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

START = date(2025, 1, 1)
END = date(2025, 12, 31)

CLIENTS = [
    ("BlueOcean Retail SL",        1800, 4500),
    ("Restaurante La Pampa SL",     400,  900),
    ("Inmobiliaria Costa SLU",     2500, 6000),
    ("Tech4U Soluciones SL",       1200, 3500),
    ("Clinica Dental Sonrisa",      300,  800),
    ("Boutique Marla",              500, 1500),
    ("AutoEscuela Acelera",         600, 1400),
    ("Hosteleria Brisa SL",         800, 2200),
    ("Constructora Norte SA",      3500, 9000),
    ("Tienda Online ModaYa",       1000, 2800),
]

SERVICE_TYPES = [
    "Gestion de campanas Google Ads",
    "Gestion de campanas Meta Ads",
    "Diseno grafico corporativo",
    "SEO mensual",
    "Gestion redes sociales",
    "Consultoria estrategia digital",
    "Desarrollo web",
    "Branding e identidad visual",
]

FIXED_EXPENSES = [
    ("Nomina - Maria Lopez (Account Manager)", 2400, "Personal"),
    ("Nomina - Jorge Ruiz (Disenador Senior)", 2200, "Personal"),
    ("Nomina - Sara Costa (Disenadora Junior)", 1500, "Personal"),
    ("Nomina - Pablo Mendez (Especialista SEO)", 2100, "Personal"),
    ("Nomina - Lucia Vega (Community Manager)", 1700, "Personal"),
    ("Cuotas Seguridad Social", 2950, "Personal"),
    ("Alquiler oficina Calle Aragon", 1450, "Oficina"),
    ("Suministros oficina (luz/agua/internet)", 280, "Oficina"),
    ("Adobe Creative Cloud (5 licencias)", 295, "Software"),
    ("Figma Organization", 75, "Software"),
    ("Notion Team", 48, "Software"),
    ("Slack Pro", 95, "Software"),
    ("Google Workspace (8 cuentas)", 96, "Software"),
    ("Asesoria fiscal y contable", 380, "Servicios profesionales"),
]

VARIABLE_EXPENSES = [
    ("Comida cliente {client}", 60, 180, "Representacion"),
    ("Viaje reunion {client}", 80, 400, "Viajes"),
    ("Hotel y dietas", 120, 350, "Viajes"),
    ("Material oficina (papel, toner, etc.)", 30, 150, "Oficina"),
    ("Subcontrata freelance disenador", 250, 900, "Subcontratacion"),
    ("Subcontrata freelance desarrollador", 400, 1500, "Subcontratacion"),
    ("Publicidad propia (Google Ads)", 200, 800, "Marketing propio"),
    ("Publicidad propia (LinkedIn)", 150, 500, "Marketing propio"),
    ("Curso formacion equipo", 200, 600, "Formacion"),
    ("Cena navidad equipo", 700, 1500, "Eventos internos"),
    ("Evento networking (asistencia)", 100, 350, "Marketing propio"),
    ("Compra ordenador portatil", 900, 1800, "Equipos"),
    ("Compra monitor", 200, 450, "Equipos"),
]

ONE_OFF_BIG = [
    ("Inversion rebranding agencia", 4500, "Inversion estrategica", date(2025, 5, 15)),
    ("Compra software CRM HubSpot anual", 3200, "Software", date(2025, 7, 1)),
    ("Auditoria SEO interna externa", 1800, "Servicios profesionales", date(2025, 9, 20)),
]


def main():
    rows = []

    for month in range(1, 13):
        for client_name, low, high in CLIENTS:
            if random.random() < 0.55:
                amount = round(random.uniform(low, high), 2)
                service = random.choice(SERVICE_TYPES)
                day = random.randint(5, 28)
                rows.append({
                    "fecha": date(2025, month, day).isoformat(),
                    "concepto": f"{service} - {client_name}",
                    "tipo": "Ingreso",
                    "categoria": "",
                    "importe": amount,
                })

    for month in range(1, 13):
        for desc, amount, category in FIXED_EXPENSES:
            actual_amount = round(amount * random.uniform(0.97, 1.03), 2)
            rows.append({
                "fecha": date(2025, month, random.randint(1, 5)).isoformat(),
                "concepto": desc,
                "tipo": "Gasto",
                "categoria": "",
                "importe": -actual_amount,
            })

    for _ in range(180):
        desc_template, low, high, category = random.choice(VARIABLE_EXPENSES)
        client = random.choice(CLIENTS)[0]
        desc = desc_template.format(client=client) if "{client}" in desc_template else desc_template
        amount = round(random.uniform(low, high), 2)
        random_day = START + timedelta(days=random.randint(0, (END - START).days))
        rows.append({
            "fecha": random_day.isoformat(),
            "concepto": desc,
            "tipo": "Gasto",
            "categoria": "",
            "importe": -amount,
        })

    for desc, amount, category, on_date in ONE_OFF_BIG:
        rows.append({
            "fecha": on_date.isoformat(),
            "concepto": desc,
            "tipo": "Gasto",
            "categoria": "",
            "importe": -amount,
        })

    rows.sort(key=lambda r: r["fecha"])

    with OUTPUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["fecha", "concepto", "tipo", "categoria", "importe"])
        writer.writeheader()
        writer.writerows(rows)

    ingresos = sum(r["importe"] for r in rows if r["importe"] > 0)
    gastos = sum(r["importe"] for r in rows if r["importe"] < 0)
    print(f"Generadas {len(rows)} transacciones en {OUTPUT}")
    print(f"  Ingresos: {ingresos:,.2f} EUR")
    print(f"  Gastos:   {gastos:,.2f} EUR")
    print(f"  Beneficio: {ingresos + gastos:,.2f} EUR")


if __name__ == "__main__":
    main()
