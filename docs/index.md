# CLEBC - Sistema de Recibos de Sueldo

**Documentación técnica oficial del Sistema de Recibos de Sueldo CLEBC**

---

## 🚀 Inicio Rápido

```bash
# Clonar repositorio
git clone https://github.com/CLEBC/recibos-clebc.git
cd recibos-clebc

# Levantar con Docker Compose
docker-compose up -d

# Acceder a la aplicación
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# Documentación API: http://localhost:8000/docs
```

---

## 📖 Guías Principales

| Guía | Descripción |
|------|-------------|
| [Inicio Rápido](guides/quickstart.md) | Configuración y primer uso en 5 minutos |
| [Autenticación](guides/auth.md) | Login, 2FA, recuperación de contraseña |
| [Portal Empleado](guides/employee-portal.md) | Vista del empleado: recibos, perfil, 2FA |
| [Panel Admin](guides/admin-panel.md) | Gestión de empleados, períodos, cargas |
| [API Reference](guides/api-reference.md) | Referencia completa de endpoints REST |

---

## 🏗️ Arquitectura

```mermaid
graph TB
    subgraph "Frontend"
        FE[React + Vite + Tailwind]
        SB[Storybook]
    end
    subgraph "Backend"
        API[FastAPI + Python]
        DB[(PostgreSQL)]
        REDIS[(Redis)]
    end
    subgraph "Infra"
        NGINX[Nginx Proxy]
        DOCKER[Docker Compose]
    end

    FE --> NGINX
    NGINX --> API
    API --> DB
    API --> REDIS
```

Ver [Arquitectura completa](architecture/overview.md)

---

## 🎨 Design System

- **Colores**: Primary `#FC8C12`, Secondary `#EFDCC3`, Background `#E6E0DB`
- **Tipografía**: Inter (UI), JetBrains Mono (código)
- **Tokens**: [Design Tokens](development/design-tokens.md) - JSON, CSS, TypeScript, Figma
- **Componentes**: [Storybook](http://localhost:6006) - 12+ componentes documentados

---

## 📦 Stack Tecnológico

| Capa | Tecnología | Versión |
|------|------------|---------|
| Frontend | React + TypeScript | 18.2 / 5.9 |
| Build | Vite | 5.2 |
| Estilos | Tailwind CSS | 3.4 |
| Backend | FastAPI + Python | 0.109 / 3.11 |
| Base de Datos | PostgreSQL | 15 |
| Cache/Sessions | Redis | 7 |
| Proxy | Nginx | 1.25 |
| Contenedores | Docker Compose | 2.24 |

---

## 🔐 Características de Seguridad

- ✅ Autenticación JWT con refresh tokens
- ✅ 2FA obligatorio (TOTP + códigos de respaldo)
- ✅ Rate limiting adaptativo
- ✅ Headers de seguridad (CSP, HSTS, etc.)
- ✅ Validación estricta con Zod/Pydantic
- ✅ Sanitización de inputs
- ✅ Logs de auditoría

---

## 📚 Documentación Adicional

- [Desarrollo Local](development/local-setup.md)
- [Testing](development/testing.md)
- [Storybook](development/storybook.md)
- [Despliegue con Docker](deployment/docker.md)
- [CI/CD Pipeline](deployment/ci-cd.md)
- [Runbooks Operacionales](runbooks/deploy.md)

---

## 🤝 Contribuir

1. Fork el repositorio
2. Crea una rama: `git checkout -b feature/nueva-funcionalidad`
3. Commit tus cambios: `git commit -m 'feat: agregar nueva funcionalidad'`
4. Push: `git push origin feature/nueva-funcionalidad`
5. Abre un Pull Request

Ver [Guía de Contribución](contributing.md)

---

## 📄 Licencia

Este proyecto está bajo licencia propietaria de CLEBC.
Ver [Licencia](license.md) para más detalles.

---

## 📞 Soporte

- **Email**: soporte@clebc.cl
- **Issues**: [GitHub Issues](https://github.com/CLEBC/recibos-clebc/issues)
- **Documentación API**: `/docs` en el backend

---

*Última actualización: {{ git_revision_date_localized }}*