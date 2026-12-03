#!/bin/bash
# ============================================================================
# Generar certificados SSL autofirmados para entorno interno
# Rama: feature/entorno-local
# Dominios: www.recibopagosclebc.local, recibopagosclebc.local, recibospagosclebc, IP:192.168.99.2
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

# Configuración
CERT_DIR="ssl/internal"
CERT_FILE="$CERT_DIR/certs/internal.crt"
KEY_FILE="$CERT_DIR/private/internal.key"
DAYS_VALID=3650  # 10 años para entorno interno

# Dominios e IPs para SAN (Subject Alternative Name)
DOMAINS=(
    "www.recibopagosclebc.local"
    "recibopagosclebc.local"
    "recibospagosclebc"
)
IP="192.168.99.2"

log "============================================"
log "GENERADOR SSL INTERNO - RECIBOS CLEBC"
log "============================================"
log "Directorio certificados: $CERT_DIR"
log "Dominios: ${DOMAINS[*]}"
log "IP: $IP"
log "Validez: $DAYS_VALID días"

# Crear estructura de directorios
log "Creando directorios..."
mkdir -p "$CERT_DIR/certs" "$CERT_DIR/private"
chmod 700 "$CERT_DIR/private"

# Generar clave privada (RSA 4096)
log "Generando clave privada RSA 4096..."
openssl genrsa -out "$KEY_FILE" 4096
chmod 600 "$KEY_FILE"

# Crear archivo de configuración OpenSSL con SAN
log "Creando configuración OpenSSL con SAN..."
cat > /tmp/openssl-san.cnf << EOF
[req]
default_bits = 4096
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = VE
ST = Miranda
L = Los Teques
O = CLEBC
OU = IT
CN = recibopagosclebc.local

[v3_req]
keyUsage = keyEncipherment, dataEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = www.recibopagosclebc.local
DNS.2 = recibopagosclebc.local
DNS.3 = recibospagosclebc
IP.1 = 192.168.99.2
EOF

# Generar certificado autofirmado con SAN
log "Generando certificado autofirmado con SAN..."
openssl req -new -x509 -key "$KEY_FILE" -out "$CERT_FILE" \
    -days "$DAYS_VALID" \
    -config /tmp/openssl-san.cnf \
    -extensions v3_req \
    -subj "/C=VE/ST=Miranda/L=Los Teques/O=CLEBC/OU=IT/CN=recibopagosclebc.local"

# Verificar certificado
log "Verificando certificado generado..."
openssl x509 -in "$CERT_FILE" -text -noout | grep -E "(Subject:|Issuer:|Not Before:|Not After:|DNS:|IP Address:)"

# Generar DH params si no existen
DHPARAM_FILE="docker/nginx/dhparam.pem"
if [[ ! -f "$DHPARAM_FILE" ]]; then
    log "Generando parámetros DH (2048 bits, esto puede tardar)..."
    openssl dhparam -out "$DHPARAM_FILE" 2048
    log "Parámetros DH generados en $DHPARAM_FILE"
else
    log "Parámetros DH ya existen en $DHPARAM_FILE"
fi

# Limpiar
rm -f /tmp/openssl-san.cnf

log "============================================"
log "CERTIFICADOS SSL GENERADOS EXITOSAMENTE"
log "============================================"
log "Certificado: $CERT_FILE"
log "Clave privada: $KEY_FILE"
log "Validez: $DAYS_VALID días"
log ""
log "SAN incluidos:"
for domain in "${DOMAINS[@]}"; do
    log "  - DNS: $domain"
done
log "  - IP: $IP"
log ""
log "Para usar en nginx, montar:"
log "  - $CERT_FILE -> /etc/nginx/ssl/certs/internal.crt"
log "  - $KEY_FILE -> /etc/nginx/ssl/private/internal.key"
log ""
warn "IMPORTANTE: Los clientes deben confiar en este certificado autofirmado"
warn "Agregar a almacén de confianza del SO/navegador o usar --insecure en curl"