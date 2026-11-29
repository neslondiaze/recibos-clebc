import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../services/api'
import {
  Upload,
  FileText,
  Loader2,
  AlertCircle,
  CheckCircle,
  Download,
  Clock,
  RefreshCw,
  Users,
  UserPlus,
  Calendar,
  Copy,
} from 'lucide-react'
import toast from 'react-hot-toast'
import { clsx } from 'clsx'

interface CargaErrorDetalle {
  fila: number
  campo?: string | null
  valor?: string | null
  error: string
}

interface CargaMasiva {
  id: number
  archivo_original: string
  tipo_archivo: string
  registros_procesados: number
  registros_exitosos: number
  registros_con_error: number
  estado: string
  creado_en: string
  finalizado_en?: string | null
  detalles_errores?: CargaErrorDetalle[] | null
  empleados_creados?: number
  empleados_actualizados?: number
  periodos_creados?: number
  recibos_creados?: number
  recibos_duplicados?: number
}

interface DetalleStatProps {
  label: string
  value: number
  icon: React.ReactNode
  valueClassName?: string
}

function DetalleStat({ label, value, icon, valueClassName }: DetalleStatProps) {
  return (
    <div className="rounded-lg bg-clebc-background p-3">
      <div className="flex items-center gap-1.5 text-clebc-text-secondary">
        {icon}
        <span className="text-xs font-medium leading-tight">{label}</span>
      </div>
      <p className={clsx('text-xl font-bold mt-1 text-clebc-text', valueClassName)}>{value}</p>
    </div>
  )
}

const tieneDesglose = (carga: CargaMasiva): boolean =>
  carga.empleados_creados !== undefined ||
  carga.empleados_actualizados !== undefined ||
  carga.periodos_creados !== undefined ||
  carga.recibos_creados !== undefined ||
  carga.recibos_duplicados !== undefined

const extractCargas = (data: unknown): CargaMasiva[] => {
  if (Array.isArray(data)) return data as CargaMasiva[]
  if (data && typeof data === 'object') {
    const items = (data as { items?: unknown }).items
    if (Array.isArray(items)) return items as CargaMasiva[]
    const cargas = (data as { cargas?: unknown }).cargas
    if (Array.isArray(cargas)) return cargas as CargaMasiva[]
  }
  return []
}

const getErrorDetail = (error: unknown, fallback: string): string => {
  const detail = (error as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail
  return typeof detail === 'string' && detail.length > 0 ? detail : fallback
}

const formatFecha = (fecha?: string | null): string => {
  if (!fecha) return '—'
  const date = new Date(fecha)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleDateString('es-VE', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  })
}

const notificarResultado = (carga: CargaMasiva, titulo: string) => {
  const resumen = `${carga.registros_exitosos} de ${carga.registros_procesados} recibos`
  const todoFallo = carga.registros_exitosos === 0 && carga.registros_con_error > 0
  if (carga.estado === 'fallido' || todoFallo) {
    toast.error(`${titulo} con errores: ${resumen}`)
  } else if (carga.registros_con_error > 0) {
    toast(`${titulo} con advertencias: ${resumen}`, { icon: '⚠️' })
  } else {
    toast.success(`${titulo}: ${resumen}`)
  }
}

export default function Cargas() {
  const [dragActive, setDragActive] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [cargaActual, setCargaActual] = useState<CargaMasiva | null>(null)
  const [cargas, setCargas] = useState<CargaMasiva[]>([])
  const [loadingCargas, setLoadingCargas] = useState(true)
  const [procesandoId, setProcesandoId] = useState<number | null>(null)
  const [errorModal, setErrorModal] = useState<{ cargaId: number; errores: CargaErrorDetalle[] } | null>(null)
  const uploadingRef = useRef(false)

  const loadCargas = useCallback(async (silent = false) => {
    try {
      const res = await api.get('/cargas')
      const lista = extractCargas(res.data)
      setCargas(lista)
      // Mantener sincronizada la tarjeta "Resultado de la carga" con el historial
      setCargaActual((prev) => {
        if (!prev) return prev
        const actualizada = lista.find((c) => c.id === prev.id)
        return actualizada ? { ...prev, ...actualizada } : prev
      })
    } catch (error) {
      if (!silent) {
        toast.error(getErrorDetail(error, 'Error cargando el historial de cargas'))
      }
    } finally {
      // loadingCargas solo parte en true: el spinner se muestra en la primera carga,
      // las recargas posteriores no reemplazan la tabla.
      setLoadingCargas(false)
    }
  }, [])

  useEffect(() => {
    void loadCargas()
  }, [loadCargas])

  // Polling mientras exista alguna carga en estado "procesando"
  const hayProcesando = cargas.some((c) => c.estado === 'procesando')
  useEffect(() => {
    if (!hayProcesando) return undefined
    const timer = window.setInterval(() => {
      void loadCargas(true)
    }, 3000)
    return () => window.clearInterval(timer)
  }, [hayProcesando, loadCargas])

  // Cerrar el modal de errores con Escape
  useEffect(() => {
    if (!errorModal) return undefined
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setErrorModal(null)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [errorModal])

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (uploading) return
    if (e.type === 'dragleave') {
      // Ignorar dragleave cuando el cursor pasa sobre un elemento hijo
      if (e.currentTarget.contains(e.relatedTarget as Node | null)) return
      setDragActive(false)
    } else {
      setDragActive(true)
    }
  }

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      await uploadFile(e.dataTransfer.files[0])
    }
  }

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (file) await uploadFile(file)
  }

  const uploadFile = async (file: File) => {
    if (uploadingRef.current) {
      toast.error('Ya hay una carga en curso')
      return
    }

    const allowedTypes = [
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    ]
    const allowedExtensions = ['.xlsx']
    const ext = '.' + file.name.split('.').pop()?.toLowerCase()

    if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(ext)) {
      toast.error('Tipo de archivo no permitido. Use XLSX')
      return
    }

    if (file.size > 10 * 1024 * 1024) {
      toast.error('El archivo supera el límite de 10MB')
      return
    }

    uploadingRef.current = true
    setUploading(true)
    let uploaded = false
    try {
      const formData = new FormData()
      formData.append('archivo', file)

      const res = await api.post('/cargas/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })

      uploaded = true
      const cargaSubida = res.data as CargaMasiva
      setCargaActual(cargaSubida)

      try {
        const procRes = await api.post(`/cargas/${cargaSubida.id}/procesar`)
        const cargaProcesada = procRes.data as CargaMasiva
        setCargaActual(cargaProcesada)
        notificarResultado(cargaProcesada, 'Archivo procesado')
      } catch (error) {
        toast.error(getErrorDetail(error, 'El archivo se subió, pero no se pudo procesar'))
      }
    } catch (error) {
      toast.error(getErrorDetail(error, 'Error subiendo archivo'))
    } finally {
      uploadingRef.current = false
      setUploading(false)
      if (uploaded) {
        await loadCargas()
      }
    }
  }

  const procesarCarga = async (id: number) => {
    setProcesandoId(id)
    try {
      const res = await api.post(`/cargas/${id}/procesar`)
      const cargaProcesada = res.data as CargaMasiva
      setCargaActual(cargaProcesada)
      notificarResultado(cargaProcesada, 'Carga procesada')
    } catch (error) {
      toast.error(getErrorDetail(error, 'Error procesando la carga'))
    } finally {
      setProcesandoId(null)
      await loadCargas()
    }
  }

  const downloadPlantilla = async () => {
    try {
      const res = await api.get('/cargas/plantilla', { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', 'plantilla_recibos.xlsx')
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => window.URL.revokeObjectURL(url), 1000)
      toast.success('Plantilla descargada')
    } catch {
      toast.error('Error descargando plantilla')
    }
  }

  const abrirModalErrores = async (cargaId: number) => {
    try {
      const res = await api.get(`/cargas/${cargaId}`)
      const detalle = res.data as CargaMasiva
      if (detalle.registros_con_error > 0) {
        setErrorModal({ cargaId, errores: detalle.detalles_errores || [] })
      }
    } catch (error) {
      toast.error(getErrorDetail(error, 'Error cargando detalles de errores'))
    }
  }

  const cerrarModalErrores = () => {
    setErrorModal(null)
  }

  const getEstadoBadge = (estado: string) => {
    const badges: Record<string, string> = {
      pendiente: 'badge-warning',
      procesando: 'badge-info',
      completado: 'badge-success',
      fallido: 'badge-error',
    }
    return badges[estado] || 'badge'
  }

  const getEstadoIcon = (estado: string) => {
    switch (estado) {
      case 'pendiente': return <Clock className="w-4 h-4" />
      case 'procesando': return <Loader2 className="w-4 h-4 animate-spin" />
      case 'completado': return <CheckCircle className="w-4 h-4" />
      case 'fallido': return <AlertCircle className="w-4 h-4" />
      default: return <FileText className="w-4 h-4" />
    }
  }

  return (
    <div>
      <div className="main-content">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="page-title">Cargas masivas</h1>
          <p className="page-subtitle">Subir archivos XLSX con datos de nómina</p>
        </div>
        <button onClick={downloadPlantilla} className="btn btn-outline">
          <Download className="w-4 h-4" />
          Descargar plantilla
        </button>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Zona de carga */}
        <div className="lg:col-span-1">
          <div className={clsx(
            'card p-8 text-center border-2 border-dashed transition-colors',
            dragActive ? 'border-clebc-primary bg-clebc-primary/5' : 'border-clebc-secondary-light/50'
          )}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
          >
            <input
              type="file"
              id="file-upload"
              accept=".xlsx"
              onChange={handleFileSelect}
              className="hidden"
              disabled={uploading}
            />
            <label
              htmlFor="file-upload"
              className={clsx('cursor-pointer', uploading && 'pointer-events-none opacity-60')}
            >
              <Upload className="w-16 h-16 mx-auto mb-4 text-clebc-text-secondary" />
              <p className="text-lg font-medium text-clebc-text mb-1">
                {dragActive ? 'Suelta el archivo aquí' : 'Arrastra y suelta tu archivo'}
              </p>
              <p className="text-sm text-clebc-text-secondary mb-4">
                O haz clic para seleccionar
              </p>
              <p className="text-xs text-clebc-text-secondary">
                Formato: XLSX (máx. 10MB)
              </p>
            </label>
          </div>

          {cargaActual && (
            <div className="card mt-4">
              <div className="card-header">
                <h3 className="font-semibold text-clebc-text">Resultado de la carga</h3>
              </div>
              <div className="card-body space-y-3">
                <div className="flex justify-between">
                  <span className="text-clebc-text-secondary">Recibos procesados</span>
                  <span className="font-medium">{cargaActual.registros_procesados}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-clebc-text-secondary">Recibos exitosos</span>
                  <span className="font-medium text-green-600">{cargaActual.registros_exitosos}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-clebc-text-secondary">Con error</span>
                  <span className="font-medium text-red-600">{cargaActual.registros_con_error}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-clebc-text-secondary">Estado</span>
                  <span className={clsx('badge', getEstadoBadge(cargaActual.estado))}>
                    {getEstadoIcon(cargaActual.estado)}
                    {cargaActual.estado}
                  </span>
                </div>

                {tieneDesglose(cargaActual) && (
                  <div className="pt-3 mt-1 border-t border-clebc-secondary-light/50 space-y-2">
                    <p className="text-xs font-semibold uppercase tracking-wider text-clebc-text-secondary">
                      Desglose del procesamiento
                    </p>
                    <div className="grid grid-cols-2 gap-2">
                      <DetalleStat
                        label="Recibos creados"
                        value={cargaActual.recibos_creados ?? 0}
                        icon={<FileText className="w-3.5 h-3.5" />}
                        valueClassName="text-green-600"
                      />
                      <DetalleStat
                        label="Empleados nuevos"
                        value={cargaActual.empleados_creados ?? 0}
                        icon={<UserPlus className="w-3.5 h-3.5" />}
                        valueClassName="text-clebc-primary"
                      />
                      <DetalleStat
                        label="Empleados actualizados"
                        value={cargaActual.empleados_actualizados ?? 0}
                        icon={<Users className="w-3.5 h-3.5" />}
                        valueClassName="text-blue-600"
                      />
                      <DetalleStat
                        label="Períodos generados"
                        value={cargaActual.periodos_creados ?? 0}
                        icon={<Calendar className="w-3.5 h-3.5" />}
                        valueClassName="text-purple-600"
                      />
                      <DetalleStat
                        label="Duplicados omitidos"
                        value={cargaActual.recibos_duplicados ?? 0}
                        icon={<Copy className="w-3.5 h-3.5" />}
                        valueClassName="text-yellow-600"
                      />
                    </div>
                  </div>
                )}

                {cargaActual.registros_con_error > 0 && (
                  <button
                    type="button"
                    onClick={() => abrirModalErrores(cargaActual.id)}
                    className="btn btn-outline btn-sm w-full"
                  >
                    <AlertCircle className="w-4 h-4" />
                    Ver detalles de errores
                  </button>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Historial de cargas */}
        <div className="lg:col-span-2">
          <div className="card">
            <div className="card-header">
              <h2 className="text-lg font-semibold text-clebc-text">Historial de cargas</h2>
            </div>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Archivo</th>
                    <th>Tipo</th>
                    <th>Recibos</th>
                    <th>Exitosos</th>
                    <th>Errores</th>
                    <th>Estado</th>
                    <th>Fecha</th>
                    <th className="w-24">Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {loadingCargas ? (
                    <tr>
                      <td colSpan={8} className="text-center py-8 text-clebc-text-secondary">
                        <span className="inline-flex items-center gap-2">
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Cargando historial...
                        </span>
                      </td>
                    </tr>
                  ) : cargas.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="text-center py-8 text-clebc-text-secondary">
                        No hay cargas registradas aún
                      </td>
                    </tr>
                  ) : (
                    cargas.map((carga) => (
                      <tr key={carga.id}>
                        <td className="font-medium text-clebc-text">{carga.archivo_original}</td>
                        <td>{carga.tipo_archivo}</td>
                        <td>{carga.registros_procesados}</td>
                        <td className="text-green-600">{carga.registros_exitosos}</td>
                        <td className={clsx(
                            carga.registros_con_error > 0 && 'text-red-600 cursor-pointer hover:underline',
                            carga.registros_con_error === 0 && 'text-clebc-text-secondary'
                          )}>
                          <span
                            onClick={() => abrirModalErrores(carga.id)}
                            title={carga.registros_con_error > 0 ? 'Click para ver detalles' : ''}
                            role={carga.registros_con_error > 0 ? 'button' : undefined}
                            tabIndex={carga.registros_con_error > 0 ? 0 : undefined}
                            onKeyDown={(e) => {
                              if (carga.registros_con_error > 0 && (e.key === 'Enter' || e.key === ' ')) {
                                e.preventDefault()
                                abrirModalErrores(carga.id)
                              }
                            }}
                          >
                            {carga.registros_con_error}
                          </span>
                        </td>
                        <td>
                          <span className={clsx('badge', getEstadoBadge(carga.estado))}>
                            {getEstadoIcon(carga.estado)}
                            {carga.estado}
                          </span>
                        </td>
                        <td className="whitespace-nowrap">{formatFecha(carga.creado_en)}</td>
                        <td>
                          {carga.estado === 'pendiente' && (
                            <button
                              type="button"
                              onClick={() => void procesarCarga(carga.id)}
                              disabled={procesandoId !== null || uploading}
                              className="btn btn-outline btn-sm"
                              aria-label={`Procesar carga ${carga.archivo_original}`}
                            >
                              {procesandoId === carga.id ? (
                                <Loader2 className="w-4 h-4 animate-spin" />
                              ) : (
                                <RefreshCw className="w-4 h-4" />
                              )}
                              Procesar
                            </button>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    {errorModal && (
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
        onClick={cerrarModalErrores}
        role="dialog"
        aria-modal="true"
        aria-labelledby="error-modal-title"
      >
        <div
          className="card w-full max-w-4xl max-h-[80vh] overflow-hidden"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="card-header flex items-center justify-between">
            <h3 id="error-modal-title" className="font-semibold text-clebc-text">
              Detalles de errores - {cargas.find(c => c.id === errorModal.cargaId)?.archivo_original || 'Carga #' + errorModal.cargaId}
            </h3>
            <button
              type="button"
              onClick={cerrarModalErrores}
              className="btn btn-ghost btn-sm text-clebc-text-secondary hover:text-clebc-text"
              aria-label="Cerrar modal"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          <div className="card-body max-h-[60vh] overflow-y-auto">
            {errorModal.errores.length === 0 ? (
              <div className="text-center py-8 text-clebc-text-secondary">
                <AlertCircle className="w-12 h-12 mx-auto mb-3 text-clebc-text-secondary/50" />
                <p>No hay detalles de errores disponibles</p>
              </div>
            ) : (
              <div className="table-container">
                <table className="table">
                  <thead>
                    <tr>
                      <th className="w-20">Fila</th>
                      <th>Campo</th>
                      <th>Valor</th>
                      <th>Error</th>
                    </tr>
                  </thead>
                  <tbody>
                    {errorModal.errores.map((err, idx) => (
                      <tr key={idx}>
                        <td className="font-mono text-clebc-text-secondary">{err.fila}</td>
                        <td className="font-medium">{err.campo || '—'}</td>
                        <td className="font-mono text-sm max-w-xs truncate" title={err.valor || ''}>
                          {err.valor || '—'}
                        </td>
                        <td className="text-red-600 max-w-md" title={err.error}>{err.error}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </div>
    )}
    </div>
  </div>
  )
}