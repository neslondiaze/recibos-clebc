import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'
import { Shield, Eye, EyeOff, Loader2 } from 'lucide-react'
import { clsx } from 'clsx'

const registerSchema = z.object({
  nombre_completo: z.string().min(2, 'Nombre completo requerido'),
  email: z.string().email('Email inválido'),
  cedula: z.string().regex(/^\d{7,10}$/, 'Cédula inválida (7-10 dígitos)').optional().or(z.literal('')),
  telefono: z.string().optional(),
  password: z.string().min(8, 'Mínimo 8 caracteres'),
  confirmPassword: z.string(),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Las contraseñas no coinciden',
  path: ['confirmPassword'],
})

type RegisterForm = z.infer<typeof registerSchema>

export default function Register() {
  const { register: registerUser } = useAuth()
  const navigate = useNavigate()
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      nombre_completo: '',
      email: '',
      cedula: '',
      telefono: '',
      password: '',
      confirmPassword: '',
    },
  })

  const onSubmit = async (data: RegisterForm) => {
    setLoading(true)
    try {
      await registerUser({
        nombre_completo: data.nombre_completo,
        email: data.email,
        cedula: data.cedula || undefined,
        telefono: data.telefono || undefined,
        password: data.password,
      })
      toast.success('Registro exitoso. Inicia sesión.')
      navigate('/login')
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Error al registrar'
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
            <div className="w-16 h-16 mx-auto mb-4 rounded-xl bg-clebc-primary flex items-center justify-center">
              <Shield className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-2xl font-bold text-clebc-text">Crear cuenta</h1>
            <p className="text-clebc-text-secondary mt-1">
              Regístrate para acceder a tus recibos
            </p>
          </div>

          <div className="card-body">
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
              <div className="form-group">
                <label htmlFor="nombre_completo" className="label">Nombre completo</label>
                <input
                  {...register('nombre_completo')}
                  type="text"
                  id="nombre_completo"
                  className={clsx('input', errors.nombre_completo && 'input-error')}
                  placeholder="Juan Pérez"
                  autoComplete="name"
                  required
                />
                {errors.nombre_completo && (
                  <p className="text-sm text-clebc-error">{errors.nombre_completo.message}</p>
                )}
              </div>

              <div className="form-group">
                <label htmlFor="email" className="label">Email institucional</label>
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
                <label htmlFor="cedula" className="label">Cédula de identidad <span className="text-clebc-text-secondary font-normal">(opcional)</span></label>
                <input
                  {...register('cedula')}
                  type="text"
                  id="cedula"
                  className={clsx('input', errors.cedula && 'input-error')}
                  placeholder="12345678"
                  autoComplete="off"
                />
                {errors.cedula && (
                  <p className="text-sm text-clebc-error">{errors.cedula.message}</p>
                )}
              </div>

              <div className="form-group">
                <label htmlFor="telefono" className="label">Teléfono <span className="text-clebc-text-secondary font-normal">(opcional)</span></label>
                <input
                  {...register('telefono')}
                  type="tel"
                  id="telefono"
                  className={clsx('input', errors.telefono && 'input-error')}
                  placeholder="+58 412 1234567"
                  autoComplete="tel"
                />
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
                    autoComplete="new-password"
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

              <div className="form-group">
                <label htmlFor="confirmPassword" className="label">Confirmar contraseña</label>
                <input
                  {...register('confirmPassword')}
                  type={showPassword ? 'text' : 'password'}
                  id="confirmPassword"
                  className={clsx('input', errors.confirmPassword && 'input-error')}
                  placeholder="••••••••"
                  autoComplete="new-password"
                  required
                />
                {errors.confirmPassword && (
                  <p className="text-sm text-clebc-error">{errors.confirmPassword.message}</p>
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
                    Creando cuenta...
                  </>
                ) : (
                  'Crear cuenta'
                )}
              </button>
            </form>

            <div className="mt-6 text-center">
              <p className="text-sm text-clebc-text-secondary">
                ¿Ya tienes cuenta?{' '}
                <Link to="/login" className="text-clebc-primary hover:underline font-medium">
                  Inicia sesión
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