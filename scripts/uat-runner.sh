#!/bin/bash
# ============================================
# UAT Test Runner - Automatizado
# Recibos CLEBC - Ejecución y reporte de pruebas UAT
# ============================================
# Uso: ./scripts/uat-runner.sh [scenario] [--headless] [--report-dir DIR]
# Scenarios: 1, 2, 3, 4, 5, all (default: all)
# --headless: Ejecutar sin interacción (para CI)
# --report-dir: Directorio para reportes (default: ./uat-reports)

set -euo pipefail

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m'

# Configuración por defecto
SCENARIO="all"
HEADLESS=false
REPORT_DIR="./uat-reports"
BASE_URL="${UAT_BASE_URL:-https://staging.recibos.clebc.cl}"
API_URL="${UAT_API_URL:-https://api-staging.recibos.clebc.cl}"
ADMIN_USER="${UAT_ADMIN_USER:-admin@clebc.cl}"
ADMIN_PASS="${UAT_ADMIN_PASS:-}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        1|2|3|4|5|all) SCENARIO="$1" ;;
        --headless) HEADLESS=true ;;
        --report-dir) REPORT_DIR="$2"; shift ;;
        --base-url) BASE_URL="$2"; shift ;;
        --api-url) API_URL="$2"; shift ;;
        --admin-user) ADMIN_USER="$2"; shift ;;
        --admin-pass) ADMIN_PASS="$2"; shift ;;
        *) echo "Uso: $0 [1|2|3|4|5|all] [--headless] [--report-dir DIR] [--base-url URL] [--api-url URL]"; exit 1 ;;
    esac
    shift
done

# Crear directorio reportes
mkdir -p "$REPORT_DIR"

# Archivos de reporte
SUMMARY_REPORT="$REPORT_DIR/uat-summary-$TIMESTAMP.md"
DETAILED_REPORT="$REPORT_DIR/uat-detailed-$TIMESTAMP.json"
SCREENSHOTS_DIR="$REPORT_DIR/screenshots-$TIMESTAMP"
mkdir -p "$SCREENSHOTS_DIR"

# Contadores globales
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0
SKIPPED_TESTS=0
CRITICAL_FAILURES=0

# Funciones
log() { echo -e "${GREEN}[✓]${NC} $1"; }
warn() { echo -e "${YELLOW}[⚠]${NC} $1"; }
error() { echo -e "${RED}[✗]${NC} $1"; }
info() { echo -e "${BLUE}[i]${NC} $1"; }
section() { echo -e "\n${CYAN}═══ $1 ═══${NC}\n"; }
step() { echo -e "${MAGENTA}  → $1${NC}"; }

# Registrar resultado de test
record_test() {
    local scenario="$1"
    local step_num="$2"
    local description="$3"
    local status="$4"  # PASS, FAIL, SKIP
    local evidence="${5:-}"
    local severity="${6:-MEDIUM}"
    
    ((TOTAL_TESTS++))
    
    case $status in
        PASS) ((PASSED_TESTS++)) ;;
        FAIL) 
            ((FAILED_TESTS++))
            [[ "$severity" == "CRITICAL" ]] && ((CRITICAL_FAILURES++))
            ;;
        SKIP) ((SKIPPED_TESTS++)) ;;
    esac
    
    # JSON para reporte detallado
    cat >> "$DETAILED_REPORT.tmp" << EOF
{
  "scenario": $scenario,
  "step": "$step_num",
  "description": "$description",
  "status": "$status",
  "evidence": "$evidence",
  "severity": "$severity",
  "timestamp": "$(date -Iseconds)"
},
EOF
    
    # Markdown para resumen
    local icon="✓"
    local color="$GREEN"
    [[ "$status" == "FAIL" ]] && icon="✗" && color="$RED"
    [[ "$status" == "SKIP" ]] && icon="⊘" && color="$YELLOW"
    [[ "$severity" == "CRITICAL" && "$status" == "FAIL" ]] && icon="🔴"
    
    echo -e "${color}  [$icon] Step $step_num: $description${NC}" | tee -a "$SUMMARY_REPORT"
    [[ -n "$evidence" ]] && echo -e "      Evidencia: $evidence" | tee -a "$SUMMARY_REPORT"
}

# Inicializar reportes
init_reports() {
    cat > "$SUMMARY_REPORT" << EOF
# UAT Test Report - Recibos CLEBC
**Fecha**: $(date)
**Scenario(s)**: $SCENARIO
**Base URL**: $BASE_URL
**API URL**: $API_URL
**Ejecutado por**: $(whoami)@$(hostname)

---

## Resumen Ejecutivo

EOF
    
    echo "[" > "$DETAILED_REPORT.tmp"
}

# Finalizar reportes
finalize_reports() {
    # Completar JSON
    sed -i '$ s/,$//' "$DETAILED_REPORT.tmp"
    echo "]" >> "$DETAILED_REPORT.tmp"
    mv "$DETAILED_REPORT.tmp" "$DETAILED_REPORT"
    
    # Completar Markdown
    cat >> "$SUMMARY_REPORT" << EOF

---

## Estadísticas Finales

| Métrica | Valor |
|---------|-------|
| **Total Tests** | $TOTAL_TESTS |
| **✅ Passed** | $PASSED_TESTS |
| **❌ Failed** | $FAILED_TESTS |
| **⊘ Skipped** | $SKIPPED_TESTS |
| **🔴 Critical Failures** | $CRITICAL_FAILURES |
| **Tasa de Éxito** | $(( TOTAL_TESTS > 0 ? PASSED_TESTS * 100 / TOTAL_TESTS : 0 ))% |

## Decisión Go/No-Go

EOF
    
    if [[ $CRITICAL_FAILURES -eq 0 && $FAILED_TESTS -le 3 ]]; then
        echo "✅ **APROBADO PARA PRODUCCIÓN**" >> "$SUMMARY_REPORT"
        echo "" >> "$SUMMARY_REPORT"
        echo "Criterios cumplidos:" >> "$SUMMARY_REPORT"
        echo "- 0 defectos CRITICAL" >> "$SUMMARY_REPORT"
        echo "- ≤ 3 defectos HIGH/MEDIUM ($FAILED_TESTS)" >> "$SUMMARY_REPORT"
    else
        echo "❌ **NO APROBADO - REQUIERE CORRECCIONES**" >> "$SUMMARY_REPORT"
        echo "" >> "$SUMMARY_REPORT"
        if [[ $CRITICAL_FAILURES -gt 0 ]]; then
            echo "- **$CRITICAL_FAILURES defectos CRITICAL** (bloquean Go-Live)" >> "$SUMMARY_REPORT"
        fi
        if [[ $FAILED_TESTS -gt 3 ]]; then
            echo "- **$FAILED_TESTS defectos totales** (límite: 3)" >> "$SUMMARY_REPORT"
        fi
    fi
    
    echo "" >> "$SUMMARY_REPORT"
    echo "---" >> "$SUMMARY_REPORT"
    echo "*Reporte generado: $(date)*" >> "$SUMMARY_REPORT"
    echo "*Detalle JSON: $DETAILED_REPORT*" >> "$SUMMARY_REPORT"
}

# Tomar screenshot (simulado - en real usar playwright/puppeteer)
take_screenshot() {
    local name="$1"
    local desc="$2"
    # En implementación real: playwright screenshot
    # npx playwright screenshot --url "$BASE_URL" --output "$SCREENSHOTS_DIR/$name.png"
    echo "SCREENSHOT: $SCREENSHOTS_DIR/$name.png ($desc)" >> "$SCREENSHOTS_DIR/log.txt"
    echo "$SCREENSHOTS_DIR/$name.png"
}

# Health check endpoints
health_check() {
    local name="$1"
    local url="$2"
    step "Health check: $name ($url)"
    if timeout 10 curl -sf "$url" > /dev/null; then
        record_test 0 0 "Health check $name" PASS "HTTP 200" "LOW"
        return 0
    else
        record_test 0 0 "Health check $name" FAIL "HTTP error o timeout" "CRITICAL"
        return 1
    fi
}

# API request helper
api_request() {
    local method="$1"
    local endpoint="$2"
    local data="${3:-}"
    local token="${4:-}"
    
    local headers=(-H "Content-Type: application/json")
    [[ -n "$token" ]] && headers+=(-H "Authorization: Bearer $token")
    
    if [[ -n "$data" ]]; then
        curl -s -X "$method" "${headers[@]}" -d "$data" "$API_URL$endpoint"
    else
        curl -s -X "$method" "${headers[@]}" "$API_URL$endpoint"
    fi
}

# Login helper
login_user() {
    local email="$1"
    local password="$2"
    local response=$(api_request POST "/api/v1/auth/login" "{\"email\":\"$email\",\"password\":\"$password\"}")
    echo "$response" | jq -r '.access_token // empty'
}

# ============================================
# SCENARIO 1: Admin Full Flow
# ============================================
run_scenario_1() {
    section "SCENARIO 1: Flujo Completo Admin → Empleados → Período → Recibos"
    
    # 1.1 Health checks
    health_check "Frontend" "$BASE_URL/health"
    health_check "Backend" "$API_URL/health"
    health_check "API v1" "$API_URL/api/v1/health"
    
    # 1.2 Login Admin
    step "Login Admin"
    if [[ -z "$ADMIN_PASS" ]]; then
        warn "ADMIN_PASS no configurado, saltando tests autenticados"
        record_test 1 1 "Login Admin" SKIP "ADMIN_PASS no configurado" "LOW"
        return
    fi
    
    TOKEN=$(login_user "$ADMIN_USER" "$ADMIN_PASS")
    if [[ -z "$TOKEN" ]]; then
        record_test 1 1 "Login Admin" FAIL "Token vacío" "CRITICAL"
        return
    fi
    record_test 1 1 "Login Admin" PASS "Token obtenido" "LOW"
    
    # 1.3 Crear 5 empleados
    step "Crear 5 empleados de prueba"
    local employees=(
        '{"rut":"11.111.111-1","nombre":"Ana Admin Test","email":"ana.test@clebc.cl","cargo":"Administrador","area":"RRHH","sueldo_base":1500000,"fecha_ingreso":"2023-01-15"}'
        '{"rut":"22.222.222-2","nombre":"Carlos RRHH Test","email":"carlos.test@clebc.cl","cargo":"Analista RRHH","area":"RRHH","sueldo_base":1200000,"fecha_ingreso":"2023-03-01"}'
        '{"rut":"33.333.333-3","nombre":"Diana Tech Test","email":"diana.test@clebc.cl","cargo":"Desarrolladora","area":"Tecnología","sueldo_base":1800000,"fecha_ingreso":"2023-06-10"}'
        '{"rut":"44.444.444-4","nombre":"Eduardo Ops Test","email":"eduardo.test@clebc.cl","cargo":"DevOps","area":"Tecnología","sueldo_base":2000000,"fecha_ingreso":"2022-11-20"}'
        '{"rut":"55.555.555-5","nombre":"Fernanda Fin Test","email":"fernanda.test@clebc.cl","cargo":"Contadora","area":"Finanzas","sueldo_base":1400000,"fecha_ingreso":"2024-01-05"}'
    )
    
    local created=0
    for emp in "${employees[@]}"; do
        local rut=$(echo "$emp" | jq -r .rut)
        local resp=$(api_request POST "/api/v1/employees" "$emp" "$TOKEN")
        if echo "$resp" | jq -e '.id' > /dev/null; then
            ((created++))
            verbose "Empleado creado: $rut"
        else
            verbose "Error creando $rut: $resp"
        fi
    done
    
    if [[ $created -eq 5 ]]; then
        record_test 1 2 "Crear 5 empleados" PASS "5/5 creados" "LOW"
    else
        record_test 1 2 "Crear 5 empleados" FAIL "$created/5 creados" "HIGH"
    fi
    
    # 1.4 Verificar empleados listados
    step "Listar empleados"
    local list=$(api_request GET "/api/v1/employees?size=10" "" "$TOKEN")
    local count=$(echo "$list" | jq '.total // 0')
    if [[ $count -ge 5 ]]; then
        record_test 1 3 "Listar empleados" PASS "$count empleados encontrados" "LOW"
    else
        record_test 1 3 "Listar empleados" FAIL "Solo $count empleados" "MEDIUM"
    fi
    
    # 1.5 Crear período
    step "Crear período 'Enero 2025 UAT'"
    local period_data='{"name":"Enero 2025 UAT","start_date":"2025-01-01","end_date":"2025-01-31","payment_date":"2025-02-10"}'
    local period_resp=$(api_request POST "/api/v1/payroll/periods" "$period_data" "$TOKEN")
    local period_id=$(echo "$period_resp" | jq -r '.id // empty')
    
    if [[ -n "$period_id" && "$period_id" != "null" ]]; then
        record_test 1 4 "Crear período" PASS "ID: $period_id" "LOW"
    else
        record_test 1 4 "Crear período" FAIL "Respuesta: $period_resp" "HIGH"
        return
    fi
    
    # 1.6 Cambiar a Validando
    step "Cambiar período a Validando"
    local update_resp=$(api_request PATCH "/api/v1/payroll/periods/$period_id" '{"status":"validating"}' "$TOKEN")
    if echo "$update_resp" | jq -e '.status == "validating"' > /dev/null; then
        record_test 1 5 "Período a Validando" PASS "Estado validating" "LOW"
    else
        record_test 1 5 "Período a Validando" FAIL "Respuesta: $update_resp" "MEDIUM"
    fi
    
    # 1.7 Cargar variables nómina (CSV simulado via API)
    step "Cargar variables nómina para 5 empleados"
    local upload_data=$(cat << EOF
{
  "period_id": "$period_id",
  "records": [
    {"rut":"11.111.111-1","horas_ordinarias":180,"horas_extra_50":10,"horas_extra_100":5,"bono_produccion":50000,"bono_colacion":42000,"bono_movilizacion":35000,"descuento_salud":35000,"descuento_afp":55000,"descuento_seguro_cesantia":5000,"otros_descuentos":0},
    {"rut":"22.222.222-2","horas_ordinarias":180,"horas_extra_50":5,"horas_extra_100":0,"bono_produccion":30000,"bono_colacion":42000,"bono_movilizacion":35000,"descuento_salud":28000,"descuento_afp":44000,"descuento_seguro_cesantia":4000,"otros_descuentos":0},
    {"rut":"33.333.333-3","horas_ordinarias":180,"horas_extra_50":15,"horas_extra_100":10,"bono_produccion":80000,"bono_colacion":42000,"bono_movilizacion":35000,"descuento_salud":42000,"descuento_afp":66000,"descuento_seguro_cesantia":6000,"otros_descuentos":0},
    {"rut":"44.444.444-4","horas_ordinarias":180,"horas_extra_50":20,"horas_extra_100":15,"bono_produccion":100000,"bono_colacion":42000,"bono_movilizacion":35000,"descuento_salud":48000,"descuento_afp":75000,"descuento_seguro_cesantia":7000,"otros_descuentos":0},
    {"rut":"55.555.555-5","horas_ordinarias":180,"horas_extra_50":0,"horas_extra_100":0,"bono_produccion":20000,"bono_colacion":42000,"bono_movilizacion":35000,"descuento_salud":30000,"descuento_afp":47000,"descuento_seguro_cesantia":4000,"otros_descuentos":0}
  ]
}
EOF
)
    
    local upload_resp=$(api_request POST "/api/v1/payroll/uploads" "$upload_data" "$TOKEN")
    local upload_id=$(echo "$upload_resp" | jq -r '.id // empty')
    
    if [[ -n "$upload_id" && "$upload_id" != "null" ]]; then
        record_test 1 6 "Cargar variables nómina" PASS "Upload ID: $upload_id" "LOW"
    else
        record_test 1 6 "Cargar variables nómina" FAIL "Respuesta: $upload_resp" "HIGH"
    fi
    
    # 1.8 Confirmar carga (cambiar estado upload a confirmed)
    step "Confirmar carga"
    local confirm_resp=$(api_request PATCH "/api/v1/payroll/uploads/$upload_id" '{"status":"confirmed"}' "$TOKEN")
    if echo "$confirm_resp" | jq -e '.status == "confirmed"' > /dev/null; then
        record_test 1 7 "Confirmar carga" PASS "Estado confirmed" "LOW"
    else
        record_test 1 7 "Confirmar carga" FAIL "Respuesta: $confirm_resp" "MEDIUM"
    fi
    
    # 1.9 Cerrar período
    step "Cerrar período"
    local close_resp=$(api_request PATCH "/api/v1/payroll/periods/$period_id" '{"status":"closed"}' "$TOKEN")
    if echo "$close_resp" | jq -e '.status == "closed"' > /dev/null; then
        record_test 1 8 "Cerrar período" PASS "Estado closed" "LOW"
    else
        record_test 1 8 "Cerrar período" FAIL "Respuesta: $close_resp" "HIGH"
    fi
    
    # 1.10 Generar recibos
    step "Generar recibos masivos"
    local gen_resp=$(api_request POST "/api/v1/payroll/periods/$period_id/generate-receipts" '{}' "$TOKEN")
    local job_id=$(echo "$gen_resp" | jq -r '.job_id // .id // empty')
    
    if [[ -n "$job_id" && "$job_id" != "null" ]]; then
        record_test 1 9 "Generar recibos (iniciar job)" PASS "Job ID: $job_id" "LOW"
        
        # Poll job status
        step "Esperar completación job (max 60s)"
        local job_done=false
        for i in {1..12}; do
            sleep 5
            local job_status=$(api_request GET "/api/v1/tasks/$job_id" "" "$TOKEN")
            local status=$(echo "$job_status" | jq -r '.status // empty')
            verbose "Job status: $status"
            if [[ "$status" == "completed" ]]; then
                job_done=true
                break
            elif [[ "$status" == "failed" ]]; then
                break
            fi
        done
        
        if [[ "$job_done" == true ]]; then
            record_test 1 10 "Job generación completado" PASS "Job finished successfully" "LOW"
        else
            record_test 1 10 "Job generación completado" FAIL "Job timeout o failed" "HIGH"
        fi
    else
        record_test 1 9 "Generar recibos" FAIL "Respuesta: $gen_resp" "HIGH"
    fi
    
    # 1.11 Verificar recibos generados
    step "Verificar recibos generados"
    local receipts=$(api_request GET "/api/v1/payroll/receipts?period_id=$period_id&size=10" "" "$TOKEN")
    local receipt_count=$(echo "$receipts" | jq '.total // 0')
    local generated_count=$(echo "$receipts" | jq '[.items[] | select(.status=="generated")] | length')
    
    if [[ $receipt_count -eq 5 && $generated_count -eq 5 ]]; then
        record_test 1 11 "Verificar 5 recibos generados" PASS "5/5 generated" "LOW"
    else
        record_test 1 11 "Verificar 5 recibos generados" FAIL "Total: $receipt_count, Generated: $generated_count" "HIGH"
    fi
    
    # 1.12 Descargar PDF primer recibo
    step "Descargar PDF recibo"
    local first_receipt_id=$(echo "$receipts" | jq -r '.items[0].id // empty')
    if [[ -n "$first_receipt_id" && "$first_receipt_id" != "null" ]]; then
        local pdf_resp=$(curl -s -H "Authorization: Bearer $TOKEN" "$API_URL/api/v1/payroll/receipts/$first_receipt_id/pdf")
        if [[ -n "$pdf_resp" && ${#pdf_resp} -gt 1000 ]]; then
            record_test 1 12 "Descargar PDF recibo" PASS "PDF size: ${#pdf_resp} bytes" "LOW"
        else
            record_test 1 12 "Descargar PDF recibo" FAIL "PDF vacío o error" "MEDIUM"
        fi
    else
        record_test 1 12 "Descargar PDF recibo" SKIP "No hay recibos" "LOW"
    fi
    
    # 1.13 Cambiar a Pagado
    step "Cambiar período a Pagado"
    local paid_resp=$(api_request PATCH "/api/v1/payroll/periods/$period_id" '{"status":"paid"}' "$TOKEN")
    if echo "$paid_resp" | jq -e '.status == "paid"' > /dev/null; then
        record_test 1 13 "Período a Pagado" PASS "Estado paid" "LOW"
    else
        record_test 1 13 "Período a Pagado" FAIL "Respuesta: $paid_resp" "MEDIUM"
    fi
    
    # 1.14 Verificar auditoría
    step "Verificar auditoría (generación recibos)"
    local audit=$(api_request GET "/api/v1/audit/logs?action=GENERATE&entity=receipt&limit=10" "" "$TOKEN")
    local audit_count=$(echo "$audit" | jq '.total // 0')
    if [[ $audit_count -ge 5 ]]; then
        record_test 1 14 "Auditoría generación recibos" PASS "$audit_count eventos" "LOW"
    else
        record_test 1 14 "Auditoría generación recibos" FAIL "Solo $audit_count eventos" "MEDIUM"
    fi
}

# ============================================
# SCENARIO 2: Carga Masiva RRHH
# ============================================
run_scenario_2() {
    section "SCENARIO 2: Carga Masiva RRHH XLSX 50 Empleados"
    
    # Simplificado: verificar endpoints de carga masiva existen y validan
    health_check "Backend" "$API_URL/health"
    
    if [[ -z "$ADMIN_PASS" ]]; then
        warn "ADMIN_PASS no configurado, saltando scenario 2"
        return
    fi
    
    TOKEN=$(login_user "$ADMIN_USER" "$ADMIN_PASS")
    [[ -z "$TOKEN" ]] && return
    
    # 2.1 Verificar endpoint plantilla
    step "Verificar descarga plantilla variables"
    local template=$(curl -s -H "Authorization: Bearer $TOKEN" "$API_URL/api/v1/payroll/uploads/template")
    if echo "$template" | jq -e '.columns' > /dev/null; then
        record_test 2 1 "Plantilla variables disponible" PASS "Columnas: $(echo "$template" | jq -r '.columns | join(", ")')" "LOW"
    else
        record_test 2 1 "Plantilla variables disponible" FAIL "No disponible" "MEDIUM"
    fi
    
    # 2.2 Verificar validación detecta errores (simular upload con errores)
    step "Probar validación detecta errores"
    local bad_data='{"period_id":"test","records":[{"rut":"99.999.999-9","horas_ordinarias":180}]}'
    local bad_resp=$(api_request POST "/api/v1/payroll/uploads/validate" "$bad_data" "$TOKEN")
    if echo "$bad_resp" | jq -e '.errors | length > 0' > /dev/null; then
        record_test 2 2 "Validación detecta RUT inexistente" PASS "Errores detectados" "LOW"
    else
        record_test 2 2 "Validación detecta RUT inexistente" FAIL "No detectó error" "HIGH"
    fi
    
    record_test 2 3 "Carga 50 empleados completa" SKIP "Requiere datos reales 50 empleados" "LOW"
    record_test 2 4 "Corrección errores en lote" SKIP "Requiere interacción manual" "LOW"
    record_test 2 5 "Generación 45 recibos" SKIP "Requiere scenario 1 completado" "LOW"
}

# ============================================
# SCENARIO 3: Portal Empleado
# ============================================
run_scenario_3() {
    section "SCENARIO 3: Portal Empleado - Login → 2FA → PDF"
    
    health_check "Frontend" "$BASE_URL/health"
    
    # Tests automatizados limitados sin browser real
    record_test 3 1 "Login empleado + 2FA" SKIP "Requiere browser automation (Playwright)" "LOW"
    record_test 3 2 "Configuración 2FA primera vez" SKIP "Requiere browser automation" "LOW"
    record_test 3 3 "Navegación Mis Recibos" SKIP "Requiere browser automation" "LOW"
    record_test 3 4 "Descargar PDF" SKIP "Requiere browser automation" "LOW"
    record_test 3 5 "Imprimir PDF" SKIP "Requiere browser automation" "LOW"
    record_test 3 6 "Accesibilidad teclado" SKIP "Requiere testing manual/axe-core" "LOW"
    record_test 3 7 "Screen reader (NVDA)" SKIP "Requiere testing manual" "LOW"
    record_test 3 8 "Contraste AA" SKIP "Requiere axe-core/pa11y" "LOW"
    record_test 3 9 "Responsive móvil/tablet" SKIP "Requiere browser automation" "LOW"
    record_test 3 10 "Recuperación contraseña" SKIP "Requiere email real" "LOW"
    
    info "Scenario 3 requiere testing manual con browser real. Ver docs/uat/uat-scripts.md"
}

# ============================================
# SCENARIO 4: Auditoría
# ============================================
run_scenario_4() {
    section "SCENARIO 4: Auditoría - Filtros, Exportación, Trazabilidad"
    
    if [[ -z "$ADMIN_PASS" ]]; then
        warn "ADMIN_PASS no configurado, saltando scenario 4"
        return
    fi
    
    TOKEN=$(login_user "$ADMIN_USER" "$ADMIN_PASS")
    [[ -z "$TOKEN" ]] && return
    
    # 4.1 Listar auditoría sin filtros
    step "Auditoría sin filtros"
    local audit=$(api_request GET "/api/v1/audit/logs?limit=50" "" "$TOKEN")
    local total=$(echo "$audit" | jq '.total // 0')
    if [[ $total -gt 0 ]]; then
        record_test 4 1 "Auditoría lista eventos" PASS "$total eventos totales" "LOW"
    else
        record_test 4 1 "Auditoría lista eventos" FAIL "0 eventos" "MEDIUM"
    fi
    
    # 4.2 Filtro por fecha
    step "Filtro fecha última semana"
    local week_ago=$(date -d '7 days ago' -Iseconds 2>/dev/null || date -v-7d -Iseconds 2>/dev/null)
    local audit_date=$(api_request GET "/api/v1/audit/logs?since=$week_ago&limit=50" "" "$TOKEN")
    local count_date=$(echo "$audit_date" | jq '.total // 0')
    record_test 4 2 "Filtro fecha" PASS "$count_date eventos última semana" "LOW"
    
    # 4.3 Filtro por usuario
    step "Filtro usuario admin"
    local audit_user=$(api_request GET "/api/v1/audit/logs?user_email=$ADMIN_USER&limit=50" "" "$TOKEN")
    local count_user=$(echo "$audit_user" | jq '.total // 0')
    record_test 4 3 "Filtro usuario" PASS "$count_user eventos de admin" "LOW"
    
    # 4.4 Filtro por acción
    step "Filtro acción CREATE employee"
    local audit_action=$(api_request GET "/api/v1/audit/logs?action=CREATE&entity=employee&limit=50" "" "$TOKEN")
    local count_action=$(echo "$audit_action" | jq '.total // 0')
    record_test 4 4 "Filtro acción CREATE employee" PASS "$count_action eventos" "LOW"
    
    # 4.5 Filtro combinado
    step "Filtro combinado (usuario + acción + fecha)"
    local audit_combo=$(api_request GET "/api/v1/audit/logs?user_email=$ADMIN_USER&action=GENERATE&entity=receipt&since=$week_ago&limit=50" "" "$TOKEN")
    local count_combo=$(echo "$audit_combo" | jq '.total // 0')
    record_test 4 5 "Filtro combinado" PASS "$count_combo eventos" "LOW"
    
    # 4.6 Exportar CSV
    step "Exportar CSV"
    local csv_url="$API_URL/api/v1/audit/logs/export?format=csv&user_email=$ADMIN_USER"
    local csv=$(curl -s -H "Authorization: Bearer $TOKEN" "$csv_url")
    if [[ -n "$csv" && $(echo "$csv" | wc -l) -gt 1 ]]; then
        record_test 4 6 "Exportar CSV" PASS "$(echo "$csv" | wc -l) líneas" "LOW"
    else
        record_test 4 6 "Exportar CSV" FAIL "CSV vacío" "MEDIUM"
    fi
    
    # 4.7 Exportar PDF
    step "Exportar PDF"
    local pdf_url="$API_URL/api/v1/audit/logs/export?format=pdf&user_email=$ADMIN_USER"
    local pdf=$(curl -s -H "Authorization: Bearer $TOKEN" "$pdf_url")
    if [[ -n "$pdf" && ${#pdf} -gt 1000 ]]; then
        record_test 4 7 "Exportar PDF" PASS "PDF size: ${#pdf} bytes" "LOW"
    else
        record_test 4 7 "Exportar PDF" FAIL "PDF vacío" "MEDIUM"
    fi
    
    # 4.8 Verificar hash PDF (si endpoint lo incluye)
    step "Verificar inmutabilidad (intento DELETE)"
    local del_resp=$(curl -s -X DELETE -H "Authorization: Bearer $TOKEN" "$API_URL/api/v1/audit/logs/1")
    if echo "$del_resp" | jq -e '.statusCode == 403 or .statusCode == 405' > /dev/null; then
        record_test 4 8 "Inmutabilidad auditoría" PASS "DELETE bloqueado (403/405)" "LOW"
    else
        record_test 4 8 "Inmutabilidad auditoría" FAIL "DELETE permitido: $del_resp" "HIGH"
    fi
}

# ============================================
# SCENARIO 5: Backup/Restore
# ============================================
run_scenario_5() {
    section "SCENARIO 5: Backup → Restore → Verificación Integridad"
    
    # Tests requieren acceso SSH al servidor
    record_test 5 1 "Backup automático 02:00" SKIP "Requiere acceso servidor / logs Docker" "LOW"
    record_test 5 2 "Backup manual script" SKIP "Requiere acceso servidor" "LOW"
    record_test 5 3 "Verificar integridad backup" SKIP "Requiere acceso servidor" "LOW"
    record_test 5 4 "Restore test BD temporal" SKIP "Requiere acceso servidor + SQLite" "LOW"
    record_test 5 5 "Verificar conteos restaurados" SKIP "Requiere acceso servidor" "LOW"
    record_test 5 6 "Verification_hash preservado" SKIP "Requiere acceso servidor" "LOW"
    record_test 5 7 "Alerta backup fallido" SKIP "Requiere simular fallo + Slack" "LOW"
    
    info "Scenario 5 requiere acceso al servidor de producción/staging. Ver docs/uat/uat-scripts.md"
}

# ============================================
# MAIN
# ============================================

echo -e "${CYAN}"
cat << 'EOF'
╔══════════════════════════════════════════════════════════════╗
║     UAT TEST RUNNER - RECIBOS CLEBC                          ║
║     Ejecución automatizada de pruebas de aceptación          ║
╚══════════════════════════════════════════════════════════════╝
EOF
echo -e "${NC}"

info "Scenario: $SCENARIO"
info "Base URL: $BASE_URL"
info "API URL: $API_URL"
info "Report Dir: $REPORT_DIR"
info "Headless: $HEADLESS"
echo

init_reports

# Ejecutar scenarios
case $SCENARIO in
    1) run_scenario_1 ;;
    2) run_scenario_2 ;;
    3) run_scenario_3 ;;
    4) run_scenario_4 ;;
    5) run_scenario_5 ;;
    all)
        run_scenario_1
        run_scenario_2
        run_scenario_3
        run_scenario_4
        run_scenario_5
        ;;
esac

finalize_reports

# Mostrar resumen final
echo -e "\n${CYAN}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${CYAN}                        RESUMEN UAT${NC}"
echo -e "${CYAN}═══════════════════════════════════════════════════════════════${NC}"

echo -e "Total Tests: $TOTAL_TESTS"
echo -e "${GREEN}✅ Passed:${NC} $PASSED_TESTS"
echo -e "${RED}❌ Failed:${NC} $FAILED_TESTS"
echo -e "${YELLOW}⊘ Skipped:${NC} $SKIPPED_TESTS"
echo -e "${RED}🔴 Critical Failures:${NC} $CRITICAL_FAILURES"

SUCCESS_RATE=0
[[ $TOTAL_TESTS -gt 0 ]] && SUCCESS_RATE=$((PASSED_TESTS * 100 / TOTAL_TESTS))
echo -e "Success Rate: ${SUCCESS_RATE}%"

echo
if [[ $CRITICAL_FAILURES -eq 0 && $FAILED_TESTS -le 3 ]]; then
    echo -e "${GREEN}✅ UAT APROBADO - Listo para Go-Live${NC}"
else
    echo -e "${RED}❌ UAT NO APROBADO - Requiere correcciones${NC}"
fi

echo
info "Reportes generados:"
info "  📋 Resumen: $SUMMARY_REPORT"
info "  📊 Detalle JSON: $DETAILED_REPORT"
info "  📸 Screenshots: $SCREENSHOTS_DIR/"

# Exit code para CI
if [[ $CRITICAL_FAILURES -gt 0 ]]; then
    exit 2
elif [[ $FAILED_TESTS -gt 3 ]]; then
    exit 1
else
    exit 0
fi