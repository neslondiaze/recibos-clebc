#!/bin/bash
# ============================================
# Disaster Recovery Restore Script
# Recibos CLEBC - Point-in-Time Recovery
# ============================================
# Uso: ./restore.sh [backup_file] [target_directory]
# Ejemplo: ./restore.sh backups/backup_20240115_020000.sql.gz /data/restore

set -euo pipefail

# Configuración
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_ROOT/backups}"
DB_PATH="${DATABASE_PATH:-/data/recibos.db}"
TARGET_DIR="${2:-/data/restore}"
LOG_FILE="${TARGET_DIR}/restore_$(date +%Y%m%d_%H%M%S).log"

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

warn() {
    echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1" | tee -a "$LOG_FILE"
}

info() {
    echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')] INFO:${NC} $1" | tee -a "$LOG_FILE"
}

# Función de ayuda
show_help() {
    cat << EOF
Uso: $0 [ARCHIVO_BACKUP] [DIRECTORIO_DESTINO]

Argumentos:
  ARCHIVO_BACKUP    Ruta al archivo de backup (.sql o .sql.gz)
                    Si no se especifica, usa el más reciente en $BACKUP_DIR
  DIRECTORIO_DESTINO Directorio donde restaurar (default: /data/restore)

Variables de entorno:
  BACKUP_DIR        Directorio de backups (default: $PROJECT_ROOT/backups)
  DATABASE_PATH     Ruta a la base de datos actual (default: /data/recibos.db)
  DRY_RUN           Si es "true", solo simula la restauración
  FORCE             Si es "true", sobrescribe sin confirmar

Ejemplos:
  $0                                          # Restaurar backup más reciente
  $0 backups/backup_20240115_020000.sql.gz   # Restaurar backup específico
  $0 backups/backup_20240115_020000.sql.gz /tmp/restore  # Restaurar a directorio específico
  DRY_RUN=true $0                             # Simular restauración

EOF
}

# Verificar argumentos
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
    show_help
    exit 0
fi

# Determinar archivo de backup
if [[ -n "${1:-}" ]]; then
    BACKUP_FILE="$1"
else
    # Buscar el backup más reciente
    BACKUP_FILE=$(find "$BACKUP_DIR" -name "backup_*.sql*" -type f -printf "%T@ %p\n" 2>/dev/null | sort -rn | head -1 | cut -d' ' -f2-)
    if [[ -z "$BACKUP_FILE" ]]; then
        error "No se encontraron backups en $BACKUP_DIR"
        exit 1
    fi
fi

# Verificar que el archivo de backup existe
if [[ ! -f "$BACKUP_FILE" ]]; then
    error "Archivo de backup no encontrado: $BACKUP_FILE"
    exit 1
fi

log "============================================"
log "INICIANDO RESTAURACIÓN DE BASE DE DATOS"
log "============================================"
log "Archivo de backup: $BACKUP_FILE"
log "Directorio destino: $TARGET_DIR"
log "Base de datos actual: $DB_PATH"
log "Log file: $LOG_FILE"

# Crear directorio destino
mkdir -p "$TARGET_DIR"

# Verificar integridad del backup
log "Verificando integridad del backup..."
if [[ "$BACKUP_FILE" == *.gz ]]; then
    if ! zcat "$BACKUP_FILE" | head -5 | grep -q "SQLite"; then
        error "El backup comprimido no parece ser un dump SQLite válido"
        exit 1
    fi
    SQL_CONTENT=$(zcat "$BACKUP_FILE")
else
    if ! head -5 "$BACKUP_FILE" | grep -q "SQLite"; then
        error "El backup no parece ser un dump SQLite válido"
        exit 1
    fi
    SQL_CONTENT=$(cat "$BACKUP_FILE")
fi
log "Verificación de integridad: OK"

# Verificar tamaño
BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
log "Tamaño del backup: $BACKUP_SIZE"

# Modo dry-run
if [[ "${DRY_RUN:-false}" == "true" ]]; then
    warn "MODO DRY-RUN: No se realizarán cambios reales"
    info "Comandos que se ejecutarían:"
    info "  1. Detener servicios que usan la BD"
    info "  2. Respaldar BD actual: cp $DB_PATH $DB_PATH.pre-restore-\$(date +%s)"
    info "  3. Restaurar desde: $BACKUP_FILE"
    info "  4. Verificar restauración"
    info "  5. Reiniciar servicios"
    exit 0
fi

# Confirmación si no es FORCE
if [[ "${FORCE:-false}" != "true" ]]; then
    echo -e "${YELLOW}⚠️  ADVERTENCIA: Esto sobrescribirá la base de datos actual.${NC}"
    echo -e "Backup actual: $DB_PATH"
    echo -e "Restaurando desde: $BACKUP_FILE"
    read -p "¿Continuar? (escriba 'SI' para confirmar): " CONFIRM
    if [[ "$CONFIRM" != "SI" ]]; then
        log "Restauración cancelada por el usuario"
        exit 0
    fi
fi

# Paso 1: Detener servicios (si estamos en contenedor)
log "Paso 1: Verificando servicios..."
if command -v docker &> /dev/null && docker ps --format "table {{.Names}}" | grep -q "recibos-backend"; then
    warn "Detectado contenedor backend en ejecución. Se recomienda detenerlo antes de restaurar."
    if [[ "${FORCE:-false}" != "true" ]]; then
        read -p "¿Detener contenedor backend ahora? (s/N): " STOP_CONTAINER
        if [[ "$STOP_CONTAINER" =~ ^[Ss]$ ]]; then
            log "Deteniendo contenedor backend..."
            docker stop recibos-backend || warn "No se pudo detener el contenedor"
        fi
    fi
fi

# Paso 2: Respaldar base de datos actual
log "Paso 2: Respaldando base de datos actual..."
if [[ -f "$DB_PATH" ]]; then
    BACKUP_CURRENT="${DB_PATH}.pre-restore-$(date +%Y%m%d_%H%M%S)"
    cp "$DB_PATH" "$BACKUP_CURRENT"
    log "Backup actual guardado en: $BACKUP_CURRENT"
else
    warn "No existe base de datos actual en $DB_PATH (primera restauración?)"
fi

# Paso 3: Restaurar base de datos
log "Paso 3: Restaurando base de datos..."

# Crear directorio de la BD si no existe
mkdir -p "$(dirname "$DB_PATH")"

if [[ "$BACKUP_FILE" == *.gz ]]; then
    if zcat "$BACKUP_FILE" | sqlite3 "$DB_PATH"; then
        log "Restauración completada desde backup comprimido"
    else
        error "Falló la restauración desde backup comprimido"
        # Intentar restaurar backup anterior
        if [[ -n "${BACKUP_CURRENT:-}" && -f "$BACKUP_CURRENT" ]]; then
            warn "Restaurando backup anterior..."
            cp "$BACKUP_CURRENT" "$DB_PATH"
        fi
        exit 1
    fi
else
    if sqlite3 "$DB_PATH" < "$BACKUP_FILE"; then
        log "Restauración completada desde backup sin comprimir"
    else
        error "Falló la restauración desde backup"
        if [[ -n "${BACKUP_CURRENT:-}" && -f "$BACKUP_CURRENT" ]]; then
            warn "Restaurando backup anterior..."
            cp "$BACKUP_CURRENT" "$DB_PATH"
        fi
        exit 1
    fi
fi

# Paso 4: Verificar restauración
log "Paso 4: Verificando restauración..."
TABLES=$(sqlite3 "$DB_PATH" ".tables" 2>/dev/null | wc -w)
if [[ $TABLES -gt 0 ]]; then
    log "Verificación exitosa: $TABLES tablas encontradas"
    # Listar tablas
    sqlite3 "$DB_PATH" ".tables" | tr ' ' '\n' | while read table; do
        if [[ -n "$table" ]]; then
            COUNT=$(sqlite3 "$DB_PATH" "SELECT COUNT(*) FROM $table;" 2>/dev/null || echo "?")
            info "  - $table: $COUNT registros"
        fi
    done
else
    error "Verificación fallida: No se encontraron tablas en la base de datos restaurada"
    if [[ -n "${BACKUP_CURRENT:-}" && -f "$BACKUP_CURRENT" ]]; then
        warn "Restaurando backup anterior..."
        cp "$BACKUP_CURRENT" "$DB_PATH"
    fi
    exit 1
fi

# Paso 5: Verificar integridad de la BD
log "Paso 5: Verificando integridad de la base de datos..."
INTEGRITY=$(sqlite3 "$DB_PATH" "PRAGMA integrity_check;" 2>/dev/null)
if [[ "$INTEGRITY" == "ok" ]]; then
    log "Verificación de integridad: OK"
else
    error "Verificación de integridad FALLÓ: $INTEGRITY"
    if [[ -n "${BACKUP_CURRENT:-}" && -f "$BACKUP_CURRENT" ]]; then
        warn "Restaurando backup anterior..."
        cp "$BACKUP_CURRENT" "$DB_PATH"
    fi
    exit 1
fi

# Paso 6: Actualizar permisos (si es necesario)
log "Paso 6: Actualizando permisos..."
chmod 644 "$DB_PATH" 2>/dev/null || true
chown -R 10001:10001 "$(dirname "$DB_PATH")" 2>/dev/null || true

# Paso 7: Reiniciar servicios (opcional)
log "Paso 7: Reiniciando servicios..."
if command -v docker &> /dev/null && docker ps -a --format "table {{.Names}}" | grep -q "recibos-backend"; then
    if [[ "${FORCE:-false}" != "true" ]]; then
        read -p "¿Reiniciar contenedor backend ahora? (s/N): " RESTART_CONTAINER
        if [[ "$RESTART_CONTAINER" =~ ^[Ss]$ ]]; then
            log "Reiniciando contenedor backend..."
            docker start recibos-backend || warn "No se pudo reiniciar el contenedor"
            sleep 5
            # Verificar health check
            if docker exec recibos-backend curl -f http://localhost:8000/health 2>/dev/null; then
                log "Health check del backend: OK"
            else
                warn "Health check del backend falló - revisar logs"
            fi
        fi
    else
        docker start recibos-backend 2>/dev/null || true
    fi
fi

# Resumen final
log "============================================"
log "RESTAURACIÓN COMPLETADA EXITOSAMENTE"
log "============================================"
log "Backup restaurado: $BACKUP_FILE"
log "Base de datos: $DB_PATH"
log "Tablas restauradas: $TABLES"
log "Backup anterior guardado en: ${BACKUP_CURRENT:-'N/A'}"
log "Log completo: $LOG_FILE"

# Guardar timestamp de última restauración exitosa
date +%s > "${TARGET_DIR}/last_restore_timestamp"
echo "$BACKUP_FILE" > "${TARGET_DIR}/last_restore_source"

log "Timestamp de restauración guardado para monitoreo"
exit 0