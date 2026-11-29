import { useEffect, useState, useRef } from 'react'
import { Link } from 'react-router-dom'
import { api, type EmpleadoList, type EmpleadosListParams } from '../services/api'
import { Plus, Search, Edit, Trash2, Eye, Loader2, ChevronLeft, ChevronRight, Upload, FileText, AlertCircle, CheckCircle } from 'lucide-react'
import { clsx } from 'clsx'
import toast from 'react-hot-toast'

export default function Empleados() {
  const [empleados, setEmpleados] = useState<EmpleadoList[]>([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState<EmpleadosListParams>({
    page: 1,
    page_size: 20,
    search: '',
    tipo_nomina: '',
    activo: undefined,
  })
  const [tiposNomina, setTiposNomina] = useState<string[]>([])
  const [importing, setImporting] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    loadEmpleados()
    loadTiposNomina()
  }, [filters])

  const loadEmpleados = async () => {
    setLoading(true)
    try {
      const res = await api.get('/empleados', { params: filters })
      setEmpleados(res.data)
      // Nota: El backend debería retornar total_count en headers o respuesta
    } catch (error) {
      console.error('Error cargando empleados:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadTiposNomina = async () => {
    try {
      const res = await api.get('/empleados/tipos-nomina')
      setTiposNomina(res.data)
    } catch (error) {
      console.error('Error cargando tipos de nómina:', error)
    }
  }

  const handleSearch = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFilters((prev) => ({ ...prev, search: e.target.value, page: 1 }))
  }

  const handleFilterChange = (key: keyof EmpleadosListParams, value: any) => {
    setFilters((prev) => ({ ...prev, [key]: value, page: 1 }))
  }

  const handlePageChange = (page: number) => {
    setFilters((prev) => ({ ...prev, page }))
  }

  const handleDelete = async (id: number) => {
    if (!window.confirm('¿Estás seguro de desactivar este empleado?')) return
    try {
      await api.delete(`/empleados/${id}`)
      loadEmpleados()
    } catch (error) {
      console.error('Error eliminando empleado:', error)
    }
  }

  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    const allowedTypes = [
      'text/csv',
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      'application/vnd.ms-excel'
    ]
    const allowedExtensions = ['.csv', '.xlsx', '.xls']
    const ext = '.' + file.name.split('.').pop()?.toLowerCase()

    if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(ext)) {
      toast.error('Tipo de archivo no permitido. Use CSV, XLSX o XLS')
      return
    }

    if (file.size > 10 * 1024 * 1024) {
      toast.error('El archivo supera el límite de 10MB')
      return
    }

    setImporting(true)
    try {
      const formData = new FormData()
      formData.append('archivo', file)

      const res = await api.post('/empleados/importar', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })

      const resultados = res.data
      const exitosos = resultados.filter((r: any) => r.success).length
      const errores = resultados.filter((r: any) => !r.success).length

      toast.success(`Importación completada: ${exitosos} exitosos, ${errores} con errores`)
      
      if (errores > 0) {
        const detalles = resultados.filter((r: any) => !r.success).map((r: any) => `Fila ${r.row}: ${r.errors.join(', ')}`).join('\n')
        console.error('Errores de importación:', detalles)
      }

      loadEmpleados()
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Error importando empleados')
    } finally {
      setImporting(false)
      if (fileInputRef.current) {
        fileInputRef.current.value = ''
      }
    }
  }

  return (
    <div className="main-content">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="page-title">Empleados</h1>
          <p className="page-subtitle">Gestión de personal y datos de nómina</p>
        </div>
        <div className="flex gap-2">
          <input
            type="file"
            ref={fileInputRef}
            accept=".csv,.xlsx,.xls"
            onChange={handleImport}
            className="hidden"
            id="file-import-empleados"
            disabled={importing}
          />
          <label
            htmlFor="file-import-empleados"
            className="btn btn-secondary"
            title="Importar lista de trabajadores (CSV, XLSX, XLS)"
          >
            <Upload className="w-4 h-4" />
            Cargar lista
          </label>
          <Link to="/empleados/nuevo" className="btn btn-primary">
            <Plus className="w-4 h-4" />
            Nuevo empleado
          </Link>
        </div>
      </div>

      {/* Filtros */}
      <div className="card mb-6">
        <div className="card-body">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-clebc-text-secondary" />
              <input
                type="text"
                placeholder="Buscar por nombre, apellido o cédula..."
                value={filters.search || ''}
                onChange={handleSearch}
                className="input pl-10"
              />
            </div>
            <select
              value={filters.tipo_nomina || ''}
              onChange={(e) => handleFilterChange('tipo_nomina', e.target.value)}
              className="input"
            >
              <option value="">Todas las Nóminas</option>
              {tiposNomina.map((tipo) => (
                <option key={tipo} value={tipo}>{tipo}</option>
              ))}
            </select>
            <div className="flex items-center gap-2 text-sm text-clebc-text-secondary">
              {empleados.length} resultados
            </div>
          </div>
        </div>
      </div>

      {/* Tabla */}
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
                  <th>Cédula</th>
                  <th>Nombre completo</th>
                  <th>Tipo nómina</th>
                  <th>Cargo</th>
                  <th className="w-32">Acciones</th>
                </tr>
              </thead>
              <tbody>
                {empleados.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="text-center py-8 text-clebc-text-secondary">
                      No se encontraron empleados
                    </td>
                  </tr>
                ) : (
                  empleados.map((emp) => (
                    <tr key={emp.id}>
                      <td className="font-mono">{emp.cedula}</td>
                      <td className="font-medium">{emp.nombre_completo || `${emp.apellidos} ${emp.nombres}` || '—'}</td>
                      <td>
                        <span className="badge badge-clebc">{emp.tipo_nomina}</span>
                      </td>
                      <td>{emp.cargo || '-'}</td>
                      <td>
                        <div className="flex items-center gap-2">
                          <Link
                            to={`/empleados/${emp.id}/editar`}
                            className="btn btn-ghost btn-sm p-2 text-clebc-text-secondary hover:text-clebc-primary"
                            title="Editar"
                          >
                            <Edit className="w-4 h-4" />
                          </Link>
                          <Link
                            to={`/empleados/${emp.id}/recibos`}
                            className="btn btn-ghost btn-sm p-2 text-clebc-text-secondary hover:text-blue-600"
                            title="Ver recibos"
                          >
                            <Eye className="w-4 h-4" />
                          </Link>
                          {emp.activo && (
                            <button
                              onClick={() => handleDelete(emp.id)}
                              className="btn btn-ghost btn-sm p-2 text-clebc-text-secondary hover:text-red-600"
                              title="Desactivar"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          )}
        </div>

        {/* Paginación */}
        {empleados.length === filters.page_size && (
          <div className="card-footer flex items-center justify-between">
            <div className="text-sm text-clebc-text-secondary">
              Página {filters.page}
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => handlePageChange((filters.page || 1) - 1)}
                disabled={(filters.page || 1) <= 1}
                className="btn btn-outline btn-sm"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                onClick={() => handlePageChange((filters.page || 1) + 1)}
                disabled={empleados.length < (filters.page_size || 20)}
                className="btn btn-outline btn-sm"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}