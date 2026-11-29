# Ejemplos de Uso API

Ejemplos completos de flujos comunes usando la API CLEBC.

## Configuración Base

```bash
# Variables de entorno
export API_BASE="https://api.recibos.clebc.cl/api/v1"
export EMAIL="usuario@clebc.cl"
export PASSWORD="Password123!"
```

---

## 1. Flujo Completo de Autenticación

### Bash (cURL)
```bash
#!/bin/bash
# auth-flow.sh

API_BASE="https://api.recibos.clebc.cl/api/v1"
EMAIL="usuario@clebc.cl"
PASSWORD="Password123!"

# 1. Login
echo "=== Login ==="
LOGIN_RESPONSE=$(curl -s -X POST "$API_BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}")

echo "$LOGIN_RESPONSE" | jq .

ACCESS_TOKEN=$(echo "$LOGIN_RESPONSE" | jq -r .access_token)
REFRESH_TOKEN=$(echo "$LOGIN_RESPONSE" | jq -r .refresh_token)
REQUIRES_2FA=$(echo "$LOGIN_RESPONSE" | jq -r .requires_2fa)

if [ "$REQUIRES_2FA" = "true" ]; then
    CHALLENGE_ID=$(echo "$LOGIN_RESPONSE" | jq -r .challenge_id)
    echo "2FA requerido. Challenge ID: $CHALLENGE_ID"
    
    read -p "Ingresa código TOTP (6 dígitos): " TOTP_CODE
    
    # Verificar 2FA
    VERIFY_RESPONSE=$(curl -s -X POST "$API_BASE/auth/2fa/verify" \
      -H "Content-Type: application/json" \
      -d "{\"code\":\"$TOTP_CODE\",\"challenge_id\":\"$CHALLENGE_ID\"}")
    
    echo "$VERIFY_RESPONSE" | jq .
    
    ACCESS_TOKEN=$(echo "$VERIFY_RESPONSE" | jq -r .access_token)
    REFRESH_TOKEN=$(echo "$VERIFY_RESPONSE" | jq -r .refresh_token)
fi

echo "Access Token: ${ACCESS_TOKEN:0:20}..."
echo "Refresh Token: ${REFRESH_TOKEN:0:20}..."

# 2. Usar API autenticada
echo -e "\n=== Usuario actual ==="
curl -s -X GET "$API_BASE/auth/me" \
  -H "Authorization: Bearer $ACCESS_TOKEN" | jq .

# 3. Listar empleados (si tiene permisos)
echo -e "\n=== Lista empleados ==="
curl -s -X GET "$API_BASE/employees?size=5" \
  -H "Authorization: Bearer $ACCESS_TOKEN" | jq .

# 4. Refresh token demo
echo -e "\n=== Refresh token ==="
REFRESH_RESPONSE=$(curl -s -X POST "$API_BASE/auth/refresh" \
  -H "Content-Type: application/json" \
  -d "{\"refresh_token\":\"$REFRESH_TOKEN\"}")
echo "$REFRESH_RESPONSE" | jq .

NEW_ACCESS_TOKEN=$(echo "$REFRESH_RESPONSE" | jq -r .access_token)
echo "Nuevo Access Token: ${NEW_ACCESS_TOKEN:0:20}..."
```

### Python (Requests)
```python
# auth_flow.py
import requests
import json
import getpass

API_BASE = "https://api.recibos.clebc.cl/api/v1"

def login(email: str, password: str) -> dict:
    """Login y manejo automático de 2FA"""
    response = requests.post(
        f"{API_BASE}/auth/login",
        json={"email": email, "password": password}
    )
    response.raise_for_status()
    data = response.json()
    
    if data.get("requires_2fa"):
        print("2FA requerido")
        totp = input("Ingresa código TOTP (6 dígitos): ")
        verify = requests.post(
            f"{API_BASE}/auth/2fa/verify",
            json={"code": totp, "challenge_id": data["challenge_id"]}
        )
        verify.raise_for_status()
        data = verify.json()
    
    return data

def api_request(method: str, endpoint: str, token: str, **kwargs) -> requests.Response:
    """Request con auto-refresh de token"""
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    response = requests.request(method, f"{API_BASE}{endpoint}", headers=headers, **kwargs)
    
    if response.status_code == 401:
        # Token expirado, intentar refresh
        print("Token expirado, renovando...")
        # (implementar refresh logic aquí)
        raise Exception("Token expired - implement refresh")
    
    response.raise_for_status()
    return response

# Uso
if __name__ == "__main__":
    email = input("Email: ")
    password = getpass.getpass("Password: ")
    
    auth_data = login(email, password)
    access_token = auth_data["access_token"]
    refresh_token = auth_data["refresh_token"]
    
    print(f"Login exitoso. Token: {access_token[:20]}...")
    
    # Ejemplo uso
    me = api_request("GET", "/auth/me", access_token)
    print("Usuario:", me.json())
    
    employees = api_request("GET", "/employees?size=10", access_token)
    print(f"Empleados: {len(employees.json()['items'])}")
```

### JavaScript/TypeScript (Fetch + Auto-refresh)
```typescript
// api-client.ts
class ClebcApiClient {
  private baseUrl: string;
  private accessToken: string | null = null;
  private refreshToken: string | null = null;
  private isRefreshing = false;

  constructor(baseUrl: string = 'https://api.recibos.clebc.cl/api/v1') {
    this.baseUrl = baseUrl;
  }

  async login(email: string, password: string) {
    const response = await fetch(`${this.baseUrl}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    
    if (!response.ok) throw new Error('Login failed');
    
    const data = await response.json();
    
    if (data.requires_2fa) {
      const totp = prompt('Ingresa código TOTP:');
      const verify = await fetch(`${this.baseUrl}/auth/2fa/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: totp, challenge_id: data.challenge_id })
      });
      if (!verify.ok) throw new Error('2FA verification failed');
      data = await verify.json();
    }
    
    this.accessToken = data.access_token;
    this.refreshToken = data.refresh_token;
    return data;
  }

  private async refresh() {
    if (this.isRefreshing) return;
    
    this.isRefreshing = true;
    try {
      const response = await fetch(`${this.baseUrl}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: this.refreshToken })
      });
      
      if (!response.ok) throw new Error('Refresh failed');
      
      const data = await response.json();
      this.accessToken = data.access_token;
    } finally {
      this.isRefreshing = false;
    }
  }

  async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const headers = {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${this.accessToken}`,
      ...options.headers
    };

    let response = await fetch(`${this.baseUrl}${endpoint}`, {
      ...options,
      headers
    });

    if (response.status === 401 && !this.isRefreshing) {
      await this.refresh();
      
      // Reintentar con nuevo token
      headers['Authorization'] = `Bearer ${this.accessToken}`;
      response = await fetch(`${this.baseUrl}${endpoint}`, {
        ...options,
        headers
      });
    }

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error?.message || `HTTP ${response.status}`);
    }

    return response.json();
  }

  // Métodos de conveniencia
  getEmployees(params?: URLSearchParams) {
    const query = params ? `?${params.toString()}` : '';
    return this.request<{items: any[], total: number}>(`/employees${query}`);
  }

  getReceipts(params?: URLSearchParams) {
    const query = params ? `?${params.toString()}` : '';
    return this.request<{items: any[], total: number}>(`/receipts${query}`);
  }

  downloadReceiptPdf(receiptId: string): Promise<Blob> {
    return fetch(`${this.baseUrl}/receipts/${receiptId}/pdf`, {
      headers: { 'Authorization': `Bearer ${this.accessToken}` }
    }).then(r => r.blob());
  }
}

// Uso
const api = new ClebcApiClient();
await api.login('usuario@clebc.cl', 'Password123!');
const employees = await api.getEmployees(new URLSearchParams({ size: '10' }));
console.log(employees.items);
```

---

## 2. Gestión de Empleados

### Crear Empleado Completo
```bash
curl -X POST "https://api.recibos.clebc.cl/api/v1/employees" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "rut": "12.345.678-9",
    "full_name": "Juan Pérez González",
    "email": "juan.perez@clebc.cl",
    "phone": "+56912345678",
    "address": "Av. Providencia 1234, Depto 45",
    "hire_date": "2024-03-15",
    "contract": {
      "contract_type": "indefinite",
      "start_date": "2024-03-15",
      "position": "Desarrollador Full Stack",
      "department": "Tecnología",
      "work_schedule": "full_time",
      "weekly_hours": 45,
      "base_salary": 1200000,
      "afp_code": "provida",
      "health_code": "fonasa",
      "colacion_amount": 45000,
      "movilizacion_amount": 35000
    },
    "bank_account": {
      "bank": "Banco de Chile",
      "account_type": "checking",
      "account_number": "12345678901",
      "email": "juan.perez@clebc.cl"
    },
    "emergency_contact": {
      "name": "María González",
      "phone": "+56987654321",
      "relationship": "Cónyuge"
    }
  }' | jq .
```

### Actualizar Contrato (Aumento Sueldo)
```bash
curl -X POST "https://api.recibos.clebc.cl/api/v1/employees/$EMPLOYEE_ID/contract" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "contract_type": "indefinite",
    "start_date": "2024-03-15",
    "position": "Senior Desarrollador Full Stack",
    "department": "Tecnología",
    "work_schedule": "full_time",
    "weekly_hours": 45,
    "base_salary": 1400000,
    "afp_code": "provida",
    "health_code": "fonasa",
    "colacion_amount": 45000,
    "movilizacion_amount": 35000
  }' | jq .
```

### Subir Documento (Contrato Firmado)
```bash
curl -X POST "https://api.recibos.clebc.cl/api/v1/employees/$EMPLOYEE_ID/documents" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@contrato_firmado.pdf" \
  -F "document_type=contract" \
  -F "title=Contrato Indefinido 2024" \
  -F "description=Contrato indefinido firmado 15/03/2024" | jq .
```

### Exportar Empleados a Excel
```bash
curl -X GET "https://api.recibos.clebc.cl/api/v1/employees/export?format=xlsx&department=Tecnologia&status=active" \
  -H "Authorization: Bearer $TOKEN" \
  -o empleados_tecnologia_$(date +%Y%m%d).xlsx
```

---

## 3. Gestión de Períodos y Cargas

### Crear Período
```bash
curl -X POST "https://api.recibos.clebc.cl/api/v1/periods" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Marzo 2025",
    "year": 2025,
    "month": 3,
    "start_date": "2025-03-01",
    "end_date": "2025-03-31",
    "payment_date": "2025-04-05",
    "cutoff_date": "2025-03-25",
    "responsible_id": "uuid-del-responsable"
  }' | jq .
```

### Abrir Período para Carga
```bash
curl -X POST "https://api.recibos.clebc.cl/api/v1/periods/$PERIOD_ID/open" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

### Subir Archivo de Carga
```bash
curl -X POST "https://api.recibos.clebc.cl/api/v1/uploads/receipts" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@carga_marzo_2025.xlsx" \
  -F "period_id=$PERIOD_ID" | jq .
```

### Ver Preview y Confirmar
```bash
# Ver preview
curl -X GET "https://api.recibos.clebc.cl/api/v1/uploads/receipts/$UPLOAD_ID/preview" \
  -H "Authorization: Bearer $TOKEN" | jq .

# Si OK, confirmar
curl -X POST "https://api.recibos.clebc.cl/api/v1/uploads/receipts/$UPLOAD_ID/confirm" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

### Cerrar Período y Generar Recibos
```bash
# Cerrar período
curl -X POST "https://api.recibos.clebc.cl/api/v1/periods/$PERIOD_ID/close" \
  -H "Authorization: Bearer $TOKEN" | jq .

# Generar recibos (async)
curl -X POST "https://api.recibos.clebc.cl/api/v1/receipts/generate" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"period_id\":\"$PERIOD_ID\"}" | jq .
```

---

## 4. Consultas y Reportes

### Listar Recibos con Filtros
```bash
# Recibos de un período específico
curl -X GET "https://api.recibos.clebc.cl/api/v1/receipts?period_id=$PERIOD_ID&status=paid&size=50" \
  -H "Authorization: Bearer $TOKEN" | jq .

# Recibos de un empleado específico
curl -X GET "https://api.recibos.clebc.cl/api/v1/receipts?employee_id=$EMPLOYEE_ID&size=12" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

### Descargar PDF de Recibo
```bash
curl -X GET "https://api.recibos.clebc.cl/api/v1/receipts/$RECEIPT_ID/pdf" \
  -H "Authorization: Bearer $TOKEN" \
  -o recibo_$(date +%Y%m).pdf
```

### Ver Recibo en HTML
```bash
curl -X GET "https://api.recibos.clebc.cl/api/v1/receipts/$RECEIPT_ID/html" \
  -H "Authorization: Bearer $TOKEN" \
  -o recibo_$(date +%Y%m).html
```

### Generar Reporte de Nómina
```bash
curl -X GET "https://api.recibos.clebc.cl/api/v1/reports/payroll?period_id=$PERIOD_ID&format=xlsx" \
  -H "Authorization: Bearer $TOKEN" \
  -o nomina_$(date +%Y%m).xlsx
```

### Generar Reporte Previred (AFP)
```bash
curl -X GET "https://api.recibos.clebc.cl/api/v1/reports/afp-health?period_id=$PERIOD_ID&format=txt" \
  -H "Authorization: Bearer $TOKEN" \
  -o previred_$(date +%Y%m).txt
```

### Generar Libro de Remuneraciones (DT)
```bash
curl -X GET "https://api.recibos.clebc.cl/api/v1/reports/remuneration-book?period_id=$PERIOD_ID&format=txt" \
  -H "Authorization: Bearer $TOKEN" \
  -o libro_remuneraciones_$(date +%Y%m).txt
```

---

## 5. Portal Empleado (Self-Service)

### Ver Mis Recibos
```bash
curl -X GET "https://api.recibos.clebc.cl/api/v1/receipts?size=24" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" | jq '.items[] | {period: .period_name, net: .totals.net, status: .status}'
```

### Descargar Mi Último Recibo
```bash
curl -X GET "https://api.recibos.clebc.cl/api/v1/receipts?size=1" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" | jq -r '.items[0].pdf_url' | xargs -I {} curl -H "Authorization: Bearer $EMPLOYEE_TOKEN" "https://api.recibos.clebc.cl/api/v1{}" -o mi_recibo.pdf
```

### Configurar 2FA
```bash
# Obtener QR y secret
curl -X GET "https://api.recibos.clebc.cl/api/v1/auth/2fa/setup" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" | jq -r '.qr_code_base64' | base64 -d > qr_2fa.png

# Ver secret para entrada manual
curl -X GET "https://api.recibos.clebc.cl/api/v1/auth/2fa/setup" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" | jq -r '.secret'

# Verificar con código TOTP
curl -X POST "https://api.recibos.clebc.cl/api/v1/auth/2fa/verify" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"code":"123456","challenge_id":"'$CHALLENGE_ID'"}' | jq .
```

### Ver Códigos de Respaldo
```bash
curl -X GET "https://api.recibos.clebc.cl/api/v1/auth/2fa/backup-codes" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" | jq .
```

### Cambiar Contraseña
```bash
curl -X POST "https://api.recibos.clebc.cl/api/v1/auth/password/change" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "current_password": "Password123!",
    "new_password": "NuevoPassword123!",
    "confirm_password": "NuevoPassword123!"
  }' | jq .
```

---

## 6. Verificación de Recibos (Público)

```bash
# Verificar autenticidad de recibo
curl -X GET "https://api.recibos.clebc.cl/api/v1/receipts/verify/$RECEIPT_ID?h=sha256_hash" | jq .

# O con curl simple
curl "https://api.recibos.clebc.cl/api/v1/receipts/verify/$RECEIPT_ID?h=$(sha256sum recibo.pdf | cut -d' ' -f1)" | jq .
```

---

## 7. Webhooks (Ejemplo Recepción)

```python
# webhook_handler.py (Flask/FastAPI example)
from fastapi import FastAPI, Request, Header, HTTPException
import hmac
import hashlib
import json

app = FastAPI()
WEBHOOK_SECRET = "tu_webhook_secret"

@app.post("/webhooks/clebc")
async def clebc_webhook(
    request: Request,
    x_webhook_signature: str = Header(None),
    x_webhook_timestamp: str = Header(None),
    x_webhook_id: str = Header(None)
):
    body = await request.body()
    
    # Verificar firma
    expected_signature = hmac.new(
        WEBHOOK_SECRET.encode(),
        f"{x_webhook_timestamp}.{body.decode()}".encode(),
        hashlib.sha256
    ).hexdigest()
    
    if not hmac.compare_digest(f"sha256={expected_signature}", x_webhook_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    payload = json.loads(body)
    event_type = payload.get("event_type")
    
    print(f"Received webhook: {event_type} (ID: {x_webhook_id})")
    
    if event_type == "receipt.generated":
        receipt = payload["payload"]
        print(f"Recibo generado: {receipt['id']} para empleado {receipt['employee_name']}")
        # Procesar: notificar, archivar, etc.
    
    elif event_type == "period.closed":
        period = payload["payload"]
        print(f"Período cerrado: {period['name']}")
    
    return {"status": "ok"}
```

---

## 7. Paginación y Filtros Avanzados

```bash
# Paginación estándar
curl "https://api.recibos.clebc.cl/api/v1/employees?page=3&size=50&sort=full_name&order=asc" \
  -H "Authorization: Bearer $TOKEN" | jq '{total, page, size, pages, items: .items | length}'

# Filtros múltiples
curl "https://api.recibos.clebc.cl/api/v1/employees?department=Tecnologia&status=active&hire_date_from=2024-01-01&search=juan" \
  -H "Authorization: Bearer $TOKEN" | jq '.items[] | {name: .full_name, dept: .contract.department, hire: .hire_date}'

# Recibos con rangos
curl "https://api.recibos.clebc.cl/api/v1/receipts?period_id=$PERIOD_ID&min_net=500000&max_net=1500000&issue_date_from=2025-01-01" \
  -H "Authorization: Bearer $TOKEN" | jq '.items[] | {employee: .employee_name, net: .totals.net, date: .issue_date}'
```

---

## 8. Manejo de Errores

```bash
# Ejemplo manejo 429 (Rate Limit)
curl -X GET "https://api.recibos.clebc.cl/api/v1/employees" \
  -H "Authorization: Bearer $TOKEN" \
  -w "\nHTTP: %{http_code}\nRetry-After: %{header_retry-after}\nRemaining: %{header_x-ratelimit-remaining}\n" \
  -o /dev/null -s

# Ejemplo captura error 422
curl -X POST "https://api.recibos.clebc.cl/api/v1/employees" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"rut": "invalido", "email": "mal"}' | jq '.error | {code, message, details: .details[] | {field, message}}'
```

---

## 9. Scripts Utilitarios Completos

### Sincronizar Empleados desde CSV
```python
# sync_employees.py
import csv
import requests
import sys

API_BASE = "https://api.recibos.clebc.cl/api/v1"
TOKEN = "tu_token_aqui"

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

def create_employee(row):
    payload = {
        "rut": row["rut"],
        "full_name": row["full_name"],
        "email": row["email"],
        "phone": row.get("phone", ""),
        "address": row.get("address", ""),
        "hire_date": row["hire_date"],
        "contract": {
            "contract_type": row.get("contract_type", "indefinite"),
            "start_date": row["hire_date"],
            "position": row["position"],
            "department": row["department"],
            "work_schedule": row.get("work_schedule", "full_time"),
            "base_salary": int(row["base_salary"]),
            "afp_code": row.get("afp_code", "provida"),
            "health_code": row.get("health_code", "fonasa")
        }
    }
    
    response = requests.post(f"{API_BASE}/employees", json=payload, headers=headers)
    return response

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python sync_employees.py archivo.csv")
        sys.exit(1)
    
    with open(sys.argv[1], 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, 1):
            try:
                response = create_employee(row)
                if response.status_code == 201:
                    print(f"✅ Fila {i}: {row['full_name']} creado")
                else:
                    print(f"❌ Fila {i}: {row['full_name']} - {response.status_code}: {response.text}")
            except Exception as e:
                print(f"💥 Fila {i}: Error - {e}")
```

### Backup Recibos Mensual
```bash
#!/bin/bash
# backup_receipts.sh

TOKEN="tu_token"
PERIOD_ID="uuid-del-periodo"
OUTPUT_DIR="./backups/$(date +%Y%m)"

mkdir -p "$OUTPUT_DIR"

echo "Descargando recibos del período $PERIOD_ID..."

# Obtener lista de recibos
RECEIPTS=$(curl -s -H "Authorization: Bearer $TOKEN" \
  "https://api.recibos.clebc.cl/api/v1/receipts?period_id=$PERIOD_ID&size=1000" | jq -r '.items[].id')

for RECEIPT_ID in $RECEIPTS; do
  echo "Descargando $RECEIPT_ID..."
  curl -s -H "Authorization: Bearer $TOKEN" \
    "https://api.recibos.clebc.cl/api/v1/receipts/$RECEIPT_ID/pdf" \
    -o "$OUTPUT_DIR/recibo_$RECEIPT_ID.pdf"
done

echo "Backup completado en $OUTPUT_DIR"
ls -la "$OUTPUT_DIR"
```