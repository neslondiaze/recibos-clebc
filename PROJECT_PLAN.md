# PLAN DE PROYECTO: Sistema de Gestión de Recibos de Pago - CLEBC
**Proyecto:** Aplicación Web de Nómina y Recibos de Pago  
**Líder de Proyecto:** Cristian (Project Director)  
**Fecha:** 26/11/2026  
**Estado:** 🟢 Completo - Entregado al Inversor

---

## 1. RESUMEN EJECUTIVO

Desarrollo de una aplicación web completa para la gestión de recibos de pago del personal del Consejo Legislativo del Estado Bolivariano de Cojedes (CLEBC). El sistema permitirá al personal de RRHH cargar datos masivos (CSV, XLSX, PDF), almacenarlos en SQLite, y que los empleados consulten/descarguen sus recibos con autenticación 2FA.

---

## 2. ALCANCE FUNCIONAL

### 2.1 Módulos Principales

| Módulo | Descripción | Prioridad |
|--------|-------------|-----------|
| **Autenticación y Autorización** | Registro, login, 2FA (TOTP), roles (Admin, RRHH, Empleado) | 🔴 Crítica |
| **Carga Masiva (RRHH)** | Upload CSV/XLSX/PDF → Parsing → Validación → Persistencia | 🔴 Crítica |
| **Gestión de Empleados** | CRUD empleados, datos contractuales, histórico | 🔴 Crítica |
| **Generación de Recibos** | Motor de plantillas basado en RECIBOS.xlsx → PDF/HTML | 🔴 Crítica |
| **Portal Empleado** | Consulta, descarga, impresión de recibos propios | 🔴 Crítica |
| **Panel Admin** | Usuarios, auditoría, configuración, respaldos | 🟡 Alta |
| **Reportes y Auditoría** | Logs de acceso, trazabilidad de cargas, exportes | 🟡 Alta |

### 2.2 Reglas de Negocio Clave

- **Unicidad**: Un empleado = una cédula única
- **Períodos**: Quincenales (1-15 y 16-fin de mes)
- **Tipos de nómina**: OBREROS FIJOS, ADMINISTRATIVOS, etc.
- **Conceptos fijos**: Sueldo, Primas (Profesionalización, Antigüedad, Hijo), Retenciones (SSO, PF, FAOV, FJP, CATRACLEC, SIUNTRADELPOLECO)
- **Cálculo neto**: Σ Asignaciones - Σ Deducciones (± ajustes de centavos)
- **Formato de salida**: Réplica exacta del layout visual de RECIBOS.xlsx

---

## 3. ARQUITECTURA TÉCNICA

### 3.1 Stack Tecnológico

| Capa | Tecnología | Responsable |
|------|------------|-------------|
| **Backend API** | Python 3.11 + FastAPI | Nelson (Backend) |
| **Frontend** | React 18 + Vite + TypeScript | Noris (Frontend) |
| **UI/UX Design** | Penpot → Componentes React + TailwindCSS | Nordanis (UI/UX) |
| **Base de Datos** | SQLite (SQLAlchemy 2.0 + Alembic) | Nelson |
| **Auth/2FA** | JWT + pyotp (TOTP) + bcrypt | Nelson |
| **Procesamiento archivos** | pandas, openpyxl, pdfplumber | Nelson |
| **Generación PDF** | reportlab / weasyprint | Nelson |
| **Contenedores** | Docker + Docker Compose | Alfredo (DevOps) |
| **CI/CD** | GitHub Actions | Alfredo |
| **QA/Testing** | pytest + Playwright | Emilio (QA) |
| **Documentación** | OpenAPI/Swagger + MkDocs | Carlos (Docs) |
| **Seguridad** | Blue/Red Team validación | Lead_Blue / Lead_Red |

### 3.2 Topología de Despliegue (Docker Compose)

```
┌─────────────────────────────────────────────────────────────┐
│                      Docker Network                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   Frontend   │  │   Backend    │  │   Database   │       │
│  │  (Nginx +    │◄─│  (FastAPI    │◄─│  (SQLite     │       │
│  │   React)     │  │   + Uvicorn) │  │   Volume)    │       │
│  │   Puerto 80  │  │   Puerto 8000│  │              │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

---

## 4. DISEÑO DE BASE DE DATOS (SQLite)

### 4.1 Esquema Relacional

```sql
-- Tabla: usuarios (base para auth)
CREATE TABLE usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    nombre_completo VARCHAR(255) NOT NULL,
    cedula VARCHAR(20) UNIQUE,
    rol VARCHAR(20) NOT NULL DEFAULT 'empleado', -- admin, rrhh, empleado
    telefono VARCHAR(20),
    activo BOOLEAN DEFAULT 1,
    two_fa_secret VARCHAR(32),        -- TOTP secret (base32)
    two_fa_enabled BOOLEAN DEFAULT 0,
    two_fa_backup_codes TEXT,         -- JSON array de códigos de respaldo
    ultimo_acceso TIMESTAMP,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla: empleados (datos contractuales/nómina)
CREATE TABLE empleados (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER UNIQUE REFERENCES usuarios(id) ON DELETE CASCADE,
    cedula VARCHAR(20) UNIQUE NOT NULL,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100) NOT NULL,
    tipo_nomina VARCHAR(50) NOT NULL, -- 'OBREROS FIJOS', 'ADMINISTRATIVOS', etc.
    fecha_ingreso DATE NOT NULL,
    cargo VARCHAR(100),
    departamento VARCHAR(100) DEFAULT 'DIRECCIÓN DE TALENTO HUMANO',
    institucion VARCHAR(150) DEFAULT 'CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES',
    sueldo_base DECIMAL(12,2) DEFAULT 0,
    prima_profesionalizacion DECIMAL(12,2) DEFAULT 0,
    prima_antiguedad DECIMAL(12,2) DEFAULT 0,
    prima_hijo DECIMAL(12,2) DEFAULT 0,
    activo BOOLEAN DEFAULT 1,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla: conceptos (catálogo maestro de asignaciones/deducciones)
CREATE TABLE conceptos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo VARCHAR(30) UNIQUE NOT NULL, -- 'SUELDO', 'PRIMA_PROF', 'RET_SSO', etc.
    nombre VARCHAR(100) NOT NULL,
    tipo VARCHAR(10) NOT NULL CHECK (tipo IN ('ASIGNACION', 'DEDUCCION')),
    es_fijo BOOLEAN DEFAULT 1,          -- Si es fijo para todos o variable por empleado
    valor_por_defecto DECIMAL(12,2) DEFAULT 0,
    formula VARCHAR(255),               -- Expresión para cálculo dinámico (opcional)
    orden INTEGER DEFAULT 0,
    activo BOOLEAN DEFAULT 1
);

-- Tabla: periodos (quincenas)
CREATE TABLE periodos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    anio INTEGER NOT NULL,
    mes INTEGER NOT NULL CHECK (mes BETWEEN 1 AND 12),
    quincena INTEGER NOT NULL CHECK (quincena IN (1, 2)), -- 1=1-15, 2=16-fin
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE NOT NULL,
    fecha_procesamiento DATE,
    estado VARCHAR(20) DEFAULT 'abierto', -- 'abierto', 'procesando', 'cerrado', 'publicado'
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(anio, mes, quincena)
);

-- Tabla: recibos (cabecera del recibo por empleado/período)
CREATE TABLE recibos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    empleado_id INTEGER NOT NULL REFERENCES empleados(id),
    periodo_id INTEGER NOT NULL REFERENCES periodos(id),
    fecha_emision DATE NOT NULL DEFAULT CURRENT_DATE,
    total_asignaciones DECIMAL(12,2) DEFAULT 0,
    total_deducciones DECIMAL(12,2) DEFAULT 0,
    neto_a_cobrar DECIMAL(12,2) DEFAULT 0,
    ajuste_centavos DECIMAL(12,2) DEFAULT 0, -- ±0.01 para redondeo
    estado VARCHAR(20) DEFAULT 'borrador', -- 'borrador', 'generado', 'entregado', 'anulado'
    archivo_pdf_path VARCHAR(500),
    hash_contenido VARCHAR(64),           -- SHA256 para integridad
    generado_por INTEGER REFERENCES usuarios(id),
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(empleado_id, periodo_id)
);

-- Tabla: recibo_detalle (líneas de asignaciones/deducciones por recibo)
CREATE TABLE recibo_detalle (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recibo_id INTEGER NOT NULL REFERENCES recibos(id) ON DELETE CASCADE,
    concepto_id INTEGER NOT NULL REFERENCES conceptos(id),
    valor DECIMAL(12,2) NOT NULL,
    orden INTEGER DEFAULT 0
);

-- Tabla: cargas_masivas (auditoría de uploads RRHH)
CREATE TABLE cargas_masivas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    archivo_original VARCHAR(255) NOT NULL,
    tipo_archivo VARCHAR(10) NOT NULL, -- 'CSV', 'XLSX', 'PDF'
    registros_procesados INTEGER DEFAULT 0,
    registros_exitosos INTEGER DEFAULT 0,
    registros_con_error INTEGER DEFAULT 0,
    detalles_errores TEXT,              -- JSON con errores por fila
    estado VARCHAR(20) DEFAULT 'pendiente', -- 'pendiente', 'procesando', 'completado', 'fallido'
    subido_por INTEGER REFERENCES usuarios(id),
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finalizado_en TIMESTAMP
);

-- Tabla: auditoria_logs (trazabilidad completa)
CREATE TABLE auditoria_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER REFERENCES usuarios(id),
    accion VARCHAR(50) NOT NULL,        -- 'LOGIN', 'UPLOAD', 'DOWNLOAD', 'GENERATE', 'DELETE', etc.
    entidad VARCHAR(50),                -- 'recibos', 'empleados', 'usuarios', etc.
    entidad_id INTEGER,
    detalle TEXT,                       -- JSON con datos relevantes
    ip_origen VARCHAR(45),
    user_agent TEXT,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Índices para performance
CREATE INDEX idx_recibos_empleado_periodo ON recibos(empleado_id, periodo_id);
CREATE INDEX idx_recibos_estado ON recibos(estado);
CREATE INDEX idx_auditoria_usuario_fecha ON auditoria_logs(usuario_id, creado_en);
CREATE INDEX idx_cargas_estado_fecha ON cargas_masivas(estado, creado_en);
```

### 4.2 Datos Semilla (Conceptos Maestros)

| Código | Nombre | Tipo | Orden |
|--------|--------|------|-------|
| SUELDO | SUELDO | ASIGNACION | 1 |
| PRIMA_PROF | PRIMA DE PROFESIONALIZACION | ASIGNACION | 2 |
| PRIMA_ANT | PRIMA POR ANTIGÜEDAD | ASIGNACION | 3 |
| PRIMA_HIJO | PRIMA POR HIJO | ASIGNACION | 4 |
| RET_SSO | RETENCION S.S.O. | DEDUCCION | 1 |
| RET_PF | RETENCION P.F | DEDUCCION | 2 |
| RET_FAOV | RETENCION F.A.O.V. | DEDUCCION | 3 |
| RET_FJP | RETENCION F.J.P | DEDUCCION | 4 |
| RET_CATRACLEC | RETENCION CATRACLEC | DEDUCCION | 5 |
| RET_SIUN | RETENCION SIUNTRADELPOLECO | DEDUCCION | 6 |

---

## 5. DISEÑO DE API (FastAPI - Endpoints Principales)

### 5.1 Autenticación
```
POST   /api/v1/auth/register           # Registro público (solo empleado) / admin crea RRHH
POST   /api/v1/auth/login              # Login → access_token + refresh_token
POST   /api/v1/auth/refresh            # Refresh access token
POST   /api/v1/auth/2fa/setup          # Generar secret TOTP + QR code
POST   /api/v1/auth/2fa/verify         # Verificar código TOTP
POST   /api/v1/auth/2fa/disable        # Desactivar 2FA (con código válido)
GET    /api/v1/auth/me                 # Perfil usuario autenticado
PUT    /api/v1/auth/me                 # Actualizar perfil
```

### 5.2 Empleados (RRHH/Admin)
```
GET    /api/v1/empleados               # Listar con filtros/paginación
POST   /api/v1/empleados               # Crear empleado
GET    /api/v1/empleados/{id}          # Detalle empleado
PUT    /api/v1/empleados/{id}          # Actualizar empleado
DELETE /api/v1/empleados/{id}          # Desactivar (soft delete)
GET    /api/v1/empleados/{id}/recibos  # Historial de recibos del empleado
```

### 5.3 Carga Masiva (RRHH)
```
POST   /api/v1/cargas/upload           # Subir archivo CSV/XLSX/PDF
GET    /api/v1/cargas                  # Historial de cargas
GET    /api/v1/cargas/{id}             # Detalle de carga + errores
POST   /api/v1/cargas/{id}/reprocesar  # Reintentar fallidos
GET    /api/v1/cargas/plantilla        # Descargar plantilla CSV/XLSX
```

### 5.4 Períodos (Admin/RRHH)
```
GET    /api/v1/periodos                # Listar períodos
POST   /api/v1/periodos                # Crear período
PUT    /api/v1/periodos/{id}/cerrar    # Cambiar estado a 'cerrado'/'publicado'
GET    /api/v1/periodos/actual         # Período activo
```

### 5.5 Recibos
```
GET    /api/v1/recibos                 # Listar (filtros: empleado, período, estado)
POST   /api/v1/recibos/generar         # Generar masivo por período (RRHH/Admin)
GET    /api/v1/recibos/{id}            # Detalle recibo (JSON)
GET    /api/v1/recibos/{id}/pdf        # Descargar PDF
GET    /api/v1/recibos/{id}/html       # Vista HTML para imprimir
POST   /api/v1/recibos/{id}/regenerar  # Regenerar individual
```

### 5.6 Portal Empleado (Solo lectura propia)
```
GET    /api/v1/portal/mis-recibos      # Mis recibos paginados
GET    /api/v1/portal/mis-recibos/{id}/pdf
GET    /api/v1/portal/mis-recibos/{id}/html
```

### 5.7 Admin
```
GET    /api/v1/admin/usuarios          # Gestión usuarios
PUT    /api/v1/admin/usuarios/{id}/rol # Cambiar rol
GET    /api/v1/admin/auditoria         # Logs de auditoría
GET    /api/v1/admin/estadisticas      # Dashboard stats
POST   /api/v1/admin/backup            # Backup SQLite
```

---

## 6. DISEÑO UI/UX (Nordanis)

### 6.1 Paleta de Colores (Extraída de logo.png)

| Uso | Color | HEX | RGB |
|-----|-------|-----|-----|
| **Primario (Brand)** | Naranja CLEBC | `#FC8C12` | 252, 140, 18 |
| **Primario Hover** | Naranja oscuro | `#F98F1D` | 249, 143, 29 |
| **Primario Light** | Naranja claro | `#FC9F3B` | 252, 159, 59 |
| **Secundario** | Beige cálido | `#EFDCC3` | 239, 220, 195 |
| **Fondo tarjetas** | Crema suave | `#DED0C0` | 222, 208, 192 |
| **Fondo página** | Gris muy claro | `#E6E0DB` | 230, 224, 219 |
| **Texto principal** | Gris oscuro | `#333333` | 51, 51, 51 |
| **Texto secundario** | Gris medio | `#666666` | 102, 102, 102 |
| **Éxito** | Verde | `#27AE60` | 39, 174, 96 |
| **Advertencia** | Ámbar | `#F39C12` | 243, 156, 18 |
| **Error** | Rojo | `#E74C3C` | 231, 76, 60 |
| **Blanco puro** | White | `#FFFFFF` | 255, 255, 255 |

### 6.2 Pantallas Principales

| Pantalla | Descripción | Componentes Clave |
|----------|-------------|-------------------|
| **Login / Registro** | Formulario limpio, toggle 2FA, logo centrado | Card, Input, Button, QR Code (2FA setup) |
| **Dashboard Admin** | KPIs: empleados, recibos pendientes, cargas recientes | Stats Cards, Charts, Activity Feed |
| **Dashboard RRHH** | Acciones rápidas: Subir nómina, Ver período actual | Upload Zone, Period Selector, Quick Stats |
| **Portal Empleado** | Lista de mis recibos, búsqueda por período | Table, Download/Print Buttons, Empty State |
| **Gestión Empleados** | Tabla CRUD, modal formulario, validaciones | DataTable, Modal Form, Toast Notifications |
| **Carga Masiva** | Drag & Drop, preview, validación fila a fila | DropZone, Preview Table, Progress Bar, Error Report |
| **Generación Recibos** | Selector período, barra progreso, log resultados | Stepper, Progress, Results Table |
| **Visor Recibo** | Réplica visual exacta del Excel, botones PDF/Print | Receipt Component, Toolbar |

### 6.3 Componentes de Recibo (Réplica Visual)

El componente `ReciboPago` debe replicar **exactamente** el layout de RECIBOS.xlsx:

```
┌─────────────────────────────────────────────────────────────┐
│  CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES      │
│  DIRECCIÓN DE TALENTO HUMANO                                │
│                                                      FECHA:  │
│  RECIBO DE PAGO                                             │
├─────────────────────────────────────────────────────────────┤
│  TIPO DE NOMINA: [OBREROS FIJOS]      FECHA DE INGRESO: [ ] │
│  APELLIDOS Y NOMBRES: [NOMBRE]        CÉDULA: [12345678]    │
├─────────────────────────────────────────────────────────────┤
│  CONCEPTO                    │ ASIGNACIÓN  │  DEDUCCIÓN     │
│  ────────────────────────────┼─────────────┼──────────────  │
│  SUELDO                      │    95.00    │                │
│  PRIMA DE PROFESIONALIZACION │     0.00    │                │
│  PRIMA POR ANTIGÜEDAD        │    24.70    │                │
│  PRIMA POR HIJO              │     6.25    │                │
│  ────────────────────────────┼─────────────┼──────────────  │
│  RETENCION S.S.O.            │             │     4.65       │
│  RETENCION P.F               │             │     0.58       │
│  RETENCION F.A.O.V.          │             │     1.26       │
│  RETENCION F.J.P             │             │     3.78       │
│  RETENCION CATRACLEC         │             │     9.50       │
│  RETENCION SIUNTRADELPOLECO  │             │     0.48       │
│  ────────────────────────────┼─────────────┼──────────────  │
│  TOTAL                       │   125.95    │    20.25       │
├─────────────────────────────────────────────────────────────┤
│  PERÍODO: DEL [01/04/2026] AL [15/04/2026]   NETO: 105.71  │
└─────────────────────────────────────────────────────────────┘
```

---

## 7. PROCESAMIENTO DE ARCHIVOS (Nelson)

### 7.1 Formato de Entrada Esperado (CSV/XLSX)

| Columna | Tipo | Requerido | Ejemplo |
|---------|------|-----------|---------|
| cedula | string | Sí | `9590877` |
| nombres | string | Sí | `FRANCISCO` |
| apellidos | string | Sí | `SISO` |
| tipo_nomina | string | Sí | `OBREROS FIJOS` |
| fecha_ingreso | date | Sí | `2006-04-17` |
| sueldo_base | decimal | Sí | `95.00` |
| prima_profesionalizacion | decimal | No | `0` |
| prima_antiguedad | decimal | No | `24.70` |
| prima_hijo | decimal | No | `6.25` |
| retencion_sso | decimal | No | `4.65` |
| retencion_pf | decimal | No | `0.58` |
| retencion_faov | decimal | No | `1.26` |
| retencion_fjp | decimal | No | `3.78` |
| retencion_catraclec | decimal | No | `9.50` |
| retencion_siun | decimal | No | `0.48` |
| periodo_anio | int | Sí | `2026` |
| periodo_mes | int | Sí | `4` |
| periodo_quincena | int | Sí | `1` |

### 7.2 Procesamiento PDF
- Usar `pdfplumber` para extraer tablas
- Mapeo heurístico basado en posiciones conocidas del template
- Validación cruzada con datos existentes en BD

### 7.3 Validaciones
- Cédula única por empleado
- Período existente y en estado 'abierto' o 'procesando'
- Valores numéricos ≥ 0
- Neto = ΣAsignaciones - ΣDeducciones ± 0.01

---

## 8. SEGURIDAD (Blue Team / Red Team)

### 8.1 Medidas Defensivas (Lead_Blue + Equipo Blue)
- Rate limiting en auth (5 req/min login, 10 req/min register)
- Headers de seguridad: CSP, HSTS, X-Frame-Options, X-Content-Type-Options
- Sanitización de uploads (validación MIME, extensión, contenido)
- Logs de auditoría inmutables (append-only)
- Encriptación en reposo para secrets (2FA secrets, backup codes)
- Sesiones JWT con expiración corta (15min access, 7d refresh)
- Bloqueo de cuenta tras 5 intentos fallidos (15 min)

### 8.2 Validación Ofensiva (Lead_Red + Equipo Red)
- Pentest de autenticación (bypass 2FA, fuerza bruta, enum usuarios)
- Pruebas de inyección SQL en endpoints de búsqueda/filtros
- Path traversal en descarga de PDFs
- XSS en campos de texto (nombres, conceptos)
- IDOR en acceso a recibos ajenos
- Subida de archivos maliciosos (polyglots, XXE en XLSX)
- Revisión de configuración Docker (rootless, capabilities)

### 8.3 Matriz de Responsabilidades Seguridad

| Área | Blue Team | Red Team | Cristian (Gobernanza) |
|------|-----------|----------|----------------------|
| Configuración Docker | Hardening | Validar | Aprobar |
| Código Backend | SAST/DAST | Exploit dev | Revisar hallazgos |
| Frontend | CSP, Sanitización | XSS/CSRF tests | Aprobar mitigaciones |
| Base de Datos | Cifrado, least privilege | SQLi, data exfil | Validar postura |
| Autenticación | MFA, rate limit | Bypass, enum | Decidir riesgo aceptable |

---

## 9. PLAN DE TRABAJO Y CRONOGRAMA

### Fase 1: Fundación (Semana 1-2) 🔴 EN PROGRESO
| Tarea | Responsable | Estado | Dependencia |
|-------|-------------|--------|-------------|
| Inicializar repo Git + estructura carpetas | Cristian | 🟡 En Progreso | - |
| Configurar Docker Compose base (db, backend, frontend) | Alfredo | 🔴 Pendiente | Repo listo |
| Definir modelos SQLAlchemy + migración Alembic inicial | Nelson | 🔴 Pendiente | Docker DB |
| Crear esquema BD en SQLite + datos semilla (conceptos) | Nelson | 🔴 Pendiente | Modelos |
| Configurar FastAPI base + healthcheck + CORS | Nelson | 🔴 Pendiente | Docker |
| Configurar React + Vite + TypeScript + Tailwind | Noris | 🔴 Pendiente | Docker |
| Diseñar sistema de colores + tokens en Tailwind | Nordanis | 🔴 Pendiente | Paleta logo |

### Fase 2: Autenticación y Núcleo (Semana 2-3)
| Tarea | Responsable | Estado | Dependencia |
|-------|-------------|--------|-------------|
| Implementar auth JWT + bcrypt + registro/login | Nelson | 🔴 Pendiente | Modelos User |
| Implementar 2FA TOTP (setup, verify, backup codes) | Nelson | 🔴 Pendiente | Auth base |
| Middleware de autorización por roles | Nelson | 🔴 Pendiente | Auth |
| Login/Register UI + 2FA setup flow | Noris + Nordanis | 🔴 Pendiente | API Auth |
| Protección de rutas frontend por rol | Noris | 🔴 Pendiente | Auth UI |

### Fase 3: Gestión Empleados y Períodos (Semana 3-4)
| Tarea | Responsable | Estado | Dependencia |
|-------|-------------|--------|-------------|
| CRUD Empleados API + validaciones | Nelson | 🔴 Pendiente | Auth, Modelos |
| CRUD Períodos API | Nelson | 🔴 Pendiente | Modelos |
| UI Gestión Empleados (tabla, modal, búsqueda) | Noris + Nordanis | 🔴 Pendiente | API Empleados |
| UI Períodos (crear, listar, cambiar estado) | Noris + Nordanis | 🔴 Pendiente | API Períodos |

### Fase 4: Carga Masiva y Procesamiento (Semana 4-5)
| Tarea | Responsable | Estado | Dependencia |
|-------|-------------|--------|-------------|
| Parser CSV/XLSX con pandas + validación fila a fila | Nelson | 🔴 Pendiente | Modelos, Períodos |
| Parser PDF (pdfplumber) | Nelson | 🔴 Pendiente | Parser base |
| Endpoint upload + procesamiento asíncrono | Nelson | 🔴 Pendiente | Parser |
| UI Carga Masiva (drag-drop, preview, error report) | Noris + Nordanis | 🔴 Pendiente | API Upload |
| Generación plantilla descargable | Nelson | 🔴 Pendiente | Esquema datos |

### Fase 5: Generación de Recibos (Semana 5-6) 🔴 CRÍTICA
| Tarea | Responsable | Estado | Dependencia |
|-------|-------------|--------|-------------|
| Motor de plantillas PDF (reportlab/weasyprint) | Nelson | 🔴 Pendiente | Esquema recibos |
| Réplica exacta layout RECIBOS.xlsx | Nelson + Nordanis | 🔴 Pendiente | Análisis visual |
| Cálculo automático totales + neto | Nelson | 🔴 Pendiente | Conceptos |
| Generación masiva por período (background job) | Nelson | 🔴 Pendiente | Motor PDF |
| Endpoint descarga PDF + vista HTML print | Nelson | 🔴 Pendiente | Motor PDF |
| UI Visor Recibo (componente réplica visual) | Noris + Nordanis | 🔴 Pendiente | Diseño aprobado |
| Portal Empleado (mis recibos, filtros, descarga) | Noris + Nordanis | 🔴 Pendiente | API Recibos |

### Fase 6: Admin, Auditoría y Pulimiento (Semana 6-7)
| Tarea | Responsable | Estado | Dependencia |
|-------|-------------|--------|-------------|
| Panel Admin (usuarios, roles, stats) | Noris + Nordanis | 🔴 Pendiente | Auth roles |
| Logs de auditoría completos | Nelson | 🔴 Pendiente | Middleware |
| Backup/Restore SQLite | Alfredo + Nelson | 🔴 Pendiente | Docker volumes |
| Testing E2E (Playwright) | Emilio | 🔴 Pendiente | Funcionalidad completa |
| Testing Unit/Integration (pytest) | Emilio + Nelson | 🔴 Pendiente | Código estable |
| Documentación API (OpenAPI) + User Guide | Carlos | 🔴 Pendiente | Features done |
| Hardening Docker (non-root, read-only, secrets) | Alfredo | 🔴 Pendiente | Docker base |

### Fase 7: Validación Seguridad y Entrega (Semana 7-8)
| Tarea | Responsable | Estado | Dependencia |
|-------|-------------|--------|-------------|
| Revisión Blue Team (config, logs, hardening) | Lead_Blue + Equipo | 🔴 Pendiente | Fase 6 done |
| Pentest Red Team (auth, upload, IDOR, XSS) | Lead_Red + Equipo | 🔴 Pendiente | Fase 6 done |
| Corrección hallazgos Críticos/Alto | Nelson/Alfredo/Noris | 🔴 Pendiente | Reportes Red/Blue |
| Validación QA final (Emilio) | Emilio | 🔴 Pendiente | Correcciones |
| Despliegue producción + smoke tests | Alfredo | 🔴 Pendiente | QA pass |
| Entrega documentación + credenciales | Cristian + Carlos | 🔴 Pendiente | Todo aprobado |

---

## 10. GESTIÓN DE RIESGOS

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| Complejidad réplica exacta PDF del Excel | Alta | Alto | Spike técnico semana 1; Nordanis valida pixel-perfect |
| Parsing PDF poco fiable | Media | Medio | Priorizar CSV/XLSX; PDF como bonus con validación manual |
| Cambios en formato de nómina futuro | Media | Medio | Tabla `conceptos` extensible; configuración por tipo nómina |
| Rendimiento generación masiva PDF | Baja | Alto | Generación async + cola; paginación en portal |
| Fuga de datos sensibles (cédulas, salarios) | Baja | Crítico | Cifrado en reposo, logs sin PII, RBAC estricto |
| Disponibilidad Docker en producción | Baja | Alto | Healthchecks, restart policies, backups automáticos |

---

## 11. CRITERIOS DE ACEPTACIÓN (Definition of Done)

### Funcionalidad Core
- [ ] RRHH sube CSV/XLSX → datos persisten en BD sin duplicados
- [ ] Empleado ve solo sus recibos tras login + 2FA
- [ ] PDF generado coincide visualmente con RECIBOS.xlsx (±1mm)
- [ ] Admin gestiona usuarios, roles, períodos, ve auditoría
- [ ] Carga masiva reporta errores fila a fila con detalle

### Calidad Técnica
- [ ] Cobertura tests ≥ 80% (unit) + 100% critical paths (E2E)
- [ ] 0 vulnerabilidades Críticas/Alta en reporte Red Team
- [ ] 0 hallazgos Blue Team sin mitigación documentada
- [ ] Build Docker < 5 min; Imagen < 1.5GB
- [ ] API response time < 500ms (p95) en local

### Documentación
- [ ] OpenAPI/Swagger actualizado
- [ ] Manual de usuario (RRHH, Empleado, Admin)
- [ ] Guía de despliegue y backup/restore
- [ ] Diagrama arquitectura + decisiones técnicas (ADR)

---

## 12. COMUNICACIÓN Y REPORTES

| Evento | Frecuencia | Formato | Audiencia |
|--------|------------|---------|-----------|
| Daily Standup (interno equipo) | Diario | 15 min sync | Equipo Díaz Tech |
| Reporte Semanal Avance | Viernes | Notion (MCP) + Email | Inversor + Cristian |
| Demo Sprint | Quincenal | Videollamada + Grabación | Inversor |
| Informe Seguridad | Por fase | PDF + Notion | Inversor + Cristian |
| Entrega Final | Fin proyecto | Repo + Docs + Credenciales | Inversor |

---

## 13. PRÓXIMOS PASOS INMEDIATOS (Acciones de Cristian)

1. **Crear estructura de repositorio Git** con carpetas por servicio
2. **Inicializar Docker Compose** con 3 servicios (db, backend, frontend)
3. **Delegar a Nelson**: Modelos SQLAlchemy + Migración inicial + Datos semilla
4. **Delegar a Alfredo**: Docker Compose base + Volúmenes + Healthchecks
5. **Delegar a Nordanis**: Tokens de color Tailwind + Design System base
6. **Delegar a Noris**: Scaffold React + Vite + TS + Routing + Auth context
6. **Configurar MCP Notion** para reportes automatizados al inversor

---

## 14. AUTORIZACIÓN REQUERIDA

> **Para proceder con la delegación al equipo, requiero tu confirmación como Inversor:**
>
> - [ ] **Aprobar** este plan tal como está → Inicio inmediato Fase 1
> - [ ] **Aprobar con ajustes** → Especificar cambios en observaciones
> - [ ] **Requerir más detalle** → En qué sección necesitas profundidad
>
> **Observaciones del Inversor:**
> ________________________________________________________________
> ________________________________________________________________
> ________________________________________________________________

---

**Firma Digital - Cristian (Project Director)**  
**Fecha:** 23/11/2026  
**Versión:** 1.0