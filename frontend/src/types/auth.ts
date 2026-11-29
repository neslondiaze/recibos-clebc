// Tipos de autenticación
export interface UsuarioResponse {
  id: number
  email: string
  nombre_completo: string
  cedula: string | null
  rol: 'admin' | 'rrhh' | 'empleado'
  telefono: string | null
  activo: boolean
  two_fa_enabled: boolean
  ultimo_acceso: string | null
  creado_en: string
  actualizado_en: string
}

export interface Token {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  requires_2fa: boolean
}

export interface TwoFASetupData {
  secret: string
  qr_code_base64: string
  backup_codes: string[]
  issuer: string
}