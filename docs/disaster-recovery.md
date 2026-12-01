# Plan de Recuperación ante Desastres (Disaster Recovery Plan)
## Sistema de Recibos de Pago - CLEBC

---

## 1. Resumen Ejecutivo

Este documento describe los procedimientos para la recuperación del sistema **Recibos CLEBC** ante desastres, incluyendo pérdida de datos, fallos de infraestructura, y eventos catastróficos.

**Objetivo de Tiempo de Recuperación (RTO):** 4 horas
**Objetivo de Punto de Recuperación (RPO):** 24 horas (backup diario) / 1 hora (replicación cross-region)

---

## 2. Arquitectura de Backup

### 2.1 Componentes Protegidos
| Componente | Método | Frecuencia | Retención Local | Retención Remota |
|------------|--------|------------|-----------------|------------------|
| Base de datos SQLite | Dump SQL + gzip | Diario (02:00) | 30 días | 365 días |
| Configuración (docker-compose, nginx, etc.) | Git | Continuo | Permanente | Permanente |
| Certificados SSL | Let's Encrypt (auto-renovación) | Cada 60 días | N/A | N/A |
| Volúmenes Docker | Bind mounts | N/A | N/A | N/A |

### 2.2 Flujo de Backup
```
┌─────────────┐     ┌─────────────┐     ┌──────────────────┐
│  Base de    │────▶│  Contenedor │────▶│  Almacenamiento  │
│  Datos      │     │  Backup     │     │  Local (/backups)│
└─────────────┘     └─────────────┘     └────────┬─────────┘
                                                 │
                                                 ▼ (Replicación)
                                        ┌──────────────────┐
                                        │  S3 Cross-Region │
                                        │  (GLACIER_IR)    │
                                        └──────────────────┘
```

---

## 3. Escenarios de Recuperación

### 3.1 Escenario A: Corrupción de Base de Datos (RTO: 30 min, RPO: 24h)
**Síntomas:** Errores de integridad, consultas fallan, aplicación inestable.

**Procedimiento:**
```bash
# 1. Detener servicios afectados
docker compose -f docker-compose.prod.yml stop backend

# 2. Ejecutar restauración (usa backup más reciente)
./scripts/restore.sh

# 3. Verificar integridad
docker compose -f docker-compose.prod.yml exec backend sqlite3 /data/recibos.db "PRAGMA integrity_check;"

# 4. Reiniciar servicios
docker compose -f docker-compose.prod.yml start backend

# 5. Verificar health check
curl https://recibospagosclebc.lat/health
```

### 3.2 Escenario B: Pérdida Total del Servidor (RTO: 4h, RPO: 24h)
**Síntomas:** Servidor inaccesible, fallo de hardware, centro de datos caído.

**Procedimiento:**
```bash
# 1. Provisionar nuevo servidor (infraestructura como código)
#    - Usar Terraform/Ansible o lanzar AMI/imagen guardada

# 2. Clonar repositorio
git clone https://github.com/tu-org/recibos-clebc.git
cd recibos-clebc

# 3. Restaurar configuración
cp .env.production.example .env.production
# Editar .env.production con valores reales

# 4. Restaurar base de datos desde S3 cross-region
aws s3 cp s3://tu-bucket/recibos-clebc/backups/backup_LATEST.sql.gz ./backups/
./scripts/restore.sh ./backups/backup_LATEST.sql.gz

# 5. Obtener certificados SSL
./scripts/setup-ssl.sh

# 6. Levantar stack completo
docker compose -f docker-compose.prod.yml -f docker-compose.monitoring.yml up -d

# 7. Verificar todos los health checks
curl https://recibospagosclebc.lat/health
curl https://recibospagosclebc.lat/api/v1/health
```

### 3.3 Escenario C: Compromiso de Seguridad / Ransomware (RTO: 2h, RPO: 1h)
**Síntomas:** Archivos encriptados, acceso no autorizado detectado.

**Procedimiento:**
```bash
# 1. AISLAR INMEDIATAMENTE
#    - Cortar acceso de red al servidor comprometido
#    - Revocar credenciales comprometidas
#    - Notificar a equipo de seguridad

# 2. Evaluar alcance
#    - Verificar logs de auditoría (tabla auditoria)
#    - Verificar integridad de backups (checksums)

# 3. Restaurar desde backup LIMPIO (verificado)
#    - Usar backup anterior a la fecha de compromiso
#    - ./scripts/restore.sh backups/backup_PRE_COMPROMISO.sql.gz

# 4. Rotar TODAS las credenciales
#    - SECRET_KEY, JWT secrets
#    - Database passwords
#    - AWS keys, SMTP credentials
#    - SSH keys

# 5. Reconstruir infraestructura limpia (Escenario B)

# 6. Análisis forense post-incidente
```

### 3.4 Escenario D: Fallo de Red / DNS / SSL (RTO: 30 min)
**Síntomas:** Sitio inaccesible, certificado expirado, DNS incorrecto.

**Procedimiento:**
```bash
# Certificado expirado:
./scripts/setup-ssl.sh

# DNS incorrecto:
# Verificar registros A/CNAME en proveedor DNS
# Verificar propagación: dig recibospagosclebc.lat

# Nginx caído:
docker compose -f docker-compose.prod.yml restart nginx
docker compose -f docker-compose.prod.yml logs nginx
```

---

## 4. Procedimientos de Verificación

### 4.1 Test de Restauración Mensual (OBLIGATORIO)
```bash
# Ejecutar cada mes en entorno de staging
./scripts/restore.sh --dry-run
# Verificar que no hay errores

# Restauración real en staging
./scripts/restore.sh backups/backup_LATEST.sql.gz /tmp/test-restore
# Verificar: tablas, conteos, integridad, aplicación funcional
```

### 4.2 Verificación de Backups Cross-Region
```bash
# Semanal
./scripts/replicate-backup.sh --verify-only

# Verificar checksums coinciden
./scripts/replicate-backup.sh --dry-run
```

### 4.3 Test de Failover Completo (Trimestral)
1. Simular pérdida de servidor primario
2. Ejecutar Escenario B en entorno de prueba
3. Medir RTO real
4. Documentar lecciones aprendidas
5. Actualizar plan si RTO > 4h

---

## 5. Contactos de Emergencia

| Rol | Nombre | Teléfono | Email | Disponibilidad |
|-----|--------|----------|-------|----------------|
| Primary On-Call | [Nombre] | +58-xxx-xxx-xxxx | oncall@clebc.gob.ve | 24/7 |
| Secondary On-Call | [Nombre] | +58-xxx-xxx-xxxx | backup-oncall@clebc.gob.ve | 24/7 |
| DBA | [Nombre] | +58-xxx-xxx-xxxx | dba@clebc.gob.ve | Horario laboral |
| Infraestructura | [Nombre] | +58-xxx-xxx-xxxx | infra@clebc.gob.ve | Horario laboral |
| Seguridad | [Nombre] | +58-xxx-xxx-xxxx | security@clebc.gob.ve | 24/7 |

---

## 6. Checklists de Recuperación

### 6.1 Checklist Pre-Recuperación
- [ ] Identificar tipo de incidente
- [ ] Notificar a stakeholders
- [ ] Evaluar RTO/RPO requeridos
- [ ] Verificar disponibilidad de backups
- [ ] Preparar entorno de recuperación

### 6.2 Checklist Post-Recuperación
- [ ] Verificar health checks de todos los servicios
- [ ] Verificar integridad de datos (PRAGMA integrity_check)
- [ ] Verificar funcionalidad crítica (login, carga, generación PDF)
- [ ] Verificar métricas en Grafana
- [ ] Verificar alertas en Alertmanager
- [ ] Notificar a stakeholders "Servicio restaurado"
- [ ] Documentar incidente en postmortem
- [ ] Actualizar plan si hay lecciones aprendidas

---

## 7. Métricas y SLA

| Métrica | Objetivo | Actual | Medición |
|---------|----------|--------|----------|
| RTO (Recuperación total) | < 4h | - | Postmortem |
| RPO (Pérdida de datos) | < 24h | - | Backup timestamp |
| Disponibilidad | 99.9% | - | UptimeRobot/Grafana |
| Éxito de backup | 100% | - | Alertmanager |
| Éxito de replicación | 100% | - | Alertmanager |
| Tiempo de detección | < 5 min | - | Alertmanager |

---

## 8. Automatización y Monitoreo

### 8.1 Alertas Configuradas
- **BackupFailed**: Backup local no ejecutado en 24h
- **ReplicationFailed**: Replicación cross-region falla
- **CertificateExpiring**: Certificado SSL < 30 días
- **DiskSpaceCritical**: Espacio en disco < 5%

### 8.2 Dashboards de Monitoreo
- **Grafana**: `recibos-backups` - Estado de backups y replicación
- **Grafana**: `recibos-infrastructure` - Salud de infraestructura
- **Alertmanager**: Rutas de notificación por severidad

---

## 9. Actualizaciones del Plan

| Versión | Fecha | Autor | Cambios |
|---------|-------|-------|---------|
| 1.0 | 2024-01-15 | Alfredo | Versión inicial |

**Próxima revisión:** 2024-04-15 (trimestral)

---

## 10. Anexos

### A. Scripts de Recuperación
- `scripts/restore.sh` - Restauración point-in-time
- `scripts/replicate-backup.sh` - Replicación cross-region
- `scripts/setup-ssl.sh` - Configuración certificados SSL
- `scripts/backup.sh` - Backup automático diario

### B. Comandos Útiles
```bash
# Ver estado de contenedores
docker compose -f docker-compose.prod.yml ps

# Ver logs
docker compose -f docker-compose.prod.yml logs -f [servicio]

# Verificar salud
curl -f https://recibospagosclebc.lat/health

# Backup manual
docker compose -f docker-compose.prod.yml exec backup /backup.sh

# Ver certificados
openssl x509 -in docker/nginx/ssl/live/recibospagosclebc.lat/fullchain.pem -text -noout
```

---

*Documento confidencial - Solo para personal autorizado del CLEBC*