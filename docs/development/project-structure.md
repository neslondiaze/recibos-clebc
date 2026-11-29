# Estructura del Proyecto

Visión general de la arquitectura de carpetas y organización del código.

## Estructura General

```
recibos-clebc/
├── .github/                    # GitHub Actions, ISSUE_TEMPLATES
├── backend/                    # API FastAPI (Python)
├── frontend/                   # React + Vite (TypeScript)
├── docs/                       # Documentación MkDocs
├── design-tokens/              # Design System (JSON, CSS, TS, Figma)
├── docker/                     # Dockerfiles por servicio
├── scripts/                    # Scripts utilitarios (seed, migraciones)
├── storage/                    # Volúmenes persistentes (dev)
├── .env.example                # Plantilla variables entorno
├── .env                        # Variables entorno (local, no commiteado)
├── .gitignore
├── .pre-commit-config.yaml     # Git hooks
├── docker-compose.yml          # Orquestación desarrollo
├── docker-compose.prod.yml     # Orquestación producción
├── mkdocs.yml                  # Config MkDocs
├── Makefile                    # Comandos comunes
├── README.md
├── PROJECT_PLAN.md
└── LICENSE
```

---

## Backend (FastAPI)

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app factory
│   ├── api/
│   │   ├── __init__.py
│   │   ├── router.py           # APIRouter principal
│   │   ├── deps.py             # Dependencies (auth, pagination, DB)
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py       # APIRouter v1
│   │       └── endpoints/
│   │           ├── __init__.py
│   │           ├── auth.py     # /auth/*
│   │           ├── users.py    # /users/*
│   │           ├── employees.py # /employees/*
│   │           ├── periods.py  # /periods/*
│   │           ├── uploads.py  # /uploads/*
│   │           ├── receipts.py # /receipts/*
│   │           ├── reports.py  # /reports/*
│   │           └── config.py   # /config/*
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py           # Settings (pydantic-settings)
│   │   ├── security.py         # JWT, passwords, 2FA, crypto
│   │   ├── database.py         # Engine, Session, Base
│   │   ├── exceptions.py       # Exception handlers
│   │   ├── logging.py          # Structured logging
│   │   └── middleware.py       # Custom middleware
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py             # Base model mixins
│   │   ├── auth/
│   │   │   ├── __init__.py
│   │   │   ├── user.py         # User, Session, LoginAttempt, BackupCode
│   │   │   └── enums.py        # Role, UserStatus
│   │   ├── hr/
│   │   │   ├── __init__.py
│   │   │   ├── employee.py     # Employee, Contract, SalaryHistory, Document, Dependent
│   │   │   └── enums.py        # ContractType, EmployeeStatus
│   │   ├── payroll/
│   │   │   ├── __init__.py
│   │   │   ├── period.py       # Period, PeriodEmployee
│   │   │   ├── receipt.py      # Receipt, Earning, Deduction
│   │   │   ├── upload.py       # Upload, UploadError
│   │   │   ├── concept.py      # Concept
│   │   │   └── enums.py        # PeriodStatus, ReceiptStatus, ConceptType
│   │   ├── config/
│   │   │   ├── __init__.py
│   │   │   ├── parameter.py    # SystemParameter
│   │   │   ├── afp.py          # AFP
│   │   │   ├── health.py       # HealthEntity
│   │   │   └── tax.py          # TaxBracket, UFUTMValue
│   │   └── audit/
│   │       ├── __init__.py
│   │       ├── log.py          # AuditLog
│   │       └── webhook.py      # WebhookEvent
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py             # Login, Token, 2FA, Password
│   │   ├── users.py            # User CRUD
│   │   ├── employees.py        # Employee, Contract, Document
│   │   ├── periods.py          # Period CRUD
│   │   ├── uploads.py          # Upload, Preview, Errors
│   │   ├── receipts.py         # Receipt, Verification
│   │   ├── reports.py          # Report requests
│   │   ├── config.py           # Concepts, Parameters
│   │   ├── pagination.py       # PageParams, PaginatedResponse
│   │   ├── errors.py           # ErrorResponse, ErrorDetail
│   │   └── common.py           # Base schemas, enums
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth.py             # Login, 2FA, tokens, passwords
│   │   ├── payroll.py          # Calculations, PDF generation
│   │   ├── email.py            # Templates, sending
│   │   ├── storage.py          # MinIO/S3 operations
│   │   ├── pdf.py              # WeasyPrint templates
│   │   ├── reports.py          # Report generators
│   │   ├── upload.py           # Parsing, validation
│   │   └── audit.py            # Audit logging
│   ├── tasks/
│   │   ├── __init__.py
│   │   ├── celery_app.py       # Celery config
│   │   ├── payroll.py          # Generate receipts, notifications
│   │   ├── email.py            # Async email sending
│   │   ├── reports.py          # Scheduled reports
│   │   └── maintenance.py      # Cleanup, backups
│   ├── db/
│   │   ├── __init__.py
│   │   ├── session.py          # AsyncSession, get_db
│   │   ├── init_db.py          # Seed data, superuser
│   │   └── base.py             # DeclarativeBase
│   └── utils/
│       ├── __init__.py
│       ├── rut.py              # RUT validation/formatting
│       ├── dates.py            # Date utilities
│       ├── currency.py         # CLP formatting
│       ├── validation.py       # Custom validators
│       └── helpers.py          # General helpers
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Fixtures, test DB
│   ├── unit/
│   │   ├── test_auth.py
│   │   ├── test_payroll.py
│   │   ├── test_rut.py
│   │   └── test_utils.py
│   ├── integration/
│   │   ├── test_auth_flow.py
│   │   ├── test_payroll_flow.py
│   │   ├── test_upload_flow.py
│   │   └── test_receipts.py
│   ├── fixtures/
│   │   ├── users.json
│   │   ├── employees.csv
│   │   └── payroll_data.xlsx
│   └── utils/
│       ├── auth.py
│       └── factories.py
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 001_initial.py
│       ├── 002_add_2fa.py
│       └── ...
├── scripts/
│   ├── seed_data.py
│   ├── create_superuser.py
│   └── migrate.py
├── requirements.txt
├── requirements-dev.txt
├── requirements-prod.txt
├── pyproject.toml
├── pytest.ini
├── .env.example
├── Dockerfile
├── Dockerfile.dev
└── .dockerignore
```

---

## Frontend (React + Vite)

```
frontend/
├── public/
│   ├── favicon.ico
│   ├── logo.png
│   ├── logo.svg
│   ├── manifest.json
│   └── robots.txt
├── src/
│   ├── main.tsx                    # Entry point
│   ├── App.tsx                     # Root component + Routes
│   ├── vite-env.d.ts
│   ├── styles/
│   │   ├── index.css               # Tailwind + CSS Variables
│   │   ├── variables.css           # CSS Custom Properties
│   │   └── globals.css             # Global styles
│   ├── types/
│   │   ├── index.ts                # Barrel export
│   │   ├── auth.ts                 # User, Token, Permissions
│   │   ├── employee.ts             # Employee, Contract, Document
│   │   ├── payroll.ts              # Period, Receipt, Upload
│   │   ├── reports.ts              # Report types
│   │   ├── config.ts               # Concepts, Parameters
│   │   ├── api.ts                  # Pagination, Error, API Response
│   │   └── ui.ts                   # Component props
│   ├── services/
│   │   ├── api.ts                  # Axios instance + interceptors
│   │   ├── auth.ts                 # Auth API calls
│   │   ├── employees.ts            # Employee API
│   │   ├── payroll.ts              # Periods, Receipts, Uploads
│   │   ├── reports.ts              # Reports API
│   │   ├── config.ts               # Config API
│   │   └── storage.ts              # LocalStorage helpers
│   ├── hooks/
│   │   ├── index.ts                # Barrel export
│   │   ├── useAuth.ts              # Auth state + methods
│   │   ├── useApi.ts               # Generic API hook
│   │   ├── usePagination.ts        # Pagination state
│   │   ├── useDebounce.ts          # Debounce values
│   │   ├── useLocalStorage.ts      # LocalStorage sync
│   │   ├── useMediaQuery.ts        # Responsive breakpoints
│   │   ├── useOnClickOutside.ts    # Click outside detection
│   │   └── useKeyboardShortcut.ts  # Keyboard shortcuts
│   ├── context/
│   │   ├── AuthContext.tsx         # AuthProvider, useAuth
│   │   ├── UIContext.tsx           # UI state (sidebar, theme, modals)
│   │   └── NotificationContext.tsx # Toast notifications
│   ├── components/
│   │   ├── ui/                     # Atomic components
│   │   │   ├── index.ts            # Barrel export
│   │   │   ├── Button.tsx
│   │   │   ├── ButtonGroup.tsx
│   │   │   ├── Input.tsx
│   │   │   ├── Textarea.tsx
│   │   │   ├── Select.tsx
│   │   │   ├── Checkbox.tsx
│   │   │   ├── Radio.tsx
│   │   │   ├── Switch.tsx
│   │   │   ├── Label.tsx
│   │   │   ├── Card.tsx
│   │   │   ├── CardHeader.tsx
│   │   │   ├── CardBody.tsx
│   │   │   ├── CardFooter.tsx
│   │   │   ├── Table.tsx
│   │   │   ├── TableColumn.tsx
│   │   │   ├── Badge.tsx
│   │   │   ├── Modal.tsx
│   │   │   ├── ModalHeader.tsx
│   │   │   ├── ModalBody.tsx
│   │   │   ├── ModalFooter.tsx
│   │   │   ├── Dropdown.tsx
│   │   │   ├── DropdownItem.tsx
│   │   │   ├── Tabs.tsx
│   │   │   ├── TabPanel.tsx
│   │   │   ├── Pagination.tsx
│   │   │   ├── Spinner.tsx
│   │   │   ├── Avatar.tsx
│   │   │   ├── Tooltip.tsx
│   │   │   ├── Alert.tsx
│   │   │   ├── Breadcrumb.tsx
│   │   │   ├── QRCodeDisplay.tsx
│   │   │   ├── BackupCodes.tsx
│   │   │   └── index.css           # Component-specific styles
│   │   ├── layout/
│   │   │   ├── Layout.tsx          # Main layout wrapper
│   │   │   ├── Sidebar.tsx         # Navigation sidebar
│   │   │   ├── Header.tsx          # Top header
│   │   │   ├── Footer.tsx          # Page footer
│   │   │   ├── PageContainer.tsx   # Page wrapper
│   │   │   ├── PageHeader.tsx      # Title + actions
│   │   │   └── SidebarNav.tsx      # Navigation links
│   │   ├── forms/
│   │   │   ├── FormField.tsx       # Label + Input + Error
│   │   │   ├── FormSection.tsx     # Group of fields
│   │   │   ├── SearchInput.tsx     # Search with debounce
│   │   │   ├── FilterPanel.tsx     # Collapsible filters
│   │   │   ├── DateRangePicker.tsx # Date range selection
│   │   │   ├── FileUpload.tsx      # Drag & drop upload
│   │   │   └── FormWizard.tsx      # Multi-step forms
│   │   ├── tables/
│   │   │   ├── DataTable.tsx       # Sortable, filterable, paginated
│   │   │   ├── ColumnDef.tsx       # Column configuration
│   │   │   ├── RowActions.tsx      # Dropdown actions
│   │   │   ├── SelectionColumn.tsx # Checkbox selection
│   │   │   └── ExpandableRow.tsx   # Detail expansion
│   │   ├── modals/
│   │   │   ├── ConfirmModal.tsx    # Delete/confirm actions
│   │   │   ├── FormModal.tsx       # Generic form modal
│   │   │   ├── DetailModal.tsx     # Read-only detail view
│   │   │   └── UploadModal.tsx     # File upload modal
│   │   ├── charts/
│   │   │   ├── BarChart.tsx
│   │   │   ├── LineChart.tsx
│   │   │   ├── PieChart.tsx
│   │   │   └── KPICard.tsx
│   │   └── feedback/
│   │       ├── Toast.tsx
│   │       ├── ToastContainer.tsx
│   │       ├── LoadingOverlay.tsx
│   │       ├── EmptyState.tsx
│   │       ├── ErrorBoundary.tsx
│   │       └── Skeleton.tsx
│   ├── pages/
│   │   ├── auth/
│   │   │   ├── Login.tsx
│   │   │   ├── Register.tsx
│   │   │   ├── TwoFASetup.tsx
│   │   │   ├── TwoFAVerify.tsx
│   │   │   ├── TwoFADisable.tsx
│   │   │   ├── ForgotPassword.tsx
│   │   │   └── ResetPassword.tsx
│   │   ├── portal/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── MyReceipts.tsx
│   │   │   ├── ReceiptDetail.tsx
│   │   │   ├── Profile.tsx
│   │   │   ├── Security.tsx
│   │   │   ├── Notifications.tsx
│   │   │   └── Help.tsx
│   │   ├── admin/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Employees.tsx
│   │   │   ├── EmployeeForm.tsx
│   │   │   ├── EmployeeDetail.tsx
│   │   │   ├── Periods.tsx
│   │   │   ├── PeriodForm.tsx
│   │   │   ├── Uploads.tsx
│   │   │   ├── Receipts.tsx
│   │   │   ├── ReceiptDetail.tsx
│   │   │   ├── Reports.tsx
│   │   │   ├── ReportBuilder.tsx
│   │   │   ├── Config.tsx
│   │   │   ├── Concepts.tsx
│   │   │   ├── Users.tsx
│   │   │   └── AuditLog.tsx
│   │   ├── errors/
│   │   │   ├── NotFound.tsx
│   │   │   ├── Unauthorized.tsx
│   │   │   ├── ServerError.tsx
│   │   │   └── Maintenance.tsx
│   │   └── TestComponents.tsx      # Desarrollo: probar componentes
│   ├── utils/
│   │   ├── index.ts
│   │   ├── format.ts               # formatCurrency, formatDate, formatRUT
│   │   ├── validation.ts           # validateEmail, validateRUT, validateChileanPhone
│   │   ├── download.ts             # downloadBlob, downloadFile
│   │   ├── clipboard.ts            # copyToClipboard
│   │   ├── keyboard.ts             # Keyboard shortcuts
│   │   ├── url.ts                  # buildQueryString, parseQueryString
│   │   ├── storage.ts              # localStorage helpers
│   │   ├── errors.ts               # formatApiError, getErrorMessage
│   │   └── constants.ts            # APP_CONSTANTS, ROLES, PERMISSIONS
│   └── assets/
│       ├── images/
│       ├── icons/
│       └── fonts/
├── .storybook/
│   ├── main.ts
│   ├── preview.tsx
│   ├── preview-head.html
│   └── manager-head.html
├── src/stories/
│   ├── Button.stories.tsx
│   ├── Input.stories.tsx
│   ├── Card.stories.tsx
│   ├── Table.stories.tsx
│   ├── Badge.stories.tsx
│   ├── Modal.stories.tsx
│   ├── QRCodeDisplay.stories.tsx
│   ├── BackupCodes.stories.tsx
│   ├── Tabs.stories.tsx
│   ├── Dropdown.stories.tsx
│   ├── Pagination.stories.tsx
│   └── Introduction.stories.mdx
├── .env.example
├── .env.local
├── package.json
├── package-lock.json
├── tsconfig.json
├── tsconfig.node.json
├── vite.config.ts
├── tailwind.config.js
├── postcss.config.js
├── eslint.config.js
├── .eslintignore
├── .prettierrc
├── .prettierignore
├── vitest.config.ts
├── playwright.config.ts
├── Dockerfile
├── Dockerfile.dev
└── .dockerignore
```

---

## Documentación (MkDocs)

```
docs/
├── index.md                      # Home
├── guides/
│   ├── quickstart.md
│   ├── auth.md
│   ├── employee-portal.md
│   ├── admin-panel.md
│   └── api-reference.md
├── architecture/
│   ├── overview.md
│   ├── auth-flow.md
│   ├── receipt-flow.md
│   ├── database.md
│   └── infrastructure.md
├── development/
│   ├── local-setup.md
│   ├── project-structure.md
│   ├── ui-components.md
│   ├── design-tokens.md
│   ├── testing.md
│   └── storybook.md
├── deployment/
│   ├── docker.md
│   ├── kubernetes.md
│   ├── ci-cd.md
│   └── environment.md
├── runbooks/
│   ├── deploy.md
│   ├── backup.md
│   ├── restore.md
│   ├── scaling.md
│   └── incident-response.md
├── api/
│   ├── openapi.md
│   ├── authentication.md
│   ├── endpoints.md
│   ├── error-codes.md
│   ├── rate-limiting.md
│   └── examples.md
├── diagrams/
│   ├── architecture.mmd
│   ├── auth-flow.mmd
│   ├── receipt-flow.mmd
│   └── database.mmd
├── changelog.md
├── contributing.md
└── license.md
```

---

## Design Tokens

```
design-tokens/
├── tokens.json                   # Source of truth (Design Tokens Format)
├── tokens.css                    # CSS Custom Properties
├── tokens.ts                     # TypeScript types + values
├── figma-tokens.json             # Figma Tokens Studio import
├── index.ts                      # Main export
└── README.md
```

---

## Docker

```
docker/
├── backend/
│   ├── Dockerfile
│   ├── Dockerfile.dev
│   ├── Dockerfile.prod
│   ├── entrypoint.sh
│   └── .dockerignore
├── frontend/
│   ├── Dockerfile
│   ├── Dockerfile.dev
│   ├── Dockerfile.prod
│   ├── entrypoint.sh
│   ├── nginx.conf
│   └── .dockerignore
├── postgres/
│   ├── Dockerfile
│   ├── init-scripts/
│   │   ├── 01-extensions.sql
│   │   └── 02-permissions.sql
│   └── postgresql.conf
├── redis/
│   ├── Dockerfile
│   └── redis.conf
├── minio/
│   ├── Dockerfile
│   └── entrypoint.sh
├── nginx/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── conf.d/
│   │   ├── frontend.conf
│   │   ├── backend.conf
│   │   ├── ssl.conf
│   │   └── rate-limiting.conf
│   └── certs/
│       └── (certificados SSL)
└── monitoring/
    ├── prometheus/
    │   ├── Dockerfile
    │   ├── prometheus.yml
    │   └── rules/
    ├── grafana/
    │   ├── Dockerfile
    │   ├── dashboards/
    │   └── provisioning/
    ├── loki/
    │   ├── Dockerfile
    │   └── loki-config.yaml
    └── tempo/
        ├── Dockerfile
        └── tempo-config.yaml
```

---

## Scripts Utilitarios

```
scripts/
├── dev/
│   ├── start.sh                  # Levantar todo
│   ├── stop.sh                   # Parar todo
│   ├── reset.sh                  # Reset completo (volúmenes)
│   └── logs.sh                   # Ver logs agregados
├── db/
│   ├── backup.sh                 # Backup PostgreSQL
│   ├── restore.sh                # Restore desde backup
│   ├── migrate.sh                # Ejecutar migraciones
│   ├── seed.sh                   # Seed data
│   └── vacuum.sh                 # Vacuum analyze
├── deploy/
│   ├── build.sh                  # Build imágenes
│   ├── push.sh                   # Push a registry
│   ├── deploy-staging.sh         # Deploy staging
│   ├── deploy-prod.sh            # Deploy producción
│   └── rollback.sh               # Rollback deploy
├── test/
│   ├── run-all.sh                # Todos los tests
│   ├── backend.sh                # Tests backend
│   ├── frontend.sh               # Tests frontend
│   ├── e2e.sh                    # Tests E2E
│   └── coverage.sh               # Reporte coverage
├── utils/
│   ├── generate-secrets.sh       # Generar secrets seguros
│   ├── check-env.sh              # Validar .env
│   ├── lint-all.sh               # Lint todo el proyecto
│   └── format-all.sh             # Formatear todo
└── ci/
    ├── install-deps.sh           # Instalar deps CI
    ├── run-lint.sh               # Lint CI
    ├── run-tests.sh              # Tests CI
    └── build-images.sh           # Build imágenes CI
```

---

## Patrones de Nomenclatura

### Archivos y Carpetas

| Tipo | Convención | Ejemplo |
|------|------------|---------|
| Carpetas | kebab-case | `components/ui`, `api/v1/endpoints` |
| Archivos Python | snake_case | `employee.py`, `auth_service.py` |
| Archivos TypeScript/React | PascalCase (componentes) / camelCase (utils) | `Button.tsx`, `useAuth.ts` |
| Tests | `test_*.py` / `*.test.tsx` | `test_auth.py`, `Button.test.tsx` |
| Stories | `*.stories.tsx` | `Button.stories.tsx` |
| Migraciones | `YYYYMMDD_HHMM_descripcion.py` | `20240115_1030_add_2fa.py` |
| Variables entorno | UPPER_SNAKE_CASE | `DATABASE_URL`, `JWT_SECRET` |

### Código

| Elemento | Convención | Ejemplo |
|----------|------------|---------|
| Clases Python | PascalCase | `EmployeeService`, `AuthError` |
| Funciones Python | snake_case | `calculate_tax`, `get_user_by_email` |
| Variables Python | snake_case | `user_id`, `base_salary` |
| Constantes Python | UPPER_SNAKE_CASE | `MAX_RETRY_ATTEMPTS`, `DEFAULT_PAGE_SIZE` |
| Componentes React | PascalCase | `Button`, `EmployeeForm` |
| Hooks React | camelCase + `use` prefix | `useAuth`, `usePagination` |
| Funciones TypeScript | camelCase | `formatCurrency`, `validateRUT` |
| Variables TypeScript | camelCase | `accessToken`, `employeeList` |
| Types/Interfaces | PascalCase | `Employee`, `ApiResponse` |
| Enums | PascalCase | `EmployeeStatus`, `ContractType` |

---

## Principios de Organización

### Separación de Responsabilidades

```
┌─────────────────────────────────────┐
│           Presentation              │  ← Frontend (React)
│  Components, Pages, Hooks, Context  │
├─────────────────────────────────────┤
│           API Layer                 │  ← Backend (FastAPI)
│  Endpoints, Schemas, Dependencies   │
├─────────────────────────────────────┤
│         Business Logic              │  ← Services
│  Payroll, Auth, Reports, Email      │
├─────────────────────────────────────┤
│         Data Access                 │  ← Models + Repositories
│  SQLAlchemy Models, Queries         │
├─────────────────────────────────────┤
│           Infrastructure            │  ← DB, Cache, Queue, Storage
│  PostgreSQL, Redis, Celery, MinIO   │
└─────────────────────────────────────┘
```

### Reglas de Importación

```python
# ✅ Correcto: Importar de módulos públicos
from app.services.payroll import calculate_receipt
from app.models.hr.employee import Employee
from app.schemas.employees import EmployeeCreate

# ❌ Incorrecto: Importar implementaciones privadas
from app.services.payroll.calculator import _calculate_tax  # Private
from app.db.session import SessionLocal  # En services (usar get_db)
```

```typescript
// ✅ Correcto: Barrel exports
import { Button, Input, Card } from '@/components/ui';
import { useAuth, useApi } from '@/hooks';
import { formatCurrency, formatDate } from '@/utils/format';

// ❌ Incorrecto: Rutas relativas profundas
import { Button } from '../../../components/ui/Button';
import { formatCurrency } from '../../../../utils/format';
```

---

## Monorepo vs Multi-repo

### Actual: Monorepo Único

**Ventajas:**
- Atomic commits cross-frontend/backend
- Shared types/schemas fácilmente
- Single CI/CD pipeline
- Easier refactoring cross-cutting

**Estructura compartida:**
```
# Types compartidos (generados desde backend)
shared-types/
├── package.json
├── src/
│   ├── auth.ts
│   ├── employee.ts
│   ├── payroll.ts
│   └── api.ts
└── tsconfig.json
```

### Futuro: Separación (Si escala)

```
clebc-api/          # Backend repo
clebc-frontend/     # Frontend repo
clebc-shared/       # Types, SDKs, Design Tokens (npm package)
clebc-infra/        # Terraform, K8s, Helm charts
clebc-docs/         # Documentación independiente
```

---

## Convenciones de Commits

### Formato Conventional Commits

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### Types

| Type | Descripción | Ejemplo |
|------|-------------|---------|
| `feat` | Nueva funcionalidad | `feat(auth): add 2FA backup codes regeneration` |
| `fix` | Corrección bug | `fix(payroll): correct overtime calculation for night shifts` |
| `docs` | Documentación | `docs(api): update error codes reference` |
| `style` | Formato, sin lógica | `style(frontend): format Button component with prettier` |
| `refactor` | Refactor sin cambio comportamiento | `refactor(payroll): extract tax calculation to service` |
| `perf` | Mejora performance | `perf(db): add index on receipts.employee_id` |
| `test` | Tests | `test(auth): add 2FA verification integration tests` |
| `chore` | Mantenimiento, deps, config | `chore(deps): update fastapi to 0.109` |
| `build` | Build system, CI | `build(docker): optimize frontend Dockerfile layers` |
| `ci` | CI/CD config | `ci(github): add dependabot for npm packages` |
| `revert` | Revert commit | `revert: feat(auth): add 2FA backup codes regeneration` |

### Scopes

| Scope | Área |
|-------|------|
| `auth` | Autenticación, 2FA, tokens |
| `payroll` | Períodos, recibos, cálculos |
| `employees` | Empleados, contratos, documentos |
| `reports` | Reportes, exports |
| `uploads` | Cargas masivas, validación |
| `config` | Configuración sistema |
| `frontend` | UI, componentes, páginas |
| `backend` | API, servicios, BD |
| `db` | Migraciones, modelos, seeds |
| `infra` | Docker, K8s, CI/CD |
| `docs` | Documentación |
| `deps` | Dependencias |
| `security` | Seguridad, vulnerabilidades |

### Ejemplos Completos

```bash
# Feature nueva
feat(auth): add backup codes regeneration endpoint

# Bug fix
fix(payroll): correct overtime calculation for holidays

# Refactor
refactor(payroll): extract tax calculation to dedicated service

# Docs
docs(api): add rate limiting documentation with examples

# Test
test(payroll): add integration test for receipt generation flow

# Chore
chore(deps): upgrade fastapi to 0.109.0

# CI
ci(github): add dependabot alerts for npm vulnerabilities

# Breaking change
feat(api)!: change receipt verification endpoint response format

BREAKING CHANGE: verification endpoint now returns {valid: boolean, receipt: object} instead of {receipt: object}
```

---

## Versionado

### Semantic Versioning (SemVer)

```
MAJOR.MINOR.PATCH
  │      │      └── Patch: Bug fixes, no breaking changes
  │      └── Minor: New features, backward compatible
  └── Major: Breaking changes
```

### Versionado por Componente

| Componente | Versionado | Estrategia |
|------------|------------|------------|
| **API** | SemVer en URL | `/api/v1/`, `/api/v2/` |
| **Frontend** | SemVer | Package.json version |
| **Backend** | SemVer | Package + Docker tag |
| **Design Tokens** | SemVer | npm package version |
| **Database** | Migraciones | Alembic revision IDs |
| **Docker Images** | SemVer + Git SHA | `v1.2.3`, `v1.2.3-abc123` |

### Release Tags

```bash
# Formato
v<MAJOR>.<MINOR>.<PATCH>[-<prerelease>]

# Ejemplos
v1.0.0           # Primera release estable
v1.1.0           # Nueva feature backward compatible
v1.1.1           # Bug fix
v2.0.0           # Breaking changes
v1.2.0-beta.1    # Pre-release
v1.2.0-rc.1      # Release candidate
```

### Changelog

Mantenido en `docs/changelog.md` con formato:

```markdown
# Changelog

## [v1.2.0] - 2025-01-15

### Added
- Backup codes regeneration endpoint (`feat(auth)`)
- Canary deployment for backend (`feat(infra)`)
- Export employees to Excel (`feat(employees)`)

### Changed
- Improved 2FA setup UX (`feat(auth)`)
- Optimized receipt PDF generation (`perf(payroll)`)

### Fixed
- Overtime calculation for night shifts (`fix(payroll)`)
- 2FA challenge expiration handling (`fix(auth)`)

### Security
- Updated dependencies with vulnerabilities (`chore(deps)`)
- Added rate limiting to auth endpoints (`feat(security)`)

### Deprecated
- Old `/auth/verify-2fa` endpoint (use `/auth/2fa/verify`)

### Removed
- Legacy PDF generation library
```