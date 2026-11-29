import { useState, useEffect } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'
import { Shield, Loader2, Eye, EyeOff, AlertCircle } from 'lucide-react'
import { clsx } from 'clsx'
import { api } from '../services/api'

// Banner de advertencia de sincronización de hora
function TimeSyncWarning() {
  return (
    <div
      role="alert"
      aria-live="assertive"
      className="flex items-start gap-3 p-4 rounded-lg bg-clebc-warning-light border border-clebc-warning/30 text-clebc-text mb-4"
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

export default function TwoFAVerify() {
  const { verify2FA } = useAuth()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [loading, setLoading] = useState(false)
  const [showCode, setShowCode] = useState(false)
  const [serverTime, setServerTime] = useState<string>('')
  
  // Get redirect URL from query params or default to dashboard
  const redirectTo = searchParams.get('redirect') || '/dashboard'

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
    formState: { errors },
  } = useForm<VerifyForm>({
    resolver: zodResolver(verifySchema),
  })

  const onSubmit = async (data: VerifyForm) => {
    setLoading(true)
    try {
      await verify2FA(data.totp_code)
      toast.success('Autenticación verificada')
      navigate(redirectTo, { replace: true })
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Código inválido o expirado'
      toast.error(message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page-container flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="card">
          <div className="card-header text-center">
            <div className="w-16 h-16 mx-auto mb-4 rounded-xl bg-clebc-primary flex items-center justify-center" aria-hidden="true">
              <Shield className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-2xl font-bold text-clebc-text">Verificación 2FA</h1>
            <p className="text-clebc-text-secondary mt-1" aria-live="polite">
              Ingresa el código de 6 dígitos de tu app autenticadora
            </p>
          </div>

          <div className="card-body">
            <TimeSyncWarning />
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <div className="form-group">
                <label htmlFor="totp_code" className="label">
                  Código de 6 dígitos
                </label>
                <div className="relative">
                  <input
                    {...register('totp_code')}
                    type="text"
                    id="totp_code"
                    className={clsx('input text-center tracking-widest text-lg', errors.totp_code && 'input-error')}
                    placeholder="000000"
                    maxLength={6}
                    autoComplete="one-time-code"
                    required
                    autoFocus
                    aria-describedby={errors.totp_code ? 'totp-error' : undefined}
                    aria-invalid={!!errors.totp_code}
                  />
                  <button
                    type="button"
                    onClick={() => setShowCode(!showCode)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-clebc-text-secondary hover:text-clebc-text"
                    aria-label={showCode ? 'Ocultar código' : 'Mostrar código'}
                    aria-pressed={showCode}
                  >
                    {showCode ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                {errors.totp_code && (
                  <p id="totp-error" className="text-sm text-clebc-error" role="alert" aria-live="polite">
                    {errors.totp_code.message}
                  </p>
                )}
                <p className="text-xs text-clebc-text-secondary text-center mt-1 relative group" role="tooltip" aria-label="El código cambia cada 30s. Si falla, verifica que la hora de tu celular sea automática">
                  Ingresa el código que muestra tu app autenticadora (Google Authenticator, Authy, Microsoft Authenticator, etc.)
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
                disabled={loading}
                className="btn btn-primary w-full py-3"
                aria-busy={loading}
              >
                {loading ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" aria-hidden="true" />
                    Verificando...
                  </>
                ) : (
                  'Verificar y continuar'
                )}
              </button>
            </form>

            <div className="mt-6 text-center">
              <p className="text-sm text-clebc-text-secondary">
                ¿No tienes acceso a tu app autenticadora?
              </p>
              <button
                type="button"
                className="text-sm text-clebc-primary hover:underline mt-1"
                onClick={() => toast('Funcionalidad de códigos de respaldo en desarrollo', { icon: 'ℹ️' })}
              >
                Usar código de respaldo
              </button>
            </div>

            <div className="mt-6 text-center">
              <button
                type="button"
                onClick={() => navigate('/login', { replace: true })}
                className="text-sm text-clebc-text-secondary hover:underline"
              >
                ← Volver al inicio de sesión
              </button>
            </div>
          </div>
        </div>

        <p className="text-center text-xs text-clebc-text-secondary mt-6" aria-hidden="true">
          © 2026 CLEBC - Todos los derechos reservados
        </p>
      </div>
    </div>
  )
}