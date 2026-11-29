# Changelog

Todos los cambios notables en este proyecto se documentan en este archivo.

El formato está basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/),
y este proyecto se adhiere a [Semantic Versioning](https://semver.org/lang/es/).

---

## [v1.0.0] - 2025-01-15

### 🎉 Initial Release - Primera versión estable

#### ✨ Added - Nuevas Funcionalidades

**Autenticación y Seguridad**
- Sistema JWT con Access Token (15-30 min) + Refresh Token (7 días)
- Autenticación de dos factores (2FA) obligatoria con TOTP
- Códigos de respaldo (backup codes) - 10 códigos de un solo uso
- Rate limiting adaptativo por endpoint
- Password policy estricta (8+ chars, mayúscula, número, símbolo)
- Account lockout tras 5 intentos fallidos
- Logout de todos los dispositivos

**Portal Empleado**
- Dashboard personal con recibo reciente y próximos pagos
- Historial de recibos con filtros y búsqueda
- Descarga PDF y vista HTML de recibos
- Perfil editable (datos personales, contacto, banco)
- Configuración 2FA con QR code y códigos respaldo
- Centro de notificaciones
- Tema claro/oscuro

**Panel de Administración**
- CRUD completo de empleados (datos, contratos, documentos)
- Gestión de períodos de nómina (crear, abrir, cerrar, reabrir)
- Carga masiva de recibos (Excel/CSV) con validación automática
- Preview de carga con detección de errores/warnings
- Generación asíncrona de recibos PDF con firma digital
- Dashboard con métricas: empleados activos, recibos pendientes, alertas

**Generación de Recibos**
- Cálculo automático: haberes imponibles/no imponibles, descuentos legales/voluntarios
- Topes legales automáticos (colación, movilización, horas extra, tope imponible)
- Plantilla PDF profesional con logo CLEBC, QR verificación, hash SHA256
- Firma digital: hash SHA256 + QR de verificación online
- Generación asíncrona vía Celery workers
- Notificaciones email automáticas

**Reportes Legales**
- Libro de Remuneraciones (formato DT)
- Declaración Previred (AFP)
- Base imponible y retenciones (F29, F22)
- Costos por centro de costo
- Comparativo mensual
- Reportes programados (cron)

**API REST Completa**
- OpenAPI 3.1 / Swagger UI / ReDoc
- Autenticación Bearer Token
- Paginación, ordenación, filtros estándar
- Rate limiting headers
- Webhooks para eventos (receipt.generated, period.closed, etc.)

**Infraestructura**
- Docker Compose desarrollo/producción
- PostgreSQL 15 + Redis 7 + MinIO
- Nginx reverse proxy con SSL/TLS
- Celery + Redis para background jobs
- Health checks y readiness probes

**Frontend Moderno**
- React 18 + TypeScript 5.9 + Vite 5
- Tailwind CSS 3.4 + Design Tokens
- React Router 6 + React Hook Form + Zod
- Axios con interceptors (auto-refresh token)
- Storybook 8 + Chromatic
- PWA ready (Service Worker)

**Design System**
- Design Tokens centralizados (JSON, CSS, TS, Figma)
- Paleta CLEBC: Primary #FC8C12, Secondary #EFDCC3
- Componentes: Button, Input, Card, Table, Badge, Modal, QRCodeDisplay, BackupCodes, Tabs, Dropdown, Pagination
- Storybook 8 con Chromatic
- Dark mode preparado

**Testing y Calidad**
- Backend: pytest + pytest-asyncio + factory_boy (coverage >80%)
- Frontend: Vitest + React Testing Library + MSW (coverage >80%)
- E2E: Playwright (flujos críticos)
- Storybook + Chromatic (visual testing)
- CI/CD: GitHub Actions (lint, test, build, deploy)

#### 🔧 Changed - Cambios

- N/A (primera versión)

#### 🗑️ Removed - Eliminado

- N/A (primera versión)

#### 🔒 Security - Seguridad

- Headers de seguridad: HSTS, CSP, X-Frame-Options, X-Content-Type-Options
- Sanitización de inputs (Zod/Pydantic)
- Prepared statements (SQLAlchemy)
- Secrets management (External Secrets Operator / Vault)
- Audit logging completo
- CORS configurado restrictivamente

---

## [v0.9.0] - 2024-12-20

### 🚀 Release Candidate

#### Added
- Core authentication system (JWT + 2FA)
- Employee management CRUD
- Basic payroll period management
- File upload with validation
- Basic receipt generation
- Docker Compose setup
- Initial CI/CD pipeline

#### Changed
- Refactored auth service for better token handling
- Improved database schema with proper indexes

#### Fixed
- RUT validation edge cases
- Token refresh race conditions
- PDF generation memory leaks

---

## [v0.5.0] - 2024-11-15

### 🏗️ Alpha - Arquitectura Base

#### Added
- Project structure (monorepo)
- FastAPI backend skeleton
- React + Vite frontend skeleton
- PostgreSQL schema design
- Docker configuration
- Basic CI/CD

---

## Próximas Versiones (Roadmap)

### [v1.1.0] - Q1 2025
- [ ] Canary deployments
- [ ] Advanced report builder (drag & drop)
- [ ] Mobile app (React Native / PWA enhancements)
- [ ] Advanced analytics dashboard
- [ ] Audit log UI

### [v1.2.0] - Q2 2025
- [ ] Multi-tenant support
- [ ] Advanced workflow engine
- [ ] Integration with external payroll providers
- [ ] Mobile app native (React Native)
- [ ] AI-powered anomaly detection

### [v2.0.0] - Q3 2025
- [ ] Microservices architecture
- [ ] Event-driven architecture (Kafka)
- [ ] GraphQL API
- [ ] Advanced caching (Redis Cluster)
- [ ] Multi-region deployment

---

## Convenciones de Versionado

Este proyecto sigue [Semantic Versioning](https://semver.org/lang/es/):

```
MAJOR.MINOR.PATCH
  │      │      └── Patch: Bug fixes, sin breaking changes
  │      └── Minor: Nuevas features, backward compatible
  └── Major: Breaking changes
```

### Tipos de Cambios

| Prefijo | Descripción |
|---------|-------------|
| `Added` | Nuevas funcionalidades |
| `Changed` | Cambios en funcionalidad existente |
| `Deprecated` | Funcionalidades que serán removidas |
| `Removed` | Funcionalidades removidas |
| `Fixed` | Corrección de bugs |
| `Security` | Mejoras de seguridad |

### Convención de Commits

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`, `build`, `ci`, `revert`

---

## Enlaces

- [Repositorio](https://github.com/CLEBC/recibos-clebc)
- [Issues](https://github.com/CLEBC/recibos-clebc/issues)
- [Releases](https://github.com/CLEBC/recibos-clebc/releases)
- [Documentación](https://docs.clebc.cl)
- [API Docs](https://api.recibos.clebc.cl/docs)