#!/bin/bash
# ============================================================================
# Despliegue Entorno Interno - Recibos CLEBC (192.168.99.0/24)
# Rama: feature/entorno-local
# Servidor: Ubuntu 26.04, IP 192.168.99.2
# ============================================================================

set -euo pipefail

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() { echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"; }
warn() { echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1"; }
error() { echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1"; }
info() { echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')] INFO:${NC} $1"; }

# Verificar root para firewall
if [[ $EUID -ne 0 ]]; then
    error "Este script debe ejecutarse como root (sudo) para configurar firewall"
    exit 1
fi

PROJECT_DIR="/home/nedp/Documentos/Desarrollo/recibos-clebc"
COMPOSE_FILE="$PROJECT_DIR/docker-compose.internal.yml"
ENV_FILE="$PROJECT_DIR/.env.internal"

log "============================================"
log "DESPLIEGUE ENTORNO INTERNO - RECIBOS CLEBC"
log "============================================"
log "Directorio: $PROJECT_DIR"
log "Compose: $COMPOSE_FILE"
log "Env: $ENV_FILE"

cd "$PROJECT_DIR"

# ============================================================================
# PASO 1: Verificar archivos necesarios
# ============================================================================
log "Paso 1: Verificando archivos de configuración..."

if [[ ! -f "$COMPOSE_FILE" ]]; then
    error "No se encuentra $COMPOSE_FILE"
    exit 1
fi

if [[ ! -f "$ENV_FILE" ]]; then
    error "No se encuentra $ENV_FILE"
    exit 1
fi

if [[ ! -f "$PROJECT_DIR/docker/nginx/nginx.internal.conf" ]]; then
    error "No se encuentra nginx.internal.conf"
    exit 1
fi

log "Archivos de configuración OK"

# ============================================================================
# PASO 2: Generar certificados SSL autofirmados
# ============================================================================
log "Paso 2: Generando certificados SSL autofirmados..."
if [[ -f "$PROJECT_DIR/scripts/generate-ssl-internal.sh" ]]; then
    bash "$PROJECT_DIR/scripts/generate-ssl-internal.sh"
else
    error "Script generate-ssl-internal.sh no encontrado"
    exit 1
fi

# ============================================================================
# PASO 3: Configurar Firewall UFW
# ============================================================================
log "Paso 3: Configurando firewall UFW..."
if [[ -f "$PROJECT_DIR/scripts/setup-firewall-internal.sh" ]]; then
    bash "$PROJECT_DIR/scripts/setup-firewall-internal.sh"
else
    error "Script setup-firewall-internal.sh no encontrado"
    exit 1
fi

# ============================================================================
# PASO 4: Validar docker-compose
# ============================================================================
log "Paso 4: Validando docker-compose.internal.yml..."
if ! docker compose -f "$COMPOSE_FILE" config > /dev/null 2>&1; then
    error "docker-compose config falló:"
    docker compose -f "$COMPOSE_FILE" config
    exit 1
fi
log "Configuración docker-compose válida"

# ============================================================================
# PASO 5: Build / Pull imágenes
# ============================================================================
log "Paso 5: Construyendo imágenes Docker..."
docker compose -f "$COMPOSE_FILE" build --pull

# ============================================================================
# PASO 6: Levantar servicios
# ============================================================================
log "Paso 6: Levantando servicios..."
docker compose -f "$COMPOSE_FILE" up -d --remove-orphans

# ============================================================================
# PASO 7: Health checks
# ============================================================================
log "Paso 7: Ejecutando health checks..."
sleep 10  # Dar tiempo a que inicien

check_service() {
    local name=$1
    local url=$2
    local max_attempts=30
    local attempt=1

    while [[ $attempt -le $max_attempts ]]; do
        if curl -k -f -s "$url" > /dev/null 2>&1; then
            log "  ✓ $name saludable"
            return 0
        fi
        info "  Esperando $name... (intento $attempt/$max_attempts)"
        sleep 2
        ((attempt++))
    done

    error "  ✗ $name no responde tras $max_attempts intentos"
    return 1
}

# Verificar nginx (puerto 443 en IP interna)
check_service "Nginx HTTPS" "https://192.168.99.2/health"

# Verificar backend via nginx
check_service "Backend API" "https://192.168.99.2/api/v1/health"

# Verificar frontend via nginx
check_service "Frontend" "https://192.168.99.2/"

# ============================================================================
# PASO 8: Verificar contenedores
# ============================================================================
log "Paso 8: Estado de contenedores..."
docker compose -f "$COMPOSE_FILE" ps

# ============================================================================
# RESUMEN FINAL
# ============================================================================
log "============================================"
log "DESPLIEGUE COMPLETADO EXITOSAMENTE"
log "============================================"
log ""
log "Accesos internos (requiere DNS/hosts configurado):"
log "  - https://www.recibopagosclebc.local"
log "  - https://recibopagosclebc.local"
log "  - https://recibospagosclebc"
log "  - https://192.168.99.2"
log ""
log "Health checks:"
log "  - curl -k https://www.recibopagosclebc.local/health"
log "  - curl -k https://192.168.99.2/health"
log ""
log "Logs:"
log "  - docker compose -f $COMPOSE_FILE logs -f"
log ""
log "Para detener:"
log "  - docker compose -f $COMPOSE_FILE down"
log ""
warn "RECUERDA: Configurar DNS/hosts en clientes (ver scripts/setup-dns-internal.md)"
warn "Los certificados son autofirmados - usar -k en curl o agregar a confianza"