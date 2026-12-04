---
model: 1
color: lila
unit: Facultad de Ingeniería de Sistemas Computacionales
author: Nombre Apellido
date: Diciembre de 2026
---

# Monitoreo de la red del Campus Central con Nagios Core

## [Sección] Generalidades del estudio

## Planteamiento del problema

- La red del Campus Central no tiene monitoreo continuo de disponibilidad
- Las fallas se detectan por reporte de usuarios, no por alertas
- No existe historial para justificar inversiones en infraestructura
  - Sin línea base no hay indicadores de servicio
  - El inventario de activos está desactualizado

## Objetivos

- Objetivo general
  - Implementar un sistema de monitoreo con Nagios Core
- Objetivos específicos
  - Levantar el inventario de activos monitoreables
  - Configurar verificaciones de disponibilidad y servicios críticos
  - Definir umbrales de alerta y escalamiento

## [Sección] Desarrollo

## [Imagen] Arquitectura propuesta

fig-arch.png :: Figura 1. Esquema de la arquitectura de monitoreo. Fuente: Elaboración propia.

## Comparación de enfoques

- Monitoreo manual
  - Depende del reporte del usuario
  - Sin trazabilidad histórica
- Monitoreo con Nagios Core
  - Detección en minutos por sondeo activo
  - Historial y reportes de disponibilidad
  - Notificación escalonada al personal de turno

## [Cifras] Resultados de la prueba piloto

99.2 % :: disponibilidad medida en 30 días
14 min :: tiempo medio de detección
11 :: equipos monitoreados

## [Cierre] Gracias

nombre.apellido@utp.ac.pa
