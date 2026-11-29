#!/bin/bash
# ============================================
# Pre-Deploy Checklist - Automatizado
# Recibos CLEBC - Validación antes de deploy producción
# ============================================
# Uso: ./scripts/deploy-checklist.sh [--fix] [--verbose]
# --fix: Intenta corregir problemas menores automáticamente
# --verbose: Output detallado

set -euo pipefail

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Configuración
FIX_MODE=false
VERBOSE=false
CHECKS_PASSED=0
CHECKS_FAILED=0
CHECKS_WARNING=0
CRITICAL_FAILED=0

for arg in "$@"; do
    case $arg in
        --fix) FIX_MODE=true ;;
        --verbose) VERBOSE=true ;;
    esac
done

# Funciones de logging
log() { echo -e "${GREEN}[✓]${NC} $1"; }
warn() { echo -e "${YELLOW}[⚠]${NC} $1"; }
error() { echo -e "${RED}[✗]${NC} $1"; }
info() { echo -e "${BLUE}[i]${NC} $1"; }
section() { echo -e "\n${CYAN}═══ $1 ═══${NC}\n"; }
verbose() { [[ "$VERBOSE" == true ]] && info "$1" || true; }

# Contadores
pass_check() { ((CHECKS_PASSED++)); log "$1"; }
fail_check() { ((CHECKS_FAILED++)); error "$1"; }
warn_check() { ((CHECKS_WARNING++)); warn "$1"; }
critical_fail() { ((CRITICAL_FAILED++)); ((CHECKS_FAILED++)); error "CRÍTICO: $1"; }

# Verificar comando existe
check_command() {
    if command -v "$1" &> /dev/null; then
        pass_check "$1 disponible: $("$1" --version 2>/dev/null | head -1 || echo "ok")"
    else
        critical_fail "$1 NO está instalado"
    fi
}

# Verificar archivo existe y legible
check_file() {
    local file="$1"
    local desc="${2:-Archivo}"
    if [[ -f "$file" && -r "$file" ]]; then
        pass_check "$desc existe: $file"
    else
        critical_fail "$desc NO encontrado: $file"
    fi
}

# Verificar variable en .env
check_env_var() {
    local file="$1"
    local var="$2"
    local min_len="${3:-1}"
    local desc="${4:-Variable}"
    
    if [[ ! -f "$file" ]]; then
        critical_fail "$file no existe"
        return
    fi
    
    local value=$(grep "^${var}=" "$file" 2>/dev/null | cut -d'=' -f2- | sed 's/^"//;s/"$//' | sed "s/^'//;s/'$//")
    
    if [[ -z "$value" ]]; then
        critical_fail "$desc $var no definida en $file"
    elif [[ ${#value} -lt $min_len ]]; then
        critical_fail "$desc $var muy corta (${#value} chars, mínimo $min_len)"
    else
        pass_check "$desc $var configurada (${#value} chars)"
    fi
}

# Verificar puerto libre
check_port() {
    local port="$1"
    local service="$2"
    if ss -tuln 2>/dev/null | grep -q ":$port " || netstat -tuln 2>/dev/null | grep -q ":$port "; then
        warn_check "Puerto $port ($service) YA EN USO"
    else
        pass_check "Puerto $port ($service) libre"
    fi
}

# Verificar DNS resuelve
check_dns() {
    local domain="$1"
    if [[ -z "$domain" ]]; then
        warn_check "DOMAIN no configurado, saltando verificación DNS"
        return
    fi
    
    if command -v dig &> /dev/null; then
        local ip=$(dig +short A "$domain" | head -1)
    elif command -v nslookup &> /dev/null; then
        local ip=$(nslookup "$domain" 2>/dev/null | grep -A1 "Name:" | tail -1 | awk '{print $2}')
    else
        warn_check "dig/nslookup no disponible, saltando verificación DNS"
        return
    fi
    
    if [[ -n "$ip" && "$ip" != ";;"* ]]; then
        pass_check "DNS resuelve $domain → $ip"
    else
        critical_fail "DNS NO resuelve $domain (verificar A record)"
    fi
}

# Verificar espacio disco
check_disk_space() {
    local path="${1:-/}"
    local min_gb="${2:-10}"
    
    local available_kb=$(df "$path" | tail -1 | awk '{print $4}')
    local available_gb=$((available_kb / 1024 / 1024))
    
    if [[ $available_gb -ge $min_gb ]]; then
        pass_check "Espacio disco en $path: ${available_gb}GB disponible (mín $min_gb GB)"
    else
        critical_fail "Espacio disco INSUFICIENTE en $path: ${available_gb}GB (mín $min_gb GB)"
    fi
}

# Verificar permisos archivo
check_file_perms() {
    local file="$1"
    local expected_perms="$2"
    local desc="${3:-Archivo}"
    
    if [[ ! -f "$file" ]]; then
        critical_fail "$desc no existe: $file"
        return
    fi
    
    local actual_perms=$(stat -c "%a" "$file" 2>/dev/null || stat -f "%A" "$file" 2>/dev/null)
    
    if [[ "$actual_perms" == "$expected_perms" ]]; then
        pass_check "$desc permisos correctos: $actual_perms"
    else
        warn_check "$desc permisos: $actual_perms (esperado: $expected_perms)"
        if [[ "$FIX_MODE" == true ]]; then
            chmod "$expected_perms" "$file"
            info "Permisos corregidos a $expected_perms"
        fi
    fi
}

# Verificar longitud SECRET_KEY
check_secret_strength() {
    local file="$1"
    local var="$2"
    local min_len=32
    
    local value=$(grep "^${var}=" "$file" 2>/dev/null | cut -d'=' -f2- | sed 's/^"//;s/"$//' | sed "s/^'//;s/'$//")
    
    if [[ -z "$value" ]]; then
        critical_fail "$var no definida"
        return
    fi
    
    if [[ ${#value} -ge $min_len ]]; then
        # Verificar entropía básica (no solo repetidos)
        local unique_chars=$(echo -n "$value" | fold -w1 | sort -u | tr -d '\n' | wc -c)
        if [[ $unique_chars -ge 16 ]]; then
            pass_check "$var: longitud OK (${#value} chars), entropía OK ($unique_chars chars únicos)"
        else
            warn_check "$var: longitud OK pero baja entropía ($unique_chars chars únicos)"
        fi
    else
        critical_fail "$var: DEMASIADO CORTA (${#value} chars, mínimo $min_len)"
    fi
}

# Verificar Docker daemon
check_docker_daemon() {
    if docker info &> /dev/null; then
        local version=$(docker version --format '{{.Server.Version}}' 2>/dev/null || echo "unknown")
        pass_check "Docker daemon corriendo (v$version)"
    else
        critical_fail "Docker daemon NO accesible"
    fi
}

# Verificar Docker Compose
check_docker_compose() {
    if docker compose version &> /dev/null; then
        local version=$(docker compose version --short 2>/dev/null || echo "unknown")
        pass_check "Docker Compose disponible (v$version)"
    else
        critical_fail "Docker Compose NO disponible"
    fi
}

# Verificar archivos compose
check_compose_files() {
    local files=("docker-compose.prod.yml" "docker-compose.monitoring.yml")
    for file in "${files[@]}"; do
        if [[ -f "$file" ]]; then
            # Validar sintaxis
            if docker compose -f "$file" config &> /dev/null; then
                pass_check "$file: sintaxis válida"
            else
                critical_fail "$file: ERROR DE SINTAXIS"
            fi
        else
            critical_fail "$file NO encontrado"
        fi
    done
}

# Verificar scripts ejecutables
check_scripts() {
    local scripts=("scripts/setup-ssl.sh" "scripts/backup-cron.sh" "scripts/backup.sh" "scripts/restore.sh" "scripts/replicate-backup.sh")
    for script in "${scripts[@]}"; do
        if [[ -f "$script" ]]; then
            if [[ -x "$script" ]]; then
                pass_check "$script: ejecutable"
            else
                warn_check "$script: NO ejecutable"
                if [[ "$FIX_MODE" == true ]]; then
                    chmod +x "$script"
                    info "Permiso de ejecución agregado"
                fi
            fi
        else
            warn_check "$script: NO encontrado (opcional)"
        fi
    done
}

# Verificar volúmenes Docker
check_docker_volumes() {
    local volumes=("db_data" "redis_data" "certbot_etc" "certbot_www" "prometheus_data" "alertmanager_data" "grafana_data")
    for vol in "${volumes[@]}"; do
        if docker volume inspect "$vol" &> /dev/null; then
            verbose "Volumen $vol ya existe"
        else
            info "Volumen $vol se creará al deploy (no existe aún)"
        fi
    done
    pass_check "Volúmenes Docker verificados"
}

# Verificar conectividad externa (opcional)
check_external_connectivity() {
    local endpoints=(
        "https://api.github.com:GitHub API"
        "https://registry-1.docker.io:Docker Hub"
        "https://acme-v02.api.letsencrypt.org:Let's Encrypt"
    )
    
    for endpoint in "${endpoints[@]}"; do
        local url="${endpoint%%:*}"
        local name="${endpoint##*:}"
        if timeout 5 curl -sf "$url" &> /dev/null; then
            verbose "Conectividad a $name OK"
        else
            warn_check "Conectividad a $name FALLÓ (puede afectar pull images / SSL)"
        fi
    done
}

# Verificar SELinux/AppArmor (si aplica)
check_security_modules() {
    if command -v getenforce &> /dev/null; then
        local selinux=$(getenforce)
        if [[ "$selinux" == "Enforcing" ]]; then
            warn_check "SELinux en modo Enforcing (puede requerir políticas para Docker)"
        else
            pass_check "SELinux: $selinux"
        fi
    fi
    
    if command -v aa-status &> /dev/null; then
        if aa-status 2>/dev/null | grep -q "profiles are loaded"; then
            verbose "AppArmor activo"
        fi
    fi
}

# Verificar zona horaria
check_timezone() {
    local tz=$(cat /etc/timezone 2>/dev/null || timedatectl show --property=Timezone --value 2>/dev/null || echo "unknown")
    if [[ "$tz" == "America/Santiago" || "$tz" == "America/Caracas" || "$tz" == "UTC" ]]; then
        pass_check "Zona horaria: $tz"
    else
        warn_check "Zona horaria: $tz (recomendado: America/Santiago o UTC)"
    fi
}

# ============================================
# MAIN
# ============================================

echo -e "${CYAN}"
cat << 'EOF'
╔══════════════════════════════════════════════════════════════╗
║     PRE-DEPLOY CHECKLIST - RECIBOS CLEBC                     ║
║     Validación automatizada antes de deploy producción       ║
╚══════════════════════════════════════════════════════════════╝
EOF
echo -e "${NC}"

info "Directorio de trabajo: $(pwd)"
info "Modo fix: $FIX_MODE | Verbose: $VERBOSE"
echo

# --- 1. HERRAMIENTAS BASE ---
section "1. HERRAMIENTAS BASE"
check_command "docker"
check_command "docker compose"
check_command "curl"
check_command "openssl"
check_command "sqlite3"
check_command "gzip"
check_command "dig" || check_command "nslookup" || warn_check "dig/nslookup no disponible (DNS check limitado)"

# --- 2. DOCKER ---
section "2. DOCKER"
check_docker_daemon
check_docker_compose
check_compose_files
check_docker_volumes

# --- 3. ARCHIVOS DE CONFIGURACIÓN ---
section "3. ARCHIVOS DE CONFIGURACIÓN"
check_file ".env.production" "Archivo de entorno producción"
check_file_perms ".env.production" "600" "Archivo .env.production"

# Variables críticas
check_env_var ".env.production" "DOMAIN" 3 "Dominio"
check_env_var ".env.production" "CERTBOT_EMAIL" 5 "Email Certbot"
check_env_var ".env.production" "SMTP_HOST" 3 "SMTP Host"
check_env_var ".env.production" "SMTP_USER" 3 "SMTP User"
check_env_var ".env.production" "SMTP_PASSWORD" 8 "SMTP Password"
check_env_var ".env.production" "SLACK_WEBHOOK_URL" 20 "Slack Webhook"
check_env_var ".env.production" "GRAFANA_ADMIN_PASSWORD" 12 "Grafana Password"

# Secrets críticos (32+ chars)
check_secret_strength ".env.production" "SECRET_KEY"
check_secret_strength ".env.production" "JWT_SECRET_KEY"
check_secret_strength ".env.production" "ENCRYPTION_KEY"

# --- 4. RED Y PUERTOS ---
section "4. RED Y PUERTOS"
check_port 22 "SSH"
check_port 80 "HTTP (ACME challenge)"
check_port 443 "HTTPS"
check_port 3000 "Grafana"
check_port 9090 "Prometheus"
check_port 9093 "Alertmanager"

# DNS
DOMAIN=$(grep "^DOMAIN=" .env.production 2>/dev/null | cut -d'=' -f2- | sed 's/^"//;s/"$//' | sed "s/^'//;s/'$//")
check_dns "$DOMAIN"

# --- 5. RECURSOS DEL SISTEMA ---
section "5. RECURSOS DEL SISTEMA"
check_disk_space "/" 10
check_disk_space "/var/lib/docker" 20
check_timezone
check_security_modules

# --- 6. SCRIPTS Y AUTOMATIZACIÓN ---
section "6. SCRIPTS Y AUTOMATIZACIÓN"
check_scripts

# Verificar setup-ssl.sh tiene lógica correcta
if [[ -f "scripts/setup-ssl.sh" ]]; then
    if grep -q "certbot.*certonly" scripts/setup-ssl.sh; then
        pass_check "setup-ssl.sh: contiene lógica certbot certonly"
    else
        warn_check "setup-ssl.sh: podría no tener lógica certbot correcta"
    fi
fi

# --- 7. CONECTIVIDAD EXTERNA ---
section "7. CONECTIVIDAD EXTERNA"
check_external_connectivity

# --- 8. VALIDACIÓN ADICIONAL (Opcional) ---
section "8. VALIDACIONES ADICIONALES"

# Verificar que no hay contenedores conflictivos
if docker ps --format "{{.Names}}" | grep -q "^recibos-"; then
    warn_check "Contenedores recibos-* YA CORRIENDO (deploy hará recreate)"
else
    pass_check "No hay contenedores recibos-* corriendo"
fi

# Verificar imágenes base disponibles
for img in "redis:7-alpine" "prom/prometheus:v2.54.1" "grafana/grafana:10.2.2" "prom/alertmanager:v0.27.0" "prom/node-exporter:v1.7.0" "gcr.io/cadvisor/cadvisor:v0.49.1" "certbot/certbot:v2.10.0" "alpine:3.20"; do
    if docker image inspect "$img" &> /dev/null; then
        verbose "Imagen base disponible: $img"
    else
        info "Imagen base se descargará: $img"
    fi
done
pass_check "Imágenes base verificadas (se pullerán si faltan)"

# --- RESUMEN FINAL ---
echo -e "\n${CYAN}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${CYAN}                        RESUMEN CHECKLIST${NC}"
echo -e "${CYAN}═══════════════════════════════════════════════════════════════${NC}"

echo -e "${GREEN}✓ Pasaron:${NC} $CHECKS_PASSED"
echo -e "${YELLOW}⚠ Advertencias:${NC} $CHECKS_WARNING"
echo -e "${RED}✗ Fallaron:${NC} $CHECKS_FAILED"

if [[ $CRITICAL_FAILED -gt 0 ]]; then
    echo -e "${RED}🔴 CRÍTICOS FALLARON: $CRITICAL_FAILED${NC}"
fi

echo

if [[ $CRITICAL_FAILED -eq 0 && $CHECKS_FAILED -eq 0 ]]; then
    echo -e "${GREEN}╔══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║  ✅  ALL CHECKS PASSED - LISTO PARA DEPLOY                  ║${NC}"
    echo -e "${GREEN}╚══════════════════════════════════════════════════════════════╝${NC}"
    echo
    info "Próximos pasos:"
    info "  1. docker compose -f docker-compose.prod.yml build --no-cache"
    info "  2. docker compose -f docker-compose.prod.yml -f docker-compose.monitoring.yml up -d"
    info "  3. ./scripts/setup-ssl.sh"
    info "  4. curl -f https://$DOMAIN/health && curl -f https://$DOMAIN/api/v1/health"
    exit 0
elif [[ $CRITICAL_FAILED -eq 0 && $CHECKS_FAILED -gt 0 ]]; then
    echo -e "${YELLOW}╔══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${YELLOW}║  ⚠️  CHECKS CON ADVERTENCIAS - REVISAR ANTES DE DEPLOY       ║${NC}"
    echo -e "${YELLOW}╚══════════════════════════════════════════════════════════════╝${NC}"
    echo
    warn "Revisar advertencias arriba. ¿Continuar anyway? (y/N)"
    read -r response
    if [[ "$response" =~ ^[Yy]$ ]]; then
        exit 0
    else
        exit 1
    fi
else
    echo -e "${RED}╔══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${RED}║  ❌  CRITICAL CHECKS FAILED - NO DEPLOY                      ║${NC}"
    echo -e "${RED}╚══════════════════════════════════════════════════════════════╝${NC}"
    echo
    error "Corregir los $CRITICAL_FAILED errores críticos antes de deploy"
    exit 1
fi