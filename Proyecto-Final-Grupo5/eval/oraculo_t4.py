"""Oráculo independiente del dictamen de T4 (pista C).

No es el motor de reglas: reimplementa en Python el contrato de PLAN.md para fijar los
resultados esperados de R1-R12 y compararlos con lo que devuelva n8n.

  python3 eval/oraculo_t4.py                 # tabla de R1-R12
  python3 eval/oraculo_t4.py --json          # mismos casos en JSON, para pruebas
  python3 eval/oraculo_t4.py --demo 2026-12-02   # qué mostraría la demo con el reloj del sistema
"""
import calendar
import json
from datetime import date, timedelta

PEDIDOS = {
    "JS-101": {"orderId": "JS-101", "channel": "online", "deliveredOn": "2026-11-13", "warrantyMonths": 12, "requiresSerial": False},
    "JS-102": {"orderId": "JS-102", "channel": "online", "deliveredOn": "2026-11-12", "warrantyMonths": 12, "requiresSerial": True},
    "JS-103": {"orderId": "JS-103", "channel": "tienda", "deliveredOn": "2026-11-14", "warrantyMonths": 6, "requiresSerial": False},
    "JS-104": {"orderId": "JS-104", "channel": "online", "deliveredOn": "2026-11-17", "warrantyMonths": 12, "requiresSerial": False},
    # Sintéticos solo para pruebas unitarias (no están en la base)
    "JS-900": {"orderId": "JS-900", "channel": "online", "deliveredOn": "2025-12-20", "warrantyMonths": 12, "requiresSerial": False},
    "JS-901": {"orderId": "JS-901", "channel": "online", "deliveredOn": "2026-08-31", "warrantyMonths": 6, "requiresSerial": False},
}
POLITICAS = [
    {"policyId": "RETRACTO_CO", "version": 1, "category": "retracto", "effectiveFrom": "2026-01-01",
     "rule": {"mode": "deadline", "channel": "online", "startField": "deliveredOn", "window": {"value": 5, "unit": "business_days"}, "source": "Ley 1480 de 2011, artículo 47"}},
    {"policyId": "CAMBIO_JALECO", "version": 1, "category": "cambio_talla", "effectiveFrom": "2026-01-01",
     "rule": {"mode": "deadline", "startField": "deliveredOn", "window": {"value": 30, "unit": "calendar_days"}, "source": "Política comercial ficticia de Jaleco"}},
    {"policyId": "GARANTIA_JALECO", "version": 1, "category": "defecto", "effectiveFrom": "2026-01-01",
     "rule": {"mode": "order_warranty", "startField": "deliveredOn", "warrantyField": "warrantyMonths", "serialField": "requiresSerial", "source": "Ley 1480 de 2011, artículos 7 a 11"}},
    {"policyId": "INCOMPLETO_JALECO", "version": 1, "category": "pedido_incompleto", "effectiveFrom": "2026-01-01",
     "rule": {"mode": "human_review", "source": "Política comercial ficticia de Jaleco"}},
]
FESTIVOS = {"2026-11-02", "2026-11-16", "2026-12-08", "2026-12-25"}
# Calendario verificado (PLAN.md, T4). Si el conteo en días hábiles pasa por una fecha fuera
# de este rango, no se sabe si es festivo: el dictamen va a revisión humana (CA-04).
COBERTURA = (date(2026, 11, 1), date(2026, 12, 31))

D = date.fromisoformat
iso = lambda d: d.isoformat() if d else None


class SinCobertura(Exception):
    """El conteo en días hábiles necesitó una fecha fuera del calendario verificado."""


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def nth_business_day(start, n, holidays, cobertura=COBERTURA):
    d, count, applied = start, 0, []
    while count < n:
        d += timedelta(days=1)
        if cobertura and not cobertura[0] <= d <= cobertura[1]:
            raise SinCobertura(d.isoformat())
        if d.weekday() >= 5:
            continue
        if d.isoformat() in holidays:
            applied.append(d.isoformat())
            continue
        count += 1
    return d, applied


def evaluar(category, order, assessed_on, policies=POLITICAS, holidays=FESTIVOS, cobertura=COBERTURA):
    out = {"decision": None, "reasonCode": None, "category": category, "orderId": order["orderId"],
           "policyId": None, "policyVersion": None, "policySource": None,
           "referenceDate": None, "assessedOn": assessed_on, "clock": "fixed",
           "term": None, "deadline": None, "holidaysApplied": [], "missingEvidence": []}

    def fin(decision, reason):
        out["decision"], out["reasonCode"] = decision, reason
        if decision == "revision_humana":
            out["term"], out["deadline"], out["holidaysApplied"] = None, None, []
        return out

    # 1. Política vigente en la fecha de entrega
    cands = sorted((p for p in policies if p["category"] == category and p["effectiveFrom"] <= order["deliveredOn"]),
                   key=lambda p: p["effectiveFrom"], reverse=True)
    if not cands:
        return fin("revision_humana", "sin_politica_vigente")
    p = cands[0]
    rule = p["rule"]
    out.update(policyId=p["policyId"], policyVersion=p["version"], policySource=rule.get("source"))

    # 2. Datos que exige la regla
    mode = rule.get("mode")
    if mode not in ("deadline", "order_warranty", "human_review"):
        return fin("revision_humana", "datos_incompletos")
    try:
        ref = D(order[rule.get("startField") or "deliveredOn"])
    except (KeyError, TypeError, ValueError):
        return fin("revision_humana", "datos_incompletos")
    out["referenceDate"] = ref.isoformat()
    if mode == "deadline":
        w = rule.get("window") or {}
        if not isinstance(w.get("value"), int) or isinstance(w.get("value"), bool) or w["value"] <= 0 \
                or w.get("unit") not in ("business_days", "calendar_days"):
            return fin("revision_humana", "datos_incompletos")
    if mode == "order_warranty":
        months = order.get(rule.get("warrantyField"))
        if not isinstance(months, int) or isinstance(months, bool) or months <= 0:
            return fin("revision_humana", "datos_incompletos")

    # 3. Fecha de evaluación coherente
    a = D(assessed_on)
    if a < ref:
        return fin("revision_humana", "fecha_inconsistente")
    # 4. Política de revisión humana
    if mode == "human_review":
        return fin("revision_humana", "politica_revision_humana")
    # 5. Canal
    if mode == "deadline" and rule.get("channel") and rule["channel"] != order.get("channel"):
        return fin("revision_humana", "canal_no_aplica")

    # Plazo
    if mode == "deadline":
        out["term"] = {"value": w["value"], "unit": w["unit"]}
        if w["unit"] == "business_days":
            try:
                dl, applied = nth_business_day(ref, w["value"], holidays, cobertura)
            except SinCobertura:
                return fin("revision_humana", "datos_incompletos")
            out["holidaysApplied"] = applied
        else:
            dl = ref + timedelta(days=w["value"])
    else:
        out["term"] = {"value": months, "unit": "months"}
        dl = add_months(ref, months)
    out["deadline"] = dl.isoformat()

    # 6-8
    if a > dl:
        return fin("fuera_de_plazo_preliminar", "plazo_vencido")
    if mode == "order_warranty" and order.get(rule.get("serialField")) is True:
        out["missingEvidence"] = ["serial"]
        return fin("evidencia_pendiente", "soporte_faltante")
    return fin("elegible_preliminar", "dentro_de_plazo")


CASOS = [
    ("R1", "Retracto el último día, con festivo", "retracto", "JS-101", "2026-11-23"),
    ("R2", "Retracto un día tarde", "retracto", "JS-101", "2026-11-24"),
    ("R3", "Retracto con fin de semana, sin festivo", "retracto", "JS-104", "2026-11-24"),
    ("R4", "Retracto de compra en tienda", "retracto", "JS-103", "2026-11-18"),
    ("R5", "Cambio de talla vencido (política de la tienda)", "cambio_talla", "JS-103", "2026-12-15"),
    ("R6", "Mismo pedido y fecha, como defecto (garantía)", "defecto", "JS-103", "2026-12-15"),
    ("R7", "Defecto con serial requerido", "defecto", "JS-102", "2026-11-28"),
    ("R8", "Pedido incompleto", "pedido_incompleto", "JS-104", "2026-11-28"),
    ("R9", "Fecha de evaluación anterior a la entrega", "retracto", "JS-104", "2026-11-16"),
    ("R10", "Sin política vigente en la fecha de entrega (sintético)", "retracto", "JS-900", "2025-12-22"),
    ("R11", "Garantía que vence a fin de mes (sintético)", "defecto", "JS-901", "2027-02-28"),
    ("R12", "Cambio de talla el último día (domingo)", "cambio_talla", "JS-101", "2026-12-13"),
]

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Resultados esperados del dictamen de T4.")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", metavar="AAAA-MM-DD", help="Evalúa los pedidos del seed en esa fecha.")
    args = ap.parse_args()
    if args.demo:
        for cat, oid in [("retracto", "JS-101"), ("retracto", "JS-102"), ("retracto", "JS-103"), ("retracto", "JS-104"),
                         ("cambio_talla", "JS-101"), ("cambio_talla", "JS-103"), ("defecto", "JS-102"),
                         ("defecto", "JS-103"), ("pedido_incompleto", "JS-104")]:
            r = evaluar(cat, PEDIDOS[oid], args.demo)
            print(f"{cat:17} {oid} -> {r['decision']:26} {r['reasonCode']:24} deadline={r['deadline']} festivos={r['holidaysApplied']}")
    else:
        filas = [{"id": cid, "caso": desc, "input": {"category": cat, "orderId": oid, "assessedOn": a},
                  "expected": evaluar(cat, PEDIDOS[oid], a)} for cid, desc, cat, oid, a in CASOS]
        if args.json:
            print(json.dumps(filas, ensure_ascii=False, indent=2))
        else:
            for f in filas:
                r, e = f["expected"], f["input"]
                print(f"{f['id']:4} {e['category']:17} {e['orderId']} @{e['assessedOn']} -> {r['decision']:26} "
                      f"{r['reasonCode']:24} deadline={r['deadline']} festivos={r['holidaysApplied']} faltan={r['missingEvidence']}")
