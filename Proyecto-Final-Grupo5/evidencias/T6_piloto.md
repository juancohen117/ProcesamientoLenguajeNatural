# T6 · Comparación del proceso manual y asistido

El piloto compara tiempo y calidad hasta obtener un registro utilizable. Usa cuatro pedidos sintéticos y dos integrantes. Cada caso se ejecuta en ambos modos y cada integrante lo ve una sola vez. La fecha de evaluación debe ser la misma para los ocho recorridos. Regístrela antes de empezar en `America/Bogota`.

## Casos de desarrollo

| ID | Mensaje entregado al operador |
| --- | --- |
| P1 | «Recibí el balón de JS-101 y quiero devolverlo porque cambié de opinión.» |
| P2 | «La camiseta JS-103 me queda grande. Quisiera la talla anterior.» |
| P3 | «El cronómetro de JS-102 se apagó y ya no vuelve a encender.» |
| P4 | «Falta una pieza en el kit de bandas del pedido JS-104.» |

| Integrante | Bloque 1 | Bloque 2 |
| --- | --- | --- |
| A | P1 y P2 manual | P3 y P4 asistido |
| B | P1 y P2 asistido | P3 y P4 manual |

## Instrucciones

1. Antes de cronometrar, preparar una vista de `jaleco.pedidos`, `jaleco.politicas` y `jaleco.festivos` del mismo seed de Streamlit y entregar la ficha vacía. El revisor puede generar las expectativas del día con `python3 eval/oraculo_t4.py --demo AAAA-MM-DD` y conservarlas por separado.
2. Iniciar el cronómetro al entregar el mensaje. En modo manual, consultar las fuentes y entregar la ficha diligenciada. En modo asistido, abrir una sesión nueva, enviar el reclamo, revisar el dictamen y confirmar. Detener el cronómetro cuando esté disponible el registro. Si supera tres minutos, anotar el tiempo hasta ese punto y marcar el recorrido como incompleto.
3. Puntuar ocho campos comunes. Pedido, categoría, decisión, regla con versión, fecha de referencia, fecha de evaluación, plazo y soportes faltantes. Contar por separado campos completos y campos correctos. Un plazo que no aplica debe figurar como tal y una lista sin soportes debe quedar explícitamente vacía.
4. Comparar el tiempo manual y asistido por caso. Reportar medianas por modalidad con su denominador, campos correctos sobre los 32 posibles por modalidad y recorridos incompletos. Excluir los tiempos censurados de la mediana de recorridos completados y presentar los incompletos aparte.

Ficha vacía para un recorrido manual.

```text
Pedido:
Categoría:
Decisión preliminar:
Regla y versión:
Fecha de referencia:
Fecha de evaluación:
Plazo:
Soportes faltantes:
```

## Registro

| Caso | Modalidad | Integrante | Segundos | Completo | Campos completos / 8 | Campos correctos / 8 | Error o incidencia |
| --- | --- | --- | ---: | --- | ---: | ---: | --- |
| P1 | Manual | A | | | | | |
| P1 | Asistido | B | | | | | |
| P2 | Manual | A | | | | | |
| P2 | Asistido | B | | | | | |
| P3 | Manual | B | | | | | |
| P3 | Asistido | A | | | | | |
| P4 | Manual | B | | | | | |
| P4 | Asistido | A | | | | | |

Estado: protocolo preparado. La medición requiere los ocho recorridos de los dos integrantes. El tamaño del piloto permite describir esta muestra. El ahorro de tiempo y la proporción de solicitudes filtradas en operación quedan como hipótesis.

## Vista de consulta para la ruta manual

Datos sintéticos consultados en la pila local el 29 de noviembre de 2026. El operador puede usar las siguientes tablas durante el recorrido.

| Pedido | Producto | Canal | Entrega | Garantía en meses | Requiere serial |
| --- | --- | --- | --- | ---: | --- |
| JS-101 | Balón de entrenamiento | Online | 2026-11-13 | 12 | No |
| JS-102 | Cronómetro deportivo | Online | 2026-11-12 | 12 | Sí |
| JS-103 | Camiseta de entrenamiento M | Tienda | 2026-11-14 | 6 | No |
| JS-104 | Kit de bandas elásticas | Online | 2026-11-17 | 12 | No |

Las cuatro reglas entraron en vigencia el 1 de enero de 2026. Para la fecha de referencia, use la entrega.

| Categoría | Regla | Condiciones |
| --- | --- | --- |
| Retracto | RETRACTO_CO@1 | Aplica a compras online. Contar cinco días hábiles a partir del día siguiente a la entrega. |
| Cambio por talla | CAMBIO_JALECO@1 | Sumar 30 días calendario a la fecha de entrega. |
| Defecto | GARANTIA_JALECO@1 | Sumar los meses de garantía registrados. Si está dentro del plazo y requiere serial, dejarlo como soporte pendiente. |
| Pedido incompleto | INCOMPLETO_JALECO@1 | Enviar a revisión humana. |

El vencimiento incluye el último día. Para días hábiles se excluyen sábados, domingos y los festivos del seed: 2 y 16 de noviembre, 8 y 25 de diciembre de 2026.
