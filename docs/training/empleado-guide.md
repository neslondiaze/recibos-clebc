# Guía del Empleado - Portal de Recibos CLEBC

## Índice
1. [Bienvenida](#bienvenida)
2. [Primer Acceso y Configuración](#primer-acceso-y-configuración)
3. [Autenticación de Dos Factores (2FA)](#autenticación-de-dos-factores-2fa)
4. [Navegación del Portal](#navegación-del-portal)
5. [Mis Recibos de Sueldo](#mis-recibos-de-sueldo)
6. [Descarga e Impresión](#descarga-e-impresión)
7. [Notificaciones y Alertas](#notificaciones-y-alertas)
8. [Perfil y Configuración](#perfil-y-configuración)
9. [Solución de Problemas](#solución-de-problemas)
10. [Preguntas Frecuentes](#preguntas-frecuentes)

---

## Bienvenida

¡Bienvenido al **Portal de Recibos CLEBC**!

Este portal te permite:
- 📄 **Ver y descargar** tus recibos de sueldo históricos
- 🖨️ **Imprimir** recibos para trámites bancarios, arriendos, etc.
- 🔔 **Recibir notificaciones** cuando hay nuevos recibos
- 🔐 **Mantener tu cuenta segura** con autenticación de dos factores

**URL del portal**: `https://recibos.clebc.cl`

**Disponibilidad**: 24/7, desde cualquier dispositivo con internet.

---

## Primer Acceso y Configuración

### 1. Credenciales Iniciales

Recibirás un email de `noreply@recibos.clebc.cl` con:
- **Usuario**: Tu email corporativo
- **Contraseña temporal**: Válida por 24 horas
- **Enlace directo**: Al portal para primer login

> ⚠️ **Importante**: Revisa bandeja de Spam/Promociones si no ves el email.

### 2. Primer Login

1. Abre `https://recibos.clebc.cl`
2. Ingresa tu email y contraseña temporal
3. **Cambio obligatorio de contraseña**:
   - Mínimo 12 caracteres
   - Al menos: 1 mayúscula, 1 minúscula, 1 número, 1 símbolo
   - No usar: nombre, RUT, fecha nacimiento, "123456", "password"
4. **Configuración 2FA obligatoria** (ver siguiente sección)

### 3. Si No Recibes el Email

1. Verifica con tu jefe directo / RRHH que estés activo en el sistema
2. Contacta a **Soporte TI**: `soporte@clebc.cl` o Slack `#clebc-soporte`
3. Ellos pueden reenviar credenciales

---

## Autenticación de Dos Factores (2FA)

### ¿Por qué 2FA?

Protege tu información sensible (recibos, datos personales) aunque alguien robe tu contraseña.

### Configuración Inicial (Obligatoria)

Tras cambiar contraseña, verás:

```
┌─────────────────────────────────────┐
│  CONFIGURAR AUTENTICACIÓN 2FA       │
├─────────────────────────────────────┤
│  1. Descarga una app autenticadora: │
│     • Google Authenticator (iOS/Android)   │
│     • Authy (iOS/Android/Desktop)         │
│     • 1Password / Bitwarden               │
│                                         │
│  2. Escanea el código QR               │
│     ████████████████████████████████   │
│                                         │
│  3. Ingresa el código de 6 dígitos     │
│     [________]  [Verificar]            │
│                                         │
│  4. GUARDA TUS CÓDIGOS DE RESPALDO     │
└─────────────────────────────────────┘
```

### Apps Recomendadas

| App | Plataformas | Sincronización | Backup |
|-----|-------------|----------------|--------|
| **Google Authenticator** | iOS, Android | ❌ | ❌ |
| **Authy** | iOS, Android, Desktop, Chrome | ✅ Cloud | ✅ |
| **1Password** | iOS, Android, Desktop, Browser | ✅ Vault | ✅ |
| **Bitwarden** | iOS, Android, Desktop, Browser | ✅ Vault | ✅ |
| **Microsoft Authenticator** | iOS, Android | ✅ Cloud | ✅ |

> 💡 **Recomendación**: Usa **Authy** o **1Password/Bitwarden** si usas múltiples dispositivos. Permiten backup y sincronización.

### Códigos de Respaldo (¡MUY IMPORTANTE!)

Al configurar 2FA, recibes **10 códigos de un solo uso**:

```
CÓDIGOS DE RESPALDO - GUARDA EN LUGAR SEGURO
═══════════════════════════════════════════
1.  A1B2-C3D4    6.  F5G6-H7I8
2.  E9F0-G1H2    7.  J3K4-L5M6
3.  N7O8-P9Q0    8.  R1S2-T3U4
4.  V5W6-X7Y8    9.  Z9A0-B1C2
5.  D3E4-F5G6    10. H7I8-J9K0
═══════════════════════════════════════════
```

**¿Para qué sirven?**
- Si pierdes el celular / app
- Si cambias de teléfono
- Si la app falla

**Dónde guardarlos**:
- ✅ Gestor de contraseñas (1Password, Bitwarden)
- ✅ Impresos en lugar seguro (caja fuerte, carpeta documentos importantes)
- ✅ PDF encriptado en disco externo
- ❌ Captura de pantalla en el celular
- ❌ Email o chat
- ❌ Post-it en el monitor

### Login Diario con 2FA

```
1. Email + Contraseña → [Iniciar sesión]
2. App Authenticator → Código 6 dígitos (cambia cada 30 seg)
3. Ingresar código → [Verificar]
4. ✅ Acceso concedido
```

### Qué Hacer Si...

| Situación | Solución |
|-----------|----------|
| **Código no funciona** | Verificar hora del celular (sincronizar automática). Probar código anterior/siguiente. |
| **Perdí el celular** | Usar código de respaldo → Reconfigurar 2FA en nuevo dispositivo |
| **App desinstalada** | Reinstalar → Usar código de respaldo → Volver a escanear QR |
| **Sin códigos respaldo** | Contactar RRHH / Admin → Restablecer 2FA (genera nuevos códigos) |

---

## Navegación del Portal

### Dashboard (Pantalla Principal)

Al entrar ves:

```
┌────────────────────────────────────────────────────────┐
│  👤 Juan Pérez González          [Cerrar sesión]       │
├────────────────────────────────────────────────────────┤
│  📊 RESUMEN                                              │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐       │
│  │ Próximo     │ │ Recibos     │ │ Último      │       │
│  │ Pago:       │ │ Disponibles:│ │ Recibo:     │       │
│  │ 30 ENE 2025 │ │ 24          │ │ DIC 2024    │       │
│  └─────────────┘ └─────────────┘ └─────────────┘       │
├────────────────────────────────────────────────────────┤
│  🔔 NOTIFICACIONES                                       │
│  • Nuevo recibo Diciembre 2024 disponible ✓            │
│  • Recordatorio: Configurar 2FA (completado)           │
├────────────────────────────────────────────────────────┤
│  ⚡ ACCESOS RÁPIDOS                                      │
│  [📄 Ver Recibos]  [🖨️ Imprimir Último]  [⚙️ Config]   │
└────────────────────────────────────────────────────────┘
```

### Menú Principal (Barra Lateral / Hamburger en móvil)

| Ícono | Sección | Qué Encuentras |
|-------|---------|----------------|
| 🏠 | **Inicio** | Dashboard, resumen, accesos rápidos |
| 📄 | **Mis Recibos** | Lista completa, filtros, búsqueda |
| 🔔 | **Notificaciones** | Historial alertas, configuración |
| ⚙️ | **Mi Perfil** | Datos personales, 2FA, contraseña, códigos respaldo |
| ❓ | **Ayuda** | Guías, contacto soporte, FAQ |

---

## Mis Recibos de Sueldo

### Lista de Recibos

**Ir a**: Menú → **Mis Recibos**

**Vista tabla**:

| Período | Bruto | Descuentos | Líquido | Estado | Acciones |
|---------|-------|------------|---------|--------|----------|
| ENE 2025 | $1.250.000 | $245.000 | $1.005.000 | ✅ Disponible | [Ver] [⬇️] [🖨️] |
| DIC 2024 | $1.200.000 | $238.000 | $962.000 | ✅ Disponible | [Ver] [⬇️] [🖨️] |
| NOV 2024 | $1.200.000 | $238.000 | $962.000 | ✅ Disponible | [Ver] [⬇️] [🖨️] |

**Filtros disponibles**:
- **Año**: 2024, 2023, 2022... (histórico 7 años)
- **Mes**: Enero - Diciembre
- **Estado**: Disponible / Pendiente / Error
- **Buscar**: Por texto (ej. "Diciembre")

### Ver Detalle de Recibo

Click en **[Ver]** o en la fila → Se abre vista detalle:

```
┌────────────────────────────────────────────────────────┐
│  RECIBO DE SUELDO - ENERO 2025                    [✕] │
├────────────────────────────────────────────────────────┤
│  EMPLEADOR: CLEBC                    RUT: XX.XXX.XXX-X│
│  TRABAJADOR: Juan Pérez González       RUT: 12.345.678-9│
│  CARGO: Analista Senior                ÁREA: Tecnología│
│  CUENTA: Banco Estado - Vista - 12345678901            │
├────────────────────────────────────────────────────────┤
│  HABERES                    │  DESCUENTOS              │
│  ────────────────────────   │  ─────────────────────   │
│  Sueldo Base           $1.200.000  │  Salud (7%)     $84.000 │
│  Horas Extra 50%       $  25.000  │  AFP (10%)     $120.000 │
│  Horas Extra 100%      $  15.000  │  Seg. Cesantía  $  6.000 │
│  Bono Producción       $  50.000  │  Préstamo       $ 35.000 │
│  Colación              $  42.000  │                     │
│  Movilización          $  35.000  │                     │
│  ────────────────────────         │  ────────────────   │
│  TOTAL HABERES      $1.367.000    │  TOTAL DESC.    $245.000 │
├────────────────────────────────────────────────────────┤
│  LIQUIDO A PAGAR:                    $1.122.000        │
│  (Un millón ciento veintidós mil pesos)                │
├────────────────────────────────────────────────────────┤
│  [🖨️ Imprimir]    [⬇️ Descargar PDF]    [📋 Copiar]     │
└────────────────────────────────────────────────────────┘
```

### Entender Tu Recibo

| Concepto | Qué Es |
|----------|--------|
| **Sueldo Base** | Tu remuneración fija mensual |
| **Horas Extra 50%** | Horas sobre 45h/sem (sábados), pagan 1.5x |
| **Horas Extra 100%** | Domingos/festivos, pagan 2x |
| **Bonos** | Producción, colación, movilización (algunos no imponibles) |
| **Salud (7%)** | FONASA o ISAPRE - 7% de imponible |
| **AFP (10%+)** | Cotización previsional + comisión AFP |
| **Seg. Cesantía (0.6%)** | Fondo de cesantía (solo contrato indefinido) |
| **Líquido** | Lo que se deposita en tu cuenta |

---

## Descarga e Impresión

### Descargar PDF

1. En lista o detalle: Click **[⬇️ Descargar PDF]**
2. Se descarga: `recibo_juan_perez_ENE_2025.pdf`
3. **Guardar en**: Carpeta personal / Google Drive / OneDrive

> 💡 **Tip**: Renombra a `Recibo_Sueldo_ENE_2025_CLEBC.pdf` para ordenar mejor.

### Imprimir

**Opción A: Desde Portal (Recomendada)**
1. Click **[🖨️ Imprimir]** en detalle
2. Diálogo impresión del navegador
3. Configurar: **A4, Retrato, Márgenes normales**
4. **Imprimir** → Seleccionar impresora

**Opción B: Desde PDF Descargado**
1. Abrir PDF en Adobe Reader / Chrome / Edge
2. `Ctrl/Cmd + P` → Imprimir

**Calidad recomendada**:
- **Trámites bancarios/arriendos**: Calidad alta, color
- **Archivo personal**: Calidad estándar, B/N

### Impresión Masiva (Varios Meses)

1. **Mis Recibos** → Seleccionar múltiples (checkbox)
2. **Acciones → Imprimir seleccionados**
3. Se abre pestaña con todos los recibos → `Ctrl/Cmd + P`

> ⚠️ Límite: Máx 12 recibos a la vez (rendimiento navegador)

---

## Notificaciones y Alertas

### Tipos de Notificaciones

| Tipo | Cuándo | Canal |
|------|--------|-------|
| **Nuevo recibo** | Período generado | Email + Portal |
| **Recordatorio 2FA** | Si no configurado | Portal |
| **Contraseña por expirar** | 7 días antes | Email |
| **Cambio datos personales** | Admin actualiza | Portal |
| **Mantenimiento programado** | Ventana planificada | Email + Portal |

### Configurar Preferencias

**Perfil → Notificaciones**:

```
☑ Email: Nuevo recibo disponible
☑ Email: Recordatorio contraseña
☑ Portal: Todas las alertas
☐ Push: (Próximamente - App móvil)
☐ SMS: Solo emergencias
```

### Ver Historial

**Menú → Notificaciones** → Lista completa con:
- Fecha/hora
- Tipo
- Leída/No leída
- Acción (link directo al recibo)

---

## Perfil y Configuración

### Acceso: Menú → **Mi Perfil** (⚙️)

### Secciones

#### 1. Datos Personales (Solo Lectura)
- Nombre, RUT, Email, Cargo, Área
- Fecha ingreso, Cuenta bancaria
- **¿Error?** Contactar RRHH

#### 2. Seguridad
| Opción | Descripción |
|--------|-------------|
| **Cambiar contraseña** | Actual, Nueva, Confirmar |
| **Ver estado 2FA** | Configurado / No configurado |
| **Reconfigurar 2FA** | Genera nuevo QR + nuevos códigos respaldo |
| **Ver códigos respaldo** | Muestra códigos no usados (ingresa contraseña) |
| **Descargar códigos respaldo** | PDF encriptado |
| **Sesiones activas** | Ver dispositivos logueados, cerrar otros |

#### 3. Preferencias
- Idioma: Español (por defecto)
- Zona horaria: America/Santiago
- Formato fecha: DD/MM/YYYY
- Notificaciones (ver sección anterior)

---

## Solución de Problemas

### No Puedo Iniciar Sesión

| Problema | Solución |
|----------|----------|
| "Credenciales inválidas" | 1. Verificar email exacto (corporativo)<br>2. Verificar mayúsculas/minúsculas<br>3. ¿Contraseña temporal expirada? (24h)<br>4. Click "¿Olvidé contraseña?" → Email reset |
| "Código 2FA incorrecto" | 1. Sincronizar hora celular (Ajustes → Fecha/hora → Automático)<br>2. Probar código anterior/siguiente (30 seg ventana)<br>3. Usar código de respaldo<br>4. Si nada funciona: Contactar RRHH para reset 2FA |
| "Cuenta bloqueada" | 5 intentos fallidos → Bloqueo 30 min. Esperar o contactar RRHH para desbloqueo inmediato. |

### No Veo Mis Recibos

| Situación | Qué Verificar |
|-----------|---------------|
| Período actual no aparece | ¿Ya se generó? Preguntar a RRHH fecha generación |
| Faltan meses antiguos | Filtro año: ¿Está en año correcto? (selector arriba derecha) |
| Cero recibos | ¿Estás activo? Verificar con RRHH tu estado |
| Recibo en "Pendiente" | Generación en proceso. Esperar 10-15 min. |

### PDF No Abre / Se Ve Mal

| Problema | Solución |
|----------|----------|
| "Archivo dañado" | Re-descargar. Si persiste: RRHH re-genera recibo |
| Se ve en blanco | Abrir con **Adobe Reader** o **Chrome/Edge** (no visor Windows) |
| Falta texto/fuentes | Actualizar lector PDF. Descargar versión oficial Adobe. |
| Impresión sale cortada | Configurar impresión: **Ajustar a página** / **A4** / **Márgenes normales** |

### Email No Llega

1. Revisar **Spam / Promociones / Junk**
2. Buscar: `noreply@recibos.clebc.cl` o `CLEBC`
3. Agregar a contactos/remitentes seguros
4. Si correo corporativo: Consultar a TI (políticas de firewall)

### Olvidé Contraseña / 2FA

**Autoservicio (si tienes acceso a email)**:
1. Login → **¿Olvidé contraseña?**
2. Ingresar email → Recibir link reset (válido 1 hora)
3. Nueva contraseña + 2FA (si reseteado)

**Requiere RRHH/Admin (si no tienes email o 2FA perdido)**:
1. Contactar a tu jefe / RRHH
2. Ellos solicitan a Admin: "Restablecer credenciales empleado X"
3. Recibes email con contraseña temporal + instrucciones 2FA

---

## Preguntas Frecuentes

### Acceso y Seguridad

**P: ¿Puedo entrar desde mi celular?**
R: Sí, portal es **responsive** (funciona en móvil/tablet). Navegador Chrome/Safari/Edge actualizado.

**P: ¿Puedo guardar la contraseña en el navegador?**
R: Sí, pero **recomendado usar gestor de contraseñas** (1Password, Bitwarden, Apple/Google Passwords). No usar "recordar" en navegadores compartidos.

**P: ¿Qué pasa si me roban el celular con la app 2FA?**
R: 1. Usar código de respaldo para entrar<br>2. En portal: **Perfil → Reconfigurar 2FA** (genera nuevo QR + nuevos códigos)<br>3. Configurar en nuevo celular<br>4. Los códigos de respaldo antiguos **se invalidan automáticamente**

**P: ¿Caducan los códigos de respaldo?**
R: No, son de un solo uso y no caducan. Pero al **reconfigurar 2FA**, los antiguos se invalidan y generas 10 nuevos.

### Recibos

**P: ¿Hasta cuándo están disponibles los recibos?**
R: **7 años** (requisito legal). Histórico completo desde tu ingreso.

**P: ¿El PDF tiene validez legal?**
R: Sí. Incluye: **Hash SHA-256**, **Timestamp**, **Datos empleador**, **Firma digital del sistema**. Válido para bancos, notarías, trámites gubernamentales.

**P: ¿Puedo compartir mi recibo por WhatsApp/Email?**
R: **Sí, pero con precaución**. El PDF contiene datos sensibles (RUT, sueldo, cuenta bancaria). Preferible: descargar → adjuntar en email seguro / app bancaria. No subir a cloud público.

**P: Mi líquido no cuadra con lo depositado**
R: 1. Verificar fecha valor (puede ser día hábil anterior/posterior)<br>2. Verificar descuentos: préstamos, embargos, aportes voluntarios AFP<br>3. Comparar recibo PDF vs cartola banco<br>4. Si diferencia > $1.000: Contactar RRHH

**P: ¿Qué son los haberes "No Imponibles"?**
R: Colación, Movilización, Bonos de producción (hasta topes legales). **No pagan** AFP/Salud/Seguro Cesantía. Aparecen en recibo pero no en base imponible.

### Trámites Comunes

**P: Necesito recibos para crédito hipotecario (últimos 12 meses)**
R: **Mis Recibos** → Filtro año actual + anterior → Seleccionar 12 → **Acciones → Exportar ZIP** → Entregar al banco.

**P: Necesito certificado de renta para arriendo**
R: El **recibo de sueldo** sirve como certificado. Últimos 3-6 meses usualmente. Imprimir o PDF.

**P: Mi empleador anterior (CLEBC) me pide recibos antiguos**
R: Si ya no tienes acceso: Contactar a **RRHH CLEBC** → Ellos generan y entregan (obligación legal 7 años).

---

## Contacto Soporte

| Canal | Cuándo Usar | Tiempo Respuesta |
|-------|-------------|------------------|
| **Jefe Directo / RRHH** | Datos incorrectos, estado empleo, certificados | Horario laboral |
| **Soporte TI** (`soporte@clebc.cl`) | Problemas técnicos login, PDF, portal | < 4h hábiles |
| **Slack `#clebc-soporte`** | Consultas rápidas, seguimiento tickets | < 2h hábiles |
| **Admin Portal** (vía RRHH) | Reset contraseña/2FA, cuenta bloqueada | < 1h hábiles |

### Información para Reportar Problema

Cuando contactes soporte, incluye:
1. **Tu nombre y RUT**
2. **Qué intentabas hacer** (ej. "Descargar recibo Enero 2025")
3. **Qué pasó** (ej. "PDF se descarga pero está en blanco")
4. **Navegador y SO** (ej. "Chrome 120 en Windows 11")
5. **Captura de pantalla** (si hay error visible)

---

## Resumen Rápido (Cheat Sheet)

```
🔑 LOGIN:     https://recibos.clebc.cl
              Email corporativo + Contraseña + 2FA (app)

📄 RECIBOS:   Menú → "Mis Recibos" → Filtrar año/mes
              [Ver] = Detalle HTML
              [⬇️]  = Descargar PDF
              [🖨️] = Imprimir directo

🔐 2FA:       App: Authy / Google Auth / 1Password
              Códigos respaldo: GUARDAR EN LUGAR SEGURO
              ¿Problemas? → RRHH pide reset a Admin

⚙️ PERFIL:    Menú → ⚙️ Mi Perfil
              Cambiar contraseña, ver 2FA, sesiones, notificaciones

🆘 AYUDA:     Menú → ❓ Ayuda
              RRHH para datos / TI para técnico
```

---

*Versión 1.0 - Actualizado: 2025-01-15*
*Próxima revisión: 2025-04-15*

**¿Primera vez?** → Lee secciones **Primer Acceso** y **2FA** completas antes de empezar.