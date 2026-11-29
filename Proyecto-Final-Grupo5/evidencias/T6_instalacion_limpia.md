# T6 · Instalación limpia (CA-08)

**Proyecto:** Agente de postventa para Jaleco Sports — Grupo 5.   
**Commit evaluado:** `4afbb49`.  
**Rama:** `develop`.  

## 1. Objetivo

Verificar que el agente de postventa de Jaleco Sports puede instalarse desde cero siguiendo las instrucciones del README del proyecto, evaluando la reproducibilidad del entorno, la configuración de los servicios, las pruebas funcionales y el cumplimiento de los contratos implementados.

## 2. Entorno de instalación

La instalación se realizó en un clon independiente del repositorio, utilizando Ubuntu sobre WSL 2 y Visual Studio Code como entorno de trabajo. Se utilizó Docker Compose para desplegar los tres servicios del sistema.

| Componente | Versión o configuración |
| --- | --- |
| Sistema operativo | Ubuntu 26.04.1 LTS |
| Kernel | 6.18.33.2-microsoft-standard-WSL2 |
| Arquitectura | linux/amd64 |
| Git | 2.53.0 |
| Node.js | 26.13.1 |
| Python | 3.14.4 |
| Docker Engine Community | 29.10.1 |
| Docker Compose | v5.8.1 |
| n8n | 2.49.8 |
| PostgreSQL | 17.12 (Bookworm) |
| Proyecto Docker Compose | jaleco-t6 |
| Puerto local de n8n | 15678 |
| Puerto local de Streamlit | 18501 |

Se utilizaron los puertos alternativos contemplados en la guía de instalación. Las credenciales del sistema se mantuvieron fuera del repositorio.

## 3. Resultados de la instalación

| Comprobación | Resultado |
| --- | --- |
| Clonación del repositorio y selección de la rama develop | Correcto |
| Verificación de Docker Engine y Docker Compose | Correcto |
| Construcción e inicio mediante jaleco up -d --build --wait | Correcto |
| Estado de PostgreSQL | Healthy |
| Estado de n8n | Healthy |
| Estado de Streamlit | Healthy |
| Importación y publicación de los dos workflows | Correcto |
| Configuración de credenciales | Correcto después de volver a ingresarlas |
| Consulta del retracto del pedido JS-101 | Correcto |
| Memoria en la misma sesión | Correcto tras repetir la prueba |
| Aislamiento de una sesión nueva | Correcto |
| Pruebas automatizadas de T3, T4 y T5 | 15 aprobadas, 0 fallidas y 3 omitidas |
| Tiempo total de instalación reportado | 30 minutos |

### 3.1. Estado de los servicios

La ejecución de `jaleco ps -a` permitió verificar que los tres servicios se encontraban activos y en estado saludable.

| Contenedor | Estado | Puerto |
| --- | --- | --- |
| jaleco-t6-n8n-1 | Up (healthy) | 127.0.0.1:15678 -> 5678 |
| jaleco-t6-postgres-1 | Up (healthy) | 5432 interno |
| jaleco-t6-streamlit-1 | Up (healthy) | 127.0.0.1:18501 -> 8501 |

Interfaces locales:

- n8n: http://localhost:15678
- Streamlit: http://localhost:18501

## 4. Pruebas funcionales en Streamlit

### 4.1. Consulta del pedido JS-101

Se ingresó el siguiente mensaje:

> Quiero devolver el pedido JS-101 porque cambié de opinión.

El sistema respondió correctamente a la solicitud de retracto, lo que permitió comprobar la comunicación entre Streamlit, n8n y los componentes necesarios para generar el dictamen.

**Resultado:** aprobado.

### 4.2. Memoria dentro de la misma sesión

Después de consultar el pedido JS-101, se ingresó la siguiente pregunta sin iniciar una conversación nueva:

> ¿Qué día lo recibí?

Durante la primera prueba se reportó una incidencia en la recuperación del contexto. Posteriormente, se repitió la consulta dentro de una misma sesión.

El agente identificó correctamente el pedido JS-101 sin necesidad de proporcionar nuevamente su identificador y recuperó la fecha de entrega correspondiente al 2026-11-13.

También conservó la categoría de retracto, la política RETRACTO_CO v1, la fecha límite del 2026-11-23 y el festivo aplicado del 2026-11-16.

**Resultado:** aprobado tras repetir la prueba.

**Observación:** la respuesta incluye nuevamente el dictamen completo, aunque la pregunta solicita únicamente la fecha de entrega. Esto no impide verificar el funcionamiento de la memoria, pero representa una oportunidad de mejora en la presentación de las respuestas.

### 4.3. Aislamiento de sesiones

Se seleccionó la opción Nueva conversación y se repitió la pregunta:

> ¿Qué día lo recibí?

El sistema solicitó nuevamente el identificador del pedido, comportamiento esperado para una conversación sin contexto previo.

**Resultado:** aprobado para la consulta realizada.

## 5. Pruebas automatizadas

Se ejecutó el siguiente comando desde la carpeta del proyecto:

```bash
node --test \
  n8n/tests/t3-contract.test.cjs \
  n8n/tests/t4-reglas.test.cjs \
  n8n/tests/t5-radicacion.test.cjs
```

Los resultados obtenidos fueron:

| Indicador | Resultado |
| --- | ---: |
| Pruebas totales | 18 |
| Pruebas aprobadas | 15 |
| Pruebas fallidas | 0 |
| Pruebas omitidas | 3 |
| Pruebas canceladas | 0 |
| Duración de la ejecución | 605.829858 ms |

Las pruebas ejecutadas fueron aprobadas en su totalidad y sus resultados coinciden con los valores esperados en la guía de instalación.

Entre los aspectos verificados se encuentran:

- Resolución del identificador del pedido a partir del contexto.
- Validación de la información proporcionada por las herramientas.
- Rechazo de información de pedidos sin respaldo en las consultas.
- Reproducción de los resultados esperados para los casos R1-R12.
- Verificación de las invariantes del contrato durante 500 días de evaluación.
- Cálculo de fechas considerando la hora civil de Bogotá.
- Selección de políticas vigentes y cobertura del calendario.
- Incorporación del dictamen, las políticas y los festivos.
- Manejo de errores cuando no se encuentran datos de políticas.
- Separación del flujo de consulta y el flujo de radicación.

Las tres pruebas omitidas corresponden a verificaciones de integración sobre los webhooks publicados:

1. Rechazo de solicitudes con autenticación ausente o incorrecta.
2. Clasificación de reclamos en español y aislamiento del contexto.
3. Verificación del consentimiento, propiedad, expiración y reintentos concurrentes durante la radicación.

Estas pruebas se registran como omitidas y no como aprobadas.

## 6. Pasos que fallaron o no se entendían

### 6.1. Configuración de credenciales

Durante la configuración inicial de las credenciales en n8n fue necesario volver a ingresar las claves correspondientes.

La incidencia se solucionó ingresando nuevamente los valores de las credenciales. Después de esta corrección, se consiguió realizar correctamente la consulta del pedido JS-101 desde Streamlit.

No fue necesario modificar el código fuente para solucionar esta dificultad.

### 6.2. Memoria de conversación

Durante la prueba funcional inicial se reportó una incidencia en la recuperación del contexto del pedido JS-101.

Al repetir la prueba, el agente recuperó correctamente el identificador del pedido y su fecha de entrega, sin necesidad de modificar el código fuente.

La incidencia no volvió a reproducirse durante esta segunda verificación. No se determinó la causa del comportamiento inicial.

## 7. Evidencias

La instalación y las pruebas funcionales se respaldan mediante las siguientes evidencias obtenidas desde la interfaz de Streamlit:

| Evidencia | Archivo |
| --- | --- |
| Estado inicial de la interfaz | [Captura 01](T6_streamlit_01_vacio.png) |
| Estado de carga durante una consulta | [Captura 02](T6_streamlit_02_cargando.png) |
| Manejo de errores de conexión | [Captura 03](T6_streamlit_03_error.png) |
| Memoria dentro de una sesión | [Captura 04](T6_streamlit_04_memoria.png) |
| Aislamiento de conversaciones | [Captura 05](T6_streamlit_05_sesion_nueva.png) |
| Respuesta estructurada del agente | [Captura 06](T6_streamlit_06_evidencia.png) |
| Dictamen y aplicación de festivos | [Captura 07](T6_streamlit_07_dictamen_festivo.png) |
| Intento de radicación sin confirmación | [Captura 08](T6_streamlit_08_sin_casilla.png) |
| Radicación con consentimiento | [Captura 09](T6_streamlit_09_radicado.png) |
| Constancia de radicación | [Documento PDF](T6_constancia_demo.pdf) |

Adicionalmente, se verificó el estado saludable de los tres servicios mediante Docker Compose y se registraron los resultados de las pruebas automatizadas de T3, T4 y T5.

## 8. Ensayo de la demostración

| Indicador | Resultado |
| --- | --- |
| Fecha prevista del ensayo | 2026-11-30 |
| Duración | Pendiente |
| Resultado | Pendiente |
| Video de respaldo | Pendiente |

## 9. Conclusión

La instalación limpia del agente de postventa de Jaleco Sports se realizó en aproximadamente 30 minutos siguiendo las instrucciones del proyecto.

Los tres servicios desplegados mediante Docker Compose se encontraron activos y saludables. Se configuraron las credenciales, se importaron y publicaron los workflows de n8n y se comprobó el funcionamiento de la consulta de retracto del pedido JS-101 desde Streamlit.

Las pruebas automatizadas presentaron 15 resultados aprobados, ningún fallo y tres pruebas omitidas, coincidiendo con los resultados esperados en la guía.

La principal dificultad durante la instalación correspondió a la configuración de las credenciales, la cual se solucionó volviendo a ingresar sus valores. Adicionalmente, se reportó una incidencia inicial en la recuperación del contexto dentro de una misma sesión. Al repetir la prueba, se verificó correctamente el funcionamiento de la memoria sin realizar modificaciones en el código fuente.

En consecuencia, se considera satisfactoria la instalación limpia, la reproducción del entorno y las pruebas funcionales requeridas para la instalación. Se verificó la comunicación entre los servicios, la consulta de pedidos, la memoria dentro de una misma sesión y el aislamiento de conversaciones nuevas.

El componente de instalación limpia de CA-08 se considera satisfactorio. Queda pendiente registrar la duración y los resultados del ensayo de la demostración para completar el criterio.
