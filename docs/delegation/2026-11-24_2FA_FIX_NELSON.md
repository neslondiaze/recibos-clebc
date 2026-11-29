# Delegación Tareas 2FA — Nelson (Backend)
**Fecha:** 2026-11-24  
**Proyecto:** CLEBC Recibos  
**Asignado a:** Nelson (Backend)  
**Prioridad:** ALTA  
**Reporta a:** Cristian (Project Director)

---

## Contexto
Usuario reporta que tras activar 2FA, su app autenticadora no genera códigos válidos. Análisis revela: implementación correcta (tests pasan), pero **ventana de verificación estrecha** (`window=1` = ±30s) e **issuer con espacio** (`"CLEBC Recibos"`) causan fallos en producción por desincronización de reloj y parsing de apps.

---

## Tareas Asignadas

| ID | Tarea | Archivo | Línea | Detalle | Estado | Límite |
|----|-------|---------|-------|---------|--------|--------|
| BE-2FA-001 | Cambiar issuer a sin espacios | `backend/app/core/config.py` | — | `TOTP_ISSUER: str = "CLEBC-Recibos"` | ✅ Completado | 15 min |
| BE-2FA-002 | Issuer configurable via settings | `backend/app/core/config.py` + `security.py` | — | `settings.TOTP_ISSUER` usado en `get_totp_uri()` | ✅ Completado | 30 min |
| BE-2FA-003 | Aumentar ventana verificación | `backend/app/core/security.py` | 102 | `valid_window=1` → `2` (±60s = 150s tolerancia) | ✅ Completado | 10 min |
| BE-2FA-004 | Endpoint `/auth/time` | `backend/app/api/v1/auth.py` | — | `GET /auth/time` sin auth, 60/min, retorna timestamp UTC | ✅ Completado | 30 min |

---

## Especificaciones Técnicas

> **BE-2FA-001 y BE-2FA-002 (Issuer):**
> - URI actual: `otpauth://totp/CLEBC%20Recibos:email?secret=...&issuer=CLEBC%20Recibos`
> - URI objetivo: `otpauth://totp/CLEBC-Recibos:email?secret=...&issuer=CLEBC-Recibos`
> - Config en `config.py`: `TOTP_ISSUER: str = "CLEBC-Recibos"`
> - Usar `settings.TOTP_ISSUER` en `security.py:84`

> **BE-2FA-003 (Ventana):**
> ```python
> def verify_totp(secret: str, token: str, window: int = 2) -> bool:  # era 1
>     totp = pyotp.TOTP(secret)
>     return totp.verify(token, valid_window=window)
> ```
> Permite código actual + anterior + siguiente (3 ventanas = 150s tolerancia)

> **BE-2FA-004 (Endpoint tiempo):**
> ```python
> @router.get("/time")
> async def get_server_time():
>     from datetime import datetime, timezone
>     return {
>         "server_time": int(datetime.now(timezone.utc).timestamp()),
>         "timezone": "UTC",
>         "iso8601": datetime.now(timezone.utc).isoformat()
>     }
> ```
> Rate limit: 60/min, sin auth requerida

---

## Criterios de Aceptación
- [ ] Tests existentes siguen pasando (`pytest tests/test_e2e_auth.py -k 2fa`)
- [ ] Tests seguridad 2FA siguen pasando (`pytest tests/test_security.py -k 2fa`)
- [ ] Nuevo endpoint `/auth/time` responde <100ms
- [ ] Issuer sin espacios en QR generado (verificar en logs/setup)

---

## Dependencias
- `FE-2FA-002` (Noris) depende de `BE-2FA-004`

---

## Entrega
Commit en rama `feature/2fa-fix-backend` → PR hacia `main` → Cristian revisa y mergea.