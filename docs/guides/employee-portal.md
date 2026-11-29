# Portal del Empleado

Guía completa del portal de autoservicio para empleados.

## Acceso al Portal

```
URL: https://recibos.clebc.cl/portal
     http://localhost:3000/portal (desarrollo)
```

### Primer acceso

1. Recibir email de bienvenida con credenciales temporales
2. Acceder al portal y cambiar contraseña obligatoriamente
3. Configurar **2FA (Autenticación de dos factores)**
4. Descargar y guardar **códigos de respaldo**

---

## Dashboard Principal

Vista general con:
- **Recibo más reciente** con acceso rápido
- **Próximos pagos** programados
- **Estado de 2FA** y seguridad
- **Notificaciones** importantes

```mermaid
graph LR
    A[Dashboard] --> B[Último Recibo]
    A --> C[Próximo Pago]
    A --> D[Seguridad 2FA]
    A --> E[Notificaciones]
    B --> F[Ver/Descargar PDF]
    C --> G[Calendario]
    D --> H[Configurar 2FA]
```

---

## Mis Recibos

### Lista de recibos

- **Filtros**: Año, mes, estado (pagado/pendiente/rechazado)
- **Búsqueda**: Por período o monto
- **Ordenación**: Fecha emisión, monto, estado
- **Paginación**: 10/25/50 por página

### Detalle de recibo

Información completa:

| Sección | Campos |
|---------|--------|
| **Encabezado** | Empresa, empleado, período, fecha emisión |
| **Haberes** | Básico, bonos, horas extra, comisiones, otros |
| **Descuentos** | AFP, salud, impuestos, préstamos, otros |
| **Totales** | Bruto, descuentos, líquido a pagar |
| **Estado** | Pagado / Pendiente / Rechazado |

### Acciones disponibles

| Acción | Descripción |
|--------|-------------|
| **Ver online** | Vista HTML responsive |
| **Descargar PDF** | Archivo PDF oficial |
| **Compartir** | Generar link temporal (24h) |
| **Imprimir** | Versión optimizada para impresión |

---

## Perfil y Configuración

### Datos Personales

- Nombre completo
- Email (contacto)
- Teléfono
- Dirección
- Contacto de emergencia

### Seguridad

#### Cambiar contraseña
- Contraseña actual + nueva (2x)
- Validación de fortaleza
- Historial: no repetir últimas 5

#### Autenticación 2FA
- **Estado**: Habilitado/Deshabilitado
- **Método**: TOTP (Google Authenticator, Authy, etc.)
- **Códigos de respaldo**: Ver/Descargar/Regenerar
- **Dispositivos confiables**: Gestionar sesiones

#### Sesiones activas
- Ver todos los dispositivos
- Cerrar sesión individual
- **Cerrar todas** (excepto actual)

### Preferencias

- **Idioma**: Español / Inglés
- **Zona horaria**: America/Santiago (default)
- **Notificaciones email**: Recibos, avisos, seguridad
- **Tema**: Claro / Oscuro / Sistema

---

## Notificaciones

### Centro de notificaciones

- **Campana** en header con contador
- **Tipos**: Recibo nuevo, pago procesado, seguridad, sistema
- **Acciones**: Marcar leída, archivar, eliminar
- **Filtros**: No leídas, todas, por tipo

### Configuración de alertas

| Evento | Email | Push | En app |
|--------|-------|------|--------|
| Recibo emitido | ✅ | ❌ | ✅ |
| Pago confirmado | ✅ | ❌ | ✅ |
| 2FA nuevo dispositivo | ✅ | ✅ | ✅ |
| Cambio contraseña | ✅ | ✅ | ✅ |
| Mantenimiento programado | ✅ | ❌ | ✅ |

---

## Ayuda y Soporte

### Preguntas Frecuentes (FAQ)

- ¿Cómo descargo mi recibo en PDF?
- ¿Qué hago si perdí mi celular con 2FA?
- ¿Por qué mi recibo dice "Pendiente"?
- ¿Cómo actualizo mis datos bancarios?

### Contacto

- **Botón "Ayuda"** en header → Formulario de ticket
- **Email**: soporte@clebc.cl
- **Teléfono**: +56 2 2XXX XXXX (horario laboral)
- **Chat**: Disponible en horario extendido

### Recursos

- [Guía de Autenticación](auth.md)
- [Códigos de Respaldo 2FA](../development/ui-components.md#backupcodes)
- [Video tutorial: Primer acceso](https://youtube.com/clebc/portal)

---

## Atajos de Teclado

| Tecla | Acción |
|-------|--------|
| `G` `D` | Ir a Dashboard |
| `G` `R` | Ir a Recibos |
| `G` `P` | Ir a Perfil |
| `?` | Mostrar atajos |
| `Esc` | Cerrar modal/dropdown |
| `Enter` | Confirmar acción principal |

---

## Accesibilidad

- ✅ **WCAG 2.1 AA** compliant
- ✅ Navegación 100% por teclado
- ✅ Lectores de pantalla (NVDA, JAWS, VoiceOver)
- ✅ Contraste de colores verificado
- ✅ Textos alternativos en imágenes
- ✅ Etiquetas ARIA en componentes interactivos
- ✅ Zoom hasta 200% sin pérdida de funcionalidad

---

## Móvil / Responsive

| Breakpoint | Layout |
|------------|--------|
| `< 640px` | Mobile: Stack vertical, hamburger menu |
| `640-1024px` | Tablet: Sidebar colapsable |
| `> 1024px` | Desktop: Sidebar fija |

### PWA (Progressive Web App)

- **Instalable** en home screen
- **Offline**: Ver recibos cacheados
- **Notificaciones push** (próximamente)
- **Updates** automáticos en background