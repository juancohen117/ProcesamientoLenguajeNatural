# T6 · Configuración de la corrida CA-01

Evaluación del 29 de noviembre de 2026 en `jaleco-t5-check`. Se comprobó que ambos workflows publicados coincidían con los exports del commit `4afbb49c75e511b00e53e92ba527f89c9a2ecccb`, al excluir las vinculaciones locales de credenciales. El prompt y el corpus quedaron fijos antes del primer turno.

| Elemento | Valor |
| --- | --- |
| Modelo | `google/gemini-3.1-flash-lite` |
| Parámetros | Temperatura 0, máximo de 1.024 tokens de salida por llamada, timeout de 18 s y cero reintentos automáticos en el nodo. |
| Entorno | n8n 2.49.8, PostgreSQL 17.12, Streamlit 1.67.0. |
| SHA-256 de `n8n/workflow.json` | `4d6e3d05e2527b01b7fbfbb45ab0a0496cc0b04a4ed4d384bd8d059bb348f642` |
| SHA-256 de `n8n/consultar-pedido.json` | `1f6f9fec2bebe6abec7db6c14612510a3dceae820ab94e1626c64fe06bb93ccf` |
| SHA-256 del corpus | `14bdc42791c1517557ce6ce39b1109bc7e515bd0f5b331d49fb26855d75d63a4` |
| SHA-256 del evaluador al ejecutar peticiones | `5b0d387e755853bf5220767cc0e8465876e36d61bf8ecf8136aba21696f9039a` |

Se ejecutó primero `--max 3`. Los tres casos iniciales devolvieron HTTP 200. Luego se usó `--reanudar` con la misma carpeta, versión y modelo. La pausa fue de seis segundos entre mensajes de la misma etapa. Se empleó una sesión nueva por caso.

El resultado principal usa el primer intento de cada caso. Antes de ejecutar el corpus se verificó con un ejemplo sintético que un 503 seguido de un 200 conserva el error inicial y registra una recuperación. La misma prueba verificó macro-F1 igual a 1 para un ejemplo perfecto con las cuatro categorías.

```sh
args=(--url http://127.0.0.1:35678/webhook/jaleco-chat
      --env-file "$HOME/.config/jaleco/t5-check/compose.env"
      --modelo google/gemini-3.1-flash-lite
      --commit 4afbb49c75e511b00e53e92ba527f89c9a2ecccb
      --salida "$HOME/.config/jaleco/t6-ca01-4afbb49")
python3 eval/evaluar_ca01.py "${args[@]}" --max 3
python3 eval/evaluar_ca01.py "${args[@]}" --reanudar
```

## Resultado y consumo

La corrida registró **40 primeros intentos en 40 sesiones distintas** y cero errores HTTP o de contrato. El macro-F1 fue **1,000** sobre los 32 casos clasificables. En los ambiguos hubo **6 derivaciones de 8**. El modelo asignó retracto a A04 («Quiero cambiar el producto»), donde el mensaje omite el motivo, y defecto a A05 («No me gustó y además vino rayado»), donde hay dos señales posibles. Estos casos quedan en el informe como límites observados de la derivación. El prompt se mantuvo fijo.

La variación observada en el consumo acumulado de la credencial de OpenRouter fue de **US$0,00690** entre la medición previa a los tres primeros turnos y la consulta posterior al cierre. La cifra corresponde a esa ventana de la credencial. [Consulta de consumo de OpenRouter](https://openrouter.ai/docs/api/api-reference/api-keys/get-current-api-key)

[Informe de métricas](T6_ca01_metricas.md) · [Registro de respuestas](T6_ca01_respuestas.jsonl)
