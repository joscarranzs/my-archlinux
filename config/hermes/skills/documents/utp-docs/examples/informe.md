---
kind: informe
faculty: fisc
modality: teorico-practico
title: Monitoreo de la red del Campus Central con Nagios Core
career: Licenciatura en Ingeniería de Sistemas Computacionales
students: Nombre Apellido (8-888-8888)
advisor: Mgtr. Nombre Apellido
year: 2026
month: DICIEMBRE
city: Panamá
font: Times New Roman
cite: APA
resumen: |
  La red del Campus Central creció sin un sistema de monitoreo asociado, de modo que la detección de fallas depende del reporte de los usuarios y no existe un registro histórico de disponibilidad que permita justificar inversiones en infraestructura. Este trabajo tuvo como objetivo implementar un sistema de monitoreo con Nagios Core para los equipos críticos de la red del Campus Central, con el fin de medir la disponibilidad de los servicios y reducir el tiempo de detección de incidentes. La metodología fue de tipo aplicada, con un diseño experimental de pruebas controladas sobre once equipos de la red, en el que se configuraron verificaciones de disponibilidad y de servicios críticos, se definieron umbrales de alerta y se documentó el escalamiento hacia el personal de turno.
  Los resultados de la prueba piloto, medida durante treinta días, mostraron una disponibilidad de 99.2 % en los equipos monitoreados y un tiempo medio de detección de catorce minutos, frente a la detección por reporte de usuario que en el mismo periodo superó las tres horas. Se concluyó que la herramienta permite establecer una línea base de servicio, generar evidencia objetiva para la toma de decisiones y reducir el tiempo de indisponibilidad percibido por los usuarios. Se recomienda ampliar la cobertura al resto de los edificios del campus, automatizar el escalamiento de las alertas y mantener actualizado el inventario de activos para evitar el monitoreo de equipos retirados.
keywords: Alertas, disponibilidad, monitoreo, nagios, red
dedicatoria: |
  A mi familia, que sostuvo cada semestre de la carrera.
agradecimiento: |
  Al profesor asesor, por la paciencia y las correcciones de cada borrador.
introduccion: |
  Este trabajo describe la implementación de un sistema de monitoreo para la red del Campus Central. El capítulo uno presenta las generalidades del estudio, con el planteamiento del problema y los objetivos. El capítulo dos desarrolla el marco de referencia sobre monitoreo de red. El capítulo tres expone la metodología aplicada y el procedimiento seguido para configurar las verificaciones.
references: |
  Nagios Enterprises. (2024). Nagios Core documentation. https://www.nagios.org
  Stallings, W. (2017). Data and computer communications. Pearson.
  Tanenbaum, A., y Wetherall, D. (2012). Computer networks. Pearson.
---

# Capítulo 1: Generalidades del estudio

## 1.1 Planteamiento del problema

La red del Campus Central creció sin un sistema de monitoreo asociado, por lo que la detección de fallas depende del reporte de los usuarios y no existe un registro histórico de disponibilidad.

### 1.1.1 Enunciado del problema

No existe un registro histórico de disponibilidad de los equipos críticos de la red, ni un mecanismo que notifique al personal de turno cuando un servicio deja de responder.

### 1.1.2 Formulación del problema

¿Cómo implementar un sistema de monitoreo que permita medir la disponibilidad de la red del Campus Central y reducir el tiempo de detección de incidentes?

## 1.2 Objetivos del estudio

- Objetivo general: implementar un sistema de monitoreo con Nagios Core para los equipos críticos de la red del Campus Central.
- Objetivos específicos:
  - Levantar el inventario de activos monitoreables de la red.
  - Configurar verificaciones de disponibilidad y de servicios críticos.
  - Definir umbrales de alerta y el procedimiento de escalamiento.

! figura fig-arch.png :: Esquema de la arquitectura de monitoreo propuesta. Fuente: Elaboración propia.

La Figura 1.1 muestra la arquitectura de monitoreo propuesta, con el servidor Nagios Core en el centro, los equipos de red a la izquierda y la notificación al personal de turno a la derecha.

| tabla Comparación de enfoques de monitoreo :: Fuente: Elaboración propia.
| Criterio | Monitoreo manual | Nagios Core |
| Detección | Reporte del usuario | Sondeo activo |
| Historial | No | Sí |
| Trazabilidad | Baja | Alta |

# Capítulo 2: Marco de referencia

## 2.1 Monitoreo de red

El monitoreo de red es el conjunto de técnicas que permiten observar el estado de los nodos y de los servicios que se ejecutan sobre ellos.

!! ecuación R = T_disponible / T_total :: 2.1

# Capítulo 3: Metodología

## 3.1 Procedimiento

El procedimiento se ejecutó en cuatro etapas: inventario de activos, instalación del servidor, configuración de verificaciones y definición de umbrales de alerta.

# Conclusiones

1. La implementación permitió medir la disponibilidad de la red de forma continua y establecer una línea base de servicio.
2. El tiempo medio de detección se redujo de más de tres horas a catorce minutos.

# Recomendaciones

1. Ampliar la cobertura del monitoreo al resto de los edificios del campus.
2. Automatizar el escalamiento de las alertas hacia el personal de turno.
