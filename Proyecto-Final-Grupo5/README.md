# Jaleco Sports · Agente de postventa

Proyecto final de Procesamiento de Lenguaje Natural · Grupo 5 · UNAL Manizales.

Jaleco Sports es una tienda ficticia de artículos deportivos. El agente transforma un reclamo redactado en español en una solicitud estructurada, consulta el pedido, explica la regla aplicable y permite radicar el caso con confirmación explícita.

## Archivos de la entrega

```text
Proyecto-Final-Grupo5/
├── README.md
├── SPEC.md
├── PLAN.md
├── TASKS.md
├── AGENTS.md
├── Presentacion.pdf
├── Presentacion.tex
├── compose.yaml
├── .env.example
├── n8n/
│   ├── workflow.json
│   ├── consultar-pedido.json
│   └── db/
│       ├── init.sql
│       ├── 002-chat-memory.sql
│       ├── 003-t4-datos.sql
│       └── 004-t5-radicacion.sql
├── app/
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── skills/
│   ├── reglas-postventa/SKILL.md
│   └── contrato-radicacion/SKILL.md
└── evidencias/
```

[SPEC.md](SPEC.md) define qué se evalúa. [PLAN.md](PLAN.md) fija las interfaces y el diseño. [TASKS.md](TASKS.md) registra qué se ha verificado y qué falta.

## Ejecutar el agente en local

Use [Docker Engine para Ubuntu](https://docs.docker.com/engine/install/ubuntu/) con el complemento Compose. En Windows, ejecute estos pasos desde Ubuntu en WSL y mantenga abierta esa terminal mientras use los servicios. Compruebe el daemon con `sudo docker version` y el complemento con `sudo docker compose version`.

1. Prepare la configuración fuera de Git y OneDrive. Para una instalación nueva, genere los secretos desde Ubuntu con el siguiente bloque. Si conserva un volumen de n8n anterior, use su clave de cifrado existente.

   ```sh
   (
     set -euC
     umask 077
     config="$HOME/.config/jaleco/t4"
     install -d -m 700 "$config"
     openssl rand -hex 32 | tr -d '\n' > "$config/n8n-encryption-key"
     {
       for secret in POSTGRES_PASSWORD JALECO_READER_PASSWORD JALECO_MEMORY_PASSWORD JALECO_DRAFT_PASSWORD JALECO_FILING_PASSWORD N8N_WEBHOOK_KEY; do
         printf '%s=%s\n' "$secret" "$(openssl rand -hex 32)"
       done
       printf 'JALECO_N8N_KEY_FILE=%s\n' "$config/n8n-encryption-key"
     } > "$config/compose.env"
   )
   ```
2. Valide y levante la pila.

   ```sh
   jaleco() { sudo docker compose --env-file "$HOME/.config/jaleco/t4/compose.env" -p jaleco-t4 "$@"; }
   jaleco config --quiet
   jaleco up -d --build --wait
   jaleco ps
   ```

3. Para actualizar un volumen existente, use su nombre de proyecto Compose y conserve sus contraseñas y clave de cifrado. Agregue `JALECO_DRAFT_PASSWORD` y `JALECO_FILING_PASSWORD` al archivo privado si todavía faltan, cada una con un valor generado con `openssl rand -hex 32`. Hágalo antes de levantar la pila para que PostgreSQL reciba ambas variables. En un volumen vacío, PostgreSQL ejecuta las migraciones al inicializar. En uno existente, aplique las pendientes en orden.

   ```sh
   jaleco exec -T postgres psql -U postgres -d jaleco -f /docker-entrypoint-initdb.d/02-chat-memory.sql
   jaleco exec -T postgres psql -U postgres -d jaleco -f /docker-entrypoint-initdb.d/03-t4-datos.sql
   jaleco exec -T postgres psql -U postgres -d jaleco -f /docker-entrypoint-initdb.d/04-t5-radicacion.sql
   ```

4. Abra el editor local de n8n en `http://localhost:5678`. Cree la cuenta de propietario si es una instalación nueva. Importe `n8n/consultar-pedido.json`, vincule su nodo de PostgreSQL a `jaleco_reader` y publique primero ese subworkflow.
5. Importe `n8n/workflow.json`. Si actualiza una instalación de T2, guarde la versión anterior y actualice el workflow principal existente para conservar las rutas. Seleccione el subworkflow publicado en **consultar_pedido**. Asigne la misma credencial **Header Auth** a **Webhook chat** y **Webhook radicación**, con la cabecera `X-Jaleco-Key` y el valor de `N8N_WEBHOOK_KEY`.
6. Asocie **Postgres Chat Memory** a `jaleco_memory` y **Leer política y festivos** a `jaleco_reader`. Vincule **Guardar borrador** a `jaleco_draft` con `JALECO_DRAFT_PASSWORD` y **Radicar caso** a `jaleco_filer` con `JALECO_FILING_PASSWORD`. Todas son credenciales PostgreSQL con host `postgres`, puerto `5432`, base `jaleco` y SSL deshabilitado en la red interna.
7. Cree **Jaleco OpenRouter** como credencial OpenRouter. Pegue la clave directamente en **API Key** en el editor local y vincule la credencial a **OpenRouter Chat Model**. El export fija `google/gemini-3.1-flash-lite` con temperatura cero. Publique el workflow principal.
8. Abra Streamlit en `http://localhost:8501`. Envíe «Quiero devolver el pedido JS-101 porque cambié de opinión» y luego «¿Qué día lo recibí?». La evidencia de ambos turnos debe mostrar `JS-101` y `2026-11-13`. Pulse **Nueva conversación** y repita la segunda pregunta. Streamlit debe pedir el ID. El panel **Evidencia · respuesta cruda** también muestra `classification.category`.

`jaleco stop` detiene los servicios y conserva sus volúmenes. Si los puertos de ejemplo están ocupados, use `N8N_HOST_PORT=15678` y `STREAMLIT_HOST_PORT=18501` en el archivo privado y ajuste las direcciones locales de los ejemplos. Los puertos de ambos servicios están ligados a loopback. PostgreSQL queda en la red interna compartida con n8n.

Para trabajar únicamente en la interfaz, instale `app/requirements.txt` y ejecute `python -m streamlit run app/app.py`. Configure `N8N_BASE_URL` y `N8N_WEBHOOK_KEY` en el entorno del proceso de Streamlit. Con Compose, Streamlit llama a `http://n8n:5678`.

## Verificar T3

Desde la carpeta del proyecto, use Node.js 22 o posterior para ejecutar las comprobaciones del contrato. El primer comando verifica localmente la resolución de IDs y la construcción de la respuesta. El segundo añade nueve pruebas de desarrollo contra el webhook publicado y consume llamadas del modelo configurado.

```sh
node --test n8n/tests/t3-contract.test.cjs
JALECO_T3_URL=http://127.0.0.1:5678/webhook/jaleco-chat \
  node --env-file="$HOME/.config/jaleco/t4/compose.env" --test n8n/tests/t3-contract.test.cjs
```

Use los mismos casos al cambiar de modelo. La prueba genera sesiones nuevas para cada corrida y los ejemplos de desarrollo son independientes del corpus reservado para T6.

## Verificar T4

El nodo **Evaluar solicitud** implementa el contrato de `PLAN.md`. Las pruebas locales comparan R1–R12 con un oráculo independiente. Requieren Node.js 22 y Python 3.

```sh
node --test n8n/tests/t3-contract.test.cjs n8n/tests/t4-reglas.test.cjs
```

Para capturar el recorrido de n8n, use una clave de webhook desechable y `JALECO_SAVE_SUCCESS=all` en el archivo privado. Agregue `JALECO_SAVE_ERROR=all` para guardar también las ejecuciones que fallen. Las respuestas 503 que el workflow maneja (agente, memoria, políticas o persistencia) no hacen fallar la ejecución, así que quedan guardadas con `JALECO_SAVE_SUCCESS=all`. Recree n8n antes de la prueba. Conserve el JSON público y la evidencia saneada de los nodos de lectura y evaluación. Luego quite esas variables, sustituya la clave en la credencial Header Auth y en la configuración de Streamlit, y recree los servicios.

## Verificar T5

Tras un dictamen en Streamlit, pulse **Radicar caso** con la casilla desmarcada y compruebe que aparece la advertencia. Marque la confirmación, vuelva a enviar y descargue la constancia. El formulario aparece para los cuatro resultados preliminares.

La suite de radicación modifica datos sintéticos para probar el vencimiento y la concurrencia. Use una pila aislada llamada `jaleco-t5-check` con `N8N_HOST_PORT=35678` y `STREAMLIT_HOST_PORT=38501` y su propio archivo privado. Configure credenciales y publique los workflows como arriba. Ejecute las pruebas secuencialmente porque comparten la base de prueba.

```sh
sudo env JALECO_T3_URL=http://127.0.0.1:35678/webhook/jaleco-chat \
  JALECO_T5_URL=http://127.0.0.1:35678 \
  node --env-file="$HOME/.config/jaleco/t5-check/compose.env" --test --test-concurrency=1 \
  n8n/tests/t3-contract.test.cjs n8n/tests/t4-reglas.test.cjs n8n/tests/t5-radicacion.test.cjs
```

Para repetir la prueba del formulario en la misma pila, ejecute AppTest dentro del contenedor de Streamlit. El script comprueba que la casilla desmarcada produce cero solicitudes y simula que el cliente pierde la primera respuesta de radicación. Genera la constancia del caso recuperado en `/tmp/t5-constancia.pdf` dentro del contenedor.

```sh
sudo docker exec -i jaleco-t5-check-streamlit-1 python - < app/tests/verificar_radicacion.py
```

## Preparar la evaluación CA-01 de T6

Ejecute el corpus reservado después de verificar la suite completa y AppTest con Gemini. Identifique el commit que contiene el workflow publicado. Si los exports locales tienen cambios sin commit, consolide primero la versión probada para que el informe identifique el código correcto.

```sh
commit="$(git rev-parse HEAD)"
salida="$(mktemp -d "$PWD/evidencias/t6-ca01.XXXXXX")"
args=(--url http://127.0.0.1:35678/webhook/jaleco-chat
      --env-file "$HOME/.config/jaleco/t5-check/compose.env"
      --modelo google/gemini-3.1-flash-lite --commit "$commit"
      --salida "$salida")
python3 eval/evaluar_ca01.py "${args[@]}" --max 3
# Revise la salud del servicio y el consumo antes de completar la corrida.
python3 eval/evaluar_ca01.py "${args[@]}" --reanudar
```

Para reanudar, conserve la carpeta de salida, el commit, el modelo, el prompt y el workflow publicado. El informe principal conserva el primer intento de cada ID y reporta las recuperaciones por separado. Inicie una carpeta nueva si cambia la configuración evaluada.

## Demostración prevista

Describir un reclamo, completar el pedido en un segundo turno y comprobar que una sesión nueva requiere identificarlo de nuevo. Mostrar la evidencia del pedido y la evaluación del plazo, intentar radicar sin marcar la casilla y confirmar. Verificar el registro y descargar su constancia.

Antes del ensayo y de la demo, active `JALECO_SAVE_SUCCESS=all` y `JALECO_SAVE_ERROR=all` con una clave de webhook desechable y recree los servicios. Así **Executions** muestra la consulta del pedido y la evaluación de cada turno. Al terminar, quite ambas variables y cambie la clave como se indica en "Verificar T4".

El [material de las Clases 10 y 11](https://github.com/UN-GCPDS/ProcesamientoLenguajeNatural) explica el patrón de referencia. Las [evidencias T0](evidencias/) corresponden al arranque del entorno del curso. La [presentación inicial](Presentacion.pdf) distingue ese avance de la evaluación pendiente.

Para regenerar la presentación desde esta carpeta con LaTeX instalado, ejecute `pdflatex Presentacion.tex`.
