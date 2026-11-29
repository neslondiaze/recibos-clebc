# Performance Optimization Artifacts

## Contenido

| Archivo | Descripción |
|---------|-------------|
| `optimization-report.md` | Reporte completo de tuning de performance |
| `README.md` | Este archivo |
| `../scripts/benchmark.py` | Script de load testing y micro-benchmarks |

## Resumen Ejecutivo

| Métrica | Actual | Objetivo | Estado |
|---------|--------|----------|--------|
| P95 API Latency | ~450ms | < 200ms | 🔴 |
| PDF Generation (1) | ~800ms | < 1s | ✅ |
| Carga Masiva 1000 | ~12s | < 3s | 🔴 |
| 100 Concurrent Users | Errors > 5% | 0 errors | 🔴 |
| Bundle Size (gz) | ~180 KB | < 150 KB | 🟡 |

## Quick Wins (Implementar Ya)

1. **SQLite WAL Mode** - 30 min, -60% latencia P95
2. **Índices Compuestos** - 1 hora, -40% query time
3. **Security Headers** - 1 hora, compliance
4. **Upload Size Enforce** - 30 min, DoS prevention

## Cómo Ejecutar Benchmarks

```bash
# Micro-benchmarks rápidos (50 iteraciones cada endpoint)
python scripts/benchmark.py --micro --url http://localhost:8000

# Database operations benchmark
python scripts/benchmark.py --db --url http://localhost:8000

# Load test completo (ramp-up + sustained + spike)
python scripts/benchmark.py --full --url http://localhost:8000 --users 100 --duration 300

# Load test rápido (20 users, 30s)
python scripts/benchmark.py --url http://localhost:8000
```

## Dependencias del Benchmark

```bash
pip install httpx rich
```

## Métricas de Verificación (Targets)

| Endpoint | P95 Target | P99 Target |
|----------|------------|------------|
| `/health` | < 50ms | < 100ms |
| `/api/v1/auth/me` | < 100ms | < 200ms |
| `/api/v1/empleados` | < 100ms | < 200ms |
| `/api/v1/recibos` | < 150ms | < 300ms |
| `/api/v1/portal/mis-recibos` | < 100ms | < 200ms |
| `/api/v1/admin/estadisticas` | < 200ms | < 500ms |
| PDF generation | < 1000ms | < 2000ms |
| Masiva 1000 recibos | < 3000ms | < 5000ms |

## Próximos Pasos

Ver `optimization-report.md` sección **Implementation Priority** para plan por fases.