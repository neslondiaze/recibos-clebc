#!/bin/bash
# Script de backup automático de la base de datos SQLite para cron
# Uso: ./backup-cron.sh [directorio_destino]
# Configurar en cron para ejecución diaria: 0 2 * * * /path/to/backup-cron.sh
# En contenedor: se ejecuta via crond en el servicio backup

set -euo pipefail

# Configuración
DB_PATH="${DATABASE_PATH:-/data/recibos.db}"
BACKUP_DIR="${1:-/backups}"
DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/backup_${DATE}.sql"
COMPRESSED_FILE="${BACKUP_FILE}.gz"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"

# Colores para output (solo si terminal interactivo)
if [[ -t 1 ]]; then
    RED='\033[0;31m'
    GREEN='\033[0;32m'
    YELLOW='\033[1;33m'
    NC='\033[0m' # No Color
else
    RED=''
    GREEN=''
    YELLOW=''
    NC=''
fi

log() {
    echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1"
}

error() {
    echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1"
}

# Verificar que existe la base de datos
if [[ ! -f "$DB_PATH" ]]; then
    error "Base de datos no encontrada en: $DB_PATH"
    exit 1
fi

# Crear directorio de backup si no existe
mkdir -p "$BACKUP_DIR"

log "Iniciando backup de base de datos..."
log "Origen: $DB_PATH"
log "Destino: $BACKUP_FILE"

# Realizar dump de la base de datos
# Usar .dump para SQL puro (portable), o .backup para binario (más rápido)
if sqlite3 "$DB_PATH" .dump > "$BACKUP_FILE"; then
    log "Dump SQL completado: $BACKUP_FILE"

    # Comprimir el backup
    if gzip "$BACKUP_FILE"; then
        log "Backup comprimido: $COMPRESSED_FILE"
        BACKUP_FILE="$COMPRESSED_FILE"
    else
        warn "No se pudo comprimir el backup, se mantiene sin comprimir"
    fi

    # Verificar integridad del backup
    if [[ "$BACKUP_FILE" == *.gz ]]; then
        if zcat "$BACKUP_FILE" | head -5 | grep -q "SQLite"; then
            log "Verificación de integridad: OK"
        else
            warn "No se pudo verificar integridad del backup comprimido"
        fi
    else
        if head -5 "$BACKUP_FILE" | grep -q "SQLite"; then
            log "Verificación de integridad: OK"
        else
            warn "No se pudo verificar integridad del backup"
        fi
    fi

    # Mostrar tamaño
    SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    log "Tamaño del backup: $SIZE"

else
    error "Falló el dump de la base de datos"
    exit 1
fi

# Limpiar backups antiguos (retención)
log "Limpiando backups antiguos (más de $RETENTION_DAYS días)..."
DELETED_COUNT=$(find "$BACKUP_DIR" -name "backup_*.sql*" -type f -mtime +$RETENTION_DAYS -delete -print | wc -l)
if [[ $DELETED_COUNT -gt 0 ]]; then
    log "Eliminados $DELETED_COUNT backups antiguos"
else
    log "No hay backups antiguos para eliminar"
fi

# Listar backups actuales
log "Backups actuales en $BACKUP_DIR:"
ls -lh "$BACKUP_DIR"/backup_*.sql* 2>/dev/null || log "No hay backups previos"

log "Backup completado exitosamente"