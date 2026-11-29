# UAT Scripts - User Acceptance Testing CLEBC

## Índice
1. [Introducción y Metodología](#introducción-y-metodología)
2. [Scenario 1: Flujo Completo Admin → Empleados → Período → Recibos](#scenario-1-flujo-completo-admin--empleados--período--recibos)
3. [Scenario 2: Carga Masiva RRHH XLSX 50 Empleados](#scenario-2-carga-masiva-rrhh-xlsx-50-empleados)
4. [Scenario 3: Portal Empleado - Login → 2FA → Descarga PDF](#scenario-3-portal-empleado---login--2fa--descarga-pdf)
5. [Scenario 4: Auditoría - Filtros, Exportación, Trazabilidad](#scenario-4-auditoría---filtros-exportación-trazabilidad)
6. [Scenario 5: Backup → Restore → Verificación Integridad](#scenario-5-backup--restore--verificación-integridad)
7. [Criterios de Aceptación](#criterios-de-aceptación)
8. [Plantilla de Reporte de Defectos](#plantilla-de-reporte-de-defectos)

---

## Introducción y Metodología

### Objetivo
Validar que el sistema cumple los requisitos funcionales y no funcionales desde la perspectiva de los usuarios finales (Admin, RRHH, Empleados) antes del Go-Live en producción.

### Alcance
- **Incluido**: 5 escenarios críticos end-to-end
- **Excluido**: Performance/load testing (separado), penetration testing (separado)

### Participantes
| Rol | Responsable | Disponibilidad |
|-----|-------------|----------------|
| **Test Lead** | QA Lead | Todos los días UAT |
| **Admin Tester** | Admin CLEBC | Días 1-2 |
| **RRHH Tester** | Jefe RRHH / Analista | Días 2-3 |
| **Empleado Tester** | 3-5 empleados reales | Día 3 |
| **Ops Observer** | DevOps | Todos los días |

### Cronograma Sugerido (3 Días)

| Día | Actividad | Duración |
|-----|-----------|----------|
| **Día 1** | Setup datos prueba, Scenario 1 (Admin), Scenario 4 (Auditoría) | 4-5 horas |
| **Día 2** | Scenario 2 (RRHH Carga Masiva), Scenario 5 (Backup/Restore) | 4-5 horas |
| **Día 3** | Scenario 3 (Empleado Portal), Consolidación, Go/No-Go | 3-4 horas |

### Criterios de Pase Global
- ✅ **0 defectos CRITICAL** (bloquean funcionalidad core)
- ✅ **≤ 3 defectos HIGH** (workaround existe pero impacta productividad)
- ✅ **Usabilidad ≥ 4/5** promedio en feedback forms
- ✅ **Rendimiento ≥ 4/5** promedio en feedback forms
- ✅ **Accesibilidad**: 0 barreras críticas (teclado, screen reader, contraste)

---

## Scenario 1: Flujo Completo Admin → Empleados → Período → Recibos

### Precondiciones
- [ ] Ambiente staging/deploy fresco
- [ ] Base de datos limpia (solo usuarios sistema)
- [ ] Usuario Admin creado: `admin@clebc.cl` / 2FA configurado
- [ ] 5 empleados de prueba definidos (ver datos abajo)

### Datos de Prueba - Empleados

| # | RUT | Nombre | Email | Cargo | Área | Sueldo Base | Fecha Ingreso |
|---|-----|--------|-------|-------|------|-------------|---------------|
| 1 | 11.111.111-1 | Ana Admin Test | ana.test@clebc.cl | Administrador | RRHH | 1,500,000 | 2023-01-15 |
| 2 | 22.222.222-2 | Carlos RRHH Test | carlos.test@clebc.cl | Analista RRHH | RRHH | 1,200,000 | 2023-03-01 |
| 3 | 33.333.333-3 | Diana Tech Test | diana.test@clebc.cl | Desarrolladora | Tecnología | 1,800,000 | 2023-06-10 |
| 4 | 44.444.444-4 | Eduardo Ops Test | eduardo.test@clebc.cl | DevOps | Tecnología | 2,000,000 | 2022-11-20 |
| 5 | 55.555.555-5 | Fernanda Fin Test | fernanda.test@clebc.cl | Contadora | Finanzas | 1,400,000 | 2024-01-05 |

### Pasos de Prueba

| Paso | Acción | Resultado Esperado | Evidencia | P/F |
|------|--------|-------------------|-----------|-----|
| **1.1** | Login Admin → Dashboard | Acceso exitoso, dashboard carga < 3s | Screenshot dashboard | |
| **1.2** | Crear 5 empleados (uno a uno) | 5 empleados creados, estado "Activo", auditoría registra CREATE | Lista empleados + auditoría | |
| **1.3** | Verificar 2FA obligatorio en creación | Sistema exige 2FA para roles admin/rrhh | Intento sin 2FA → bloqueado | |
| **1.4** | Crear período "Enero 2025 UAT" | Período creado estado "Borrador", fechas correctas | Detalle período | |
| **1.5** | Cambiar período a "Validando" | Estado actualizado, habilita carga datos | Estado = Validando | |
| **1.6** | Cargar variables nómina para 5 empleados (CSV) | Carga exitosa 5/5 filas, 0 errores, estado confirmado | Resumen carga | |
| **1.7** | Verificar totales en resumen período | Bruto, descuentos, líquido calculados correctamente | Screenshot resumen | |
| **1.8** | Cerrar período (Admin + RRHH approval) | Estado = "Cerrado", botón "Generar recibos" habilitado | Estado = Cerrado | |
| **1.9** | Generar recibos masivos | Job inicia, progreso visible, 5/5 recibos "Generado" | Lista recibos + logs job | |
| **1.10** | Verificar PDF recibo empleado 1 | PDF abre, datos correctos, hash SHA-256 presente, formato OK | PDF descargado + verificación | |
| **1.11** | Verificar portal empleado ve recibo | Login empleado 1 → "Mis Recibos" → Recibo ENE 2025 visible | Screenshot portal empleado | |
| **1.12** | Descargar ZIP masivo (Admin) | ZIP con 5 PDFs, nombres correctos, < 10MB | ZIP descargado + verificación | |
| **1.13** | Cambiar período a "Pagado" | Estado = "Pagado", solo lectura, no más acciones | Estado = Pagado | |
| **1.14** | Verificar auditoría completa | Filtro: usuario admin, acción GENERATE, entidad receipt, 5 registros | Export auditoría CSV | |

### Criterios de Pase Scenario 1
- [ ] Todos los pasos **P** (Pass)
- [ ] Tiempo total flujo < 30 min (excluyendo waits de job)
- [ ] 0 errores en logs backend durante flujo
- [ ] PDFs válidos (Adobe Reader, hash verificable)

---

## Scenario 2: Carga Masiva RRHH XLSX 50 Empleados

### Precondiciones
- [ ] Período "Febrero 2025 UAT" creado y en estado "Validando"
- [ ] 50 empleados ya existen en maestro (creados en Scenario 1 + 45 más via script)
- [ ] Archivo `plantilla_variables_nomina_50.xlsx` preparado

### Datos de Prueba - Archivo XLSX 50 Filas

**Estructura**: 50 filas, columnas: `rut,periodo_id,horas_ordinarias,horas_extra_50,horas_extra_100,bono_produccion,bono_colacion,bono_movilizacion,descuento_salud,descuento_afp,descuento_seguro_cesantia,otros_descuentos,observaciones`

**Casos de prueba embebidos**:
- Filas 1-40: Datos válidos normales
- Fila 41: Horas extra 50 = 100 (advertencia: > 80 límite legal)
- Fila 42: Sueldo base distinto al maestro (advertencia)
- Fila 43: RUT inexistente (ERROR)
- Fila 44: Horas ordinarias = 0 (advertencia)
- Fila 45: Descuentos > 50% bruto (ERROR)
- Fila 46: Duplicado RUT fila 10 (ERROR)
- Fila 47: periodo_id incorrecto (ERROR)
- Filas 48-50: Datos válidos

### Pasos de Prueba

| Paso | Acción | Resultado Esperado | Evidencia | P/F |
|------|--------|-------------------|-----------|-----|
| **2.1** | Login RRHH → Período Feb 2025 → Cargar datos | Pantalla carga accesible | Screenshot | |
| **2.2** | Subir XLSX 50 filas → Validar | Procesa en < 30s, muestra resultados 3 pestañas | Screenshot validación | |
| **2.3** | Verificar pestaña ✅ Válidas: 42 filas | 42 filas (40 normales + 2 advertencias aceptadas) | Conteo | |
| **2.4** | Verificar pestaña ⚠️ Advertencias: 3 filas | Filas 41, 42, 44 con códigos WARNING | Detalle advertencias | |
| **2.5** | Verificar pestaña ❌ Errores: 5 filas | Filas 43, 45, 46, 47 + 1 más | Detalle errores | |
| **2.6** | Descargar reporte errores (XLSX) | Archivo con columna "error_code" y "error_message" | Archivo descargado | |
| **2.7** | Corregir errores en Excel (filas 43,45,46,47) | - Fila 43: RUT válido<br>- Fila 45: Ajustar descuentos<br>- Fila 46: Eliminar duplicado<br>- Fila 47: Corregir periodo_id | Excel corregido | |
| **2.8** | Recargar archivo corregido → Validar | 0 errores, 45 válidas, 3 advertencias | Validación limpia | |
| **2.9** | Confirmar carga | "45 registros importados correctamente" | Confirmación | |
| **2.10** | Verificar resumen período actualizado | 45 empleados con datos, totales recalculados | Resumen período | |
| **2.11** | Cerrar período y generar recibos | 45 recibos generados exitosamente | Lista recibos | |
| **2.12** | Verificar muestreo 5 recibos aleatorios | Datos correctos, cálculos cuadran con Excel | 5 PDFs verificados | |

### Criterios de Pase Scenario 2
- [ ] Validación inicial detecta **exactamente** los 5 errores embebidos
- [ ] Reporte errores XLSX usable para corrección en lote
- [ ] Recarga tras corrección: 0 errores
- [ ] Generación 45 recibos: 100% éxito
- [ ] Tiempo validación + corrección + recarga < 15 min

---

## Scenario 3: Portal Empleado - Login → 2FA → Descarga PDF

### Precondiciones
- [ ] 3 empleados de prueba con credenciales conocidas
- [ ] Período "Enero 2025 UAT" en estado "Pagado" con recibos generados
- [ ] Apps autenticadoras instaladas en dispositivos de prueba

### Empleados de Prueba

| Empleado | Email | Contraseña | 2FA Configurado |
|----------|-------|------------|-----------------|
| Emp 1 | ana.test@clebc.cl | TestPass123! | Sí (Authy) |
| Emp 2 | diana.test@clebc.cl | TestPass123! | Sí (Google Auth) |
| Emp 3 | fernanda.test@clebc.cl | TestPass123! | **No** (probar flujo primera vez) |

### Pasos de Prueba

| Paso | Acción | Resultado Esperado | Evidencia | P/F |
|------|--------|-------------------|-----------|-----|
| **3.1** | Emp 1: Login email + pass | Redirige a pantalla 2FA | Screenshot 2FA screen | |
| **3.2** | Emp 1: Ingresar código Authy correcto | Acceso concedido → Dashboard empleado | Dashboard carga | |
| **3.3** | Emp 1: Navegar "Mis Recibos" | Lista muestra recibo ENE 2025 | Lista recibos | |
| **3.4** | Emp 1: Click "Ver" recibo ENE 2025 | Vista detalle HTML correcta, datos completos | Screenshot detalle | |
| **3.5** | Emp 1: Click "Descargar PDF" | PDF descarga: `recibo_ana_test_ENE_2025.pdf` | Archivo en Downloads | |
| **3.6** | Emp 1: Abrir PDF en Adobe/Chrome | PDF renderiza correcto, todos los campos, hash visible | PDF abierto | |
| **3.7** | Emp 1: Click "Imprimir" | Diálogo impresión nativo, preview correcto | Screenshot print dialog | |
| **3.8** | Emp 2: Login + Google Authenticator | Acceso concedido | Dashboard | |
| **3.9** | Emp 2: Descargar + Imprimir | Funciona igual Emp 1 | PDF + Print | |
| **3.10** | Emp 3: Primera vez - Login | Redirige a **Configurar 2FA obligatorio** | Pantalla setup 2FA | |
| **3.11** | Emp 3: Escanear QR con 1Password | Código generado, ingresar → Verificar | 2FA configurado | |
| **3.12** | Emp 3: **Guardar códigos respaldo** | Descarga PDF códigos, verifica 10 códigos únicos | PDF códigos respaldo | |
| **3.13** | Emp 3: Acceder portal → Ver recibo | Flujo completo funciona post-2FA setup | Recibo visible | |
| **3.14** | Emp 1: Probar código 2FA incorrecto (3x) | 3er intento: bloqueo temporal / captcha | Comportamiento seguridad | |
| **3.15** | Emp 1: "¿Olvidé contraseña?" | Email reset recibido, link funciona, nueva pass + 2FA | Email + nuevo login | |
| **3.16** | Verificar notificaciones email | Email "Nuevo recibo disponible" recibido al generar | Email en inbox | |
| **3.17** | Accesibilidad: Navegación solo teclado | Tab/Enter funciona en todo flujo | Video/GIF | |
| **3.18** | Accesibilidad: Screen reader (NVDA/VoiceOver) | Labels, ARIA, orden lógico correctos | Test con lector | |
| **3.19** | Contraste: Modo alto contraste OS | UI legible, bordes visibles, foco claro | Screenshot modo alto contraste | |
| **3.20** | Responsive: Móvil (375px), Tablet (768px), Desktop | Layout adaptado, botones táctiles > 44px | Screenshots 3 breakpoints | |

### Criterios de Pase Scenario 3
- [ ] 3/3 empleados login exitoso
- [ ] 2FA funciona con 2 apps distintas + setup primera vez
- [ ] PDF descarga e imprime correctamente en los 3 casos
- [ ] **Accesibilidad**: 0 barreras críticas (teclado, screen reader, contraste AA)
- [ ] **Responsive**: Funcional en móvil/tablet/desktop
- [ ] Notificaciones email llegan
- [ ] Recuperación contraseña funciona

---

## Scenario 4: Auditoría - Filtros, Exportación, Trazabilidad

### Precondiciones
- [ ] Scenarios 1-2 ejecutados (generan datos de auditoría)
- [ ] Usuario Admin con acceso Auditoría
- [ ] Mínimo 100 eventos de auditoría en BD

### Pasos de Prueba

| Paso | Acción | Resultado Esperado | Evidencia | P/F |
|------|--------|-------------------|-----------|-----|
| **4.1** | Admin → Auditoría → Sin filtros | Lista eventos paginada (50/pág), más recientes primero | Screenshot lista | |
| **4.2** | Filtrar: Fecha rango "Última semana" | Solo eventos últimos 7 días | Conteo vs esperado | |
| **4.3** | Filtrar: Usuario "admin@clebc.cl" | Solo acciones del admin | Conteo | |
| **4.4** | Filtrar: Acción "CREATE" + Entidad "Employee" | Solo creación de empleados (5 del Scenario 1) | 5 registros | |
| **4.5** | Filtrar: Acción "GENERATE" + Entidad "Receipt" | Solo generación recibos (50 del Sc 1+2) | 50 registros | |
| **4.6** | Filtrar: Severidad "ERROR" | Solo eventos fallidos (cargas con error Sc 2) | Registros errores | |
| **4.7** | Combinar: Usuario RRHH + Acción UPLOAD + Último mes | Cargas de RRHH en período | Registros específicos | |
| **4.8** | Click en evento → Ver detalle | Modal con: antes/después, IP, user-agent, timestamp | Screenshot detalle | |
| **4.9** | Exportar CSV (filtro actual) | CSV descarga, columnas correctas, encoding UTF-8 | Archivo CSV | |
| **4.10** | Exportar PDF (filtro actual) | PDF con tabla, header/footer, hash SHA-256, firmado | Archivo PDF | |
| **4.11** | Exportar XLSX (filtro actual) | XLSX con filtros aplicados, múltiples hojas si > 10k filas | Archivo XLSX | |
| **4.12** | Verificar hash PDF exportado | `sha256sum archivo.pdf` coincide con hash en PDF | Verificación hash | |
| **4.13** | Verificar inmutabilidad: Intento DELETE vía API | 403 Forbidden / 405 Method Not Allowed | Intento fallido | |
| **4.14** | Verificar retención: Eventos > 1 año existen | Datos históricos no purgados (si aplica) | Conteo histórico | |
| **4.15** | Performance: Exportar 10k registros | < 10 segundos, archivo < 50MB | Tiempo + tamaño | |

### Criterios de Pase Scenario 4
- [ ] Todos los filtros funcionan individual y combinados
- [ ] 3 formatos exportación generan archivos válidos
- [ ] PDF incluye hash SHA-256 verificable
- [ ] Auditoría es inmutable (no borrable vía API)
- [ ] Export 10k registros < 10s

---

## Scenario 5: Backup → Restore → Verificación Integridad

### Precondiciones
- [ ] Sistema en producción/staging con datos de Scenarios 1-4
- [ ] Acceso SSH al servidor
- [ ] Espacio disco suficiente para restore test

### Pasos de Prueba

| Paso | Acción | Resultado Esperado | Evidencia | P/F |
|------|--------|-------------------|-----------|-----|
| **5.1** | Verificar backup automático 02:00 | Log contenedor `backup`: "Backup completado exitosamente" | Logs backup | |
| **5.2** | Listar backups en `/backups` | Mínimo 1 backup `.sql.gz` último día | `ls -lh /backups/` | |
| **5.3** | Verificar integridad backup actual | `zcat backup_latest.sql.gz | head -5` → "SQLite format 3" | Comando + output | |
| **5.4** | Ejecutar backup manual: `./scripts/backup-cron.sh` | Nuevo backup creado, comprimido, verificado | Log script | |
| **5.5** | **Restore test**: Crear BD temporal | `sqlite3 /tmp/restore_test.db < backup.sql` | BD creada | |
| **5.6** | Verificar integridad BD restaurada | `PRAGMA integrity_check;` → "ok" | Comando + output | |
| **5.7** | Verificar conteos críticos restaurados | employees=50, periods=2, receipts=50, uploads=2 | Queries + resultados | |
| **5.8** | Verificar verification_hash en receipts | `SELECT count(*) FROM receipts WHERE verification_hash IS NOT NULL;` = 50 | Query + count | |
| **5.9** | Verificar auditoría restaurada | `SELECT count(*) FROM audit_logs;` > 100 | Query + count | |
| **5.10** | Test point-in-time (simulado) | Restaurar backup anterior, verificar datos de ese momento | Comparación | |
| **5.11** | Limpiar BD temporal | `rm /tmp/restore_test.db` | Comando | |
| **5.12** | Verificar cron renovación certbot | `cat /etc/cron.d/certbot-renew` existe y correcto | Contenido cron | |
| **5.13** | Verificar alerta backup fallido (simular) | Detener contenedor backup → Alerta Slack/PagerDuty | Alerta recibida | |
| **5.14** | Restaurar contenedor backup | `docker compose up -d backup` → Healthy | Estado contenedor | |

### Criterios de Pase Scenario 5
- [ ] Backup automático diario funciona
- [ ] Backup manual genera archivo válido
- [ ] Restore test: integridad OK, conteos coinciden
- [ ] verification_hash preservado en restore
- [ ] Alerting backup fallido funciona
- [ ] RTO < 15 min (restore + verificación)
- [ ] RPO < 24h (backup diario)

---

## Criterios de Aceptación

### Resumen por Severidad

| Severidad | Definición | Límite Aceptación |
|-----------|------------|-------------------|
| **CRITICAL** | Bloquea funcionalidad core, sin workaround, pérdida datos, seguridad | **0** |
| **HIGH** | Funcionalidad importante degradada, workaround existe pero costoso | **≤ 3** |
| **MEDIUM** | Funcionalidad menor, workaround simple, UI/UX mejorable | **≤ 10** |
| **LOW** | Cosmético, typo, mejora futura | Sin límite (backlog) |

### Métricas No Funcionales

| Métrica | Objetivo | Medición |
|---------|----------|----------|
| **Usabilidad promedio** | ≥ 4.0 / 5.0 | Feedback form stakeholders |
| **Rendimiento promedio** | ≥ 4.0 / 5.0 | Feedback form stakeholders |
| **Accesibilidad** | WCAG 2.1 AA | 0 barreras críticas |
| **Tiempo respuesta P95** | < 2s | Grafana / k6 (separado) |
| **Disponibilidad** | 99.9% | Uptime monitoring |
| **RTO (Restore)** | < 15 min | Scenario 5 |
| **RPO (Backup)** | < 24h | Scenario 5 |

### Decisión Go/No-Go

```
GO (Aprobar para Producción) SI:
✅ 0 defectos CRITICAL
✅ ≤ 3 defectos HIGH (con plan corrección < 1 semana)
✅ Usabilidad ≥ 4.0
✅ Rendimiento ≥ 4.0
✅ Accesibilidad: 0 críticas
✅ Scenarios 1-5: 100% pasos Pass

NO-GO (Requerir correcciones) SI:
❌ Cualquier defecto CRITICAL
❌ > 3 defectos HIGH
❌ Usabilidad < 4.0
❌ Rendimiento < 4.0
❌ Barreras accesibilidad críticas
❌ Algún escenario < 90% pasos Pass
```

---

## Plantilla de Reporte de Defectos

### Formato Estándar (GitHub Issue / Jira)

```markdown
# UAT-DEFECT-XXX: [Título breve descriptivo]

## Información General
- **Scenario**: [1-5] / [Paso X.Y]
- **Severidad**: CRITICAL / HIGH / MEDIUM / LOW
- **Reportado por**: [Nombre, Rol]
- **Fecha**: YYYY-MM-DD
- **Ambiente**: Staging / Pre-prod
- **Build/Versión**: v1.2.3-abc123

## Descripción
**Qué pasó**: [Descripción clara del problema]
**Qué se esperaba**: [Comportamiento correcto]
**Impacto usuario**: [Quién afecta y cómo]

## Pasos para Reproducir
1. [Paso 1]
2. [Paso 2]
3. [Paso 3]
...
**Resultado actual**: [Error observado]
**Resultado esperado**: [Comportamiento correcto]

## Evidencia
- **Screenshots**: [Adjuntar]
- **Logs backend**: [Adjuntar relevantes]
- **Video/GIF**: [Si aplica]
- **Datos prueba**: [RUTs, IDs, archivos usados]

## Entorno
- **Navegador**: Chrome 120 / Firefox 121 / Safari 17
- **OS**: Windows 11 / macOS 14 / Ubuntu 22.04
- **Dispositivo**: Desktop / Tablet / Móvil
- **Red**: Oficina / VPN / Móvil 4G

## Workaround (si existe)
[Describir workaround temporal]

## Sugerencia Fix
[Si el tester tiene idea técnica]

## Estado
- [ ] NEW → [ ] IN PROGRESS → [ ] FIXED → [ ] VERIFIED → [ ] CLOSED
- **Asignado a**: [Dev]
- **Fix version**: v1.2.4
- **Verificado por**: [Tester]
- **Fecha verificación**: YYYY-MM-DD
```

---

## Checklist Final UAT (Firma)

| Rol | Nombre | Firma | Fecha | Go/No-Go |
|-----|--------|-------|-------|----------|
| **Test Lead (QA)** | | | | ☐ GO ☐ NO-GO |
| **Admin CLEBC** | | | | ☐ GO ☐ NO-GO |
| **Jefe RRHH** | | | | ☐ GO ☐ NO-GO |
| **Representante Empleados** | | | | ☐ GO ☐ NO-GO |
| **DevOps / Ops** | | | | ☐ GO ☐ NO-GO |
| **Tech Lead** | | | | ☐ GO ☐ NO-GO |

**Decisión Final**: ☐ **APROBADO PARA PRODUCCIÓN**  ☐ **REQUIERE CORRECCIONES**

**Observaciones finales**:
______________________________________________________________________________
______________________________________________________________________________
______________________________________________________________________________

---

*Versión 1.0 - Actualizado: 2025-01-15*
*Basado en IEEE 829 / ISO 29119 adaptado para CLEBC*