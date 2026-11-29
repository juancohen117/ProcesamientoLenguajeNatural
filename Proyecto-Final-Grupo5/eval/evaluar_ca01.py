#!/usr/bin/env python3
"""CA-01 · Clasificación del agente Jaleco con el corpus reservado.

Envía cada mensaje del corpus en una sesión nueva al webhook publicado, guarda las
respuestas crudas sin cabeceras de autenticación y calcula macro-F1 según el SPEC.

Desde Proyecto-Final-Grupo5/:
  python3 eval/evaluar_ca01.py --simulado                   # prueba el script sin red ni cuota
  Consulte eval/GUIA_CORPUS_CA01.md para la corrida con Gemini y la reanudación.

Solo usa la biblioteca estándar. Nunca imprime ni guarda la clave del webhook.
"""
import argparse
import csv
import hashlib
import json
import os
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from urllib import error, request
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent.parent
CLASES = ["cambio_talla", "defecto", "pedido_incompleto", "retracto"]
SIN = "sin_clasificar"
ERROR = "ERROR"
PREDICHAS = CLASES + [SIN, ERROR]
META = 0.80
URL_POR_DEFECTO = "http://127.0.0.1:5678/webhook/jaleco-chat"


# ---------- Corpus y configuración ----------

def leer_corpus(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    vistos = set()
    for fila in filas:
        fid = fila.get("id", "")
        if not fid or fid in vistos:
            raise SystemExit(f"ID vacío o repetido en el corpus: {fid!r}")
        vistos.add(fid)
        if fila["conjunto"] == "clasificable" and fila["etiqueta"] not in CLASES:
            raise SystemExit(f"{fid}: etiqueta clasificable inválida {fila['etiqueta']!r}")
        if fila["conjunto"] == "ambiguo" and fila["etiqueta"] != SIN:
            raise SystemExit(f"{fid}: un mensaje ambiguo debe esperar {SIN}")
        if fila["conjunto"] not in ("clasificable", "ambiguo"):
            raise SystemExit(f"{fid}: conjunto inválido {fila['conjunto']!r}")
        if not 1 <= len(fila["texto"].strip()) <= 2000:
            raise SystemExit(f"{fid}: el texto debe tener de 1 a 2000 caracteres")
    return filas


def leer_clave(env_file):
    clave = os.environ.get("N8N_WEBHOOK_KEY", "")
    if not clave and env_file:
        for linea in Path(env_file).read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea.startswith("N8N_WEBHOOK_KEY="):
                clave = linea.split("=", 1)[1].strip().strip('"').strip("'")
    return clave


# ---------- Llamadas ----------

def llamar(url, clave, texto, timeout):
    session_id = str(uuid.uuid4())
    cuerpo = json.dumps({"sessionId": session_id, "chatInput": texto}).encode("utf-8")
    req = request.Request(url, data=cuerpo, method="POST",
                          headers={"Content-Type": "application/json", "X-Jaleco-Key": clave})
    inicio = time.monotonic()
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            status, crudo = resp.status, resp.read()
    except error.HTTPError as exc:
        status, crudo = exc.code, exc.read()
    except (error.URLError, TimeoutError, OSError) as exc:
        return {"sessionId": session_id, "status": None, "body": None,
                "latenciaMs": round((time.monotonic() - inicio) * 1000),
                "nota": f"sin respuesta: {type(exc).__name__}"}
    latencia = round((time.monotonic() - inicio) * 1000)
    try:
        body = json.loads(crudo.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        body = crudo.decode("utf-8", "replace")[:500]
    return {"sessionId": session_id, "status": status, "body": body, "latenciaMs": latencia}


def simular(fila):
    """Respuesta falsa y determinista para probar el script. Nunca es un resultado de CA-01."""
    h = int(hashlib.sha256(fila["id"].encode("utf-8")).hexdigest(), 16)
    real = fila["etiqueta"]
    if h % 17 == 0:
        return {"sessionId": str(uuid.uuid4()), "status": 503, "latenciaMs": 0,
                "body": {"output": "[SIMULADO]", "error": {"code": "AGENT_UNAVAILABLE"}}}
    if h % 9 == 0:
        pred = SIN
    elif h % 7 == 0:
        pred = CLASES[(CLASES.index(real) + 1) % 4] if real in CLASES else CLASES[h % 4]
    else:
        pred = real
    body = {"output": "[SIMULADO]", "evidence": [], "draft": None, "classification": {"category": pred}}
    return {"sessionId": str(uuid.uuid4()), "status": 200, "body": body, "latenciaMs": 0}


def prediccion(registro):
    body = registro.get("body")
    if registro.get("status") == 200 and isinstance(body, dict):
        cat = (body.get("classification") or {}).get("category")
        if cat in CLASES or cat == SIN:
            return cat
    return ERROR


def codigo_error(registro):
    body = registro.get("body")
    if isinstance(body, dict):
        return (body.get("error") or {}).get("code")
    return None


# ---------- Métricas ----------

def tabla_metricas(pares):
    """pares: lista de (real, predicha) del conjunto clasificable."""
    conf = {r: {p: 0 for p in PREDICHAS} for r in CLASES}
    for real, pred in pares:
        conf[real][pred] += 1
    por_clase = {}
    for c in CLASES:
        tp = conf[c][c]
        fn = sum(n for p, n in conf[c].items() if p != c)
        fp = sum(conf[r][c] for r in CLASES if r != c)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        por_clase[c] = {"soporte": tp + fn, "tp": tp, "fp": fp, "fn": fn, "p": prec, "r": rec, "f1": f1}
    macro = sum(v["f1"] for v in por_clase.values()) / len(CLASES)
    return conf, por_clase, macro


def ultimo_por_id(registros):
    por_id = {}
    for reg in registros:
        por_id[reg["id"]] = reg
    return por_id


def informe(filas, registros, args, ruta_jsonl):
    por_id = {}
    for registro in registros:
        por_id.setdefault(registro["id"], registro)
    ultimos = ultimo_por_id(registros)
    cls = [f for f in filas if f["conjunto"] == "clasificable"]
    amb = [f for f in filas if f["conjunto"] == "ambiguo"]
    corridos_cls = [f for f in cls if f["id"] in por_id]
    corridos_amb = [f for f in amb if f["id"] in por_id]
    pendientes = len(filas) - len(corridos_cls) - len(corridos_amb)

    pares = [(f["etiqueta"], prediccion(por_id[f["id"]])) for f in corridos_cls]
    conf, por_clase, macro = tabla_metricas(pares)
    validos = [(r, p) for r, p in pares if p != ERROR]
    _, _, macro_validos = tabla_metricas(validos)
    abstenciones = sum(1 for _, p in pares if p == SIN)
    errores = [f for f in filas if f["id"] in por_id and prediccion(por_id[f["id"]]) == ERROR]
    recuperados = [f["id"] for f in errores if prediccion(ultimos[f["id"]]) != ERROR]
    preds_amb = [(f, prediccion(por_id[f["id"]])) for f in corridos_amb]
    derivados = sum(1 for _, p in preds_amb if p == SIN)
    latencias = [por_id[f["id"]].get("latenciaMs") for f in filas
                 if f["id"] in por_id and por_id[f["id"]].get("latenciaMs")]

    simulado = "SIMULADO · " if args.simulado else ""
    completo = pendientes == 0
    out = []
    out.append(f"# T6 · CA-01 · Clasificación con el corpus reservado {'(SIMULADO: no es un resultado)' if args.simulado else ''}".rstrip())
    out.append("")
    if args.simulado:
        out.append("> Respuestas inventadas por el script para probar el cálculo. No sirven como evidencia de CA-01.")
        out.append("")
    if not completo:
        out.append(f"> Corrida parcial: faltan {pendientes} de {len(filas)} mensajes. Este resultado no cierra CA-01.")
        out.append("")
    out.append("| Dato | Valor |")
    out.append("| --- | --- |")
    out.append("| Criterio | CA-01 de `SPEC.md` |")
    report_date = datetime.now(ZoneInfo("America/Bogota")).strftime("%Y-%m-%d %H:%M %z")
    out.append(f"| Fecha del informe | {report_date} |")
    out.append(f"| Commit evaluado | {args.commit or 'sin registrar (usar --commit)'} |")
    out.append(f"| Modelo | {args.modelo or 'sin registrar (usar --modelo)'} |")
    out.append(f"| Endpoint | {'ninguno (simulado)' if args.simulado else args.url} |")
    out.append(f"| Entrada | `{Path(args.corpus).name}`: {len(cls)} clasificables y {len(amb)} ambiguos; una sesión nueva por mensaje |")
    out.append(f"| Respuestas crudas | `{ruta_jsonl.name}` (sin cabeceras de autenticación) |")
    if latencias:
        out.append(f"| Latencia de primer intento | mediana {median(latencias) / 1000:.1f} s; máxima {max(latencias) / 1000:.1f} s |")
    out.append("")
    out.append(f"El resultado principal usa el primer intento de cada ID. Recuperaciones posteriores: "
               f"{len(recuperados)} de {len(errores)} errores iniciales"
               + (f" ({', '.join(recuperados)})." if recuperados else "."))
    out.append("")

    out.append("## Resultado")
    out.append("")
    cumple = completo and not args.simulado and macro >= META
    out.append(f"- {simulado}**macro-F1 = {macro:.3f}** sobre {len(corridos_cls)} mensajes clasificables. Las abstenciones y los errores cuentan como falsos negativos. Meta ≥ {META:.2f}: "
               f"{'cumple' if cumple else ('no aplica (simulado o parcial)' if args.simulado or not completo else 'no cumple')}.")
    out.append(f"- macro-F1 solo con respuestas válidas: {macro_validos:.3f} ({len(validos)} mensajes).")
    out.append(f"- Abstenciones (`{SIN}` en un caso clasificable): {abstenciones} de {len(corridos_cls)}.")
    out.append(f"- Errores HTTP o de contrato: {len(errores)}.")
    out.append(f"- Conjunto ambiguo: {derivados} de {len(corridos_amb)} derivados a `{SIN}`.")
    out.append("")
    out.append("| Clase | Soporte | TP | FP | FN | Precisión | Recall | F1 |")
    out.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for c in CLASES:
        v = por_clase[c]
        out.append(f"| `{c}` | {v['soporte']} | {v['tp']} | {v['fp']} | {v['fn']} | {v['p']:.3f} | {v['r']:.3f} | {v['f1']:.3f} |")
    out.append("")

    out.append("## Matriz de confusión")
    out.append("")
    out.append("Filas: etiqueta real. Columnas: categoría devuelta por el agente.")
    out.append("")
    out.append("| Real \\ Predicha | " + " | ".join(f"`{p}`" for p in PREDICHAS) + " |")
    out.append("| --- |" + " --- |" * len(PREDICHAS))
    for r in CLASES:
        out.append(f"| `{r}` | " + " | ".join(str(conf[r][p]) for p in PREDICHAS) + " |")
    out.append("")

    out.append("## Conjunto ambiguo (se reporta aparte)")
    out.append("")
    out.append("| ID | Mensaje | Devolvió |")
    out.append("| --- | --- | --- |")
    for f, p in preds_amb:
        out.append(f"| {f['id']} | {f['texto']} | `{p}` |")
    out.append("")

    fallos = [(f, p) for f in corridos_cls for p in [prediccion(por_id[f["id"]])] if p != f["etiqueta"]]
    out.append("## Mensajes clasificables mal resueltos")
    out.append("")
    if fallos:
        out.append("| ID | Mensaje | Real | Devolvió | Código de error |")
        out.append("| --- | --- | --- | --- | --- |")
        for f, p in fallos:
            out.append(f"| {f['id']} | {f['texto']} | `{f['etiqueta']}` | `{p}` | {codigo_error(por_id[f['id']]) or ''} |")
    else:
        out.append("Ninguno.")
    out.append("")

    out.append("## Decisión")
    out.append("")
    out.append("Pendiente de certificación humana: revisar los fallos, anotar la causa probable y decidir si CA-01 se da por cumplido.")
    out.append("")
    return "\n".join(out), macro


# ---------- Programa ----------

def main():
    ap = argparse.ArgumentParser(description="Evalúa CA-01 con el corpus reservado.")
    ap.add_argument("--corpus", default=str(BASE / "eval" / "corpus_ca01.csv"))
    ap.add_argument("--url", default=os.environ.get("JALECO_CHAT_URL", URL_POR_DEFECTO))
    ap.add_argument("--env-file", help="Archivo .env del que se lee solo N8N_WEBHOOK_KEY.")
    ap.add_argument("--salida", help="Carpeta de salida. Por defecto evidencias/; con --simulado, una carpeta temporal.")
    ap.add_argument("--pausa", type=float, default=6.0, help="Segundos entre mensajes (límite de 20 peticiones por minuto).")
    ap.add_argument("--timeout", type=float, default=90.0)
    ap.add_argument("--max", type=int, help="Corre solo esta cantidad de mensajes pendientes.")
    ap.add_argument("--reanudar", action="store_true", help="No repite los mensajes que ya tienen una respuesta válida.")
    ap.add_argument("--sobrescribir", action="store_true", help="Borra una corrida anterior con el mismo nombre.")
    ap.add_argument("--solo-metricas", action="store_true", help="Recalcula el informe desde el JSONL, sin llamadas.")
    ap.add_argument("--simulado", action="store_true", help="Respuestas inventadas para probar el script, sin red ni cuota.")
    ap.add_argument("--commit", default="")
    ap.add_argument("--modelo", default="")
    args = ap.parse_args()

    filas = leer_corpus(args.corpus)
    sufijo = "_SIMULADO" if args.simulado else ""
    if args.salida:
        salida = Path(args.salida)
    elif args.simulado:
        salida = Path(tempfile.gettempdir()) / "jaleco_ca01_simulado"
    else:
        salida = BASE / "evidencias"
    salida.mkdir(parents=True, exist_ok=True)
    ruta_jsonl = salida / f"T6_ca01_respuestas{sufijo}.jsonl"
    ruta_md = salida / f"T6_ca01_metricas{sufijo}.md"

    registros = []
    if ruta_jsonl.exists():
        if args.sobrescribir:
            ruta_jsonl.unlink()
        elif args.reanudar or args.solo_metricas:
            registros = [json.loads(l) for l in ruta_jsonl.read_text(encoding="utf-8").splitlines() if l.strip()]
        else:
            raise SystemExit(f"Ya existe {ruta_jsonl.name}. Usa --reanudar, --solo-metricas o --sobrescribir "
                             "(una corrida real gasta cuota; no la borres sin querer).")
    elif args.solo_metricas:
        raise SystemExit(f"No existe {ruta_jsonl.name}; primero corre el corpus.")

    if not args.solo_metricas:
        clave = ""
        if not args.simulado:
            clave = leer_clave(args.env_file)
            if not clave:
                raise SystemExit("Falta N8N_WEBHOOK_KEY: expórtala o usa --env-file .env.")
        hechos = {i for i, r in ultimo_por_id(registros).items() if prediccion(r) != ERROR}
        pendientes = [f for f in filas if f["id"] not in hechos]
        if args.max is not None:
            pendientes = pendientes[:args.max]
        seguidos_503 = 0
        with open(ruta_jsonl, "a", encoding="utf-8") as log:
            for n, fila in enumerate(pendientes, 1):
                res = simular(fila) if args.simulado else llamar(args.url, clave, fila["texto"].strip(), args.timeout)
                reg = {"id": fila["id"], "conjunto": fila["conjunto"], "etiqueta": fila["etiqueta"],
                       "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"), **res}
                log.write(json.dumps(reg, ensure_ascii=False) + "\n")
                log.flush()
                registros.append(reg)
                pred, cod = prediccion(reg), codigo_error(reg)
                print(f"[{n}/{len(pendientes)}] {fila['id']} -> {pred} (HTTP {reg['status']}{', ' + cod if cod else ''})")
                if reg["status"] in (403, 404):
                    print("Se detiene: 403 = clave ausente o distinta de la credencial Header Auth; "
                          "404 = workflow sin publicar, ruta distinta o URL /webhook-test/.")
                    break
                seguidos_503 = seguidos_503 + 1 if cod == "AGENT_UNAVAILABLE" else 0
                if seguidos_503 >= 3:
                    print("Se detiene: tres AGENT_UNAVAILABLE seguidos (posible cuota agotada). "
                          "Sigue después con --reanudar.")
                    break
                if not args.simulado and n < len(pendientes):
                    time.sleep(args.pausa)

    texto, macro = informe(filas, registros, args, ruta_jsonl)
    ruta_md.write_text(texto, encoding="utf-8")
    print(f"\nmacro-F1 = {macro:.3f}{' (SIMULADO)' if args.simulado else ''}")
    print(f"Informe: {ruta_md}")
    print(f"Respuestas: {ruta_jsonl}")


if __name__ == "__main__":
    main()
