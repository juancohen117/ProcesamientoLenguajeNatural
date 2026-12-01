# PLAN · Architecture and contracts

## Architecture

Streamlit → internal n8n HTTP webhooks → agent, rules, and persistence → PostgreSQL. Streamlit, n8n, and PostgreSQL share the same deployment environment. The browser connects to Streamlit through its published port. Streamlit calls `http://n8n:5678` over the Compose network, and n8n connects to PostgreSQL using its service name.

| Component | Responsibility |
| --- | --- |
| Streamlit | Receive messages, validate format and length, keep visible history for each session, display the received JSON, present the confirmation form, and generate the PDF receipt. If attachments are enabled, the application validates them and extracts their contents. |
| n8n · Chat | Validate the contract, classify the request with the AI Agent at temperature 0, look up the authorized order, and assess the applicable policy. |
| n8n · Case filing | Validate confirmation, session ownership, and draft expiration. Create the case idempotently and return the stored record. |
| PostgreSQL | Store orders, versioned policies, the test calendar, memory, drafts, and cases. A unique constraint on `jaleco_cases.casos.draft_id` enforces idempotency. |

PostgreSQL stores Jaleco data. It supports scripted seeding and can enforce consistency and uniqueness within a transaction when case filing is added. n8n uses SQLite in its own persistent volume for workflow configuration. T2 seeds orders, policies, and a holiday calendar on an empty PostgreSQL volume. The n8n credential has read-only access to those tables. The Google Sheets credentials and the course workflow test document the T0 setup.

The contract retains `sessionId`, `chatInput`, and `output` from the course example. The Respond to Webhook node returns a JSON object with a stable schema. The interface uses that object and records the response body as evidence for the turn.

Compose binds both browser-facing ports to loopback. PostgreSQL is reachable from n8n on a separate internal network. Local secrets live outside the checkout and the n8n encryption key is mounted from a private file. The public administrative API and execution payload retention are disabled by default. For rehearsals and the live demo, `JALECO_SAVE_SUCCESS=all` and `JALECO_SAVE_ERROR=all` keep the executions so n8n can show the query performed (CA-03). Saved executions include the request headers, so the demo uses a disposable webhook key that is rotated afterwards. Streamlit reaches n8n by service name. Local setup requires attaching a Header Auth credential to both webhook nodes and a PostgreSQL credential to the lookup node before publishing.

T3 keeps the T2 reader credential on the lookup subworkflow. A separate `jaleco_memory` credential can write only in its own schema. The agent and Chat Memory Manager share a Postgres Chat Memory node with key `jaleco:<sessionId>` and a six-interaction agent window. The context resolver reads only the six most recent human turns for identifier resolution. An explicit ID overrides history. Multiple IDs in the current turn, or in the latest relevant human turn, require clarification. The migration runs on both new and existing volumes.

## Tools and design decisions

| Operation | When to use it and required parameters | Restrictions |
| --- | --- | --- |
| `consultar_pedido` | With a single order ID resolved for the current turn, retrieve one row using the T2 parameterized query in an internal subworkflow. | Bind `orderId` from the validated context. The tool skips SQL when there is no authorized candidate. Use synthetic data and authorized fields only. Reject bulk order listings, writes, and SQL supplied by the model. |
| `consultar_politica` | Given the normalized category and effective-date context, retrieve the applicable policy. | Read-only. Do not invent exceptions or substitute text from the chat for the policy rule. |
| `evaluar_solicitud` | Given the retrieved order and policy, calculate the outcome using the calendar, cutoff date, and evidence fields. | Use deterministic code and set test dates outside the chat. The structured result determines the decision returned to the user. |
| `radicar_caso` | Call through the write webhook with `sessionId`, `draftId`, and explicit boolean confirmation. | Reject case creation through free-form chat. Do not accept draft fields modified by the client. |

In T3, the agent classifies the request and decides whether a follow-up refers to the historical candidate. An explicit current ID requires a tool call. n8n validates the single-key category object and uses `sin_clasificar` for invalid values. It builds the Spanish response and the evidence from the tool observation for the authorized ID. Intermediate steps stay internal. T4 determines policy outcomes from structured source data. T5 stores immutable, expiring drafts and uses the draft ID as an idempotency key while enforcing session ownership.

For a follow-up about the same claim, the agent retains the previous valid category and calls the order lookup again. The prompt distinguishes that follow-up from a new claim or an isolated question. The OpenRouter node is the single place to set the model and its generation parameters. The workflow pins Gemini 3.1 Flash-Lite with temperature 0, a 1,024-token output limit, an 18-second provider timeout, and zero automatic retries. T4 and T5 evidence records the original Nemotron baseline. The free Nemotron endpoint returned `503 AGENT_UNAVAILABLE` during the live T5 run. OpenRouter limits `:free` models to 50 requests per day on accounts with less than US$10 in lifetime credit purchases, and the team account holds US$5 in prepaid credits. Gemini 3.1 Flash-Lite is billed at US$0.25 per million input tokens and US$1.50 per million output tokens. Check the cost per request in the OpenRouter activity log after the first CA-01 smoke run. Nemotron remains the fallback, and switching back requires rerunning the contract suite. The agent runs up to three iterations. Compare a future model with the same contract tests and fresh sessions.

### Discarded options

- Google Sheets with Simple Memory, as in the course example. Sheets has no transactions or unique constraints, so concurrent confirmations could file duplicate cases. PostgreSQL provides least-privilege roles, a unique `draft_id`, and chat memory in its own schema.
- Letting the model compute deadlines or decide eligibility. Date arithmetic in a language model is not reproducible. Deadlines and outcomes come from deterministic code that matches an independent oracle (CA-04).
- Retrieval-augmented generation (RAG). The policies are few and structured, so the workflow reads them by category and effective date. Similarity search is not needed to select a versioned rule.
- Filing from the chat. The separate filing webhook requires `draftId`, explicit `confirmed: true`, and session ownership, so no model output can create a case.

## HTTP contract

Both endpoints accept `Content-Type: application/json`. `sessionId` is a UUID that stays the same throughout the conversation. Streamlit generates another UUID for each new session. The Streamlit server sends the Header Auth key as `X-Jaleco-Key`. Both published webhooks require this credential.

### Conversation

`POST /webhook/jaleco-chat`

```json
{"sessionId":"9e765fc1-5868-4413-a916-6dc01cda975a","chatInput":"¿Cuándo recibí el pedido JS-104?"}
```

`chatInput` accepts 1–2000 characters after trimming whitespace. A successful request returns HTTP `200` with the following body.

```json
{
  "output": "El pedido JS-104 corresponde a Kit de bandas elásticas y se entregó el 2026-11-17.",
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
  "classification": {"category": "sin_clasificar"},
  "assessment": null
}
```

Each item in `evidence` includes `source` and `recordId` and may include the fields used under `data`. When a draft is available, `draft` contains `draftId`, `orderId`, `category`, and `decision`. Expected outcomes are `elegible_preliminar`, `fuera_de_plazo_preliminar`, `evidencia_pendiente`, and `revision_humana`.

Successful responses include `classification.category` with one of the five values in the SPEC. A turn without an unambiguous reference receives a clarification with `evidence: []`. An unknown ID receives a correction prompt with the same shape. `draft` is `null` whenever no assessment is available.

### Rule assessment (T4)

After validating the category and the grounded order, n8n queries PostgreSQL for policies effective on the delivery date and holiday rows after delivery. The rule node selects the most recent applicable version and computes the preliminary result. Only the validated category comes from the model.

Successful chat responses include `assessment`, which is `null` unless the category is known and the order was verified. Each turn with an assessment prepares a new draft, regardless of the preliminary decision. Evidence lists the order first, followed by the policy used (`politicas`, record ID `<policyId>@<version>`) and the holidays that shifted the deadline (`festivos`, record ID equal to the ISO date). A failed policy or calendar read returns `503 DATA_SOURCE_UNAVAILABLE`.

For example, JS-101 evaluated on 2026-11-23 returns this assessment and a draft.

```json
{
  "output": "El pedido JS-101 (Balón de entrenamiento) se entregó el 2026-11-13. Para retracto aplica RETRACTO_CO v1 (Ley 1480 de 2011, artículo 47): 5 días hábiles, hasta el 2026-11-23, sin contar el festivo del 2026-11-16. Con fecha 2026-11-23, la solicitud es elegible de forma preliminar.",
  "evidence": [
    {"source": "pedidos", "recordId": "JS-101", "data": {"orderId": "JS-101", "sku": "BAL-01", "productName": "Balón de entrenamiento", "channel": "online", "deliveredOn": "2026-11-13", "warrantyMonths": 12, "requiresSerial": false}},
    {"source": "politicas", "recordId": "RETRACTO_CO@1", "data": {"policyId": "RETRACTO_CO", "version": 1, "category": "retracto", "effectiveFrom": "2026-01-01",
      "rule": {"mode": "deadline", "channel": "online", "startField": "deliveredOn", "window": {"value": 5, "unit": "business_days"}, "source": "Ley 1480 de 2011, artículo 47"}}},
    {"source": "festivos", "recordId": "2026-11-16", "data": {"holidayDate": "2026-11-16", "holidayName": "Independencia de Cartagena"}}
  ],
  "draft": {"draftId": "630a57b4-dd5a-491b-901b-67124ea2c474", "orderId": "JS-101", "category": "retracto", "decision": "elegible_preliminar"},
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

| Field | Meaning |
| --- | --- |
| `decision`, `reasonCode` | Preliminary outcome and machine-readable explanation. |
| `category`, `orderId` | Validated category and order. |
| `policyId`, `policyVersion`, `policySource` | Policy identifier, positive integer version and optional citation. Missing policy fields are `null`. |
| `referenceDate`, `assessedOn`, `clock` | ISO civil dates. The reference date comes from `rule.startField` or `deliveredOn`. It is `null` if unavailable. `clock` is `system` for the Bogota server date and `fixed` for unit tests. |
| `term`, `deadline` | `{value, unit}` and the inclusive ISO deadline. Supported units are `business_days`, `calendar_days` and `months`. Both fields are `null` for human review. |
| `holidaysApplied`, `missingEvidence` | Arrays. Holidays appear when they shift a business-day deadline. `serial` is the only evidence requirement in T4 and appears only for `evidencia_pendiente`. |

#### Evaluation

- Start the business-day count on the day after the reference date. Skip Saturdays, Sundays and dates in `jaleco.festivos`. The verified calendar covers 2026-11-01 through 2026-12-31 inclusive. Refer the claim to human review if the count needs a date outside that coverage.
- For calendar days, add civil days. For warranty months, keep the day of the month where possible and otherwise use the last day of the destination month. A request on its deadline is on time.
- Arithmetic uses UTC civil days. The runtime obtains the evaluation date in `America/Bogota`. Only the pure function takes a fixed date for tests. Client input and model output cannot override the date.
- Saturday exclusion and the serial requirement are prototype policy assumptions. The seeded cases are synthetic and all results are preliminary.

| Order | `reasonCode` | `decision` | Condition |
| --- | --- | --- | --- |
| 1 | `sin_politica_vigente` | `revision_humana` | No category policy is effective on delivery. |
| 2 | `datos_incompletos` | `revision_humana` | A mode or required input is invalid, or the deadline calculation lacks calendar coverage. |
| 3 | `fecha_inconsistente` | `revision_humana` | Assessment precedes the reference date. |
| 4 | `politica_revision_humana` | `revision_humana` | The policy routes the request to support. |
| 5 | `canal_no_aplica` | `revision_humana` | The deadline policy requires a different sales channel. |
| 6 | `plazo_vencido` | `fuera_de_plazo_preliminar` | Assessment falls after the deadline. |
| 7 | `soporte_faltante` | `evidencia_pendiente` | The request is on time and requires a serial number. |
| 8 | `dentro_de_plazo` | `elegible_preliminar` | The request is on time and has no pending evidence. |

Invalid rule inputs are checked before comparing dates. Missing calendar coverage is detected during deadline calculation, after the channel and human-review checks.

#### Reference cases

The independent oracle in `eval/oraculo_t4.py` supplies the expected results. JS-900 and JS-901 are test fixtures. Streamlit displays the server assessment and raw response. T5 copies the assessment and evidence into the immutable draft and reuses the stored decision when filing.

| ID | Category and order | Evaluation date | Expected result |
| --- | --- | --- | --- |
| R1 | Withdrawal, JS-101 | 2026-11-23 | On time, deadline 2026-11-23 with the 2026-11-16 holiday. |
| R2 | Withdrawal, JS-101 | 2026-11-24 | Late, deadline 2026-11-23. |
| R3 | Withdrawal, JS-104 | 2026-11-24 | On time, deadline 2026-11-24 after a weekend. |
| R4 | Withdrawal, JS-103 | 2026-11-18 | Human review, in-store purchase. |
| R5 | Size exchange, JS-103 | 2026-12-15 | Late, deadline 2026-12-14. |
| R6 | Defect, JS-103 | 2026-12-15 | On time, warranty deadline 2027-05-14. |
| R7 | Defect, JS-102 | 2026-11-28 | Serial pending, deadline 2027-11-12. |
| R8 | Incomplete order, JS-104 | 2026-11-28 | Human review under store policy. |
| R9 | Withdrawal, JS-104 | 2026-11-16 | Human review, assessment precedes delivery. |
| R10 | Withdrawal, JS-900 | 2025-12-22 | Human review, no effective policy. |
| R11 | Defect, JS-901 | 2027-02-28 | On time after month-end adjustment. |
| R12 | Size exchange, JS-101 | 2026-12-13 | On time on the Sunday deadline. |

### Case filing

`POST /webhook/jaleco-radicar`

```json
{"sessionId":"9e765fc1-5868-4413-a916-6dc01cda975a","draftId":"630a57b4-dd5a-491b-901b-67124ea2c474","confirmed":true}
```

The endpoint returns `201` when it creates a case and `200` when it retrieves an existing case for the same draft. Both responses include `output` and `case`. The `case` object contains `caseId`, `orderId`, `category`, `decision`, and an ISO 8601 `createdAt` timestamp.

The webhook requires valid UUIDs and a literal boolean `confirmed: true`. All case fields come from the stored draft and case rows. Extra body fields cannot override them. Request validation precedes database access.

The chat creates one draft per assessed turn. Each draft holds the grounded assessment and evidence and allows a first filing within 30 minutes on the database clock. Filing locks the draft scoped to the session, returns any existing case first, then checks the expiry and inserts in the same transaction. An identical retry by the original session returns the stored case after expiry. Another session gets the same `404 DRAFT_UNAVAILABLE` as a missing or expired unfiled draft. A separate draft requires a separate confirmation.

The roles `jaleco_draft` and `jaleco_filer` can each execute only their designated function in `jaleco_cases`. Neither role has direct access to the tables. The functions are owned by a no-login role. The filing webhook makes no model calls.

### Errors

Application error responses include Spanish text in `output` and a diagnostic `error.code`. They use `400` for invalid input or missing explicit confirmation, `404 DRAFT_UNAVAILABLE` for an inaccessible or expired unfiled draft, and `503` for unavailable dependencies. Draft preparation and filing report `503 PERSISTENCE_UNAVAILABLE` for database errors. T3 distinguishes `MEMORY_UNAVAILABLE`, `AGENT_UNAVAILABLE`, and `DATA_SOURCE_UNAVAILABLE`. A missing required tool call is an agent failure. An invalid observation from the lookup tool is a source failure. Native n8n Header Auth returns `403` for a missing or wrong key before workflow execution and may return plain text. The client handles responses outside the application schema.

## Risks and checks

- Date interpretation. Use `America/Bogota`, version the calendar, and test inclusive boundaries. Record the dates observed in the evidence.
- Uncertain classification or ambiguous conditions. Ask for clarification, abstain, or refer the case for human review. Classification alone cannot authorize an action.
- Provider or database failure. Log the failure and return an error in Spanish. A filing retry reuses the same `draftId`.
- Changing dependencies. Pin the verified n8n version and record the model and rule version before the rehearsal. Store secrets in n8n credentials or local environment variables.
- Model cost. The paid model draws on the team's prepaid balance. Give each member who runs live tests a separate key with its own credit limit, and check the remaining balance before each run.
- Information exposure. Use synthetic data and omit credentials, personal data, and internal model text from exported evidence.
