import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { api } from '../services/api'
import toast from 'react-hot-toast'
import { Loader2, ArrowLeft } from 'lucide-react'
import { Link } from 'react-router-dom'
import { clsx } from 'clsx'

const empleadoSchema = z.object({
  cedula: z.string().regex(/^\d{7,10}$/, 'Cédula inválida (7-10 dígitos)'),
  nombres: z.string().min(1, 'Nombres requeridos'),
  apellidos: z.string().min(1, 'Apellidos requeridos'),
  tipo_nomina: z.string().min(1, 'Tipo de nómina requerido'),
  tipo_empleado: z.string().optional(),
  fecha_ingreso: z.string().min(1, 'Fecha de ingreso requerida'),
  cargo: z.string().optional(),
  departamento: z.string().optional(),
  institucion: z.string().optional(),
  sueldo_base: z.number().min(0).optional(),
  prima_profesionalizacion: z.number().min(0).optional(),
  prima_antiguedad: z.number().min(0).optional(),
  prima_hijo: z.number().min(0).optional(),
})

type EmpleadoFormData = z.infer<typeof empleadoSchema>

export default function EmpleadoForm() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const isEditing = !!id
  const [loading, setLoading] = useState(false)
  const [tiposNomina, setTiposNomina] = useState<string[]>([])
  const [tiposEmpleado, setTiposEmpleado] = useState<string[]>([])

  const form = useForm<EmpleadoFormData>({
    resolver: zodResolver(empleadoSchema),
    defaultValues: {
      cedula: '',
      nombres: '',
      apellidos: '',
      tipo_nomina: '',
      tipo_empleado: '',
      fecha_ingreso: '',
      cargo: '',
      departamento: 'DIRECCIÓN DE TALENTO HUMANO',
      institucion: 'CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES',
      sueldo_base: 0,
      prima_profesionalizacion: 0,
      prima_antiguedad: 0,
      prima_hijo: 0,
    },
  })

  useEffect(() => {
    loadTiposNomina()
    loadTiposEmpleado()
    if (isEditing) loadEmpleado()
  }, [id])

  const loadTiposNomina = async () => {
    try {
      const res = await api.get('/empleados/tipos-nomina')
      setTiposNomina(res.data)
    } catch (error) {
      console.error('Error cargando tipos de nómina:', error)
    }
  }

  const loadTiposEmpleado = async () => {
    try {
      const res = await api.get('/empleados/tipos-empleado')
      setTiposEmpleado(res.data)
    } catch (error) {
      console.error('Error cargando tipos de empleado:', error)
    }
  }

  const loadEmpleado = async () => {
    if (!id) return
    setLoading(true)
    try {
      const res = await api.get(`/empleados/${id}`)
      const emp = res.data
      form.reset({
        cedula: emp.cedula,
        nombres: emp.nombres,
        apellidos: emp.apellidos,
        tipo_nomina: emp.tipo_nomina,
        tipo_empleado: emp.tipo_empleado || '',
        fecha_ingreso: emp.fecha_ingreso,
        cargo: emp.cargo || '',
        departamento: emp.departamento,
        institucion: emp.institucion,
        sueldo_base: Number(emp.sueldo_base) || 0,
        prima_profesionalizacion: Number(emp.prima_profesionalizacion) || 0,
        prima_antiguedad: Number(emp.prima_antiguedad) || 0,
        prima_hijo: Number(emp.prima_hijo) || 0,
      })
    } catch (error) {
      toast.error('Error cargando empleado')
      navigate('/empleados')
    } finally {
      setLoading(false)
    }
  }

  const onSubmit = async (data: EmpleadoFormData) => {
    setLoading(true)
    try {
      const payload = {
        ...data,
        tipo_empleado: data.tipo_empleado?.trim() || null,
        sueldo_base: Number(data.sueldo_base),
        prima_profesionalizacion: Number(data.prima_profesionalizacion),
        prima_antiguedad: Number(data.prima_antiguedad),
        prima_hijo: Number(data.prima_hijo),
      }

      if (isEditing) {
        await api.put(`/empleados/${id}`, payload)
        toast.success('Empleado actualizado')
      } else {
        await api.post('/empleados', payload)
        toast.success('Empleado creado')
      }
      navigate('/empleados')
    } catch (error: any) {
      // Log completo del error para debugging
      console.error('Error guardando empleado:', {
        message: error.message,
        response: error.response?.data,
        status: error.response?.status,
        config: error.config?.url,
        stack: error.stack
      })
      const detail = error.response?.data?.detail || error.message || 'Error guardando empleado'
      toast.error(detail)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="main-content">
      <div className="flex items-center gap-4 mb-6">
        <Link to="/empleados" className="btn btn-ghost">
          <ArrowLeft className="w-4 h-4" />
        </Link>
        <div>
          <h1 className="page-title">{isEditing ? 'Editar empleado' : 'Nuevo empleado'}</h1>
          <p className="page-subtitle">{isEditing ? 'Actualiza los datos del empleado' : 'Registra un nuevo empleado en el sistema'}</p>
        </div>
      </div>

      {loading && !isEditing ? (
        <div className="flex justify-center p-8">
          <Loader2 className="w-8 h-8 animate-spin text-clebc-primary" />
        </div>
      ) : (
        <div className="card">
          <div className="card-body">
            <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6 max-w-2xl">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="form-group">
                  <label htmlFor="cedula" className="label">Cédula *</label>
                  <input
                    {...form.register('cedula')}
                    type="text"
                    id="cedula"
                    className={clsx('input', form.formState.errors.cedula && 'input-error')}
                    disabled={isEditing}
                    required
                  />
                  {form.formState.errors.cedula && (
                    <p className="text-sm text-clebc-error">{form.formState.errors.cedula.message}</p>
                  )}
                </div>

                <div className="form-group">
                  <label htmlFor="tipo_nomina" className="label">Tipo de nómina *</label>
                  <select
                    {...form.register('tipo_nomina')}
                    id="tipo_nomina"
                    className={clsx('input', form.formState.errors.tipo_nomina && 'input-error')}
                    required
                  >
                    <option value="">Seleccionar...</option>
                    {tiposNomina.map((tipo) => (
                      <option key={tipo} value={tipo}>{tipo}</option>
                    ))}
                  </select>
                  {form.formState.errors.tipo_nomina && (
                    <p className="text-sm text-clebc-error">{form.formState.errors.tipo_nomina.message}</p>
                  )}
                </div>

                <div className="form-group">
                  <label htmlFor="tipo_empleado" className="label">
                    Tipo de empleado <span className="text-clebc-text-secondary font-normal">(opcional)</span>
                  </label>
                  <select
                    {...form.register('tipo_empleado')}
                    id="tipo_empleado"
                    className="input"
                  >
                    <option value="">Sin especificar</option>
                    {tiposEmpleado.map((tipo) => (
                      <option key={tipo} value={tipo}>{tipo}</option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="nombres" className="label">Nombres *</label>
                  <input
                    {...form.register('nombres')}
                    type="text"
                    id="nombres"
                    className={clsx('input', form.formState.errors.nombres && 'input-error')}
                    required
                  />
                  {form.formState.errors.nombres && (
                    <p className="text-sm text-clebc-error">{form.formState.errors.nombres.message}</p>
                  )}
                </div>

                <div className="form-group">
                  <label htmlFor="apellidos" className="label">Apellidos *</label>
                  <input
                    {...form.register('apellidos')}
                    type="text"
                    id="apellidos"
                    className={clsx('input', form.formState.errors.apellidos && 'input-error')}
                    required
                  />
                  {form.formState.errors.apellidos && (
                    <p className="text-sm text-clebc-error">{form.formState.errors.apellidos.message}</p>
                  )}
                </div>

                <div className="form-group">
                  <label htmlFor="fecha_ingreso" className="label">Fecha de ingreso *</label>
                  <input
                    {...form.register('fecha_ingreso')}
                    type="date"
                    id="fecha_ingreso"
                    className={clsx('input', form.formState.errors.fecha_ingreso && 'input-error')}
                    required
                  />
                  {form.formState.errors.fecha_ingreso && (
                    <p className="text-sm text-clebc-error">{form.formState.errors.fecha_ingreso.message}</p>
                  )}
                </div>

                <div className="form-group">
                  <label htmlFor="cargo" className="label">Cargo</label>
                  <input
                    {...form.register('cargo')}
                    type="text"
                    id="cargo"
                    className="input"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-clebc-secondary-light/50">
                <Link to="/empleados" className="btn btn-outline">
                  Cancelar
                </Link>
                <button type="submit" disabled={loading} className="btn btn-primary">
                  {loading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Guardando...
                    </>
                  ) : (
                    isEditing ? 'Actualizar' : 'Crear'
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}