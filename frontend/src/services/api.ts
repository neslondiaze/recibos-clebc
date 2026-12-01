import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios'

const API_URL = (import.meta.env.VITE_API_URL ?? 'http://localhost:8000').replace(/\/+$/, '')
// Origen del API sin el prefijo /api/v1 (evita duplicarlo si VITE_API_URL ya lo incluye)
const API_ORIGIN = API_URL.replace(/\/api\/v1$/, '')

// Si VITE_API_URL es string vacía, usar path relativo para pasar por Vite proxy
const baseURL = API_ORIGIN ? `${API_ORIGIN}/api/v1` : '/api/v1'

// Origen del API (sin /api/v1) para resolver recursos estáticos como el logo.
// Si VITE_API_URL está vacío, se devuelve un path relativo.
export const apiOrigin = API_ORIGIN

/**
 * Convierte una URL relativa devuelta por el backend (ej. /uploads/logo.png)
 * en una URL absoluta contra el origen del API. Las URLs absolutas y los
 * data/blob URLs se devuelven sin cambios.
 */
export function resolveApiAssetUrl(url?: string | null): string {
  if (!url) return ''
  if (/^(?:[a-z][a-z\d+.-]*:)?\/\//i.test(url) || url.startsWith('data:') || url.startsWith('blob:')) {
    return url
  }
  const path = url.startsWith('/') ? url : `/${url}`
  return apiOrigin ? `${apiOrigin}${path}` : path
}

export const api = axios.create({
  baseURL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
})

// Interceptor para agregar token de autorización
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('access_token')
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Interceptor para manejar errores y refresh token
api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean }

    // Si es error 401 y no es un endpoint de auth y no hemos reintentado
    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest.url?.includes('/auth/') &&
      !originalRequest._retry
    ) {
      originalRequest._retry = true

      try {
        const refreshToken = localStorage.getItem('refresh_token')
        if (refreshToken) {
          const response = await axios.post(`${baseURL}/auth/refresh`, {
            refresh_token: refreshToken,
          })

          const { access_token, refresh_token: newRefreshToken } = response.data
          localStorage.setItem('access_token', access_token)
          if (newRefreshToken) {
            localStorage.setItem('refresh_token', newRefreshToken)
          }

          // Reintentar request original
          if (originalRequest.headers) {
            originalRequest.headers.Authorization = `Bearer ${access_token}`
          }
          return api(originalRequest)
        }
      } catch {
        // Refresh falló - limpiar y redirigir a login
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        window.location.href = '/login'
        return Promise.reject(error)
      }
    }

    return Promise.reject(error)
  }
)

// Helpers para endpoints comunes
export const authApi = {
  login: (email: string, password: string, totpCode?: string) => {
    const formData = new FormData()
    formData.append('username', email)
    formData.append('password', password)
    if (totpCode) formData.append('totp_code', totpCode)
    return api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  register: (data: RegisterData) => api.post('/auth/register', data),
  me: () => api.get('/auth/me'),
  updateMe: (data: Partial<RegisterData>) => api.put('/auth/me', data),
  setup2FA: () => api.post('/auth/2fa/setup'),
  verify2FA: (code: string) => api.post('/auth/2fa/verify', { totp_code: code }),
  confirm2FA: (code: string) => api.post('/auth/2fa/confirm', { totp_code: code }),
  disable2FA: (code: string, backupCode?: string) => api.post('/auth/2fa/disable', { totp_code: code, backup_code: backupCode }),
  refresh: (refreshToken: string) => api.post('/auth/refresh', { refresh_token: refreshToken }),
}

export const empleadosApi = {
  list: (params?: EmpleadosListParams) => api.get('/empleados', { params }),
  get: (id: number) => api.get(`/empleados/${id}`),
  create: (data: EmpleadoCreate) => api.post('/empleados', data),
  update: (id: number, data: EmpleadoUpdate) => api.put(`/empleados/${id}`, data),
  delete: (id: number) => api.delete(`/empleados/${id}`),
  getTiposNomina: () => api.get('/empleados/tipos-nomina'),
  getRecibos: (id: number) => api.get(`/empleados/${id}/recibos`),
}

export const periodosApi = {
  list: (params?: PeriodosListParams) => api.get('/periodos', { params }),
  get: (id: number) => api.get(`/periodos/${id}`),
  create: (data: PeriodoCreate) => api.post('/periodos', data),
  update: (id: number, data: PeriodoUpdate) => api.put(`/periodos/${id}`, data),
  cerrar: (id: number) => api.put(`/periodos/${id}/cerrar`),
  actual: () => api.get('/periodos/actual'),
}

export const recibosApi = {
  list: (params?: RecibosListParams) => api.get('/recibos', { params }),
  get: (id: number) => api.get(`/recibos/${id}`),
  generarMasivo: (data: ReciboGenerarMasivo) => api.post('/recibos/generar', data),
  downloadPdf: (id: number) => api.get(`/recibos/${id}/pdf`, { responseType: 'blob' }),
  viewHtml: (id: number) => api.get(`/recibos/${id}/html`),
  regenerar: (id: number) => api.post(`/recibos/${id}/regenerar`),
  verificar: (code: string) => api.get(`/recibos/verificar/${code}`),
}

export const portalApi = {
  misRecibos: (params?: PortalRecibosParams) => api.get('/portal/mis-recibos', { params }),
  downloadPdf: (id: number) => api.get(`/portal/mis-recibos/${id}/pdf`, { responseType: 'blob' }),
  viewHtml: (id: number) => api.get(`/portal/mis-recibos/${id}/html`),
  getAniosDisponibles: () => api.get('/portal/recibos-disponibles/anios'),
  getPeriodosDisponibles: (anio: number) => api.get('/portal/recibos-disponibles/periodos', { params: { anio } }),
}

export const cargasApi = {
  list: (params?: CargasListParams) => api.get('/cargas', { params }),
  get: (id: number) => api.get(`/cargas/${id}`),
  upload: (file: File) => {
    const formData = new FormData()
    formData.append('archivo', file)
    return api.post('/cargas/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  reprocesar: (id: number) => api.post(`/cargas/${id}/reprocesar`),
  plantilla: () => api.get('/cargas/plantilla', { responseType: 'blob' }),
}

export const adminApi = {
  usuarios: (params?: AdminUsuariosParams) => api.get('/admin/usuarios', { params }),
  updateUsuarioRol: (id: number, rol: string) => {
  const formData = new FormData();
  formData.append('rol', rol);
  return api.put(`/admin/usuarios/${id}/rol`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
},
  auditoria: (params?: AuditoriaParams) => api.get('/admin/auditoria', { params }),
  estadisticas: () => api.get('/admin/estadisticas'),
  backup: () => api.post('/admin/backup', {}, { responseType: 'blob' }),
  trabajadoresBreakdown: () => api.get('/admin/trabajadores-breakdown'),
  ultimaCarga: () => api.get('/admin/ultima-carga'),
  periodosMesesCargados: () => api.get('/admin/periodos-meses-cargados'),
}

export const configuracionApi = {
  publica: () => api.get<ConfiguracionPublica>('/configuracion/publica'),
  getAdmin: () => api.get<Record<string, unknown> | ConfiguracionItem[]>('/admin/configuracion'),
  updateAdmin: (data: Record<string, string>) => api.put('/admin/configuracion', data),
  uploadLogo: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post<{ logo_url: string }>('/admin/configuracion/logo', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

export interface ConfiguracionPublica {
  logo_url?: string | null
  institucion?: string | null
  nombre_sistema?: string | null
}

export interface ConfiguracionItem {
  clave: string
  valor: string | null
}

// Tipos para parámetros
export interface RegisterData {
  email: string
  password: string
  nombre_completo: string
  cedula?: string
  telefono?: string
}

export interface EmpleadosListParams {
  page?: number
  page_size?: number
  search?: string
  tipo_nomina?: string
  activo?: boolean
}

export interface PeriodosListParams {
  page?: number
  page_size?: number
  estado?: string
}

export interface RecibosListParams {
  page?: number
  page_size?: number
  empleado_id?: number
  periodo_id?: number
  search?: string
  fecha_desde?: string
  fecha_hasta?: string
}

export interface PortalRecibosParams {
  page?: number
  page_size?: number
  periodo_id?: number
  anio?: number
}

export interface CargasListParams {
  page?: number
  page_size?: number
  estado?: string
}

export interface AdminUsuariosParams {
  page?: number
  page_size?: number
  rol?: string
  activo?: boolean
}

export interface AuditoriaParams {
  page?: number
  page_size?: number
  usuario_id?: number
  accion?: string
  entidad?: string
}

export interface EmpleadoCreate {
  cedula: string
  nombres: string
  apellidos: string
  tipo_nomina: string
  tipo_empleado?: string | null
  fecha_ingreso: string
  cargo?: string
  departamento?: string
  institucion?: string
  sueldo_base?: number
  prima_profesionalizacion?: number
  prima_antiguedad?: number
  prima_hijo?: number
}

export interface EmpleadoUpdate extends Partial<EmpleadoCreate> {
  activo?: boolean
}

export interface PeriodoCreate {
  anio: number
  mes: number
  quincena: number
  fecha_inicio: string
  fecha_fin: string
}

export interface PeriodoUpdate {
  fecha_inicio?: string
  fecha_fin?: string
  estado?: string
}

export interface ReciboGenerarMasivo {
  periodo_id: number
  empleado_ids?: number[]
  forzar_regeneracion?: boolean
}

export interface EmpleadoList {
  id: number
  cedula: string
  nombres: string
  apellidos: string
  tipo_nomina: string
  tipo_empleado?: string | null
  cargo: string | null
  activo: boolean
  nombre_completo: string
}

export interface PeriodoResponse {
  id: number
  anio: number
  mes: number
  quincena: number
  fecha_inicio: string
  fecha_fin: string
  fecha_procesamiento: string | null
  estado: string
  creado_en: string
  nombre: string
  periodo_key: string
}

// Tipos para notificaciones
export type TipoNotificacion =
  | 'info'
  | 'success'
  | 'warning'
  | 'error'
  | 'recibo_generado'
  | 'recibo_entregado'
  | 'periodo_cercano'
  | 'carga_exitosa'
  | 'carga_fallida'
  | 'sistema'

export interface Notificacion {
  id: number
  tipo: TipoNotificacion
  titulo: string
  mensaje: string
  leida: boolean
  datos_extra: string | null
  creado_en: string
  leida_en: string | null
}

export interface NotificacionesListParams {
  leida?: boolean
  tipo?: TipoNotificacion
  page?: number
  page_size?: number
}

// API de notificaciones
export const notificacionesApi = {
  list: (params?: NotificacionesListParams) => api.get('/notificaciones', { params }),
  countUnread: () => api.get('/notificaciones/no-leidas/count'),
  markAsRead: (id: number) => api.put(`/notificaciones/${id}/leer`),
  markAllAsRead: () => api.put('/notificaciones/leer-todas'),
  // Admin
  adminCrear: (data: any) => api.post('/notificaciones/admin/crear', data),
  adminUsuarios: () => api.get('/notificaciones/admin/usuarios'),
}