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
