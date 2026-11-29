# T6 · Guion de la demostración local

Demostración por pantalla compartida. El navegador muestra Streamlit en `http://localhost:38501` y el editor autenticado de n8n en `http://localhost:35678`. Streamlit llama a n8n por la red de Compose. Usar la versión de entrega y pedidos sintéticos.

| Minuto | Acción y evidencia |
| --- | --- |
| 0:00–1:15 | Presentar el problema, los usuarios y el flujo manual. |
| 1:15–3:00 | En sesión A, enviar «Quiero devolver el pedido JS-101 porque cambié de opinión». Preguntar «¿Qué día lo recibí?». Abrir el JSON y mostrar el pedido, la política y el festivo del 16 de noviembre que mueve el límite al 23. |
| 3:00–4:45 | Enviar el formulario sin marcar. Mostrar la advertencia y el conteo. Marcar la casilla, confirmar, verificar una fila adicional y abrir la constancia con la hora de Colombia. |
| 4:45–5:30 | Iniciar sesión B y repetir la pregunta de seguimiento. Mostrar que se solicita el número de pedido. |
| 5:30–7:00 | Mostrar el recorrido de los nodos y explicar el modelo, el cálculo determinista, la fuente de verdad y la escritura idempotente. |
| 7:00–8:30 | Presentar CA-01, el piloto y las limitaciones. Cerrar con los aportes del equipo y el enlace al repositorio. |

En la preparación, activar la captura de ejecuciones con una clave de webhook desechable. Abrir el panel de ejecuciones con datos sintéticos. Preparar la constancia y la evidencia saneada por si el proveedor se demora durante la defensa. Confirmar que puertos, servicios y credenciales funcionan antes de iniciar el cronómetro. Al terminar, restaurar la configuración de retención y retirar la clave temporal.

Registrar el tiempo total del ensayo con exposición, quién lo presentó, los IDs de ejecución y el ID del caso. El cronometraje técnico automatizado comprueba el flujo de la aplicación. El ensayo oral incorpora el tiempo de explicación.

## Preguntas de defensa

- **¿Qué aporta el modelo?** Interpreta el reclamo, distingue categorías y resuelve referencias de conversación. Las pruebas A/A/B comprueban qué información está disponible por sesión.
- **¿Cómo se justifica una decisión?** El JSON conserva el pedido, la política versionada y los festivos. El cálculo usa datos de PostgreSQL y una fecha de Bogotá. El oráculo reproduce los límites con fechas fijas.
- **¿Qué pasa si se confirma dos veces?** La transacción bloquea el borrador y la restricción única protege el registro. La prueba concurrente observó 201 y 200 para el mismo caso.
- **¿Qué mide el macro-F1?** El promedio de F1 de las cuatro categorías en los reclamos clasificables. La derivación de ambiguos se reporta aparte. Una sola corrida sintética y el tamaño de la muestra limitan la generalización.

## Propuesta operativa para la demo

La siguiente distribución es una propuesta complementaria
al guion general del equipo. Se confirmará durante el ensayo.

### Distribución de responsabilidades

| Tiempo | Momento | Quién opera | Quién habla |
| --- | --- | --- | --- |
| 0:00–2:00 | Memoria y cambio de sesión | Leon | William |
| 2:00–3:30 | Consulta real | Leon | Leon |
| 3:30–6:00 | Motor de reglas | Leon | Juan |
| 6:00–8:00 | Escritura sin y con confirmación | Leon | William |
| 8:00–9:00 | Constancia PDF | William | William |
| 9:00–10:00 | Margen para imprevistos | Equipo | Equipo |

### 1. Memoria y cambio de sesión

Enviar:

> Quiero devolver el pedido JS-101 porque cambié de opinión.

Después preguntar:

> ¿Qué día lo recibí?

Mostrar que el sistema conserva el identificador JS-101
y recupera la fecha de entrega del 2026-11-13.

Iniciar una conversación nueva y repetir la pregunta.
El agente debe solicitar nuevamente el número del pedido.

**Explicación:** la memoria permite recuperar el contexto
de la conversación sin mezclar información de sesiones
diferentes.

### 2. Consulta real

Abrir el panel Evidencia · respuesta cruda y mostrar
la ejecución correspondiente en n8n.

**Explicación:** el modelo utiliza una herramienta que
consulta PostgreSQL. Los datos del pedido provienen
de una fuente verificable y no del conocimiento
interno del modelo.

### 3. Motor de reglas

Mostrar tres casos utilizando conversaciones independientes:

| Pedido | Motivo | Resultado esperado |
| --- | --- | --- |
| JS-101 | Retracto | Fuera de plazo; límite 2026-11-23; festivo 2026-11-16 |
| JS-103 | Cambio de talla | Elegible preliminarmente; límite 2026-12-14 |
| JS-102 | Defecto | Evidencia pendiente; número de serie; límite 2027-11-12 |

**Explicación:** el modelo interpreta el lenguaje natural,
mientras que el motor de reglas calcula los plazos
utilizando código, políticas versionadas y datos
consultados en PostgreSQL.

### 4. Escritura sin y con confirmación

Preparar un dictamen nuevo y realizar las siguientes acciones:

1. Consultar la cantidad de casos almacenados.
2. Intentar radicar sin marcar la casilla.
3. Mostrar la advertencia y verificar que no se creó un caso.
4. Marcar la casilla y radicar.
5. Comprobar que se añadió exactamente un registro.
6. Repetir la solicitud del mismo borrador mediante el
   mecanismo acordado durante el ensayo.
7. Verificar que no se generan duplicados.

Comando para contar los casos:

    jaleco exec -T postgres psql -U postgres -d jaleco -c "SELECT count(*) FROM jaleco_cases.casos;"

Comando para consultar los registros recientes:

    jaleco exec -T postgres psql -U postgres -d jaleco -c "
    SELECT c.case_id,
           b.assessment->>'orderId' AS pedido,
           b.assessment->>'category' AS motivo,
           b.assessment->>'decision' AS resultado,
           c.created_at
    FROM jaleco_cases.casos c
    JOIN jaleco_cases.borradores b USING (draft_id)
    ORDER BY c.created_at DESC
    LIMIT 3;
    "

| Acción | Cantidad esperada de casos |
| --- | --- |
| Antes de radicar | N |
| Sin confirmación | N |
| Con confirmación | N + 1 |
| Reintento del mismo borrador | N + 1 |

La comprobación debe realizarse sin otras escrituras
simultáneas.

**Explicación:** la separación entre consulta y escritura
garantiza que el caso no se radique automáticamente.
La idempotencia evita duplicar una solicitud confirmada.

Radicar no significa aprobar automáticamente el reclamo.

### 5. Constancia PDF

Descargar y abrir la constancia generada por Streamlit.
Mostrar el radicado, el pedido, el motivo, el resultado
y la fecha de radicación.

**Explicación:** el PDF constituye el artefacto final
del proceso y permite identificar y hacer seguimiento
al caso registrado.

### Plan de contingencia

- Si aparece un error 503, repetir la consulta una vez.
- Si persiste el error, utilizar el video de respaldo.
- Mantener disponibles las capturas y la constancia PDF.
- No mostrar credenciales ni realizar cambios improvisados.

### Evidencias de respaldo

- [Memoria de conversación](T6_streamlit_04_memoria.png).
- [Aislamiento de sesiones](T6_streamlit_05_sesion_nueva.png).
- [Respuesta estructurada](T6_streamlit_06_evidencia.png).
- [Motor de reglas y festivos](T6_streamlit_07_dictamen_festivo.png).
- [Radicación sin confirmación](T6_streamlit_08_sin_casilla.png).
- [Radicación exitosa](T6_streamlit_09_radicado.png).
- [Constancia PDF](T6_constancia_demo.pdf).
- [Informe de evaluación](T6_evaluacion.md).

### Registro del ensayo y video de respaldo

| Indicador | Resultado |
| --- | --- |
| Fecha prevista | 2026-11-30 |
| Duración real | Pendiente |
| Participantes | Pendiente |
| Incidencias | Pendiente |
| Enlace del video | Pendiente |

La grabación se realizará durante el ensayo utilizando
OBS Studio y siguiendo las medidas de protección de
credenciales establecidas en el README.
