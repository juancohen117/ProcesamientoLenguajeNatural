# T4 · Motor de reglas y evidencia

Prueba del 28 de noviembre de 2026 en `grupo5/t4-reglas`, a partir de `d717e7b`. Aplican CA-03 y CA-04. La pila aislada de pruebas usó n8n 2.49.6, PostgreSQL 17.12 y un servidor compatible con OpenRouter que devolvió respuestas sintéticas. n8n ejecutó los workflows publicados y las consultas contra PostgreSQL. La configuración de entrega fija n8n 2.49.8.

| Comprobación | Resultado observado |
| --- | --- |
| `node --test n8n/tests/t3-contract.test.cjs n8n/tests/t4-reglas.test.cjs` con `JALECO_T3_URL` | 16 aprobadas, 0 omitidas. Los dictámenes R1–R12 coincidieron con el oráculo Python. La suite comprobó versiones de política, calendario incompleto y cambio de fecha en Bogotá. |
| Sesiones, grounding y controles HTTP | A/A/B recuperó el pedido en A y solicitó el ID en B. Los webhooks de chat y radicación devolvieron 403 con clave incorrecta y sin clave. Un campo de fecha enviado por el cliente no sobreescribió `clock: system`. |
| Error de fuente | Al retirar temporalmente el permiso de lectura de políticas en la pila aislada, el webhook respondió `503 DATA_SOURCE_UNAVAILABLE`. Se restauró el permiso al finalizar. |
| Migración y roles | La migración se aplicó dos veces a una base con el seed anterior. El resultado coincide con el seed nuevo. El lector pudo consultar políticas, carecía de permiso de escritura y no tenía acceso al esquema de memoria. El rol de memoria pudo crear en su esquema y no tenía acceso al esquema de negocio. |
| Streamlit | AppTest ejecutado dentro del contenedor contactó el webhook publicado por la red de Compose. Mostró regla, fecha límite, festivo y JSON, conservó el pedido en A y volvió a pedirlo en B. La imagen usa Streamlit 1.67.0. |
| Configuración local | La configuración de Compose resuelta confirmó puertos ligados a loopback, red interna de PostgreSQL, API administrativa deshabilitada y retención de payloads desactivada. Configuración y llave de cifrado quedaron fuera del repositorio con permisos `600`. |

## Respuestas observadas

### JS-101 · ejecución 16

El historial de ejecución de la pila desechable registró **Leer política y festivos** y **Evaluar solicitud**.

```json
{
  "output": "El pedido JS-101 (Balón de entrenamiento) se entregó el 2026-11-13. Para retracto aplica RETRACTO_CO v1 (Ley 1480 de 2011, artículo 47): 5 días hábiles, hasta el 2026-11-23, sin contar el festivo del 2026-11-16. Con fecha 2026-11-28, la solicitud está fuera de plazo de forma preliminar y soporte la revisará.",
  "evidence": [
    {
      "source": "pedidos",
      "recordId": "JS-101",
      "data": {
        "orderId": "JS-101",
        "sku": "BAL-01",
        "productName": "Balón de entrenamiento",
        "channel": "online",
        "deliveredOn": "2026-11-13",
        "warrantyMonths": 12,
        "requiresSerial": false
      }
    },
    {
      "source": "politicas",
      "recordId": "RETRACTO_CO@1",
      "data": {
        "policyId": "RETRACTO_CO",
        "version": 1,
        "category": "retracto",
        "effectiveFrom": "2026-01-01",
        "rule": {
          "mode": "deadline",
          "source": "Ley 1480 de 2011, artículo 47",
          "window": {
            "unit": "business_days",
            "value": 5
          },
          "channel": "online",
          "startField": "deliveredOn"
        }
      }
    },
    {
      "source": "festivos",
      "recordId": "2026-11-16",
      "data": {
        "holidayDate": "2026-11-16",
        "holidayName": "Independencia de Cartagena"
      }
    }
  ],
  "draft": null,
  "classification": {
    "category": "retracto"
  },
  "assessment": {
    "decision": "fuera_de_plazo_preliminar",
    "reasonCode": "plazo_vencido",
    "category": "retracto",
    "orderId": "JS-101",
    "policyId": "RETRACTO_CO",
    "policyVersion": 1,
    "policySource": "Ley 1480 de 2011, artículo 47",
    "referenceDate": "2026-11-13",
    "assessedOn": "2026-11-28",
    "clock": "system",
    "term": {
      "value": 5,
      "unit": "business_days"
    },
    "deadline": "2026-11-23",
    "holidaysApplied": [
      "2026-11-16"
    ],
    "missingEvidence": []
  }
}
```

### JS-102 · ejecución 18

El historial de ejecución de la pila desechable registró **Leer política y festivos** y **Evaluar solicitud**.

```json
{
  "output": "El pedido JS-102 (Cronómetro deportivo) se entregó el 2026-11-12. Para producto defectuoso aplica GARANTIA_JALECO v1 (Ley 1480 de 2011, artículos 7 a 11): 12 meses de garantía, hasta el 2027-11-12. Falta el serial del producto; soporte te lo pedirá para continuar.",
  "evidence": [
    {
      "source": "pedidos",
      "recordId": "JS-102",
      "data": {
        "orderId": "JS-102",
        "sku": "CRO-02",
        "productName": "Cronómetro deportivo",
        "channel": "online",
        "deliveredOn": "2026-11-12",
        "warrantyMonths": 12,
        "requiresSerial": true
      }
    },
    {
      "source": "politicas",
      "recordId": "GARANTIA_JALECO@1",
      "data": {
        "policyId": "GARANTIA_JALECO",
        "version": 1,
        "category": "defecto",
        "effectiveFrom": "2026-01-01",
        "rule": {
          "mode": "order_warranty",
          "source": "Ley 1480 de 2011, artículos 7 a 11",
          "startField": "deliveredOn",
          "serialField": "requiresSerial",
          "warrantyField": "warrantyMonths"
        }
      }
    }
  ],
  "draft": null,
  "classification": {
    "category": "defecto"
  },
  "assessment": {
    "decision": "evidencia_pendiente",
    "reasonCode": "soporte_faltante",
    "category": "defecto",
    "orderId": "JS-102",
    "policyId": "GARANTIA_JALECO",
    "policyVersion": 1,
    "policySource": "Ley 1480 de 2011, artículos 7 a 11",
    "referenceDate": "2026-11-12",
    "assessedOn": "2026-11-28",
    "clock": "system",
    "term": {
      "value": 12,
      "unit": "months"
    },
    "deadline": "2027-11-12",
    "holidaysApplied": [],
    "missingEvidence": [
      "serial"
    ]
  }
}
```

## Verificación con OpenRouter

El 28 de noviembre de 2026 se verificó la pila de entrega con n8n 2.49.8 y el modelo `nvidia/nemotron-3.5-super-vl:free` en OpenRouter. En la primera corrida, el seguimiento «¿Qué día lo recibí?» dejó de consultar el pedido y volvió como `sin_clasificar`, aunque PostgreSQL conservaba el turno anterior.

Tras aclarar en el prompt cómo conservar la categoría y consultar de nuevo en un seguimiento del mismo reclamo, se republicó el workflow. La suite completa contra `/webhook/jaleco-chat` pasó con **16 aprobadas, 0 fallos y 0 omitidas**, incluidos sus nueve turnos de desarrollo. AppTest desde Streamlit repitió A/A/B y mostró el dictamen de retracto con el festivo aplicado. La evaluación de clasificación con el corpus reservado corresponde a T6.

El caso de defecto de JS-102 devolvió un estado de error en la primera pasada desde Streamlit. En la repetición aislada se mostró el número de serie como soporte pendiente. No se identificó la causa del error inicial.
