import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { clsx } from 'clsx'
import { useConfiguracionPublica } from '../hooks/useConfiguracionPublica'

const loginSchema = z.object({
  email: z.string().email('Email inválido'),
  password: z.string().min(1, 'Contraseña requerida'),
})

type LoginForm = z.infer<typeof loginSchema>

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const { config, logoUrl, onLogoError } = useConfiguracionPublica()

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  })

  const onSubmit = async (data: LoginForm) => {
    setLoading(true)
    try {
      const { requires2FA } = await login(data.email, data.password)
      if (requires2FA) {
        // Redirect to dedicated 2FA verification page
        navigate('/2fa/verify?redirect=/dashboard', { replace: true })
      } else {
        toast.success('Bienvenido')
        navigate('/dashboard')
      }
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Error al iniciar sesión'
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
            <div className="w-20 h-20 mx-auto mb-4 rounded-xl bg-white border border-clebc-secondary-light/50 flex items-center justify-center overflow-hidden">
              <img
                src={logoUrl}
                onError={onLogoError}
                alt={config?.nombre_sistema || 'CLEBC'}
                className="w-full h-full object-contain p-1.5"
              />
            </div>
            <h1 className="text-2xl font-bold text-clebc-text">{config?.nombre_sistema || 'CLEBC'}</h1>
            <p className="text-clebc-text-secondary mt-1">
              Sistema de Recibos de Pago
            </p>
            <p className="text-xs text-clebc-text-secondary mt-2">
              {config?.institucion || 'Consejo Legislativo del Estado Bolivariano de Cojedes'}
            </p>
          </div>

          <div className="card-body">
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
              <div className="form-group">
                <label htmlFor="email" className="label">Email</label>
                <input
                  {...register('email')}
                  type="email"
                  id="email"
                  className={clsx('input', errors.email && 'input-error')}
                  placeholder="usuario@recibospagosclebc.lat"
                  autoComplete="email"
                  required
                />
                {errors.email && (
                  <p className="text-sm text-clebc-error">{errors.email.message}</p>
                )}
              </div>

              <div className="form-group">
                <label htmlFor="password" className="label flex items-center justify-between">
                  Contraseña
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="text-sm text-clebc-primary hover:underline"
                  >
                    {showPassword ? 'Ocultar' : 'Mostrar'}
                  </button>
                </label>
                <div className="relative">
                  <input
                    {...register('password')}
                    type={showPassword ? 'text' : 'password'}
                    id="password"
                    className={clsx('input pr-12', errors.password && 'input-error')}
                    placeholder="••••••••"
                    autoComplete="current-password"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-clebc-text-secondary hover:text-clebc-text"
                    aria-label={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                {errors.password && (
                  <p className="text-sm text-clebc-error">{errors.password.message}</p>
                )}
              </div>

              <button
                type="submit"
                disabled={loading}
                className="btn btn-primary w-full py-3"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Iniciando sesión...
                  </>
                ) : (
                  'Iniciar sesión'
                )}
              </button>
            </form>

            <div className="mt-6 text-center">
              <p className="text-sm text-clebc-text-secondary">
                ¿No tienes cuenta?{' '}
                <Link to="/register" className="text-clebc-primary hover:underline font-medium">
                  Regístrate
                </Link>
              </p>
            </div>
          </div>
        </div>

        <p className="text-center text-xs text-clebc-text-secondary mt-6">
          © 2026 CLEBC - Todos los derechos reservados
        </p>
      </div>
    </div>
  )
}