import { useEffect, useState, useRef } from 'react'
import { api, portalApi, type PortalRecibosParams } from '../services/api'
import { Calendar } from 'lucide-react'
import { FileText, Loader2, Download, Eye, ChevronLeft, ChevronRight, Printer, CheckCircle, Clock, XCircle } from 'lucide-react'
import toast from 'react-hot-toast'
import { clsx } from 'clsx'

interface ReciboPortal {
  id: number
  periodo_nombre: string
  fecha_emision: string
  neto_a_cobrar: number
  estado: string
  archivo_pdf_path: string | null
}

type EstadoRecibo = 'borrador' | 'generado' | 'entregado' | 'anulado'

const ESTADO_LABELS: Record<EstadoRecibo, string> = {
  borrador: 'Borrador',
  generado: 'Generado',
  entregado: 'Entregado',
  anulado: 'Anulado',
}

const ESTADO_ICONS: Record<EstadoRecibo, React.ReactNode> = {
  borrador: <Clock className="w-3 h-3" aria-hidden="true" />,
  generado: <FileText className="w-3 h-3" aria-hidden="true" />,
  entregado: <CheckCircle className="w-3 h-3" aria-hidden="true" />,
  anulado: <XCircle className="w-3 h-3" aria-hidden="true" />,
}

export default function Portal() {
  const [recibos, setRecibos] = useState<ReciboPortal[]>([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState<PortalRecibosParams>({
    page: 1,
    page_size: 10,
    periodo_id: undefined,
    anio: new Date().getFullYear(), // Año actual por defecto
  })
  const [periodos, setPeriodos] = useState<any[]>([])
  const [aniosDisponibles, setAniosDisponibles] = useState<number[]>([])
  const [totalItems, setTotalItems] = useState(0)

  // Cargar años disponibles al montar
  useEffect(() => {
    loadAniosDisponibles()
  }, [])

  // Cargar períodos cuando cambia el año
  useEffect(() => {
    loadPeriodos()
  }, [filters.anio])

  // Cargar recibos cuando cambian los filtros
  useEffect(() => {
    loadRecibos()
  }, [filters])

  const loadAniosDisponibles = async () => {
    try {
      const res = await portalApi.getAniosDisponibles()
      const years = res.data.sort((a: number, b: number) => b - a)
      setAniosDisponibles(years)
      
      // Si el año actual no está en la lista, usar el más reciente
      const currentYear = new Date().getFullYear()
      if (!years.includes(currentYear) && years.length > 0) {
        setFilters(prev => ({ ...prev, anio: years[0] }))
      }
    } catch (error) {
      console.error('Error cargando años:', error)
    }
  }

  const loadRecibos = async () => {
    setLoading(true)
    try {
      const res = await portalApi.misRecibos(filters)
      setRecibos(res.data)
      // Try to get total from headers or response
      setTotalItems(res.headers?.['x-total-count'] ? Number(res.headers['x-total-count']) : res.data.length)
    } catch (error) {
      toast.error('Error cargando recibos')
    } finally {
      setLoading(false)
    }
  }

  const loadPeriodos = async () => {
    if (!filters.anio) {
      setPeriodos([])
      return
    }
    try {
      const res = await portalApi.getPeriodosDisponibles(filters.anio)
      setPeriodos(res.data)
      
      // Si el período seleccionado ya no existe en el nuevo año, limpiarlo
      if (filters.periodo_id) {
        const periodoExiste = res.data.some((p: any) => p.id === filters.periodo_id)
        if (!periodoExiste) {
          setFilters(prev => ({ ...prev, periodo_id: undefined, page: 1 }))
        }
      }
    } catch (error) {
      console.error('Error cargando períodos:', error)
    }
  }

  const downloadPdf = async (id: number, periodo: string) => {
    try {
      const res = await api.get(`/portal/mis-recibos/${id}/pdf`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `recibo_${periodo.replace(/\s+/g, '_')}_${id}.pdf`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      toast.success('PDF descargado')
    } catch (error) {
      toast.error('Error descargando PDF')
    }
  }

  const viewHtml = async (id: number) => {
    try {
      const res = await portalApi.viewHtml(id)
      const win = window.open('', '_blank')
      if (!win) {
        toast.error('Permite las ventanas emergentes para ver el recibo')
        return
      }
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/html' }))
      win.location.href = url
    } catch (error) {
      console.error('Error cargando recibo HTML:', error)
      toast.error('Error cargando el recibo')
    }
  }

  const printRecibo = async (id: number) => {
    try {
      const res = await portalApi.viewHtml(id)
      const printWindow = window.open('', '_blank')
      if (!printWindow) {
        toast.error('Permite las ventanas emergentes para imprimir el recibo')
        return
      }
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/html' }))
      printWindow.location.href = url
      
      // Reliable print trigger for blob URLs
      const triggerPrint = () => {
        try {
          printWindow.print()
        } catch (e) {
          console.warn('Print failed:', e)
        }
      }
      
      // Try multiple approaches for reliability
      if (printWindow.document.readyState === 'complete') {
        // Already loaded
        setTimeout(triggerPrint, 100)
      } else {
        // Wait for load
        printWindow.onload = () => setTimeout(triggerPrint, 100)
        // Fallback in case onload doesn't fire
        setTimeout(triggerPrint, 1000)
      }
    } catch (error) {
      console.error('Error cargando recibo para imprimir:', error)
      toast.error('Error preparando impresión')
    }
  }

  const getEstadoBadge = (estado: string) => {
    const badges: Record<string, string> = {
      borrador: 'badge-warning',
      generado: 'badge-info',
      entregado: 'badge-success',
      anulado: 'badge-error',
    }
    return badges[estado] || 'badge'
  }

  const getEstadoLabel = (estado: string) => {
    return ESTADO_LABELS[estado as EstadoRecibo] || estado.charAt(0).toUpperCase() + estado.slice(1)
  }

  const getEstadoIcon = (estado: string) => {
    return ESTADO_ICONS[estado as EstadoRecibo] || <FileText className="w-3 h-3" aria-hidden="true" />
  }

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-VE', {
      style: 'currency',
      currency: 'VES',
      minimumFractionDigits: 2,
    }).format(value)
  }

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('es-VE', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    })
  }

  return (
    <div className="main-content">
      <div className="mb-6">
        <h1 className="page-title">Mi portal de recibos</h1>
        <p className="page-subtitle">Consulta, descarga e imprime tus recibos de pago</p>
      </div>

      {/* Filtros */}
      <div className="card mb-6">
        <div className="card-body">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div className="form-group">
              <label htmlFor="anio" className="label">Año</label>
              <select
                id="anio"
                value={filters.anio || ''}
                onChange={(e) => setFilters((prev) => ({ ...prev, anio: e.target.value ? Number(e.target.value) : undefined, periodo_id: undefined, page: 1 }))}
                className="input"
              >
                {aniosDisponibles.map((anio) => (
                  <option key={anio} value={anio}>{anio}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="periodo_id" className="label">Filtrar por período</label>
              <select
                id="periodo_id"
                value={filters.periodo_id || ''}
                onChange={(e) => setFilters((prev) => ({ ...prev, periodo_id: e.target.value ? Number(e.target.value) : undefined, page: 1 }))}
                className="input"
                disabled={periodos.length === 0}
              >
                <option value="">Todos los períodos</option>
                {periodos.map((p) => (
                  <option key={p.id} value={p.id}>{p.nombre}</option>
                ))}
              </select>
              {periodos.length === 0 && (
                <p className="text-xs text-clebc-text-secondary mt-1">Sin períodos en este año</p>
              )}
            </div>
            <div className="form-group lg:col-span-1">
              <label className="label">Resultados por página</label>
              <select
                value={filters.page_size}
                onChange={(e) => setFilters((prev) => ({ ...prev, page_size: Number(e.target.value), page: 1 }))}
                className="input w-full sm:w-48"
              >
                <option value={5}>5</option>
                <option value={10}>10</option>
                <option value={20}>20</option>
                <option value={50}>50</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Lista de recibos */}
      <div className="card">
        {loading ? (
          <div className="flex justify-center p-8" role="status" aria-label="Cargando recibos">
            <Loader2 className="w-8 h-8 animate-spin text-clebc-primary" aria-hidden="true" />
            <span className="sr-only">Cargando recibos...</span>
          </div>
        ) : recibos.length === 0 ? (
          <div className="card-body text-center py-16" role="status" aria-label="Sin recibos">
            <div className="w-20 h-20 mx-auto mb-4 rounded-full bg-clebc-primary/10 flex items-center justify-center" aria-hidden="true">
              <FileText className="w-10 h-10 text-clebc-primary" />
            </div>
            <h3 className="text-lg font-medium text-clebc-text mb-2">No tienes recibos aún</h3>
            <p className="text-clebc-text-secondary mb-6 max-w-sm mx-auto">
              Los recibos aparecerán aquí cuando RRHH los genere para tu período.
            </p>
            {periodos.length > 0 && (
              <p className="text-xs text-clebc-text-secondary">
                Períodos disponibles: {periodos.map(p => p.nombre).join(', ')}
              </p>
            )}
          </div>
        ) : (
          <>
            <div className="table-container scrollbar-thin" role="region" aria-label="Tabla de recibos" tabIndex={0}>
              <table className="table" role="grid">
                <thead>
                  <tr>
                    <th scope="col">Período</th>
                    <th scope="col">Fecha emisión</th>
                    <th scope="col" className="text-right">Neto a cobrar</th>
                    <th scope="col">Estado</th>
                    <th scope="col" className="w-48">Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {recibos.map((r) => (
                    <tr key={r.id}>
                      <td className="font-medium">{r.periodo_nombre}</td>
                      <td className="text-clebc-text-secondary">{formatDate(r.fecha_emision)}</td>
                      <td className="font-semibold text-clebc-text text-right">{formatCurrency(r.neto_a_cobrar)}</td>
                      <td>
                        <span
                          className={clsx('badge flex items-center gap-1.5', getEstadoBadge(r.estado))}
                          aria-label={`Estado: ${getEstadoLabel(r.estado)}`}
                        >
                          {getEstadoIcon(r.estado)}
                          {getEstadoLabel(r.estado)}
                        </span>
                      </td>
                      <td>
                        <div className="flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => downloadPdf(r.id, r.periodo_nombre)}
                            className="btn btn-ghost btn-sm p-2 text-clebc-text-secondary hover:text-clebc-primary hover:bg-clebc-background rounded-lg"
                            title="Descargar PDF"
                            aria-label={`Descargar PDF de ${r.periodo_nombre}`}
                          >
                            <Download className="w-4 h-4" aria-hidden="true" />
                          </button>
                          <button
                            type="button"
                            onClick={() => viewHtml(r.id)}
                            className="btn btn-ghost btn-sm p-2 text-clebc-text-secondary hover:text-blue-600 hover:bg-clebc-background rounded-lg"
                            title="Ver en navegador"
                            aria-label={`Ver en navegador ${r.periodo_nombre}`}
                          >
                            <Eye className="w-4 h-4" aria-hidden="true" />
                          </button>
                          <button
                            type="button"
                            onClick={() => printRecibo(r.id)}
                            className="btn btn-ghost btn-sm p-2 text-clebc-text-secondary hover:text-green-600 hover:bg-clebc-background rounded-lg"
                            title="Imprimir"
                            aria-label={`Imprimir ${r.periodo_nombre}`}
                          >
                            <Printer className="w-4 h-4" aria-hidden="true" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Paginación */}
            <div className="card-footer flex flex-col sm:flex-row items-center justify-between gap-4">
              <div className="text-sm text-clebc-text-secondary">
                {totalItems > 0
                  ? `Mostrando ${(((filters.page ?? 1) - 1) * (filters.page_size ?? 10)) + 1} - ${Math.min((filters.page ?? 1) * (filters.page_size ?? 10), totalItems)} de ${totalItems} recibos`
                  : `Mostrando ${recibos.length} recibos`}
              </div>
              <div className="flex items-center gap-2">
                <select
                  value={filters.page_size ?? 10}
                  onChange={(e) => setFilters((prev) => ({ ...prev, page_size: Number(e.target.value), page: 1 }))}
                  className="input w-auto py-1.5 text-sm"
                  aria-label="Elementos por página"
                >
                  <option value={5}>5</option>
                  <option value={10}>10</option>
                  <option value={20}>20</option>
                  <option value={50}>50</option>
                </select>
                <button
                  onClick={() => setFilters((prev) => ({ ...prev, page: (prev.page ?? 1) - 1 }))}
                  disabled={(filters.page ?? 1) <= 1}
                  className="btn btn-outline btn-sm"
                  aria-label="Página anterior"
                  aria-disabled={(filters.page ?? 1) <= 1}
                >
                  <ChevronLeft className="w-4 h-4" aria-hidden="true" />
                  <span className="hidden sm:inline">Anterior</span>
                </button>
                <span className="text-sm text-clebc-text-secondary px-2" aria-live="polite">
                  Página {filters.page ?? 1} de {Math.ceil(totalItems / (filters.page_size ?? 10)) || 1}
                </span>
                <button
                  onClick={() => setFilters((prev) => ({ ...prev, page: (prev.page ?? 1) + 1 }))}
                  disabled={recibos.length < (filters.page_size ?? 10) || ((filters.page ?? 1) * (filters.page_size ?? 10)) >= totalItems}
                  className="btn btn-outline btn-sm"
                  aria-label="Página siguiente"
                  aria-disabled={recibos.length < (filters.page_size ?? 10) || ((filters.page ?? 1) * (filters.page_size ?? 10)) >= totalItems}
                >
                  <span className="hidden sm:inline">Siguiente</span>
                  <ChevronRight className="w-4 h-4" aria-hidden="true" />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}