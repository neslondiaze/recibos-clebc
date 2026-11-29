import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../context/AuthContext'
import { api } from '../services/api'
import toast from 'react-hot-toast'
import { Loader2, Shield, Key, QrCode, Eye, EyeOff } from 'lucide-react'
import { clsx } from 'clsx'

const profileSchema = z.object({
  nombre_completo: z.string().min(2, 'Nombre completo requerido'),
  telefono: z.string().optional(),
})

const passwordSchema = z.object({
  current_password: z.string().min(1, 'Contraseña actual requerida'),
  new_password: z.string().min(8, 'Mínimo 8 caracteres'),
  confirm_password: z.string(),
}).refine((data) => data.new_password === data.confirm_password, {
  message: 'Las contraseñas no coinciden',
  path: ['confirm_password'],
})

type ProfileForm = z.infer<typeof profileSchema>
type PasswordForm = z.infer<typeof passwordSchema>

export default function Profile() {
  const { user, refreshUser } = useAuth()
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState<'profile' | 'password' | '2fa'>('profile')
  const [loading, setLoading] = useState(false)
  const [showCurrentPassword, setShowCurrentPassword] = useState(false)
  const [showNewPassword, setShowNewPassword] = useState(false)
  const [twoFAEnabled] = useState(user?.two_fa_enabled || false)

  const profileForm = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      nombre_completo: user?.nombre_completo || '',
      telefono: user?.telefono || '',
    },
  })

  const passwordForm = useForm<PasswordForm>({
    resolver: zodResolver(passwordSchema),
    defaultValues: {
      current_password: '',
      new_password: '',
      confirm_password: '',
    },
  })

  const onProfileSubmit = async (data: ProfileForm) => {
    setLoading(true)
    try {
      await api.put('/auth/me', data)
      await refreshUser()
      toast.success('Perfil actualizado')
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Error al actualizar')
    } finally {
      setLoading(false)
    }
  }

  const onPasswordSubmit = async (_data: PasswordForm) => {
    setLoading(true)
    try {
      // Nota: El backend necesitaría endpoint para cambio de contraseña
      // Por ahora simulamos
      toast('Funcionalidad en desarrollo', { icon: 'ℹ️' })
      passwordForm.reset()
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Error al cambiar contraseña')
    } finally {
      setLoading(false)
    }
  }

  const handle2FAToggle = () => {
    if (twoFAEnabled) {
      // Desactivar - navegar a página de desactivación
      navigate('/2fa/disable')
    } else {
      // Activar - navegar a setup
      navigate('/2fa/setup')
    }
  }

  return (
    <div className="main-content">
      <div className="page-header">
        <h1 className="page-title">Mi perfil</h1>
        <p className="page-subtitle">Gestiona tu información personal y seguridad</p>
      </div>

      <div className="grid lg:grid-cols-4 gap-8">
        {/* Sidebar del perfil */}
        <div className="lg:col-span-1">
          <div className="card sticky top-24">
            <div className="card-body text-center">
              <div className="w-24 h-24 mx-auto mb-4 rounded-full bg-clebc-primary flex items-center justify-center text-white text-3xl font-bold">
                {user?.nombre_completo?.charAt(0).toUpperCase() || 'U'}
              </div>
              <h3 className="text-lg font-semibold text-clebc-text">{user?.nombre_completo}</h3>
              <p className="text-sm text-clebc-text-secondary">{user?.email}</p>
              <span className={clsx(
                'inline-block mt-2 px-3 py-1 rounded-full text-xs font-medium',
                user?.rol === 'admin' ? 'bg-red-100 text-red-700' :
                user?.rol === 'rrhh' ? 'bg-blue-100 text-blue-700' :
                'bg-clebc-primary/10 text-clebc-primary'
              )}>
                {user?.rol === 'admin' ? 'Administrador' :
                 user?.rol === 'rrhh' ? 'Recursos Humanos' : 'Empleado'}
              </span>
            </div>
            <div className="border-t border-clebc-secondary-light/50 p-4 space-y-2">
              <button
                onClick={() => setActiveTab('profile')}
                className={clsx(
                  'w-full text-left px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                  activeTab === 'profile'
                    ? 'bg-clebc-primary text-white'
                    : 'text-clebc-text-secondary hover:bg-clebc-background'
                )}
              >
                <Key className="w-4 h-4 inline mr-2" />
                Datos personales
              </button>
              <button
                onClick={() => setActiveTab('password')}
                className={clsx(
                  'w-full text-left px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                  activeTab === 'password'
                    ? 'bg-clebc-primary text-white'
                    : 'text-clebc-text-secondary hover:bg-clebc-background'
                )}
              >
                <Shield className="w-4 h-4 inline mr-2" />
                Contraseña
              </button>
              <button
                onClick={() => setActiveTab('2fa')}
                className={clsx(
                  'w-full text-left px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                  activeTab === '2fa'
                    ? 'bg-clebc-primary text-white'
                    : 'text-clebc-text-secondary hover:bg-clebc-background'
                )}
              >
                <QrCode className="w-4 h-4 inline mr-2" />
                Autenticación 2FA
                {twoFAEnabled && (
                  <span className="ml-2 px-2 py-0.5 text-xs bg-green-100 text-green-700 rounded-full">
                    Activo
                  </span>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Contenido */}
        <div className="lg:col-span-3">
          <div className="card">
            <div className="card-header">
              <h2 className="text-lg font-semibold text-clebc-text">
                {activeTab === 'profile' && 'Datos personales'}
                {activeTab === 'password' && 'Cambiar contraseña'}
                {activeTab === '2fa' && 'Autenticación de dos factores'}
              </h2>
            </div>
            <div className="card-body">
              {activeTab === 'profile' && (
                <form onSubmit={profileForm.handleSubmit(onProfileSubmit)} className="space-y-5 max-w-md">
                  <div className="form-group">
                    <label htmlFor="nombre_completo" className="label">Nombre completo</label>
                    <input
                      {...profileForm.register('nombre_completo')}
                      type="text"
                      id="nombre_completo"
                      className={clsx('input', profileForm.formState.errors.nombre_completo && 'input-error')}
                      required
                    />
                    {profileForm.formState.errors.nombre_completo && (
                      <p className="text-sm text-clebc-error">{profileForm.formState.errors.nombre_completo.message}</p>
                    )}
                  </div>

                  <div className="form-group">
                    <label htmlFor="email" className="label">Email</label>
                    <input
                      type="email"
                      id="email"
                      className="input bg-clebc-background"
                      value={user?.email}
                      readOnly
                    />
                    <p className="text-xs text-clebc-text-secondary">El email no se puede cambiar</p>
                  </div>

                  <div className="form-group">
                    <label htmlFor="telefono" className="label">Teléfono <span className="text-clebc-text-secondary font-normal">(opcional)</span></label>
                    <input
                      {...profileForm.register('telefono')}
                      type="tel"
                      id="telefono"
                      className={clsx('input', profileForm.formState.errors.telefono && 'input-error')}
                    />
                  </div>

                  <div className="form-group">
                    <label className="label">Cédula</label>
                    <input
                      type="text"
                      className="input bg-clebc-background"
                      value={user?.cedula || 'No registrada'}
                      readOnly
                    />
                  </div>

                  <button
                    type="submit"
                    disabled={loading}
                    className="btn btn-primary"
                  >
                    {loading ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Guardando...
                      </>
                    ) : (
                      'Guardar cambios'
                    )}
                  </button>
                </form>
              )}

              {activeTab === 'password' && (
                <form onSubmit={passwordForm.handleSubmit(onPasswordSubmit)} className="space-y-5 max-w-md">
                  <div className="form-group">
                    <label htmlFor="current_password" className="label flex items-center justify-between">
                      Contraseña actual
                      <button
                        type="button"
                        onClick={() => setShowCurrentPassword(!showCurrentPassword)}
                        className="text-sm text-clebc-primary hover:underline"
                      >
                        {showCurrentPassword ? 'Ocultar' : 'Mostrar'}
                      </button>
                    </label>
                    <div className="relative">
                      <input
                        {...passwordForm.register('current_password')}
                        type={showCurrentPassword ? 'text' : 'password'}
                        id="current_password"
                        className={clsx('input pr-12', passwordForm.formState.errors.current_password && 'input-error')}
                        required
                      />
                      <button
                        type="button"
                        onClick={() => setShowCurrentPassword(!showCurrentPassword)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-clebc-text-secondary hover:text-clebc-text"
                      >
                        {showCurrentPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                      </button>
                    </div>
                  </div>

                  <div className="form-group">
                    <label htmlFor="new_password" className="label flex items-center justify-between">
                      Nueva contraseña
                      <button
                        type="button"
                        onClick={() => setShowNewPassword(!showNewPassword)}
                        className="text-sm text-clebc-primary hover:underline"
                      >
                        {showNewPassword ? 'Ocultar' : 'Mostrar'}
                      </button>
                    </label>
                    <div className="relative">
                      <input
                        {...passwordForm.register('new_password')}
                        type={showNewPassword ? 'text' : 'password'}
                        id="new_password"
                        className={clsx('input pr-12', passwordForm.formState.errors.new_password && 'input-error')}
                        required
                      />
                      <button
                        type="button"
                        onClick={() => setShowNewPassword(!showNewPassword)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-clebc-text-secondary hover:text-clebc-text"
                      >
                        {showNewPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                      </button>
                    </div>
                  </div>

                  <div className="form-group">
                    <label htmlFor="confirm_password" className="label">Confirmar nueva contraseña</label>
                    <input
                      {...passwordForm.register('confirm_password')}
                      type={showNewPassword ? 'text' : 'password'}
                      id="confirm_password"
                      className={clsx('input', passwordForm.formState.errors.confirm_password && 'input-error')}
                      required
                    />
                    {passwordForm.formState.errors.confirm_password && (
                      <p className="text-sm text-clebc-error">{passwordForm.formState.errors.confirm_password.message}</p>
                    )}
                  </div>

                  <button
                    type="submit"
                    disabled={loading}
                    className="btn btn-primary"
                  >
                    {loading ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Cambiando...
                      </>
                    ) : (
                      'Cambiar contraseña'
                    )}
                  </button>
                </form>
              )}

              {activeTab === '2fa' && (
                <div className="max-w-xl space-y-6">
                  <div className={clsx(
                    'p-6 rounded-lg border',
                    twoFAEnabled ? 'bg-green-50 border-green-200' : 'bg-clebc-background border-clebc-secondary-light/50'
                  )}>
                    <div className="flex items-start gap-4">
                      <div className={clsx(
                        'w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0',
                        twoFAEnabled ? 'bg-green-100 text-green-600' : 'bg-clebc-primary/10 text-clebc-primary'
                      )}>
                        {twoFAEnabled ? (
                          <Shield className="w-6 h-6" />
                        ) : (
                          <QrCode className="w-6 h-6" />
                        )}
                      </div>
                      <div className="flex-1">
                        <h3 className="font-semibold text-clebc-text">
                          {twoFAEnabled ? '2FA Activado' : '2FA Desactivado'}
                        </h3>
                        <p className="text-clebc-text-secondary mt-1">
                          {twoFAEnabled
                            ? 'Tu cuenta tiene una capa adicional de seguridad. Necesitarás un código de tu app autenticadora para iniciar sesión.'
                            : 'Activa la autenticación de dos factores para mayor seguridad. Usarás un código de 6 dígitos además de tu contraseña.'}
                        </p>
                      </div>
                    </div>
                  </div>

                  <button
                    onClick={handle2FAToggle}
                    disabled={loading}
                    className={clsx(
                      'btn w-full sm:w-auto',
                      twoFAEnabled ? 'btn-outline' : 'btn-primary'
                    )}
                  >
                    {loading ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Procesando...
                      </>
                    ) : twoFAEnabled ? (
                      'Desactivar 2FA'
                    ) : (
                      'Activar 2FA'
                    )}
                  </button>

                  {!twoFAEnabled && (
                    <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50">
                      <h4 className="font-medium text-clebc-text mb-2">¿Cómo funciona?</h4>
                      <ul className="text-sm text-clebc-text-secondary space-y-1">
                        <li>• Escanea el código QR con Google Authenticator, Authy, Microsoft Authenticator, etc.</li>
                        <li>• La app generará códigos de 6 dígitos que cambian cada 30 segundos</li>
                        <li>• Al iniciar sesión, ingresa tu contraseña y luego el código de la app</li>
                        <li>• Recibirás códigos de respaldo para usar si pierdes tu dispositivo</li>
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}