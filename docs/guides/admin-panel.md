# Panel de Administración

Guía completa del panel de administración para gestión de empleados, períodos y recibos.

## Acceso

```
URL: https://recibos.clebc.cl/admin
     http://localhost:3000/admin (desarrollo)

Roles permitidos: admin, supervisor (parcial), hr
```

---

## Dashboard Admin

### Métricas principales

| Métrica | Descripción |
|---------|-------------|
| **Empleados activos** | Total con contrato vigente |
| **Recibos pendientes** | Por generar/confirmar este mes |
| **Pagos procesados** | Últimos 30 días |
| **Alertas** | Contratos por vencer, errores de carga |

### Acciones rápidas

- [Nuevo empleado](#nuevo-empleado)
- [Crear período](#gestión-de-períodos)
- [Carga masiva](#carga-masiva-de-recibos)
- [Generar recibos](#generación-de-recibos)

---

## Gestión de Empleados

### Lista de empleados

**Columnas**: Nombre, RUT, Email, Cargo, Departamento, Contrato, Estado, Acciones

**Filtros**:
- Departamento
- Tipo de contrato
- Estado (Activo/Inactivo/Licencia)
- Búsqueda por nombre/RUT/email

**Acciones en lote**:
- Exportar CSV/Excel
- Cambiar estado
- Asignar departamento
- Enviar comunicación

### Ficha de empleado

#### Pestaña: Datos Personales
- Info básica (nombre, RUT, fecha nacimiento, nacionalidad)
- Contacto (email, teléfono, dirección, emergencia)
- Datos bancarios (banco, tipo cuenta, número, email facturación)

#### Pestaña: Contrato
- Tipo: Indefinido / Plazo fijo / Honorarios / Práctica
- Fechas: Inicio, término (si aplica), renovación
- Jornada: Completa / Parcial / Turnos
- Cargo y departamento
- Suficiencia: AFP, Salud, Seguro cesantía

#### Pestaña: Remuneración
- Sueldo base
- Bonos fijos (colación, movilización, otros)
- Variable: Comisiones, horas extra, productividad
- Histórico de cambios con fecha y autorización

#### Pestaña: Documentos
- Contrato firmado (PDF)
- Anexos y modificaciones
- Certificados (AFP, salud, antecedentes)
- Fotocopia cédula, certificado estudios

#### Pestaña: Recibos
- Historial completo con filtros
- Acceso a PDFs
- Estado de pago

#### Pestaña: Auditoría
- Log de cambios (quién, qué, cuándo)
- Accesos al sistema
- Descargas de documentos

### Nuevo empleado

**Wizard de 4 pasos**:

1. **Datos personales** → Validación RUT único, email único
2. **Contrato** → Tipo, fechas, cargo, depto, jornada
3. **Remuneración** → Base, bonos, variables
4. **Documentos** → Subida opcional (arrastrar y soltar)

**Validaciones**:
- RUT chileno válido (algoritmo dígito verificador)
- Email corporativo @clebc.cl o dominio autorizado
- Fechas coherentes (inicio < término)
- Sueldo ≥ mínimo legal

### Importar empleados (CSV/Excel)

```csv
rut,full_name,email,phone,address,role,department,contract_type,start_date,base_salary
12345678-9,"Juan Pérez","juan@clebc.cl","+56912345678","Av. Siempre Viva 123","employee","Tecnología","indefinite","2024-01-15",800000
```

- Plantilla descargable
- Validación previa con reporte de errores
- Preview antes de confirmar
- Rollback automático si hay errores

---

## Gestión de Períodos

### Estados de período

| Estado | Descripción | Acciones permitidas |
|--------|-------------|---------------------|
| `borrador` | En preparación | Editar, Cargar datos, Eliminar |
| `abierto` | Listo para carga | Cargar datos, Validar, Cerrar |
| `validando` | Verificando datos | Solo lectura |
| `cerrado` | Confirmado | Generar recibos, Reabrir (admin) |
| `pagado` | Procesado | Solo consulta |
| `anulado` | Cancelado | Solo consulta |

### Crear período

1. Seleccionar mes/año
2. Definir fechas: Inicio, fin, pago, cierre
3. Asignar responsable de validación
4. Configurar plantillas de conceptos

### Calendario de períodos

Vista visual tipo calendario con:
- Color por estado
- Fechas clave marcadas
- Alertas de vencimiento
- Drag & drop para ajustar fechas

---

## Carga Masiva de Recibos

### Formatos soportados

| Formato | Extensión | Límite filas |
|---------|-----------|--------------|
| Excel | `.xlsx` | 5,000 |
| CSV | `.csv` | 10,000 |
| JSON | `.json` | 5,000 |

### Columnas requeridas

```csv
employee_rut,period,base_salary,bonus_colacion,bonus_movilizacion,overtime_hours,overtime_rate,commission,other_earnings,afp_discount,health_discount,tax_discount,loan_discount,other_discounts
12345678-9,2025-01,800000,45000,35000,10,1.5,50000,0,80000,56000,45000,25000,0
```

### Proceso de carga

```mermaid
sequenceDiagram
    Admin->>Sistema: Subir archivo
    Sistema->>Sistema: Validar estructura
    Sistema->>Sistema: Validar RUTs existen
    Sistema->>Sistema: Calcular totales
    Sistema-->>Admin: Preview + Errores/Alertas
    Admin->>Sistema: Confirmar carga
    Sistema->>BD: Guardar en staging
    Sistema-->>Admin: Confirmación + Log
```

### Validaciones automáticas

- ✅ RUT existe y empleado activo en período
- ✅ Montos numéricos ≥ 0
- ✅ Horas extra ≤ 90/mes (legal)
- ✅ Descuentos ≤ 50% bruto (legal)
- ✅ Totales cuadran (bruto - descuentos = neto)
- ⚠️ Alertas: Variación > 20% vs mes anterior
- ⚠️ Alertas: Conceptos nuevos no mapeados

### Corrección de errores

- Descargar reporte de errores (Excel con fila, campo, error)
- Corregir en archivo original
- Re-subir (reemplaza solo filas con error)
- O editar inline en grilla de revisión

---

## Generación de Recibos

### Proceso automático

1. Período en estado `cerrado`
2. Botón **"Generar Recibos"**
3. Validación final de integridad
4. Generación PDF en background (job queue)
5. Notificación email a empleados
6. Cambio estado a `pagado`

### Opciones de generación

- **Todos los empleados** del período
- **Por departamento** (filtrado)
- **Selección manual** (checkboxes)
- **Re-generar** (sobrescribe existentes)

### Plantilla PDF

- Logo CLEBC + watermark de seguridad
- Datos empresa (RUT, dirección, giro)
- Datos empleado (RUT, cargo, fechas)
- Tabla haberes/descuentos con totales
- Firma digital (QR + hash)
- Código de verificación online

### Firmado digital

```python
# Proceso interno
pdf_bytes = generate_pdf(receipt_data)
hash_sha256 = hashlib.sha256(pdf_bytes).hexdigest()
qr_data = f"https://recibos.clebc.cl/verify/{receipt_id}?h={hash_sha256}"
pdf_final = embed_qr_and_hash(pdf_bytes, qr_data, hash_sha256)
store_pdf(pdf_final)
```

---

## Reportes y Exportación

### Reportes estándar

| Reporte | Descripción | Formatos |
|---------|-------------|----------|
| **Nómina** | Resumen por empleado | PDF, Excel, CSV |
| **Costos por depto** | Totales por centro de costo | Excel, CSV |
| **Comparativo** | Mes actual vs anterior | Excel, PDF |
| **Impuestos** | Base imponible, retenciones | Excel (F29, F22) |
| **AFP/Salud** | Declaración de cotizaciones | Previred, Excel |
| **Libro Remuneraciones** | Legal DT | PDF, TXT |

### Reportes personalizados

- **Query builder** visual (drag & drop)
- **Campos calculados** (fórmulas Excel-like)
- **Agrupaciones** multinivel
- **Filtros dinámicos** con parámetros
- **Programación** (diario, semanal, mensual)
- **Entrega**: Email, SFTP, API, carpeta compartida

---

## Configuración del Sistema

### Conceptos Remuneracionales

**Tipos**:
- `haberes_imponibles` (sueldo base, bonos, horas extra)
- `haberes_no_imponibles` (colación, movilización, viáticos)
- `descuentos_legales` (AFP, salud, impuestos)
- `descuentos_voluntarios` (préstamos, ahorro, sindicato)

**Atributos**:
- Código único (ej: `BASE`, `COLA`, `MOVI`, `HEXT`, `AFP`)
- Nombre visible
- Fórmula de cálculo (Python expression)
- Afecta: imponible, líquido, tributable
- Tope legal (si aplica)
- Orden de visualización

### Parámetros Generales

| Parámetro | Valor | Descripción |
|-----------|-------|-------------|
| `company_name` | CLEBC SpA | Razón social |
| `company_rut` | 76.123.456-7 | RUT empresa |
| `company_address` | Av. Principal 123, Santiago | Dirección |
| `min_salary` | 460000 | Sueldo mínimo legal |
| `max_overtime_monthly` | 90 | Horas extra máx/mes |
| `tax_brackets` | [...] | Tramos impuesto única |
| `afp_list` | [...] | AFPs disponibles |
| `health_list` | [...] | Isapres/Fonasa |

### Usuarios y Roles

**Crear usuario admin**:
1. Datos básicos + rol `admin`
2. Email de activación automático
3. Fuerza cambio password + 2FA en primer login

**Matriz de permisos**:

| Acción | Admin | HR | Supervisor | Employee |
|--------|-------|-----|------------|----------|
| Ver todos empleados | ✅ | ✅ | Su equipo | Solo sí mismo |
| Editar empleado | ✅ | ✅ | ❌ | ❌ |
| Crear período | ✅ | ✅ | ❌ | ❌ |
| Cargar recibos | ✅ | ✅ | ❌ | ❌ |
| Generar recibos | ✅ | ❌ | ❌ | ❌ |
| Ver reportes | Todos | Remuneraciones | Su equipo | ❌ |
| Configurar sistema | ✅ | ❌ | ❌ | ❌ |
| Auditar logs | ✅ | ❌ | ❌ | ❌ |

---

## Auditoría y Logs

### Eventos registrados

- Login/Logout (éxito y fallo)
- Cambios en empleados (campo, valor anterior, nuevo)
- Generación/Regeneración recibos
- Descargas masivas
- Cambios de configuración
- Accesos a reportes sensibles

### Consulta de logs

- Filtros: Fecha, usuario, acción, entidad, IP
- Exportación: CSV, JSON, SIEM (CEF)
- Retención: 2 años (configurable)
- Alertas: Patrones anómalos (muchos fallos login, descargas masivas fuera de horario)

---

## Mantenimiento

### Tareas programadas (Cron)

| Tarea | Frecuencia | Descripción |
|-------|------------|-------------|
| `cleanup_expired_tokens` | Cada hora | Limpia refresh tokens revocados |
| `send_period_reminders` | Diario 9:00 | Alertas períodos por cerrar |
| `generate_monthly_reports` | 1ro mes 06:00 | Reportes automáticos |
| `backup_database` | Diario 02:00 | Backup PostgreSQL comprimido |
| `rotate_logs` | Semanal | Comprime y archiva logs |
| `update_legal_parameters` | Mensual | Sueldo mínimo, UF, UTM |

### Comandos CLI útiles

```bash
# Ejecutar migraciones
docker-compose exec backend alembic upgrade head

# Crear migración
docker-compose exec backend alembic revision --autogenerate -m "descripcion"

# Seed datos iniciales
docker-compose exec backend python -m scripts.seed_data

# Backup manual
docker-compose exec postgres pg_dump -U clebc_user recibos_clebc | gzip > backup_$(date +%F).sql.gz

# Restaurar backup
gunzip -c backup_2025-01-15.sql.gz | docker-compose exec -T postgres psql -U clebc_user recibos_clebc

# Reindexar BD
docker-compose exec postgres psql -U clebc_user -d recibos_clebc -c "REINDEX DATABASE recibos_clebc;"

# Ver tamaño tablas
docker-compose exec postgres psql -U clebc_user -d recibos_clebc -c "
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables WHERE schemaname='public' ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;"
```