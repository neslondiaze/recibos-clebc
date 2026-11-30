import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { api } from '../services/api'
import { Eye, FileText, Loader2, ChevronLeft, ChevronRight } from 'lucide-react'
import { clsx } from 'clsx'
import { formatFecha, formatCurrency } from '@/utils/formatters'
import toast from 'react-hot-toast'

interface ReciboRow {
  id: number
  periodo: string
  fecha_emision: string
  neto_a_cobrar: number
  estado: string
  archivo_pdf_path: string | null
}

export default function EmpleadoRecibos() {
  const { id } = useParams<{ id: string }>()
  const [recibos, setRecibos] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [empleadoNombre, setEmpleadoNombre] = useState('')

  useEffect(() => {
    const loadRecibos = async () => {
      if (!id) return
      
      setLoading(true)
      try {
        const res = await api.get(`/empleados/${id}/recibos`)
        setRecibos(res.data || [])
        
        // We can also fetch employee name from the first recibo or we could fetch it separately
        // For now, we'll just show "Recibos del empleado"
      } catch (error) {
        console.error('Error cargando recibos del empleado:', error)
        toast.error('Error cargando recibos del empleado')
      } finally {
        setLoading(false)
      }
    }

    loadRecibos()
  }, [id])

  const downloadPdf = async (reciboId: number) => {
    try {
      const res = await api.get(`/recibos/${reciboId}/pdf`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `recibo_${reciboId}.pdf`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => window.URL.revokeObjectURL(url), 1000)
      toast.success('PDF descargado')
    } catch (error) {
      console.error('Error descargando PDF:', error)
      toast.error('Error descargando PDF')
    }
  }

  const viewHtml = async (reciboId: number) => {
    const win = window.open('', '_blank')
    if (!win) {
      toast.error('Permite las ventanas emergentes para ver el recibo')
      return
    }
    try {
      const res = await api.get(`/recibos/${reciboId}/html`, { responseType: 'text' })
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/html' }))
      win.location.href = url
    } catch (error) {
      win.close()
      console.error('Error cargando recibo HTML:', error)
      toast.error('Error cargando el recibo')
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
    const labels: Record<string, string> = {
      borrador: 'Borrador',
      generado: 'Generado',
      entregado: 'Entregado',
      anulado: 'Anulado',
    }
    return labels[estado] || estado.charAt(0).toUpperCase() + estado.slice(1)
  }

  if (loading) {
    return (
      <div className="page-container flex items-center justify-center h-[calc(100vh-4rem)]">
        <Loader2 className="w-8 h-8 animate-spin text-clebc-primary" />
      </div>
    )
  }

  return (
    <div className="main-content">
      <div className="mb-6">
        <Link to="/empleados" className="btn btn-ghost btn-sm flex items-center gap-2 mb-6">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
          Volver a Empleados
        </Link>
        <h1 className="page-title">Recibos del Empleado</h1>
        <p className="page-subtitle">Historial de recibos de nómina</p>
      </div>

      {recibos.length === 0 ? (
        <div className="card">
          <div className="card-body text-center py-16">
            <svg className="w-16 h-16 mx-auto mb-4 text-clebc-text-secondary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2h-2.586a1 1 0 00-.707.293L13.3 20.707a1 1 0 01-.707.707H7a2 2 0 01-2-2v-6a2 2 0 012-2h5.586a1 1 0 01.707.293l3.414-3.414a1 1 0 011.414 0l2.586 2.586a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <h3 className="text-lg font-medium text-clebc-text mb-2">No hay recibos</h3>
            <p className="text-clebc-text-secondary">Este empleado no tiene recibos generados aún.</p>
          </div>
        </div>
      ) : (
        <>
          <div className="card mb-6">
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Período</th>
                    <th>Fecha emisión</th>
                    <th>Neto a cobrar</th>
                    <th>Estado</th>
                    <th className="w-48">Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {recibos.map((r) => (
                    <tr key={r.id}>
                      <td>{r.periodo}</td>
                      <td className="text-clebc-text-secondary">{formatFecha(r.fecha_emision)}</td>
                      <td className="font-semibold text-clebc-text">{formatCurrency(r.neto_a_cobrar)}</td>
                      <td>
                        <span className={clsx('badge', getEstadoBadge(r.estado))}>
                          {getEstadoLabel(r.estado)}
                        </span>
                      </td>
                      <td>
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => viewHtml(r.id)}
                            className="p-2 btn btn-ghost btn-sm text-clebc-text-secondary hover:text-blue-600"
                            title="Ver recibo"
                            aria-label="Ver recibo"
                          >
                            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.992 7 1.732 4.057 5.522 7 12 7c4.477 0 8.268-2.943 9.992-7 0-3.211-1.343-5.628-3.794-7 1.414-2.052-3.607-4.16-5.771-5.414-3.211-1.343-5.628-3.794-7 0-3.211 1.343-5.628 3.794-7 1.414-2.052 3.607-4.16 5.771-7" />
                            </svg>
                          </button>
                          {r.archivo_pdf_path && (
                            <button
                              type="button"
                              onClick={() => downloadPdf(r.id)}
                              className="p-2 btn btn-ghost btn-sm text-clebc-text-secondary hover:text-clebc-primary"
                              title="Descargar PDF"
                              aria-label="Descargar PDF"
                            >
                              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                              </svg>
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  )
}