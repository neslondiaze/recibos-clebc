import { useEffect, useState, useRef } from 'react'
import { api, type PortalRecibosParams } from '../services/api'
import { FileText, Loader2, Download, Eye, ChevronLeft, ChevronRight, MoreVertical, Printer, CheckCircle, Clock, XCircle } from 'lucide-react'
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
  })
  const [periodos, setPeriodos] = useState<any[]>([])
  const [totalItems, setTotalItems] = useState(0)
  const [activeDropdown, setActiveDropdown] = useState<number | null>(null)
  const dropdownRef = useRef<HTMLDivElement>(null)

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setActiveDropdown(null)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  useEffect(() => {
    loadRecibos()
    loadPeriodos()
  }, [filters])

  const loadRecibos = async () => {
    setLoading(true)
    try {
      const res = await api.get('/portal/mis-recibos', { params: filters })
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
    try {
      const res = await api.get('/periodos?page_size=50')
      setPeriodos(res.data)
    } catch (error) {
      console.error('Error cargando períodos:', error)
    }
  }

  const downloadPdf = async (id: number, periodo: string) => {
    setActiveDropdown(null)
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

  const viewHtml = (id: number) => {
    setActiveDropdown(null)
    window.open(`/api/v1/portal/mis-recibos/${id}/html`, '_blank')
  }

  const printRecibo = (id: number) => {
    setActiveDropdown(null)
    const printWindow = window.open(`/api/v1/portal/mis-recibos/${id}/html`, '_blank')
    if (printWindow) {
      printWindow.onload = () => printWindow.print()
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
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="form-group">
              <label htmlFor="periodo_id" className="label">Filtrar por período</label>
              <select
                id="periodo_id"
                value={filters.periodo_id || ''}
                onChange={(e) => setFilters((prev) => ({ ...prev, periodo_id: e.target.value ? Number(e.target.value) : undefined, page: 1 }))}
                className="input"
              >
                <option value="">Todos los períodos</option>
                {periodos.map((p) => (
                  <option key={p.id} value={p.id}>{p.nombre}</option>
                ))}
              </select>
            </div>
            <div className="form-group sm:col-span-2">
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
                        <div
                          className="relative"
                          ref={dropdownRef}
                        >
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation()
                              setActiveDropdown(activeDropdown === r.id ? null : r.id)
                            }}
                            className="btn btn-ghost btn-sm p-2 text-clebc-text-secondary hover:text-clebc-primary hover:bg-clebc-background rounded-lg"
                            aria-expanded={activeDropdown === r.id}
                            aria-haspopup="true"
                            aria-label={`Acciones para recibo ${r.periodo_nombre}`}
                          >
                            <MoreVertical className="w-4 h-4" aria-hidden="true" />
                          </button>

                          {activeDropdown === r.id && (
                            <div
                              className="dropdown right-0 mt-1 z-50"
                              role="menu"
                              aria-label={`Acciones para ${r.periodo_nombre}`}
                            >
                              {r.archivo_pdf_path && (
                                <>
                                  <button
                                    onClick={() => downloadPdf(r.id, r.periodo_nombre)}
                                    className="dropdown-item"
                                    role="menuitem"
                                  >
                                    <Download className="w-4 h-4" aria-hidden="true" />
                                    Descargar PDF
                                  </button>
                                  <button
                                    onClick={() => viewHtml(r.id)}
                                    className="dropdown-item"
                                    role="menuitem"
                                  >
                                    <Eye className="w-4 h-4" aria-hidden="true" />
                                    Ver en navegador
                                  </button>
                                  <button
                                    onClick={() => printRecibo(r.id)}
                                    className="dropdown-item"
                                    role="menuitem"
                                  >
                                    <Printer className="w-4 h-4" aria-hidden="true" />
                                    Imprimir
                                  </button>
                                </>
                              )}
                              {!r.archivo_pdf_path && (
                                <div className="dropdown-item text-clebc-text-secondary cursor-default">
                                  <span className="flex items-center gap-2">
                                    <FileText className="w-4 h-4 opacity-50" aria-hidden="true" />
                                    PDF no disponible
                                  </span>
                                </div>
                              )}
                            </div>
                          )}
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