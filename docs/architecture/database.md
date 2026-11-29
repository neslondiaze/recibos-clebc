# Arquitectura de Base de Datos

Diseño de la base de datos PostgreSQL para el Sistema de Recibos CLEBC.

## Diagrama Entidad-Relación

```mermaid
erDiagram
    USERS ||--o{ USER_SESSIONS : has
    USERS ||--o{ LOGIN_ATTEMPTS : tracks
    USERS ||--o{ BACKUP_CODES : owns
    USERS ||--|| EMPLOYEES : "1:1 opcional"
    
    EMPLOYEES ||--o{ CONTRACTS : has
    EMPLOYEES ||--o{ SALARY_HISTORY : tracks
    EMPLOYEES ||--o{ DOCUMENTS : owns
    EMPLOYEES ||--o{ DEPENDENTS : has
    EMPLOYEES }|--o{ RECEIPTS : receives
    
    PERIODS ||--o{ PERIOD_EMPLOYEES : includes
    PERIODS ||--o{ UPLOADS : has
    PERIODS ||--o{ RECEIPTS : generates
    
    PERIOD_EMPLOYEES ||--o{ EARNINGS : details
    PERIOD_EMPLOYEES ||--o{ DEDUCTIONS : details
    
    UPLOADS ||--o{ UPLOAD_ERRORS : logs
    
    CONCEPTS ||--o{ EARNINGS : categorizes
    CONCEPTS ||--o{ DEDUCTIONS : categorizes
    
    AUDIT_LOGS }|--|| USERS : by
```

## Esquemas y Tablas

### Esquema: `auth` (Autenticación y Usuarios)

```sql
-- Usuarios del sistema
CREATE TABLE auth.users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    email_verified BOOLEAN DEFAULT FALSE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'employee',  -- admin, hr, supervisor, employee
    is_active BOOLEAN DEFAULT TRUE,
    two_fa_enabled BOOLEAN DEFAULT FALSE,
    two_fa_secret VARCHAR(32),  -- Base32 encoded
    two_fa_enabled_at TIMESTAMPTZ,
    last_login_at TIMESTAMPTZ,
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMPTZ,
    password_changed_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX idx_users_email ON auth.users(email);
CREATE INDEX idx_users_role ON auth.users(role);
CREATE INDEX idx_users_active ON auth.users(is_active) WHERE is_active = TRUE;

-- Sesiones de usuario (refresh tokens)
CREATE TABLE auth.user_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    session_id VARCHAR(64) UNIQUE NOT NULL,  -- SHA256 hash
    refresh_token_hash VARCHAR(64) NOT NULL, -- SHA256 hash
    user_agent TEXT,
    ip_address INET,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    last_used_at TIMESTAMPTZ
);

CREATE INDEX idx_sessions_user ON auth.user_sessions(user_id);
CREATE INDEX idx_sessions_token ON auth.user_sessions(refresh_token_hash);
CREATE INDEX idx_sessions_active ON auth.user_sessions(user_id) WHERE revoked_at IS NULL;

-- Intentos de login (rate limiting, detección ataques)
CREATE TABLE auth.login_attempts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255),
    ip_address INET NOT NULL,
    user_agent TEXT,
    success BOOLEAN NOT NULL,
    failure_reason VARCHAR(100),  -- INVALID_PASSWORD, ACCOUNT_LOCKED, 2FA_FAILED
    attempted_at TIMESTAMPTZ DEFAULT NOW()
) PARTITION BY RANGE (attempted_at);

-- Particiones mensuales
CREATE TABLE auth.login_attempts_2025_01 PARTITION OF auth.login_attempts
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');
-- ... crear particiones futuras via pg_partman

CREATE INDEX idx_login_attempts_ip_time ON auth.login_attempts(ip_address, attempted_at);
CREATE INDEX idx_login_attempts_email_time ON auth.login_attempts(email, attempted_at);

-- Códigos de respaldo 2FA
CREATE TABLE auth.backup_codes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    code_hash VARCHAR(64) NOT NULL,  -- SHA256
    code_index INTEGER NOT NULL,      -- 0-9 para mostrar orden
    used_at TIMESTAMPTZ,
    used_ip INET,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_backup_codes_user_index ON auth.backup_codes(user_id, code_index);
CREATE INDEX idx_backup_codes_unused ON auth.backup_codes(user_id) WHERE used_at IS NULL;
```

### Esquema: `hr` (Recursos Humanos - Empleados)

```sql
-- Empleados
CREATE TABLE hr.employees (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID UNIQUE REFERENCES auth.users(id) ON DELETE SET NULL,
    rut VARCHAR(12) UNIQUE NOT NULL,           -- 12.345.678-9
    rut_clean BIGINT UNIQUE NOT NULL,          -- 12345678
    rut_dv CHAR(1) NOT NULL,                   -- 9
    first_names VARCHAR(100) NOT NULL,
    last_name_paternal VARCHAR(100) NOT NULL,
    last_name_maternal VARCHAR(100),
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    address TEXT,
    birth_date DATE,
    nationality VARCHAR(50) DEFAULT 'Chilena',
    gender VARCHAR(20),
    marital_status VARCHAR(20),
    emergency_contact JSONB,  -- {name, phone, relationship}
    bank_account JSONB,       -- {bank, type, number, email}
    hire_date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'active',  -- active, inactive, on_leave, terminated
    termination_date DATE,
    termination_reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX idx_employees_rut ON hr.employees(rut);
CREATE INDEX idx_employees_email ON hr.employees(email);
CREATE INDEX idx_employees_status ON hr.employees(status) WHERE status = 'active';
CREATE INDEX idx_employees_hire_date ON hr.employees(hire_date);

-- Contratos
CREATE TABLE hr.contracts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id UUID NOT NULL REFERENCES hr.employees(id) ON DELETE CASCADE,
    contract_type VARCHAR(20) NOT NULL,  -- indefinite, fixed_term, honorarios, practice
    start_date DATE NOT NULL,
    end_date DATE,  -- NULL para indefinido
    renewal_date DATE,  -- Para aviso renovación
    position VARCHAR(100) NOT NULL,
    department VARCHAR(100) NOT NULL,
    cost_center VARCHAR(50),
    work_schedule VARCHAR(20) DEFAULT 'full_time',  -- full_time, part_time, shifts
    weekly_hours INTEGER DEFAULT 45,
    afp_code VARCHAR(20),  -- Código AFP (provida, habitat, etc.)
    afp_rate DECIMAL(5,4), -- 0.1000 = 10%
    health_code VARCHAR(20),  -- fonasa, isapre_code
    health_rate DECIMAL(5,4), -- 0.0700 = 7%
    unemployment_insurance BOOLEAN DEFAULT TRUE,
    base_salary INTEGER NOT NULL,  -- CLP sin decimales
    salary_currency VARCHAR(3) DEFAULT 'CLP',
    salary_frequency VARCHAR(20) DEFAULT 'monthly',
    colacion_amount INTEGER DEFAULT 45000,
    movilizacion_amount INTEGER DEFAULT 35000,
    other_benefits JSONB,  -- Bonos fijos, etc.
    notes TEXT,
    signed_at TIMESTAMPTZ,
    signed_by UUID REFERENCES auth.users(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX idx_contracts_employee ON hr.contracts(employee_id);
CREATE INDEX idx_contracts_dates ON hr.contracts(start_date, end_date);
CREATE INDEX idx_contracts_active ON hr.contracts(employee_id) WHERE end_date IS NULL OR end_date > NOW();

-- Historial salarial
CREATE TABLE hr.salary_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id UUID NOT NULL REFERENCES hr.employees(id) ON DELETE CASCADE,
    contract_id UUID REFERENCES hr.contracts(id) ON DELETE SET NULL,
    change_type VARCHAR(30) NOT NULL,  -- promotion, adjustment, bonus, legal
    previous_base INTEGER,
    new_base INTEGER NOT NULL,
    previous_colacion INTEGER,
    new_colacion INTEGER,
    previous_movilizacion INTEGER,
    new_movilizacion INTEGER,
    effective_date DATE NOT NULL,
    authorized_by UUID REFERENCES auth.users(id),
    authorization_ref VARCHAR(100),  -- N° decreto, resolución, etc.
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_salary_history_employee ON hr.salary_history(employee_id, effective_date DESC);

-- Documentos del empleado
CREATE TABLE hr.documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id UUID NOT NULL REFERENCES hr.employees(id) ON DELETE CASCADE,
    document_type VARCHAR(50) NOT NULL,  -- contract, annex, certificate, id_copy, degree
    title VARCHAR(255) NOT NULL,
    description TEXT,
    file_name VARCHAR(255) NOT NULL,
    file_size BIGINT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    s3_key VARCHAR(500) NOT NULL,
    s3_bucket VARCHAR(100) NOT NULL,
    uploaded_by UUID REFERENCES auth.users(id),
    expires_at DATE,  -- Para certificados con vigencia
    is_confidential BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX idx_documents_employee ON hr.documents(employee_id, document_type);

-- Cargas familiares
CREATE TABLE hr.dependents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id UUID NOT NULL REFERENCES hr.employees(id) ON DELETE CASCADE,
    full_name VARCHAR(200) NOT NULL,
    rut VARCHAR(12),
    birth_date DATE NOT NULL,
    relationship VARCHAR(30) NOT NULL,  -- spouse, child, parent, other
    is_dependent_health BOOLEAN DEFAULT TRUE,
    is_dependent_tax BOOLEAN DEFAULT TRUE,
    certificate_s3_key VARCHAR(500),  -- Certificado nacimiento/matrimonio
    valid_from DATE,
    valid_until DATE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_dependents_employee ON hr.dependents(employee_id);
```

### Esquema: `payroll` (Nómina y Recibos)

```sql
-- Períodos de nómina
CREATE TABLE payroll.periods (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,  -- "Enero 2025"
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,  -- 1-12
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    payment_date DATE NOT NULL,
    cutoff_date DATE NOT NULL,  -- Fecha corte para cambios
    status VARCHAR(20) DEFAULT 'draft',  -- draft, open, validating, closed, paid, voided
    responsible_id UUID REFERENCES auth.users(id),
    total_employees INTEGER DEFAULT 0,
    total_gross BIGINT DEFAULT 0,
    total_deductions BIGINT DEFAULT 0,
    total_net BIGINT DEFAULT 0,
    notes TEXT,
    opened_at TIMESTAMPTZ,
    closed_at TIMESTAMPTZ,
    paid_at TIMESTAMPTZ,
    voided_at TIMESTAMPTZ,
    voided_by UUID REFERENCES auth.users(id),
    void_reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (year, month)
);

CREATE INDEX idx_periods_status ON payroll.periods(status);
CREATE INDEX idx_periods_dates ON payroll.periods(year, month);

-- Empleados en período (snapshot)
CREATE TABLE payroll.period_employees (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    period_id UUID NOT NULL REFERENCES payroll.periods(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL REFERENCES hr.employees(id) ON DELETE CASCADE,
    contract_id UUID NOT NULL REFERENCES hr.contracts(id) ON DELETE CASCADE,
    department VARCHAR(100) NOT NULL,
    position VARCHAR(100) NOT NULL,
    base_salary INTEGER NOT NULL,
    colacion_amount INTEGER NOT NULL,
    movilizacion_amount INTEGER NOT NULL,
    days_worked INTEGER DEFAULT 30,
    worked_hours DECIMAL(5,2) DEFAULT 180.00,
    overtime_hours DECIMAL(5,2) DEFAULT 0,
    status VARCHAR(20) DEFAULT 'active',  -- active, excluded, terminated
    exclusion_reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (period_id, employee_id)
);

CREATE INDEX idx_period_employees_period ON payroll.period_employees(period_id);
CREATE INDEX idx_period_employees_employee ON payroll.period_employees(employee_id);

-- Haberes (earnings) por empleado-período
CREATE TABLE payroll.earnings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    period_employee_id UUID NOT NULL REFERENCES payroll.period_employees(id) ON DELETE CASCADE,
    concept_code VARCHAR(20) NOT NULL REFERENCES payroll.concepts(code),
    amount BIGINT NOT NULL,  -- CLP
    quantity DECIMAL(10,4),  -- Horas, días, unidades
    unit_rate BIGINT,        -- Valor unitario si aplica
    formula TEXT,            -- Fórmula usada para cálculo
    metadata JSONB,          -- Datos extra (rate, factor, etc.)
    is_taxable BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_earnings_period_emp ON payroll.earnings(period_employee_id);

-- Descuentos (deductions) por empleado-período
CREATE TABLE payroll.deductions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    period_employee_id UUID NOT NULL REFERENCES payroll.period_employees(id) ON DELETE CASCADE,
    concept_code VARCHAR(20) NOT NULL REFERENCES payroll.concepts(code),
    amount BIGINT NOT NULL,  -- CLP
    base_amount BIGINT,      -- Base de cálculo
    rate DECIMAL(5,4),       -- Tasa aplicada
    formula TEXT,
    metadata JSONB,
    is_legal BOOLEAN NOT NULL,  -- true: AFP, salud, impuesto; false: voluntarios
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_deductions_period_emp ON payroll.deductions(period_employee_id);

-- Recibos generados
CREATE TABLE payroll.receipts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    period_id UUID NOT NULL REFERENCES payroll.periods(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL REFERENCES hr.employees(id) ON DELETE CASCADE,
    period_employee_id UUID NOT NULL REFERENCES payroll.period_employees(id) ON DELETE CASCADE,
    issue_date DATE NOT NULL,
    payment_date DATE NOT NULL,
    days_worked INTEGER NOT NULL,
    earnings JSONB NOT NULL,      -- {concept_code: amount}
    deductions JSONB NOT NULL,    -- {concept_code: amount}
    totals JSONB NOT NULL,        -- {gross, taxable, non_taxable, deductions, net}
    status VARCHAR(20) DEFAULT 'draft',  -- draft, paid, pending, rejected, voided
    s3_key VARCHAR(500) NOT NULL,
    s3_bucket VARCHAR(100) NOT NULL DEFAULT 'clebc-receipts',
    verification_hash VARCHAR(64) NOT NULL,  -- SHA256
    verification_code VARCHAR(16) GENERATED ALWAYS AS (substring(verification_hash FROM 1 FOR 16)) STORED,
    pdf_generated_at TIMESTAMPTZ,
    email_sent_at TIMESTAMPTZ,
    downloaded_at TIMESTAMPTZ,
    downloaded_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (period_id, employee_id)
) PARTITION BY RANGE (issue_date);

-- Particiones mensuales
CREATE TABLE payroll.receipts_2025_01 PARTITION OF payroll.receipts
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

CREATE INDEX idx_receipts_period ON payroll.receipts(period_id);
CREATE INDEX idx_receipts_employee ON payroll.receipts(employee_id);
CREATE INDEX idx_receipts_status ON payroll.receipts(status);
CREATE INDEX idx_receipts_hash ON payroll.receipts(verification_hash);

-- Conceptos remuneracionales (catálogo)
CREATE TABLE payroll.concepts (
    code VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    concept_type VARCHAR(20) NOT NULL,  -- earning, deduction
    taxable BOOLEAN NOT NULL DEFAULT TRUE,
    is_legal BOOLEAN NOT NULL DEFAULT FALSE,  -- Descuentos legales
    display_order INTEGER DEFAULT 0,
    formula TEXT,  -- Expresión Python evaluable
    max_amount BIGINT,  -- Tope legal (UF, CLP)
    max_formula TEXT,  -- Para topes variables (UF)
    parameters JSONB,  -- Parámetros configurables
    afp_applicable BOOLEAN DEFAULT TRUE,
    health_applicable BOOLEAN DEFAULT TRUE,
    tax_applicable BOOLEAN DEFAULT TRUE,
    unemployment_applicable BOOLEAN DEFAULT TRUE,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Cargas masivas
CREATE TABLE payroll.uploads (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    period_id UUID NOT NULL REFERENCES payroll.periods(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    file_size BIGINT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    s3_key VARCHAR(500) NOT NULL,
    s3_bucket VARCHAR(100) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',  -- pending, validating, preview, confirmed, failed
    total_rows INTEGER DEFAULT 0,
    valid_rows INTEGER DEFAULT 0,
    error_rows INTEGER DEFAULT 0,
    warning_rows INTEGER DEFAULT 0,
    preview_data JSONB,  -- Primeras 100 filas para preview
    uploaded_by UUID REFERENCES auth.users(id),
    confirmed_by UUID REFERENCES auth.users(id),
    confirmed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_uploads_period ON payroll.uploads(period_id);
CREATE INDEX idx_uploads_status ON payroll.uploads(status);

-- Errores de validación de cargas
CREATE TABLE payroll.upload_errors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    upload_id UUID NOT NULL REFERENCES payroll.uploads(id) ON DELETE CASCADE,
    row_number INTEGER NOT NULL,
    field VARCHAR(50),
    code VARCHAR(50) NOT NULL,  -- INVALID_RUT, NEGATIVE_AMOUNT, EXCEEDS_LEGAL_MAX, etc.
    message TEXT NOT NULL,
    severity VARCHAR(10) DEFAULT 'error',  -- error, warning
    raw_data JSONB,
    suggestion TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_upload_errors_upload ON payroll.upload_errors(upload_id);
```

### Esquema: `config` (Configuración del Sistema)

```sql
-- Parámetros generales
CREATE TABLE config.parameters (
    key VARCHAR(100) PRIMARY KEY,
    value JSONB NOT NULL,
    description TEXT,
    value_type VARCHAR(20) NOT NULL,  -- string, integer, decimal, boolean, json, list
    validation_regex VARCHAR(500),
    allowed_values JSONB,  -- Para enums
    requires_restart BOOLEAN DEFAULT FALSE,
    is_sensitive BOOLEAN DEFAULT FALSE,  -- No mostrar en UI
    category VARCHAR(50),  -- company, legal, payroll, email, storage
    updated_by UUID REFERENCES auth.users(id),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- AFPs disponibles
CREATE TABLE config.afp_list (
    code VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    rate DECIMAL(5,4) NOT NULL,  -- 0.1000 = 10%
    sence_code VARCHAR(10),
    website VARCHAR(200),
    active BOOLEAN DEFAULT TRUE,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Isapres / Fonasa
CREATE TABLE config.health_list (
    code VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(20) NOT NULL,  -- fonasa, isapre
    rate DECIMAL(5,4) NOT NULL,  -- 0.0700 = 7%
    plan_type VARCHAR(20),  -- A, B, C, D (Fonasa)
    active BOOLEAN DEFAULT TRUE,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Tramos impuesto única (anual)
CREATE TABLE config.tax_brackets (
    id SERIAL PRIMARY KEY,
    year INTEGER NOT NULL,
    bracket_order INTEGER NOT NULL,
    from_utm DECIMAL(10,2) NOT NULL,
    to_utm DECIMAL(10,2),  -- NULL = infinito
    factor DECIMAL(5,4) NOT NULL,
    deduction_utm DECIMAL(10,2) NOT NULL,
    UNIQUE (year, bracket_order)
);

-- Valor UF/UTM histórico
CREATE TABLE config.uf_utm_values (
    date DATE PRIMARY KEY,
    uf_value DECIMAL(10,2) NOT NULL,
    utm_value DECIMAL(10,2) NOT NULL,
    source VARCHAR(50) DEFAULT 'SII',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_uf_utm_date ON config.uf_utm_values(date DESC);
```

### Esquema: `audit` (Auditoría)

```sql
-- Log de auditoría
CREATE TABLE audit.audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    session_id UUID REFERENCES auth.user_sessions(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,  -- CREATE, UPDATE, DELETE, LOGIN, LOGOUT, EXPORT, VIEW
    entity_type VARCHAR(50) NOT NULL,  -- employee, period, receipt, upload, config
    entity_id UUID,
    entity_repr VARCHAR(200),  -- Representación legible
    old_values JSONB,
    new_values JSONB,
    changed_fields TEXT[],
    ip_address INET,
    user_agent TEXT,
    request_id UUID,  -- Para correlacionar requests
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
) PARTITION BY RANGE (created_at);

-- Particiones mensuales
CREATE TABLE audit.audit_logs_2025_01 PARTITION OF audit.audit_logs
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

CREATE INDEX idx_audit_user_time ON audit.audit_logs(user_id, created_at DESC);
CREATE INDEX idx_audit_entity ON audit.audit_logs(entity_type, entity_id, created_at DESC);
CREATE INDEX idx_audit_action ON audit.audit_logs(action, created_at DESC);
CREATE INDEX idx_audit_request ON audit.audit_logs(request_id);

-- Eventos de webhook (para reintentos)
CREATE TABLE audit.webhook_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    event_type VARCHAR(100) NOT NULL,  -- receipt.generated, period.closed, etc.
    payload JSONB NOT NULL,
    target_url VARCHAR(500) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',  -- pending, sent, failed, dead
    attempts INTEGER DEFAULT 0,
    last_attempt_at TIMESTAMPTZ,
    next_retry_at TIMESTAMPTZ,
    last_response_status INTEGER,
    last_response_body TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    sent_at TIMESTAMPTZ
);

CREATE INDEX idx_webhook_pending ON audit.webhook_events(status, next_retry_at) WHERE status IN ('pending', 'failed');
```

---

## Funciones y Triggers

### Trigger: Updated At

```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Aplicar a todas las tablas con updated_at
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON auth.users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
-- ... repetir para cada tabla
```

### Trigger: Audit Log Automático

```sql
CREATE OR REPLACE FUNCTION audit_trigger_function()
RETURNS TRIGGER AS $$
DECLARE
    v_old JSONB;
    v_new JSONB;
    v_changed TEXT[];
BEGIN
    -- Solo para UPDATE
    IF TG_OP = 'UPDATE' THEN
        v_old := to_jsonb(OLD) - 'updated_at';
        v_new := to_jsonb(NEW) - 'updated_at';
        v_changed := ARRAY(
            SELECT key FROM jsonb_each_text(v_new)
            WHERE value IS DISTINCT FROM (v_old->key)
        );
        
        IF array_length(v_changed, 1) > 0 THEN
            INSERT INTO audit.audit_logs (
                user_id, action, entity_type, entity_id, entity_repr,
                old_values, new_values, changed_fields,
                ip_address, request_id
            ) VALUES (
                current_setting('app.current_user_id', true)::UUID,
                'UPDATE',
                TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME,
                COALESCE(NEW.id, OLD.id),
                COALESCE(NEW.full_name, NEW.name, NEW.email, NEW.code, NEW.id::TEXT),
                v_old, v_new, v_changed,
                current_setting('app.client_ip', true)::INET,
                current_setting('app.request_id', true)::UUID
            );
        END IF;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Aplicar a tablas críticas
CREATE TRIGGER audit_employees AFTER UPDATE ON hr.employees
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();
CREATE TRIGGER audit_contracts AFTER UPDATE ON hr.contracts
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();
CREATE TRIGGER audit_periods AFTER UPDATE ON payroll.periods
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();
CREATE TRIGGER audit_receipts AFTER UPDATE ON payroll.receipts
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();
```

### Función: Validar RUT Chileno

```sql
CREATE OR REPLACE FUNCTION validate_chilean_rut(rut TEXT)
RETURNS BOOLEAN AS $$
DECLARE
    clean_rut TEXT;
    body TEXT;
    dv CHAR(1);
    sum INTEGER := 0;
    multiplier INTEGER := 2;
    calculated_dv CHAR(1);
BEGIN
    -- Limpiar: solo números y K/k
    clean_rut := regexp_replace(rut, '[^0-9kK]', '', 'g');
    
    IF length(clean_rut) < 2 THEN
        RETURN FALSE;
    END IF;
    
    body := substring(clean_rut FROM 1 FOR length(clean_rut) - 1);
    dv := upper(substring(clean_rut FROM length(clean_rut) FOR 1));
    
    -- Calcular dígito verificador
    FOR i IN REVERSE 1..length(body) LOOP
        sum := sum + (substring(body FROM i FOR 1)::INTEGER * multiplier);
        multiplier := multiplier + 1;
        IF multiplier > 7 THEN multiplier := 2; END IF;
    END LOOP;
    
    calculated_dv := CASE (11 - (sum % 11))
        WHEN 11 THEN '0'
        WHEN 10 THEN 'K'
        ELSE (11 - (sum % 11))::TEXT
    END;
    
    RETURN dv = calculated_dv;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Constraint en employees
ALTER TABLE hr.employees ADD CONSTRAINT chk_rut_valid 
    CHECK (validate_chilean_rut(rut));
```

### Función: Calcular Impuesto Única

```sql
CREATE OR REPLACE FUNCTION calculate_tax_single(taxable_annual BIGINT, tax_year INTEGER)
RETURNS BIGINT AS $$
DECLARE
    tax_utm DECIMAL(15,2);
    bracket RECORD;
    tax BIGINT := 0;
    remaining_utm DECIMAL(15,2);
BEGIN
    -- Convertir CLP a UTM (valor UTM del año)
    SELECT utm_value INTO tax_utm FROM config.uf_utm_values 
    WHERE date = (SELECT MAX(date) FROM config.uf_utm_values WHERE date <= MAKE_DATE(tax_year, 1, 1));
    
    remaining_utm := taxable_annual / tax_utm;
    
    FOR bracket IN SELECT * FROM config.tax_brackets WHERE year = tax_year ORDER BY bracket_order LOOP
        DECLARE bracket_max DECIMAL(15,2);
        BEGIN
            bracket_max := COALESCE(bracket.to_utm, remaining_utm);
            
            IF remaining_utm <= bracket.from_utm THEN
                EXIT;
            END IF;
            
            DECLARE taxable_in_bracket DECIMAL(15,2);
            taxable_in_bracket := LEAST(remaining_utm, bracket_max) - bracket.from_utm;
            
            tax := tax + ROUND(taxable_in_bracket * bracket.factor * tax_utm);
            remaining_utm := remaining_utm - taxable_in_bracket;
            
            IF remaining_utm <= bracket.from_utm THEN
                EXIT;
            END IF;
        END;
    END LOOP;
    
    RETURN GREATEST(tax, 0);
END;
$$ LANGUAGE plpgsql;
```

---

## Índices de Rendimiento

```sql
-- Índices compuestos para queries frecuentes
CREATE INDEX idx_receipts_emp_period ON payroll.receipts(employee_id, period_id);
CREATE INDEX idx_period_emp_dept ON payroll.period_employees(period_id, department);
CREATE INDEX idx_earnings_concept ON payroll.earnings(concept_code, period_employee_id);
CREATE INDEX idx_deductions_concept ON payroll.deductions(concept_code, period_employee_id);

-- Índices parciales para estados activos
CREATE INDEX idx_employees_active_dept ON hr.employees(department) WHERE status = 'active';
CREATE INDEX idx_contracts_active ON hr.contracts(employee_id) WHERE end_date IS NULL OR end_date > NOW();

-- Índice para búsqueda texto completo empleados
ALTER TABLE hr.employees ADD COLUMN search_vector tsvector 
    GENERATED ALWAYS AS (
        to_tsvector('spanish', 
            coalesce(first_names, '') || ' ' || 
            coalesce(last_name_paternal, '') || ' ' || 
            coalesce(last_name_maternal, '') || ' ' || 
            coalesce(rut, '') || ' ' || 
            coalesce(email, '')
        )
    ) STORED;

CREATE INDEX idx_employees_search ON hr.employees USING GIN(search_vector);
```

---

## Migraciones (Alembic)

```bash
# Crear migración
docker-compose exec backend alembic revision --autogenerate -m "descripcion_cambio"

# Aplicar migraciones
docker-compose exec backend alembic upgrade head

# Rollback
docker-compose exec backend alembic downgrade -1

# Ver historial
docker-compose exec backend alembic history --verbose

# Ver estado actual
docker-compose exec backend alembic current
```

### Convenciones de Naming

| Objeto | Convención | Ejemplo |
|--------|------------|---------|
| Tablas | snake_case plural | `period_employees` |
| Columnas | snake_case | `base_salary` |
| PK | `id` UUID | `id UUID PRIMARY KEY` |
| FK | `{tabla}_id` | `employee_id` |
| Índices | `idx_{tabla}_{columnas}` | `idx_employees_dept_status` |
| Constraints | `chk_{tabla}_{regla}` | `chk_rut_valid` |
| Particiones | `{tabla}_{año}_{mes}` | `receipts_2025_01` |
| Secuencias | `{tabla}_{col}_seq` | (SERIAL automático) |

---

## Backup y Recovery

### pg_dump (Lógico)

```bash
# Backup completo
pg_dump -h localhost -U clebc_user -d recibos_clebc \
  --format=custom --compress=9 --no-owner --no-privileges \
  --file=backup_$(date +%F_%H%M).dump

# Solo datos (sin schema)
pg_dump -h localhost -U clebc_user -d recibos_clebc \
  --data-only --table=payroll.receipts \
  --where="issue_date >= '2025-01-01'" \
  --file=receipts_2025.dump
```

### pgBackRest (Físico + Incremental)

```ini
# /etc/pgbackrest/pgbackrest.conf
[demo]
db-path=/var/lib/postgresql/15/main

[global]
repo1-path=/backups
repo1-retention-full=30
repo1-retention-diff=7
repo1-retention-archive=90
compress-type=lz4
compress-level=3
process-max=4
```

```bash
# Backup completo
pgbackrest --stanza=demo backup --type=full

# Backup incremental
pgbackrest --stanza=demo backup --type=incr

# Restaurar
pgbackrest --stanza=demo restore --delta --target-timestamp="2025-01-15 10:30:00"
```

### Point-in-Time Recovery (PITR)

```bash
# Con WAL-G / pgBackRest
# 1. Restaurar base backup
# 2. Aplicar WALs hasta timestamp objetivo
# 3. Promover réplica
```

---

## Monitoreo de BD

### Queries Útiles

```sql
-- Tamaño de tablas
SELECT schemaname, tablename, 
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as total_size,
    pg_size_pretty(pg_relation_size(schemaname||'.'||tablename)) as table_size
FROM pg_tables WHERE schemaname IN ('auth', 'hr', 'payroll', 'config', 'audit')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Índices no usados
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes 
WHERE idx_scan = 0 AND schemaname IN ('auth', 'hr', 'payroll', 'config', 'audit')
ORDER BY pg_relation_size(indexrelid) DESC;

-- Queries lentas
SELECT query, calls, mean_exec_time, total_exec_time
FROM pg_stat_statements 
WHERE mean_exec_time > 100
ORDER BY mean_exec_time DESC LIMIT 20;

-- Bloqueos
SELECT pid, usename, application_name, client_addr, state, 
    query_start, now() - query_start as duration, query
FROM pg_stat_activity 
WHERE state = 'active' AND pid <> pg_backend_pid()
ORDER BY query_start;

-- Replicación (standby)
SELECT client_addr, state, sync_state, 
    pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) as lag_bytes,
    pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)) as lag
FROM pg_stat_replication;
```