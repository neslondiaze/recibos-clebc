"""
Punto de entrada principal de la aplicación FastAPI.
Sistema de Gestión de Recibos de Pago - CLEBC
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import os

from app.core.config import settings
from app.core.database import engine, Base, get_db
from app.core.rate_limit import setup_rate_limiting
from app.api.v1 import auth, empleados, periodos, recibos, cargas, portal, admin, configuracion, notificaciones


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Eventos de inicio y apagado de la aplicación."""
    # Startup: Crear tablas si no existen
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown: Cerrar conexiones
    await engine.dispose()


app = FastAPI(
    title="Sistema de Recibos de Pago - CLEBC",
    description="API para gestión de nóminas y recibos de pago del Consejo Legislativo del Estado Bolivariano de Cojedes",
    version="1.0.0",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)

# Configurar rate limiting
setup_rate_limiting(app)

# Configuración CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Montar archivos estáticos (PDFs generados y logos configurables)
os.makedirs("storage", exist_ok=True)
os.makedirs("storage/logos", exist_ok=True)
os.makedirs("storage/recibos", exist_ok=True)
os.makedirs("storage/uploads", exist_ok=True)
app.mount("/storage", StaticFiles(directory="storage"), name="storage")

# Incluir routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Autenticación"])
app.include_router(empleados.router, prefix="/api/v1/empleados", tags=["Empleados"])
app.include_router(periodos.router, prefix="/api/v1/periodos", tags=["Períodos"])
app.include_router(recibos.router, prefix="/api/v1/recibos", tags=["Recibos"])
app.include_router(cargas.router, prefix="/api/v1/cargas", tags=["Cargas Masivas"])
app.include_router(portal.router, prefix="/api/v1/portal", tags=["Portal Empleado"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Administración"])
app.include_router(configuracion.router, prefix="/api/v1/configuracion", tags=["Configuración"])
app.include_router(notificaciones.router, prefix="/api/v1/notificaciones", tags=["Notificaciones"])


@app.get("/health", tags=["Health Check"])
async def health_check(db: AsyncSession = Depends(get_db)):
    """Endpoint de verificación de salud del servicio.

    Verifica:
    - Conexión a base de datos
    - Configuración de JWT secret
    - Estado de rate limiting storage (Redis/memoria)
    """
    from app.core.rate_limit import get_rate_limit_status

    # Verificar conexión a base de datos
    db_status = "healthy"
    try:
        await db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    # Verificar JWT secret configurado (no usar valor por defecto en producción)
    jwt_status = "configured"
    if settings.SECRET_KEY == "dev-secret-key-change-in-production-min-32-chars":
        if settings.ENVIRONMENT == "production":
            jwt_status = "warning: using default secret in production"
        else:
            jwt_status = "using default (development)"

    # Verificar rate limiting storage
    rate_limit_status = get_rate_limit_status()
    rl_status = "healthy"
    if rate_limit_status.get("storage_type") == "redis" and not rate_limit_status.get("redis_connected", False):
        rl_status = f"unhealthy: {rate_limit_status.get('redis_error', 'Redis connection failed')}"

    overall_status = "healthy"
    if db_status != "healthy" or rl_status != "healthy":
        overall_status = "unhealthy"
    elif "warning" in jwt_status:
        overall_status = "degraded"

    return {
        "status": overall_status,
        "service": "recibos-clebc-backend",
        "version": "1.0.0",
        "checks": {
            "database": db_status,
            "jwt_secret": jwt_status,
            "rate_limiting": rl_status,
            "rate_limit_details": rate_limit_status,
            "environment": settings.ENVIRONMENT
        }
    }


# Prometheus metrics endpoint (opcional)
try:
    from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
    from fastapi.responses import Response

    # Métricas personalizadas
    http_requests_total = Counter(
        "http_requests_total",
        "Total HTTP requests",
        ["method", "endpoint", "status"]
    )
    http_request_duration_seconds = Histogram(
        "http_request_duration_seconds",
        "HTTP request duration in seconds",
        ["method", "endpoint"]
    )
    rate_limit_exceeded_total = Counter(
        "rate_limit_exceeded_total",
        "Total rate limit exceeded events",
        ["endpoint"]
    )
    active_users_gauge = Gauge(
        "active_users",
        "Number of active users"
    )

    @app.middleware("http")
    async def prometheus_middleware(request: Request, call_next):
        import time
        start_time = time.time()
        response = await call_next(request)
        duration = time.time() - start_time

        http_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code
        ).inc()
        http_request_duration_seconds.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)
        return response

    @app.get("/metrics", tags=["Monitoring"], include_in_schema=False)
    async def metrics():
        """Endpoint de métricas Prometheus."""
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

except ImportError:
    # prometheus-client no instalado, métricas deshabilitadas
    pass


@app.get("/", tags=["Root"])
async def root():
    """Endpoint raíz con información básica."""
    return {
        "message": "Sistema de Gestión de Recibos de Pago - CLEBC",
        "version": "1.0.0",
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development"
    )