#!/bin/bash
# ============================================================================
# Instalar Systemd Service para Recibos CLEBC Entorno Interno
# Rama: feature/entorno-local
# Ejecutar como root: sudo ./scripts/install-systemd-internal.sh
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

SERVICE_FILE="/home/nedp/Documentos/Desarrollo/recibos-clebc/scripts/recibos-clebc.service"
TARGET_FILE="/etc/systemd/system/recibos-clebc.service"

log "============================================"
log "INSTALANDO SYSTEMD SERVICE - RECIBOS CLEBC"
log "============================================"

# Verificar archivo origen
if [[ ! -f "$SERVICE_FILE" ]]; then
    error "No se encuentra $SERVICE_FILE"
    exit 1
fi

# Copiar service file
log "Copiando service file a $TARGET_FILE..."
cp "$SERVICE_FILE" "$TARGET_FILE"

# Ajustar permisos
chmod 644 "$TARGET_FILE"

# Recargar systemd
log "Recargando systemd daemon..."
systemctl daemon-reload

# Habilitar servicio (inicio automático en boot)
log "Habilitando servicio para inicio automático..."
systemctl enable recibos-clebc.service

# Verificar
log "Verificando servicio..."
systemctl status recibos-clebc.service --no-pager || true

log "============================================"
log "SERVICIO INSTALADO CORRECTAMENTE"
log "============================================"
log ""
log "Comandos útiles:"
log "  Iniciar ahora:     systemctl start recibos-clebc"
log "  Detener:           systemctl stop recibos-clebc"
log "  Reiniciar:         systemctl restart recibos-clebc"
log "  Estado:            systemctl status recibos-clebc"
log "  Logs:              journalctl -u recibos-clebc -f"
log "  Deshabilitar boot: systemctl disable recibos-clebc"
log ""
warn "El servicio usa docker-compose.internal.yml del directorio del proyecto"
warn "Asegúrate que el usuario 'nedp' está en grupo 'docker'"