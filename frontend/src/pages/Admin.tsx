import { useEffect, useState, useRef } from 'react'
import { api, type AuditoriaParams, configuracionApi, resolveApiAssetUrl, type ConfiguracionItem, notificacionesApi, type TipoNotificacion } from '../services/api'
import { Users, Shield, Database, TrendingUp, Loader2, Download, FileText, UserX, UserCheck, Briefcase, Upload, ChevronLeft, ChevronRight, Calendar, X, Settings, Plus, Pencil, Trash2, Check, Power, Image as ImageIcon, AlertCircle, RefreshCw, Building2, Bell, Send, User, MessageSquare } from 'lucide-react'
import toast from 'react-hot-toast'
import { clsx } from 'clsx'

interface UsuarioAdmin {
  id: number
  email: string
  nombre_completo: string
  cedula: string | null
  rol: string
  activo: boolean
  two_fa_enabled: boolean
  ultimo_acceso: string | null
  creado_en: string
}

interface AuditoriaLog {
  id: number
  usuario_id: number | null
  usuario_email: string | null
  accion: string
  entidad: string | null
  entidad_id: number | null
  detalle: string | null
  ip_origen: string | null
  user_agent: string | null
  creado_en: string
}

type TabId = 'usuarios' | 'auditoria' | 'notificaciones' | 'estadisticas' | 'backup' | 'configuracion'

const TABS: { id: TabId; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: 'usuarios', label: 'Usuarios', icon: Users },
  { id: 'auditoria', label: 'Auditoría', icon: Shield },
  { id: 'notificaciones', label: 'Notificaciones', icon: Bell },
  { id: 'estadisticas', label: 'Estadísticas', icon: TrendingUp },
  { id: 'backup', label: 'Backup', icon: Database },
  { id: 'configuracion', label: 'Configuración', icon: Settings },
]

interface TipoCatalogo {
  id: number
  nombre: string
  activo: boolean
  orden: number
}

function getApiErrorMessage(error: unknown, fallback: string): string {
  const detail = (error as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail
  return typeof detail === 'string' && detail.trim() ? detail : fallback
}

function sortTipos(list: TipoCatalogo[]): TipoCatalogo[] {
  return [...list].sort(
    (a, b) => (Number(a.orden) || 0) - (Number(b.orden) || 0) || a.nombre.localeCompare(b.nombre, 'es')
  )
}

function normalizeConfiguracion(data: Record<string, unknown> | ConfiguracionItem[] | null | undefined): Record<string, string> {
  if (!data) return {}

  if (Array.isArray(data)) {
    return data.reduce<Record<string, string>>((acc, item) => {
      if (item && typeof item.clave === 'string') {
        acc[item.clave] = item.valor == null ? '' : String(item.valor)
      }
      return acc
    }, {})
  }

  return Object.entries(data).reduce<Record<string, string>>((acc, [clave, valor]) => {
    if (valor === null || typeof valor !== 'object') {
      acc[clave] = valor == null ? '' : String(valor)
    }
    return acc
  }, {})
}

interface TiposConfigProps {
  idBase: string
  title: string
  description: string
  endpoint: string
  singular: string
  icon: React.ComponentType<{ className?: string }>
}

function TiposConfig({ idBase, title, description, endpoint, singular, icon: Icon }: TiposConfigProps) {
  const [items, setItems] = useState<TipoCatalogo[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [nuevoNombre, setNuevoNombre] = useState('')
  const [creating, setCreating] = useState(false)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editingNombre, setEditingNombre] = useState('')
  const [savingId, setSavingId] = useState<number | null>(null)
  const [aEliminar, setAEliminar] = useState<TipoCatalogo | null>(null)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [endpoint])

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await api.get(endpoint)
      const data = Array.isArray(res.data) ? (res.data as TipoCatalogo[]) : []
      setItems(sortTipos(data))
    } catch (err) {
      setError(getApiErrorMessage(err, `No se pudieron cargar los ${title.toLowerCase()}`))
    } finally {
      setLoading(false)
    }
  }

  const handleCreate = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const nombre = nuevoNombre.trim()
    if (!nombre) {
      toast.error('Ingresa un nombre')
      return
    }
    setCreating(true)
    try {
      const res = await api.post(endpoint, { nombre })
      const created = res.data as TipoCatalogo | undefined
      if (created && created.id != null) {
        setItems((prev) => sortTipos([...prev, created]))
      } else {
        await load()
      }
      setNuevoNombre('')
      toast.success(`${singular} creado`)
    } catch (err) {
      toast.error(getApiErrorMessage(err, `Error creando ${singular.toLowerCase()}`))
    } finally {
      setCreating(false)
    }
  }

  const startEdit = (item: TipoCatalogo) => {
    setEditingId(item.id)
    setEditingNombre(item.nombre)
  }

  const cancelEdit = () => {
    setEditingId(null)
    setEditingNombre('')
  }

  const handleSaveEdit = async (item: TipoCatalogo) => {
    const nombre = editingNombre.trim()
    if (!nombre) {
      toast.error('El nombre no puede estar vacío')
      return
    }
    if (nombre === item.nombre) {
      cancelEdit()
      return
    }
    setSavingId(item.id)
    try {
      const res = await api.put(`${endpoint}/${item.id}`, { nombre })
      const updated = res.data as Partial<TipoCatalogo> | undefined
      setItems((prev) =>
        sortTipos(prev.map((t) => (t.id === item.id ? { ...t, nombre, ...(updated || {}) } : t)))
      )
      cancelEdit()
      toast.success(`${singular} actualizado`)
    } catch (err) {
      toast.error(getApiErrorMessage(err, `Error actualizando ${singular.toLowerCase()}`))
    } finally {
      setSavingId(null)
    }
  }

  const handleToggleActivo = async (item: TipoCatalogo) => {
    const nuevoEstado = !item.activo
    setSavingId(item.id)
    try {
      const res = await api.put(`${endpoint}/${item.id}`, { activo: nuevoEstado })
      const updated = res.data as Partial<TipoCatalogo> | undefined
      setItems((prev) =>
        sortTipos(prev.map((t) => (t.id === item.id ? { ...t, activo: nuevoEstado, ...(updated || {}) } : t)))
      )
      toast.success(nuevoEstado ? `${singular} activado` : `${singular} desactivado`)
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Error cambiando el estado'))
    } finally {
      setSavingId(null)
    }
  }

  const handleDelete = async () => {
    if (!aEliminar) return
    setDeleting(true)
    try {
      await api.delete(`${endpoint}/${aEliminar.id}`)
      setItems((prev) => prev.filter((t) => t.id !== aEliminar.id))
      toast.success(`${singular} eliminado`)
      setAEliminar(null)
    } catch (err) {
      toast.error(getApiErrorMessage(err, `Error eliminando ${singular.toLowerCase()}`))
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="card">
      <div className="card-header flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-10 h-10 rounded-lg bg-clebc-primary/10 flex items-center justify-center flex-shrink-0" aria-hidden="true">
            <Icon className="w-5 h-5 text-clebc-primary" />
          </div>
          <div className="min-w-0">
            <h2 className="font-semibold text-clebc-text">{title}</h2>
            <p className="text-sm text-clebc-text-secondary">{description}</p>
          </div>
        </div>
        <span className="badge badge-clebc flex-shrink-0">{items.length}</span>
      </div>

      <div className="card-body space-y-4">
        <form onSubmit={handleCreate} className="flex flex-col sm:flex-row gap-3 sm:items-end">
          <div className="form-group flex-1">
            <label htmlFor={`nuevo-${idBase}`} className="label">Nuevo {singular.toLowerCase()}</label>
            <input
              id={`nuevo-${idBase}`}
              type="text"
              value={nuevoNombre}
              onChange={(e) => setNuevoNombre(e.target.value)}
              className="input"
              placeholder={`Nombre del ${singular.toLowerCase()}`}
              maxLength={100}
              disabled={creating}
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={creating || !nuevoNombre.trim()}>
            {creating ? (
              <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
            ) : (
              <Plus className="w-4 h-4" aria-hidden="true" />
            )}
            Agregar
          </button>
        </form>

        {error ? (
          <div className="flex flex-col sm:flex-row sm:items-center gap-3 p-4 rounded-lg bg-red-50 border border-red-200" role="alert">
            <AlertCircle className="w-5 h-5 text-clebc-error flex-shrink-0" aria-hidden="true" />
            <p className="text-sm text-clebc-error flex-1">{error}</p>
            <button type="button" onClick={() => void load()} className="btn btn-outline btn-sm">
              <RefreshCw className="w-4 h-4" aria-hidden="true" />
              Reintentar
            </button>
          </div>
        ) : loading ? (
          <div className="flex justify-center py-8">
            <Loader2 className="w-6 h-6 animate-spin text-clebc-primary" aria-label="Cargando" />
          </div>
        ) : (
          <div className="table-container scrollbar-thin" role="region" aria-label={title} tabIndex={0}>
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">Nombre</th>
                  <th scope="col">Estado</th>
                  <th scope="col" className="w-36 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody>
                {items.length === 0 ? (
                  <tr>
                    <td colSpan={3} className="text-center py-8 text-clebc-text-secondary">
                      No hay {title.toLowerCase()} registrados
                    </td>
                  </tr>
                ) : (
                  items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        {editingId === item.id ? (
                          <input
                            type="text"
                            value={editingNombre}
                            onChange={(e) => setEditingNombre(e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') {
                                e.preventDefault()
                                void handleSaveEdit(item)
                              } else if (e.key === 'Escape') {
                                cancelEdit()
                              }
                            }}
                            className="input py-1.5"
                            aria-label={`Editar nombre de ${item.nombre}`}
                            maxLength={100}
                            autoFocus
                          />
                        ) : (
                          <span className="font-medium text-clebc-text">{item.nombre}</span>
                        )}
                      </td>
                      <td>
                        <span className={clsx('badge', item.activo ? 'badge-success' : 'badge-error')}>
                          {item.activo ? 'Activo' : 'Inactivo'}
                        </span>
                      </td>
                      <td>
                        <div className="flex items-center justify-end gap-1">
                          {editingId === item.id ? (
                            <>
                              <button
                                type="button"
                                onClick={() => void handleSaveEdit(item)}
                                disabled={savingId === item.id}
                                className="btn btn-ghost btn-sm p-1.5 text-green-600 hover:text-green-700 hover:bg-green-50"
                                title="Guardar"
                                aria-label={`Guardar ${item.nombre}`}
                              >
                                {savingId === item.id ? (
                                  <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                                ) : (
                                  <Check className="w-4 h-4" aria-hidden="true" />
                                )}
                              </button>
                              <button
                                type="button"
                                onClick={cancelEdit}
                                disabled={savingId === item.id}
                                className="btn btn-ghost btn-sm p-1.5 text-clebc-text-secondary"
                                title="Cancelar"
                                aria-label="Cancelar edición"
                              >
                                <X className="w-4 h-4" aria-hidden="true" />
                              </button>
                            </>
                          ) : (
                            <>
                              <button
                                type="button"
                                onClick={() => startEdit(item)}
                                disabled={savingId === item.id}
                                className="btn btn-ghost btn-sm p-1.5 text-clebc-text-secondary hover:text-clebc-primary hover:bg-clebc-background"
                                title="Editar nombre"
                                aria-label={`Editar ${item.nombre}`}
                              >
                                <Pencil className="w-4 h-4" aria-hidden="true" />
                              </button>
                              <button
                                type="button"
                                onClick={() => void handleToggleActivo(item)}
                                disabled={savingId === item.id}
                                className={clsx(
                                  'btn btn-ghost btn-sm p-1.5 hover:bg-clebc-background',
                                  item.activo ? 'text-green-600 hover:text-yellow-600' : 'text-clebc-text-secondary hover:text-green-600'
                                )}
                                title={item.activo ? 'Desactivar' : 'Activar'}
                                aria-label={item.activo ? `Desactivar ${item.nombre}` : `Activar ${item.nombre}`}
                              >
                                {savingId === item.id ? (
                                  <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                                ) : (
                                  <Power className="w-4 h-4" aria-hidden="true" />
                                )}
                              </button>
                              <button
                                type="button"
                                onClick={() => setAEliminar(item)}
                                disabled={savingId === item.id}
                                className="btn btn-ghost btn-sm p-1.5 text-clebc-text-secondary hover:text-clebc-error hover:bg-red-50"
                                title="Eliminar"
                                aria-label={`Eliminar ${item.nombre}`}
                              >
                                <Trash2 className="w-4 h-4" aria-hidden="true" />
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {aEliminar && (
        <div
          className="modal-overlay"
          role="presentation"
          onClick={() => {
            if (!deleting) setAEliminar(null)
          }}
        >
          <div
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby={`eliminar-${idBase}`}
            onClick={(e) => e.stopPropagation()}
            onKeyDown={(e) => {
              if (e.key === 'Escape' && !deleting) setAEliminar(null)
            }}
          >
            <div className="modal-header">
              <h3 id={`eliminar-${idBase}`} className="font-semibold text-clebc-text">
                Eliminar {singular.toLowerCase()}
              </h3>
              <button
                type="button"
                onClick={() => setAEliminar(null)}
                disabled={deleting}
                className="btn btn-ghost btn-sm p-1.5"
                aria-label="Cerrar"
              >
                <X className="w-4 h-4" aria-hidden="true" />
              </button>
            </div>
            <div className="modal-body">
              <p className="text-clebc-text-secondary">
                ¿Seguro que deseas eliminar{' '}
                <strong className="text-clebc-text">{aEliminar.nombre}</strong>? Esta acción no se puede deshacer.
              </p>
            </div>
            <div className="modal-footer">
              <button type="button" onClick={() => setAEliminar(null)} disabled={deleting} className="btn btn-outline" autoFocus>
                Cancelar
              </button>
              <button type="button" onClick={() => void handleDelete()} disabled={deleting} className="btn btn-danger">
                {deleting ? (
                  <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Trash2 className="w-4 h-4" aria-hidden="true" />
                )}
                Eliminar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function ConfiguracionPanel() {
  const [loadingConfig, setLoadingConfig] = useState(true)
  const [configError, setConfigError] = useState<string | null>(null)
  const [logoPreview, setLogoPreview] = useState('/logo.png')
  const [logoFile, setLogoFile] = useState<File | null>(null)
  const [logoUploading, setLogoUploading] = useState(false)
  const [logoInputKey, setLogoInputKey] = useState(0)
  const [institucion, setInstitucion] = useState('')
  const [nombreSistema, setNombreSistema] = useState('')
  const [savingIdentidad, setSavingIdentidad] = useState(false)

  useEffect(() => {
    void loadConfiguracion()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (!logoFile) return
    const objectUrl = URL.createObjectURL(logoFile)
    setLogoPreview(objectUrl)
    return () => URL.revokeObjectURL(objectUrl)
  }, [logoFile])

  const loadConfiguracion = async () => {
    setLoadingConfig(true)
    setConfigError(null)
    try {
      const res = await configuracionApi.getAdmin()
      const normalized = normalizeConfiguracion(res.data)
      setInstitucion(normalized.institucion || '')
      setNombreSistema(normalized.nombre_sistema || '')
      setLogoPreview(normalized.logo_url ? resolveApiAssetUrl(normalized.logo_url) : '/logo.png')
    } catch {
      // Fallback: intentar al menos mostrar el logo público
      try {
        const pub = await configuracionApi.publica()
        setLogoPreview(pub.data?.logo_url ? resolveApiAssetUrl(pub.data.logo_url) : '/logo.png')
        setInstitucion(pub.data?.institucion || '')
        setNombreSistema(pub.data?.nombre_sistema || '')
      } catch {
        setLogoPreview('/logo.png')
      }
      setConfigError('No se pudo cargar la configuración del sistema. Puedes reintentar.')
    } finally {
      setLoadingConfig(false)
    }
  }

  const handleLogoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] || null
    if (!file) {
      setLogoFile(null)
      return
    }
    if (!file.type.startsWith('image/')) {
      toast.error('Selecciona un archivo de imagen')
      e.target.value = ''
      return
    }
    if (!['image/png', 'image/jpeg', 'image/jpg', 'image/svg+xml'].includes(file.type)) {
      toast.error('Formato no válido. Usa PNG, JPG o SVG')
      e.target.value = ''
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      toast.error('La imagen no debe superar 10 MB')
      e.target.value = ''
      return
    }
    setLogoFile(file)
  }

  const handleLogoUpload = async () => {
    if (!logoFile) {
      toast.error('Selecciona una imagen primero')
      return
    }
    setLogoUploading(true)
    try {
      const res = await configuracionApi.uploadLogo(logoFile)
      const logoUrl = res.data?.logo_url
      if (logoUrl) {
        setLogoPreview(resolveApiAssetUrl(logoUrl))
      } else {
        await loadConfiguracion()
      }
      setLogoFile(null)
      setLogoInputKey((key) => key + 1)
      toast.success('Logo actualizado correctamente')
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Error subiendo el logo'))
    } finally {
      setLogoUploading(false)
    }
  }

  const handleSaveIdentidad = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    setSavingIdentidad(true)
    try {
      const valores = {
        institucion: institucion.trim(),
        nombre_sistema: nombreSistema.trim(),
      }
      await configuracionApi.updateAdmin(valores)
      toast.success('Datos institucionales guardados')
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Error guardando la configuración'))
    } finally {
      setSavingIdentidad(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Logo institucional */}
      <div className="card">
        <div className="card-header flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-clebc-primary/10 flex items-center justify-center flex-shrink-0" aria-hidden="true">
            <ImageIcon className="w-5 h-5 text-clebc-primary" />
          </div>
          <div>
            <h2 className="font-semibold text-clebc-text">Logo institucional</h2>
            <p className="text-sm text-clebc-text-secondary">
              Logo, nombre del sistema e institución visibles en la aplicación.
            </p>
          </div>
        </div>

        <div className="card-body space-y-5">
          {configError && (
            <div className="flex flex-col sm:flex-row sm:items-center gap-3 p-4 rounded-lg bg-yellow-50 border border-yellow-200" role="alert">
              <AlertCircle className="w-5 h-5 text-yellow-600 flex-shrink-0" aria-hidden="true" />
              <p className="text-sm text-yellow-800 flex-1">{configError}</p>
              <button type="button" onClick={() => void loadConfiguracion()} className="btn btn-outline btn-sm">
                <RefreshCw className="w-4 h-4" aria-hidden="true" />
                Reintentar
              </button>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div>
              <p className="label">Vista previa</p>
              <div className="w-full h-44 rounded-lg border border-clebc-secondary-light/50 bg-clebc-background flex items-center justify-center overflow-hidden">
                {loadingConfig ? (
                  <Loader2 className="w-6 h-6 animate-spin text-clebc-primary" aria-label="Cargando logo" />
                ) : (
                  <img
                    src={logoPreview}
                    alt="Logo institucional actual"
                    className="max-h-36 max-w-full object-contain p-2"
                    onError={() => setLogoPreview('/logo.png')}
                  />
                )}
              </div>
              <p className="text-xs text-clebc-text-secondary mt-2">
                Si no hay un logo configurado se muestra el logo por defecto.
              </p>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault()
                void handleLogoUpload()
              }}
              className="space-y-4"
            >
              <div className="form-group">
                <label htmlFor="logo_file" className="label">Subir nuevo logo</label>
                <input
                  key={logoInputKey}
                  id="logo_file"
                  type="file"
                  accept="image/png,image/jpeg,image/svg+xml"
                  onChange={handleLogoChange}
                  disabled={logoUploading}
                  className="input file:mr-3 file:py-1 file:px-3 file:rounded-md file:border-0 file:bg-clebc-primary/10 file:text-clebc-primary file:text-sm file:font-medium"
                />
                <p className="text-xs text-clebc-text-secondary">PNG, JPG o SVG. Máximo 10 MB.</p>
              </div>
              <button type="submit" className="btn btn-primary" disabled={!logoFile || logoUploading}>
                {logoUploading ? (
                  <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Upload className="w-4 h-4" aria-hidden="true" />
                )}
                {logoUploading ? 'Subiendo...' : 'Subir logo'}
              </button>
            </form>
          </div>

          {/* Identidad institucional */}
          <div className="pt-5 border-t border-clebc-secondary-light/50">
            <h3 className="font-medium text-clebc-text mb-3 flex items-center gap-2">
              <Building2 className="w-4 h-4 text-clebc-primary" aria-hidden="true" />
              Identidad institucional
            </h3>
            <form onSubmit={handleSaveIdentidad} className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="form-group">
                <label htmlFor="nombre_sistema" className="label">Nombre del sistema</label>
                <input
                  id="nombre_sistema"
                  type="text"
                  value={nombreSistema}
                  onChange={(e) => setNombreSistema(e.target.value)}
                  className="input"
                  placeholder="CLEBC"
                  maxLength={100}
                  required
                  disabled={loadingConfig || savingIdentidad}
                />
              </div>
              <div className="form-group">
                <label htmlFor="institucion" className="label">Institución</label>
                <input
                  id="institucion"
                  type="text"
                  value={institucion}
                  onChange={(e) => setInstitucion(e.target.value)}
                  className="input"
                  placeholder="Consejo Legislativo del Estado Bolivariano de Cojedes"
                  maxLength={200}
                  required
                  disabled={loadingConfig || savingIdentidad}
                />
              </div>
              <div className="md:col-span-2 flex justify-end">
                <button type="submit" className="btn btn-primary" disabled={loadingConfig || savingIdentidad || !institucion.trim() || !nombreSistema.trim()}>
                  {savingIdentidad ? (
                    <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                  ) : (
                    <Check className="w-4 h-4" aria-hidden="true" />
                  )}
                  Guardar cambios
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>

      {/* Catálogos */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <TiposConfig
          idBase="nomina"
          title="Tipos de nómina"
          description="Categorías disponibles al registrar empleados."
          endpoint="/admin/tipos-nomina"
          singular="Tipo de nómina"
          icon={FileText}
        />
        <TiposConfig
          idBase="empleado"
          title="Tipos de empleado"
          description="Clasificación opcional de los empleados."
          endpoint="/admin/tipos-empleado"
          singular="Tipo de empleado"
          icon={Briefcase}
        />
      </div>
    </div>
  )
}

// Componente para panel de notificaciones admin
function NotificacionesAdminPanel() {
  const [modo, setModo] = useState<'broadcast' | 'individual'>('broadcast')
  const [tipo, setTipo] = useState<TipoNotificacion>('info')
  const [titulo, setTitulo] = useState('')
  const [mensaje, setMensaje] = useState('')
  const [usuariosSeleccionados, setUsuariosSeleccionados] = useState<number[]>([])
  const [usuariosDisponibles, setUsuariosDisponibles] = useState<Array<{id: number, email: string, nombre: string, rol: string}>>([])
  const [loadingUsuarios, setLoadingUsuarios] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [soloActivos, setSoloActivos] = useState(true)

  const TIPOS_NOTIFICACION: { value: TipoNotificacion; label: string; icon: React.ReactNode; color: string; bgColor: string; borderColor: string; ringColor: string }[] = [
    { value: 'info', label: 'Información', icon: <MessageSquare className="w-4 h-4" />, color: 'text-blue-500', bgColor: 'bg-blue-500/10', borderColor: 'border-blue-500', ringColor: 'bg-blue-500/20' },
    { value: 'success', label: 'Éxito', icon: <Check className="w-4 h-4" />, color: 'text-green-500', bgColor: 'bg-green-500/10', borderColor: 'border-green-500', ringColor: 'bg-green-500/20' },
    { value: 'warning', label: 'Advertencia', icon: <AlertCircle className="w-4 h-4" />, color: 'text-amber-500', bgColor: 'bg-amber-500/10', borderColor: 'border-amber-500', ringColor: 'bg-amber-500/20' },
    { value: 'error', label: 'Error', icon: <X className="w-4 h-4" />, color: 'text-red-500', bgColor: 'bg-red-500/10', borderColor: 'border-red-500', ringColor: 'bg-red-500/20' },
    { value: 'recibo_generado', label: 'Recibo generado', icon: <FileText className="w-4 h-4" />, color: 'text-indigo-500', bgColor: 'bg-indigo-500/10', borderColor: 'border-indigo-500', ringColor: 'bg-indigo-500/20' },
    { value: 'recibo_entregado', label: 'Recibo entregado', icon: <UserCheck className="w-4 h-4" />, color: 'text-purple-500', bgColor: 'bg-purple-500/10', borderColor: 'border-purple-500', ringColor: 'bg-purple-500/20' },
    { value: 'periodo_cercano', label: 'Período cercano', icon: <Calendar className="w-4 h-4" />, color: 'text-orange-500', bgColor: 'bg-orange-500/10', borderColor: 'border-orange-500', ringColor: 'bg-orange-500/20' },
    { value: 'carga_exitosa', label: 'Carga exitosa', icon: <Upload className="w-4 h-4" />, color: 'text-teal-500', bgColor: 'bg-teal-500/10', borderColor: 'border-teal-500', ringColor: 'bg-teal-500/20' },
    { value: 'carga_fallida', label: 'Carga fallida', icon: <AlertCircle className="w-4 h-4" />, color: 'text-rose-500', bgColor: 'bg-rose-500/10', borderColor: 'border-rose-500', ringColor: 'bg-rose-500/20' },
    { value: 'sistema', label: 'Sistema', icon: <Settings className="w-4 h-4" />, color: 'text-gray-500', bgColor: 'bg-gray-500/10', borderColor: 'border-gray-500', ringColor: 'bg-gray-500/20' },
  ]

  useEffect(() => {
    cargarUsuarios()
  }, [soloActivos])

  const cargarUsuarios = async () => {
    setLoadingUsuarios(true)
    try {
      const res = await notificacionesApi.adminUsuarios()
      setUsuariosDisponibles(res.data)
    } catch (error) {
      toast.error('Error cargando usuarios')
    } finally {
      setLoadingUsuarios(false)
    }
  }

  const handleEnviar = async () => {
    if (!titulo.trim() || !mensaje.trim()) {
      toast.error('Título y mensaje son obligatorios')
      return
    }
    if (modo === 'individual' && usuariosSeleccionados.length === 0) {
      toast.error('Selecciona al menos un destinatario')
      return
    }

    setEnviando(true)
    try {
      await notificacionesApi.adminCrear({
        tipo,
        titulo,
        mensaje,
        usuario_ids: modo === 'individual' ? usuariosSeleccionados : undefined,
        solo_activos: soloActivos,
      })
      toast.success(`Notificación enviada a ${modo === 'broadcast' ? 'todos los usuarios' : `${usuariosSeleccionados.length} usuario(s)`}`)
      setTitulo('')
      setMensaje('')
      setUsuariosSeleccionados([])
    } catch (error) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      toast.error(detail || 'Error enviando notificación')
    } finally {
      setEnviando(false)
    }
  }

  const toggleUsuario = (id: number) => {
    setUsuariosSeleccionados(prev => 
      prev.includes(id) ? prev.filter(u => u !== id) : [...prev, id]
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-clebc-text">Enviar Notificaciones</h2>
          <p className="text-clebc-text-secondary">Envía notificaciones a todos los usuarios o a destinatarios específicos</p>
        </div>
        <div className="flex items-center gap-2">
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={soloActivos}
              onChange={(e) => setSoloActivos(e.target.checked)}
              className="checkbox checkbox-clebc"
            />
            Solo usuarios activos
          </label>
        </div>
      </div>

      <div className="card">
        <div className="card-body">
          <h3 className="font-medium text-clebc-text mb-4">Modo de envío</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <label className={clsx(
              'relative flex cursor-pointer items-center justify-center p-4 border-2 rounded-lg transition-all',
              modo === 'broadcast' 
                ? 'border-clebc-primary bg-clebc-primary/5' 
                : 'border-clebc-secondary-light hover:border-clebc-primary/50'
            )}>
              <input
                type="radio"
                name="modo"
                value="broadcast"
                checked={modo === 'broadcast'}
                onChange={() => setModo('broadcast')}
                className="sr-only"
              />
              <div className="text-center">
                <div className="w-12 h-12 mx-auto mb-2 rounded-full bg-blue-100 flex items-center justify-center">
                  <Send className="w-6 h-6 text-blue-600" />
                </div>
                <p className="font-medium text-clebc-text">Broadcast (Todos)</p>
                <p className="text-sm text-clebc-text-secondary mt-1">Envía a todos los usuarios del sistema</p>
              </div>
            </label>
            <label className={clsx(
              'relative flex cursor-pointer items-center justify-center p-4 border-2 rounded-lg transition-all',
              modo === 'individual' 
                ? 'border-clebc-primary bg-clebc-primary/5' 
                : 'border-clebc-secondary-light hover:border-clebc-primary/50'
            )}>
              <input
                type="radio"
                name="modo"
                value="individual"
                checked={modo === 'individual'}
                onChange={() => setModo('individual')}
                className="sr-only"
              />
              <div className="text-center">
                <div className="w-12 h-12 mx-auto mb-2 rounded-full bg-green-100 flex items-center justify-center">
                  <User className="w-6 h-6 text-green-600" />
                </div>
                <p className="font-medium text-clebc-text">Individual</p>
                <p className="text-sm text-clebc-text-secondary mt-1">Selecciona destinatarios específicos</p>
              </div>
            </label>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-body">
          <h3 className="font-medium text-clebc-text mb-4">Tipo de notificación</h3>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            {TIPOS_NOTIFICACION.map((t) => (
              <label key={t.value} className={clsx(
                'relative flex flex-col items-center p-3 border-2 rounded-lg cursor-pointer transition-all',
                tipo === t.value 
                  ? `${t.borderColor} ${t.bgColor}` 
                  : 'border-clebc-secondary-light hover:border-clebc-primary/50'
              )}>
                <input
                  type="radio"
                  name="tipo"
                  value={t.value}
                  checked={tipo === t.value}
                  onChange={() => setTipo(t.value)}
                  className="sr-only"
                />
                <div className={clsx('w-10 h-10 rounded-full flex items-center justify-center mb-2', t.ringColor)}>
                  {t.icon}
                </div>
                <span className="text-sm font-medium text-clebc-text text-center">{t.label}</span>
              </label>
            ))}
          </div>
        </div>
      </div>

      {modo === 'individual' && (
        <div className="card">
          <div className="card-body">
            <h3 className="font-medium text-clebc-text mb-4">Destinatarios</h3>
            {loadingUsuarios ? (
              <div className="flex justify-center py-8">
                <Loader2 className="w-8 h-8 animate-spin text-clebc-primary" />
              </div>
            ) : usuariosDisponibles.length === 0 ? (
              <p className="text-clebc-text-secondary text-center py-8">No hay usuarios disponibles</p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 max-h-96 overflow-y-auto">
                {usuariosDisponibles.map((u) => (
                  <label key={u.id} className={clsx(
                    'relative flex items-center gap-3 p-3 border rounded-lg cursor-pointer transition-all',
                    usuariosSeleccionados.includes(u.id)
                      ? 'border-clebc-primary bg-clebc-primary/5'
                      : 'border-clebc-secondary-light hover:border-clebc-primary/50'
                  )}>
                    <input
                      type="checkbox"
                      checked={usuariosSeleccionados.includes(u.id)}
                      onChange={() => toggleUsuario(u.id)}
                      className="checkbox checkbox-clebc"
                    />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-clebc-text truncate">{u.nombre}</p>
                      <p className="text-sm text-clebc-text-secondary truncate">{u.email}</p>
                      <span className="inline-block mt-1 px-2 py-0.5 text-xs rounded-full badge-clebc">{u.rol}</span>
                    </div>
                  </label>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      <div className="card">
        <div className="card-body">
          <h3 className="font-medium text-clebc-text mb-4">Contenido de la notificación</h3>
          <div className="space-y-4">
            <div className="form-group">
              <label htmlFor="titulo" className="label">Título *</label>
              <input
                id="titulo"
                type="text"
                value={titulo}
                onChange={(e) => setTitulo(e.target.value)}
                className="input"
                placeholder="Asunto de la notificación"
                maxLength={200}
                required
              />
            </div>
            <div className="form-group">
              <label htmlFor="mensaje" className="label">Mensaje *</label>
              <textarea
                id="mensaje"
                value={mensaje}
                onChange={(e) => setMensaje(e.target.value)}
                className="input"
                placeholder="Contenido del mensaje..."
                rows={5}
                required
              />
            </div>
          </div>
        </div>
      </div>

      <div className="flex justify-end">
        <button
          onClick={handleEnviar}
          disabled={enviando || !titulo.trim() || !mensaje.trim() || (modo === 'individual' && usuariosSeleccionados.length === 0)}
          className="btn btn-primary"
        >
          {enviando ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin mr-2" />
              Enviando...
            </>
          ) : (
            <>
              <Send className="w-4 h-4 mr-2" />
              {modo === 'broadcast' ? 'Enviar a todos' : `Enviar a ${usuariosSeleccionados.length} usuario(s)`}
            </>
          )}
        </button>
      </div>
    </div>
  )
}
export default function Admin() {
  const [activeTab, setActiveTab] = useState<TabId>('usuarios')
  const [loading, setLoading] = useState(false)
  const tabsRef = useRef<HTMLDivElement>(null)

  // Usuarios
  const [usuarios, setUsuarios] = useState<UsuarioAdmin[]>([])
  const [usuariosFilters, setUsuariosFilters] = useState({ page: 1, page_size: 20, rol: undefined as string | undefined, activo: undefined as boolean | undefined })
  const [usuariosTotal, setUsuariosTotal] = useState(0)

  // Auditoría
  const [auditoria, setAuditoria] = useState<AuditoriaLog[]>([])
  const [auditoriaFilters, setAuditoriaFilters] = useState<AuditoriaParams & { fecha_desde?: string; fecha_hasta?: string }>({
    page: 1,
    page_size: 50,
    accion: '',
    entidad: '',
    fecha_desde: '',
    fecha_hasta: '',
  })
  const [auditoriaTotal, setAuditoriaTotal] = useState(0)

  // Estadísticas
  const [stats, setStats] = useState<any>(null)

  // Keyboard navigation for tabs
  const handleTabKeyDown = (e: React.KeyboardEvent) => {
    const tabsArray = TABS.map(t => t.id)
    const currentIndex = tabsArray.indexOf(activeTab)
    let newIndex = currentIndex

    switch (e.key) {
      case 'ArrowRight':
        e.preventDefault()
        newIndex = (currentIndex + 1) % tabsArray.length
        break
      case 'ArrowLeft':
        e.preventDefault()
        newIndex = (currentIndex - 1 + tabsArray.length) % tabsArray.length
        break
      case 'Home':
        e.preventDefault()
        newIndex = 0
        break
      case 'End':
        e.preventDefault()
        newIndex = tabsArray.length - 1
        break
      default:
        return
    }
    setActiveTab(tabsArray[newIndex])
    // Focus the new tab
    setTimeout(() => {
      const tabButton = tabsRef.current?.querySelector(`[data-tab="${tabsArray[newIndex]}"]`) as HTMLElement
      tabButton?.focus()
    }, 0)
  }

  useEffect(() => {
    loadUsuarios()
    loadAuditoria()
    loadStats()
  }, [usuariosFilters, auditoriaFilters])

  const loadUsuarios = async () => {
    setLoading(true)
    try {
      const params = Object.fromEntries(
        Object.entries(usuariosFilters).filter(([, v]) => v !== undefined && v !== '')
      )
      const res = await api.get('/admin/usuarios', { params })
      setUsuarios(res.data)
      setUsuariosTotal(res.headers?.['x-total-count'] ? Number(res.headers['x-total-count']) : res.data.length)
    } catch (error) {
      toast.error('Error cargando usuarios')
    } finally {
      setLoading(false)
    }
  }

  const loadAuditoria = async () => {
    try {
      const res = await api.get('/admin/auditoria', { params: auditoriaFilters })
      setAuditoria(res.data)
      setAuditoriaTotal(res.headers?.['x-total-count'] ? Number(res.headers['x-total-count']) : res.data.length)
    } catch (error) {
      console.error('Error cargando auditoría:', error)
    }
  }

  const loadStats = async () => {
    try {
      const res = await api.get('/admin/estadisticas')
      setStats(res.data)
    } catch (error) {
      console.error('Error cargando estadísticas:', error)
    }
  }

  const handleRolChange = async (userId: number, newRol: string) => {
    try {
      await api.put(`/admin/usuarios/${userId}/rol`, { rol: newRol })
      toast.success('Rol actualizado')
      loadUsuarios()
    } catch (error) {
      toast.error('Error actualizando rol')
    }
  }

  const handleToggleActivo = async (userId: number, newActivo: boolean) => {
    try {
      await api.put(`/admin/usuarios/${userId}`, { activo: newActivo })
      toast.success(newActivo ? 'Usuario activado' : 'Usuario desactivado')
      loadUsuarios()
    } catch (error: any) {
      const msg = error.response?.data?.detail || 'Error cambiando estado'
      toast.error(msg)
    }
  }

  const downloadBackup = async () => {
    setLoading(true)
    try {
      const res = await api.get('/admin/backup', { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `backup_clebc_${new Date().toISOString().split('T')[0]}.sqlite`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      toast.success('Backup descargado correctamente')
    } catch (error) {
      toast.error('Error descargando backup')
    } finally {
      setLoading(false)
    }
  }

  const clearAuditoriaFilters = () => {
    setAuditoriaFilters({ page: 1, page_size: 50, accion: '', entidad: '', fecha_desde: '', fecha_hasta: '' })
  }

  const hasAuditoriaFilters = auditoriaFilters.accion || auditoriaFilters.entidad || auditoriaFilters.fecha_desde || auditoriaFilters.fecha_hasta

  const getRolBadge = (rol: string) => {
    const badges: Record<string, string> = {
      admin: 'bg-red-100 text-red-700',
      rrhh: 'bg-blue-100 text-blue-700',
      empleado: 'bg-clebc-primary/10 text-clebc-primary',
    }
    return badges[rol] || 'bg-gray-100 text-gray-700'
  }

  const formatDateTime = (dateStr: string | null) => {
    if (!dateStr) return 'Nunca'
    return new Date(dateStr).toLocaleString('es-VE', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  return (
    <div className="main-content">
      <div className="mb-6">
        <h1 className="page-title">Administración</h1>
        <p className="page-subtitle">Gestión de usuarios, auditoría y configuración del sistema</p>
      </div>

      {/* Tabs - Keyboard navigable */}
      <div className="card mb-6">
        <div className="border-b border-clebc-secondary-light/50 overflow-x-auto">
          <nav
            ref={tabsRef}
            className="flex gap-1 px-4 min-w-max"
            aria-label="Secciones de administración"
            role="tablist"
          >
            {TABS.map((tab) => (
              <button
                key={tab.id}
                data-tab={tab.id}
                onClick={() => setActiveTab(tab.id)}
                onKeyDown={(e) => handleTabKeyDown(e)}
                role="tab"
                aria-selected={activeTab === tab.id}
                aria-controls={`panel-${tab.id}`}
                id={`tab-${tab.id}`}
                className={clsx(
                  'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors whitespace-nowrap focus:outline-none focus:ring-2 focus:ring-clebc-primary focus:ring-offset-2 -mb-px',
                  activeTab === tab.id
                    ? 'border-clebc-primary text-clebc-primary'
                    : 'border-transparent text-clebc-text-secondary hover:text-clebc-text hover:border-clebc-secondary-light/50'
                )}
              >
                <tab.icon className="w-4 h-4" aria-hidden="true" />
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="card-body">
          {/* Usuarios Tab */}
          <div
            role="tabpanel"
            id="panel-usuarios"
            aria-labelledby="tab-usuarios"
            hidden={activeTab !== 'usuarios'}
            className={activeTab !== 'usuarios' ? 'hidden' : ''}
          >
            <div className="space-y-4">
              {/* Filters */}
              <div className="flex flex-col sm:flex-row gap-4">
                <div className="form-group flex-1">
                  <label htmlFor="rol_filter" className="label">Filtrar por rol</label>
                  <select
                    id="rol_filter"
                    value={usuariosFilters.rol || ''}
                    onChange={(e) => setUsuariosFilters((prev) => ({ ...prev, rol: e.target.value || undefined, page: 1 }))}
                    className="input"
                  >
                    <option value="">Todos</option>
                    <option value="admin">Administrador</option>
                    <option value="rrhh">Recursos Humanos</option>
                    <option value="empleado">Empleado</option>
                  </select>
                </div>
                <div className="form-group">
                  <label htmlFor="activo_filter" className="label">Estado</label>
                  <select
                    id="activo_filter"
                    value={usuariosFilters.activo !== undefined ? String(usuariosFilters.activo) : ''}
                    onChange={(e) => setUsuariosFilters((prev) => ({ ...prev, activo: e.target.value === '' ? undefined : e.target.value === 'true', page: 1 }))}
                    className="input"
                  >
                    <option value="">Todos</option>
                    <option value="true">Activos</option>
                    <option value="false">Inactivos</option>
                  </select>
                </div>
                <div className="form-group sm:w-64">
                  <label htmlFor="page_size_usuarios" className="label">Por página</label>
                  <select
                    id="page_size_usuarios"
                    value={usuariosFilters.page_size}
                    onChange={(e) => setUsuariosFilters((prev) => ({ ...prev, page_size: Number(e.target.value), page: 1 }))}
                    className="input"
                  >
                    <option value={10}>10</option>
                    <option value={20}>20</option>
                    <option value={50}>50</option>
                    <option value={100}>100</option>
                  </select>
                </div>
              </div>

              {/* Users Table */}
              <div className="table-container scrollbar-thin" role="region" aria-label="Tabla de usuarios" tabIndex={0}>
                <table className="table" role="grid">
                  <thead>
                    <tr>
                      <th scope="col">Usuario</th>
                      <th scope="col">Email</th>
                      <th scope="col">Cédula</th>
                      <th scope="col">Rol</th>
                      <th scope="col">2FA</th>
                      <th scope="col">Último acceso</th>
                      <th scope="col">Estado</th>
                      <th scope="col" className="w-32">Acciones</th>
                    </tr>
                  </thead>
                  <tbody>
                    {usuarios.length === 0 ? (
                      <tr>
                        <td colSpan={8} className="text-center py-8 text-clebc-text-secondary">
                          No hay usuarios registrados
                        </td>
                      </tr>
                    ) : (
                      usuarios.map((u) => (
                        <tr key={u.id}>
                          <td className="font-medium">{u.nombre_completo}</td>
                          <td>{u.email}</td>
                          <td className="font-mono">{u.cedula || '-'}</td>
                          <td>
                            <select
                              value={u.rol}
                              onChange={(e) => handleRolChange(u.id, e.target.value)}
                              className={clsx('badge px-2 py-1 text-xs cursor-pointer', getRolBadge(u.rol))}
                              aria-label={`Cambiar rol de ${u.nombre_completo}`}
                            >
                              <option value="admin">Administrador</option>
                              <option value="rrhh">Recursos Humanos</option>
                              <option value="empleado">Empleado</option>
                            </select>
                          </td>
                          <td>
                            <span className={clsx('badge flex items-center gap-1', u.two_fa_enabled ? 'badge-success' : 'badge')}>
                              {u.two_fa_enabled ? (
                                <>
                                  <Shield className="w-3 h-3" aria-hidden="true" />
                                  Activo
                                </>
                              ) : (
                                'Inactivo'
                              )}
                            </span>
                          </td>
                          <td className="text-clebc-text-secondary text-sm">
                            {formatDateTime(u.ultimo_acceso)}
                          </td>
                          <td>
                            <span className={clsx('badge', u.activo ? 'badge-success' : 'badge-error')}>
                              {u.activo ? 'Activo' : 'Inactivo'}
                            </span>
                          </td>
                          <td>
                            <div className="flex items-center gap-1">
                              <button
                                onClick={() => handleToggleActivo(u.id, !u.activo)}
                                disabled={loading}
                                className="btn btn-ghost btn-sm p-1.5 text-clebc-text-secondary hover:text-clebc-primary hover:bg-clebc-background"
                                title={u.activo ? 'Desactivar usuario' : 'Activar usuario'}
                                aria-label={u.activo ? `Desactivar ${u.nombre_completo}` : `Activar ${u.nombre_completo}`}
                              >
                                {u.activo ? <UserX className="w-4 h-4" /> : <UserCheck className="w-4 h-4" />}
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>

              {/* Pagination Usuarios */}
              <div className="card-footer flex flex-col sm:flex-row items-center justify-between gap-4">
                <div className="text-sm text-clebc-text-secondary">
                  {usuariosTotal > 0
                    ? `Mostrando ${(((usuariosFilters.page ?? 1) - 1) * (usuariosFilters.page_size ?? 20)) + 1} - ${Math.min((usuariosFilters.page ?? 1) * (usuariosFilters.page_size ?? 20), usuariosTotal)} de ${usuariosTotal} usuarios`
                    : `Mostrando ${usuarios.length} usuarios`}
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setUsuariosFilters((prev) => ({ ...prev, page: (prev.page ?? 1) - 1 }))}
                    disabled={(usuariosFilters.page ?? 1) <= 1}
                    className="btn btn-outline btn-sm"
                    aria-label="Página anterior"
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </button>
                  <span className="text-sm text-clebc-text-secondary px-2">
                    Página {usuariosFilters.page ?? 1} de {Math.ceil(usuariosTotal / (usuariosFilters.page_size ?? 20)) || 1}
                  </span>
                  <button
                    onClick={() => setUsuariosFilters((prev) => ({ ...prev, page: (prev.page ?? 1) + 1 }))}
                    disabled={usuarios.length < (usuariosFilters.page_size ?? 20) || ((usuariosFilters.page ?? 1) * (usuariosFilters.page_size ?? 20)) >= usuariosTotal}
                    className="btn btn-outline btn-sm"
                    aria-label="Página siguiente"
                  >
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Auditoría Tab */}
          <div
            role="tabpanel"
            id="panel-auditoria"
            aria-labelledby="tab-auditoria"
            hidden={activeTab !== 'auditoria'}
            className={activeTab !== 'auditoria' ? 'hidden' : ''}
          >
            <div className="space-y-4">
              {/* Filters */}
              <div className="flex flex-col sm:flex-row gap-4">
                <div className="form-group flex-1">
                  <label htmlFor="accion_filter" className="label">Acción</label>
                  <select
                    id="accion_filter"
                    value={auditoriaFilters.accion || ''}
                    onChange={(e) => setAuditoriaFilters((prev) => ({ ...prev, accion: e.target.value || '', page: 1 }))}
                    className="input"
                  >
                    <option value="">Todas</option>
                    <option value="LOGIN">LOGIN</option>
                    <option value="LOGIN_FAILED">LOGIN_FAILED</option>
                    <option value="2FA_VERIFIED">2FA_VERIFIED</option>
                    <option value="2FA_ENABLED">2FA_ENABLED</option>
                    <option value="2FA_DISABLED">2FA_DISABLED</option>
                    <option value="CREATE_EMPLEADO">CREATE_EMPLEADO</option>
                    <option value="UPDATE_EMPLEADO">UPDATE_EMPLEADO</option>
                    <option value="DELETE_EMPLEADO">DELETE_EMPLEADO</option>
                    <option value="UPLOAD">UPLOAD</option>
                    <option value="DOWNLOAD">DOWNLOAD</option>
                    <option value="GENERATE">GENERATE</option>
                  </select>
                </div>
                <div className="form-group flex-1">
                  <label htmlFor="entidad_filter" className="label">Entidad</label>
                  <select
                    id="entidad_filter"
                    value={auditoriaFilters.entidad || ''}
                    onChange={(e) => setAuditoriaFilters((prev) => ({ ...prev, entidad: e.target.value || '', page: 1 }))}
                    className="input"
                  >
                    <option value="">Todas</option>
                    <option value="usuarios">Usuarios</option>
                    <option value="empleados">Empleados</option>
                    <option value="recibos">Recibos</option>
                    <option value="periodos">Períodos</option>
                    <option value="cargas_masivas">Cargas masivas</option>
                  </select>
                </div>
                <div className="form-group flex-1">
                  <label htmlFor="fecha_desde" className="label flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5" aria-hidden="true" />
                    Desde
                  </label>
                  <input
                    type="date"
                    id="fecha_desde"
                    value={auditoriaFilters.fecha_desde || ''}
                    onChange={(e) => setAuditoriaFilters((prev) => ({ ...prev, fecha_desde: e.target.value || '', page: 1 }))}
                    className="input"
                    max={new Date().toISOString().split('T')[0]}
                  />
                </div>
                <div className="form-group flex-1">
                  <label htmlFor="fecha_hasta" className="label flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5" aria-hidden="true" />
                    Hasta
                  </label>
                  <input
                    type="date"
                    id="fecha_hasta"
                    value={auditoriaFilters.fecha_hasta || ''}
                    onChange={(e) => setAuditoriaFilters((prev) => ({ ...prev, fecha_hasta: e.target.value || '', page: 1 }))}
                    className="input"
                    max={new Date().toISOString().split('T')[0]}
                  />
                </div>
                {hasAuditoriaFilters && (
                  <button
                    type="button"
                    onClick={clearAuditoriaFilters}
                    className="btn btn-ghost self-end mt-6 sm:mt-0"
                    aria-label="Limpiar filtros"
                  >
                    <X className="w-4 h-4" aria-hidden="true" />
                    Limpiar filtros
                  </button>
                )}
              </div>

              {/* Auditoría Table */}
              <div className="table-container scrollbar-thin" role="region" aria-label="Tabla de auditoría" tabIndex={0}>
                <table className="table" role="grid">
                  <thead>
                    <tr>
                      <th scope="col">Fecha</th>
                      <th scope="col">Usuario</th>
                      <th scope="col">Acción</th>
                      <th scope="col">Entidad</th>
                      <th scope="col">IP</th>
                    </tr>
                  </thead>
                  <tbody>
                    {auditoria.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="text-center py-8 text-clebc-text-secondary">
                          No hay registros de auditoría
                        </td>
                      </tr>
                    ) : (
                      auditoria.map((a) => (
                        <tr key={a.id}>
                          <td className="text-sm">{formatDateTime(a.creado_en)}</td>
                          <td>{a.usuario_email || 'Sistema'}</td>
                          <td>
                            <span className="badge badge-clebc">{a.accion}</span>
                          </td>
                          <td>{a.entidad || '-'}{a.entidad_id ? ` #${a.entidad_id}` : ''}</td>
                          <td className="font-mono text-xs">{a.ip_origen || '-'}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>

              {/* Pagination Auditoría */}
              <div className="card-footer flex flex-col sm:flex-row items-center justify-between gap-4">
                <div className="text-sm text-clebc-text-secondary">
                  {auditoriaTotal > 0
                    ? `Mostrando ${(((auditoriaFilters.page ?? 1) - 1) * (auditoriaFilters.page_size ?? 50)) + 1} - ${Math.min((auditoriaFilters.page ?? 1) * (auditoriaFilters.page_size ?? 50), auditoriaTotal)} de ${auditoriaTotal} registros`
                    : `Mostrando ${auditoria.length} registros`}
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setAuditoriaFilters((prev) => ({ ...prev, page: (prev.page ?? 1) - 1 }))}
                    disabled={(auditoriaFilters.page ?? 1) <= 1}
                    className="btn btn-outline btn-sm"
                    aria-label="Página anterior"
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </button>
                  <span className="text-sm text-clebc-text-secondary px-2">
                    Página {auditoriaFilters.page ?? 1} de {Math.ceil(auditoriaTotal / (auditoriaFilters.page_size ?? 50)) || 1}
                  </span>
                  <button
                    onClick={() => setAuditoriaFilters((prev) => ({ ...prev, page: (prev.page ?? 1) + 1 }))}
                    disabled={auditoria.length < (auditoriaFilters.page_size ?? 50) || ((auditoriaFilters.page ?? 1) * (auditoriaFilters.page_size ?? 50)) >= auditoriaTotal}
                    className="btn btn-outline btn-sm"
                    aria-label="Página siguiente"
                  >
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          </div>

      {/* Notificaciones Tab */}
      <div
        role="tabpanel"
        id="panel-notificaciones"
        aria-labelledby="tab-notificaciones"
        hidden={activeTab !== 'notificaciones'}
        className={activeTab !== 'notificaciones' ? 'hidden' : ''}
      >
        <NotificacionesAdminPanel />
      </div>

      {/* Estadísticas Tab */}
          <div
            role="tabpanel"
            id="panel-estadisticas"
            aria-labelledby="tab-estadisticas"
            hidden={activeTab !== 'estadisticas'}
            className={activeTab !== 'estadisticas' ? 'hidden' : ''}
          >
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="card p-6 hover:shadow-card-hover transition-shadow">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-clebc-text-secondary">Total usuarios</p>
                    <p className="text-3xl font-bold text-clebc-text">{stats?.total_usuarios || 0}</p>
                  </div>
                  <div className="w-14 h-14 rounded-xl bg-red-100 flex items-center justify-center" aria-hidden="true">
                    <Users className="w-7 h-7 text-red-600" />
                  </div>
                </div>
              </div>
              <div className="card p-6 hover:shadow-card-hover transition-shadow">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-clebc-text-secondary">Empleados activos</p>
                    <p className="text-3xl font-bold text-clebc-text">{stats?.empleados_activos || 0}</p>
                  </div>
                  <div className="w-14 h-14 rounded-xl bg-green-100 flex items-center justify-center" aria-hidden="true">
                    <Briefcase className="w-7 h-7 text-green-600" />
                  </div>
                </div>
              </div>
              <div className="card p-6 hover:shadow-card-hover transition-shadow">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-clebc-text-secondary">Recibos generados</p>
                    <p className="text-3xl font-bold text-clebc-text">{stats?.recibos_generados || 0}</p>
                  </div>
                  <div className="w-14 h-14 rounded-xl bg-blue-100 flex items-center justify-center" aria-hidden="true">
                    <FileText className="w-7 h-7 text-blue-600" />
                  </div>
                </div>
              </div>
              <div className="card p-6 hover:shadow-card-hover transition-shadow">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-clebc-text-secondary">Cargas procesadas</p>
                    <p className="text-3xl font-bold text-clebc-text">{stats?.cargas_procesadas || 0}</p>
                  </div>
                  <div className="w-14 h-14 rounded-xl bg-purple-100 flex items-center justify-center" aria-hidden="true">
                    <Upload className="w-7 h-7 text-purple-600" />
                  </div>
                </div>
              </div>
            </div>

            {stats && (
              <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="card p-6">
                  <h3 className="font-medium text-clebc-text mb-3">Distribución por rol</h3>
                  <div className="space-y-2">
                    {[
                      { rol: 'Administradores', count: stats.usuarios_por_rol?.admin || 0, color: 'bg-red-500' },
                      { rol: 'RRHH', count: stats.usuarios_por_rol?.rrhh || 0, color: 'bg-blue-500' },
                      { rol: 'Empleados', count: stats.usuarios_por_rol?.empleado || 0, color: 'bg-clebc-primary' },
                    ].map((item) => (
                      <div key={item.rol} className="flex items-center justify-between">
                        <span className="text-sm text-clebc-text-secondary">{item.rol}</span>
                        <div className="flex items-center gap-2">
                          <div className="w-24 h-2 bg-clebc-background rounded-full overflow-hidden">
                            <div
                              className={clsx('h-full rounded-full transition-all', item.color)}
                              style={{ width: stats.total_usuarios ? `${(item.count / stats.total_usuarios) * 100}%` : '0%' }}
                            />
                          </div>
                          <span className="font-medium text-clebc-text w-10 text-right">{item.count}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="card p-6">
                  <h3 className="font-medium text-clebc-text mb-3">Actividad reciente</h3>
                  <div className="space-y-2">
                    {[
                      { label: 'Logins (24h)', value: stats.logins_24h || 0, icon: Shield },
                      { label: 'Logins fallidos', value: stats.logins_fallidos_24h || 0, icon: UserX },
                      { label: '2FA verificaciones', value: stats.verificaciones_2fa_24h || 0, icon: Users },
                    ].map((item) => (
                      <div key={item.label} className="flex items-center justify-between">
                        <span className="text-sm text-clebc-text-secondary flex items-center gap-2">
                          <item.icon className="w-4 h-4" aria-hidden="true" />
                          {item.label}
                        </span>
                        <span className="font-bold text-clebc-text">{item.value}</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="card p-6">
                  <h3 className="font-medium text-clebc-text mb-3">Períodos</h3>
                  <div className="space-y-2">
                    {[
                      { label: 'Abiertos', value: stats.periodos_abiertos || 0, color: 'text-green-600' },
                      { label: 'Procesando', value: stats.periodos_procesando || 0, color: 'text-yellow-600' },
                      { label: 'Cerrados', value: stats.periodos_cerrados || 0, color: 'text-clebc-text-secondary' },
                    ].map((item) => (
                      <div key={item.label} className="flex items-center justify-between">
                        <span className="text-sm text-clebc-text-secondary">{item.label}</span>
                        <span className={clsx('font-bold', item.color)}>{item.value}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Backup Tab */}
          <div
            role="tabpanel"
            id="panel-backup"
            aria-labelledby="tab-backup"
            hidden={activeTab !== 'backup'}
            className={activeTab !== 'backup' ? 'hidden' : ''}
          >
            <div className="max-w-2xl">
              <div className="card p-6">
                <div className="text-center mb-6">
                  <div className="w-20 h-20 mx-auto mb-4 rounded-full bg-clebc-primary/10 flex items-center justify-center" aria-hidden="true">
                    <Database className="w-10 h-10 text-clebc-primary" />
                  </div>
                  <h3 className="text-lg font-semibold text-clebc-text mb-2">Backup de base de datos</h3>
                  <p className="text-clebc-text-secondary">
                    Descarga una copia completa de la base de datos SQLite para respaldo o migración.
                  </p>
                </div>

                <button
                  onClick={downloadBackup}
                  disabled={loading}
                  className="btn btn-primary w-full py-4 text-lg"
                >
                  {loading ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" aria-hidden="true" />
                      Generando backup...
                    </>
                  ) : (
                    <>
                      <Download className="w-5 h-5" aria-hidden="true" />
                      Descargar backup SQLite
                    </>
                  )}
                </button>

                <div className="mt-6 p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50 space-y-2 text-sm">
                  <p className="text-clebc-text-secondary">
                    <strong>El archivo incluirá:</strong>
                  </p>
                  <ul className="text-clebc-text-secondary space-y-1 list-disc list-inside">
                    <li>Usuarios y roles</li>
                    <li>Empleados y datos de nómina</li>
                    <li>Períodos y recibos generados</li>
                    <li>Registros de auditoría completos</li>
                    <li>Cargas masivas procesadas</li>
                    <li>Configuración del sistema</li>
                  </ul>
                  <p className="text-xs text-clebc-text-secondary mt-2">
                    Formato: SQLite (.sqlite) • Compatible con DB Browser for SQLite, DBeaver, etc.
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Configuración Tab */}
          <div
            role="tabpanel"
            id="panel-configuracion"
            aria-labelledby="tab-configuracion"
            hidden={activeTab !== 'configuracion'}
            className={activeTab !== 'configuracion' ? 'hidden' : ''}
          >
            {activeTab === 'configuracion' && <ConfiguracionPanel />}
          </div>
        </div>
      </div>
    </div>
  )
}