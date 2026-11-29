import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  LayoutDashboard,
  Users,
  Calendar,
  Upload,
  FileText,
  Briefcase,
  Settings,
  LogOut,
  User,
  ChevronLeft,
  ChevronRight,
  Menu,
  Bell,
} from 'lucide-react'
import { useState } from 'react'
import { clsx } from 'clsx'
import { useConfiguracionPublica } from '../hooks/useConfiguracionPublica'
import NotificationBell from './NotificationBell'

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard, roles: ['admin', 'rrhh', 'empleado'] },
  { name: 'Empleados', href: '/empleados', icon: Users, roles: ['admin', 'rrhh'] },
  { name: 'Períodos', href: '/periodos', icon: Calendar, roles: ['admin', 'rrhh'] },
  { name: 'Cargas Masivas', href: '/cargas', icon: Upload, roles: ['admin', 'rrhh'] },
  { name: 'Recibos', href: '/recibos', icon: FileText, roles: ['admin', 'rrhh'] },
  { name: 'Mi Portal', href: '/portal', icon: Briefcase, roles: ['empleado'] },
  { name: 'Administración', href: '/admin', icon: Settings, roles: ['admin'] },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [collapsed, setCollapsed] = useState(false)
  const { config, logoUrl, onLogoError } = useConfiguracionPublica()

  const filteredNav = navigation.filter((item) =>
    user ? item.roles.includes(user.rol) : false
  )

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="page-container flex h-screen overflow-hidden">
      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed inset-y-0 left-0 z-40 bg-clebc-card border-r border-clebc-secondary-light/50 transition-all duration-300',
          collapsed ? 'w-16' : 'w-64',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
        aria-label="Sidebar"
      >
        <div className="flex h-full flex-col">
          {/* Logo */}
          <div className={clsx('flex h-16 items-center px-4 border-b border-clebc-secondary-light/50', collapsed && 'justify-center')}>
            <Link to="/dashboard" className="flex items-center gap-3 min-w-0" title={config?.nombre_sistema || 'CLEBC'}>
              <img
                src={logoUrl}
                onError={onLogoError}
                alt={config?.nombre_sistema || 'CLEBC'}
                className="w-10 h-10 rounded-lg object-contain flex-shrink-0"
              />
              {!collapsed && (
                <span className="font-bold text-lg text-clebc-text truncate">
                  {config?.nombre_sistema || 'CLEBC'}
                </span>
              )}
            </Link>
          </div>

          {/* Navegación */}
          <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Main navigation">
            {filteredNav.map((item) => (
              <NavLink
                key={item.name}
                to={item.href}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  clsx(
                    'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200',
                    isActive
                      ? 'bg-clebc-primary text-white shadow-sm'
                      : 'text-clebc-text-secondary hover:bg-clebc-background hover:text-clebc-text',
                    collapsed && 'justify-center'
                  )
                }
                title={collapsed ? item.name : undefined}
              >
                <item.icon className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
                {!collapsed && <span>{item.name}</span>}
              </NavLink>
            ))}
          </nav>

          {/* Usuario y controles */}
          <div className={clsx('p-3 border-t border-clebc-secondary-light/50', collapsed && 'items-center')}>
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-full bg-clebc-primary flex items-center justify-center text-white font-medium flex-shrink-0">
                {user?.nombre_completo?.charAt(0).toUpperCase() || 'U'}
              </div>
              {!collapsed && (
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-clebc-text truncate">{user?.nombre_completo}</p>
                  <p className="text-xs text-clebc-text-secondary capitalize">{user?.rol}</p>
                </div>
              )}
            </div>
            {!collapsed && (
              <div className="mt-3 flex items-center gap-2">
                <NavLink
                  to="/profile"
                  className="btn btn-ghost btn-sm flex-1 justify-center"
                >
                  <User className="w-4 h-4" />
                  <span>Perfil</span>
                </NavLink>
                <button
                  onClick={handleLogout}
                  className="btn btn-ghost btn-sm flex-1 justify-center text-clebc-error hover:bg-red-50"
                >
                  <LogOut className="w-4 h-4" />
                  <span>Salir</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Overlay para móvil */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Contenido principal */}
      <div
        className={clsx(
          'flex-1 flex flex-col min-w-0 transition-all duration-300',
          collapsed ? 'lg:pl-16' : 'lg:pl-64'
        )}
      >
        {/* Header superior */}
        <header className="sticky top-0 z-20 bg-clebc-card border-b border-clebc-secondary-light/50">
          <div className="flex h-16 items-center justify-between px-4 sm:px-6">
            <div className="flex items-center gap-4">
              <button
                onClick={() => setSidebarOpen(true)}
                className="lg:hidden btn btn-ghost btn-sm"
                aria-label="Abrir menú"
              >
                <Menu className="w-5 h-5" />
              </button>
              <Link to="/dashboard" className="lg:hidden flex items-center gap-2 min-w-0" aria-label="Ir al inicio">
                <img
                  src={logoUrl}
                  onError={onLogoError}
                  alt={config?.nombre_sistema || 'CLEBC'}
                  className="w-8 h-8 object-contain flex-shrink-0"
                />
                <span className="font-semibold text-sm text-clebc-text truncate max-w-[10rem]">
                  {config?.nombre_sistema || 'CLEBC'}
                </span>
              </Link>
              <button
                onClick={() => setCollapsed(!collapsed)}
                className="hidden lg:flex btn btn-ghost btn-sm"
                aria-label={collapsed ? 'Expandir sidebar' : 'Colapsar sidebar'}
              >
                {collapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
              </button>
            </div>

            <div className="flex items-center gap-4">
              <NotificationBell onNotificationRead={() => {}} />
              <div className="hidden sm:block text-right">
                <p className="text-sm font-medium text-clebc-text">{user?.nombre_completo}</p>
                <p className="text-xs text-clebc-text-secondary capitalize">{user?.rol}</p>
              </div>
              <div className="w-8 h-8 rounded-full bg-clebc-primary flex items-center justify-center text-white font-medium">
                {user?.nombre_completo?.charAt(0).toUpperCase() || 'U'}
              </div>
            </div>
          </div>
        </header>

        {/* Contenido */}
        <main className="flex-1 overflow-y-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

// Helper para Link (importar de react-router-dom)
import { Link } from 'react-router-dom'