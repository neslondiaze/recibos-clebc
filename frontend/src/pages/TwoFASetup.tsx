import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../context/AuthContext'
import { api } from '../services/api'
import toast from 'react-hot-toast'
import { Shield, CheckCircle, Loader2, AlertCircle } from 'lucide-react'
import { clsx } from 'clsx'
import { QRCodeDisplay } from '../components/ui/QRCodeDisplay'
import { BackupCodes } from '../components/ui/BackupCodes'

// Banner de advertencia de sincronización de hora
function TimeSyncWarning() {
  return (
    <div
      role="alert"
      aria-live="assertive"
      className="flex items-start gap-3 p-4 rounded-lg bg-clebc-warning-light border border-clebc-warning/30 text-clebc-text"
      style={{ backgroundColor: 'var(--clebc-color-warning-light)', borderColor: 'var(--clebc-color-warning)' }}
    >
      <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5 text-clebc-warning" aria-hidden="true" style={{ color: 'var(--clebc-color-warning)' }} />
      <div className="text-sm leading-relaxed">
        <strong className="font-medium">⚠️ Sincroniza la hora de tu dispositivo</strong>
        <p className="mt-1">Ve a <strong>Ajustes → Fecha/hora → Automático</strong> para que los códigos TOTP coincidan.</p>
      </div>
    </div>
  )
}

const verifySchema = z.object({
  totp_code: z.string().length(6, 'El código debe tener 6 dígitos').regex(/^\d{6}$/, 'Solo números'),
})

type VerifyForm = z.infer<typeof verifySchema>

interface TwoFASetupData {
  secret: string
  qr_code_base64: string
  backup_codes: string[]
}

export default function TwoFASetup() {
  const { setup2FA, confirm2FA } = useAuth()
  const navigate = useNavigate()
  const [setupData, setSetupData] = useState<TwoFASetupData | null>(null)
  const [step, setStep] = useState<'setup' | 'verify' | 'complete'>('setup')
  const [loading, setLoading] = useState(false)
  const [serverTime, setServerTime] = useState<string>('')

  // Fetch server time every 30 seconds
  useEffect(() => {
    const fetchTime = async () => {
      try {
        const res = await api.get('/auth/time')
        const date = new Date(res.data.timestamp * 1000)
        setServerTime(date.toLocaleTimeString('es-ES', {
          timeZone: 'UTC',
          hour12: false
        }) + ' UTC')
      } catch {
        setServerTime('No disponible')
      }
    }
    fetchTime()
    const interval = setInterval(fetchTime, 30000)
    return () => clearInterval(interval)
  }, [])

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
    setValue,
    reset,
  } = useForm<VerifyForm>({
    resolver: zodResolver(verifySchema),
    mode: 'onChange',
  })

  const code = watch('totp_code')

  useEffect(() => {
    const loadSetup = async () => {
      setLoading(true)
      try {
        const data = await setup2FA()
        setSetupData(data)
        setStep('verify')
      } catch (error: any) {
        toast.error(error.response?.data?.detail || 'Error al configurar 2FA')
        navigate('/dashboard')
      } finally {
        setLoading(false)
      }
    }
    loadSetup()
  }, [setup2FA, navigate])

  // Auto-submit when 6 digits entered
  useEffect(() => {
    if (code.length === 6 && !loading) {
      handleSubmit(onVerify)()
    }
  }, [code, loading, handleSubmit])

  const onVerify = async (data: VerifyForm) => {
    setLoading(true)
    try {
      await confirm2FA(data.totp_code)
      setStep('complete')
      toast.success('2FA activado correctamente')
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Código inválido')
      reset()
    } finally {
      setLoading(false)
    }
  }

  if (loading && step === 'setup') {
    return (
      <div className="page-container flex items-center justify-center min-h-screen" role="status" aria-label="Configurando autenticación de dos factores">
        <div className="text-center">
          <div className="spinner-lg mx-auto mb-4" aria-hidden="true" />
          <p className="text-clebc-text-secondary">Generando configuración de 2FA...</p>
        </div>
      </div>
    )
  }

  if (!setupData) return null

  return (
    <div className="page-container flex items-center justify-center p-4 min-h-screen">
      <div className="w-full max-w-md">
        <div className="card">
          <div className="card-header text-center">
            <div className={clsx(
              'w-16 h-16 mx-auto mb-4 rounded-xl flex items-center justify-center',
              step === 'verify' && 'bg-clebc-primary text-white',
              step === 'complete' && 'bg-green-100 text-green-600',
              step === 'setup' && 'bg-clebc-primary text-white'
            )} aria-hidden="true">
              <Shield className="w-8 h-8" />
            </div>
            <h1 className="text-2xl font-bold text-clebc-text">
              {step === 'setup' ? 'Configurando 2FA' : step === 'verify' ? 'Verificar 2FA' : '2FA Activado'}
            </h1>
            <p className="text-clebc-text-secondary mt-1" aria-live="polite">
              {step === 'verify' && 'Escanea el código QR con tu app autenticadora'}
              {step === 'complete' && 'Tu cuenta ahora tiene autenticación de dos factores'}
              {step === 'setup' && 'Preparando tu configuración de seguridad...'}
            </p>
          </div>

          <div className="card-body">
            {step === 'verify' && (
              <>
                <TimeSyncWarning />
                <QRCodeDisplay
                  qrCodeBase64={setupData.qr_code_base64}
                  secret={setupData.secret}
                  size={256}
                  altText="Código QR para configurar autenticación de dos factores en tu app autenticadora"
                  label="Escanea el código QR"
                  instruction="Escanea con Google Authenticator, Authy, Microsoft Authenticator u otra app autenticadora"
                  showSecret={true}
                />

                <form onSubmit={handleSubmit(onVerify)} className="space-y-4 mt-6" noValidate>
                  <div className="form-group">
                    <label htmlFor="totp_code" className="label visually-hidden">
                      Código de 6 dígitos
                    </label>
                    <div className="relative">
                      <input
                        {...register('totp_code')}
                        type="text"
                        id="totp_code"
                        className={clsx(
                          'input text-center tracking-widest text-2xl py-4 pr-12',
                          errors.totp_code && 'input-error'
                        )}
                        placeholder="• • • • • •"
                        maxLength={6}
                        autoComplete="one-time-code"
                        required
                        autoFocus
                        aria-describedby={errors.totp_code ? 'totp-error' : 'totp-hint'}
                        aria-invalid={!!errors.totp_code}
                        disabled={loading}
                        onKeyDown={(e) => {
                          if (!/[0-9]/.test(e.key) && !['Backspace', 'Delete', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.key)) {
                            e.preventDefault()
                          }
                        }}
                        onPaste={(e) => {
                          const pasted = e.clipboardData.getData('text')
                          if (/^\d{6}$/.test(pasted)) {
                            setValue('totp_code', pasted, { shouldValidate: true })
                          }
                          e.preventDefault()
                        }}
                      />
                      <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-2">
                        {loading && <Loader2 className="w-5 h-5 animate-spin text-clebc-primary" aria-hidden="true" />}
                        {!loading && code.length === 6 && !errors.totp_code && <CheckCircle className="w-5 h-5 text-green-500" aria-hidden="true" />}
                      </div>
                    </div>
                    {errors.totp_code && (
                      <p id="totp-error" className="text-sm text-clebc-error" role="alert" aria-live="polite">
                        {errors.totp_code.message}
                      </p>
                    )}
                    <p id="totp-hint" className="text-xs text-clebc-text-secondary text-center mt-1 relative group" role="tooltip" aria-label="El código cambia cada 30s. Si falla, verifica que la hora de tu celular sea automática">
                      Ingresa el código que muestra tu app autenticadora (cambia cada 30s)
                      <span className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 text-xs bg-clebc-text text-white rounded opacity-0 group-hover:opacity-100 transition-opacity duration-200 whitespace-nowrap pointer-events-none">
                        El código cambia cada 30s. Si falla, verifica que la hora de tu celular sea automática
                      </span>
                    </p>
                    <p className="text-xs text-clebc-text-secondary text-center mt-2 font-mono" aria-live="polite">
                      Hora servidor: {serverTime}
                    </p>
                  </div>

                  <button
                    type="submit"
                    disabled={loading || code.length !== 6}
                    className={clsx('btn btn-primary w-full py-3', loading && 'opacity-75')}
                    aria-busy={loading}
                  >
                    {loading ? (
                      <>
                        <Loader2 className="w-5 h-5 animate-spin" aria-hidden="true" />
                        Verificando...
                      </>
                    ) : (
                      'Activar 2FA'
                    )}
                  </button>
                </form>
              </>
            )}

            {step === 'complete' && (
              <div className="space-y-6" role="status" aria-live="polite">
                <div className="text-center">
                  <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-green-100 text-green-600 mb-4" aria-hidden="true">
                    <CheckCircle className="w-8 h-8" />
                  </div>
                  <h3 className="text-xl font-bold text-clebc-text">¡Autenticación de dos factores activada!</h3>
                  <p className="text-clebc-text-secondary mt-2">
                    Tu cuenta ahora tiene una capa adicional de seguridad.
                  </p>
                </div>

                <BackupCodes
                  codes={setupData.backup_codes}
                  title="Códigos de respaldo - Guárdalos en un lugar seguro"
                  warning="Si pierdes acceso a tu app autenticadora, usa uno de estos códigos para entrar. Cada código solo funciona una vez."
                  copyable={true}
                  showDownload={true}
                  downloadFilename="codigos-respaldo-2fa-clebc.txt"
                  onCopy={(_code, index) => {
                    toast.success(`Código ${index + 1} copiado al portapapeles`)
                  }}
                  columns={{ base: 2, sm: 3, md: 4, lg: 5 }}
                />

                <button
                  onClick={() => navigate('/dashboard')}
                  className="btn btn-primary w-full py-3"
                >
                  Ir al Dashboard
                </button>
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