#!/bin/bash
# ============================================
# Script de Despliegue con Cloudflare Tunnel
# Uso: ./deploy-cf-tunnel.sh <dominio> <email_cloudflare>
# Ejemplo: ./deploy-cf-tunnel.sh recibos.tu-dominio.com neslondiaze@gmail.com
# ============================================

set -euo pipefail

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[OK]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Verificar argumentos
if [ $# -lt 2 ]; then
    log_error "Uso: $0 <dominio> <email_cloudflare>"
    log_error "Ejemplo: $0 recibos.tu-dominio.com neslondiaze@gmail.com"
    exit 1
fi

DOMAIN="$1"
CF_EMAIL="$2"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE=".env"

echo "============================================"
echo "  Despliegue con Cloudflare Tunnel"
echo "  Dominio: $DOMAIN"
echo "  Email Cloudflare: $CF_EMAIL"
echo "============================================"
echo ""

# ============================================
# 1. Verificaciones previas
# ============================================
log_info "Verificando prerrequisitos..."

for cmd in docker openssl curl; do
    if ! command -v $cmd &> /dev/null; then
        log_error "$cmd no está instalado"
        exit 1
    fi
done
log_success "Docker, OpenSSL, cURL disponibles"

# ============================================
# 2. Instalar cloudflared si no existe
# ============================================
log_info "Verificando cloudflared..."

if ! command -v cloudflared &> /dev/null; then
    log_info "Instalando cloudflared..."
    
    # Detectar OS
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Ubuntu/Debian
        if command -v apt &> /dev/null; then
            curl -L --output /tmp/cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
            sudo dpkg -i /tmp/cloudflared.deb
        # RHEL/CentOS/Fedora
        elif command -v dnf &> /dev/null; then
            sudo dnf install -y cloudflared
        elif command -v yum &> /dev/null; then
            sudo yum install -y cloudflared
        else
            log_error "Distro no soportada para instalación automática"
            log_info "Instala manualmente: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/"
            exit 1
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v brew &> /dev/null; then
            brew install cloudflared
        else
            log_error "Homebrew requerido en macOS"
            exit 1
        fi
    else
        log_error "OS no soportado: $OSTYPE"
        exit 1
    fi
    log_success "cloudflared instalado"
else
    log_success "cloudflared ya instalado: $(cloudflared --version)"
fi

# ============================================
# 3. Autenticar con Cloudflare
# ============================================
log_info "Autenticando con Cloudflare..."

if [ ! -f "$HOME/.cloudflared/cert.pem" ]; then
    log_info "Abriendo navegador para autenticación..."
    cloudflared tunnel login
else
    log_success "Ya autenticado con Cloudflare"
fi

# ============================================
# 4. Crear/Obtener túnel
# ============================================
TUNNEL_NAME="recibos-clebc"
TUNNEL_ID=""

log_info "Verificando túnel existente..."

# Buscar túnel existente
EXISTING_TUNNEL=$(cloudflared tunnel list --output json 2>/dev/null | jq -r ".[] | select(.name == \"$TUNNEL_NAME\") | .id" 2>/dev/null || echo "")

if [ -n "$EXISTING_TUNNEL" ] && [ "$EXISTING_TUNNEL" != "null" ]; then
    TUNNEL_ID="$EXISTING_TUNNEL"
    log_success "Túnel existente encontrado: $TUNNEL_ID"
else
    log_info "Creando nuevo túnel: $TUNNEL_NAME"
    TUNNEL_OUTPUT=$(cloudflared tunnel create "$TUNNEL_NAME" 2>&1)
    TUNNEL_ID=$(echo "$TUNNEL_OUTPUT" | grep -oE '[a-f0-9-]{36}' | head -1)
    
    if [ -z "$TUNNEL_ID" ]; then
        log_error "Error creando túnel"
        echo "$TUNNEL_OUTPUT"
        exit 1
    fi
    log_success "Túnel creado: $TUNNEL_ID"
fi

# ============================================
# 5. Configurar DNS
# ============================================
log_info "Configurando DNS para $DOMAIN..."

# Verificar si ya existe el registro
EXISTING_DNS=$(cloudflared tunnel route dns list --output json 2>/dev/null | jq -r ".[] | select(.hostname == \"$DOMAIN\") | .id" 2>/dev/null || echo "")

if [ -n "$EXISTING_DNS" ] && [ "$EXISTING_DNS" != "null" ]; then
    log_success "Registro DNS ya existe para $DOMAIN"
else
    log_info "Creando registro DNS..."
    cloudflared tunnel route dns "$TUNNEL_NAME" "$DOMAIN"
    log_success "DNS configurado: $DOMAIN -> $TUNNEL_NAME"
fi

# ============================================
# 6. Obtener token del túnel
# ============================================
log_info "Obteniendo token del túnel..."

TUNNEL_TOKEN=$(cloudflared tunnel token "$TUNNEL_ID" 2>/dev/null)

if [ -z "$TUNNEL_TOKEN" ]; then
    log_error "No se pudo obtener token del túnel"
    exit 1
fi

log_success "Token obtenido (${#TUNNEL_TOKEN} chars)"

# ============================================
# 7. Configurar .env
# ============================================
log_info "Configurando variables de entorno..."

if [ ! -f "$ENV_FILE" ]; then
    SECRET_KEY=$(openssl rand -hex 32)
    cat > "$ENV_FILE" <<EOF
# ============================================
# Configuración Producción - Recibos CLEBC
# Generado: $(date)
# ============================================

# Seguridad
SECRET_KEY=$SECRET_KEY
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# Entorno
ENVIRONMENT=production

# Base de datos
DATABASE_URL=sqlite:////data/recibos.db

# Dominio y CORS
DOMAIN=$DOMAIN
CORS_ORIGINS=https://$DOMAIN

# Cloudflare Tunnel
CLOUDFLARE_TUNNEL_TOKEN=$TUNNEL_TOKEN

# SMTP (configurar según necesidad)
# SMTP_HOST=smtp.gmail.com
# SMTP_PORT=587
# SMTP_USER=$CF_EMAIL
# SMTP_PASSWORD=tu-app-password
# EMAIL_FROM=noreply@$DOMAIN
EOF
    log_success "Archivo .env creado"
else
    # Actualizar valores existentes
    sed -i "s|^DOMAIN=.*|DOMAIN=$DOMAIN|" "$ENV_FILE"
    sed -i "s|^CORS_ORIGINS=.*|CORS_ORIGINS=https://$DOMAIN|" "$ENV_FILE"
    sed -i "s|^CLOUDFLARE_TUNNEL_TOKEN=.*|CLOUDFLARE_TUNNEL_TOKEN=$TUNNEL_TOKEN|" "$ENV_FILE"
    sed -i "s|^ENVIRONMENT=.*|ENVIRONMENT=production|" "$ENV_FILE"
    log_success "Variables actualizadas en .env"
fi

# ============================================
# 8. Preparar SSL dir (para compatibilidad nginx)
# ============================================
log_info "Preparando directorios SSL..."

SSL_DIR="${PROJECT_DIR}/docker/nginx/ssl"
LIVE_DIR="${SSL_DIR}/live/${DOMAIN}"

mkdir -p "${LIVE_DIR}"
mkdir -p "${SSL_DIR}/certbot/www"

# Generar dhparam si no existe
DHPARAM_FILE="${SSL_DIR}/dhparam.pem"
if [ ! -f "$DHPARAM_FILE" ]; then
    log_info "Generando dhparam (puede tardar 1-2 minutos)..."
    openssl dhparam -out "$DHPARAM_FILE" 2048
    log_success "dhparam.pem generado"
fi

# Generar certificado auto-firmado para compatibilidad nginx (no se usa en producción)
if [ ! -f "${LIVE_DIR}/fullchain.pem" ]; then
    log_info "Generando certificado auto-firmado para compatibilidad..."
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
      -keyout "${LIVE_DIR}/privkey.pem" \
      -out "${LIVE_DIR}/fullchain.pem" \
      -subj "/CN=${DOMAIN}" \
      -addext "subjectAltName=DNS:${DOMAIN},DNS:*.${DOMAIN},IP:192.168.99.2"
    cp "${LIVE_DIR}/fullchain.pem" "${LIVE_DIR}/chain.pem"
    log_success "Certificado de compatibilidad generado"
fi

# ============================================
# 9. Construir imágenes
# ============================================
log_info "Construyendo imágenes Docker..."

docker compose build backend
docker compose build frontend
docker compose build nginx

log_success "Imágenes construidas"

# ============================================
# 10. Levantar servicios
# ============================================
log_info "Iniciando servicios con Cloudflare Tunnel..."

# Exportar token para docker-compose
export CLOUDFLARE_TUNNEL_TOKEN="$TUNNEL_TOKEN"

docker compose --profile production up -d

# Esperar healthchecks
log_info "Esperando healthchecks..."
sleep 15

# Verificar backend
for i in {1..30}; do
    if curl -sf "http://localhost:8000/health" > /dev/null; then
        log_success "Backend healthy"
        break
    fi
    sleep 2
    if [ $i -eq 30 ]; then
        log_error "Backend no responde"
        docker compose logs backend --tail 50
        exit 1
    fi
done

# Verificar nginx
for i in {1..15}; do
    if curl -sf "http://localhost/health" > /dev/null; then
        log_success "Nginx healthy"
        break
    fi
    sleep 2
done

# ============================================
# 11. Verificar túnel Cloudflare
# ============================================
log_info "Verificando túnel Cloudflare..."

sleep 10

# Test a través del túnel (requiere DNS propagado)
log_info "Probando conectividad via Cloudflare..."
for i in {1..12}; do
    if curl -sf -k "https://${DOMAIN}/health" > /dev/null 2>&1; then
        log_success "Sitio accesible via Cloudflare: https://${DOMAIN}"
        break
    fi
    log_info "Esperando propagación DNS... (intento $i/12)"
    sleep 10
done

# ============================================
# 12. Configurar cloudflared como servicio systemd
# ============================================
log_info "Configurando cloudflared como servicio..."

sudo cloudflared service install --token "$TUNNEL_TOKEN"
sudo systemctl enable cloudflared
sudo systemctl start cloudflared

log_success "Servicio cloudflared instalado y iniciado"

# ============================================
# 13. Resumen final
# ============================================
echo ""
echo "============================================"
echo "  ✅ DESPLIEGUE COMPLETADO CON CLOUDFLARE TUNNEL"
echo "============================================"
echo ""
echo "  🌐 Sitio web: https://${DOMAIN}"
echo "  📚 API Docs: https://${DOMAIN}/docs"
echo "  ❤️  Health:   https://${DOMAIN}/health"
echo ""
echo "  📋 Servicios Docker:"
docker compose --profile production ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"
echo ""
echo "  ☁️  Cloudflare Tunnel:"
echo "     Nombre: $TUNNEL_NAME"
echo "     ID: $TUNNEL_ID"
echo "     Token: ${TUNNEL_TOKEN:0:20}..."
echo ""
echo "  🔑 Credenciales por defecto:"
echo "     Admin:    admin@clebc.gob.ve / Admin2026!"
echo "     Empleado: pandarejaviel@gmail.com / Empleado2024!"
echo ""
echo "  ⚠️  IMPORTANTE:"
echo "     1. Cambia contraseñas por defecto"
echo "     2. Configura SMTP en .env para emails"
echo "     3. Verifica en Cloudflare Dashboard:"
echo "        - SSL/TLS: Full (Strict)"
echo "        - Always Use HTTPS: On"
echo "        - HSTS: Enabled"
echo "     4. Logs: docker compose logs -f [backend|nginx|cloudflared]"
echo "     5. Servicio cloudflared: systemctl status cloudflared"
echo ""
echo "============================================"

# Mostrar logs recientes
log_info "Logs recientes:"
docker compose logs backend --tail 5 --since 30s
docker compose logs nginx --tail 5 --since 30s
docker compose logs cloudflared --tail 5 --since 30s