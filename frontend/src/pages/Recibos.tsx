import { useEffect, useState } from 'react'
import { api, type RecibosListParams } from '../services/api'
import { Loader2, Download, Eye, X, ChevronLeft, ChevronRight } from 'lucide-react'
import toast from 'react-hot-toast'

const MESES = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]

const PAGE_SIZE = 20

interface ReciboRow {
  id: number
  empleado_nombre: string
  empleado_cedula: string
  periodo_nombre: string
  fecha_emision: string
  neto_a_cobrar: number
  estado: string
  archivo_pdf_path: string | null
}

interface Periodo {
  id: number
  anio: number
  mes: number
  quincena: number
}

// Acepta tanto un arreglo directo como una respuesta paginada { items: [...] }
function toArray<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[]
  const items = (data as { items?: unknown } | null)?.items
  return Array.isArray(items) ? (items as T[]) : []
}

// Las fechas "YYYY-MM-DD" se interpretan en hora local; con new Date(fecha) se
// toman como UTC y en zonas con offset negativo (Venezuela) se muestra un día antes.
function formatFecha(fecha: string): string {
  if (!fecha) return '—'
  const soloFecha = /^(\d{4})-(\d{2})-(\d{2})$/.exec(fecha)
  const d = soloFecha
    ? new Date(Number(soloFecha[1]), Number(soloFecha[2]) - 1, Number(soloFecha[3]))
    : new Date(fecha)
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleDateString('es-VE')
}

export default function Recibos() {
  const [recibos, setRecibos] = useState<ReciboRow[]>([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState<RecibosListParams>({
    page: 1,
    page_size: PAGE_SIZE,
    periodo_id: undefined,
    search: '',
  })
  const [searchInput, setSearchInput] = useState('')
  const [periodos, setPeriodos] = useState<Periodo[]>([])

  // Los períodos se cargan una sola vez (antes se recargaban con cada cambio de filtro)
  useEffect(() => {
    const loadPeriodos = async () => {
      try {
        const res = await api.get('/periodos', { params: { page_size: 50 } })
        setPeriodos(toArray<Periodo>(res.data))
      } catch (error) {
        console.error('Error cargando períodos:', error)
      }
    }
    void loadPeriodos()
  }, [])

  // Debounce de la búsqueda: evita una petición por cada tecla
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setFilters((prev) =>
        prev.search === searchInput ? prev : { ...prev, search: searchInput, page: 1 }
      )
    }, 400)
    return () => window.clearTimeout(timer)
  }, [searchInput])

  // Carga de recibos, ignorando respuestas obsoletas (condición de carrera)
  useEffect(() => {
    let cancelled = false

    const loadRecibos = async () => {
      setLoading(true)
      try {
        const params = Object.fromEntries(
          Object.entries(filters).filter(([, v]) => v !== '' && v !== undefined)
        )
        const res = await api.get('/recibos', { params })
        if (!cancelled) setRecibos(toArray<ReciboRow>(res.data))
      } catch {
        if (!cancelled) toast.error('Error cargando recibos')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    void loadRecibos()
    return () => {
      cancelled = true
    }
  }, [filters])

  const downloadPdf = async (id: number, cedula: string) => {
    try {
      const res = await api.get(`/recibos/${id}/pdf`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `recibo_${cedula}_${id}.pdf`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => window.URL.revokeObjectURL(url), 1000)
    } catch {
      toast.error('Error descargando PDF')
    }
  }

  // Se pide el HTML con la instancia `api` (misma baseURL y credenciales que el resto
  // de llamadas) en lugar de abrir una URL fija que no enviaría el token.
  const viewHtml = async (id: number) => {
    // La pestaña se abre de inmediato para que el navegador no la bloquee como emergente
    const win = window.open('', '_blank')
    if (!win) {
      toast.error('Permite las ventanas emergentes para ver el recibo')
      return
    }
    try {
      const res = await api.get(`/recibos/${id}/html`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/html' }))
      win.location.href = url
      window.setTimeout(() => window.URL.revokeObjectURL(url), 5 * 60 * 1000)
    } catch {
      win.close()
      toast.error('Error cargando el recibo')
    }
  }

  const clearFilters = () => {
    setSearchInput('')
    setFilters({ page: 1, page_size: PAGE_SIZE, periodo_id: undefined, search: '' })
  }

  const handlePageChange = (page: number) => {
    setFilters((prev) => ({ ...prev, page }))
  }

  const page = filters.page || 1
  const pageSize = filters.page_size || PAGE_SIZE
  // `page` y `page_size` siempre tienen valor, así que no cuentan como filtros activos
  const hasActiveFilters = Boolean(filters.periodo_id) || searchInput !== ''
  // Se muestra la paginación en páginas posteriores a la primera aunque estén
  // incompletas o vacías; si no, el usuario no podría volver atrás.
  const showPagination = page > 1 || recibos.length >= pageSize

  return (
    <div className="main-content">
      <div className="flex flex-col gap-4 mb-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="page-title">Recibos de pago</h1>
          <p className="page-subtitle">Gestión y generación de recibos de nómina</p>
        </div>
      </div>

      {/* Filtros */}
      <div className="mb-6 card">
        <div className="card-body">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="form-group">
              <label htmlFor="periodo_id" className="label">Período</label>
              <select
                id="periodo_id"
                value={filters.periodo_id || ''}
                onChange={(e) =>
                  setFilters((prev) => ({
                    ...prev,
                    periodo_id: e.target.value ? Number(e.target.value) : undefined,
                    page: 1,
                  }))
                }
                className="input"
              >
                <option value="">Todos los períodos</option>
                {periodos.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.anio} - {MESES[p.mes - 1]} - {p.quincena === 1 ? '1ª Quincena' : '2ª Quincena'}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="search" className="label">Buscar</label>
              <input
                id="search"
                type="text"
                placeholder="Cédula, nombres o apellidos..."
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                className="input"
              />
            </div>
            <div className="flex items-end">
              {hasActiveFilters && (
                <button type="button" onClick={clearFilters} className="btn btn-ghost btn-sm">
                  <X className="w-4 h-4" />
                  Limpiar filtros
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Tabla de recibos */}
      <div className="card">
        <div className="table-container">
          {loading ? (
            <div className="flex justify-center p-8">
              <Loader2 className="w-8 h-8 animate-spin text-clebc-primary" />
            </div>
          ) : (
            <>
              <table className="table">
                <thead>
                  <tr>
                    <th>Empleado</th>
                    <th>Cédula</th>
                    <th>Período</th>
                    <th>Fecha emisión</th>
                    <th>Neto a cobrar</th>
                    <th className="w-48">Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {recibos.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="py-8 text-center text-clebc-text-secondary">
                        No se encontraron recibos
                      </td>
                    </tr>
                  ) : (
                    recibos.map((r) => (
                      <tr key={r.id}>
                        <td className="font-medium">{r.empleado_nombre}</td>
                        <td className="font-mono">{r.empleado_cedula}</td>
                        <td>{r.periodo_nombre}</td>
                        <td className="text-clebc-text-secondary">{formatFecha(r.fecha_emision)}</td>
                        <td className="font-semibold text-clebc-text">{Number(r.neto_a_cobrar || 0).toFixed(2)}</td>
                        <td>
                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              onClick={() => void viewHtml(r.id)}
                              className="p-2 btn btn-ghost btn-sm text-clebc-text-secondary hover:text-blue-600"
                              title="Ver recibo"
                              aria-label="Ver recibo"
                            >
                              <Eye className="w-4 h-4" />
                            </button>
                            {r.archivo_pdf_path && (
                              <button
                                type="button"
                                onClick={() => void downloadPdf(r.id, r.empleado_cedula)}
                                className="p-2 btn btn-ghost btn-sm text-clebc-text-secondary hover:text-clebc-primary"
                                title="Descargar PDF"
                                aria-label="Descargar PDF"
                              >
                                <Download className="w-4 h-4" />
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>

              {showPagination && (
                <div className="flex items-center justify-between card-footer">
                  <div className="text-sm text-clebc-text-secondary">
                    Página {page}
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => handlePageChange(page - 1)}
                      disabled={page <= 1}
                      className="btn btn-outline btn-sm"
                      aria-label="Página anterior"
                    >
                      <ChevronLeft className="w-4 h-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handlePageChange(page + 1)}
                      disabled={recibos.length < pageSize}
                      className="btn btn-outline btn-sm"
                      aria-label="Página siguiente"
                    >
                      <ChevronRight className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}