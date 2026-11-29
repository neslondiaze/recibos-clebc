import { useState } from 'react'
import { Shield, CheckCircle, Loader2, AlertCircle, AlertTriangle, Download, Eye, EyeOff, Key, MoreVertical, ChevronLeft, ChevronRight, Users, Database, TrendingUp, FileText, UserX, Briefcase, Upload, QrCode, Printer, Clock, XCircle } from 'lucide-react'
import { clsx } from 'clsx'
import { QRCodeDisplay, QRCodeDisplayCompact } from '../components/ui/QRCodeDisplay'
import { BackupCodes, BackupCodesCompact } from '../components/ui/BackupCodes'

// Mock data for testing
const MOCK_QR_BASE64 = 'iVBORw0KGgoAAAANSUhEUgAAAQAAAAEAAQMAAABmvDOLAAAAA1BMVEX///+nxBvIAAAAAnRSTlMAgJsrThgAAAAfSURBVHgB7cExAQAAAMKg9U9tCU+gYQABxQIDFQAAAABJRU5ErkJggg=='
const MOCK_SECRET = 'JBSWY3DPEHPK3PXP'
const MOCK_BACKUP_CODES = [
  'A1B2-C3D4', 'E5F6-G7H8', 'I9J0-K1L2', 'M3N4-O5P6', 'Q7R8-S9T0',
  'U1V2-W3X4', 'Y5Z6-A7B8', 'C9D0-E1F2', 'G3H4-I5J6', 'K7L8-M9N0',
]

const ESTADOS = ['borrador', 'generado', 'entregado', 'anulado'] as const
type Estado = typeof ESTADOS[number]

const ESTADO_LABELS: Record<Estado, string> = {
  borrador: 'Borrador',
  generado: 'Generado',
  entregado: 'Entregado',
  anulado: 'Anulado',
}

const ESTADO_BADGES: Record<Estado, string> = {
  borrador: 'badge-warning',
  generado: 'badge-info',
  entregado: 'badge-success',
  anulado: 'badge-error',
}

export default function TestComponents() {
  const [activeSection, setActiveSection] = useState<string>('buttons')
  const [copiedSecret, setCopiedSecret] = useState(false)
  const [totpCode, setTotpCode] = useState('')
  const [showTotp, setShowTotp] = useState(false)
  const [dropdownOpen, setDropdownOpen] = useState<number | null>(null)
  const [activeTab, setActiveTab] = useState<'tab1' | 'tab2' | 'tab3'>('tab1')

  const sections = [
    { id: 'buttons', label: 'Botones', icon: Shield },
    { id: 'inputs', label: 'Inputs & Formularios', icon: FileText },
    { id: 'badges', label: 'Badges & Estados', icon: CheckCircle },
    { id: 'qr', label: 'QR Code Display', icon: QrCode },
    { id: 'backup', label: 'Backup Codes', icon: Key },
    { id: 'tables', label: 'Tablas & Dropdowns', icon: Users },
    { id: 'tabs', label: 'Tabs', icon: Database },
    { id: 'cards', label: 'Cards & Stats', icon: TrendingUp },
    { id: 'modals', label: 'Modals & Alerts', icon: AlertCircle },
    { id: 'pagination', label: 'Paginación', icon: ChevronRight },
    { id: '2fa-flow', label: 'Flujo 2FA Completo', icon: Shield },
  ]

  const copySecret = async () => {
    await navigator.clipboard.writeText(MOCK_SECRET)
    setCopiedSecret(true)
    setTimeout(() => setCopiedSecret(false), 2000)
  }

  const handleTotpChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value.replace(/\D/g, '').slice(0, 6)
    setTotpCode(value)
  }

  return (
    <div className="main-content">
      <div className="mb-6">
        <h1 className="page-title">Test Components - Showcase UI</h1>
        <p className="page-subtitle">Catálogo de todos los componentes UI del sistema para validación visual y testing</p>
      </div>

      <div className="grid lg:grid-cols-4 gap-6">
        {/* Sidebar Navigation */}
        <div className="lg:col-span-1">
          <div className="card sticky top-24">
            <div className="card-header">
              <h3 className="font-semibold text-clebc-text">Componentes</h3>
            </div>
            <div className="card-body p-2 space-y-1">
              {sections.map((section) => (
                <button
                  key={section.id}
                  onClick={() => setActiveSection(section.id)}
                  className={clsx(
                    'w-full text-left px-3 py-2 rounded-lg text-sm font-medium transition-colors flex items-center gap-2',
                    activeSection === section.id
                      ? 'bg-clebc-primary text-white'
                      : 'text-clebc-text-secondary hover:bg-clebc-background'
                  )}
                >
                  <section.icon className="w-4 h-4" aria-hidden="true" />
                  {section.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Content Area */}
        <div className="lg:col-span-3 space-y-6">
          {/* 1. BOTONES */}
          {activeSection === 'buttons' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">Botones</h2>
              </div>
              <div className="card-body space-y-6">
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Variantes principales</h3>
                  <div className="flex flex-wrap gap-3">
                    <button className="btn btn-primary"><Shield className="w-4 h-4" /> Primary</button>
                    <button className="btn btn-secondary"><Shield className="w-4 h-4" /> Secondary</button>
                    <button className="btn btn-outline"><Shield className="w-4 h-4" /> Outline</button>
                    <button className="btn btn-ghost"><Shield className="w-4 h-4" /> Ghost</button>
                    <button className="btn btn-danger"><AlertCircle className="w-4 h-4" /> Danger</button>
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Tamaños</h3>
                  <div className="flex flex-wrap items-center gap-3">
                    <button className="btn btn-primary btn-sm">Small</button>
                    <button className="btn btn-primary">Default</button>
                    <button className="btn btn-primary btn-lg">Large</button>
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Estados</h3>
                  <div className="flex flex-wrap gap-3">
                    <button className="btn btn-primary" disabled>Disabled</button>
                    <button className="btn btn-primary" aria-busy="true"><Loader2 className="w-4 h-4 animate-spin" /> Loading</button>
                    <button className="btn btn-primary"><CheckCircle className="w-4 h-4" /> Success</button>
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Con iconos</h3>
                  <div className="flex flex-wrap gap-3">
                    <button className="btn btn-primary"><Download className="w-4 h-4" /> Descargar</button>
                    <button className="btn btn-outline"><Eye className="w-4 h-4" /> Ver</button>
                    <button className="btn btn-ghost"><Printer className="w-4 h-4" /> Imprimir</button>
                    <button className="btn btn-danger"><AlertCircle className="w-4 h-4" /> Eliminar</button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 2. INPUTS & FORMULARIOS */}
          {activeSection === 'inputs' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">Inputs & Formularios</h2>
              </div>
              <div className="card-body space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="space-y-4">
                    <h3 className="font-medium text-clebc-text">Inputs básicos</h3>
                    <div className="form-group">
                      <label htmlFor="test_text" className="label">Texto</label>
                      <input type="text" id="test_text" className="input" placeholder="Ingresa texto..." />
                    </div>
                    <div className="form-group">
                      <label htmlFor="test_email" className="label">Email</label>
                      <input type="email" id="test_email" className="input" placeholder="usuario@ejemplo.com" />
                    </div>
                    <div className="form-group">
                      <label htmlFor="test_password" className="label">Contraseña</label>
                      <div className="relative">
                        <input type="password" id="test_password" className="input pr-12" placeholder="••••••••" />
                        <button type="button" className="absolute right-3 top-1/2 -translate-y-1/2 text-clebc-text-secondary hover:text-clebc-text">
                          <Eye className="w-5 h-5" />
                        </button>
                      </div>
                    </div>
                    <div className="form-group">
                      <label htmlFor="test_number" className="label">Número</label>
                      <input type="number" id="test_number" className="input" placeholder="12345" />
                    </div>
                  </div>
                  <div className="space-y-4">
                    <h3 className="font-medium text-clebc-text">Estados y validación</h3>
                    <div className="form-group">
                      <label htmlFor="test_error" className="label">Con error</label>
                      <input type="text" id="test_error" className="input input-error" value="Valor inválido" />
                      <p className="text-sm text-clebc-error">Este campo es obligatorio</p>
                    </div>
                    <div className="form-group">
                      <label htmlFor="test_disabled" className="label">Deshabilitado</label>
                      <input type="text" id="test_disabled" className="input" value="No editable" disabled />
                    </div>
                    <div className="form-group">
                      <label htmlFor="test_readonly" className="label">Solo lectura</label>
                      <input type="text" id="test_readonly" className="input bg-clebc-background" value="Solo lectura" readOnly />
                    </div>
                    <div className="form-group">
                      <label htmlFor="test_success" className="label">Valido (con check)</label>
                      <div className="relative">
                        <input type="text" id="test_success" className="input pr-12" value="Correcto" />
                        <CheckCircle className="absolute right-3 top-1/2 -translate-y-1/2 w-5 h-5 text-green-500" />
                      </div>
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Select & Textarea</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="form-group">
                      <label htmlFor="test_select" className="label">Select</label>
                      <select id="test_select" className="input">
                        <option value="">Selecciona...</option>
                        <option value="1">Opción 1</option>
                        <option value="2">Opción 2</option>
                        <option value="3">Opción 3</option>
                      </select>
                    </div>
                    <div className="form-group">
                      <label htmlFor="test_textarea" className="label">Textarea</label>
                      <textarea id="test_textarea" className="input min-h-[100px] resize-y" placeholder="Escribe aquí..." />
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Input TOTP (6 dígitos) - Auto-submit</h3>
                  <div className="form-group">
                    <label htmlFor="totp_test" className="label visually-hidden">Código 2FA</label>
                    <div className="relative max-w-xs">
                      <input
                        type={showTotp ? 'text' : 'password'}
                        id="totp_test"
                        value={totpCode}
                        onChange={handleTotpChange}
                        className={clsx('input text-center tracking-widest text-2xl py-4 pr-12', totpCode.length === 6 && 'border-green-400')}
                        placeholder="• • • • • •"
                        maxLength={6}
                        autoComplete="one-time-code"
                        onKeyDown={(e) => {
                          if (!/[0-9]/.test(e.key) && !['Backspace', 'Delete', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.key)) {
                            e.preventDefault()
                          }
                        }}
                      />
                      <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-2">
                        <button type="button" onClick={() => setShowTotp(!showTotp)} className="text-clebc-text-secondary hover:text-clebc-text">
                          {showTotp ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                        </button>
                        {totpCode.length === 6 && <CheckCircle className="w-5 h-5 text-green-500" />}
                      </div>
                    </div>
                    <p className="text-xs text-clebc-text-secondary text-center mt-1">Escribe 6 dígitos - auto-submit al completar</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 3. BADGES & ESTADOS */}
          {activeSection === 'badges' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">Badges & Estados</h2>
              </div>
              <div className="card-body space-y-6">
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Estados de recibos</h3>
                  <div className="flex flex-wrap gap-3">
                    {ESTADOS.map((estado) => (
                      <span key={estado} className={clsx('badge flex items-center gap-1.5', ESTADO_BADGES[estado])}>
                        {estado === 'borrador' && <Clock className="w-3 h-3" />}
                        {estado === 'generado' && <FileText className="w-3 h-3" />}
                        {estado === 'entregado' && <CheckCircle className="w-3 h-3" />}
                        {estado === 'anulado' && <XCircle className="w-3 h-3" />}
                        {ESTADO_LABELS[estado]}
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Roles de usuario</h3>
                  <div className="flex flex-wrap gap-3">
                    <span className={clsx('badge', 'bg-red-100 text-red-700')}>Administrador</span>
                    <span className={clsx('badge', 'bg-blue-100 text-blue-700')}>Recursos Humanos</span>
                    <span className={clsx('badge', 'bg-clebc-primary/10 text-clebc-primary')}>Empleado</span>
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Estados genéricos</h3>
                  <div className="flex flex-wrap gap-3">
                    <span className="badge badge-success">Activo</span>
                    <span className="badge badge-error">Inactivo</span>
                    <span className="badge badge-warning">Pendiente</span>
                    <span className="badge badge-info">Procesando</span>
                    <span className="badge badge-clebc">Sistema</span>
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Badge como select (inline role change)</h3>
                  <select className={clsx('badge px-2 py-1 text-xs cursor-pointer', 'bg-clebc-primary/10 text-clebc-primary')}>
                    <option value="empleado">Empleado</option>
                    <option value="rrhh">Recursos Humanos</option>
                    <option value="admin">Administrador</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          {/* 4. QR CODE DISPLAY */}
          {activeSection === 'qr' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">QR Code Display</h2>
              </div>
              <div className="card-body space-y-6">
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Completo (TwoFASetup)</h3>
                  <QRCodeDisplay
                    qrCodeBase64={MOCK_QR_BASE64}
                    secret={MOCK_SECRET}
                    size={256}
                    altText="Código QR para configurar autenticación de dos factores"
                    label="Escanea el código QR"
                    instruction="Escanea con Google Authenticator, Authy, Microsoft Authenticator u otra app autenticadora"
                    showSecret={true}
                  />
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Compacto (Profile, etc.)</h3>
                  <QRCodeDisplayCompact
                    qrCodeBase64={MOCK_QR_BASE64}
                    secret={MOCK_SECRET}
                    size={200}
                    onSecretCopy={copySecret}
                  />
                  {copiedSecret && <p className="text-sm text-green-600 mt-2 text-center">¡Clave copiada!</p>}
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Solo QR (sin secret)</h3>
                  <QRCodeDisplay
                    qrCodeBase64={MOCK_QR_BASE64}
                    secret={MOCK_SECRET}
                    size={256}
                    showSecret={false}
                    label="Código QR"
                    instruction="Escanea para continuar"
                  />
                </div>
              </div>
            </div>
          )}

          {/* 5. BACKUP CODES */}
          {activeSection === 'backup' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">Backup Codes</h2>
              </div>
              <div className="card-body space-y-6">
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Completo (10 códigos, grid 2→5, copy + download)</h3>
                  <BackupCodes
                    codes={MOCK_BACKUP_CODES}
                    title="Códigos de respaldo - Guárdalos en un lugar seguro"
                    warning="Si pierdes acceso a tu app autenticadora, usa uno de estos códigos para entrar. Cada código solo funciona una vez."
                    copyable={true}
                    showDownload={true}
                    downloadFilename="codigos-respaldo-test.txt"
                    onCopy={(code, index) => console.log(`Copied ${index}: ${code}`)}
                    columns={{ base: 2, sm: 3, md: 4, lg: 5 }}
                  />
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Compacto (expandible)</h3>
                  <BackupCodesCompact
                    codes={MOCK_BACKUP_CODES}
                    maxVisible={5}
                    onCopy={(code, index) => console.log(`Copied ${index}: ${code}`)}
                  />
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Solo visualización (sin copy)</h3>
                  <BackupCodes
                    codes={MOCK_BACKUP_CODES.slice(0, 5)}
                    copyable={false}
                    showDownload={false}
                    columns={{ base: 2, sm: 3, md: 5 }}
                  />
                </div>
              </div>
            </div>
          )}

          {/* 6. TABLAS & DROPDOWNS */}
          {activeSection === 'tables' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">Tablas & Dropdowns</h2>
              </div>
              <div className="card-body space-y-6">
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Tabla Portal (responsive, badges, dropdown actions)</h3>
                  <div className="table-container scrollbar-thin">
                    <table className="table">
                      <thead>
                        <tr>
                          <th>Período</th>
                          <th>Fecha</th>
                          <th className="text-right">Neto</th>
                          <th>Estado</th>
                          <th className="w-48">Acciones</th>
                        </tr>
                      </thead>
                      <tbody>
                        {[
                          { periodo: 'Enero 2026 - 1Q', fecha: '15/01/2026', neto: 1250000, estado: 'entregado' as Estado, pdf: true },
                          { periodo: 'Enero 2026 - 2Q', fecha: '30/01/2026', neto: 1250000, estado: 'generado' as Estado, pdf: true },
                          { periodo: 'Febrero 2026 - 1Q', fecha: '15/02/2026', neto: 1250000, estado: 'borrador' as Estado, pdf: false },
                          { periodo: 'Febrero 2026 - 2Q', fecha: '28/02/2026', neto: 1250000, estado: 'anulado' as Estado, pdf: true },
                        ].map((r, i) => (
                          <tr key={i}>
                            <td className="font-medium">{r.periodo}</td>
                            <td className="text-clebc-text-secondary">{r.fecha}</td>
                            <td className="font-semibold text-clebc-text text-right">{new Intl.NumberFormat('es-VE', { style: 'currency', currency: 'VES' }).format(r.neto)}</td>
                            <td>
                              <span className={clsx('badge flex items-center gap-1.5', ESTADO_BADGES[r.estado])}>
                                {r.estado === 'borrador' && <Clock className="w-3 h-3" />}
                                {r.estado === 'generado' && <FileText className="w-3 h-3" />}
                                {r.estado === 'entregado' && <CheckCircle className="w-3 h-3" />}
                                {r.estado === 'anulado' && <XCircle className="w-3 h-3" />}
                                {ESTADO_LABELS[r.estado]}
                              </span>
                            </td>
                            <td>
                              <div className="relative">
                                <button
                                  onClick={(e) => {
                                    e.stopPropagation()
                                    setDropdownOpen(dropdownOpen === i ? null : i)
                                  }}
                                  className="btn btn-ghost btn-sm p-2 text-clebc-text-secondary hover:text-clebc-primary"
                                  aria-expanded={dropdownOpen === i}
                                  aria-haspopup="true"
                                >
                                  <MoreVertical className="w-4 h-4" />
                                </button>
                                {dropdownOpen === i && (
                                  <div className="dropdown right-0 mt-1" role="menu">
                                    {r.pdf && (
                                        <>
                                          <button className="dropdown-item" role="menuitem"><Download className="w-4 h-4" /> Descargar PDF</button>
                                          <button className="dropdown-item" role="menuitem"><Eye className="w-4 h-4" /> Ver en navegador</button>
                                          <button className="dropdown-item" role="menuitem"><Printer className="w-4 h-4" /> Imprimir</button>
                                        </>
                                      )}
                                    {!r.pdf && (
                                      <div className="dropdown-item text-clebc-text-secondary cursor-default"><FileText className="w-4 h-4 opacity-50" /> PDF no disponible</div>
                                    )}
                                  </div>
                                )}
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Tabla Admin Usuarios (rol inline select)</h3>
                  <div className="table-container scrollbar-thin">
                    <table className="table">
                      <thead>
                        <tr>
                          <th>Usuario</th>
                          <th>Email</th>
                          <th>Rol</th>
                          <th>2FA</th>
                          <th>Estado</th>
                          <th>Acciones</th>
                        </tr>
                      </thead>
                      <tbody>
                        {[
                          { nombre: 'Juan Pérez', email: 'juan@clebc.gob.ve', rol: 'empleado', twofa: true, activo: true },
                          { nombre: 'María González', email: 'maria@clebc.gob.ve', rol: 'rrhh', twofa: true, activo: true },
                          { nombre: 'Carlos Admin', email: 'carlos@clebc.gob.ve', rol: 'admin', twofa: false, activo: true },
                        ].map((u, i) => (
                          <tr key={i}>
                            <td className="font-medium">{u.nombre}</td>
                            <td>{u.email}</td>
                            <td>
                              <select className={clsx('badge px-2 py-1 text-xs cursor-pointer', u.rol === 'admin' && 'bg-red-100 text-red-700', u.rol === 'rrhh' && 'bg-blue-100 text-blue-700', u.rol === 'empleado' && 'bg-clebc-primary/10 text-clebc-primary')}>
                                <option value="empleado">Empleado</option>
                                <option value="rrhh">RRHH</option>
                                <option value="admin">Admin</option>
                              </select>
                            </td>
                            <td><span className={clsx('badge', u.twofa ? 'badge-success' : 'badge')}>{u.twofa ? 'Activo' : 'Inactivo'}</span></td>
                            <td><span className={clsx('badge', u.activo ? 'badge-success' : 'badge-error')}>{u.activo ? 'Activo' : 'Inactivo'}</span></td>
                            <td><button className="btn btn-ghost btn-sm p-1.5"><UserX className="w-4 h-4" /></button></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 7. TABS */}
          {activeSection === 'tabs' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">Tabs (Keyboard Navigable)</h2>
              </div>
              <div className="card-body">
                <div className="border-b border-clebc-secondary-light/50">
                  <nav className="flex gap-1 px-4" aria-label="Tabs de prueba" role="tablist">
                    {['tab1', 'tab2', 'tab3'].map((tab) => (
                      <button
                        key={tab}
                        onClick={() => setActiveTab(tab as any)}
                        onKeyDown={(e) => {
                          const tabs = ['tab1', 'tab2', 'tab3']
                          const idx = tabs.indexOf(activeTab)
                          if (e.key === 'ArrowRight') { e.preventDefault(); setActiveTab(tabs[(idx + 1) % 3] as any) }
                          if (e.key === 'ArrowLeft') { e.preventDefault(); setActiveTab(tabs[(idx - 1 + 3) % 3] as any) }
                          if (e.key === 'Home') { e.preventDefault(); setActiveTab('tab1') }
                          if (e.key === 'End') { e.preventDefault(); setActiveTab('tab3') }
                        }}
                        role="tab"
                        aria-selected={activeTab === tab}
                        className={clsx(
                          'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors',
                          activeTab === tab ? 'border-clebc-primary text-clebc-primary' : 'border-transparent text-clebc-text-secondary hover:text-clebc-text'
                        )}
                      >
                        {tab === 'tab1' && <Users className="w-4 h-4" />}
                        {tab === 'tab2' && <Shield className="w-4 h-4" />}
                        {tab === 'tab3' && <Database className="w-4 h-4" />}
                        {tab === 'tab1' && 'Usuarios'}
                        {tab === 'tab2' && 'Auditoría'}
                        {tab === 'tab3' && 'Backup'}
                      </button>
                    ))}
                  </nav>
                </div>
                <div className="pt-4" role="tabpanel" aria-label={activeTab === 'tab1' ? 'Usuarios' : activeTab === 'tab2' ? 'Auditoría' : 'Backup'}>
                  {activeTab === 'tab1' && <p className="text-clebc-text-secondary">Contenido de Usuarios - Tabla con filtros, paginación, rol inline select</p>}
                  {activeTab === 'tab2' && <p className="text-clebc-text-secondary">Contenido de Auditoría - Filtros por acción, entidad, fecha desde/hasta</p>}
                  {activeTab === 'tab3' && <p className="text-clebc-text-secondary">Contenido de Backup - Botón descargar, info de contenido</p>}
                </div>
              </div>
            </div>
          )}

          {/* 8. CARDS & STATS */}
          {activeSection === 'cards' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">Cards & Stats</h2>
              </div>
              <div className="card-body space-y-6">
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Stat Cards (Admin Estadísticas)</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    {[
                      { label: 'Total usuarios', value: '1,234', icon: Users, color: 'bg-red-100 text-red-600' },
                      { label: 'Empleados activos', value: '856', icon: Briefcase, color: 'bg-green-100 text-green-600' },
                      { label: 'Recibos generados', value: '12,450', icon: FileText, color: 'bg-blue-100 text-blue-600' },
                      { label: 'Cargas procesadas', value: '89', icon: Upload, color: 'bg-purple-100 text-purple-600' },
                    ].map((stat, i) => (
                      <div key={i} className="card p-6 hover:shadow-card-hover transition-shadow">
                        <div className="flex items-center justify-between">
                          <div>
                            <p className="text-sm text-clebc-text-secondary">{stat.label}</p>
                            <p className="text-3xl font-bold text-clebc-text">{stat.value}</p>
                          </div>
                          <div className={clsx('w-12 h-12 rounded-xl flex items-center justify-center', stat.color)}>
                            <stat.icon className="w-6 h-6" />
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Card básica</h3>
                  <div className="card p-6">
                    <h4 className="font-semibold text-clebc-text mb-2">Título de la card</h4>
                    <p className="text-clebc-text-secondary">Contenido de ejemplo dentro de una card con padding estándar.</p>
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Card con header, body, footer</h3>
                  <div className="card">
                    <div className="card-header">
                      <h4 className="font-semibold text-clebc-text">Header</h4>
                    </div>
                    <div className="card-body">
                      <p className="text-clebc-text-secondary">Body con contenido principal</p>
                    </div>
                    <div className="card-footer flex justify-end gap-2">
                      <button className="btn btn-outline btn-sm">Cancelar</button>
                      <button className="btn btn-primary btn-sm">Guardar</button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 9. MODALS & ALERTS */}
          {activeSection === 'modals' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">Modals & Alerts</h2>
              </div>
              <div className="card-body space-y-6">
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Alertas inline</h3>
                  <div className="space-y-3">
                    <div className="p-4 bg-green-50 border border-green-200 rounded-lg flex items-start gap-3" role="alert">
                      <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                      <div>
                        <p className="font-medium text-green-800">Éxito</p>
                        <p className="text-sm text-green-700">Operación completada correctamente</p>
                      </div>
                    </div>
                    <div className="p-4 bg-red-50 border border-red-200 rounded-lg flex items-start gap-3" role="alert">
                      <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
                      <div>
                        <p className="font-medium text-red-800">Error</p>
                        <p className="text-sm text-red-700">Ha ocurrido un error inesperado</p>
                      </div>
                    </div>
                    <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg flex items-start gap-3" role="alert">
                      <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
                      <div>
                        <p className="font-medium text-amber-800">Advertencia</p>
                        <p className="text-sm text-amber-700">Esta acción no se puede deshacer</p>
                      </div>
                    </div>
                    <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg flex items-start gap-3" role="alert">
                      <Shield className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
                      <div>
                        <p className="font-medium text-blue-800">Información</p>
                        <p className="text-sm text-blue-700">Tu sesión expirará en 5 minutos</p>
                      </div>
                    </div>
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Modal structure (CSS classes available)</h3>
                  <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50 space-y-2 text-sm">
                    <code className="block text-clebc-text">.modal-overlay</code>
                    <code className="block text-clebc-text">.modal</code>
                    <code className="block text-clebc-text">.modal-header</code>
                    <code className="block text-clebc-text">.modal-body</code>
                    <code className="block text-clebc-text">.modal-footer</code>
                  </div>
                  <p className="text-xs text-clebc-text-secondary mt-2">Ver TwoFADisable.tsx para implementación completa de modal de confirmación</p>
                </div>
              </div>
            </div>
          )}

          {/* 10. PAGINACIÓN */}
          {activeSection === 'pagination' && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-clebc-text">Paginación</h2>
              </div>
              <div className="card-body space-y-6">
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Paginación simple (Portal)</h3>
                  <div className="flex flex-col sm:flex-row items-center justify-between gap-4 p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50">
                    <div className="text-sm text-clebc-text-secondary">Mostrando 1 - 10 de 45 recibos</div>
                    <div className="flex items-center gap-2">
                      <select className="input w-auto py-1.5 text-sm"><option value="10">10</option><option value="20">20</option><option value="50">50</option></select>
                      <button className="btn btn-outline btn-sm" disabled><ChevronLeft className="w-4 h-4" /></button>
                      <span className="text-sm text-clebc-text-secondary px-2">Página 1 de 5</span>
                      <button className="btn btn-outline btn-sm"><ChevronRight className="w-4 h-4" /></button>
                    </div>
                  </div>
                </div>
                <div>
                  <h3 className="font-medium text-clebc-text mb-3">Paginación con info (Admin)</h3>
                  <div className="flex flex-col sm:flex-row items-center justify-between gap-4 p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50">
                    <div className="text-sm text-clebc-text-secondary">Mostrando 1 - 20 de 156 usuarios</div>
                    <div className="flex items-center gap-2">
                      <button className="btn btn-outline btn-sm" disabled><ChevronLeft className="w-4 h-4" /></button>
                      <span className="text-sm text-clebc-text-secondary px-2">Página 1 de 8</span>
                      <button className="btn btn-outline btn-sm"><ChevronRight className="w-4 h-4" /></button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 11. FLUJO 2FA COMPLETO */}
          {activeSection === '2fa-flow' && (
            <div className="space-y-6">
              <div className="card">
                <div className="card-header">
                  <h2 className="text-lg font-semibold text-clebc-text">Flujo 2FA Completo</h2>
                </div>
                <div className="card-body space-y-4">
                  <p className="text-clebc-text-secondary">Estos son los 3 pasos del flujo completo de 2FA implementados:</p>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50 text-center">
                      <div className="w-12 h-12 mx-auto mb-3 rounded-full bg-clebc-primary/10 flex items-center justify-center"><Shield className="w-6 h-6 text-clebc-primary" /></div>
                      <h3 className="font-semibold text-clebc-text mb-1">1. TwoFASetup</h3>
                      <p className="text-sm text-clebc-text-secondary">QR 256x256 centrado, secret copiable, 10 backup codes grid 2→5 responsive</p>
                    </div>
                    <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50 text-center">
                      <div className="w-12 h-12 mx-auto mb-3 rounded-full bg-blue-100 flex items-center justify-center"><Key className="w-6 h-6 text-blue-600" /></div>
                      <h3 className="font-semibold text-clebc-text mb-1">2. TwoFAVerify</h3>
                      <p className="text-sm text-clebc-text-secondary">Auto-focus, 6 dígitos auto-submit, error inline, loading spinner, backup code fallback</p>
                    </div>
                    <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50 text-center">
                      <div className="w-12 h-12 mx-auto mb-3 rounded-full bg-amber-100 flex items-center justify-center"><AlertCircle className="w-6 h-6 text-amber-600" /></div>
                      <h3 className="font-semibold text-clebc-text mb-1">3. TwoFADisable</h3>
                      <p className="text-sm text-clebc-text-secondary">Toggle switch, modal confirmación, backup code input opcional, códigos restantes</p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Mini demo of TwoFAVerify input */}
              <div className="card">
                <div className="card-header">
                  <h3 className="text-lg font-semibold text-clebc-text">Demo: TwoFAVerify Input</h3>
                </div>
                <div className="card-body">
                  <div className="form-group max-w-md">
                    <label htmlFor="demo_totp" className="label visually-hidden">Código 6 dígitos</label>
                    <div className="relative">
                      <input
                        type={showTotp ? 'text' : 'password'}
                        id="demo_totp"
                        value={totpCode}
                        onChange={handleTotpChange}
                        className={clsx('input text-center tracking-widest text-2xl py-4 pr-12', totpCode.length === 6 && 'border-green-400')}
                        placeholder="• • • • • •"
                        maxLength={6}
                        autoComplete="one-time-code"
                        autoFocus
                        onKeyDown={(e) => {
                          if (!/[0-9]/.test(e.key) && !['Backspace', 'Delete', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.key)) {
                            e.preventDefault()
                          }
                        }}
                      />
                      <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-2">
                        <button type="button" onClick={() => setShowTotp(!showTotp)} className="text-clebc-text-secondary hover:text-clebc-text">
                          {showTotp ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                        </button>
                        {totpCode.length === 6 && <CheckCircle className="w-5 h-5 text-green-500" />}
                      </div>
                    </div>
                    <p className="text-xs text-clebc-text-secondary text-center mt-1">Auto-submit al completar 6 dígitos</p>
                  </div>
                </div>
              </div>

              {/* Mini demo of TwoFADisable modal */}
              <div className="card">
                <div className="card-header">
                  <h3 className="text-lg font-semibold text-clebc-text">Demo: TwoFADisable Modal Confirmation</h3>
                </div>
                <div className="card-body">
                  <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg" role="alert">
                    <div className="flex items-start gap-3">
                      <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
                      <div>
                        <h4 className="font-medium text-amber-800">⚠️ Acción irreversible</h4>
                        <ul className="text-sm text-amber-700 mt-2 space-y-1 list-disc list-inside">
                          <li>Perderás la capa adicional de seguridad</li>
                          <li>Cualquiera con tu contraseña podrá acceder</li>
                          <li>Códigos de respaldo se invalidarán</li>
                        </ul>
                      </div>
                    </div>
                    <div className="flex gap-3 mt-4">
                      <button className="btn btn-danger flex-1">Sí, desactivar 2FA</button>
                      <button className="btn btn-outline flex-1">Cancelar</button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}