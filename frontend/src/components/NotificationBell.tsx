import { useState, useEffect, useRef, useCallback } from 'react'
import {
  Bell,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  FileText,
  Calendar,
  Upload,
  Settings,
  Loader2,
  Check,
} from 'lucide-react'
import { clsx } from 'clsx'
import { notificacionesApi, type Notificacion, type TipoNotificacion } from '@/services/api'
import toast from 'react-hot-toast'

interface NotificationBellProps {
  onNotificationRead?: () => void
}

// Mapeo de iconos y colores por tipo de notificación
const NOTIFICATION_ICONS: Record<TipoNotificacion, { icon: React.ReactNode; color: string }> = {
  success: { icon: <CheckCircle2 className="w-4 h-4 text-green-500" />, color: 'text-green-500' },
  warning: { icon: <AlertTriangle className="w-4 h-4 text-amber-500" />, color: 'text-amber-500' },
  error: { icon: <XCircle className="w-4 h-4 text-red-500" />, color: 'text-red-500' },
  recibo_generado: { icon: <FileText className="w-4 h-4 text-blue-500" />, color: 'text-blue-500' },
  recibo_entregado: { icon: <FileText className="w-4 h-4 text-blue-500" />, color: 'text-blue-500' },
  periodo_cercano: { icon: <Calendar className="w-4 h-4 text-purple-500" />, color: 'text-purple-500' },
  carga_exitosa: { icon: <Upload className="w-4 h-4 text-indigo-500" />, color: 'text-indigo-500' },
  carga_fallida: { icon: <Upload className="w-4 h-4 text-indigo-500" />, color: 'text-indigo-500' },
  sistema: { icon: <Settings className="w-4 h-4 text-gray-500" />, color: 'text-gray-500' },
  info: { icon: <Bell className="w-4 h-4 text-gray-500" />, color: 'text-gray-500' },
}

// Formatear tiempo relativo en español
const formatRelativeTime = (dateString: string): string => {
  const date = new Date(dateString)
  const now = new Date()
  const diffMs = now.getTime() - date.getTime()
  const diffSecs = Math.floor(diffMs / 1000)
  const diffMins = Math.floor(diffSecs / 60)
  const diffHours = Math.floor(diffMins / 60)
  const diffDays = Math.floor(diffHours / 24)

  if (diffSecs < 60) {
    return 'hace un momento'
  }
  if (diffMins < 60) {
    return `hace ${diffMins} min`
  }
  if (diffHours < 24) {
    return `hace ${diffHours} h`
  }
  if (diffDays === 1) {
    return 'ayer'
  }
  if (diffDays < 7) {
    return `hace ${diffDays} días`
  }
  // Para más de una semana, mostrar fecha corta
  return date.toLocaleDateString('es-VE', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  })
}

// Hook para detectar click fuera
const useClickOutside = (ref: React.RefObject<HTMLDivElement | null>, handler: () => void) => {
  useEffect(() => {
    const listener = (event: MouseEvent | TouchEvent) => {
      if (!ref.current || ref.current.contains(event.target as Node)) {
        return
      }
      handler()
    }
    document.addEventListener('mousedown', listener)
    document.addEventListener('touchstart', listener)
    return () => {
      document.removeEventListener('mousedown', listener)
      document.removeEventListener('touchstart', listener)
    }
  }, [ref, handler])
}

// Hook para tecla Escape
const useEscapeKey = (handler: () => void) => {
  useEffect(() => {
    const listener = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        handler()
      }
    }
    document.addEventListener('keydown', listener)
    return () => document.removeEventListener('keydown', listener)
  }, [handler])
}

export default function NotificationBell({ onNotificationRead }: NotificationBellProps) {
  const [unreadCount, setUnreadCount] = useState(0)
  const [notifications, setNotifications] = useState<Notificacion[]>([])
  const [isOpen, setIsOpen] = useState(false)
  const [isLoadingList, setIsLoadingList] = useState(false)
  const [isMarkingAllRead, setIsMarkingAllRead] = useState(false)

  const dropdownRef = useRef<HTMLDivElement>(null)
  const bellButtonRef = useRef<HTMLButtonElement>(null)

  // Cerrar dropdown al click fuera
  useClickOutside(dropdownRef, () => setIsOpen(false))
  // Cerrar dropdown con Escape
  useEscapeKey(() => setIsOpen(false))

  // Obtener contador de no leídas
  const fetchUnreadCount = useCallback(async () => {
    try {
      const res = await notificacionesApi.countUnread()
      setUnreadCount(res.data.count || 0)
    } catch (error) {
      console.error('Error fetching unread count:', error)
    }
  }, [])

  // Obtener lista de notificaciones
  const fetchNotifications = useCallback(async () => {
    setIsLoadingList(true)
    try {
      const res = await notificacionesApi.list({ page_size: 20 })
      setNotifications(res.data)
    } catch (error) {
      console.error('Error fetching notifications:', error)
      toast.error('Error cargando notificaciones')
    } finally {
      setIsLoadingList(false)
    }
  }, [])

  // Cargar contador al montar y cada 30s
  useEffect(() => {
    fetchUnreadCount()
    const interval = setInterval(fetchUnreadCount, 30000) // 30 segundos
    return () => clearInterval(interval)
  }, [fetchUnreadCount])

  // Cargar lista al abrir dropdown
  useEffect(() => {
    if (isOpen) {
      fetchNotifications()
    }
  }, [isOpen, fetchNotifications])

  // Marcar una notificación como leída
  const handleMarkAsRead = async (notification: Notificacion) => {
    if (notification.leida) return

    try {
      await notificacionesApi.markAsRead(notification.id)
      setNotifications((prev) =>
        prev.map((n) => (n.id === notification.id ? { ...n, leida: true, leida_en: new Date().toISOString() } : n))
      )
      setUnreadCount((prev) => Math.max(0, prev - 1))
      onNotificationRead?.()

      // Navegar si hay datos_extra
      if (notification.datos_extra) {
        try {
          const data = JSON.parse(notification.datos_extra)
          if (data.url) {
            window.location.href = data.url
          }
        } catch {
          // datos_extra no es JSON válido o no tiene url, ignorar
        }
      }
    } catch (error) {
      console.error('Error marking notification as read:', error)
      toast.error('Error marcando como leída')
    }
  }

  // Marcar todas como leídas
  const handleMarkAllAsRead = async () => {
    setIsMarkingAllRead(true)
    try {
      await notificacionesApi.markAllAsRead()
      setNotifications((prev) =>
        prev.map((n) => ({ ...n, leida: true, leida_en: new Date().toISOString() }))
      )
      setUnreadCount(0)
      onNotificationRead?.()
      toast.success('Todas las notificaciones marcadas como leídas')
    } catch (error) {
      console.error('Error marking all as read:', error)
      toast.error('Error marcando todas como leídas')
    } finally {
      setIsMarkingAllRead(false)
    }
  }

  // Toggle dropdown
  const toggleDropdown = (e: React.MouseEvent) => {
    e.stopPropagation()
    setIsOpen((prev) => !prev)
  }

  // Cerrar dropdown
  const closeDropdown = () => setIsOpen(false)

  // Renderizar icono según tipo
  const getNotificationIcon = (tipo: TipoNotificacion) => {
    return NOTIFICATION_ICONS[tipo] || NOTIFICATION_ICONS.info
  }

  // Verificar si hay notificaciones no leídas
  const hasUnread = notifications.some((n) => !n.leida)

  return (
    <div className="relative" ref={dropdownRef}>
      {/* Botón de la campana */}
      <button
        ref={bellButtonRef}
        onClick={toggleDropdown}
        className={clsx(
          'relative p-2 rounded-lg transition-colors',
          'hover:bg-clebc-background text-clebc-text-secondary hover:text-clebc-text',
          'focus:outline-none focus:ring-2 focus:ring-clebc-primary focus:ring-offset-2'
        )}
        aria-label={unreadCount > 0 ? `${unreadCount} notificaciones sin leer` : 'Sin notificaciones nuevas'}
        aria-expanded={isOpen}
        aria-haspopup="true"
        type="button"
      >
        <Bell className="w-5 h-5" aria-hidden="true" />
        {unreadCount > 0 && (
          <span
            className={clsx(
              'absolute -top-1 -right-1 flex items-center justify-center',
              'bg-clebc-error text-white text-[10px] font-bold',
              'rounded-full min-w-[18px] h-[18px] px-1',
              'border-2 border-clebc-card shadow-sm'
            )}
            aria-label={`${unreadCount} no leídas`}
          >
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div
          className={clsx(
            'dropdown w-80 md:w-96 right-0 mt-2',
            'bg-clebc-card rounded-lg shadow-lg border border-clebc-secondary-light/50',
            'z-50 overflow-hidden'
          )}
          role="menu"
          aria-label="Notificaciones"
        >
          {/* Header del dropdown */}
          <div className="flex items-center justify-between px-4 py-3 border-b border-clebc-secondary-light/50">
            <h3 className="font-semibold text-clebc-text">Notificaciones</h3>
            {hasUnread && (
              <button
                onClick={handleMarkAllAsRead}
                disabled={isMarkingAllRead}
                className={clsx(
                  'text-sm text-clebc-primary hover:text-clebc-primary-hover',
                  'font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed',
                  'flex items-center gap-1'
                )}
                aria-label="Marcar todas como leídas"
              >
                {isMarkingAllRead ? (
                  <Loader2 className="w-3 h-3 animate-spin" aria-hidden="true" />
                ) : (
                  <>
                    <Check className="w-3 h-3" aria-hidden="true" />
                    Marcar todas leídas
                  </>
                )}
              </button>
            )}
          </div>

          {/* Contenido del dropdown */}
          <div className="max-h-[400px] overflow-y-auto scrollbar-thin">
            {isLoadingList ? (
              // Loading state
              <div className="flex items-center justify-center p-8" role="status" aria-label="Cargando notificaciones">
                <Loader2 className="w-6 h-6 animate-spin text-clebc-primary" aria-hidden="true" />
                <span className="sr-only">Cargando notificaciones...</span>
              </div>
            ) : notifications.length === 0 ? (
              // Empty state
              <div className="p-8 text-center" role="status" aria-label="Sin notificaciones">
                <div className="w-16 h-16 mx-auto mb-3 rounded-full bg-clebc-primary/10 flex items-center justify-center" aria-hidden="true">
                  <Bell className="w-8 h-8 text-clebc-primary" />
                </div>
                <p className="text-clebc-text-secondary">Sin notificaciones</p>
                <p className="text-xs text-clebc-text-secondary mt-1">Cuando tengas nuevas notificaciones aparecerán aquí</p>
              </div>
            ) : (
              // Lista de notificaciones
              <ul className="py-1" role="list" aria-label="Lista de notificaciones">
                {notifications.map((notification) => {
                  const { icon, color } = getNotificationIcon(notification.tipo)
                  const isUnread = !notification.leida

                  return (
                    <li
                      key={notification.id}
                      className={clsx(
                        'px-4 py-3 hover:bg-clebc-background transition-colors cursor-pointer',
                        'flex items-start gap-3',
                        isUnread ? 'bg-clebc-primary/5' : ''
                      )}
                      role="menuitem"
                      tabIndex={0}
                      onClick={() => {
                        handleMarkAsRead(notification)
                        closeDropdown()
                      }}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault()
                          handleMarkAsRead(notification)
                          closeDropdown()
                        }
                      }}
                      aria-label={isUnread ? 'No leída' : 'Leída'}
                    >
                      {/* Icono de tipo */}
                      <div
                        className={clsx(
                          'flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center',
                          isUnread ? 'bg-current/10' : 'bg-clebc-background',
                          color
                        )}
                        aria-hidden="true"
                      >
                        {icon}
                      </div>

                      {/* Contenido */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-2">
                          <h4 className={clsx('font-medium text-clebc-text truncate', isUnread ? 'font-semibold' : '')}>
                            {notification.titulo}
                          </h4>
                          {isUnread && (
                            <span
                              className={clsx(
                                'flex-shrink-0 w-2 h-2 rounded-full bg-clebc-primary',
                                'mt-1.5'
                              )}
                              aria-label="No leída"
                            />
                          )}
                        </div>
                        <p className="text-sm text-clebc-text-secondary mt-1 line-clamp-2">{notification.mensaje}</p>
                        <p className="text-xs text-clebc-text-secondary mt-2">{formatRelativeTime(notification.creado_en)}</p>
                      </div>
                    </li>
                  )
                })}
              </ul>
            )}

            {/* Footer con botón marcar todas leídas si hay no leídas y no está en header */}
            {hasUnread && notifications.length > 0 && (
              <div className="px-4 py-3 border-t border-clebc-secondary-light/50">
                <button
                  onClick={handleMarkAllAsRead}
                  disabled={isMarkingAllRead}
                  className={clsx(
                    'w-full text-sm text-clebc-primary hover:text-clebc-primary-hover',
                    'font-medium py-2 transition-colors disabled:opacity-50 disabled:cursor-not-allowed',
                    'flex items-center justify-center gap-1'
                  )}
                >
                  {isMarkingAllRead ? (
                    <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                  ) : (
                    <>
                      <Check className="w-4 h-4" aria-hidden="true" />
                      Marcar todas como leídas
                    </>
                  )}
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}