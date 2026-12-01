import { useEffect, useState } from 'react'
import { api, type PeriodoResponse } from '../services/api'
import { Loader2, Edit } from 'lucide-react'
import toast from 'react-hot-toast'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { clsx } from 'clsx'

const periodoSchema = z.object({
  anio: z.number().min(2020).max(2050),
  mes: z.number().min(1).max(12),
  quincena: z.number().min(1).max(2),
  fecha_inicio: z.string().min(1),
  fecha_fin: z.string().min(1),
})

type PeriodoFormData = z.infer<typeof periodoSchema>

const MESES = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]

export default function Periodos() {
  const [periodos, setPeriodos] = useState<PeriodoResponse[]>([])
  const [loading, setLoading] = useState(true)
  const [showModal, setShowModal] = useState(false)
  const [editingPeriodo, setEditingPeriodo] = useState<PeriodoResponse | null>(null)
  const [filtros, setFiltros] = useState({
    anio: '',
    mes: '',
    quincena: '',
    fecha_inicio: '',
    fecha_fin: '',
  })

  const form = useForm<PeriodoFormData>({
    resolver: zodResolver(periodoSchema),
    defaultValues: {
      anio: new Date().getFullYear(),
      mes: new Date().getMonth() + 1,
      quincena: new Date().getDate() <= 15 ? 1 : 2,
      fecha_inicio: '',
      fecha_fin: '',
    },
  })

  useEffect(() => {
    loadPeriodos()
  }, [filtros])

  const loadPeriodos = async () => {
    setLoading(true)
    try {
      const res = await api.get('/periodos?page_size=50')
      const todos = res.data

      // Aplicar filtros del lado del cliente
      const filtrados = todos.filter((p: PeriodoResponse) => {
        if (filtros.anio && String(p.anio) !== filtros.anio) return false
        if (filtros.mes && String(p.mes) !== filtros.mes) return false
        if (filtros.quincena && String(p.quincena) !== filtros.quincena) return false
        if (filtros.fecha_inicio && p.fecha_inicio < filtros.fecha_inicio) return false
        if (filtros.fecha_fin && p.fecha_fin > filtros.fecha_fin) return false
        return true
      })

      setPeriodos(filtrados)
    } catch (error) {
      toast.error('Error cargando períodos')
    } finally {
      setLoading(false)
    }
  }

  const openModal = (periodo?: PeriodoResponse) => {
    if (periodo) {
      setEditingPeriodo(periodo)
      form.reset({
        anio: periodo.anio,
        mes: periodo.mes,
        quincena: periodo.quincena,
        fecha_inicio: periodo.fecha_inicio,
        fecha_fin: periodo.fecha_fin,
      })
      setShowModal(true)
    } else {
      toast('Los períodos se generan automáticamente al cargar recibos. No es necesario crearlos manualmente.', {
        icon: '⚠️',
        style: { background: '#fef3c7', color: '#92400e' },
      })
    }
  }

  const onSubmit = async (data: PeriodoFormData) => {
    try {
      const payload = {
        anio: data.anio,
        mes: data.mes,
        quincena: data.quincena,
        fecha_inicio: data.fecha_inicio,
        fecha_fin: data.fecha_fin,
      }

      if (editingPeriodo) {
        await api.put(`/periodos/${editingPeriodo.id}`, payload)
        toast.success('Período actualizado')
      } else {
        await api.post('/periodos', payload)
        toast.success('Período creado')
      }
      setShowModal(false)
      loadPeriodos()
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Error guardando período')
    }
  }

  

  return (
    <div className="main-content">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="page-title">Períodos de nómina</h1>
          <p className="page-subtitle">Gestión de quincenas para procesamiento de recibos</p>
        </div>
      </div>

      {/* Filtros */}
      <div className="bg-clebc-secondary-light p-4 rounded-lg border border-clebc-border mb-6">
        <div className="flex flex-wrap gap-4 items-end">
          <div className="form-group">
            <label htmlFor="filtro-anio" className="label">Año</label>
            <input
              id="filtro-anio"
              type="number"
              min="2020"
              max="2050"
              placeholder="Año"
              value={filtros.anio}
              onChange={(e) => setFiltros({ ...filtros, anio: e.target.value })}
              className="input w-24"
            />
          </div>
          <div className="form-group">
            <label htmlFor="filtro-mes" className="label">Mes</label>
            <select
              id="filtro-mes"
              value={filtros.mes}
              onChange={(e) => setFiltros({ ...filtros, mes: e.target.value })}
              className="input w-40"
            >
              <option value="">Todos</option>
              {MESES.map((mes, i) => (
                <option key={i + 1} value={String(i + 1)}>{mes}</option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="filtro-quincena" className="label">Quincena</label>
            <select
              id="filtro-quincena"
              value={filtros.quincena}
              onChange={(e) => setFiltros({ ...filtros, quincena: e.target.value })}
              className="input w-48"
            >
              <option value="">Todas</option>
              <option value="1">1ª Quincena (1-15)</option>
              <option value="2">2ª Quincena (16-fin)</option>
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="filtro-fecha-inicio" className="label">Fecha Inicio desde</label>
            <input
              id="filtro-fecha-inicio"
              type="date"
              value={filtros.fecha_inicio}
              onChange={(e) => setFiltros({ ...filtros, fecha_inicio: e.target.value })}
              className="input w-48"
            />
          </div>
          <div className="form-group">
            <label htmlFor="filtro-fecha-fin" className="label">Fecha Fin hasta</label>
            <input
              id="filtro-fecha-fin"
              type="date"
              value={filtros.fecha_fin}
              onChange={(e) => setFiltros({ ...filtros, fecha_fin: e.target.value })}
              className="input w-48"
            />
          </div>
          <button
            onClick={() => setFiltros({ anio: '', mes: '', quincena: '', fecha_inicio: '', fecha_fin: '' })}
            className="btn btn-outline"
          >
            Limpiar filtros
          </button>
        </div>
      </div>

      <div className="card">
        <div className="table-container">
          {loading ? (
            <div className="flex justify-center p-8">
              <Loader2 className="w-8 h-8 animate-spin text-clebc-primary" />
            </div>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>AÑO</th>
                  <th>MES</th>
                  <th>QUINCENA</th>
                  <th>FECHA INICIO</th>
                  <th>FECHA FIN</th>
                  <th>FECHA CARGA</th>
                  <th className="w-48">Acciones</th>
                </tr>
              </thead>
              <tbody>
                {periodos.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="text-center py-8 text-clebc-text-secondary">
                      No hay períodos registrados
                    </td>
                  </tr>
                ) : (
                  periodos.map((p) => (
                    <tr key={p.id}>
                      <td className="font-medium">{p.anio}</td>
                      <td className="text-clebc-text-secondary">{MESES[p.mes - 1]}</td>
                      <td className="text-clebc-text-secondary">{p.quincena === 1 ? '1ª Quincena (1-15)' : '2ª Quincena (16-fin)'}</td>
                      <td className="text-clebc-text-secondary">{p.fecha_inicio}</td>
                      <td className="text-clebc-text-secondary">{p.fecha_fin}</td>
                      <td className="text-clebc-text-secondary text-sm">
                        {new Date(p.creado_en).toLocaleDateString('es-VE')}
                      </td>
                      <td>
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => openModal(p)}
                            className="btn btn-ghost btn-sm p-2 text-clebc-text-secondary hover:text-clebc-primary"
                            title="Editar"
                          >
                            <Edit className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Modal */}
      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="text-lg font-semibold text-clebc-text">
                {editingPeriodo ? 'Editar período' : 'Nuevo período'}
              </h3>
              <button
                onClick={() => setShowModal(false)}
                className="btn btn-ghost btn-sm p-1"
              >
                ✕
              </button>
            </div>
            <form onSubmit={form.handleSubmit(onSubmit)}>
              <div className="modal-body space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="form-group">
                    <label htmlFor="anio" className="label">Año *</label>
                    <input
                      {...form.register('anio', { valueAsNumber: true })}
                      type="number"
                      id="anio"
                      min="2020"
                      max="2050"
                      className={clsx('input', form.formState.errors.anio && 'input-error')}
                      required
                    />
                  </div>
                  <div className="form-group">
                    <label htmlFor="mes" className="label">Mes *</label>
                    <select
                      {...form.register('mes', { valueAsNumber: true })}
                      id="mes"
                      className={clsx('input', form.formState.errors.mes && 'input-error')}
                      required
                    >
                      {MESES.map((mes, i) => (
                        <option key={i + 1} value={i + 1}>{mes}</option>
                      ))}
                    </select>
                  </div>
                  <div className="form-group">
                    <label htmlFor="quincena" className="label">Quincena *</label>
                    <select
                      {...form.register('quincena', { valueAsNumber: true })}
                      id="quincena"
                      className={clsx('input', form.formState.errors.quincena && 'input-error')}
                      required
                    >
                      <option value={1}>1ª Quincena (1-15)</option>
                      <option value={2}>2ª Quincena (16-fin)</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="form-group">
                    <label htmlFor="fecha_inicio" className="label">Fecha inicio *</label>
                    <input
                      {...form.register('fecha_inicio')}
                      type="date"
                      id="fecha_inicio"
                      className={clsx('input', form.formState.errors.fecha_inicio && 'input-error')}
                      required
                    />
                  </div>
                  <div className="form-group">
                    <label htmlFor="fecha_fin" className="label">Fecha fin *</label>
                    <input
                      {...form.register('fecha_fin')}
                      type="date"
                      id="fecha_fin"
                      className={clsx('input', form.formState.errors.fecha_fin && 'input-error')}
                      required
                    />
                  </div>
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" onClick={() => setShowModal(false)} className="btn btn-outline">
                  Cancelar
                </button>
                <button type="submit" className="btn btn-primary">
                  {editingPeriodo ? 'Actualizar' : 'Crear'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}