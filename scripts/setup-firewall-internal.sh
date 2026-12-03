#!/bin/bash
# ============================================================================
# Configuración Firewall UFW - Solo Red Interna 192.168.99.0/24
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

# Verificar root
if [[ $EUID -ne 0 ]]; then
    error "Este script debe ejecutarse como root (sudo)"
    exit 1
fi

INTERNAL_NET="192.168.99.0/24"
SERVER_IP="192.168.99.2"

log "============================================"
log "CONFIGURACIÓN FIREWALL UFW - RED INTERNA"
log "============================================"
log "Red permitida: $INTERNAL_NET"
log "IP Servidor: $SERVER_IP"

# Verificar UFW instalado
if ! command -v ufw &> /dev/null; then
    log "Instalando UFW..."
    apt-get update && apt-get install -y ufw
fi

# Resetear a defaults (seguro para primera ejecución)
log "Reseteando UFW a configuración por defecto..."
ufw --force reset

# Políticas por defecto
log "Estableciendo políticas por defecto..."
ufw default deny incoming
ufw default allow outgoing
ufw default deny routed

# Permitir SSH SOLO desde red interna
log "Permitiendo SSH (puerto 22) desde $INTERNAL_NET..."
ufw allow from "$INTERNAL_NET" to any port 22 proto tcp comment 'SSH interno'

# Permitir HTTP SOLO desde red interna
log "Permitiendo HTTP (puerto 80) desde $INTERNAL_NET..."
ufw allow from "$INTERNAL_NET" to any port 80 proto tcp comment 'HTTP interno'

# Permitir HTTPS SOLO desde red interna
log "Permitiendo HTTPS (puerto 443) desde $INTERNAL_NET..."
ufw allow from "$INTERNAL_NET" to any port 443 proto tcp comment 'HTTPS interno'

# Opcional: Permitir Docker daemon socket si se gestiona remotamente (solo red interna)
# ufw allow from "$INTERNAL_NET" to any port 2376 proto tcp comment 'Docker TLS'

# Habilitar logging
log "Habilitando logging UFW..."
ufw logging on

# Habilitar firewall
log "Habilitando UFW..."
ufw --force enable

# Mostrar estado
log "============================================"
log "ESTADO FINAL DE UFW"
log "============================================"
ufw status numbered verbose

log ""
log "============================================"
log "CONFIGURACIÓN COMPLETADA"
log "============================================"
log "Reglas activas:"
log "  - SSH (22): Solo desde $INTERNAL_NET"
log "  - HTTP (80): Solo desde $INTERNAL_NET"
log "  - HTTPS (443): Solo desde $INTERNAL_NET"
log "  - Todo lo demás: DENEGADO entrante"
log ""
warn "IMPORTANTE: Si pierdes acceso SSH, verifica que tu IP está en $INTERNAL_NET"
warn "Para deshabilitar: ufw --force disable"