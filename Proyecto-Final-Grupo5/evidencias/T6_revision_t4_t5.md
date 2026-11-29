# T6 · Revisión independiente de T4 y T5

Revisión del 28 de noviembre de 2026 sobre `develop` en `202c553`, hecha por la pista C sin acceso a la pila de Leon y sin llamadas al modelo. Aplican CA-03 a CA-07. Los pedidos, fechas y radicados son sintéticos.

| Comprobación | Resultado observado |
| --- | --- |
| `node --test --test-concurrency=1 n8n/tests/t3-contract.test.cjs n8n/tests/t4-reglas.test.cjs n8n/tests/t5-radicacion.test.cjs` sin webhook | 15 aprobadas, 0 fallos y 3 omitidas. Las omitidas necesitan los webhooks publicados. Coincide con la preverificación de `T5_radicacion.md`. |
| Motor de **Evaluar solicitud** contra `eval/oraculo_t4.py` | Antes de este cambio: 17 776 de 18 264 evaluaciones iguales. Las 488 diferencias eran retractos de JS-901, que el motor manda a revisión humana por falta de cobertura del calendario (CA-04). Con la regla de cobertura en el oráculo: 39 572 de 39 572 iguales, de diciembre de 2025 a diciembre de 2027, en las cuatro categorías, con los seis pedidos de prueba y siete entregas sintéticas en los bordes del calendario. |
| Migraciones en PostgreSQL 16 vacío | `init.sql`, `002`, `003` y `004` aplicaron sin error, y `002` a `004` aplicaron otra vez sin error. Quedaron los festivos 2026-11-02, 2026-11-16, 2026-12-08 y 2026-12-25, y ninguna política sin `source`. |
| Funciones de radicación | `radicar_caso` devolvió `created`, luego `existing` para la misma sesión y `unavailable` desde otra sesión. Quedó una sola fila. `jaleco_draft`, `jaleco_filer` y `jaleco_reader` no pudieron leer `casos`, y `jaleco_filer` no pudo insertar directamente. |
| Secretos y exports | Ningún secreto en los cambios de `d717e7b` a `202c553`. Los dos exports de n8n no traen credenciales. Las constancias PDF solo tienen datos sintéticos. |
| Separación del corpus de CA-01 | Ningún fragmento de seis palabras del corpus aparece en el prompt del agente ni en las pruebas de T3, T4 y T5. |
| Demo con la fecha del 2 de diciembre | Con el seed salen los cuatro resultados: retracto de JS-101 fuera de plazo con el festivo del 16/11, cambio de talla de JS-103 elegible hasta el 14/12, defecto de JS-102 con serial pendiente e incompleto de JS-104 en revisión humana. |

## Ajustes incluidos en este cambio

- `eval/oraculo_t4.py` modela la cobertura del calendario (del 2026-11-01 al 2026-12-31). R1–R12 no cambian.
- `PLAN.md` registra por qué el workflow usa Gemini, su costo y cómo controlar el saldo de OpenRouter.
- `compose.yaml`, `.env.example`, `README.md` y `PLAN.md` permiten guardar las ejecuciones en el ensayo y en la demo con `JALECO_SAVE_SUCCESS=all` y `JALECO_SAVE_ERROR=all`. Los valores por defecto siguen en `none`. `docker compose config` con valores de prueba resolvió `none` y `none` sin las variables, y `all` y `all` con ellas.
- La constancia muestra la fecha de radicación en hora de Colombia. Con `createdAt` igual a `2026-11-28T21:31:29.367Z`, el PDF generado con fpdf2 2.9.0 dice `2026-11-28 16:31:29 (hora de Colombia, UTC-5)`.

## Pendiente de verificar en vivo

- Que **Executions** muestre la consulta del pedido y la evaluación con las dos variables en `all` (CA-03).
- La falla de JS-102 desde Streamlit que registra `T4_reglas_evidencia.md`. El workflow responde `503 AGENT_UNAVAILABLE` si falla el proveedor o si el agente no llama `consultar_pedido` con un ID explícito. Ambas ejecuciones terminan sin error, así que se ven con `JALECO_SAVE_SUCCESS=all`.
- La constancia descargada desde Streamlit con la fecha en hora de Colombia.

## Decisión

T4 y T5 se aceptan para la demo. Quedan abiertos los pendientes en vivo y la corrida de CA-01 de T6.
