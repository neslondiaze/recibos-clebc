# Guía de Contribución

¡Gracias por tu interés en contribuir al Sistema CLEBC! Este documento te guiará a través del proceso.

## 🚀 Inicio Rápido

### 1. Configurar Entorno

```bash
# Fork el repositorio en GitHub
# Clonar tu fork
git clone https://github.com/TU_USUARIO/recibos-clebc.git
cd recibos-clebc

# Configurar upstream
git remote add upstream https://github.com/CLEBC/recibos-clebc.git

# Levantar entorno desarrollo
docker-compose up -d

# Verificar que funciona
curl http://localhost:3000  # Frontend
curl http://localhost:8000/health  # Backend
```

### 2. Crear Rama

```bash
git checkout -b feat/nueva-funcionalidad
# o
git checkout -b fix/correccion-bug
# o
git checkout -b docs/mejora-documentacion
```

### 3. Desarrollar

```bash
# Backend
cd backend
pip install -r requirements-dev.txt
pytest --cov=app  # Tests

# Frontend
cd frontend
npm install
npm run dev  # Servidor dev
npm test  # Tests
npm run lint  # Linting
```

### 4. Commit y Push

```bash
git add .
git commit -m "feat(auth): add backup codes regeneration endpoint"
git push origin feat/nueva-funcionalidad
```

### 5. Pull Request

Abre PR contra `main` en el repositorio original.

---

## 📋 Estándares de Código

### Convenciones de Commits

Usamos [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

| Type | Descripción | Ejemplo |
|------|-------------|---------|
| `feat` | Nueva funcionalidad | `feat(auth): add backup codes regeneration` |
| `fix` | Corrección bug | `fix(payroll): correct overtime calculation` |
| `docs` | Documentación | `docs(api): update error codes reference` |
| `style` | Formato, sin lógica | `style(frontend): format Button component` |
| `refactor` | Refactor sin cambio comportamiento | `refactor(payroll): extract tax calculation` |
| `perf` | Mejora performance | `perf(db): add index on receipts.employee_id` |
| `test` | Tests | `test(auth): add 2FA verification tests` |
| `chore` | Mantenimiento, deps, config | `chore(deps): update fastapi to 0.109` |
| `build` | Build system, CI | `build(docker): optimize frontend Dockerfile` |
| `ci` | CI/CD config | `ci(github): add dependabot for npm packages` |
| `revert` | Revert commit | `revert: feat(auth): add backup codes` |

**Scopes comunes:** `auth`, `payroll`, `employees`, `reports`, `uploads`, `config`, `frontend`, `backend`, `db`, `infra`, `docs`, `deps`, `security`

### Ejemplos

```bash
# Feature nueva
git commit -m "feat(auth): add backup codes regeneration endpoint"

# Bug fix
git commit -m "fix(payroll): correct overtime calculation for night shifts"

# Refactor
git commit -m "refactor(payroll): extract tax calculation to dedicated service"

# Docs
git commit -m "docs(api): add rate limiting documentation with examples"

# Test
git commit -m "test(payroll): add integration test for receipt generation flow"

# Chore
git commit -m "chore(deps): upgrade fastapi to 0.109.0"

# Breaking change
git commit -m "feat(api)!: change receipt verification endpoint response format

BREAKING CHANGE: verification endpoint now returns {valid: boolean, receipt: object} instead of {receipt: object}"
```

### Style Guides

#### Python (Backend)

```bash
# Formato
black --line-length=100 .

# Linting
ruff check --fix .

# Type checking
mypy app/

# Imports ordenados
ruff check --select=I --fix .
```

```python
# Estilo
from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.hr.employee import Employee
from app.schemas.employees import EmployeeCreate, EmployeeResponse
from app.services.employees import EmployeeService

router = APIRouter(prefix="/employees", tags=["employees"])

@router.post("/", response_model=EmployeeResponse, status_code=201)
async def create_employee(
    data: EmployeeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EmployeeResponse:
    """Crear nuevo empleado."""
    service = EmployeeService(db)
    employee = await service.create(data)
    return EmployeeResponse.model_validate(employee)
```

#### TypeScript/React (Frontend)

```bash
# Formato
npm run format  # prettier

# Linting
npm run lint  # eslint

# Type checking
npm run typecheck  # tsc --noEmit
```

```tsx
// Componentes
import { FC, useState } from 'react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useAuth } from '@/hooks/useAuth';

interface EmployeeFormProps {
  onSubmit: (data: EmployeeFormData) => Promise<void>;
  initialData?: Employee;
}

export const EmployeeForm: FC<EmployeeFormProps> = ({ onSubmit, initialData }) => {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { user } = useAuth();

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const formData = new FormData(e.currentTarget);
      const data = Object.fromEntries(formData.entries());
      await onSubmit(data as EmployeeFormData);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      <FormField label="Nombre completo" required>
        <Input
          name="full_name"
          defaultValue={initialData?.full_name}
          required
          aria-describedby="full_name-help"
        />
      </FormField>
      
      <Button type="submit" loading={isSubmitting}>
        {isSubmitting ? 'Guardando...' : 'Guardar'}
      </Button>
    </form>
  );
};
```

---

## 🧪 Testing

### Backend

```bash
cd backend

# Todos los tests
pytest

# Con coverage
pytest --cov=app --cov-report=html --cov-fail-under=80

# Solo unit
pytest -m unit

# Solo integration
pytest -m integration

# Verbose
pytest -v -s

# Tests específicos
pytest tests/integration/test_payroll_flow.py::TestPayrollFlow::test_full_payroll_flow -v
```

### Frontend

```bash
cd frontend

# Tests
npm test

# Watch mode
npm run test:watch

# Coverage
npm run test:coverage

# UI
npm run test:ui
```

### E2E

```bash
cd frontend
npx playwright test
npx playwright test --ui
npx playwright test --project=chromium
```

---

## 📝 Pull Request Checklist

### Antes de Abrir PR

- [ ] Tests pasan localmente (`pytest`, `npm test`)
- [ ] Linting pasa (`ruff`, `eslint`, `prettier`)
- [ ] Type checking pasa (`mypy`, `tsc --noEmit`)
- [ ] Build funciona (`docker-compose build`, `npm run build`)
- [ ] Tests de integración pasan
- [ ] Documentación actualizada (si aplica)
- [ ] Changelog actualizado (si feature/fix)
- [ ] Commits siguen conventional commits
- [ ] No hay conflictos con `main`

### Plantilla PR

```markdown
## Descripción
Breve descripción de los cambios.

## Tipo de Cambio
- [ ] Bug fix
- [ ] Nueva feature
- [ ] Breaking change
- [ ] Docs update
- [ ] Refactor
- [ ] Performance improvement
- [ ] Test addition

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] E2E tests pass (si aplica)
- [ ] Manual testing done

## Screenshots (si UI)
| Before | After |
|--------|-------|
| ![before](url) | ![after](url) |

## Checklist
- [ ] Tests pass
- [ ] Linting pass
- [ ] Type checking pass
- [ ] Build passes
- [ ] Docs updated
- [ ] Changelog updated
- [ ] No breaking changes (o documented)

## Related Issues
Closes #123
Related to #456
```

---

## 🏷️ Labels GitHub

| Label | Color | Descripción |
|-------|-------|-------------|
| `bug` | 🔴 `#d73a4a` | Bug confirmado |
| `enhancement` | 🟢 `#a2eeef` | Nueva feature solicitada |
| `documentation` | 🔵 `#0075ca` | Mejora documentación |
| `good first issue` | 🟣 `#7057ff` | Bueno para principiantes |
| `help wanted` | 🟠 `#ff9900` | Se busca ayuda |
| `question` | 🟣 `#d876e3` | Pregunta/discusión |
| `security` | 🔴 `#ff0000` | Vulnerabilidad seguridad |
| `breaking change` | ⚫ `#000000` | Cambio incompatible |
| `dependencies` | 🟤 `#c5def5` | Actualización deps |
| `performance` | 🟡 `#fbca04` | Mejora rendimiento |
| `refactor` | 🟣 `#6f42c1` | Refactorización |
| `test` | 🔵 `#0075ca` | Tests faltantes/fallidos |
| `ui/ux` | 🟠 `#fbca04` | Mejora interfaz |
| `backend` | 🔵 `#0075ca` | Backend |
| `frontend` | 🟣 `#6f42c1` | Frontend |
| `devops` | 🟢 `#28a745` | Infra/CI/CD |
| `database` | 🟤 `#c5def5` | Base de datos |

---

## 🐛 Reportar Bugs

### Plantilla Bug Report

```markdown
## Descripción
Descripción clara y concisa del bug.

## Pasos para Reproducir
1. Ir a '...'
2. Hacer clic en '...'
3. Desplazarse a '...'
4. Ver error

## Comportamiento Esperado
Qué debería pasar.

## Comportamiento Actual
Qué pasa realmente.

## Capturas de Pantalla
Si aplica, añade capturas.

## Entorno
- OS: [ej. Ubuntu 22.04, macOS 14, Windows 11]
- Browser: [ej. Chrome 120, Firefox 121, Safari 17]
- Version: [ej. v1.0.0]
- Docker: [ej. 24.0.7]

## Información Adicional
Logs, stack traces, config relevante.
```

---

## 💡 Request Features

### Plantilla Feature Request

```markdown
## Problema
Descripción clara del problema que resuelve la feature.

## Solución Propuesta
Descripción clara de la solución deseada.

## Alternativas Consideradas
Otras soluciones evaluadas.

## Contexto Adicional
Screenshots, mockups, referencias, etc.

## Impacto
- Usuarios afectados:
- Complejidad estimada:
- Dependencias:
```

---

## 🔒 Seguridad

### Reportar Vulnerabilidades

**NO** abras issue público para vulnerabilidades de seguridad.

Envía email a: **security@clebc.cl**

Incluye:
- Descripción de la vulnerabilidad
- Pasos para reproducir
- Impacto potencial
- Versión afectada
- Tu información de contacto

### Política de Seguridad

- Respondemos en 48h
- Confirmamos recepción
- Investigamos y validamos
- Coordinamos disclosure responsable
- Publicamos advisory tras fix

---

## 📞 Contacto

- **Email**: dev@clebc.cl
- **Slack**: #clebc-contributors (solicita invitación)
- **Discord**: discord.gg/clebc-dev
- **Issues**: github.com/CLEBC/recibos-clebc/issues

---

## 📜 Código de Conducta

### Nuestro Compromiso

Nos comprometemos a hacer de la participación en este proyecto una experiencia libre de acoso para todos, independientemente de edad, tamaño corporal, discapacidad visible o invisible, etnia, características sexuales, identidad y expresión de género, nivel de experiencia, educación, estatus socioeconómico, nacionalidad, apariencia personal, raza, religión, o identidad y orientación sexual.

### Estándares

**Comportamiento positivo:**
- Lenguaje acogedor e inclusivo
- Respetar diferentes puntos de vista
- Aceptar críticas constructivas
- Enfocarse en lo mejor para la comunidad
- Empatía hacia otros miembros

**Comportamiento inaceptable:**
- Lenguaje o imágenes sexualizadas
- Trolling, comentarios insultantes/despectivos
- Acoso público o privado
- Publicar información privada sin consentimiento
- Conducta inapropiada en contexto profesional

### Aplicación

Los mantenedores tienen derecho a remover, editar o rechazar comentarios, commits, código, issues, PRs que no se alineen con este código.

### Reporte

Reporta incidencias a: **conduct@clebc.cl**

---

## 📚 Recursos

- [Documentación](https://docs.clebc.cl)
- [API Reference](https://api.recibos.clebc.cl/docs)
- [Storybook](https://storybook.clebc.cl)
- [Architecture Docs](https://docs.clebc.cl/architecture/)
- [Runbooks](https://docs.clebc.cl/runbooks/)

---

## 🙏 Agradecimientos

Gracias a todos los contribuyentes que hacen posible este proyecto.

<a href="https://github.com/CLEBC/recibos-clebc/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CLEBC/recibos-clebc" />
</a>