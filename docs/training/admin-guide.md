# Guía de Administrador - Sistema de Recibos CLEBC

## Índice
1. [Introducción](#introducción)
2. [Acceso al Panel de Administración](#acceso-al-panel-de-administración)
3. [Gestión de Usuarios](#gestión-de-usuarios)
4. [Gestión de Períodos de Nómina](#gestión-de-períodos-de-nómina)
5. [Carga Masiva de Datos](#carga-masiva-de-datos)
6. [Generación de Recibos](#generación-de-recibos)
7. [Auditoría y Logs](#auditoría-y-logs)
8. [Configuración del Sistema](#configuración-del-sistema)
9. [Solución de Problemas Comunes](#solución-de-problemas-comunes)

---

## Introducción

Esta guía cubre las tareas administrativas del Sistema de Recibos CLEBC. El panel de administración está disponible en:

- **Producción**: `https://recibos.clebc.cl/admin`
- **Staging**: `https://staging.recibos.clebc.cl/admin`

### Roles y Permisos

| Rol | Permisos |
|-----|----------|
| **Super Admin** | Acceso total: usuarios, períodos, configuración, auditoría |
| **Admin RRHH** | Gestión empleados, períodos, carga datos, generación recibos |
| **Auditor** | Solo lectura: auditoría, reportes, exportación |

---

## Acceso al Panel de Administración

### 1. Login con 2FA

1. Navegar a la URL de administración
2. Ingresar credenciales (email + contraseña)
3. Completar autenticación de dos factores:
   - **App Authenticator**: Google Authenticator, Authy, 1Password
   - **Códigos de respaldo**: 10 códigos de un solo uso (guardar en lugar seguro)

```bash
# Si pierdes acceso 2FA, contactar a Super Admin para:
# 1. Revocar 2FA actual
# 2. Generar nuevos códigos de respaldo
# 3. Reconfigurar app authenticator
```

### 2. Dashboard Principal

Al ingresar verás:
- **Resumen rápido**: Empleados activos, períodos abiertos, recibos pendientes
- **Alertas**: Cargas con errores, períodos sin cerrar, backups fallidos
- **Accesos rápidos**: Crear empleado, Nuevo período, Cargar datos, Ver auditoría

---

## Gestión de Usuarios

### Crear Empleado

1. Ir a **Usuarios → Empleados → Nuevo**
2. Completar formulario obligatorio:
   - **RUT**: Formato `XX.XXX.XXX-X` (validación automática)
   - **Nombre completo**
   - **Email corporativo** (único)
   - **Cargo/Área**
   - **Fecha ingreso**
   - **Sueldo base** (CLP, sin puntos ni comas)
3. Opcional: Teléfono, dirección, cuenta bancaria
4. **Guardar** → El sistema genera credenciales temporales

### Editar Empleado

1. Buscar por RUT, nombre o email
2. Click en **Editar** (ícono lápiz)
3. Modificar campos permitidos
4. **Guardar cambios** → Se registra en auditoría

### Cambiar Estado

| Estado | Descripción | Acción |
|--------|-------------|--------|
| **Activo** | Acceso normal al portal | Por defecto al crear |
| **Inactivo** | Sin acceso, datos conservados | Click "Desactivar" |
| **Suspendido** | Acceso bloqueado temporal | Click "Suspender" |
| **Baja** | Empleado desvinculado | Proceso RRHH → "Dar de baja" |

> ⚠️ **Importante**: Dar de baja requiere período cerrado y recibos generados.

### Restablecer Contraseña / 2FA

1. Buscar empleado
2. Click **Acciones → Restablecer credenciales**
3. Se envía email con:
   - Contraseña temporal (expira en 24h)
   - Instrucciones para configurar 2FA
   - Códigos de respaldo nuevos

### Importar Empleados Masivamente

1. **Usuarios → Importar CSV/XLSX**
2. Descargar plantilla: `plantilla_empleados.xlsx`
3. Completar columnas obligatorias:
   ```
   rut,nombre,email,cargo,area,fecha_ingreso,sueldo_base,telefono,banco,tipo_cuenta,numero_cuenta
   ```
4. Subir archivo → **Validar** → Revisar errores → **Confirmar importación**

**Errores comunes**:
- RUT duplicado o formato inválido
- Email ya registrado
- Fecha ingreso futura
- Sueldo base no numérico

---

## Gestión de Períodos de Nómina

### Crear Período

1. Ir a **Nómina → Períodos → Nuevo período**
2. Completar:
   - **Nombre**: Ej. "Enero 2025"
   - **Fecha inicio**: Primer día del mes
   - **Fecha fin**: Último día del mes
   - **Fecha pago**: Día hábil posterior al cierre
3. **Crear** → Estado: `Borrador`

### Estados del Período

```
BORRADOR → VALIDANDO → CERRADO → PAGADO
    ↓           ↓           ↓
  (editar)  (cargar)   (generar)
              ↓
           ERRORES
```

| Estado | Acciones Permitidas | Quién |
|--------|---------------------|-------|
| **Borrador** | Editar fechas, eliminar | Admin |
| **Validando** | Cargar CSV/XLSX, ver errores | Admin RRHH |
| **Cerrado** | Generar recibos, no más cargas | Admin |
| **Pagado** | Solo consulta, exportar | Auditor |
| **Con Errores** | Ver errores, recargar datos | Admin RRHH |

### Cerrar Período

**Requisitos previos**:
- [ ] Al menos una carga de datos exitosa
- [ ] 0 errores críticos en validación
- [ ] Confirmación RRHH

**Proceso**:
1. Período en estado `Validando`
2. Click **Cerrar período**
3. Confirmar: "¿Cerrar período Enero 2025? No se podrán hacer más cargas"
4. Estado cambia a `Cerrado`
5. Disponible botón **Generar recibos**

### Reabrir Período (Excepcional)

Solo Super Admin:
1. Período en `Cerrado` o `Pagado`
2. **Acciones → Reabrir**
3. Justificación obligatoria (auditoría)
4. Estado vuelve a `Validando`
5. **Recibos ya generados se marcan como anulados**

---

## Carga Masiva de Datos

### Formatos Soportados

| Formato | Límite | Uso Recomendado |
|---------|--------|-----------------|
| **CSV** | 10,000 filas | Cargas simples, automatización |
| **XLSX** | 5,000 filas | Cargas complejas, fórmulas |

### Estructura de Archivo (Variables de Nómina)

Columnas obligatorias por fila (una por empleado):

```
rut,periodo_id,horas_ordinarias,horas_extra_50,horas_extra_100,bono_produccion,bono_colacion,bono_movilizacion,descuento_salud,descuento_afp,descuento_seguro_cesantia,otros_descuentos,observaciones
```

**Ejemplo**:
```csv
rut,periodo_id,horas_ordinarias,horas_extra_50,horas_extra_100,bono_produccion,bono_colacion,bono_movilizacion,descuento_salud,descuento_afp,descuento_seguro_cesantia,otros_descuestos,observaciones
12.345.678-9,uuid-periodo-enero-2025,180,10,5,50000,42000,35000,35000,55000,5000,0,
```

### Proceso de Carga

1. **Nómina → Períodos → [Período] → Cargar datos**
2. Seleccionar archivo → **Validar**
3. **Resultados de validación**:
   - ✅ **Válidas**: Filas listas para importar
   - ⚠️ **Advertencias**: Filas con datos inusuales (revisar)
   - ❌ **Errores**: Filas que NO se importarán (corregir y recargar)

### Tipos de Validación

| Validación | Severidad | Acción |
|------------|-----------|--------|
| RUT no existe en empleados | Error | Verificar RUT o crear empleado |
| Período no coincide | Error | Verificar periodo_id |
| Horas > 300/mes | Advertencia | Confirmar con jefe |
| Sueldo base ≠ registrado | Advertencia | Verificar si hubo reajuste |
| Descuentos > 50% bruto | Error | Revisar cálculos |
| Duplicados en archivo | Error | Eliminar duplicados |

### Confirmar Carga

1. Revisar resumen: `X válidas, Y advertencias, Z errores`
2. Si `Z = 0` → **Confirmar carga**
3. Estado período: `Validando` → listo para cerrar
4. Si `Z > 0` → **Descargar reporte errores** → Corregir → Recargar

---

## Generación de Recibos

### Generación Masiva

**Requisitos**:
- Período en estado `Cerrado`
- Carga de datos confirmada sin errores críticos

**Proceso**:
1. **Nómina → Períodos → [Período Cerrado] → Generar recibos**
2. Opciones:
   - **Todos los empleados** (por defecto)
   - **Solo activos**
   - **Por área/cargo** (filtro)
3. Click **Generar** → Job en background (Celery)
4. Ver progreso en **Tareas → Generación recibos**

### Monitoreo de Generación

| Estado | Descripción |
|--------|-------------|
| **Pendiente** | En cola |
| **Procesando** | Generando PDFs (X empleados/min) |
| **Completado** | Todos los PDFs generados y subidos a S3 |
| **Fallido** | Ver logs, reintentar |

### Verificar Recibos Generados

1. **Nómina → Recibos → Filtrar por período**
2. Verificar:
   - Total recibos = Empleados activos en período
   - Estados: `Generado` (verde), `Error` (rojo)
   - Click en recibo → Vista previa PDF

### Re-generar Recibos (Corrección)

Si hay error en datos después de generar:
1. Período debe estar en `Cerrado` (no `Pagado`)
2. **Acciones → Re-generar recibos**
3. Opciones:
   - **Todos**: Re-genera todo el período
   - **Seleccionados**: Solo empleados con error
4. Recibos anteriores se marcan `Anulado` (auditoría)

### Descargar Recibos (Admin)

- **ZIP individual**: Por empleado
- **ZIP masivo**: Todos del período (máx 500 MB)
- **Por área**: Filtrado por cargo/área

---

## Auditoría y Logs

### Acceso a Auditoría

**Admin → Auditoría** o **Nómina → Auditoría**

### Filtros Disponibles

| Filtro | Descripción |
|--------|-------------|
| **Fecha rango** | Desde / Hasta (máx 1 año) |
| **Usuario** | Quién realizó la acción |
| **Acción** | CREATE, UPDATE, DELETE, LOGIN, EXPORT, GENERATE |
| **Entidad** | Employee, Period, Receipt, Upload, Settings |
| **Severidad** | INFO, WARNING, ERROR, CRITICAL |

### Acciones Auditadas Críticas

| Acción | Entidad | Detalle Registrado |
|--------|---------|-------------------|
| Login/Logout | User | IP, User-Agent, 2FA status |
| Crear/Editar/Eliminar | Employee | Campos antes/después |
| Cerrar/Reabrir | Period | Usuario, justificación |
| Cargar datos | Upload | Archivo, filas, errores |
| Generar recibos | Receipt | Período, cantidad, usuario |
| Exportar reporte | Audit/Receipt | Filtros, formato, registros |
| Cambiar configuración | Settings | Clave, valor anterior/nuevo |
| Restablecer 2FA | User | Usuario afectado, admin que ejecutó |

### Exportar Reporte de Auditoría

1. Aplicar filtros deseados
2. Click **Exportar**
3. Formatos: **CSV** (análisis), **PDF** (archivo legal), **XLSX** (trabajo)
4. **Firma digital**: PDFs incluyen hash SHA-256 y timestamp

### Retención de Logs

| Tipo | Retención | Ubicación |
|------|-----------|-----------|
| Auditoría BD | 7 años (legal) | PostgreSQL `audit.audit_logs` |
| Logs aplicación | 90 días | Loki / Grafana |
| Logs acceso nginx | 30 días | S3 / CloudWatch |
| Backups auditoría | 1 año | S3 Glacier |

---

## Configuración del Sistema

### Acceso: Admin → Configuración

### Parámetros Generales

| Parámetro | Descripción | Valor Por Defecto |
|-----------|-------------|-------------------|
| `company_name` | Nombre empresa en recibos | "CLEBC" |
| `company_rut` | RUT empresa | "XX.XXX.XXX-X" |
| `company_address` | Dirección en recibos | "Santiago, Chile" |
| `default_currency` | Moneda | "CLP" |
| `timezone` | Zona horaria | "America/Santiago" |
| `receipt_footer` | Texto pie de página | "Documento electrónico válido..." |

### Parámetros de Nómina

| Parámetro | Descripción | Valor |
|-----------|-------------|-------|
| `max_overtime_hours_month` | Máx horas extra/mes | 80 |
| `colacion_daily_amount` | Colación diaria (CLP) | 4,200 |
| `movilizacion_daily_amount` | Movilización diaria (CLP) | 3,500 |
| `uf_value_auto_update` | Actualizar UF automático | true |
| `minimum_wage` | Sueldo mínimo (CLP) | 500,000 |

### Parámetros de Seguridad

| Parámetro | Descripción | Valor |
|-----------|-------------|-------|
| `session_timeout_minutes` | Timeout sesión | 480 (8h) |
| `max_login_attempts` | Intentos antes de bloqueo | 5 |
| `lockout_duration_minutes` | Duración bloqueo | 30 |
| `password_min_length` | Longitud mínima contraseña | 12 |
| `password_require_special` | Requerir carácter especial | true |
| `2fa_required_roles` | Roles que requieren 2FA | ["admin", "rrhh"] |

### Parámetros de Notificaciones

| Parámetro | Descripción |
|-----------|-------------|
| `smtp_host` | Servidor SMTP |
| `smtp_port` | Puerto (587 TLS, 465 SSL) |
| `smtp_user` | Usuario SMTP |
| `smtp_password` | Contraseña SMTP (secreto) |
| `notification_from_email` | Remitente emails |
| `slack_webhook_url` | Webhook Slack alertas |
| `notify_on_payroll_close` | Notificar al cerrar período |
| `notify_on_receipt_generate` | Notificar al generar recibos |
| `notify_on_backup_fail` | Notificar si backup falla |

> ⚠️ **Cambios en configuración**: Requieren confirmación y se registran en auditoría. Algunos requieren reinicio de servicios (se notifica).

---

## Solución de Problemas Comunes

### 1. Empleado no puede hacer login

**Síntomas**: "Credenciales inválidas" o "2FA requerido"

**Pasos**:
1. Verificar estado empleado: ¿Activo?
2. Verificar 2FA configurado: Admin → Usuario → Ver 2FA status
3. Si 2FA perdido: **Restablecer credenciales** (genera nuevos códigos respaldo)
4. Si cuenta bloqueada: Esperar 30 min o desbloquear manual (Admin → Usuario → Desbloquear)

### 2. Carga CSV falla con "Encoding error"

**Causa**: Archivo no es UTF-8

**Solución**:
```bash
# En Linux/Mac:
iconv -f ISO-8859-1 -t UTF-8 archivo_original.csv > archivo_utf8.csv

# En Excel: Guardar como → CSV UTF-8 (separado por comas)
```

### 3. Recibos no se generan (Job atascado)

**Síntomas**: Estado "Procesando" por > 30 min

**Pasos**:
1. **Tareas → Generación recibos** → Ver logs
2. Errores comunes:
   - **S3 upload failed**: Verificar credenciales MinIO/S3
   - **PDF generation error**: Verificar plantilla, fuentes
   - **Memory limit**: Aumentar memoria worker
3. **Reintentar**: Click "Reintentar fallidos" o "Re-generar período"

### 4. Período no se puede cerrar

**Causas típicas**:
- Carga con errores críticos sin resolver
- No hay ninguna carga confirmada
- Empleados sin sueldo base configurado

**Solución**: Revisar alertas en dashboard del período → Corregir → Revalidar

### 5. Error 500 en panel admin

**Pasos**:
1. Verificar logs: `docker compose logs backend | grep -i error`
2. Verificar métricas Grafana: CPU, Memory, DB connections
3. Si reciente deploy: **Rollback** (ver runbook deploy.md)
4. Contactar DevOps si persiste

### 6. Backup automático fallido

**Alerta**: "Backup failed" en Slack/Grafana

**Pasos**:
1. Verificar espacio disco: `df -h /backups`
2. Verificar BD accesible: `sqlite3 /data/recibos.db ".tables"`
3. Ejecutar backup manual: `./scripts/backup.sh`
4. Revisar cron: `docker compose logs backup`

---

## Contactos de Soporte

| Problema | Contacto | Canal |
|----------|----------|-------|
| Acceso / Credenciales | Admin Local | Slack #clebc-admin |
| Errores carga/generación | Equipo RRHH | Slack #clebc-rrhh |
| Problemas técnicos | DevOps | Slack #clebc-devops / PagerDuty |
| Configuración sistema | Tech Lead | Slack @tech-lead |
| Urgencia producción | On-Call | PagerDuty SEV-2 |

---

## Anexo: Atajos de Teclado (Panel Admin)

| Acción | Atajo |
|--------|-------|
| Buscar global | `Ctrl/Cmd + K` |
| Nuevo empleado | `Alt + N` |
| Nuevo período | `Alt + P` |
| Cargar datos | `Alt + C` |
| Generar recibos | `Alt + G` |
| Auditoría | `Alt + A` |
| Configuración | `Alt + S` |
| Ayuda contextual | `F1` |

---

*Versión 1.0 - Actualizado: 2025-01-15*
*Próxima revisión: 2025-04-15*