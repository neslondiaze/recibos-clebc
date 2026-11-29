#!/bin/bash
# ============================================
# Cross-Region Backup Replication Script
# Recibos CLEBC - Replicación de backups a región secundaria
# ============================================
# Requiere: AWS CLI configurado con credenciales para bucket destino
# Configurar: aws configure --profile backup-replication

set -euo pipefail

# Configuración
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_ROOT/backups}"
LOG_FILE="${BACKUP_DIR}/replicate_$(date +%Y%m%d_%H%M%S).log"

# Configuración AWS (establecer via variables de entorno o ~/.aws/config)
AWS_PROFILE="${AWS_PROFILE:-backup-replication}"
S3_BUCKET="${CROSS_REGION_BACKUP_BUCKET:-s3://tu-bucket-backups/recibos-clebc}"
S3_REGION="${AWS_REGION:-us-east-1}"
STORAGE_CLASS="${BACKUP_STORAGE_CLASS:-GLACIER_IR}"  # GLACIER_IR para acceso infrecuente

# Retención en destino (días)
DEST_RETENTION_DAYS="${DEST_RETENTION_DAYS:-365}"

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() { echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"; }
warn() { echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1" | tee -a "$LOG_FILE"; }
error() { echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1" | tee -a "$LOG_FILE"; }
info() { echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')] INFO:${NC} $1" | tee -a "$LOG_FILE"; }

show_help() {
    cat << EOF
Uso: $0 [opciones]

Opciones:
  --dry-run           Simular replicación sin subir archivos
  --force             Forzar subida incluso si archivo existe
  --verify-only       Solo verificar integridad de backups replicados
  --cleanup           Limpiar backups antiguos en destino (según retención)
  -h, --help          Mostrar esta ayuda

Variables de entorno:
  BACKUP_DIR              Directorio local de backups (default: ./backups)
  CROSS_REGION_BACKUP_BUCKET  Bucket S3 destino (default: s3://tu-bucket/recibos-clebc)
  AWS_PROFILE             Perfil AWS CLI (default: backup-replication)
  AWS_REGION              Región AWS (default: us-east-1)
  BACKUP_STORAGE_CLASS    Clase de almacenamiento S3 (default: GLACIER_IR)
  DEST_RETENTION_DAYS     Retención en destino en días (default: 365)

Ejemplos:
  $0                              # Replicar backups nuevos
  $0 --dry-run                    # Simular replicación
  $0 --force                      # Forzar resubida
  $0 --verify-only                # Verificar backups en destino
  $0 --cleanup                    # Limpiar backups antiguos en destino

EOF
}

# Verificar dependencias
check_dependencies() {
    if ! command -v aws &> /dev/null; then
        error "AWS CLI no está instalado. Instalar: pip install awscli"
        exit 1
    fi

    if ! aws sts get-caller-identity --profile "$AWS_PROFILE" &> /dev/null; then
        error "No se puede autenticar con AWS profile '$AWS_PROFILE'"
        error "Configurar: aws configure --profile $AWS_PROFILE"
        exit 1
    fi

    # Verificar acceso al bucket
    if ! aws s3 ls "$S3_BUCKET" --profile "$AWS_PROFILE" &> /dev/null; then
        error "No se puede acceder al bucket $S3_BUCKET"
        exit 1
    fi
}

# Calcular checksum del archivo local
calculate_checksum() {
    local file="$1"
    sha256sum "$file" | cut -d' ' -f1
}

# Obtener checksum del archivo en S3 (si existe)
get_s3_checksum() {
    local s3_key="$1"
    aws s3api head-object --bucket "$(echo $S3_BUCKET | sed 's|s3://||' | cut -d'/' -f1)" \
        --key "$(echo $S3_BUCKET | sed 's|s3://[^/]*/||')$s3_key" \
        --profile "$AWS_PROFILE" \
        --query 'Metadata.sha256' --output text 2>/dev/null || echo "NOT_FOUND"
}

# Replicar un archivo
replicate_file() {
    local local_file="$1"
    local filename=$(basename "$local_file")
    local s3_key="backups/$filename"
    local bucket_name=$(echo "$S3_BUCKET" | sed 's|s3://||' | cut -d'/' -f1)
    local bucket_path=$(echo "$S3_BUCKET" | sed 's|s3://[^/]*/||')

    log "Replicando: $filename"

    # Calcular checksum local
    local local_checksum=$(calculate_checksum "$local_file")
    info "  Checksum local: $local_checksum"

    # Verificar si ya existe en S3
    local s3_checksum=$(get_s3_checksum "$s3_key")

    if [[ "$s3_checksum" == "$local_checksum" && "${FORCE:-false}" != "true" ]]; then
        log "  ✓ Ya existe en destino con mismo checksum, omitiendo"
        return 0
    fi

    if [[ "${DRY_RUN:-false}" == "true" ]]; then
        info "  [DRY-RUN] Subiría: $filename ($local_checksum)"
        return 0
    fi

    # Subir a S3 con metadata de checksum
    log "  Subiendo a S3..."
    aws s3 cp "$local_file" "s3://$bucket_name/$bucket_path$ s3_key" \
        --profile "$AWS_PROFILE" \
        --storage-class "$STORAGE_CLASS" \
        --metadata sha256="$local_checksum",source="recibos-clebc",replicated_at="$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
        --only-show-errors || {
        error "  ✗ Falló la subida de $filename"
        return 1
    }

    # Verificar subida
    local uploaded_checksum=$(get_s3_checksum "$s3_key")
    if [[ "$uploaded_checksum" == "$local_checksum" ]]; then
        log "  ✓ Subida verificada: $filename"
        return 0
    else
        error "  ✗ Checksum no coincide después de subida"
        return 1
    fi
}

# Limpiar backups antiguos en destino
cleanup_old_backups() {
    log "Limpiando backups antiguos en destino (retención: $DEST_RETENTION_DAYS días)..."

    if [[ "${DRY_RUN:-false}" == "true" ]]; then
        info "  [DRY-RUN] Listaría objetos para eliminar:"
        aws s3api list-objects-v2 \
            --bucket "$(echo $S3_BUCKET | sed 's|s3://||' | cut -d'/' -f1)" \
            --prefix "$(echo $S3_BUCKET | sed 's|s3://[^/]*/||')backups/" \
            --profile "$AWS_PROFILE" \
            --query "Contents[?LastModified<='$(date -d "-$DEST_RETENTION_DAYS days" -u +%Y-%m-%dT%H:%M:%SZ)'].Key" \
            --output text | tr '\t' '\n' | while read key; do
            info "    Eliminaría: $key"
        done
        return 0
    fi

    # Eliminar objetos antiguos
    aws s3api list-objects-v2 \
        --bucket "$(echo $S3_BUCKET | sed 's|s3://||' | cut -d'/' -f1)" \
        --prefix "$(echo $S3_BUCKET | sed 's|s3://[^/]*/||')backups/" \
        --profile "$AWS_PROFILE" \
        --query "Contents[?LastModified<='$(date -d "-$DEST_RETENTION_DAYS days" -u +%Y-%m-%dT%H:%M:%SZ)'].Key" \
        --output text | tr '\t' '\n' | while read key; do
        if [[ -n "$key" && "$key" != "None" ]]; then
            log "  Eliminando: $key"
            aws s3api delete-object \
                --bucket "$(echo $S3_BUCKET | sed 's|s3://||' | cut -d'/' -f1)" \
                --key "$key" \
                --profile "$AWS_PROFILE" \
                --only-show-errors
        fi
    done

    log "Limpieza completada"
}

# Verificar backups replicados
verify_replicated_backups() {
    log "Verificando backups replicados en destino..."

    local bucket_name=$(echo "$S3_BUCKET" | sed 's|s3://||' | cut -d'/' -f1)
    local bucket_path=$(echo "$S3_BUCKET" | sed 's|s3://[^/]*/||')

    # Listar objetos en destino
    aws s3api list-objects-v2 \
        --bucket "$bucket_name" \
        --prefix "${bucket_path}backups/" \
        --profile "$AWS_PROFILE" \
        --query 'Contents[].{Key:Key,Size:Size,LastModified:LastModified,Checksum:Metadata.sha256}' \
        --output table

    log "Verificación completada"
}

# Función principal
main() {
    log "============================================"
    log "REPLICACIÓN CROSS-REGION DE BACKUPS"
    log "============================================"
    log "Directorio local: $BACKUP_DIR"
    log "Bucket destino: $S3_BUCKET"
    log "Región: $S3_REGION"
    log "Clase de almacenamiento: $STORAGE_CLASS"
    log "Retención destino: $DEST_RETENTION_DAYS días"

    # Verificar dependencias
    check_dependencies

    # Procesar argumentos
    case "${1:-}" in
        --verify-only)
            verify_replicated_backups
            exit 0
            ;;
        --cleanup)
            cleanup_old_backups
            exit 0
            ;;
        --help|-h)
            show_help
            exit 0
            ;;
    esac

    # Buscar archivos de backup locales
    log "Buscando backups locales..."
    mapfile -t BACKUP_FILES < <(find "$BACKUP_DIR" -name "backup_*.sql*" -type f | sort)

    if [[ ${#BACKUP_FILES[@]} -eq 0 ]]; then
        warn "No se encontraron backups locales en $BACKUP_DIR"
        exit 0
    fi

    log "Encontrados ${#BACKUP_FILES[@]} backups locales"

    # Replicar cada archivo
    local success=0
    local failed=0
    local skipped=0

    for backup_file in "${BACKUP_FILES[@]}"; do
        if replicate_file "$backup_file"; then
            ((success++))
        else
            ((failed++))
        fi
    done

    # Resumen
    log "============================================"
    log "RESUMEN DE REPLICACIÓN"
    log "============================================"
    log "Exitosos: $success"
    log "Fallidos: $failed"
    log "Omitidos: $skipped"
    log "Total: ${#BACKUP_FILES[@]}"

    # Limpiar antiguos si se solicita
    if [[ "${CLEANUP_AFTER:-false}" == "true" ]]; then
        cleanup_old_backups
    fi

    if [[ $failed -gt 0 ]]; then
        error "Algunas replicaciones fallaron. Revisar logs: $LOG_FILE"
        exit 1
    fi

    log "Replicación completada exitosamente"
    exit 0
}

# Ejecutar
main "$@"