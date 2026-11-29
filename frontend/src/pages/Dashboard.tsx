import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { api, adminApi, type PeriodoResponse } from '../services/api'
import {
  Users,
  Calendar,
  FileText,
  Upload,
  Briefcase,
  ChevronRight,
  Shield,
  Building2,
  BriefcaseBusiness,
  HelpCircle,
  Loader2,
  ShieldCheck,
  X,
} from 'lucide-react'
import { clsx } from 'clsx'
import { VerificationModule } from '@/components/VerificationModule'

interface StatsCardProps {
  title: string
  value: string | number
  icon: React.ReactNode
  color: string
  href?: string
  change?: string
  changeType?: 'up' | 'down' | 'neutral'
  roles?: string[]
  children?: React.ReactNode
}

function StatsCard({ title, value, icon, color, href, change, changeType, roles, children }: StatsCardProps) {
  const { user } = useAuth()
  if (roles && user && !roles.includes(user.rol)) return null

  return (
    <Link
      to={href || '#'}
      className={clsx(
        'card p-6 hover:shadow-card-hover transition-all duration-200',
        href && 'cursor-pointer'
      )}
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-clebc-text-secondary">{title}</p>
          <p className="text-3xl font-bold text-clebc-text mt-1">{value}</p>
          {change && (
            <p className={clsx(
              'text-sm mt-2 flex items-center gap-1',
              changeType === 'up' ? 'text-green-600' :
              changeType === 'down' ? 'text-red-600' : 'text-clebc-text-secondary'
            )}>
              {change}
            </p>
          )}
          {children && <div className="mt-4">{children}</div>}
        </div>
        <div className={clsx('w-12 h-12 rounded-xl flex items-center justify-center', color)}>
          {icon}
        </div>
      </div>
    </Link>
  )
}

interface QuickActionProps {
  title: string
  description: string
  icon: React.ReactNode
  href?: string
  color: string
  roles?: string[]
  onClick?: () => void
}

function QuickAction({ title, description, icon, href, color, roles, onClick }: QuickActionProps) {
  const { user } = useAuth()
  if (roles && user && !roles.includes(user.rol)) return null

  const content = (
    <div className="card p-5 hover:shadow-card-hover transition-all duration-200 group cursor-pointer">
      <div className="flex items-start gap-4">
        <div className={clsx('w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0', color)}>
          {icon}
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-clebc-text group-hover:text-clebc-primary transition-colors">
            {title}
          </h3>
          <p className="text-sm text-clebc-text-secondary mt-1">{description}</p>
        </div>
        <ChevronRight className="w-5 h-5 text-clebc-text-secondary group-hover:text-clebc-primary transition-colors" />
      </div>
    </div>
  )

  if (onClick) {
    return <div onClick={onClick}>{content}</div>
  }

  return <Link to={href!}>{content}</Link>
}

// Tipo para el breakdown de trabajadores
interface TrabajadoresBreakdown {
  FIJO: number
  CONTRATADO: number
  OBRERO: number
  JUBILADO: number
  PENSIONADO: number
  total: number
}

// Tipo para la última carga
interface UltimaCarga {
  id: number
  archivo_original: string
  tipo_archivo: string
  estado: string
  registros_procesados: number
  registros_exitosos: number
  registros_con_error: number
  creado_en: string
  finalizado_en?: string | null
  empleados_creados: number
  empleados_actualizados: number
  periodos_creados: number
  recibos_creados: number
  recibos_duplicados: number
}

// Tipo para meses cargados
interface MesCargado {
  anio: number
  mes: number
  nombre: string
  periodos: number
  estado: string
}

interface PeriodosMesesResponse {
  meses_cargados: MesCargado[]
}

const MESES = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]

const TIPO_EMPLEADO_LABELS: Record<string, { label: string; icon: React.ReactNode; color: string }> = {
  FIJO: { label: 'Empleados', icon: <Users className="w-4 h-4" />, color: 'text-blue-600' },
  CONTRATADO: { label: 'Contratados', icon: <BriefcaseBusiness className="w-4 h-4" />, color: 'text-green-600' },
  OBRERO: { label: 'Obreros', icon: <Building2 className="w-4 h-4" />, color: 'text-amber-600' },
  JUBILADO: { label: 'Jubilados', icon: <HelpCircle className="w-4 h-4" />, color: 'text-purple-600' },
  PENSIONADO: { label: 'Pensionados', icon: <Shield className="w-4 h-4" />, color: 'text-red-600' },
}

export default function Dashboard() {
  const { user } = useAuth()
  
  // Stats principales
  const [stats, setStats] = useState({
    totalTrabajadores: 0,
    totalRecibos: 0,
    periodoActual: 'Cargando...',
  })
  
  // Datos extendidos
  const [trabajadoresBreakdown, setTrabajadoresBreakdown] = useState<TrabajadoresBreakdown | null>(null)
  const [ultimaCarga, setUltimaCarga] = useState<UltimaCarga | null>(null)
  const [mesesCargados, setMesesCargados] = useState<MesCargado[]>([])
  
  const [loading, setLoading] = useState(true)
  const [showVerificationModal, setShowVerificationModal] = useState(false)

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        // Cargar todas las estadísticas en paralelo
        const [
          periodosRes,
          estadisticasRes,
          breakdownRes,
          ultimaCargaRes,
          mesesRes,
        ] = await Promise.all([
          api.get('/periodos?page_size=5'),
          api.get('/admin/estadisticas'),
          adminApi.trabajadoresBreakdown(),
          adminApi.ultimaCarga().catch(() => null), // Puede no haber cargas
          adminApi.periodosMesesCargados(),
        ])

        const periodoActual = periodosRes.data.find((p: PeriodoResponse) => p.estado === 'abierto' || p.estado === 'procesando')
          || periodosRes.data[0]

        setStats({
          totalTrabajadores: estadisticasRes.data.total_empleados || 0,
          totalRecibos: estadisticasRes.data.recibos_generados || 0,
          periodoActual: periodoActual?.nombre || 'Sin período activo',
        })

        setTrabajadoresBreakdown(breakdownRes.data)
        setUltimaCarga(ultimaCargaRes.data)
        setMesesCargados(mesesRes.data.meses_cargados || [])
        
      } catch (error) {
        console.error('Error cargando dashboard:', error)
      } finally {
        setLoading(false)
      }
    }

    loadDashboard()
  }, [])

  if (loading) {
    return (
      <div className="page-container flex items-center justify-center h-[calc(100vh-4rem)]">
        <Loader2 className="w-8 h-8 animate-spin text-clebc-primary" />
      </div>
    )
  }

  const isRRHH = user?.rol === 'admin' || user?.rol === 'rrhh'
  const isEmpleado = user?.rol === 'empleado'

  // Calcular total del breakdown
  const totalBreakdown = trabajadoresBreakdown?.total || 0

  return (
    <div className="main-content">
      {/* Header */}
      <div className="page-header">
        <h1 className="page-title">Dashboard</h1>
        <p className="page-subtitle">
          Bienvenido, {user?.nombre_completo?.split(' ')[0] || 'Usuario'}
        </p>
      </div>

      {/* Stats Cards - 3 tarjetas principales */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
        {/* 1. Total Trabajadores con breakdown */}
        <StatsCard
          title="Total Trabajadores"
          value={stats.totalTrabajadores}
          icon={<Users className="w-6 h-6" />}
          color="bg-clebc-primary/10 text-clebc-primary"
          href="/empleados"
          roles={['admin', 'rrhh']}
          children={
            trabajadoresBreakdown && (
              <div className="grid grid-cols-2 gap-2 text-xs">
                {Object.entries(TIPO_EMPLEADO_LABELS).map(([key, { label, icon, color }]) => (
                  <div key={key} className="flex items-center gap-2 px-2 py-1 rounded bg-clebc-background">
                    <span className={clsx(color)}>{icon}</span>
                    <span className="font-medium text-clebc-text-secondary">{label}</span>
                    <span className="font-bold text-clebc-text ml-auto">{trabajadoresBreakdown[key as keyof TrabajadoresBreakdown] || 0}</span>
                  </div>
                ))}
              </div>
            )
          }
        />

        {/* 2. Meses Cargados (reemplaza Período Actual) */}
        <StatsCard
          title="Meses Cargados"
          value={mesesCargados.length}
          icon={<Calendar className="w-6 h-6" />}
          color="bg-clebc-secondary/10 text-clebc-secondary"
          href="/periodos"
          roles={['admin', 'rrhh']}
          children={
            mesesCargados.length > 0 && (
              <div className="space-y-1 max-h-32 overflow-y-auto">
                {mesesCargados.slice(0, 6).map((mes) => (
                  <div key={`${mes.anio}-${mes.mes}`} className="flex items-center justify-between px-2 py-1 text-xs rounded bg-clebc-background">
                    <span className="font-medium text-clebc-text">{mes.nombre}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-clebc-text-secondary">{mes.periodos} quincenas</span>
                      <span className={clsx(
                        'px-1.5 py-0.5 rounded text-[10px] font-medium',
                        mes.estado === 'abierto' && 'bg-blue-100 text-blue-700',
                        mes.estado === 'procesando' && 'bg-yellow-100 text-yellow-700',
                        mes.estado === 'cerrado' && 'bg-green-100 text-green-700',
                        mes.estado === 'publicado' && 'bg-purple-100 text-purple-700'
                      )}>
                        {mes.estado.charAt(0).toUpperCase() + mes.estado.slice(1)}
                      </span>
                    </div>
                  </div>
                ))}
                {mesesCargados.length > 6 && (
                  <div className="text-center text-xs text-clebc-text-secondary pt-1">
                    +{mesesCargados.length - 6} meses más
                  </div>
                )}
              </div>
            )
          }
        />

        {/* 3. Última Carga (reemplaza Cargas Recientes) */}
        <StatsCard
          title="Última Carga"
          value={ultimaCarga ? 'Completada' : 'Sin cargas'}
          icon={<Upload className="w-6 h-6" />}
          color={ultimaCarga ? 'bg-blue-100 text-blue-600' : 'bg-gray-100 text-gray-500'}
          href="/cargas"
          roles={['admin', 'rrhh']}
          children={
            ultimaCarga && (
              <div className="space-y-2 text-xs">
                <div className="flex items-center justify-between px-2 py-1 rounded bg-clebc-background">
                  <span className="text-clebc-text-secondary">Archivo</span>
                  <span className="font-medium text-clebc-text truncate max-w-[150px]">{ultimaCarga.archivo_original}</span>
                </div>
                <div className="flex items-center justify-between px-2 py-1 rounded bg-clebc-background">
                  <span className="text-clebc-text-secondary">Procesados</span>
                  <span className="font-bold text-clebc-text">{ultimaCarga.registros_procesados}</span>
                </div>
                <div className="flex items-center justify-between px-2 py-1 rounded bg-clebc-background">
                  <span className="text-clebc-text-secondary">Exitosos</span>
                  <span className="font-bold text-green-600">{ultimaCarga.registros_exitosos}</span>
                </div>
                <div className="flex items-center justify-between px-2 py-1 rounded bg-clebc-background">
                  <span className="text-clebc-text-secondary">Errores</span>
                  <span className="font-bold text-red-600">{ultimaCarga.registros_con_error}</span>
                </div>
                <div className="flex items-center justify-between px-2 py-1 rounded bg-clebc-background">
                  <span className="text-clebc-text-secondary">Fecha</span>
                  <span className="font-medium text-clebc-text">{new Date(ultimaCarga.creado_en).toLocaleDateString('es-VE', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })}</span>
                </div>
              </div>
            )
          }
        />
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
        <h2 className="text-lg font-semibold text-clebc-text md:col-span-2 lg:col-span-3">Acciones rápidas</h2>
        
        {isRRHH && (
          <>
            <QuickAction
              title="Cargar nómina"
              description="Subir archivo CSV, XLSX o PDF con datos de recibos"
              icon={<Upload className="w-6 h-6" />}
              href="/cargas"
              color="bg-clebc-primary/10 text-clebc-primary"
              roles={['admin', 'rrhh']}
            />
            <QuickAction
              title="Gestionar trabajadores"
              description="Crear, editar y ver empleados del sistema"
              icon={<Users className="w-6 h-6" />}
              href="/empleados"
              color="bg-blue-100 text-blue-600"
              roles={['admin', 'rrhh']}
            />
            <QuickAction
              title="Crear período"
              description="Definir nueva quincena para procesar nómina"
              icon={<Calendar className="w-6 h-6" />}
              href="/periodos"
              color="bg-green-100 text-green-600"
              roles={['admin', 'rrhh']}
            />
            <QuickAction
              title="Ver recibos"
              description="Consultar y descargar recibos generados"
              icon={<FileText className="w-6 h-6" />}
              href="/recibos"
              color="bg-purple-100 text-purple-600"
              roles={['admin', 'rrhh']}
            />
            <QuickAction
              title="Verificar Recibo"
              description="Verifica la autenticidad de un recibo mediante su código"
              icon={<ShieldCheck className="w-5 h-5" />}
              color="bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300"
              roles={['admin', 'rrhh', 'empleado']}
              onClick={() => setShowVerificationModal(true)}
            />
          </>
        )}

        {isEmpleado && (
          <QuickAction
            title="Ver mis recibos"
            description="Consultar y descargar tus recibos de pago"
            icon={<Briefcase className="w-6 h-6" />}
            href="/portal"
            color="bg-clebc-primary/10 text-clebc-primary"
            roles={['empleado']}
          />
        )}

        {user?.rol === 'admin' && (
          <QuickAction
            title="Administración"
            description="Gestión de usuarios, auditoría y configuración"
            icon={<Shield className="w-6 h-6" />}
            href="/admin"
            color="bg-red-100 text-red-600"
            roles={['admin']}
          />
        )}
      </div>

      {/* Verification Modal */}
      {showVerificationModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
          <div className="w-full max-w-md bg-white dark:bg-clebc-card rounded-2xl shadow-xl">
            <div className="card-header flex items-center justify-between p-4 border-b">
              <h2 className="text-lg font-semibold">Verificar Recibo</h2>
              <button onClick={() => setShowVerificationModal(false)} className="text-clebc-text-secondary hover:text-clebc-text">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="card-body p-4">
              <VerificationModule onClose={() => setShowVerificationModal(false)} />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}