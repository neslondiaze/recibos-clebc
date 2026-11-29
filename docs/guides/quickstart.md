# Inicio Rápido

Guía para poner en marcha el sistema CLEBC en menos de 5 minutos.

## Prerrequisitos

- **Docker** 24+ y **Docker Compose** 2.24+
- **Git** 2.40+
- **4 GB RAM** mínimo disponible
- Puertos **3000**, **8000**, **5432**, **6379** libres

## Instalación

### 1. Clonar repositorio

```bash
git clone https://github.com/CLEBC/recibos-clebc.git
cd recibos-clebc
```

### 2. Configurar variables de entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar con tus valores
# Mínimo requerido: POSTGRES_PASSWORD, SECRET_KEY, JWT_SECRET
nano .env
```

Variables críticas en `.env`:

```env
# Base de datos
POSTGRES_PASSWORD=tu_password_seguro_aqui
POSTGRES_DB=recibos_clebc
POSTGRES_USER=clebc_user

# Seguridad (generar con: openssl rand -hex 32)
SECRET_KEY=tu_secret_key_aqui
JWT_SECRET=tu_jwt_secret_aqui
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Frontend
VITE_API_URL=http://localhost:8000
```

### 3. Levantar servicios

```bash
# Desarrollo (con hot reload)
docker-compose up -d

# Ver logs
docker-compose logs -f

# Verificar estado
docker-compose ps
```

### 4. Verificar instalación

| Servicio | URL | Credenciales |
|----------|-----|--------------|
| **Frontend** | http://localhost:3000 | - |
| **API Docs** | http://localhost:8000/docs | - |
| **API Health** | http://localhost:8000/health | - |
| **Storybook** | http://localhost:6006 | - |

## Primer uso

### Crear usuario administrador

```bash
# Ejecutar migraciones y seed
docker-compose exec backend python -m scripts.init_db

# O crear admin manualmente
docker-compose exec backend python -c "
from app.core.security import get_password_hash
from app.models.user import User
from app.db.session import SessionLocal
db = SessionLocal()
admin = User(
    email='admin@clebc.cl',
    hashed_password=get_password_hash('Admin123!'),
    full_name='Administrador CLEBC',
    role='admin',
    is_active=True
)
db.add(admin)
db.commit()
print('Admin creado: admin@clebc.cl / Admin123!')
"
```

### Acceder al sistema

1. Abre http://localhost:3000
2. Login con: `admin@clebc.cl` / `Admin123!`
3. Configura 2FA en tu primer acceso
4. ¡Listo para usar!

## Comandos útiles

```bash
# Ver logs de un servicio
docker-compose logs -f backend
docker-compose logs -f frontend

# Reiniciar servicios
docker-compose restart

# Parar todo
docker-compose down

# Parar y limpiar volúmenes (¡CUIDADO: borra BD!)
docker-compose down -v

# Reconstruir imágenes
docker-compose build --no-cache

# Ejecutar tests
docker-compose exec backend pytest
docker-compose exec frontend npm test

# Acceder a shell del backend
docker-compose exec backend bash

# Acceder a shell del frontend
docker-compose exec frontend sh
```

## Estructura de directorios

```
recibos-clebc/
├── backend/                 # API FastAPI
│   ├── app/
│   │   ├── api/            # Endpoints REST
│   │   ├── core/           # Config, security
│   │   ├── models/         # Modelos SQLAlchemy
│   │   ├── schemas/        # Schemas Pydantic
│   │   ├── services/       # Lógica de negocio
│   │   └── db/             # Sesión BD, migraciones
│   └── tests/
├── frontend/               # React + Vite
│   ├── src/
│   │   ├── components/     # Componentes UI
│   │   ├── pages/          # Páginas/Rutas
│   │   ├── context/        # React Context
│   │   ├── services/       # Cliente API
│   │   └── styles/         # CSS/Tailwind
│   └── .storybook/         # Storybook config
├── docker/                 # Dockerfiles
├── docs/                   # Documentación MkDocs
├── design-tokens/          # Design System tokens
└── scripts/                # Scripts utilitarios
```

## Solución de problemas

### Puerto ocupado

```bash
# Ver qué usa el puerto
lsof -i :3000
lsof -i :8000

# Cambiar puertos en docker-compose.yml
ports:
  - "3001:3000"  # Frontend en 3001
  - "8001:8000"  # Backend en 8001
```

### Error de permisos en volúmenes

```bash
# Linux/macOS
sudo chown -R $USER:$USER .

# O usar usuario root en container (docker-compose.yml)
user: "0:0"
```

### Base de datos no inicia

```bash
# Ver logs de postgres
docker-compose logs postgres

# Recrear volumen
docker-compose down -v
docker-compose up -d postgres
# Esperar a que esté healthy
docker-compose up -d
```

### Frontend no compila

```bash
# Limpiar cache y reinstalar
docker-compose exec frontend rm -rf node_modules package-lock.json
docker-compose exec frontend npm install
docker-compose restart frontend
```

## Siguientes pasos

- [Configurar autenticación](auth.md)
- [Explorar Portal Empleado](employee-portal.md)
- [Configurar Panel Admin](admin-panel.md)
- [Revisar API Reference](api-reference.md)
- [Ver arquitectura](architecture/overview.md)