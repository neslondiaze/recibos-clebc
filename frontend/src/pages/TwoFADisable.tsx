import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'
import { Shield, AlertTriangle, X, CheckCircle, Loader2, Eye, EyeOff, Key } from 'lucide-react'
import { clsx } from 'clsx'

interface BackupCodeItem {
  code: string
  used: boolean
}

export default function TwoFADisable() {
  const { user, disable2FA, refreshUser } = useAuth()
  const navigate = useNavigate()

  const [step, setStep] = useState<'confirm' | 'verify' | 'backup' | 'complete'>('confirm')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [totpCode, setTotpCode] = useState('')
  const [backupCode, setBackupCode] = useState('')
  const [showTotp, setShowTotp] = useState(false)
  const [showBackup, setShowBackup] = useState(false)
  const [backupCodes, setBackupCodes] = useState<BackupCodeItem[]>([])

  const handleConfirmDisable = () => {
    setStep('verify')
    setError(null)
  }

  const handleVerify = async () => {
    if (!totpCode.trim()) {
      setError('Ingresa el código de tu app autenticadora')
      return
    }

    setLoading(true)
    setError(null)

    try {
      await disable2FA(totpCode.trim())
      await refreshUser()
      setStep('complete')
      toast.success('2FA desactivado correctamente')
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Código inválido'
      setError(message)
      setTotpCode('')
    } finally {
      setLoading(false)
    }
  }

  const handleBackupVerify = async () => {
    if (!backupCode.trim()) {
      setError('Ingresa un código de respaldo')
      return
    }

    setLoading(true)
    setError(null)

    try {
      await disable2FA('', backupCode.trim())
      await refreshUser()
      setStep('complete')
      toast.success('2FA desactivado con código de respaldo')
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Código de respaldo inválido'
      setError(message)
      setBackupCode('')
    } finally {
      setLoading(false)
    }
  }

  const handleShowBackupCodes = () => {
    setStep('backup')
    setError(null)
    // In a real app, you'd fetch the remaining backup codes from the backend
    // For now, we'll show placeholder codes
    setBackupCodes([
      { code: 'A1B2-C3D4', used: false },
      { code: 'E5F6-G7H8', used: false },
      { code: 'I9J0-K1L2', used: false },
      { code: 'M3N4-O5P6', used: false },
      { code: 'Q7R8-S9T0', used: false },
    ])
  }

  const goBack = () => {
    setStep('confirm')
    setError(null)
    setTotpCode('')
    setBackupCode('')
  }

  if (!user?.two_fa_enabled) {
    return (
      <div className="page-container flex items-center justify-center p-4 min-h-screen">
        <div className="w-full max-w-md text-center">
          <div className="card">
            <div className="card-body py-12">
              <AlertTriangle className="w-16 h-16 mx-auto text-amber-500 mb-4" aria-hidden="true" />
              <h2 className="text-xl font-bold text-clebc-text mb-2">2FA no está activado</h2>
              <p className="text-clebc-text-secondary mb-6">
                No tienes autenticación de dos factores configurada en tu cuenta.
              </p>
              <button
                onClick={() => navigate('/profile')}
                className="btn btn-primary"
              >
                Volver al perfil
              </button>
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="page-container flex items-center justify-center p-4 min-h-screen">
      <div className="w-full max-w-md">
        <div className="card">
          <div className="card-header text-center">
            <div className={clsx(
              'w-16 h-16 mx-auto mb-4 rounded-xl flex items-center justify-center',
              step === 'confirm' && 'bg-amber-100 text-amber-600',
              step === 'verify' && 'bg-clebc-primary text-white',
              step === 'backup' && 'bg-blue-100 text-blue-600',
              step === 'complete' && 'bg-green-100 text-green-600'
            )} aria-hidden="true">
              {step === 'confirm' && <AlertTriangle className="w-8 h-8" />}
              {step === 'verify' && <Shield className="w-8 h-8" />}
              {step === 'backup' && <Key className="w-8 h-8" />}
              {step === 'complete' && <CheckCircle className="w-8 h-8" />}
            </div>
            <h1 className="text-2xl font-bold text-clebc-text">
              {step === 'confirm' && 'Desactivar 2FA'}
              {step === 'verify' && 'Verificar identidad'}
              {step === 'backup' && 'Códigos de respaldo'}
              {step === 'complete' && '2FA Desactivado'}
            </h1>
            <p className="text-clebc-text-secondary mt-1" aria-live="polite">
              {step === 'confirm' && 'Esta acción eliminará la autenticación de dos factores de tu cuenta'}
              {step === 'verify' && 'Ingresa el código de 6 dígitos de tu app autenticadora'}
              {step === 'backup' && 'Usa uno de tus códigos de respaldo si no tienes acceso a la app'}
              {step === 'complete' && 'La autenticación de dos factores ha sido desactivada'}
            </p>
          </div>

          <div className="card-body">
            {/* Error banner */}
            {error && (
              <div
                className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-start gap-3"
                role="alert"
                aria-live="assertive"
              >
                <X className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" aria-hidden="true" />
                <div>
                  <p className="text-sm text-red-800 font-medium">Error</p>
                  <p className="text-sm text-red-700 mt-0.5">{error}</p>
                </div>
              </div>
            )}

            {/* Step: Confirm */}
            {step === 'confirm' && (
              <div className="space-y-6" role="region" aria-label="Confirmar desactivación">
                <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg">
                  <div className="flex items-start gap-3">
                    <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" aria-hidden="true" />
                    <div>
                      <h3 className="font-medium text-amber-800">⚠️ Acción irreversible</h3>
                      <ul className="text-sm text-amber-700 mt-2 space-y-1 list-disc list-inside">
                        <li>Perderás la capa adicional de seguridad en tu cuenta</li>
                        <li>Cualquiera con tu contraseña podrá acceder sin código 2FA</li>
                        <li>Los códigos de respaldo restantes se invalidarán</li>
                        <li>Podrás volver a activar 2FA luego si lo deseas</li>
                      </ul>
                    </div>
                  </div>
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={handleConfirmDisable}
                    className="btn btn-danger flex-1"
                  >
                    Sí, desactivar 2FA
                  </button>
                  <button
                    onClick={() => navigate('/profile')}
                    className="btn btn-outline flex-1"
                  >
                    Cancelar
                  </button>
                </div>
              </div>
            )}

            {/* Step: Verify TOTP */}
            {step === 'verify' && (
              <div className="space-y-6" role="region" aria-label="Verificar código TOTP">
                <form onSubmit={(e) => { e.preventDefault(); handleVerify(); }} className="space-y-4" noValidate>
                  <div className="form-group">
                    <label htmlFor="totp_code" className="label visually-hidden">
                      Código de 6 dígitos
                    </label>
                    <div className="relative">
                      <input
                        type={showTotp ? 'text' : 'password'}
                        id="totp_code"
                        value={totpCode}
                        onChange={(e) => setTotpCode(e.target.value)}
                        className={clsx(
                          'input text-center tracking-widest text-2xl py-4 pr-12',
                          error && 'input-error'
                        )}
                        placeholder="• • • • • •"
                        maxLength={6}
                        autoComplete="one-time-code"
                        autoFocus
                        aria-describedby={error ? 'totp-error' : 'totp-hint'}
                        aria-invalid={!!error}
                        disabled={loading}
                        onKeyDown={(e) => {
                          if (!/[0-9]/.test(e.key) && !['Backspace', 'Delete', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.key)) {
                            e.preventDefault()
                          }
                        }}
                        onPaste={(e) => {
                          const pasted = e.clipboardData.getData('text')
                          if (/^\d{6}$/.test(pasted)) {
                            setTotpCode(pasted)
                          }
                          e.preventDefault()
                        }}
                      />
                      <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => setShowTotp(!showTotp)}
                          className="text-clebc-text-secondary hover:text-clebc-text"
                          aria-label={showTotp ? 'Ocultar código' : 'Mostrar código'}
                          aria-pressed={showTotp}
                        >
                          {showTotp ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                        </button>
                        {loading && <Loader2 className="w-5 h-5 animate-spin text-clebc-primary" aria-hidden="true" />}
                        {!loading && totpCode.length === 6 && !error && <CheckCircle className="w-5 h-5 text-green-500" aria-hidden="true" />}
                      </div>
                    </div>
                    {error && <p id="totp-error" className="text-sm text-clebc-error" role="alert" aria-live="polite">{error}</p>}
                    <p id="totp-hint" className="text-xs text-clebc-text-secondary text-center mt-1">El código cambia cada 30 segundos</p>
                  </div>

                  <button
                    type="submit"
                    disabled={loading || totpCode.length !== 6}
                    className={clsx('btn btn-primary w-full py-3', loading && 'opacity-75')}
                    aria-busy={loading}
                  >
                    {loading ? (
                      <>
                        <Loader2 className="w-5 h-5 animate-spin" aria-hidden="true" />
                        Verificando...
                      </>
                    ) : (
                      'Confirmar y desactivar'
                    )}
                  </button>
                </form>

                <div className="relative my-6">
                  <div className="absolute inset-0 flex items-center" aria-hidden="true">
                    <div className="w-full border-t border-clebc-secondary-light/50" />
                  </div>
                  <div className="relative flex justify-center text-sm">
                    <span className="px-4 bg-clebc-card text-clebc-text-secondary">
                      ¿No tienes acceso a la app?
                    </span>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={handleShowBackupCodes}
                  disabled={loading}
                  className="btn btn-ghost w-full"
                >
                  Usar código de respaldo
                </button>

                <button
                  type="button"
                  onClick={goBack}
                  disabled={loading}
                  className="btn btn-outline w-full mt-3"
                >
                  <X className="w-4 h-4" aria-hidden="true" />
                  Volver
                </button>
              </div>
            )}

            {/* Step: Backup Codes */}
            {step === 'backup' && (
              <div className="space-y-6" role="region" aria-label="Códigos de respaldo">
                <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                  <div className="flex items-start gap-3">
                    <Key className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" aria-hidden="true" />
                    <div>
                      <h3 className="font-medium text-blue-800">Códigos de respaldo disponibles</h3>
                      <p className="text-sm text-blue-700 mt-1">
                        Cada código solo funciona una vez. Ingresa uno abajo para desactivar 2FA.
                      </p>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2" role="list" aria-label="Códigos de respaldo">
                  {backupCodes.map((bc, index) => (
                    <button
                      key={index}
                      type="button"
                      onClick={() => { setBackupCode(bc.code); setStep('verify'); }}
                      className={clsx(
                        'p-3 text-center font-mono text-sm bg-white rounded-lg border transition-all duration-200',
                        'focus:outline-none focus:ring-2 focus:ring-clebc-primary focus:ring-offset-2',
                        bc.used
                          ? 'border-green-400 bg-green-50 text-green-700'
                          : 'border-clebc-secondary-light/50 hover:border-clebc-primary hover:bg-clebc-background'
                      )}
                      title={bc.used ? 'Ya usado' : 'Usar este código'}
                      role="listitem"
                      aria-label={`Código de respaldo ${index + 1}: ${bc.code}`}
                      disabled={bc.used}
                    >
                      {bc.used ? (
                        <div className="flex flex-col items-center gap-1">
                          <CheckCircle className="w-5 h-5 text-green-600" aria-hidden="true" />
                          <span className="text-xs font-medium text-green-700">Usado</span>
                        </div>
                      ) : (
                        <span className="block tracking-wider select-all" aria-hidden="true">
                          {bc.code}
                        </span>
                      )}
                    </button>
                  ))}
                </div>

                <form onSubmit={(e) => { e.preventDefault(); handleBackupVerify(); }} className="space-y-4" noValidate>
                  <div className="form-group">
                    <label htmlFor="backup_code" className="label">Ingresa un código de respaldo</label>
                    <input
                      type={showBackup ? 'text' : 'password'}
                      id="backup_code"
                      value={backupCode}
                      onChange={(e) => setBackupCode(e.target.value.toUpperCase())}
                      className={clsx(
                        'input text-center tracking-wider text-lg font-mono pr-12',
                        error && 'input-error'
                      )}
                      placeholder="XXXX-XXXX"
                      maxLength={9}
                      autoComplete="one-time-code"
                      autoFocus
                      aria-describedby="backup-hint"
                      disabled={loading}
                    />
                    <div className="flex items-center justify-center gap-2 mt-2">
                      <button
                        type="button"
                        onClick={() => setShowBackup(!showBackup)}
                        className="text-xs text-clebc-primary hover:underline"
                        aria-label={showBackup ? 'Ocultar código' : 'Mostrar código'}
                      >
                        {showBackup ? 'Ocultar' : 'Mostrar'}
                      </button>
                      <span className="text-xs text-clebc-text-secondary" id="backup-hint">Formato: XXXX-XXXX</span>
                    </div>
                  </div>

                  <button
                    type="submit"
                    disabled={loading || !backupCode.trim()}
                    className={clsx('btn btn-primary w-full', loading && 'opacity-75')}
                    aria-busy={loading}
                  >
                    {loading ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                        Verificando...
                      </>
                    ) : (
                      'Desactivar 2FA con este código'
                    )}
                  </button>
                </form>

                <button
                  type="button"
                  onClick={goBack}
                  disabled={loading}
                  className="btn btn-outline w-full mt-3"
                >
                  <X className="w-4 h-4" aria-hidden="true" />
                  Volver al código de la app
                </button>
              </div>
            )}

            {/* Step: Complete */}
            {step === 'complete' && (
              <div className="space-y-6 text-center" role="status" aria-live="polite">
                <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-green-100 text-green-600 mb-4" aria-hidden="true">
                  <CheckCircle className="w-8 h-8" />
                </div>
                <h3 className="text-xl font-bold text-clebc-text">Autenticación de dos factores desactivada</h3>
                <p className="text-clebc-text-secondary">
                  Tu cuenta ya no requiere códigos de 2FA para iniciar sesión.
                </p>

                <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50">
                  <h4 className="font-medium text-clebc-text mb-2 flex items-center justify-center gap-2">
                    <Shield className="w-4 h-4 text-clebc-primary" aria-hidden="true" />
                    Recomendación de seguridad
                  </h4>
                  <p className="text-sm text-clebc-text-secondary">
                    Tu cuenta ahora solo está protegida por tu contraseña. Considera volver a activar 2FA
                    para mayor seguridad, especialmente si usas esta cuenta en dispositivos compartidos.
                  </p>
                </div>

                <div className="flex flex-col sm:flex-row gap-3">
                  <button
                    onClick={() => navigate('/profile')}
                    className="btn btn-primary"
                  >
                    Ir a mi perfil
                  </button>
                  <button
                    onClick={() => navigate('/dashboard')}
                    className="btn btn-outline"
                  >
                    Ir al Dashboard
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>

        <p className="text-center text-xs text-clebc-text-secondary mt-6" aria-hidden="true">
          © 2026 CLEBC - Todos los derechos reservados
        </p>
      </div>
    </div>
  )
}