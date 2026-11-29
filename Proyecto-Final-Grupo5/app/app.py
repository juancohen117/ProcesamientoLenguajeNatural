import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import requests
import streamlit as st
from dotenv import load_dotenv
from fpdf import FPDF


load_dotenv(Path(__file__).with_name(".env"))
N8N_BASE_URL = os.getenv("N8N_BASE_URL", "http://n8n:5678").rstrip("/")
N8N_WEBHOOK_KEY = os.getenv("N8N_WEBHOOK_KEY", "")

CATEGORIES = {
    "cambio_talla": "Cambio por talla",
    "defecto": "Producto defectuoso",
    "pedido_incompleto": "Pedido incompleto",
    "retracto": "Retracto",
    "sin_clasificar": "Motivo por confirmar",
}
DECISIONS = {
    "elegible_preliminar": "Elegible preliminarmente",
    "fuera_de_plazo_preliminar": "Fuera de plazo, sujeto a revisión",
    "evidencia_pendiente": "Evidencia pendiente",
    "revision_humana": "Revisión humana",
}
# Colombia no tiene horario de verano: America/Bogota es UTC-5 todo el año.
BOGOTA = timezone(timedelta(hours=-5))


def post_to_n8n(path, body, success_codes):
    headers = {"X-Jaleco-Key": N8N_WEBHOOK_KEY} if N8N_WEBHOOK_KEY else {}
    try:
        response = requests.post(
            f"{N8N_BASE_URL}/webhook/{path}",
            json=body,
            headers=headers,
            timeout=(5, 90),
            allow_redirects=False,
        )
    except requests.RequestException:
        return False, "No se pudo conectar con el agente. Intenta de nuevo.", None

    try:
        raw = response.json()
    except ValueError:
        raw = response.text

    output = raw.get("output") if isinstance(raw, dict) else None
    if response.status_code not in success_codes:
        error = output if isinstance(output, str) and output else None
        return False, error or f"El agente devolvió HTTP {response.status_code}.", raw

    if not isinstance(output, str) or not output.strip():
        return False, "La respuesta del agente tiene un formato inesperado.", raw
    return True, output, raw


def has_text_fields(record, fields):
    return isinstance(record, dict) and all(
        isinstance(record.get(field), str) and record[field].strip() for field in fields
    )


def show_assessment(assessment):
    if not isinstance(assessment, dict) or assessment.get("decision") not in DECISIONS:
        return
    st.caption("Dictamen preliminar")
    st.write(DECISIONS[assessment["decision"]])
    if assessment.get("policyId") and assessment.get("policyVersion") is not None:
        st.text(f"Regla · {assessment['policyId']} v{assessment['policyVersion']}")
    if assessment.get("policySource"):
        st.text(assessment["policySource"])
    for field, label in (
        ("referenceDate", "Fecha de referencia"),
        ("assessedOn", "Fecha de evaluación"),
        ("deadline", "Fecha límite"),
    ):
        if assessment.get(field):
            st.text(f"{label} · {assessment[field]}")
    if holidays := assessment.get("holidaysApplied"):
        st.text(f"Festivos aplicados · {', '.join(holidays)}")
    if "serial" in (assessment.get("missingEvidence") or []):
        st.text("Soporte pendiente · Número de serie")


def show_message(message):
    with st.chat_message(message["role"]):
        if message.get("error"):
            st.error(message["text"])
        else:
            st.write(message["text"])
        if message.get("raw") is not None:
            raw = message["raw"]
            if isinstance(raw, dict) and not message.get("error"):
                show_assessment(raw.get("assessment"))
            with st.expander("Evidencia · respuesta cruda"):
                if isinstance(raw, (dict, list)):
                    st.json(raw)
                else:
                    st.code(str(raw), language=None)


<<<<<<< HEAD
def format_filing_date(created_at):
    """Show the stored UTC timestamp in Colombian time; keep the raw value if it cannot be parsed."""
    try:
        moment = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
    except ValueError:
        return str(created_at)
    if moment.tzinfo is None:
        return str(created_at)
    return f"{moment.astimezone(BOGOTA):%Y-%m-%d %H:%M:%S} (hora de Colombia, UTC-5)"

=======
>>>>>>> origin/dashboard/ajustes-streamlit

def receipt_pdf(case):
    # Crear el documento y configurar sus márgenes.
    pdf = FPDF()
    pdf.set_margins(18, 18, 18)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_title("Constancia de radicación - Jaleco Sports")
    pdf.add_page()

    # Encabezado corporativo de Jaleco Sports.
    pdf.set_fill_color(21, 58, 46)
    pdf.rect(0, 0, pdf.w, 42, style="F")

    pdf.set_xy(18, 10)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "BI", 23)

    pdf.cell(
        0, 12, "JALECO SPORTS",
        new_x="LMARGIN",
        new_y="NEXT"
    )

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(
        0, 7, "SERVICIO DE POSTVENTA",
        new_x="LMARGIN",
        new_y="NEXT"
    )

    # Título principal del documento.
    pdf.set_y(52)
    pdf.set_text_color(21, 58, 46)
    pdf.set_font("Helvetica", "B", 19)

    pdf.multi_cell(
        0, 10, "Constancia de radicación",
        new_x="LMARGIN",
        new_y="NEXT"
    )

    pdf.ln(3)

    # Indicador de registro exitoso.
    pdf.set_fill_color(230, 242, 235)
    pdf.set_font("Helvetica", "B", 11)

    pdf.cell(
        0, 11, "  SOLICITUD REGISTRADA",
        fill=True,
        new_x="LMARGIN",
        new_y="NEXT"
    )

    pdf.ln(7)

    # Datos originales recibidos desde n8n.
    # No se modifica ni se recalcula ningún dato.
    values = (
        ("Radicado", case["caseId"]),
        ("Pedido", case["orderId"]),
<<<<<<< HEAD
        ("Motivo", CATEGORIES.get(case["category"], case["category"])),
        ("Fecha", format_filing_date(case["createdAt"])),
        ("Resultado", DECISIONS.get(case["decision"], case["decision"])),
=======
        (
            "Motivo",
            CATEGORIES.get(
                case["category"], case["category"]
            )
        ),
        ("Fecha de radicación (UTC)", case["createdAt"]),
        (
            "Resultado",
            DECISIONS.get(
                case["decision"], case["decision"]
            )
        ),
>>>>>>> origin/dashboard/ajustes-streamlit
    )

    # Escribir cada campo con su etiqueta y valor.
    for label, value in values:

        pdf.set_text_color(90, 103, 98)
        pdf.set_font("Helvetica", "", 10)

        pdf.cell(
            0, 6, label,
            new_x="LMARGIN",
            new_y="NEXT"
        )

        pdf.set_text_color(20, 40, 32)
        pdf.set_font("Helvetica", "B", 12)

        text = str(value).encode(
            "latin-1", errors="replace"
        ).decode("latin-1")

        pdf.multi_cell(
            0, 8, text,
            new_x="LMARGIN",
            new_y="NEXT"
        )

        pdf.ln(3)

    # Línea divisoria antes de las observaciones.
    pdf.set_draw_color(190, 208, 198)

    pdf.line(
        18, pdf.get_y(),
        pdf.w - 18, pdf.get_y()
    )

    pdf.ln(5)

    # Aclaración sobre el alcance de la constancia.
    pdf.set_text_color(80, 92, 86)
    pdf.set_font("Helvetica", "", 10)

    pdf.multi_cell(
        0, 6,
        "Esta constancia acredita el registro de la solicitud. "
        "No constituye una aprobación definitiva de cambio, "
        "garantía, devolución o reembolso.",
        new_x="LMARGIN",
        new_y="NEXT"
    )

    pdf.ln(5)

    # Identificación del proyecto académico.
    pdf.set_font("Helvetica", "I", 9)

    pdf.cell(
        0, 6,
        "Jaleco Sports - Proyecto académico - UNAL Manizales",
        new_x="LMARGIN",
        new_y="NEXT"
    )

    # Devolver el PDF en formato binario descargable.
    return bytes(pdf.output())



st.set_page_config(page_title="Postventa · Jaleco Sports", page_icon="🧾")
st.title("Postventa de Jaleco Sports")

state = st.session_state
if st.sidebar.button("Nueva conversación") or "session_id" not in state:
    state.session_id = str(uuid4())
    state.messages = []
    state.draft = None
    state.case = None
    state.pop("filing_error", None)
st.sidebar.caption(f"Sesión {state.session_id}")

if filing_error := state.pop("filing_error", None):
    st.error(filing_error)

if not state.messages:
    st.info("Describe lo que ocurrió y escribe el número de pedido si lo tienes.")

for message in state.messages:
    show_message(message)

if prompt := st.chat_input("Describe tu solicitud", max_chars=2000):
    prompt = prompt.strip()
    if not prompt:
        st.warning("Escribe un mensaje antes de enviarlo.")
    else:
        state.draft = None
        user_message = {"role": "user", "text": prompt}
        state.messages.append(user_message)
        show_message(user_message)

        with st.spinner("Consultando al agente…"):
            success, output, raw = post_to_n8n(
                "jaleco-chat", {"sessionId": state.session_id, "chatInput": prompt}, {200}
            )
        if success:
            draft = raw.get("draft")
            state.draft = draft if has_text_fields(draft, ("draftId", "orderId", "category", "decision")) else None

        reply = {"role": "assistant", "text": output, "raw": raw, "error": not success}
        state.messages.append(reply)
        show_message(reply)

if draft := state.draft:
    with st.form(key=f"radicar-{draft['draftId']}"):
        st.subheader("Revisar solicitud")
        st.write(f"**Pedido** {draft['orderId']}")
        st.write(f"**Motivo** {CATEGORIES.get(draft['category'], draft['category'])}")
        st.write(f"**Resultado** {DECISIONS.get(draft['decision'], draft['decision'])}")
        confirmed = st.checkbox("Confirmo que quiero radicar esta solicitud", key=f"confirmar-{draft['draftId']}")
        submitted = st.form_submit_button("Radicar caso")

    if submitted and not confirmed:
        st.warning("Marca la casilla de confirmación antes de radicar.")
    elif submitted:
        with st.spinner("Radicando el caso…"):
            success, output, raw = post_to_n8n(
                "jaleco-radicar",
                {"sessionId": state.session_id, "draftId": draft["draftId"], "confirmed": True},
                {200, 201},
            )
        case = raw.get("case") if success else None
        if has_text_fields(case, ("caseId", "orderId", "category", "decision", "createdAt")):
            state.case = case
            state.draft = None
            st.rerun()
        error = raw.get("error") if isinstance(raw, dict) else None
        if isinstance(error, dict) and error.get("code") == "DRAFT_UNAVAILABLE":
            state.draft = None
            state.filing_error = output
            st.rerun()
        st.error("La respuesta no incluyó el radicado completo. Puedes reintentar." if success else output)

if case := state.case:
    st.success(f"Caso radicado · {case['caseId']}")
    st.download_button("Descargar constancia", receipt_pdf(case), "constancia-jaleco.pdf", "application/pdf")
