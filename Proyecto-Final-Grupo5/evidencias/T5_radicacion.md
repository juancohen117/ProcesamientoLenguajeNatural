# T5 · Radicación y constancia

Verificación local del 28 de noviembre de 2026 en el árbol de trabajo de `develop`, sobre `d979072`. Pila aislada `jaleco-t5-check` con n8n 2.49.8, PostgreSQL 17.12 y Streamlit 1.67.0. Los pedidos, sesiones y radicados usados en la prueba son sintéticos.

| Criterio | Resultado observado |
| --- | --- |
| CA-05 · Confirmación y sesión | Pedir radicar por chat agregó un borrador. Omitir la confirmación o enviar `false` o `"true"` devolvió 400. Un borrador inexistente o de otra sesión devolvió 404. El conteo de casos siguió en **1** durante estas pruebas. AppTest observó **cero llamadas de escritura** al enviar el formulario desmarcado. |
| CA-06 · Persistencia | La primera confirmación devolvió 201. Una confirmación concurrente del mismo borrador devolvió 200 y ambas respuestas trajeron el mismo radicado y fecha. El reintento de un caso existente funcionó tras el vencimiento. Un borrador vencido sin caso devolvió 404. Tras perder la primera respuesta, el cliente reenvió el mismo borrador y recuperó el caso. |
| CA-06 · Dictamen inmutable | Después de preparar el borrador, se agregó temporalmente una política que habría reducido el plazo. El caso conservó el dictamen original completo. Los campos adicionales enviados por el cliente no alteraron el registro. |
| CA-06 · Error de escritura | Al retirar temporalmente el permiso de ejecución del rol de radicación, el webhook devolvió `503 PERSISTENCE_UNAVAILABLE`. El conteo permaneció en 4 y se restauró el permiso. |
| CA-07 · Interfaz y PDF | AppTest llamó a n8n desde Streamlit. Mostró el festivo de JS-101, conservó el borrador tras simular un timeout posterior a la escritura y ofreció descargar la constancia tras el reintento. Los cinco campos del PDF coincidieron con PostgreSQL. [Constancia sintética](T5_constancia.pdf) |
| Migración y permisos | La pila arrancó con un volumen vacío. La migración se ejecutó dos veces sobre un volumen de prueba con datos T4 y conservó los pedidos, políticas, festivos y memoria. El rol de borrador y el de radicación solo pueden ejecutar su función y carecen de acceso directo a ambas tablas. |

## Ejecución y alcance

- `node --test --test-concurrency=1 n8n/tests/t3-contract.test.cjs n8n/tests/t4-reglas.test.cjs n8n/tests/t5-radicacion.test.cjs` con los webhooks publicados en la pila aislada dio **18 aprobadas, 0 fallos y 0 omitidas** con un proveedor simulado. La evaluación, las escrituras, los permisos y el PDF usaron los servicios reales.
- Con OpenRouter real, la regresión de T3 y T4 pasó en la primera corrida y se observaron el borrador de chat y la radicación concurrente de T5. n8n devolvió `503 AGENT_UNAVAILABLE` en turnos posteriores. Se restauró la credencial real tras las pruebas reproducibles y se repitió AppTest. Esa repetición se detuvo al recibir el mismo error durante la preparación del borrador.
- `docker exec -i jaleco-t5-check-streamlit-1 python - < app/tests/verificar_radicacion.py` reprodujo el flujo del formulario y el reintento. Se comparó el texto de la constancia con el resultado almacenado mediante `pdftotext -layout` y una consulta a PostgreSQL.

## Respuesta concurrente observada

Las respuestas fueron 201 y 200. El conteo pasó de 1 a 4 tras tres borradores confirmados distintos durante la suite.

```json
{
  "caseId": "4b92195e-46f5-49a5-8ab2-431e30c70987",
  "orderId": "JS-101",
  "category": "retracto",
  "decision": "fuera_de_plazo_preliminar",
  "createdAt": "2026-11-28T21:31:23.349Z"
}
```

## Prueba corta con Gemini

Se publicó `google/gemini-3.1-flash-lite` en la pila local de T5 con temperatura 0, un máximo de 1.024 tokens de salida por llamada y sin reintentos automáticos configurados. En la primera prueba el agente conservó el motivo en el seguimiento, pero omitió consultar el pedido. Tras aclarar esa regla en el prompt, ambos turnos devolvieron HTTP 200, la categoría `retracto`, el pedido JS-101 y el plazo 2026-11-23.

## Preverificación de la suite completa con Gemini

La suite sin proveedor obtuvo **15 aprobadas, 0 fallos y 3 omitidas**. Los tres servicios de `jaleco-t5-check` estaban sanos y ambos webhooks publicados devolvieron **403** sin autenticación.

Los exports publicados coinciden con el código local al excluir las vinculaciones de credenciales y los metadatos de instancia. SHA-256 del JSON normalizado con claves ordenadas, sin espacios y codificado en UTF-8:

- Workflow principal: `4f3469e4ecebacd9e12f9376eac32149802163e32bf17072171139f0774afa3c`
- Subworkflow de pedidos: `5bdf20479b9d492756289b2b7aae3c3362bcef68204ba01fa911426e3fb2ffa3`

## Regresión completa con Gemini real

El 28 de noviembre de 2026 se usó la credencial OpenRouter ya configurada. Se mantuvo el workflow identificado por los hashes anteriores y se ejecutó una sola corrida completa en n8n 2.49.8, PostgreSQL 17.12 y Streamlit 1.67.0.

```sh
sudo env JALECO_T3_URL=http://127.0.0.1:35678/webhook/jaleco-chat \
  JALECO_T5_URL=http://127.0.0.1:35678 \
  node --env-file="$HOME/.config/jaleco/t5-check/compose.env" --test --test-concurrency=1 \
  n8n/tests/t3-contract.test.cjs n8n/tests/t4-reglas.test.cjs n8n/tests/t5-radicacion.test.cjs
```

- **18 aprobadas, 0 fallos y 0 omitidas.** Se verificaron las cuatro categorías, las aclaraciones, las sesiones A/A/B, el pedido inexistente, los doce casos del oráculo y la radicación autenticada.
- **Persistencia.** Las solicitudes bloqueadas mantuvieron el conteo en 5. Las confirmaciones concurrentes devolvieron 201 y 200 para el mismo radicado `343f0a81-df55-4403-adac-f23a3c4c6532`. La suite registró tres borradores confirmados distintos y el conteo final fue 8.
- **Streamlit.** `docker exec -i jaleco-t5-check-streamlit-1 python - < app/tests/verificar_radicacion.py` verificó cero envíos sin marcar la casilla y recuperó el mismo caso al repetir la confirmación tras simular una respuesta perdida. Se compararon los cinco campos extraídos del PDF con PostgreSQL. [Constancia de la corrida con Gemini](T5_constancia_gemini.pdf)
- **Gasto y alcance.** Se hicieron 11 turnos de chat en total, 10 en la suite y uno en AppTest. La facturación exacta queda por consultar en el panel de OpenRouter. El corpus reservado de T6 no se ejecutó.
