#!/bin/bash
# ============================================
# Script de Despliegue Automatizado - Recibos CLEBC
# Uso: ./deploy.sh [dominio] [email_letsencrypt]
# Ejemplo: ./deploy.sh recibospagosclebc.lat admin@clebc.gob.ve
# ============================================

set -euo pipefail

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Funciones de logging
log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[OK]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Verificar argumentos
if [ $# -lt 1 ]; then
    log_error "Uso: $0 <dominio> [email_letsencrypt]"
    log_error "Ejemplo: $0 recibospagosclebc.lat admin@clebc.gob.ve"
    exit 1
fi

DOMAIN="$1"
LETSENCRYPT_EMAIL="${2:-admin@clebc.gob.ve}"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="docker-compose.yml"
ENV_FILE=".env"

# Banner
echo "============================================"
echo "  Despliegue Producción - Recibos CLEBC"
echo "  Dominio: $DOMAIN"
echo "  Email: $LETSENCRYPT_EMAIL"
echo "============================================"
echo ""

# ============================================
# 1. Verificaciones previas
# ============================================
log_info "Verificando prerrequisitos..."

# Docker
if ! command -v docker &> /dev/null; then
    log_error "Docker no está instalado"
    exit 1
fi
log_success "Docker: $(docker --version)"

# Docker Compose
if ! command -v docker compose &> /dev/null; then
    log_error "Docker Compose no está instalado"
    exit 1
fi
log_success "Docker Compose: $(docker compose version)"

# OpenSSL
if ! command -v openssl &> /dev/null; then
    log_error "OpenSSL no está instalado"
    exit 1
fi
log_success "OpenSSL disponible"

# ============================================
# 2. Generar/Verificar .env
# ============================================
log_info "Configurando variables de entorno..."

if [ ! -f "$ENV_FILE" ]; then
    log_warn "Archivo .env no existe, generando desde plantilla..."
    
    # Generar SECRET_KEY segura
    SECRET_KEY=$(openssl rand -hex 32)
    
    cat > "$ENV_FILE" <<EOF
# ============================================
# Configuración Producción - Recibos CLEBC
# Generado automáticamente: $(date)
# ============================================

# Seguridad (OBLIGATORIO cambiar en producción)
SECRET_KEY=${SECRET_KEY}
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# Entorno
ENVIRONMENT=production

# Base de datos
DATABASE_URL=sqlite:////data/recibos.db

# CORS - Solo tu dominio de producción
CORS_ORIGINS=https://${DOMAIN}

# Dominio para SSL/Certbot
DOMAIN=${DOMAIN}

# Configuración SMTP (configurar según tu proveedor)
# SMTP_HOST=smtp.gmail.com
# SMTP_PORT=587
# SMTP_USER=tu-email@gmail.com
# SMTP_PASSWORD=tu-app-password
# EMAIL_FROM=noreply@${DOMAIN}

# Configuración opcional
# REDIS_URL=redis://redis:6379/0
# SENTRY_DSN=
EOF
    log_success "Archivo .env creado con SECRET_KEY generada"
    log_warn "IMPORTANTE: Configura SMTP en .env si necesitas emails"
else
    log_success "Archivo .env ya existe"
    
    # Verificar que tiene SECRET_KEY
    if ! grep -q "^SECRET_KEY=" "$ENV_FILE" || grep -q "dev-secret-key" "$ENV_FILE"; then
        log_warn "SECRET_KEY insegura detectada, regenerando..."
        SECRET_KEY=$(openssl rand -hex 32)
        sed -i "s/^SECRET_KEY=.*/SECRET_KEY=${SECRET_KEY}/" "$ENV_FILE"
        log_success "SECRET_KEY regenerada"
    fi
    
    # Actualizar DOMAIN si cambió
    sed -i "s/^DOMAIN=.*/DOMAIN=${DOMAIN}/" "$ENV_FILE"
    sed -i "s|^CORS_ORIGINS=.*|CORS_ORIGINS=https://${DOMAIN}|" "$ENV_FILE"
    log_success "Variables DOMAIN y CORS_ORIGINS actualizadas"
fi

# ============================================
# 3. Preparar directorios SSL
# ============================================
log_info "Preparando directorios SSL..."

SSL_DIR="${PROJECT_DIR}/docker/nginx/ssl"
LIVE_DIR="${SSL_DIR}/live/${DOMAIN}"

mkdir -p "${LIVE_DIR}"
mkdir -p "${SSL_DIR}/certbot/www"
mkdir -p "${SSL_DIR}/letsencrypt"

# Generar dhparam si no existe
DHPARAM_FILE="${SSL_DIR}/dhparam.pem"
if [ ! -f "$DHPARAM_FILE" ]; then
    log_info "Generando dhparam (puede tardar 1-2 minutos)..."
    openssl dhparam -out "$DHPARAM_FILE" 2048
    log_success "dhparam.pem generado"
else
    log_success "dhparam.pem ya existe"
fi

# ============================================
# 4. Construir imágenes
# ============================================
log_info "Construyendo imágenes Docker..."

# Build backend
log_info "Building backend..."
docker compose build backend

# Build frontend
log_info "Building frontend..."
docker compose build frontend

# Build nginx
log_info "Building nginx..."
docker compose build nginx

log_success "Todas las imágenes construidas"

# ============================================
# 5. Obtener certificados SSL (Let's Encrypt)
# ============================================
log_info "Obteniendo certificados SSL para ${DOMAIN}..."

# Verificar si ya existen certificados válidos
if [ -f "${LIVE_DIR}/fullchain.pem" ] && [ -f "${LIVE_DIR}/privkey.pem" ]; then
    # Verificar expiración (mínimo 30 días)
    EXPIRY=$(openssl x509 -enddate -noout -in "${LIVE_DIR}/fullchain.pem" | cut -d= -f2)
    EXPIRY_EPOCH=$(date -d "$EXPIRY" +%s 2>/dev/null || date -j -f "%b %d %H:%M:%S %Y %Z" "$EXPIRY" +%s 2>/dev/null)
    NOW_EPOCH=$(date +%s)
    DAYS_LEFT=$(( (EXPIRY_EPOCH - NOW_EPOCH) / 86400 ))
    
    if [ $DAYS_LEFT -gt 30 ]; then
        log_success "Certificados válidos por $DAYS_LEFT días más"
    else
        log_warn "Certificados expiran en $DAYS_LEFT días, renovando..."
        RENEW_CERTS=true
    fi
else
    log_info "No se encontraron certificados, solicitando nuevos..."
    RENEW_CERTS=true
fi

if [ "${RENEW_CERTS:-false}" = "true" ]; then
    # Detener nginx temporalmente para standalone
    docker compose stop nginx 2>/dev/null || true
    
    # Solicitar certificados
    log_info "Solicitando certificados a Let's Encrypt..."
    docker run --rm \
        -v "${SSL_DIR}/letsencrypt:/etc/letsencrypt" \
        -v "${SSL_DIR}/certbot/www:/var/www/certbot" \
        certbot/certbot certonly \
        --standalone \
        --preferred-challenges http \
        --email "${LETSENCRYPT_EMAIL}" \
        --agree-tos \
        --no-eff-email \
        --force-renewal \
        -d "${DOMAIN}"
    
    # Copiar a directorio live
    if [ -d "${SSL_DIR}/letsencrypt/live/${DOMAIN}" ]; then
        cp -L "${SSL_DIR}/letsencrypt/live/${DOMAIN}/fullchain.pem" "${LIVE_DIR}/"
        cp -L "${SSL_DIR}/letsencrypt/live/${DOMAIN}/privkey.pem" "${LIVE_DIR}/"
        cp -L "${SSL_DIR}/letsencrypt/live/${DOMAIN}/chain.pem" "${LIVE_DIR}/"
        log_success "Certificados copiados a ${LIVE_DIR}"
    else
        log_error "Error obteniendo certificados"
        exit 1
    fi
fi

# ============================================
# 6. Levantar servicios con perfil producción
# ============================================
log_info "Iniciando servicios en modo producción..."

docker compose --profile production up -d

# Esperar a que estén healthy
log_info "Esperando healthchecks..."
sleep 10

# Verificar backend
for i in {1..30}; do
    if curl -sf "http://localhost:8000/health" > /dev/null; then
        log_success "Backend healthy"
        break
    fi
    sleep 2
    if [ $i -eq 30 ]; then
        log_error "Backend no responde después de 60s"
        docker compose logs backend --tail 50
        exit 1
    fi
done

# Verificar frontend (a través de nginx)
for i in {1..15}; do
    if curl -sf "http://localhost/health" > /dev/null; then
        log_success "Frontend (nginx) healthy"
        break
    fi
    sleep 2
    if [ $i -eq 15 ]; then
        log_warn "Frontend healthcheck no responde directamente (normal si nginx proxy)"
    fi
done

# ============================================
# 7. Verificación final HTTPS
# ============================================
log_info "Verificando HTTPS en ${DOMAIN}..."

# Test local a través de nginx
if curl -sf -k "https://localhost/health" > /dev/null; then
    log_success "HTTPS local funcionando"
else
    log_warn "HTTPS local no responde (verificar DNS/puerto 443)"
fi

# Verificar certificado
if curl -sf -k "https://localhost" -o /dev/null -w "%{http_code}" | grep -q "200\|301\|302"; then
    log_success "Sitio web accesible via HTTPS"
fi

# ============================================
# 8. Configurar renovación automática (cron)
# ============================================
log_info "Configurando renovación automática de certificados..."

CRON_JOB="0 3 * * * cd ${PROJECT_DIR} && docker run --rm -v ${SSL_DIR}/letsencrypt:/etc/letsencrypt -v ${SSL_DIR}/certbot/www:/var/www/certbot certbot/certbot renew --quiet --deploy-hook \"cd ${PROJECT_DIR} && cp -L ${SSL_DIR}/letsencrypt/live/${DOMAIN}/fullchain.pem ${LIVE_DIR}/ && cp -L ${SSL_DIR}/letsencrypt/live/${DOMAIN}/privkey.pem ${LIVE_DIR}/ && docker compose exec nginx nginx -s reload\" >> /var/log/certbot-renew.log 2>&1"

if ! crontab -l 2>/dev/null | grep -q "certbot renew.*${DOMAIN}"; then
    (crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -
    log_success "Cron job de renovación configurado (diario 3:00 AM)"
else
    log_success "Cron job ya existe"
fi

# ============================================
# 9. Resumen final
# ============================================
echo ""
echo "============================================"
echo "  ✅ DESPLIEGUE COMPLETADO"
echo "============================================"
echo ""
echo "  🌐 Sitio web: https://${DOMAIN}"
echo "  📚 API Docs: https://${DOMAIN}/docs"
echo "  ❤️  Health:   https://${DOMAIN}/health"
echo ""
echo "  📋 Servicios:"
docker compose --profile production ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"
echo ""
echo "  🔑 Credenciales por defecto:"
echo "     Admin:    admin@clebc.gob.ve / Admin2026!"
echo "     Empleado: pandarejaviel@gmail.com / Empleado2024!"
echo ""
echo "  ⚠️  IMPORTANTE:"
echo "     1. Cambia las contraseñas por defecto"
echo "     2. Configura SMTP en .env para emails"
echo "     3. Verifica DNS: ${DOMAIN} -> IP del servidor"
echo "     4. Logs: docker compose logs -f [backend|frontend|nginx]"
echo ""
echo "  🔄 Renovación SSL: Automática (cron 3:00 AM)"
echo "============================================"

# Mostrar logs recientes
log_info "Logs recientes del backend:"
docker compose logs backend --tail 10 --since 1m

log_info "Logs recientes del nginx:"
docker compose logs nginx --tail 10 --since 1m