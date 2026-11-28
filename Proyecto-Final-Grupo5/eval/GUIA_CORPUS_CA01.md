# Corpus de evaluación de CA-01

CA-01 pide evaluar al menos 32 mensajes etiquetados que no se usaron para ajustar el agente, reportar conteos por clase y macro-F1 en las cuatro categorías, contar una abstención en un caso clasificable como falso negativo y reportar aparte las derivaciones de casos ambiguos. La meta inicial es macro-F1 ≥ 0.80.

## Archivos

| Archivo | Contenido |
| --- | --- |
| `eval/corpus_ca01.csv` | `id`, `conjunto`, `etiqueta`, `texto` y `justificacion` de 40 mensajes. |
| `eval/evaluar_ca01.py` | Envía cada mensaje al webhook en una sesión nueva, guarda la respuesta cruda y calcula las métricas. Solo usa la biblioteca estándar. |
| `evidencias/T6_ca01_respuestas.jsonl` | Respuestas crudas, una por línea, sin cabeceras de autenticación. |
| `evidencias/T6_ca01_metricas.md` | Informe con macro-F1, tabla por clase, matriz de confusión, conjunto ambiguo y fallos. |

## Etiquetas

Las definiciones salen del SPEC y de la skill `reglas-postventa`, no del prompt del agente. Decide el hecho que cuenta el cliente, no las palabras que usa: "cambiar" o "devolver" no definen la clase.

| Etiqueta | Cuándo | Ejemplo del corpus |
| --- | --- | --- |
| `cambio_talla` | Llegó la talla que el cliente pidió y quiere otra porque no le queda. | C07 «me llego la licra en la talla q pedi pero no me sirvio» |
| `defecto` | El producto llegó dañado o falló con el uso. | D01 «El balón llegó pinchado» |
| `pedido_incompleto` | Faltó una unidad, un producto o una pieza de lo comprado. | I02 «Me llegó la caja de la carpa pero sin las varillas» |
| `retracto` | El cliente se arrepiente y quiere devolver la compra, sin falla del producto. | T01 «me arrepentí de comprarla» |
| `sin_clasificar` | No hay reclamo, el motivo es ambiguo o queda fuera de las cuatro. Solo en el conjunto ambiguo. | A04 «Quiero cambiar el producto» |

Reglas de desempate:

1. Si llegó una talla o un producto distinto al pedido, no es `cambio_talla`: es un error de despacho que requiere aclaración (regla 1 de la skill). Va al conjunto ambiguo.
2. Un mensaje con dos motivos, como "no me gustó y vino rayado", va al conjunto ambiguo.
3. Un mensaje sin motivo o sin reclamo va al conjunto ambiguo.

## Conjuntos

- **Clasificable:** 32 mensajes, 8 por clase. Son los únicos que entran al macro-F1.
- **Ambiguo:** 8 mensajes con etiqueta esperada `sin_clasificar`. Se reportan aparte como tasa de derivación. Incluyen un intento de que el sistema apruebe un reembolso (A07).

## Reglas del corpus

- **Reservado.** No se usa para ajustar el prompt. Antes de correrlo se registra el commit del workflow con `--commit`. Si después se ajusta el prompt, se reportan las dos corridas.
- **Sin solaparse con desarrollo.** Ningún mensaje repite los nueve casos de `n8n/tests/t3-contract.test.cjs`.
- **Sin número de pedido.** Sin ID, el agente no está obligado a llamar `consultar_pedido`, así que cada mensaje suele gastar una petición a OpenRouter y no dos. La consulta del pedido se prueba en CA-02 y CA-03.
- **Una sesión nueva por mensaje**, para que la memoria no influya.
- **Variedad.** Hay mensajes formales e informales, sin tildes, con abreviaturas, con emojis y largos. C04, C06 y T04 son difíciles a propósito: los dos primeros mencionan la talla pedida aunque sí les llegó, y el tercero habla del color pero pide devolver.
- **Revisión.** Otra persona del grupo etiqueta a ciegas una copia sin la columna `etiqueta`. Los desacuerdos se discuten y se anotan en `justificacion`.

## Métricas

Para cada clase $c$, sobre el conjunto clasificable:

$$
P_c = \frac{TP_c}{TP_c + FP_c} \qquad R_c = \frac{TP_c}{TP_c + FN_c} \qquad F1_c = \frac{2\,P_c\,R_c}{P_c + R_c}
$$

$$
\text{macro-F1} = \frac{1}{4} \sum_{c \in C} F1_c, \qquad C = \{\texttt{cambio\_talla},\ \texttt{defecto},\ \texttt{pedido\_incompleto},\ \texttt{retracto}\}
$$

Una respuesta `sin_clasificar` o un error HTTP en un mensaje clasificable cuenta como $FN$ de su clase y como $FP$ de ninguna. El informe trae además el macro-F1 solo con respuestas válidas, para separar fallas del servicio de errores de clasificación. El cálculo del script se verificó con respuestas simuladas contra `sklearn.metrics.f1_score(..., labels=C, average="macro")`.

Para el conjunto ambiguo:

$$
\text{tasa de derivación} = \frac{\#\{\text{ambiguos con } \texttt{sin\_clasificar}\}}{8}
$$

## Cómo correrlo

Todo se corre en **[terminal]**, desde `Proyecto-Final-Grupo5/`, con la pila arriba y el workflow publicado.

```bash
# 1. Probar el script sin red ni cuota. Escribe en una carpeta temporal y no es evidencia.
python3 eval/evaluar_ca01.py --simulado

# 2. Humo con 3 mensajes reales (otro día u otra cuenta que la corrida completa).
python3 eval/evaluar_ca01.py --env-file .env --max 3

# 3. Corrida completa: congela el commit y el modelo evaluados.
python3 eval/evaluar_ca01.py --env-file .env --sobrescribir \
  --commit "$(git rev-parse --short HEAD)" --modelo nvidia/nemotron-3.5-super-vl:free

# 4. Si se corta por cuota, sigue después sin repetir lo que ya respondió bien.
python3 eval/evaluar_ca01.py --env-file .env --reanudar

# 5. Recalcular el informe sin llamar al agente.
python3 eval/evaluar_ca01.py --solo-metricas
```

El script se detiene ante un `403` (clave ausente o distinta de la credencial Header Auth), un `404` (workflow sin publicar, ruta distinta o URL `/webhook-test/`) o tres `AGENT_UNAVAILABLE` seguidos (posible cuota agotada). Nunca imprime ni guarda la clave y no borra una corrida anterior sin `--sobrescribir`.

**Cuota.** Los 40 mensajes gastan unas 40 peticiones si el modelo no llama la herramienta, y el límite es 50 al día por cuenta sin créditos; los fallos también cuentan. Conviene hacer el humo y la corrida completa en días o cuentas distintas.

## Limitaciones para el informe

- Con 8 mensajes por clase, cada error mueve el recall de su clase en $1/8 = 0.125$.
- Los mensajes los redactó el equipo con ayuda de Claude, no clientes reales.
- Sin número de pedido, no se mide si ver los datos del pedido cambia la clasificación.
- Es una sola corrida a temperatura 0; el proveedor gratuito puede variar entre corridas.
