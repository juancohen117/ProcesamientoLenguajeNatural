# T6 · Evaluación del agente de postventa

**Proyecto:** Jaleco Sports — Grupo 5.  
**Curso:** Procesamiento del Lenguaje Natural.   
**Fecha:** 2026-11-29.  
**Commit evaluado:** 4afbb49c75e511b00e53e92ba527f89c9a2ecccb.  
**Modelo:** google/gemini-3.1-flash-lite.  
**Temperatura:** 0.  
**Estado:** Borrador de evaluación.

## 1. Resumen

El agente obtuvo un macro-F1 de 1,000 en los 32 mensajes
clasificables del corpus reservado, superando la meta de
0,80 establecida para CA-01.

La comparación de ocho casos de postventa obtuvo una
completitud provisional del 95,83 % para los registros
manuales y del 100 % para los registros asistidos. La
mediana asistida medida fue de 9,10 segundos, frente a
una estimación manual de 25,50 segundos, pendiente de
validación experimental.

La instalación limpia se realizó en aproximadamente
30 minutos, con los tres servicios saludables y 15
pruebas automatizadas aprobadas, ninguna fallida y
tres omitidas.

## 2. CA-01 · Clasificación del motivo

### 2.1. Metodología

La evaluación utilizó un corpus reservado de 40 mensajes
sintéticos en español, compuesto por 32 mensajes
clasificables y ocho mensajes ambiguos.

Los mensajes clasificables se distribuyeron equitativamente
entre las cuatro categorías principales del sistema.

Se utilizó una sesión independiente por mensaje y se
consideró el primer intento de cada caso. El prompt,
el corpus y la configuración del modelo se mantuvieron
fijos durante la evaluación.

La corrida fue realizada por Leon el 29 de noviembre de
2026 sobre el mismo commit utilizado en la instalación
limpia.

### 2.2. Resultados de clasificación

| Categoría | Precisión | Recall | F1 | Mensajes |
| --- | ---: | ---: | ---: | ---: |
| cambio_talla | 1,000 | 1,000 | 1,000 | 8 |
| defecto | 1,000 | 1,000 | 1,000 | 8 |
| pedido_incompleto | 1,000 | 1,000 | 1,000 | 8 |
| retracto | 1,000 | 1,000 | 1,000 | 8 |
| Macro-F1 | 1,000 | 1,000 | 1,000 | 32 |

Indicadores adicionales:

- Meta de macro-F1: al menos 0,80.
- Macro-F1 obtenido: 1,000.
- Mensajes clasificables correctamente identificados: 32 de 32.
- Abstenciones en mensajes clasificables: 0 de 32.
- Errores HTTP o de contrato: 0.
- Ambiguos derivados a sin_clasificar: 6 de 8 (75 %).
- Latencia mediana del primer intento: 2,9 segundos.
- Latencia máxima del primer intento: 11,8 segundos.
- Consumo observado de la credencial de OpenRouter durante
  la ventana de evaluación: US$0,00690.

### 2.3. Matriz de confusión

Las filas corresponden a las categorías reales y las
columnas a las categorías predichas por el agente.

| Real / Predicha | cambio_talla | defecto | pedido_incompleto | retracto | sin_clasificar | ERROR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cambio_talla | 8 | 0 | 0 | 0 | 0 | 0 |
| defecto | 0 | 8 | 0 | 0 | 0 | 0 |
| pedido_incompleto | 0 | 0 | 8 | 0 | 0 | 0 |
| retracto | 0 | 0 | 0 | 8 | 0 | 0 |

No se encontraron errores de clasificación en los 32
mensajes pertenecientes a las cuatro categorías principales.

### 2.4. Análisis de mensajes ambiguos

Los mensajes ambiguos se evaluaron por separado y no
forman parte del cálculo del macro-F1 principal.

| ID | Categoría esperada | Categoría obtenida | Posible explicación |
| --- | --- | --- | --- |
| A04 | sin_clasificar | retracto | El modelo interpretó una intención genérica de cambio como retracto, aunque el mensaje no especificaba el motivo. |
| A05 | sin_clasificar | defecto | El modelo posiblemente priorizó la descripción del daño físico frente a la inconformidad general del cliente. |

El mensaje A04 fue "Quiero cambiar el producto".

El mensaje A05 fue "No me gustó y además vino rayado".

Los seis mensajes ambiguos restantes fueron derivados
correctamente a sin_clasificar.

Estos resultados muestran una oportunidad de mejora en
la detección de solicitudes con información insuficiente
o con múltiples motivos posibles.

### 2.5. Interpretación de CA-01

El modelo alcanzó el máximo valor de macro-F1 en los
32 casos clasificables del corpus reservado.

El resultado supera en 0,20 puntos la meta establecida.

Sin embargo, el desempeño perfecto en este conjunto no
garantiza una clasificación perfecta en solicitudes
reales o en mensajes que no estén representados por el
corpus utilizado.

La meta cuantitativa de CA-01 se encuentra satisfecha.
La certificación humana definitiva queda sujeta a la
revisión del equipo.

Fuentes:

- [Configuración de la corrida](T6_ca01_corrida.md).
- [Métricas oficiales](T6_ca01_metricas.md).
- [Respuestas individuales](T6_ca01_respuestas.jsonl).

## 3. Comparación manual vs asistido

### 3.1. Metodología

Se utilizaron ocho solicitudes de postventa, incluyendo
casos de retracto, cambio de talla, producto defectuoso
y pedido incompleto.

El protocolo establece que el procedimiento manual debe
realizarse sin asistencia del agente, desde el inicio
de la lectura hasta completar los seis campos.

El procedimiento asistido se mide desde el ingreso del
mensaje en Streamlit hasta la aparición del radicado.

Los seis campos evaluados son:

1. Pedido.
2. Motivo.
3. Regla aplicada.
4. Fecha límite.
5. Resultado preliminar.
6. Soporte pendiente.

Cada campo correcto recibe un punto, para un máximo de
seis puntos por caso y 48 puntos por procedimiento.

Durante el registro inicial de tiempos manuales se
identificó una desviación del protocolo de cronometraje.
Los tiempos estuvieron asociados a la respuesta del
agente y no representaron mediciones independientes del
procedimiento manual completo.

Se estimaron 20 segundos adicionales por caso a partir
de una comprobación reportada en dos casos. Los tiempos
resultantes se presentan como estimaciones exploratorias,
no como mediciones manuales definitivas.

### 3.2. Resultados por caso

| Caso | Motivo | Manual estimado (s) | Asistido medido (s) | Campos correctos manual (provisional) | Campos correctos asistido (provisional) |
| --- | --- | ---: | ---: | ---: | ---: |
| M1 | Retracto | 27 | 13,22 | 6/6 | 6/6 |
| M2 | Cambio de talla | 28 | 11,16 | 6/6 | 6/6 |
| M3 | Defecto | 27 | 10,46 | 5/6 | 6/6 |
| M4 | Pedido incompleto | 25 | 8,25 | 5/6 | 6/6 |
| M5 | Retracto | 25 | 7,65 | 6/6 | 6/6 |
| M6 | Cambio de talla | 26 | 9,00 | 6/6 | 6/6 |
| M7 | Defecto | 25 | 8,70 | 6/6 | 6/6 |
| M8 | Pedido incompleto | 24 | 9,20 | 6/6 | 6/6 |

La calificación de campos es preliminar y se realizó
tomando como referencia las políticas incluidas en la
guía de evaluación. Queda pendiente contrastarla con
la hoja oficial de respuestas.

### 3.3. Resultados consolidados

| Indicador | Manual estimado | Asistido medido |
| --- | ---: | ---: |
| Casos | 8 | 8 |
| Tiempo total | 207,00 s | 77,64 s |
| Mediana | 25,50 s | 9,10 s |
| Promedio | 25,875 s | 9,705 s |
| Tiempo mínimo | 24,00 s | 7,65 s |
| Tiempo máximo | 28,00 s | 13,22 s |
| Campos correctos provisionales | 46/48 | 48/48 |
| Completitud provisional | 95,83 % | 100 % |
| Radicados generados | No aplica | 8/8 |

Los tiempos parciales inicialmente registrados fueron
7, 8, 7, 5, 5, 6, 5 y 4 segundos. Su mediana fue de
5,50 segundos.

### 3.4. Cálculo de la completitud

La completitud corresponde al número de campos correctos
dividido entre el número total de campos evaluados.

Completitud manual provisional:

46 / 48 × 100 = 95,83 %.

Completitud asistida provisional:

48 / 48 × 100 = 100 %.

La diferencia provisional corresponde a 4,17 puntos
porcentuales a favor del procedimiento asistido.

### 3.5. Comparación exploratoria de tiempos

Utilizando la estimación manual:

Reducción estimada = (25,50 - 9,10) / 25,50 × 100.

Reducción estimada = 64,31 %.

La diferencia entre las medianas es de 16,40 segundos.

Este resultado constituye una comparación exploratoria
y no permite afirmar una reducción experimental del
tiempo, debido a la desviación identificada en la
medición del procedimiento manual.

### 3.6. Análisis de errores

| Caso | Campo | Registro manual | Registro asistido |
| --- | --- | --- | --- |
| M3 | Soporte pendiente | No aplica | Número de serie |
| M4 | Soporte pendiente | Pendiente evidencia | No se muestra soporte adicional |

En M3, el pedido JS-102 corresponde a un cronómetro
deportivo que requiere número de serie para tramitar
la garantía. El agente identificó correctamente este
requisito, que no quedó consignado en el registro manual.

En M4, la política de pedido incompleto establece una
revisión humana. El registro manual añadió un requisito
de evidencia que no se encuentra especificado en la
regla de la guía.

Esta segunda diferencia deberá confirmarse con la
hoja de respuestas oficial.

En los casos asistidos que no muestran un soporte
pendiente en la interfaz, se registró provisionalmente
el campo como no aplicable.

### 3.7. Radicación y trazabilidad

Los ocho casos asistidos generaron identificadores de
radicación diferentes.

El procedimiento asistido no solo produce un dictamen
estructurado, sino que también permite confirmar y
registrar la solicitud.

La radicación no representa la aprobación definitiva
del reclamo, sino el registro formal del caso.

Los datos individuales, los tiempos y los identificadores
se encuentran en:

[T6_manual_vs_asistido.csv](T6_manual_vs_asistido.csv).

## 4. CA-08 · Instalación limpia

### 4.1. Entorno evaluado

| Componente | Versión |
| --- | --- |
| Sistema operativo | Windows 11 con Ubuntu 26.04.1 LTS en WSL 2 |
| Git | 2.53.0 |
| Node.js | 26.13.1 |
| Python | 3.14.4 |
| Docker Engine Community | 29.10.1 |
| Docker Compose | v5.8.1 |
| n8n | 2.49.8 |
| PostgreSQL | 17.12 |

### 4.2. Resultados

| Indicador | Resultado |
| --- | --- |
| Commit de instalación | 4afbb49 |
| Tiempo de instalación reportado | 30 minutos |
| Servicios saludables | 3 de 3 |
| Importación y publicación de workflows | Correcta |
| Configuración de credenciales | Correcta tras volver a ingresarlas |
| Consulta del pedido JS-101 | Correcta |
| Memoria dentro de una sesión | Correcta al repetir la prueba |
| Aislamiento de sesiones | Correcto |
| Pruebas automatizadas totales | 18 |
| Pruebas aprobadas | 15 |
| Pruebas fallidas | 0 |
| Pruebas omitidas | 3 |
| Duración de las pruebas | 605,829858 ms |
| Capturas de Streamlit obtenidas | 9 |
| Constancia PDF | Obtenida |
| Duración del ensayo | Pendiente |

### 4.3. Incidencias

Durante la configuración inicial de las credenciales
fue necesario volver a ingresar las claves en n8n.

También se reportó inicialmente un comportamiento
inesperado en la recuperación del contexto de una
conversación. Al repetir la prueba, el agente identificó
correctamente el pedido y la fecha de entrega sin
solicitar nuevamente el identificador.

No se determinó la causa de la incidencia inicial.

Se considera satisfactoria la instalación limpia del
entorno y su verificación funcional. El cierre integral
de CA-08 queda pendiente del registro del ensayo.

Información detallada:

[T6_instalacion_limpia.md](T6_instalacion_limpia.md).

## 5. Evidencias de la interfaz

| Evidencia | Archivo |
| --- | --- |
| Interfaz inicial | [Captura 01](T6_streamlit_01_vacio.png) |
| Estado de carga | [Captura 02](T6_streamlit_02_cargando.png) |
| Manejo de errores | [Captura 03](T6_streamlit_03_error.png) |
| Memoria por sesión | [Captura 04](T6_streamlit_04_memoria.png) |
| Aislamiento de sesiones | [Captura 05](T6_streamlit_05_sesion_nueva.png) |
| Respuesta estructurada | [Captura 06](T6_streamlit_06_evidencia.png) |
| Motor de reglas y festivos | [Captura 07](T6_streamlit_07_dictamen_festivo.png) |
| Radicación sin confirmación | [Captura 08](T6_streamlit_08_sin_casilla.png) |
| Radicación confirmada | [Captura 09](T6_streamlit_09_radicado.png) |
| Artefacto final | [Constancia PDF](T6_constancia_demo.pdf) |

El procedimiento de demostración se encuentra en
[T6_guion_demo.md](T6_guion_demo.md).

## 6. Limitaciones

- El corpus de CA-01 contiene 40 mensajes sintéticos
  elaborados por el equipo con ayuda de inteligencia artificial.
- La comparación utiliza únicamente ocho casos y un participante.
- La familiarización previa con el agente y sus respuestas
  puede influir en los resultados del procedimiento manual.
- Los tiempos manuales completos son estimaciones y requieren
  una nueva medición independiente conforme al protocolo.
- Los tiempos asistidos dependen de la latencia de internet,
  del modelo y de los servicios involucrados.
- Los puntos finales de ambos procedimientos son diferentes:
  el manual finaliza con seis campos registrados y el asistido
  con un caso radicado.
- La completitud reportada es provisional hasta contrastar
  los registros con la hoja oficial de respuestas.
- Los resultados no pueden generalizarse directamente a
  solicitudes comerciales reales.

## 7. Conclusiones

El agente de postventa obtuvo un macro-F1 de 1,000 en
los 32 mensajes clasificables, superando la meta
cuantitativa definida para CA-01.

En los mensajes ambiguos se obtuvo una derivación
correcta de seis de ocho casos, lo que permite
identificar oportunidades de mejora cuando existen
múltiples motivos o información insuficiente.

El procedimiento asistido generó ocho radicados y
permitió identificar requisitos adicionales, como el
número de serie necesario para tramitar la garantía
del pedido JS-102.

La completitud provisional favorece al sistema asistido
en 4,17 puntos porcentuales. La comparación exploratoria
de tiempos sugiere una posible reducción, pero debe
validarse con mediciones manuales independientes.

La instalación limpia permitió reproducir el entorno
funcional del sistema siguiendo la documentación del
proyecto, con los tres servicios saludables y sin fallos
en las pruebas automatizadas ejecutadas.

Los resultados respaldan la viabilidad del prototipo
como herramienta de asistencia para la gestión de
solicitudes de postventa.

## 8. Pendientes para el cierre de T6

- [ ] Contrastar la completitud con la hoja oficial de respuestas.
- [ ] Validar los tiempos mediante el procedimiento manual completo.
- [ ] Certificar CA-01 mediante revisión humana.
- [ ] Registrar la duración y los resultados del ensayo.
- [ ] Incorporar el enlace del video de respaldo.
