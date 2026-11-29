# UAT Feedback Form - Evaluación de Usabilidad, Rendimiento y Accesibilidad

## Instrucciones
Completar **un formulario por participante** al finalizar cada scenario o al final de la jornada UAT.
Entregar a Test Lead (QA) para consolidación.

---

## Datos del Evaluador

| Campo | Valor |
|-------|-------|
| **Nombre** | |
| **Rol** | ☐ Admin / ☐ RRHH / ☐ Empleado / ☐ Ops / ☐ QA |
| **Email** | |
| **Fecha** | |
| **Scenario(s) evaluados** | ☐ 1 ☐ 2 ☐ 3 ☐ 4 ☐ 5 / ☐ Todos |
| **Dispositivo principal** | ☐ Desktop / ☐ Laptop / ☐ Tablet / ☐ Móvil |
| **Navegador** | ☐ Chrome / ☐ Firefox / ☐ Safari / ☐ Edge |
| **Tiempo usando sistema** | ☐ Primera vez / ☐ < 1 semana / ☐ 1-4 semanas / ☐ > 1 mes |

---

## Sección 1: Usabilidad (Escala 1-5)

**Escala**: 1 = Muy malo / 2 = Malo / 3 = Regular / 4 = Bueno / 5 = Excelente

| # | Aspecto | Puntuación (1-5) | Comentarios / Ejemplos |
|---|---------|------------------|------------------------|
| **1.1** | **Navegación general**: Menús, breadcrumbs, flujo lógico entre pantallas | | |
| **1.2** | **Formularios**: Claridad labels, validación en tiempo real, mensajes error, autocomplete | | |
| **1.3** | **Tablas/Listas**: Ordenamiento, filtros, paginación, acciones en fila, densidad info | | |
| **1.4** | **Modales/Dialogs**: Tamaño adecuado, foco teclado, cierre (ESC, click fuera, botón), scroll | | |
| **1.5** | **Feedback visual**: Loading states, toasts/notificaciones, confirmaciones, estados vacíos | | |
| **1.6** | **Consistencia**: Colores, tipografía, iconografía, terminología, patrones UI | | |
| **1.7** | **Eficiencia**: Clicks para tareas comunes, atajos teclado, búsqueda global, bulk actions | | |
| **1.8** | **Prevención errores**: Confirmaciones destructivas, validación previa, undo/redo | | |
| **1.9** | **Ayuda contextual**: Tooltips, help text, tour onboarding, documentación accesible | | |
| **1.10** | **Satisfacción general**: ¿Recomendarías este sistema a un colega? (NPS implícito) | | |

**Promedio Usabilidad**: ___ / 5.0

---

## Sección 2: Rendimiento Percibido (Escala 1-5)

**Escala**: 1 = Muy lento / 2 = Lento / 3 = Aceptable / 4 = Rápido / 5 = Muy rápido

| # | Aspecto | Puntuación (1-5) | Comentarios / Situación |
|---|---------|------------------|------------------------|
| **2.1** | **Carga inicial**: Login → Dashboard (primer acceso) | | |
| **2.2** | **Navegación entre secciones**: Admin ↔ RRHH ↔ Empleados ↔ Períodos | | |
| **2.3** | **Carga tablas grandes**: 50+ filas con filtros/ordenamiento | | |
| **2.4** | **Validación archivo carga**: CSV/XLSX 50 filas → resultado validación | | |
| **2.5** | **Generación recibos masivos**: 50 recibos → progreso → completado | | |
| **2.6** | **Descarga PDF individual**: Click → descarga → abrir en visor | | |
| **2.7** | **Descarga ZIP masivo**: 50 PDFs → ZIP → extraer | | |
| **2.8** | **Impresión PDF**: Abrir → dialogo impresión → salida papel/PDF | | |
| **2.9** | **Exportar auditoría**: 100+ registros → CSV/PDF/XLSX | | |
| **2.10** | **Responsividad UI**: Transiciones, animaciones, sin freezes | | |

**Promedio Rendimiento**: ___ / 5.0

---

## Sección 3: Accesibilidad (Sí / No / Parcial / No Aplica)

| # | Criterio WCAG 2.1 AA | Cumple | Evidencia / Comentario |
|---|----------------------|--------|------------------------|
| **3.1** | **Teclado**: Toda funcionalidad accesible solo con Tab/Enter/Esc/Flechas | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.2** | **Foco visible**: Outline/focus ring claro en todos los elementos interactivos | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.3** | **Orden foco**: Lógico (izq→der, sup→inf), no salta elementos, modales trap focus | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.4** | **Screen Reader**: NVDA/VoiceOver anuncia labels, roles, estados, errores | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.5** | **ARIA**: landmarks, live regions, aria-labels, aria-describedby correctos | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.6** | **Contraste**: Texto ≥ 4.5:1, UI ≥ 3:1 (botones, bordes, foco) | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.7** | **Zoom 200%**: Contenido legible, sin overlap, scroll solo vertical | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.8** | **Modo alto contraste OS**: UI funcional, bordes visibles, iconos distinguibles | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.9** | **Textos alternativos**: Imágenes, iconos decorativos (aria-hidden), gráficos | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.10** | **Formularios**: Labels asociados, required indicado, errores anunciados, autocomplete | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.11** | **Tablas**: Headers `<th>`, scope, caption, celdas asociadas | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |
| **3.12** | **Idioma**: `lang="es"`, cambios de idioma anunciados | ☐ Sí ☐ No ☐ Parcial ☐ N/A | |

**Barreras Críticas Encontradas** (bloquean uso por persona con discapacidad):
1. ________________________________________________
2. ________________________________________________
3. ________________________________________________

---

## Sección 4: Defectos Reportados

| # | Severidad | Scenario/Paso | Descripción Breve | Workaround | Reporte Creado (ID) |
|---|-----------|---------------|-------------------|------------|---------------------|
| 1 | ☐ CRITICAL ☐ HIGH ☐ MED ☐ LOW | | | | |
| 2 | ☐ CRITICAL ☐ HIGH ☐ MED ☐ LOW | | | | |
| 3 | ☐ CRITICAL ☐ HIGH ☐ MED ☐ LOW | | | | |
| 4 | ☐ CRITICAL ☐ HIGH ☐ MED ☐ LOW | | | | |
| 5 | ☐ CRITICAL ☐ HIGH ☐ MED ☐ LOW | | | | |

*(Añadir filas si más defectos)*

---

## Sección 5: Comentarios Libres

### Lo Mejor (Top 3)
1. ________________________________________________
2. ________________________________________________
3. ________________________________________________

### Lo Peor / Más Frustrante (Top 3)
1. ________________________________________________
2. ________________________________________________
3. ________________________________________________

### Sugerencias de Mejora (Priorizadas)
1. ________________________________________________
2. ________________________________________________
3. ________________________________________________

### Casos de Uso No Cubiertos
______________________________________________________________________________
______________________________________________________________________________

### Comentarios Adicionales
______________________________________________________________________________
______________________________________________________________________________
______________________________________________________________________________

---

## Sección 6: Verificación de Criterios de Pase

| Criterio | Cumple | Evidencia |
|----------|--------|-----------|
| **Usabilidad ≥ 4.0** | ☐ Sí ☐ No | Promedio: ___ |
| **Rendimiento ≥ 4.0** | ☐ Sí ☐ No | Promedio: ___ |
| **0 Barreras accesibilidad críticas** | ☐ Sí ☐ No | Ver Sección 3 |
| **Scenario(s) completados sin bloqueos** | ☐ Sí ☐ No | Ver defectos CRITICAL |
| **Recomendar para Go-Live** | ☐ Sí ☐ No | |

---

## Firma

**Evaluador**: _________________________ **Fecha**: _______________

**Test Lead (Recibido)**: _________________________ **Fecha**: _______________

---

## Consolidación (Solo Test Lead)

### Promedios Globales (Todos los Evaluadores)

| Métrica | Promedio | N Evaluadores | Decisión |
|---------|----------|---------------|----------|
| Usabilidad | ___ / 5.0 | | ☐ PASS ☐ FAIL |
| Rendimiento | ___ / 5.0 | | ☐ PASS ☐ FAIL |
| Accesibilidad (barreras críticas) | ___ | | ☐ PASS ☐ FAIL |

### Defectos Consolidados

| Severidad | Cantidad | Estado |
|-----------|----------|--------|
| CRITICAL | | ☐ 0 = PASS / ☐ >0 = FAIL |
| HIGH | | ☐ ≤3 = PASS / ☐ >3 = FAIL |
| MEDIUM | | Tracking |
| LOW | | Backlog |

### Decisión Final UAT

☐ **APROBADO - Go-Live Autorizado**
☐ **APROBADO CON CONDICIONES** (Fix HIGH en < 1 semana)
☐ **NO APROBADO - Requiere Correcciones** (CRITICAL o >3 HIGH)

**Próximos Pasos**: ________________________________________________
**Responsable Seguimiento**: ________________________________________
**Fecha Re-evaluación**: ____________________________________________

**Test Lead Firma**: _________________________ **Fecha**: _______________

---

*Versión 1.0 - Basado en ISO 9241-11 (Usabilidad), ISO 25010 (Calidad), WCAG 2.1 AA*