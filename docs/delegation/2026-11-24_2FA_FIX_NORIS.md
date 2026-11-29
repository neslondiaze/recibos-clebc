# Delegación Tareas 2FA — Noris (Frontend)
**Fecha:** 2026-11-24  
**Proyecto:** CLEBC Recibos  
**Asignado a:** Noris (Frontend)  
**Prioridad:** ALTA  
**Reporta a:** Cristian (Project Director)

---

## Contexto
Usuario reporta códigos 2FA inválidos tras activación. Causa raíz: desincronización de reloj del dispositivo + falta de feedback visual en UI. Backend (Nelson) implementa fix de issuer y ventana extendida.

---

## Tareas Asignadas

| ID | Tarea | Archivo | Detalle | Estado | Límite |
|----|-------|---------|---------|--------|--------|
| FE-2FA-001 | Banner advertencia sincronización | `frontend/src/pages/TwoFASetup.tsx`, `TwoFAVerify.tsx` | Banner prominente: "⚠️ Sincroniza la hora de tu dispositivo (Ajustes → Fecha/hora → Automático)" | ✅ Completado | 20 min |
| FE-2FA-002 | Mostrar hora servidor | `frontend/src/pages/TwoFASetup.tsx`, `TwoFAVerify.tsx` | Fetch `GET /api/v1/auth/time` → mostrar "Hora servidor: HH:MM:SS UTC" junto al input TOTP (actualiza cada 30s) | ✅ Completado | 30 min |
| FE-2FA-003 | Tooltip input TOTP | `frontend/src/pages/TwoFASetup.tsx:178`, `TwoFAVerify.tsx` | Tooltip: "El código cambia cada 30s. Si falla, verifica que la hora de tu celular sea automática" | ✅ Completado | 15 min |

---

## Especificaciones de UI

> **FE-2FA-001 (Banner):**
> ```tsx
> // En TwoFASetup.tsx y TwoFAVerify.tsx, arriba del formulario
> <div className="mb-4 p-3 bg-amber-50 border border-amber-200 rounded-lg flex items-start gap-3" role="alert">
>   <AlertTriangle className="w-5 h-5 text-amber-600 mt-0.5 shrink-0" aria-hidden="true" />
>   <div className="text-sm text-amber-800">
>     <strong>Importante:</strong> Sincroniza la hora de tu dispositivo → 
>     <code className="px-1 bg-amber-100 rounded">Ajustes → Fecha/hora → Automático</code>
>     <br />Los códigos 2FA dependen de la hora exacta.
>   </div>
> </div>
> ```

> **FE-2FA-002 (Hora servidor):**
> ```tsx
> const [serverTime, setServerTime] = useState<string>('');
> 
> useEffect(() => {
>   const fetchTime = async () => {
>     try {
>       const res = await api.get('/auth/time');
>       setServerTime(new Date(res.data.server_time * 1000).toLocaleTimeString('es-ES', { timeZone: 'UTC' }) + ' UTC');
>     } catch { /* silent */ }
>   };
>   fetchTime();
>   const interval = setInterval(fetchTime, 30000); // cada 30s
>   return () => clearInterval(interval);
> }, []);
> 
> // En JSX, junto al input:
> <p className="text-xs text-clebc-text-secondary text-center mt-1 font-mono">
>   Hora servidor: {serverTime || 'cargando...'}
> </p>
> ```

> **FE-2FA-003 (Tooltip):**
> ```tsx
> // En el hint existente (TwoFASetup.tsx:178-180, TwoFAVerify.tsx equivalente)
> <p id="totp-hint" className="text-xs text-clebc-text-secondary text-center mt-1" 
>    title="El código cambia cada 30s. Si falla, verifica que la hora de tu celular sea automática (Ajustes → Fecha/hora → Automático)">
>   Ingresa el código que muestra tu app autenticadora (cambia cada 30s)
> </p>
> ```

---

## Criterios de Aceptación
- [ ] Banner visible y claro en ambas páginas (Setup y Verify)
- [ ] Hora del servidor se actualiza cada 30s sin parpadeo
- [ ] Tooltip aparece al hacer hover en el hint
- [ ] No rompe layout en móvil (responsive)
- [ ] Accesibilidad: `role="alert"`, contraste WCAG AA

---

## Dependencias
- `FE-2FA-002` requiere `BE-2FA-004` (endpoint `/auth/time` de Nelson) ✅ **DISPONIBLE**
- `FE-2FA-001` y `FE-2FA-003` **completados** — implementados en commit `3e6b632`
- **Validación QA APROBADA** — GO para producción, FE-002 autorizado a proceder

---

## Entrega
Commit en rama `feature/2fa-fix-frontend` → PR hacia `main` → Cristian revisa y mergea.