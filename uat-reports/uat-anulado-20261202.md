# Anulación Formal de Reporte UAT — Recibos CLEBC

## Referencia al reporte anulado

- **Reporte anulado**: `uat-reports/uat-summary-20261123_230643.md`
- **Fecha del reporte anulado**: Mon Nov 23 11:06:43 PM -04 2026
- **Detalle JSON asociado**: `uat-reports/uat-detailed-20261123_230643.json`
- **Ejecutado por**: nedp@nedp-pc

## Motivo de anulación

El reporte del 23/11/2026 es **inválido** por las siguientes razones:

| Métrica reportada | Valor | Estado esperado | Veredicto |
|-------------------|-------|-----------------|-----------|
| Total Tests | 0 | > 0 | ❌ Inválido |
| Tests Pasados | 0 | > 0 | ❌ Inválido |
| Tasa de Éxito | 0% | ≥ 90% (umbral mínimo) | ❌ Inválido |
| Decisión Go/No-Go | ✅ APROBADO PARA PRODUCCIÓN | No-Go (0 tests ejecutados) | ❌ Inválido |

El reporte declara «APROBADO PARA PRODUCCIÓN** con **0 tests ejecutados** y una **tasa de éxito del 0 %**, lo cual es contradictorio: no se puede aprobar para producción una suite que no se ha ejecutado. El detalle JSON asociado está vacío (`[]`), confirmando que no existen resultados de tests subyacentes.

## Reemplazo

Este reporte es reemplazado por `uat-reports/uat-summary-20261202.md`, generado en el marco de la tarea T-04 (re-ejecución del UAT), que contiene evidencia real de los intentos de ejecución y los bloqueos encontrados.

## Anulado por

- **Rol**: QA Engineer, célula Díaz Tech (Emilio)
- **Fecha**: Tue Dec 02 2026
- **Tarea**: T-04 — re-ejecución del UAT y anulación del reporte inválido
- **Delegado por**: Cristian (Project Director)

---

**Estado**: ANULADO — no tiene validez para decisiones de despliegue a producción.