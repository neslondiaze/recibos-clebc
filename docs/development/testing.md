# Testing - Guía de Desarrollo

Estrategia, herramientas y mejores prácticas para testing en el Sistema CLEBC.

## Pirámide de Testing

```
                    ┌─────────────┐
                    │   E2E       │  ← Pocos, críticos, alto valor
                    │  (Playwright)│
                   ┌───────────────┐
                  │  Integration  │  ← Medianos, flujos completos
                  │  (API + DB)    │
                 ┌───────────────────┐
                │     Unit          │  ← Muchos, rápidos, aislados
                │  (Vitest/pytest)   │
               └─────────────────────┘
```

### Distribución Recomendada

| Nivel | % Tests | Tiempo | Cobertura Objetivo |
|-------|---------|--------|-------------------|
| **Unit** | 70% | < 1s c/u | > 90% |
| **Integration** | 20% | 1-10s c/u | > 80% flujos críticos |
| **E2E** | 10% | 10-60s c/u | Flujos críticos usuario |

---

## Backend Testing (Python + pytest)

### Estructura

```
backend/tests/
├── conftest.py              # Fixtures globales, test DB
├── unit/
│   ├── test_auth.py         # Unit tests auth service
│   ├── test_payroll.py      # Cálculos nómina
│   ├── test_rut.py          # Validación RUT
│   └── test_utils.py        # Helpers
├── integration/
│   ├── test_auth_flow.py    # Login, 2FA, refresh
│   ├── test_payroll_flow.py # Carga → Generación → PDF
│   ├── test_upload_flow.py  # Upload → Preview → Confirm
│   └── test_receipts.py     # CRUD recibos
├── fixtures/
│   ├── users.json
│   ├── employees.csv
│   └── payroll_data.xlsx
└── utils/
    ├── auth.py              # Helpers auth para tests
    └── factories.py         # Factory Boy factories
```

### Configuración pytest

```ini
# backend/pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = 
    -v
    --tb=short
    --strict-markers
    --strict-config
    --asyncio-mode=auto
    --cov=app
    --cov-report=term-missing
    --cov-report=html:htmlcov
    --cov-fail-under=80
markers =
    unit: Unit tests rápidos
    integration: Integration tests con BD
    slow: Tests lentos (>5s)
    auth: Tests de autenticación
    payroll: Tests de nómina
```

### Fixtures Esenciales (conftest.py)

```python
# backend/tests/conftest.py
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.session import get_db
from app.db.base import Base
from app.models.auth.user import User
from app.core.security import get_password_hash

# Test Database
TEST_DATABASE_URL = "postgresql+asyncpg://test:test@localhost:5432/test_recibos_clebc"

@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest.fixture
async def db_session(test_engine):
    async_session = sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session
        await session.rollback()

@pytest.fixture
async def client(db_session):
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

# User fixtures
@pytest.fixture
async def test_user(db_session):
    user = User(
        email="test@clebc.cl",
        hashed_password=get_password_hash("TestPass123!"),
        full_name="Test User",
        role="employee",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user

@pytest.fixture
async def admin_user(db_session):
    user = User(
        email="admin@clebc.cl",
        hashed_password=get_password_hash("Admin123!"),
        full_name="Admin User",
        role="admin",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user

@pytest.fixture
async def auth_headers(client, test_user):
    response = await client.post("/auth/login", json={
        "email": "test@clebc.cl",
        "password": "TestPass123!"
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
```

### Factory Boy Factories

```python
# backend/tests/factories.py
import factory
from factory.alchemy import SQLAlchemyModelFactory
from app.models.hr.employee import Employee
from app.models.hr.contract import Contract
from app.models.payroll.period import Period
from app.models.payroll.receipt import Receipt
from app.models.auth.user import User
from app.core.security import get_password_hash

class UserFactory(SQLAlchemyModelFactory):
    class Meta:
        model = User
        sqlalchemy_session_persistence = "flush"
    
    email = factory.Sequence(lambda n: f"user{n}@clebc.cl")
    hashed_password = get_password_hash("TestPass123!")
    full_name = factory.Faker("name")
    role = "employee"
    is_active = True

class EmployeeFactory(SQLAlchemyModelFactory):
    class Meta:
        model = Employee
        sqlalchemy_session_persistence = "flush"
    
    rut = factory.LazyAttribute(lambda _: f"{fake.random_number(digits=8, fix_len=True)}-{fake.random_int(0,9)}")
    full_name = factory.Faker("name")
    email = factory.Faker("email")
    hire_date = factory.Faker("date_between", start_date="-5y", end_date="today")
    status = "active"

class PeriodFactory(SQLAlchemyModelFactory):
    class Meta:
        model = Period
        sqlalchemy_session_persistence = "flush"
    
    name = factory.LazyAttribute(lambda _: f"{fake.month_name()} {fake.year()}")
    year = factory.Faker("year")
    month = factory.Faker("random_int", min=1, max=12)
    status = "open"
```

### Tests Unitarios

```python
# backend/tests/unit/test_auth.py
import pytest
from app.services.auth import AuthService
from app.core.security import create_tokens, verify_password
from app.schemas.auth import LoginRequest

class TestAuthService:
    @pytest.mark.unit
    async def test_login_success(self, db_session, test_user):
        service = AuthService(db_session)
        result = await service.login(LoginRequest(
            email="test@clebc.cl",
            password="TestPass123!"
        ))
        
        assert result.access_token is not None
        assert result.refresh_token is not None
        assert result.token_type == "bearer"
        assert result.requires_2fa is False
        assert result.user.email == "test@clebc.cl"

    @pytest.mark.unit
    async def test_login_invalid_password(self, db_session, test_user):
        service = AuthService(db_session)
        
        with pytest.raises(HTTPException) as exc:
            await service.login(LoginRequest(
                email="test@clebc.cl",
                password="WrongPassword"
            ))
        
        assert exc.value.status_code == 401
        assert exc.value.detail["code"] == "INVALID_CREDENTIALS"

    @pytest.mark.unit
    async def test_create_tokens(self, test_user):
        access, refresh = create_tokens(test_user, "session-123")
        
        assert access is not None
        assert refresh is not None
        
        # Verificar payload
        import jwt
        payload = jwt.decode(access, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        assert payload["sub"] == str(test_user.id)
        assert payload["type"] == "access"

class TestRUTValidation:
    @pytest.mark.unit
    @pytest.mark.parametrize("rut,expected", [
        ("12.345.678-9", True),
        ("12345678-9", True),
        ("12.345.678-5", False),  # DV incorrecto
        ("12345678-5", False),
        ("11.111.111-1", True),
        ("invalid", False),
    ])
    def test_validate_rut(self, rut, expected):
        from app.utils.rut import validate_chilean_rut
        assert validate_chilean_rut(rut) == expected
```

### Tests de Integración

```python
# backend/tests/integration/test_payroll_flow.py
import pytest
from httpx import AsyncClient

class TestPayrollFlow:
    @pytest.mark.integration
    async def test_full_payroll_flow(self, client, auth_headers, period, employees, sample_upload_file):
        # 1. Subir archivo
        upload_response = await client.post(
            "/uploads/receipts",
            headers=auth_headers,
            files={"file": ("carga.xlsx", sample_upload_file, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            data={"period_id": str(period.id)}
        )
        assert upload_response.status_code == 201
        upload_id = upload_response.json()["id"]
        
        # 2. Ver preview
        preview = await client.get(f"/uploads/receipts/{upload_id}/preview", headers=auth_headers)
        assert preview.status_code == 200
        assert preview.json()["valid_rows"] > 0
        
        # 3. Confirmar carga
        confirm = await client.post(f"/uploads/receipts/{upload_id}/confirm", headers=auth_headers)
        assert confirm.status_code == 200
        
        # 4. Cerrar período
        close = await client.post(f"/periods/{period.id}/close", headers=auth_headers)
        assert close.status_code == 200
        
        # 4. Generar recibos
        generate = await client.post("/receipts/generate", headers=auth_headers, json={
            "period_id": str(period.id)
        })
        assert generate.status_code == 202
        
        # 5. Verificar recibos generados
        receipts = await client.get(f"/receipts?period_id={period.id}", headers=auth_headers)
        assert receipts.status_code == 200
        assert len(receipts.json()["items"]) > 0

    @pytest.mark.integration
    async def test_receipt_pdf_generation(self, client, auth_headers, receipt):
        pdf_response = await client.get(f"/receipts/{receipt.id}/pdf", headers=auth_headers)
        assert pdf_response.status_code == 200
        assert pdf_response.headers["content-type"] == "application/pdf"
        assert len(pdf_response.content) > 1000  # PDF válido > 1KB
        
        # Verificar hash
        import hashlib
        hash_calculated = hashlib.sha256(pdf_response.content).hexdigest()
        assert hash_calculated == receipt.verification_hash.replace("sha256:", "")
```

### Tests de Autenticación Completos

```python
# backend/tests/integration/test_auth_flow.py
import pytest
from httpx import AsyncClient

class TestAuthFlow:
    @pytest.mark.integration
    async def test_full_login_2fa_flow(self, client, user_with_2fa):
        # 1. Login exitoso
        login = await client.post("/auth/login", json={
            "email": user_with_2fa.email,
            "password": "Password123!"
        })
        assert login.status_code == 200
        assert login.json()["requires_2fa"] is True
        challenge_id = login.json()["challenge_id"]
        
        # 2. Verificar TOTP
        import pyotp
        totp = pyotp.TOTP(user_with_2fa.two_fa_secret)
        code = totp.now()
        
        verify = await client.post("/auth/2fa/verify", json={
            "code": code,
            "challenge_id": challenge_id
        })
        assert verify.status_code == 200
        assert verify.json()["requires_2fa"] is False
        assert "access_token" in verify.json()
    
    @pytest.mark.integration
    async def test_refresh_token_flow(self, client, auth_headers):
        # Usar access token
        me = await client.get("/auth/me", headers=auth_headers)
        assert me.status_code == 200
        
        # Refresh token
        login = await client.post("/auth/login", json={
            "email": "test@clebc.cl",
            "password": "TestPass123!"
        })
        refresh_token = login.json()["refresh_token"]
        
        refresh = await client.post("/auth/refresh", json={
            "refresh_token": refresh_token
        })
        assert refresh.status_code == 200
        assert "access_token" in refresh.json()
        
        # Verificar nuevo token funciona
        new_headers = {"Authorization": f"Bearer {refresh.json()['access_token']}"}
        me2 = await client.get("/auth/me", headers=new_headers)
        assert me2.status_code == 200
```

### Cobertura y Reportes

```bash
# Ejecutar tests con coverage
cd backend
pytest --cov=app --cov-report=term-missing --cov-report=html --cov-fail-under=80

# Solo unit tests
pytest -m unit --cov=app

# Solo integration
pytest -m integration --cov=app

# Ver reporte HTML
open htmlcov/index.html
```

---

## Frontend Testing (React + Vitest)

### Configuración

```typescript
// frontend/vitest.config.ts
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.test.{ts,tsx}'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      exclude: ['node_modules/', 'src/test/', '**/*.d.ts', '**/*.stories.tsx'],
      thresholds: {
        lines: 80,
        functions: 80,
        branches: 70,
        statements: 80
      }
    }
  }
});
```

### Setup Tests

```typescript
// frontend/src/test/setup.ts
import '@testing-library/jest-dom';
import { vi } from 'vitest';

// Mock IntersectionObserver
global.IntersectionObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}));

// Mock ResizeObserver
global.ResizeObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}));

// Mock matchMedia
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation(query => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// Mock localStorage
const localStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
};
Object.defineProperty(window, 'localStorage', { value: localStorageMock });
```

### Tests de Componentes

```tsx
// src/components/ui/Button.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { Button } from './Button';

describe('Button', () => {
  it('renders children', () => {
    render(<Button>Click me</Button>);
    expect(screen.getByRole('button', { name: 'Click me' })).toBeInTheDocument();
  });

  it('applies variant classes', () => {
    render(<Button variant="danger">Delete</Button>);
    const button = screen.getByRole('button');
    expect(button).toHaveClass('btn-danger');
  });

  it('shows loading state', () => {
    render(<Button loading>Save</Button>);
    expect(screen.getByRole('button')).toBeDisabled();
    expect(screen.getByTestId('spinner')).toBeInTheDocument();
  });

  it('calls onClick handler', () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>Click</Button>);
    fireEvent.click(screen.getByRole('button'));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('does not call onClick when disabled', () => {
    const handleClick = vi.fn();
    render(<Button disabled onClick={handleClick}>Click</Button>);
    fireEvent.click(screen.getByRole('button'));
    expect(handleClick).not.toHaveBeenCalled();
  });
});
```

```tsx
// src/components/forms/FormField.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { FormField } from './FormField';
import { Input } from '../ui/Input';

describe('FormField', () => {
  it('renders label and input', () => {
    render(
      <FormField label="Email" required>
        <Input type="email" placeholder="usuario@ejemplo.com" />
      </FormField>
    );
    
    expect(screen.getByLabelText('Email *')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('usuario@ejemplo.com')).toBeInTheDocument();
  });

  it('shows error message', () => {
    render(
      <FormField label="Email" error="Email inválido">
        <Input type="email" />
      </FormField>
    );
    
    expect(screen.getByText('Email inválido')).toBeInTheDocument();
    expect(screen.getByLabelText('Email')).toHaveAttribute('aria-invalid', 'true');
  });

  it('shows helper text', () => {
    render(
      <FormField label="Password" helperText="Mínimo 8 caracteres">
        <Input type="password" />
      </FormField>
    );
    
    expect(screen.getByText('Mínimo 8 caracteres')).toBeInTheDocument();
  });
});
```

### Tests de Hooks

```tsx
// src/hooks/useAuth.test.ts
import { renderHook, act } from '@testing-library/react';
import { useAuth } from './useAuth';
import { AuthProvider } from '@/context/AuthContext';

const wrapper = ({ children }) => <AuthProvider>{children}</AuthProvider>;

describe('useAuth', () => {
  it('provides initial state', () => {
    const { result } = renderHook(() => useAuth(), { wrapper });
    
    expect(result.current.user).toBeNull();
    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.isLoading).toBe(true);
  });

  it('login sets user and token', async () => {
    const { result } = renderHook(() => useAuth(), { wrapper });
    
    await act(async () => {
      await result.current.login('test@clebc.cl', 'Password123!');
    });
    
    expect(result.current.user).not.toBeNull();
    expect(result.current.isAuthenticated).toBe(true);
  });
});
```

### Tests de Integración Frontend

```tsx
// src/pages/auth/Login.integration.test.tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { Login } from './Login';
import { AuthProvider } from '@/context/AuthContext';
import { server } from '@/test/msw/server'; // MSW para mock API

const renderWithProviders = (component) => (
  render(
    <BrowserRouter>
      <AuthProvider>
        {component}
      </AuthProvider>
    </BrowserRouter>
  )
);

describe('Login Page Integration', () => {
  it('shows validation errors for empty fields', async () => {
    renderWithProviders(<Login />);
    
    fireEvent.click(screen.getByRole('button', { name: /iniciar sesión/i }));
    
    expect(await screen.findByText(/email es requerido/i)).toBeInTheDocument();
    expect(await screen.findByText(/contraseña es requerida/i)).toBeInTheDocument();
  });

  it('successful login redirects to dashboard', async () => {
    renderWithProviders(<Login />);
    
    fireEvent.change(screen.getByLabelText(/email/i), { 
      target: { value: 'test@clebc.cl' } 
    });
    fireEvent.change(screen.getByLabelText(/contraseña/i), { 
      target: { value: 'Password123!' } 
    });
    fireEvent.click(screen.getByRole('button', { name: /iniciar sesión/i }));
    
    await waitFor(() => {
      expect(window.location.pathname).toBe('/dashboard');
    });
  });
});
```

### Mock Service Worker (MSW)

```typescript
// frontend/src/test/msw/handlers.ts
import { http, HttpResponse } from 'msw';

export const handlers = [
  http.post('/api/v1/auth/login', async ({ request }) => {
    const body = await request.json();
    
    if (body.email === 'test@clebc.cl' && body.password === 'Password123!') {
      return HttpResponse.json({
        access_token: 'mock-access-token',
        refresh_token: 'mock-refresh-token',
        token_type: 'bearer',
        expires_in: 1800,
        requires_2fa: false,
        user: {
          id: 'uuid-123',
          email: 'test@clebc.cl',
          full_name: 'Test User',
          role: 'employee',
          two_fa_enabled: false
        }
      });
    }
    
    return HttpResponse.json(
      { error: { code: 'INVALID_CREDENTIALS', message: 'Credenciales inválidas' } },
      { status: 401 }
    );
  }),

  http.get('/api/v1/auth/me', ({ request }) => {
    const auth = request.headers.get('Authorization');
    if (auth?.includes('mock-access-token')) {
      return HttpResponse.json({
        id: 'uuid-123',
        email: 'test@clebc.cl',
        full_name: 'Test User',
        role: 'employee',
        is_active: true
      });
    }
    return HttpResponse.json(
      { error: { code: 'UNAUTHORIZED', message: 'Token inválido' } },
      { status: 401 }
    );
  }),
];
```

```typescript
// frontend/src/test/msw/server.ts
import { setupServer } from 'msw/node';
import { handlers } from './handlers';

export const server = setupServer(...handlers);
```

```typescript
// frontend/src/test/setup.ts (add MSW)
import { server } from './msw/server';

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

---

## E2E Testing (Playwright)

### Configuración

```typescript
// frontend/playwright.config.ts
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'mobile-chrome',
      use: { ...devices['Pixel 5'] },
    },
    {
      name: 'mobile-safari',
      use: { ...devices['iPhone 12'] },
    },
  ],
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
    timeout: 120000,
  },
});
```

### Tests E2E Críticos

```typescript
// frontend/e2e/auth.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Autenticación', () => {
  test('login exitoso redirige a dashboard', async ({ page }) => {
    await page.goto('/login');
    
    await page.fill('[name="email"]', 'admin@clebc.cl');
    await page.fill('[name="password"]', 'Admin123!');
    await page.click('button:has-text("Iniciar sesión")');
    
    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('text=Bienvenido')).toBeVisible();
  });

  test('login fallido muestra error', async ({ page }) => {
    await page.goto('/login');
    
    await page.fill('[name="email"]', 'admin@clebc.cl');
    await page.fill('[name="password"]', 'wrong');
    await page.click('button:has-text("Iniciar sesión")');
    
    await expect(page.locator('text=Credenciales inválidas')).toBeVisible();
  });
});
```

```typescript
// frontend/e2e/payroll.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Flujo de Nómina', () => {
  test.beforeEach(async ({ page }) => {
    // Login como admin
    await page.goto('/login');
    await page.fill('[name="email"]', 'admin@clebc.cl');
    await page.fill('[name="password"]', 'Admin123!');
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL('/admin');
  });

  test('crear período y subir carga', async ({ page }) => {
    // Ir a períodos
    await page.click('a:has-text("Períodos")');
    
    // Crear nuevo período
    await page.click('button:has-text("Nuevo Período")');
    await page.fill('[name="name"]', 'Marzo 2025');
    await page.fill('[name="year"]', '2025');
    await page.fill('[name="month"]', '3');
    await page.click('button:has-text("Crear")');
    
    // Abrir período
    await page.click('button:has-text("Abrir")');
    
    // Subir archivo
    await page.click('a:has-text("Cargas")');
    await page.click('button:has-text("Subir Archivo")');
    await page.setInputFiles('input[type="file"]', 'test-data/carga_marzo.xlsx');
    await page.click('button:has-text("Subir")');
    
    // Ver preview
    await expect(page.locator('text=Vista previa')).toBeVisible();
    
    // Confirmar
    await page.click('button:has-text("Confirmar Carga")');
    await expect(page.locator('text=Carga confirmada')).toBeVisible();
  });
});
```

---

## Mejores Prácticas

### Naming Conventions

```typescript
// ✅ Buenos nombres
test('should return 401 when credentials are invalid')
test('should redirect to dashboard after successful login')
test('should show validation error when email is missing')

// ❌ Malos nombres
test('login test')
test('test login')
test('it works')
```

### Arrange-Act-Assert (AAA)

```typescript
test('should calculate net salary correctly', () => {
  // Arrange
  const gross = 1000000;
  const deductions = { afp: 100000, health: 70000, tax: 50000 };
  
  // Act
  const net = calculateNetSalary(gross, deductions);
  
  // Assert
  expect(net).toBe(780000);
});
```

### Data-Driven Tests

```typescript
// pytest parametrize
@pytest.mark.parametrize("rut,expected", [
    ("12.345.678-9", True),
    ("12.345.678-5", False),
    ("11111111-1", True),
])
def test_validate_rut(rut, expected):
    assert validate_chilean_rut(rut) == expected
```

```typescript
// Vitest parametrize
import { test, expect } from 'vitest';

const validRUTs = [
  '12.345.678-9',
  '12345678-9',
  '11.111.111-1',
];

const invalidRUTs = [
  '12.345.678-5',
  'invalid',
  '123',
];

validRUTs.forEach(rut => {
  test(`validates ${rut}`, () => {
    expect(validateRUT(rut)).toBe(true);
  });
});

invalidRUTs.forEach(rut => {
  test(`rejects ${rut}`, () => {
    expect(validateRUT(rut)).toBe(false);
  });
});
```

### Test Isolation

```typescript
// ✅ Cada test independiente
test('create user', async () => {
  const user = await createUser(data);
  expect(user.id).toBeDefined();
});

test('get user', async () => {
  // No depende del test anterior
  const user = await createUser(data);
  const found = await getUser(user.id);
  expect(found).toEqual(user);
});

// ❌ Tests dependientes
test('create user', async () => {
  globalUser = await createUser(data); // Pollutes global state
});

test('get user', async () => {
  const found = await getUser(globalUser.id); // Depends on previous
});
```

### Cleanup

```typescript
// Vitest
import { afterEach, vi } from 'vitest';

afterEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
});

// Playwright
test.afterEach(async ({ page }) => {
  await page.context().clearCookies();
  await page.context().clearPermissions();
});
```

---

## CI/CD Integration

### GitHub Actions

```yaml
# .github/workflows/test.yml
name: Tests

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test_recibos_clebc
        ports: 5432:5432
        options: --health-cmd="pg_isready" --health-interval=10s --health-timeout=5s --health-retries=5
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: 'pip'
      
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt -r requirements-dev.txt
      
      - name: Run migrations
        run: |
          cd backend
          alembic upgrade head
      
      - name: Run tests
        run: |
          cd backend
          pytest --cov=app --cov-report=xml --cov-fail-under=80
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./backend/coverage.xml
  
  frontend-tests:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Setup Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json
      
      - name: Install dependencies
        run: |
          cd frontend
          npm ci
      
      - name: Run lint
        run: |
          cd frontend
          npm run lint
      
      - name: Run tests
        run: |
          cd frontend
          npm test -- --coverage
      
      - name: Build Storybook
        run: |
          cd frontend
          npm run build-storybook
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./frontend/coverage/lcov.info
  
  e2e-tests:
    runs-on: ubuntu-latest
    needs: [backend-tests, frontend-tests]
    if: github.event_name == 'pull_request'
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Start services
        run: docker-compose -f docker-compose.yml -f docker-compose.test.yml up -d
      
      - name: Wait for services
        run: sleep 30
      
      - name: Run E2E tests
        run: |
          cd frontend
          npx playwright test
      
      - name: Upload Playwright report
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: playwright-report
          path: frontend/playwright-report/
          retention-days: 7
```

---

## Métricas y Quality Gates

### Quality Gates (SonarQube / Codecov)

| Métrica | Threshold | Acción si falla |
|---------|-----------|-----------------|
| **Coverage** | ≥ 80% | Block merge |
| **Duplicated Lines** | < 3% | Warning |
| **Maintainability** | A | Warning |
| **Security Hotspots** | 0 | Block merge |
| **Bugs** | 0 | Block merge |
| **Vulnerabilities** | 0 | Block merge |

### Badges README

```markdown
![Backend Tests](https://github.com/CLEBC/recibos-clebc/workflows/Backend%20Tests/badge.svg)
![Frontend Tests](https://github.com/CLEBC/recibos-clebc/workflows/Frontend%20Tests/badge.svg)
![E2E Tests](https://github.com/CLEBC/recibos-clebc/workflows/E2E%20Tests/badge.svg)
![Coverage](https://codecov.io/gh/CLEBC/recibos-clebc/branch/main/graph/badge.svg)
![Security](https://img.shields.io/badge/security-audited-brightgreen)
```