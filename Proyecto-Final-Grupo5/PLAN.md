# PLAN · Architecture and contracts

## Architecture

Streamlit → internal n8n HTTP webhooks → agent, rules, and persistence → PostgreSQL. Streamlit, n8n, and PostgreSQL share the same deployment environment. The browser connects to Streamlit through its published port. Streamlit calls `http://n8n:5678` over the Compose network, and n8n connects to PostgreSQL using its service name.

| Component | Responsibility |
| --- | --- |
| Streamlit | Receive messages, validate format and length, keep visible history for each session, display the received JSON, present the confirmation form, and generate the PDF receipt. If attachments are enabled, the application validates them and extracts their contents. |
| n8n · Chat | Validate the contract, classify the request with the AI Agent at temperature 0, and look up the authorized order. T4 adds rule evaluation and T5 adds filing. |
| n8n · Case filing | Validate confirmation, session ownership, and draft expiration. Create the case idempotently and return the stored record. |
| PostgreSQL | Store orders, versioned policies, the test calendar, memory, drafts, and cases. A unique constraint on `casos.draft_id` supports idempotency. |

PostgreSQL stores Jaleco data. It supports scripted seeding and can enforce consistency and uniqueness within a transaction when case filing is added. n8n uses SQLite in its own persistent volume for workflow configuration. T2 seeds orders, policies, and a holiday calendar on an empty PostgreSQL volume. The n8n credential has read-only access to those tables. The Google Sheets credentials and the course workflow test document the T0 setup.

The contract retains `sessionId`, `chatInput`, and `output` from the course example. The Respond to Webhook node returns a JSON object with a stable schema. The interface uses that object and records the response body as evidence for the turn.

T2 uses a single Compose network with both browser-facing ports bound to loopback. Streamlit reaches n8n by service name. Local setup requires attaching a Header Auth credential to both webhook nodes and a PostgreSQL credential to the lookup node before publishing.

T3 keeps the T2 reader credential on the lookup subworkflow. A separate `jaleco_memory` credential can write only in its own schema. The agent and Chat Memory Manager share a Postgres Chat Memory node with key `jaleco:<sessionId>` and a six-interaction agent window. The context resolver reads only the six most recent human turns for identifier resolution. An explicit ID overrides history. Multiple IDs in the current turn, or in the latest relevant human turn, require clarification. The migration runs on both new and existing volumes.

## Tools and design decisions

| Operation | When to use it and required parameters | Restrictions |
| --- | --- | --- |
| `consultar_pedido` | With a single order ID resolved for the current turn, retrieve one row using the T2 parameterized query in an internal subworkflow. | Bind `orderId` from the validated context. The tool skips SQL when there is no authorized candidate. Use synthetic data and authorized fields only. Reject bulk order listings, writes, and SQL supplied by the model. |
| `consultar_politica` | Given the normalized category and effective-date context, retrieve the applicable policy. | Read-only. Do not invent exceptions or substitute text from the chat for the policy rule. |
| `evaluar_solicitud` | Given the retrieved order and policy, calculate the outcome using the calendar, cutoff date, and evidence fields. | Use deterministic code and set test dates outside the chat. The structured result determines the decision returned to the user. |
| `radicar_caso` | Call through the write webhook with `sessionId`, `draftId`, and explicit boolean confirmation. | Reject case creation through free-form chat. Do not accept draft fields modified by the client. |

In T3, the agent classifies the request and decides whether a follow-up refers to the historical candidate. An explicit current ID requires a tool call. n8n validates the single-key category object and uses `sin_clasificar` for invalid values. It builds the Spanish response and the evidence from the tool observation for the authorized ID. Intermediate steps stay internal. T4 will determine policy outcomes from structured source data. T5 will store immutable, expiring drafts and will use the draft ID as an idempotency key while enforcing session ownership.

The OpenRouter node is the single place to set the model and its generation parameters. T3 pins Nemotron with temperature 0, a 1,024-token output limit, an 18-second provider timeout, and zero automatic retries. The agent runs up to three iterations. Compare a future model with the same contract tests and fresh sessions.

## HTTP contract

Both endpoints accept `Content-Type: application/json`. `sessionId` is a UUID that stays the same throughout the conversation. Streamlit generates another UUID for each new session. The Streamlit server sends the Header Auth key as `X-Jaleco-Key`. Both published webhooks require this credential.

### Conversation

`POST /webhook/jaleco-chat`

```json
{"sessionId":"9e765fc1-5868-4413-a916-6dc01cda975a","chatInput":"Mi pedido JS-104 llegó incompleto"}
```

`chatInput` accepts 1–2000 characters after trimming whitespace. A successful request returns HTTP `200` with the following body.

```json
{
  "output": "El pedido JS-104 corresponde a Kit de bandas elásticas y se entregó el 2026-11-17. Identifiqué el motivo como pedido incompleto.",
  "evidence": [{
    "source": "pedidos",
    "recordId": "JS-104",
    "data": {
      "orderId": "JS-104",
      "sku": "KIT-04",
      "productName": "Kit de bandas elásticas",
      "channel": "online",
      "deliveredOn": "2026-11-17",
      "warrantyMonths": 12,
      "requiresSerial": false
    }
  }],
  "draft": null,
  "classification": {"category": "pedido_incompleto"}
}
```

Each item in `evidence` includes `source` and `recordId` and may include the fields used under `data`. When a draft is available, `draft` contains `draftId`, `orderId`, `category`, and `decision`. Expected outcomes are `elegible_preliminar`, `fuera_de_plazo_preliminar`, `evidencia_pendiente`, and `revision_humana`.

Successful T3 responses include `classification.category` with one of the five values in the SPEC. A turn without an unambiguous reference receives a clarification with `evidence: []`. An unknown ID receives a correction prompt with the same shape. `draft` is always `null` in T3.

### Dictamen del motor de reglas (T4)

El dictamen es el resultado preliminar del motor de reglas. Lo calcula código determinista en n8n después del agente, con el pedido validado, la política vigente y el calendario de festivos. El modelo no lo calcula, no lo ve y no puede cambiarlo: lo único suyo que entra al cálculo es `classification.category` ya validada. El motor no es una tool del agente, así que no depende de que el modelo decida llamarlo y no gasta otra petición a OpenRouter por turno. `consultar_politica` y `evaluar_solicitud` (tabla de operaciones) son pasos internos del workflow.

La respuesta de `POST /webhook/jaleco-chat` agrega el campo `assessment`. Los campos actuales se mantienen.

- `assessment` es un objeto cuando la categoría es una de las cuatro y el pedido se encontró. En cualquier otro caso es `null`.
- `evidence` conserva el pedido como primer elemento. Después agrega la política usada (`source: "politicas"`, `recordId: "<policyId>@<version>"`) y cada festivo que movió el plazo (`source: "festivos"`, `recordId: "<fecha>"`).
- `draft` sigue en `null` en T4. En T5, el borrador guarda una copia inmutable de `assessment` y `draft.decision` es `assessment.decision`. La radicación usa esa copia y no recalcula.
- `output` lo arma código a partir de `assessment`: resultado, regla con su versión y fecha límite.

Ejemplo: retracto de JS-101 evaluado el 2026-11-23.

```json
{
  "output": "El pedido JS-101 (Balón de entrenamiento) se entregó el 2026-11-13. Para retracto aplica RETRACTO_CO v1 (Ley 1480 de 2011, artículo 47): 5 días hábiles, hasta el 2026-11-23, sin contar el festivo del 2026-11-16. Con fecha 2026-11-23, la solicitud es elegible de forma preliminar.",
  "evidence": [
    {"source": "pedidos", "recordId": "JS-101", "data": {"orderId": "JS-101", "sku": "BAL-01", "productName": "Balón de entrenamiento", "channel": "online", "deliveredOn": "2026-11-13", "warrantyMonths": 12, "requiresSerial": false}},
    {"source": "politicas", "recordId": "RETRACTO_CO@1", "data": {"policyId": "RETRACTO_CO", "version": 1, "category": "retracto", "effectiveFrom": "2026-01-01",
      "rule": {"mode": "deadline", "channel": "online", "startField": "deliveredOn", "window": {"value": 5, "unit": "business_days"}, "source": "Ley 1480 de 2011, artículo 47"}}},
    {"source": "festivos", "recordId": "2026-11-16", "data": {"holidayDate": "2026-11-16", "holidayName": "Independencia de Cartagena"}}
  ],
  "draft": null,
  "classification": {"category": "retracto"},
  "assessment": {
    "decision": "elegible_preliminar",
    "reasonCode": "dentro_de_plazo",
    "category": "retracto",
    "orderId": "JS-101",
    "policyId": "RETRACTO_CO",
    "policyVersion": 1,
    "policySource": "Ley 1480 de 2011, artículo 47",
    "referenceDate": "2026-11-13",
    "assessedOn": "2026-11-23",
    "clock": "system",
    "term": {"value": 5, "unit": "business_days"},
    "deadline": "2026-11-23",
    "holidaysApplied": ["2026-11-16"],
    "missingEvidence": []
  }
}
```

| Campo de `assessment` | Tipo | Significado |
| --- | --- | --- |
| `decision` | texto | `elegible_preliminar`, `fuera_de_plazo_preliminar`, `evidencia_pendiente` o `revision_humana`. |
| `reasonCode` | texto | Motivo del resultado. Valores en la tabla de resultados. |
| `category`, `orderId` | texto | Categoría validada y pedido evaluado. |
| `policyId`, `policyVersion`, `policySource` | texto, entero, texto o `null` | Regla aplicada, su versión y la norma o política que cita (`rule.source`). |
| `referenceDate` | fecha | Fecha de referencia: desde ella se cuenta el plazo. Sale de `rule.startField`; si la regla no lo define, de `deliveredOn`. |
| `assessedOn` | fecha | Fecha de evaluación: hoy en America/Bogota, o la fecha fija de una prueba. |
| `clock` | texto | `system` si la fecha salió del reloj del servidor; `fixed` si se fijó fuera del chat. |
| `term` | objeto o `null` | Plazo de la regla, `{value, unit}`, con `unit` en `business_days`, `calendar_days` o `months`. |
| `deadline` | fecha o `null` | Último día del plazo, inclusive. |
| `holidaysApplied` | lista de fechas | Festivos entre semana que cayeron dentro de la ventana y corrieron el plazo. |
| `missingEvidence` | lista | Soportes que exige la regla y faltan. En T4 solo existe `serial`. |

Las fechas van en formato `YYYY-MM-DD`. Las pruebas verifican estas invariantes:

- `term` y `deadline` tienen valor solo cuando `decision` es `elegible_preliminar`, `fuera_de_plazo_preliminar` o `evidencia_pendiente`.
- `missingEvidence` tiene elementos solo cuando `decision` es `evidencia_pendiente`.
- `holidaysApplied` tiene fechas solo cuando `term.unit` es `business_days`.
- `policyId`, `policyVersion` y `referenceDate` son `null` solo con `sin_politica_vigente`. `referenceDate` también puede ser `null` con `datos_incompletos`.

#### Cálculo

1. Política: la de la categoría con el mayor `effective_from` que sea menor o igual al `deliveredOn` del pedido, es decir, la versión vigente cuando el cliente recibió el producto.
2. Días hábiles: lunes a viernes que no estén en `jaleco.festivos`. El conteo empieza el día siguiente a `referenceDate` y `deadline` es el día hábil número N.
3. Días calendario: `deadline` es `referenceDate` más N días.
4. Garantía (`order_warranty`): `deadline` es `referenceDate` más `warrantyMonths` meses. Si ese día no existe en el mes de llegada, se usa el último día de ese mes.
5. Los plazos son inclusivos: la solicitud está en plazo si `assessedOn` es menor o igual a `deadline`.
6. `assessedOn` nunca viene del cliente ni del modelo. En producción es hoy en America/Bogota (`clock: "system"`). Las pruebas pasan la fecha a la función de evaluación (`clock: "fixed"`).
7. Gana la primera condición que se cumpla, en el orden de esta tabla.

| Orden | `reasonCode` | `decision` | Cuándo |
| --- | --- | --- | --- |
| 1 | `sin_politica_vigente` | `revision_humana` | No hay una versión de la política vigente en la fecha de entrega. |
| 2 | `datos_incompletos` | `revision_humana` | La regla tiene un `mode` desconocido o falta un dato que exige: fecha de inicio, ventana o meses de garantía. |
| 3 | `fecha_inconsistente` | `revision_humana` | `assessedOn` es anterior a `referenceDate`. |
| 4 | `politica_revision_humana` | `revision_humana` | La regla es `human_review`, como en pedido incompleto. |
| 5 | `canal_no_aplica` | `revision_humana` | La regla exige otro canal, como el retracto de una compra en tienda. |
| 6 | `plazo_vencido` | `fuera_de_plazo_preliminar` | `assessedOn` es posterior a `deadline`. |
| 7 | `soporte_faltante` | `evidencia_pendiente` | En plazo, pero la regla exige un soporte (`serialField` en `true`). |
| 8 | `dentro_de_plazo` | `elegible_preliminar` | En plazo y sin soportes faltantes. |

El sistema no extrae el serial del mensaje, así que un pedido con `requiresSerial: true` en plazo siempre queda en `evidencia_pendiente` y soporte pide el serial. Ningún resultado rechaza un caso: lo que no es elegible pasa a soporte.

#### Casos de referencia

La pista C calculó estos resultados a mano y con un script independiente del motor. La prueba de T4 debe reproducirlos con la fecha fija de cada fila, los pedidos y políticas del seed y un calendario con 2026-11-02, 2026-11-16, 2026-12-08 y 2026-12-25. JS-900 (online, entregado el 2025-12-20) y JS-901 (online, entregado el 2026-08-31, 6 meses de garantía, sin serial) son pedidos sintéticos que solo existen en la prueba.

| ID | Caso | Categoría · pedido · `assessedOn` | Resultado esperado |
| --- | --- | --- | --- |
| R1 | Retracto el último día, con festivo | `retracto` · JS-101 · 2026-11-23 | `elegible_preliminar` · `deadline` 2026-11-23 · festivo 2026-11-16 |
| R2 | Retracto un día tarde | `retracto` · JS-101 · 2026-11-24 | `fuera_de_plazo_preliminar` · `deadline` 2026-11-23 |
| R3 | Fin de semana sin festivo | `retracto` · JS-104 · 2026-11-24 | `elegible_preliminar` · `deadline` 2026-11-24 |
| R4 | Retracto de compra en tienda | `retracto` · JS-103 · 2026-11-18 | `revision_humana` · `canal_no_aplica` |
| R5 | Cambio de talla vencido | `cambio_talla` · JS-103 · 2026-12-15 | `fuera_de_plazo_preliminar` · `deadline` 2026-12-14 |
| R6 | El mismo pedido y fecha como defecto | `defecto` · JS-103 · 2026-12-15 | `elegible_preliminar` · `deadline` 2027-05-14 |
| R7 | Defecto con serial | `defecto` · JS-102 · 2026-11-28 | `evidencia_pendiente` · `deadline` 2027-11-12 · falta `serial` |
| R8 | Pedido incompleto | `pedido_incompleto` · JS-104 · 2026-11-28 | `revision_humana` · `politica_revision_humana` |
| R9 | Evaluación antes de la entrega | `retracto` · JS-104 · 2026-11-16 | `revision_humana` · `fecha_inconsistente` |
| R10 | Sin política vigente | `retracto` · JS-900 · 2025-12-22 | `revision_humana` · `sin_politica_vigente` |
| R11 | Garantía que vence a fin de mes | `defecto` · JS-901 · 2027-02-28 | `elegible_preliminar` · `deadline` 2027-02-28 |
| R12 | Cambio de talla el último día, domingo | `cambio_talla` · JS-101 · 2026-12-13 | `elegible_preliminar` · `deadline` 2026-12-13 |

Sin el festivo del 16 de noviembre, el plazo de R1 vencería el 2026-11-20. Con el reloj del sistema, una demo el 2 de diciembre muestra los cuatro resultados con el seed: retracto de JS-101 fuera de plazo con el festivo visible, cambio de talla de JS-103 elegible hasta el 2026-12-14, defecto de JS-102 con evidencia pendiente e incompleto de JS-104 en revisión humana. Un retracto elegible en vivo exige un pedido entregado en los cinco días hábiles anteriores a la demo, o fijar la fecha en el servidor. n8n 2.x bloquea `$env` en los nodos Code por defecto (`N8N_BLOCK_ENV_ACCESS_IN_NODE=true`), así que esa opción exige cambiar esa variable o leer la fecha desde PostgreSQL.

#### Implementación y datos

- Después de validar la categoría y el pedido, un nodo PostgreSQL con `jaleco_reader` lee con una consulta parametrizada la política vigente y los festivos posteriores a la entrega. Luego un nodo Code evalúa. Si la lectura falla, la respuesta es `503 DATA_SOURCE_UNAVAILABLE`. No hace falta ningún nodo fuera de los ya justificados.
- La evaluación es una función pura que recibe `{category, order, policy, holidays, assessedOn}`. Así las pruebas la llaman con fecha fija, como `t3-contract.test.cjs` ya ejecuta los nodos Code.
- Las fechas se calculan como días civiles en UTC (`Date.UTC`, `getUTCDay()`), sin usar la zona del proceso. Con `TZ=America/Bogota`, `new Date('2026-11-13').getDay()` devuelve jueves; con el proceso en UTC, `new Date()` cae en el día siguiente entre las 7 p. m. y la medianoche. Solo "hoy" se toma en America/Bogota, de forma explícita, por ejemplo con `Intl.DateTimeFormat('en-CA', {timeZone: 'America/Bogota'})`.
- `jaleco.festivos` debe incluir 2026-11-02, 2026-12-08 y 2026-12-25, además del 2026-11-16. El calendario de prueba cubre noviembre y diciembre de 2026; fuera de ese rango no está verificado.
- `GARANTIA_JALECO` e `INCOMPLETO_JALECO` no traen `source`. Se propone "Ley 1480 de 2011, artículos 7 a 11" y "Política comercial ficticia de Jaleco" para que el dictamen cite su base.
- Supuesto de diseño: los sábados no son hábiles. Las fuentes consultadas hablan de los cinco días hábiles siguientes a la entrega, pero no precisan los sábados. Es una regla de la política, no una interpretación legal, y los casos dudosos van a revisión humana.
- CA-04 decía "Tests can fix the reference time", que se confunde con la fecha de referencia (inicio del conteo). Se cambió por "Tests can fix the assessment date".

#### Impacto por pista

- A (n8n): lectura de política y festivos, nodo de evaluación, `output` desde `assessment`, los datos de arriba y una prueba de T4 con R1–R12. En `t3-contract.test.cjs`, la aserción sobre `evidence` debe filtrar `source === "pedidos"`, porque ahora también llegan la política y los festivos.
- B (Streamlit): mostrar `assessment` (resultado, regla y versión, fechas, festivos y soportes faltantes) sin recalcular nada. `DECISIONS` ya tiene los textos. Mientras tanto, el ejemplo de arriba sirve como respuesta simulada.
- C (evaluación): R1–R12 son el oráculo de CA-04. El corpus de CA-01 mide solo `classification.category` y no depende del dictamen.

### Case filing

`POST /webhook/jaleco-radicar`

```json
{"sessionId":"9e765fc1-5868-4413-a916-6dc01cda975a","draftId":"630a57b4-dd5a-491b-901b-67124ea2c474","confirmed":true}
```

The endpoint returns `201` when it creates a case and `200` when it retrieves an existing case for the same draft. Both responses include `output` and `case`. The `case` object contains `caseId`, `orderId`, `category`, `decision`, and an ISO 8601 `createdAt` timestamp.

Through T3, the endpoint validates the request and returns `503 PERSISTENCE_UNAVAILABLE` for a valid confirmation. Case creation and retries are implemented in T5.

### Errors

Application error responses include Spanish text in `output` and a diagnostic `error.code`. They use `400` for invalid input or missing explicit confirmation, `404` for an inaccessible or expired unfiled draft once filing is available, and `503` for unavailable dependencies. T3 distinguishes `MEMORY_UNAVAILABLE`, `AGENT_UNAVAILABLE`, and `DATA_SOURCE_UNAVAILABLE`. A missing required tool call is an agent failure. An invalid observation from the lookup tool is a source failure. Native n8n Header Auth returns `403` for a missing or wrong key before workflow execution and may return plain text. The client handles responses outside the application schema.

## Risks and checks

- Date interpretation. Use `America/Bogota`, version the calendar, and test inclusive boundaries. Record the dates observed in the evidence.
- Uncertain classification or ambiguous conditions. Ask for clarification, abstain, or refer the case for human review. Classification alone cannot authorize an action.
- Provider or database failure. Log the failure and return an error in Spanish. A filing retry reuses the same `draftId`.
- Changing dependencies. Pin the verified n8n version and record the model and rule version before the rehearsal. Store secrets in n8n credentials or local environment variables.
- Information exposure. Use synthetic data and omit credentials, personal data, and internal model text from exported evidence.
