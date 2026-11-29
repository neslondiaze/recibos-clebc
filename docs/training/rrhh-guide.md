# Guía RRHH - Sistema de Recibos CLEBC

## Índice
1. [Introducción](#introducción)
2. [Acceso al Portal RRHH](#acceso-al-portal-rrhh)
3. [Carga Masiva de Empleados](#carga-masiva-de-empleados)
4. [Gestión de Períodos de Nómina](#gestión-de-períodos-de-nómina)
5. [Validación y Corrección de Errores](#validación-y-corrección-de-errores)
6. [Generación de Recibos Masivos](#generación-de-recibos-masivos)
7. [Portal del Empleado (Vista RRHH)](#portal-del-empleado-vista-rrhh)
8. [Reportes y Exportaciones](#reportes-y-exportaciones)
9. [Preguntas Frecuentes](#preguntas-frecuentes)

---

## Introducción

Esta guía está dirigida al equipo de **Recursos Humanos** de CLEBC. Cubre las operaciones diarias de gestión de nómina: carga de datos, validación, generación de recibos y soporte a empleados.

### Accesos
- **Portal RRHH**: `https://recibos.clebc.cl/rrhh` (o `/admin` con rol RRHH)
- **Portal Empleado**: `https://recibos.clebc.cl` (para pruebas)

### Flujo Mensual Típico

```
Día 1-5    │ Carga datos variables (horas extra, bonos, descuentos)
Día 5-10   │ Validación y corrección de errores
Día 10     │ Cierre período (bloquea más cargas)
Día 11-15  │ Generación recibos masivos
Día 15     │ Pago / Entrega recibos a empleados
Día 16+    │ Consultas, correcciones, reportes
```

---

## Acceso al Portal RRHH

### Login

1. Navegar a `https://recibos.clebc.cl/rrhh`
2. Credenciales corporativas + **2FA obligatorio**
3. Dashboard RRHH muestra:
   - Período actual y estado
   - Cargas pendientes de validación
   - Errores por resolver
   - Empleados sin datos en período actual

### Navegación Principal

| Sección | Descripción |
|---------|-------------|
| **Dashboard** | Resumen estado actual, alertas, accesos rápidos |
| **Empleados** | Lista, búsqueda, ficha, importación |
| **Períodos** | Gestión ciclos de nómina |
| **Cargas** | Historial cargas, validación, errores |
| **Recibos** | Generados, descarga, re-generación |
| **Reportes** | Exportaciones, auditoría, métricas |

---

## Carga Masiva de Empleados

### Cuándo Usar

- **Ingreso masivo**: Nuevos contratos, temporales, practicantes
- **Actualización masiva**: Reajustes, cambios cargo/área, nuevos beneficios
- **Período nuevo**: Cargar variables de nómina (horas extra, bonos)

### Plantilla Oficial

Descargar: **Empleados → Importar → Descargar plantilla**

**Archivo**: `plantilla_empleados.xlsx`

### Columnas de la Plantilla (Empleados Maestros)

| Columna | Obligatorio | Formato | Ejemplo | Validación |
|---------|-------------|---------|---------|------------|
| `rut` | ✅ | XX.XXX.XXX-X | 12.345.678-9 | RUT chileno válido, único |
| `nombre` | ✅ | Texto | Juan Pérez González | 2-100 chars |
| `email` | ✅ | Email | juan.perez@clebc.cl | Único, dominio corporativo |
| `cargo` | ✅ | Texto | Analista Senior | Catálogo cargos |
| `area` | ✅ | Texto | Tecnología | Catálogo áreas |
| `fecha_ingreso` | ✅ | YYYY-MM-DD | 2023-03-15 | No futura |
| `sueldo_base` | ✅ | Entero CLP | 1200000 | > sueldo mínimo |
| `telefono` | ❌ | +56 9 XXXX XXXX | +56 9 1234 5678 | Formato chileno |
| `banco` | ❌ | Texto | Banco Estado | Catálogo bancos |
| `tipo_cuenta` | ❌ | vista/ahorro | vista | Enum |
| `numero_cuenta` | ❌ | Texto | 12345678901 | Si banco ≠ vacío |

### Columnas de la Plantilla (Variables Periódicas)

**Archivo**: `plantilla_variables_nomina.xlsx`

| Columna | Obligatorio | Formato | Ejemplo |
|---------|-------------|---------|---------|
| `rut` | ✅ | XX.XXX.XXX-X | 12.345.678-9 |
| `periodo_id` | ✅ | UUID | 550e8400-e29b... |
| `horas_ordinarias` | ✅ | Entero | 180 |
| `horas_extra_50` | ❌ | Entero | 10 |
| `horas_extra_100` | ❌ | Entero | 5 |
| `bono_produccion` | ❌ | Entero CLP | 50000 |
| `bono_colacion` | ❌ | Entero CLP | 42000 |
| `bono_movilizacion` | ❌ | Entero CLP | 35000 |
| `descuento_salud` | ❌ | Entero CLP | 35000 |
| `descuento_afp` | ❌ | Entero CLP | 55000 |
| `descuento_seguro_cesantia` | ❌ | Entero CLP | 5000 |
| `otros_descuentos` | ❌ | Entero CLP | 0 |
| `observaciones` | ❌ | Texto | "Horas extra proyecto X" |

### Proceso de Importación Paso a Paso

#### 1. Preparar Archivo
- Usar plantilla oficial (no modificar columnas)
- Un empleado por fila
- Sin filas vacías ni totales al final
- Encoding: **UTF-8**

#### 2. Subir y Validar
1. **Empleados → Importar** (o **Períodos → [Período] → Cargar datos**)
2. Seleccionar archivo → **Validar**
3. Esperar procesamiento (segundos a minutos según tamaño)

#### 3. Revisar Resultados

**Pantalla de validación muestra 3 pestañas**:

| Pestaña | Qué Ver | Acción |
|---------|---------|--------|
| ✅ **Válidas** | Filas que pasarán | Verificar conteo esperado |
| ⚠️ **Advertencias** | Datos inusuales pero válidos | Revisar y confirmar |
| ❌ **Errores** | Filas que NO se importan | **Corregir obligatoriamente** |

#### 4. Corregir Errores (Si los hay)

**Opción A: Corregir en Excel y recargar**
1. Click **Descargar reporte errores** (XLSX con columna "Error")
2. Corregir en Excel
3. Volver a **Validar**

**Opción B: Corregir en línea (pocos errores)**
1. Click **Editar** en fila con error
2. Corregir campo
3. **Guardar** → Re-validar automático

#### 5. Confirmar Carga
- Solo si **Errores = 0**
- Click **Confirmar carga**
- Recibir confirmación: "X registros importados correctamente"

---

## Gestión de Períodos de Nómina

### Vista de Períodos (RRHH)

| Columna | Descripción |
|---------|-------------|
| **Nombre** | Ej. "Enero 2025" |
| **Fechas** | Inicio - Fin - Pago |
| **Estado** | Borrador / Validando / Cerrado / Pagado |
| **Empleados** | Con datos / Total activos |
| **Errores** | Cantidad errores pendientes |
| **Acciones** | Cargar, Ver, Cerrar, Generar |

### Crear Período (Solo Admin, RRHH colabora)

**RRHH proporciona a Admin**:
- Nombre período
- Fechas inicio/fin/pago
- Confirmación lista de empleados activos

### Trabajar Período en Estado "Validando"

**Acciones disponibles**:
1. **Cargar datos** → Subir variables periódicas
2. **Ver errores** → Lista consolidada
3. **Descargar plantilla** → Para nueva carga
4. **Ver resumen** → Totales por concepto

### Cerrar Período (Decisión RRHH + Admin)

**Checklist antes de cerrar**:
- [ ] 100% empleados con datos cargados (o justificados)
- [ ] 0 errores críticos
- [ ] Advertencias revisadas y aceptadas
- [ ] Totales cuadrados con planilla fuente
- [ ] Aprobación Jefe RRHH / Director

**Acción**: Admin cierra → Estado `Cerrado` → Disponible **Generar recibos**

---

## Validación y Corrección de Errores

### Tipos de Errores Comunes

| Código Error | Descripción | Causa Común | Solución |
|--------------|-------------|-------------|----------|
| `EMP_NOT_FOUND` | RUT no existe en maestros | Empleado nuevo no cargado | Cargar empleado primero |
| `PERIOD_MISMATCH` | periodo_id no coincide | Archivo de otro período | Verificar periodo_id en plantilla |
| `HOURS_EXCEEDED` | Horas > 300/mes | Error digitación | Verificar con jefe directo |
| `OVERTIME_EXCEEDED` | Horas extra > 80/mes | Límite legal | Ajustar o justificar |
| `SALARY_MISMATCH` | Sueldo base ≠ maestro | Reajuste no reflejado | Actualizar maestro o confirmar |
| `DISCOUNT_EXCEEDS` | Descuentos > 50% bruto | Error fórmula | Revisar cálculos AFP/Salud |
| `DUPLICATE_RUT` | RUT repetido en archivo | Copia/pegue incorrecto | Eliminar duplicados |
| `INVALID_FORMAT` | Formato inválido | CSV encoding / separadores | Re-exportar UTF-8, coma |

### Flujo de Corrección Recomendado

```
1. Descargar reporte errores (XLSX)
   ↓
2. Filtrar por "Error" (columna severity)
   ↓
3. Agrupar por tipo de error (columna error_code)
   ↓
4. Corregir en lote en Excel (buscar/reemplazar, fórmulas)
   ↓
5. Guardar como CSV UTF-8
   ↓
6. Recargar → Validar → Confirmar
   ↓
7. Repetir hasta 0 errores
```

### Advertencias: ¿Ignorar o Corregir?

| Advertencia | Cuando Ignorar | Cuando Corregir |
|-------------|----------------|-----------------|
| Horas extra inusuales | Proyecto especial documentado | Error digitación obvio |
| Sueldo base distinto | Reajuste oficial del mes | Sin justificación |
| Bono muy alto | Bono anual/navidad | No corresponde al período |
| Descuento bajo | Préstamo pagado | Error cálculo AFP |

> **Regla de oro**: Si no puedes justificar la advertencia en 30 segundos → Corregir.

---

## Generación de Recibos Masivos

### Prerrequisitos
- Período en estado **Cerrado**
- Carga de datos confirmada (0 errores)
- Autorización Admin / Jefe RRHH

### Proceso

1. **Períodos → [Período Cerrado] → Generar recibos**
2. Opciones de generación:
   - **Todos los empleados activos** (recomendado)
   - **Solo con datos cargados**
   - **Por filtro**: Área, Cargo, Tipo contrato
3. Click **Generar** → Confirma: "Generar recibos para X empleados?"
4. Job se ejecuta en background (Celery)

### Monitoreo en Tiempo Real

**Pestaña "Tareas → Generación recibos"**:

| Métrica | Qué Indica |
|---------|------------|
| **Progreso** | X / Y empleados procesados |
| **Velocidad** | ~50-100 recibos/minuto |
| **Estados** | Generado ✅ / Error ❌ / Pendiente ⏳ |
| **Tiempo estimado** | Basado en velocidad actual |

### Qué Hacer Si Hay Errores de Generación

1. Click en fila con error → Ver detalle
2. Errores típicos:
   - **PDF generation failed**: Plantilla corrupta, fuente faltante → Contactar DevOps
   - **S3 upload failed**: Credenciales, espacio, red → Contactar DevOps
   - **Data incomplete**: Empleado sin sueldo base → Corregir maestro → Re-generar
3. **Re-generar seleccionados**: Solo los fallidos

### Verificación Post-Generación

**Checklist obligatorio**:
- [ ] Total recibos = Empleados esperados
- [ ] 0 recibos en estado "Error"
- [ ] Muestreo aleatorio 5-10 PDFs: datos correctos, formato OK
- [ ] Totales bruto/liquido cuadrados con planilla
- [ ] Descargar ZIP completo → Verificar integridad

### Entrega a Empleados

| Método | Cuándo Usar | Cómo |
|--------|-------------|------|
| **Portal Empleado** | Estándar | Automático al generar |
| **Email individual** | Si empleado lo solicita | Recibos → Acciones → Enviar por email |
| **ZIP masivo** | Entrega física/USB | Recibos → Exportar → ZIP por área |
| **Impresión** | Empleados sin acceso digital | Recibos → Imprimir (lote) |

---

## Portal del Empleado (Vista RRHH)

### Qué Ve el Empleado

RRHH puede **simular vista empleado** para soporte:

1. **Empleados → [Empleado] → Ver portal** (botón "Vista empleado")
2. Se abre en nueva pestaña con rol empleado

### Funcionalidades Empleado

| Función | Descripción |
|---------|-------------|
| **Dashboard** | Recibos disponibles, alertas, próximo pago |
| **Mis Recibos** | Lista histórica, filtro por año/mes |
| **Ver Recibo** | Vista HTML + Download PDF |
| **Imprimir** | Botón directo a impresión PDF |
| **Configurar 2FA** | Primera vez / Reconfigurar |
| **Códigos Respaldo** | Ver/Descargar códigos de emergencia |
| **Perfil** | Ver datos personales (solo lectura) |
| **Notificaciones** | Email/Push nuevos recibos |

### Soporte Común Empleados

| Consulta | Respuesta RRHH |
|----------|----------------|
| "No veo mi recibo" | Verificar: ¿Período generado? ¿Empleado activo? ¿Filtro año correcto? |
| "PDF no abre" | Sugerir: Descargar → Abrir en Adobe/Chrome, no visor Windows |
| "Datos incorrectos" | Verificar en maestro → Si error: Admin corrige → Re-generar |
| "Olvidé contraseña/2FA" | Admin → Restablecer credenciales → Envía email temporal |
| "Quiero recibos antiguos" | Portal tiene histórico completo (7 años legal) |

---

## Reportes y Exportaciones

### Reportes Disponibles (RRHH)

| Reporte | Descripción | Formato | Frecuencia |
|---------|-------------|---------|------------|
| **Resumen Período** | Totales por concepto, conteos | PDF/XLSX | Mensual |
| **Detalle Empleados** | Bruto, descuentos, líquido por empleado | XLSX | Mensual |
| **Comparativo Mensual** | Evolución últimos 12 meses | PDF/XLSX | Mensual |
| **Por Área/Cargo** | Agrupado por centro de costo | XLSX | Mensual |
| **Horas Extra** | Detalle horas extra por empleado | XLSX | Mensual |
| **Bonos/Descuentos** | Desglose variables | XLSX | Mensual |
| **Pendientes Pago** | Empleados sin cuenta bancaria | XLSX | Pre-pago |
| **Auditoría Cargas** | Quién cargó, cuándo, errores | CSV/PDF | Bajo demanda |

### Generar Reporte

1. **Reportes → [Tipo reporte]**
2. Seleccionar filtros: Período, Área, Cargo, Estado
3. Click **Generar** → Descarga automática
4. Para reportes grandes (>10k filas): Se notifica por email cuando listo

### Exportar Recibos (Masivo)

1. **Recibos → Filtrar por período**
2. Seleccionar: Todos / Por área / Selección manual
3. **Acciones → Exportar ZIP**
4. Opciones:
   - **Un ZIP**: Todos en uno (máx 500MB)
   - **ZIP por área**: Carpeta por área
   - **ZIP por empleado**: Carpeta por empleado
5. Incluye: PDF recibo + CSV metadatos

---

## Preguntas Frecuentes

### Carga de Datos

**P: ¿Puedo cargar datos de varios períodos a la vez?**
R: No. Cada carga es para un período específico (`periodo_id` obligatorio). Cargar período por período.

**P: ¿Qué pasa si cargo dos veces el mismo empleado en un período?**
R: La segunda carga **sobrescribe** la primera (última gana). Se registra en auditoría.

**P: ¿Puedo cargar solo algunos empleados?**
R: Sí. El archivo puede tener subconjunto. Los no incluidos mantienen datos previos (o 0 si primera carga).

**P: ¿Cómo cargo horas extra de fin de semana vs festivo?**
R: `horas_extra_50` = 50% recargo (sábados), `horas_extra_100` = 100% recargo (domingos/festivos). El sistema calcula automáticamente.

### Períodos

**P: ¿Puedo modificar un período Cerrado?**
R: No directamente. Requiere **Reabrir** (Solo Admin, con justificación). Anula recibos generados.

**P: ¿Qué pasa si me equivoqué en fecha pago?**
R: Si período en `Borrador` o `Validando`: Editar. Si `Cerrado`: Reabrir → Editar → Cerrar.

**P: ¿Puedo tener dos períodos abiertos a la vez?**
R: Sí. Pero recomendado: cerrar anterior antes de abrir siguiente para evitar confusiones.

### Recibos

**P: ¿El empleado ve el recibo inmediato al generar?**
R: Sí, portal se actualiza en tiempo real. Email notificación según config (inmediato o digest diario).

**P: ¿Puedo generar recibo de un solo empleado?**
R: Sí. En **Recibos → Filtrar empleado → Acciones → Generar recibo individual**.

**P: ¿Cómo manejo empleado que se fue a mitad de mes?**
R: Cargar días trabajados en `horas_ordinarias` proporcionales. Sistema calcula parte proporcional.

**P: ¿Los recibos tienen firma digital?**
R: PDF incluye hash SHA-256, timestamp y datos empresa. Válido legalmente como documento electrónico.

### Errores y Soporte

**P: Error "S3 upload failed" al generar recibos**
R: Contactar DevOps inmediatamente. No reintentar masivamente. Verificar credenciales MinIO/S3.

**P: Empleado dice que su líquido no cuadra**
R: 1) Verificar recibo PDF vs planilla fuente. 2) Revisar descuentos AFP/Salud (cambian por tramos). 3) Verificar bonos no imponibles vs imponibles.

**P: ¿Dónde veo logs de qué hizo cada usuario?**
R: **Admin → Auditoría** (si tienes rol) o solicitar a Admin.

---

## Checklist Mensual RRHH

### Pre-Carga (Días 1-3)
- [ ] Recibir planillas de jefes de área (horas extra, bonos)
- [ ] Verificar empleados nuevos/bajas con RRHH maestro
- [ ] Descargar plantilla variables período actual
- [ ] Preparar archivo CSV/XLSX validado

### Carga y Validación (Días 3-8)
- [ ] Subir archivo → Validar
- [ ] Revisar TODOS los errores (0 objetivo)
- [ ] Revisar advertencias (justificar o corregir)
- [ ] Confirmar carga
- [ ] Verificar resumen: conteo empleados, totales conceptos

### Cierre y Generación (Días 8-12)
- [ ] Confirmar con Jefe RRHH: "Datos listos para cerrar"
- [ ] Admin cierra período
- [ ] Generar recibos masivos
- [ ] Monitorear job hasta 100% completado
- [ ] Verificación muestreo 10 recibos aleatorios

### Post-Generación (Días 12-15)
- [ ] Confirmar entrega portal/email funcionando
- [ ] Responder consultas empleados (primeros 2 días)
- [ ] Generar reportes para Contabilidad
- [ ] Archivar planillas fuente (7 años)
- [ ] Reportar incidencias a Admin/DevOps

---

## Contactos

| Tema | Contacto | Canal |
|------|----------|-------|
| Dudas carga/validación | Jefe RRHH | Slack #clebc-rrhh |
| Errores técnicos | DevOps | Slack #clebc-devops |
| Configuración períodos | Admin | Slack @admin |
| Urgencia pago | Director RRHH | Teléfono directo |
| Capacitación | Tech Lead | Slack @tech-lead |

---

*Versión 1.0 - Actualizado: 2025-01-15*
*Próxima revisión: 2025-04-15*