#!/bin/bash
# ============================================
# SSL/TLS Setup Script - Let's Encrypt con Certbot
# Recibos CLEBC - Configuración inicial de certificados
# ============================================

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

# Cargar variables de entorno
if [[ -f ".env.production" ]]; then
    source .env.production
else
    error "Archivo .env.production no encontrado. Copie .env.production.example y complete los valores."
    exit 1
fi

DOMAIN="${DOMAIN:-recibospagosclebc.lat}"
EMAIL="${CERTBOT_EMAIL:-admin@recibospagosclebc.lat}"
STAGING="${CERTBOT_STAGING:-false}"

log "============================================"
log "CONFIGURACIÓN SSL/TLS - LET'S ENCRYPT"
log "============================================"
log "Dominio: $DOMAIN"
log "Email: $EMAIL"
log "Staging: $STAGING"

# Verificar que Docker y Docker Compose están disponibles
if ! command -v docker &> /dev/null; then
    error "Docker no está instalado"
    exit 1
fi

if ! command -v docker compose &> /dev/null; then
    error "Docker Compose no está disponible"
    exit 1
fi

# Crear directorios necesarios
log "Creando directorios para certificados..."
mkdir -p docker/nginx/ssl/live/$DOMAIN
mkdir -p docker/nginx/ssl/archive/$DOMAIN
mkdir -p /var/www/certbot

# Paso 1: Levantar nginx temporal para validación ACME
log "Paso 1: Levantando nginx temporal para validación ACME..."
docker compose -f docker-compose.prod.yml up -d nginx

# Esperar a que nginx esté listo
log "Esperando a que nginx esté listo..."
sleep 10

# Verificar que nginx responde en puerto 80
if ! curl -f http://localhost/.well-known/acme-challenge/test 2>/dev/null; then
    warn "Nginx puede no estar listo, continuando de todas formas..."
fi

# Paso 2: Obtener certificado inicial
log "Paso 2: Obteniendo certificado inicial de Let's Encrypt..."

CERTBOT_ARGS=(
    certonly
    --webroot
    --webroot-path=/var/www/certbot
    --email "$EMAIL"
    --agree-tos
    --no-eff-email
    --force-renewal
    -d "$DOMAIN"
    --non-interactive
)

if [[ "$STAGING" == "true" ]]; then
    CERTBOT_ARGS+=(--staging)
    warn "Usando entorno de STAGING de Let's Encrypt (certificados no confiables)"
fi

docker compose -f docker-compose.prod.yml run --rm certbot "${CERTBOT_ARGS[@]}"

if [[ $? -ne 0 ]]; then
    error "Falló la obtención del certificado"
    log "Verificando logs..."
    docker compose -f docker-compose.prod.yml logs certbot
    exit 1
fi

log "Certificado obtenido exitosamente"

# Paso 3: Verificar certificado
log "Paso 3: Verificando certificado..."
CERT_PATH="docker/nginx/ssl/live/$DOMAIN/fullchain.pem"
if [[ -f "$CERT_PATH" ]]; then
    openssl x509 -in "$CERT_PATH" -text -noout | grep -E "(Subject:|Issuer:|Not Before:|Not After:|DNS:)"
    log "Certificado verificado correctamente"
else
    error "No se encontró el certificado en $CERT_PATH"
    exit 1
fi

# Paso 4: Generar DH params si no existen
log "Paso 4: Verificando parámetros DH..."
if [[ ! -f "docker/nginx/dhparam.pem" ]]; then
    log "Generando parámetros DH (esto puede tardar unos minutos)..."
    openssl dhparam -out docker/nginx/dhparam.pem 2048
    log "Parámetros DH generados"
else
    log "Parámetros DH ya existen"
fi

# Paso 5: Recargar nginx con nueva configuración SSL
log "Paso 5: Recargando nginx con configuración SSL..."
docker compose -f docker-compose.prod.yml exec nginx nginx -s reload

# Paso 6: Verificar HTTPS
log "Paso 6: Verificando HTTPS..."
sleep 5
if curl -f -k "https://localhost/health" 2>/dev/null; then
    log "HTTPS funcionando correctamente en localhost"
else
    warn "No se pudo verificar HTTPS en localhost (puede ser normal si no hay DNS)"
fi

# Paso 7: Configurar renovación automática
log "Paso 7: Configurando renovación automática..."
cat > /etc/cron.d/certbot-renew << EOF
# Renovación automática de certificados Let's Encrypt
# Ejecuta todos los días a las 3:00 AM
0 3 * * * root docker compose -f /opt/recibos-clebc/docker-compose.prod.yml run --rm certbot renew --quiet && docker compose -f /opt/recibos-clebc/docker-compose.prod.yml exec nginx nginx -s reload
EOF

log "Cron de renovación configurado en /etc/cron.d/certbot-renew"

# Paso 8: Verificar configuración SSL con testssl.sh (opcional)
log "Paso 8: Verificación de seguridad SSL (opcional)..."
if command -v testssl.sh &> /dev/null; then
    testssl.sh --fast "https://$DOMAIN" || warn "testssl.sh no disponible o falló"
else
    info "testssl.sh no instalado. Instalar para verificación completa: git clone https://github.com/drwetter/testssl.sh"
fi

log "============================================"
log "CONFIGURACIÓN SSL COMPLETADA"
log "============================================"
log "Dominio: $DOMAIN"
log "Certificado: $CERT_PATH"
log "Renovación automática: Configurada (cron diario 3:00 AM)"
log ""
log "PRÓXIMOS PASOS:"
log "1. Verificar que el DNS apunta a este servidor"
log "2. Probar en navegador: https://$DOMAIN"
log "3. Verificar calificación SSL: https://www.ssllabs.com/ssltest/analyze.html?d=$DOMAIN"
log "4. Configurar monitoreo de expiración de certificados"