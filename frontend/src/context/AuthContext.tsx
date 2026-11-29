import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { api } from '../services/api'
import type { UsuarioResponse, Token } from '../types/auth'

interface AuthContextType {
  user: UsuarioResponse | null
  loading: boolean
  login: (email: string, password: string, totpCode?: string) => Promise<{ requires2FA: boolean }>
  register: (data: RegisterData) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
  setup2FA: () => Promise<TwoFASetupData>
  confirm2FA: (code: string) => Promise<void>
  verify2FA: (code: string) => Promise<void>
  disable2FA: (code: string, backupCode?: string) => Promise<void>
}

interface RegisterData {
  email: string
  password: string
  nombre_completo: string
  cedula?: string
  telefono?: string
}

interface TwoFASetupData {
  secret: string
  qr_code_base64: string
  backup_codes: string[]
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UsuarioResponse | null>(null)
  const [loading, setLoading] = useState(true)

  // Cargar usuario al iniciar
  useEffect(() => {
    const initAuth = async () => {
      const token = localStorage.getItem('access_token')
      if (token) {
        try {
          await refreshUser()
        } catch {
          logout()
        }
      }
      setLoading(false)
    }
    initAuth()
  }, [])

  const refreshUser = useCallback(async () => {
    try {
      const response = await api.get<UsuarioResponse>('/auth/me')
      setUser(response.data)
    } catch {
      setUser(null)
      throw new Error('No autenticado')
    }
  }, [])

  const login = async (email: string, password: string, totpCode?: string) => {
    const formData = new FormData()
    formData.append('username', email)
    formData.append('password', password)
    if (totpCode) {
      formData.append('totp_code', totpCode)
    }

    const response = await api.post<Token>('/auth/login', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })

    const { access_token, refresh_token, requires_2fa } = response.data

    localStorage.setItem('access_token', access_token)
    if (refresh_token) {
      localStorage.setItem('refresh_token', refresh_token)
    }

    if (!requires_2fa) {
      await refreshUser()
    }

    return { requires2FA: requires_2fa }
  }

  const register = async (data: RegisterData) => {
    await api.post('/auth/register', data)
  }

  const logout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    setUser(null)
  }

  const setup2FA = async () => {
    const response = await api.post<TwoFASetupData>('/auth/2fa/setup')
    return response.data
  }

  const confirm2FA = async (code: string) => {
    await api.post('/auth/2fa/confirm', { totp_code: code })
    await refreshUser()
  }

  const disable2FA = async (code: string, backupCode?: string) => {
    await api.post('/auth/2fa/disable', { totp_code: code, backup_code: backupCode })
    await refreshUser()
  }

  const verify2FA = async (code: string) => {
    await api.post('/auth/2fa/verify', { totp_code: code })
    await refreshUser()
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        register,
        logout,
        refreshUser,
        setup2FA,
        confirm2FA,
        verify2FA,
        disable2FA,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}