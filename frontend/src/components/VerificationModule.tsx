import { useState } from 'react'
import {
  CheckCircle2,
  XCircle,
  Loader2,
  User,
  Calendar,
  DollarSign,
  Shield,
  X,
} from 'lucide-react'
import { clsx } from 'clsx'
import { recibosApi } from '@/services/api'
import toast from 'react-hot-toast'

interface Empleado {
  id: number
  nombre: string
  cedula: string
}

interface Periodo {
  id: number
  nombre: string
}

interface Recibo {
  id: number
  empleado: Empleado
  periodo: Periodo
  fecha_emision: string
  total_asignaciones: number
  total_deducciones: number
  neto_a_cobrar: number
  estado: string
  hash_contenido: string
  hash_valido: boolean
  verification_code: string
}

interface VerificationResult {
  valido: boolean
  hash_valido: boolean
  verification_code: string
  recibo: Recibo | null
  mensaje?: string
}

type VerificationStatus = 'idle' | 'loading' | 'success' | 'error'

interface VerificationModuleProps {
  onClose?: () => void
}

export function VerificationModule({ onClose }: VerificationModuleProps) {
  const [code, setCode] = useState('')
  const [status, setStatus] = useState<VerificationStatus>('idle')
  const [result, setResult] = useState<VerificationResult | null>(null)
  const [errorMessage, setErrorMessage] = useState('')

  const handleVerify = async () => {
    const trimmedCode = code.trim().toUpperCase()
    if (!trimmedCode) {
      setErrorMessage('Ingrese un código de verificación')
      return
    }

    if (trimmedCode.length !== 16) {
      setErrorMessage('El código debe tener 16 caracteres')
      return
    }

    setStatus('loading')
    setErrorMessage('')

    try {
      const response = await recibosApi.verificar(trimmedCode)
      const data: VerificationResult = response.data

      if (data.valido) {
        setResult(data)
        setStatus('success')
        toast.success('Código verificado correctamente')
        // Auto-cerrar después de 3 segundos si hay onClose
        if (onClose) {
          setTimeout(() => onClose(), 3000)
        }
      } else {
        setErrorMessage(data.mensaje || 'Código inválido')
        setStatus('error')
        toast.error(data.mensaje || 'Código inválido')
      }
    } catch (error: unknown) {
      const err = error as { response?: { data?: { mensaje?: string } } }
      const msg = err.response?.data?.mensaje || 'Error al verificar el código'
      setErrorMessage(msg)
      setStatus('error')
      toast.error(msg)
    }
  }

  const handleClear = () => {
    setCode('')
    setResult(null)
    setStatus('idle')
    setErrorMessage('')
  }

  const handleCodeChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, '')
    setCode(value)
    if (status === 'error') {
      setStatus('idle')
      setErrorMessage('')
    }
  }

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(value)
  }

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return date.toLocaleDateString('es-CO', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    })
  }

  return (
    <div className="w-full max-w-2xl mx-auto">
      <div className="card">
        <div className="card-header">
          <h2 className="text-xl font-bold text-clebc-text flex items-center gap-2">
            <Shield className="w-5 h-5 text-clebc-primary" aria-hidden="true" />
            Verificación de Recibos
          </h2>
          <p className="text-clebc-text-secondary text-sm mt-1">
            Ingrese el código de verificación de 16 caracteres para validar un recibo
          </p>
        </div>

        <div className="card-body">
          {status === 'idle' || status === 'loading' || status === 'error' ? (
            <div className="space-y-4">
              <div className="form-group">
                <label htmlFor="verification-code" className="label">
                  Código de Verificación
                </label>
                <div className="relative">
                  <input
                    id="verification-code"
                    type="text"
                    value={code}
                    onChange={handleCodeChange}
                    onKeyDown={(e) => e.key === 'Enter' && status !== 'loading' && handleVerify()}
                    placeholder="ABCD1234EFGH5678"
                    maxLength={16}
                    className={clsx(
                      'input font-mono tracking-wider text-center',
                      status === 'error' && 'input-error'
                    )}
                    disabled={status === 'loading'}
                    aria-describedby={
                      status === 'error' ? 'error-message' : undefined
                    }
                    aria-invalid={status === 'error'}
                  />
                  {status === 'loading' && (
                    <div className="absolute inset-y-0 right-0 flex items-center pr-3 pointer-events-none">
                      <Loader2 className="spinner-sm text-clebc-primary" aria-hidden="true" />
                    </div>
                  )}
                </div>
                {status === 'error' && (
                  <p id="error-message" className="text-sm text-clebc-error" role="alert">
                    {errorMessage}
                  </p>
                )}
                <p className="text-xs text-clebc-text-secondary text-center mt-1">
                  16 caracteres alfanuméricos (mayúsculas)
                </p>
              </div>

              <button
                type="button"
                onClick={handleVerify}
                disabled={status === 'loading' || code.length !== 16}
                className={clsx(
                  'btn btn-primary w-full',
                  status === 'loading' && 'opacity-75'
                )}
              >
                {status === 'loading' ? (
                  <>
                    <Loader2 className="spinner-sm" aria-hidden="true" />
                    Verificando...
                  </>
                ) : (
                  'Verificar'
                )}
              </button>
            </div>
          ) : null}

          {status === 'success' && result?.recibo && (
            <div className="space-y-4 animate-in fade-in duration-300" role="status" aria-live="polite">
              <div className="flex items-center justify-center gap-2 text-green-600">
                <CheckCircle2 className="w-8 h-8" aria-hidden="true" />
                <span className="text-lg font-semibold text-green-700">Recibo Verificado</span>
              </div>

              <div className="p-4 bg-green-50 border border-green-200 rounded-lg">
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div className="flex items-center gap-2 text-clebc-text-secondary">
                    <User className="w-4 h-4" aria-hidden="true" />
                    <span>Empleado</span>
                  </div>
                  <div className="font-medium text-clebc-text text-right">
                    {result.recibo.empleado.nombre}
                  </div>
                  <div className="flex items-center gap-2 text-clebc-text-secondary">
                    <User className="w-4 h-4" aria-hidden="true" />
                    <span>Cédula</span>
                  </div>
                  <div className="font-medium text-clebc-text text-right font-mono">
                    {result.recibo.empleado.cedula}
                  </div>
                  <div className="flex items-center gap-2 text-clebc-text-secondary">
                    <Calendar className="w-4 h-4" aria-hidden="true" />
                    <span>Período</span>
                  </div>
                  <div className="font-medium text-clebc-text text-right">
                    {result.recibo.periodo.nombre}
                  </div>
                  <div className="flex items-center gap-2 text-clebc-text-secondary">
                    <Calendar className="w-4 h-4" aria-hidden="true" />
                    <span>Fecha Emisión</span>
                  </div>
                  <div className="font-medium text-clebc-text text-right">
                    {formatDate(result.recibo.fecha_emision)}
                  </div>
                </div>
              </div>

              <div className="p-4 bg-clebc-background border border-clebc-secondary-light/50 rounded-lg">
                <h3 className="font-medium text-clebc-text mb-3 flex items-center gap-2">
                  <DollarSign className="w-4 h-4 text-clebc-primary" aria-hidden="true" />
                  Detalles Financieros
                </h3>
                <div className="grid grid-cols-3 gap-4 text-center">
                  <div className="p-3 bg-white rounded-lg border border-clebc-secondary-light/50">
                    <p className="text-xs text-clebc-text-secondary uppercase tracking-wider">
                      Asignaciones
                    </p>
                    <p className="text-lg font-bold text-clebc-text mt-1">
                      {formatCurrency(result.recibo.total_asignaciones)}
                    </p>
                  </div>
                  <div className="p-3 bg-white rounded-lg border border-clebc-secondary-light/50">
                    <p className="text-xs text-clebc-text-secondary uppercase tracking-wider">
                      Deducciones
                    </p>
                    <p className="text-lg font-bold text-clebc-error mt-1">
                      {formatCurrency(result.recibo.total_deducciones)}
                    </p>
                  </div>
                  <div className="p-3 bg-white rounded-lg border border-clebc-secondary-light/50">
                    <p className="text-xs text-clebc-text-secondary uppercase tracking-wider">
                      Neto a Cobrar
                    </p>
                    <p className="text-lg font-bold text-green-700 mt-1">
                      {formatCurrency(result.recibo.neto_a_cobrar)}
                    </p>
                  </div>
                </div>
              </div>

              <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                <h3 className="font-medium text-clebc-text mb-3 flex items-center gap-2">
                  <Shield className="w-4 h-4 text-blue-600" aria-hidden="true" />
                  Validación de Integridad
                </h3>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div className="flex items-center gap-2">
                    <Shield className={clsx(
                      'w-4 h-4 flex-shrink-0',
                      result.hash_valido ? 'text-green-600' : 'text-red-600'
                    )} aria-hidden="true" />
                    <span className="text-clebc-text-secondary">Hash del Contenido</span>
                  </div>
                  <div className="text-right font-medium">
                    <span className={clsx(
                      'badge',
                      result.hash_valido ? 'badge-success' : 'badge-error'
                    )}>
                      {result.hash_valido ? 'Válido' : 'Inválido'}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Shield className={clsx(
                      'w-4 h-4 flex-shrink-0',
                      result.valido ? 'text-green-600' : 'text-red-600'
                    )} aria-hidden="true" />
                    <span className="text-clebc-text-secondary">Verificación General</span>
                  </div>
                  <div className="text-right font-medium">
                    <span className={clsx(
                      'badge',
                      result.valido ? 'badge-success' : 'badge-error'
                    )}>
                      {result.valido ? 'Válido' : 'Inválido'}
                    </span>
                  </div>
                </div>
              </div>

              <div className="p-3 bg-clebc-background rounded-lg border border-clebc-secondary-light/50">
                <p className="text-xs text-clebc-text-secondary">
                  <strong>Código:</strong>{' '}
                  <span className="font-mono tracking-wider">{result.verification_code}</span>
                </p>
                <p className="text-xs text-clebc-text-secondary mt-1">
                  <strong>Hash:</strong>{' '}
                  <span className="font-mono text-xs break-all">{result.recibo.hash_contenido}</span>
                </p>
              </div>

              <button
                type="button"
                onClick={handleClear}
                className="btn btn-secondary w-full sm:w-auto"
              >
                <X className="w-4 h-4" aria-hidden="true" />
                Verificar Otro Código
              </button>
              {onClose && (
                <button
                  type="button"
                  onClick={onClose}
                  className="btn btn-ghost w-full sm:w-auto"
                >
                  <X className="w-4 h-4" aria-hidden="true" />
                  Cerrar
                </button>
              )}
            </div>
          )}

          {status === 'error' && (
            <div className="space-y-4 animate-in fade-in duration-300" role="alert" aria-live="assertive">
              <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-center">
                <XCircle className="w-10 h-10 text-red-500 mx-auto mb-2" aria-hidden="true" />
                <h3 className="font-semibold text-red-800">Código Inválido</h3>
                <p className="text-red-700 text-sm mt-1">{errorMessage}</p>
              </div>
              <button
                type="button"
                onClick={handleClear}
                className="btn btn-secondary w-full sm:w-auto"
              >
                <X className="w-4 h-4" aria-hidden="true" />
                Limpiar e Intentar de Nuevo
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}