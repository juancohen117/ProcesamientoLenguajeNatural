# T6 · Diagnóstico y verificación de la demostración

Prueba del 29 de noviembre de 2026 sobre `4afbb49c75e511b00e53e92ba527f89c9a2ecccb`, usando Gemini 3.1 Flash-Lite, n8n 2.49.8, PostgreSQL 17.12 y Streamlit 1.67.0. Se reconstruyó Streamlit y se verificó que el archivo desplegado coincidiera con el repositorio. El workflow publicado y el export local coincidieron al excluir las vinculaciones de credenciales.

## Diagnóstico en Streamlit

Se activó el registro temporal de ejecuciones con una clave de webhook desechable. En sesiones nuevas se envió «El cronómetro JS-102 dejó de funcionar».

| Intento | Hora de Bogotá | Ejecución principal / consulta | Resultado |
| --- | --- | --- | --- |
| 1 | 13:13:38 | 111 / 112 | HTTP 200, `defecto`, pedido JS-102 y serial pendiente. |
| 2 | 13:14:04 | 113 / 114 | HTTP 200, `defecto`, pedido JS-102 y serial pendiente. |
| 3 | 13:14:13 | 115 / 116 | HTTP 200, `defecto`, pedido JS-102 y serial pendiente. |

En los tres intentos se registraron **Agente Jaleco**, **Formar respuesta verificada**, **Leer política y festivos** y **Evaluar solicitud**. Las subejecuciones 112, 114 y 116 registraron **Consultar pedido en PostgreSQL**. El 503 anterior no se reprodujo en estos tres intentos. Al terminar se restauró la retención por defecto y se retiró la clave desechable de los webhooks.

## Recorrido técnico

| Paso | Evidencia |
| --- | --- |
| Sesión A | En la ejecución 117, JS-101 produjo el plazo 2026-11-23 y el festivo 2026-11-16. La ejecución 119 recuperó el mismo pedido en el seguimiento. Las subejecuciones 118 y 120 consultaron PostgreSQL. |
| Confirmación | Con la casilla desmarcada se observaron cero llamadas de escritura. Tras marcarla, la ejecución 121 devolvió HTTP 201 y PostgreSQL pasó de 9 a 10 casos. El caso persistido fue `a19dc8a9-29a9-47ce-b3b8-ddf872338117`. |
| Constancia | Se verificaron los cinco campos del PDF contra el caso de PostgreSQL. El instante UTC `2026-11-29T18:14:29.506Z` se mostró como `2026-11-29 13:14:29 (hora de Colombia, UTC-5)`. [Constancia comprobada](T6_constancia_bogota.pdf) |
| Sesión B | El historial empezó vacío. La ejecución 122 devolvió `sin_clasificar` y solicitó un identificador de pedido. |

AppTest recorrió estos pasos en **14,71 s**. Ese tiempo comprende las interacciones de la aplicación y las llamadas reales al webhook. El ensayo oral completo se registra aparte con el [guion de la demostración](T6_guion_demo.md).
