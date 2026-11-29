import { useState, useCallback } from 'react'
import { Copy, Check, Download, AlertTriangle, Key } from 'lucide-react'
import { clsx } from 'clsx'

interface BackupCodesProps {
  /** Array of backup codes */
  codes: string[]
  /** Title for the section */
  title?: string
  /** Warning message */
  warning?: string
  /** Whether codes can be copied individually */
  copyable?: boolean
  /** Whether to show download button */
  showDownload?: boolean
  /** Download filename */
  downloadFilename?: string
  /** Callback when a code is copied */
  onCopy?: (code: string, index: number) => void
  /** Custom className for the container */
  className?: string
  /** Grid columns on different breakpoints */
  columns?: {
    base?: number
    sm?: number
    md?: number
    lg?: number
  }
}

export function BackupCodes({
  codes,
  title = 'Códigos de respaldo',
  warning = 'Guarda estos códigos en un lugar seguro. Cada código solo funciona una vez. Si pierdes acceso a tu app autenticadora, usa uno de estos códigos para entrar.',
  copyable = true,
  showDownload = true,
  downloadFilename = 'codigos-respaldo-2fa.txt',
  onCopy,
  className,
  columns = { base: 2, sm: 3, md: 4, lg: 5 },
}: BackupCodesProps) {
  const [copiedIndices, setCopiedIndices] = useState<Set<number>>(new Set())
  const [downloaded, setDownloaded] = useState(false)

  const copyCode = useCallback(
    (index: number, code: string) => {
      navigator.clipboard.writeText(code)
      setCopiedIndices((prev) => new Set([...prev, index]))
      onCopy?.(code, index)

      // Reset copied state after 2 seconds
      setTimeout(() => {
        setCopiedIndices((prev) => {
          const next = new Set(prev)
          next.delete(index)
          return next
        })
      }, 2000)
    },
    [onCopy]
  )

  const handleDownload = useCallback(() => {
    const content = codes.map((code, i) => `${i + 1}. ${code}`).join('\n')
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = downloadFilename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
    setDownloaded(true)
    setTimeout(() => setDownloaded(false), 2000)
  }, [codes, downloadFilename])

  const formatCode = (code: string) => {
    // Format as groups of 4 for readability: XXXX-XXXX
    return code.match(/.{1,4}/g)?.join(' ') ?? code
  }

  const baseColumns = columns.base ?? 2
  const smColumns = columns.sm ?? 3
  const mdColumns = columns.md ?? 4
  const lgColumns = columns.lg ?? 5

  return (
    <div className={clsx('space-y-4', className)} role="region" aria-label="Códigos de respaldo 2FA">
      <div className="flex items-start gap-3 p-4 bg-amber-50 border border-amber-200 rounded-lg" role="alert">
        <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" aria-hidden="true" />
        <div>
          <h4 className="font-medium text-amber-800 flex items-center gap-2">
            <Key className="w-4 h-4" aria-hidden="true" />
            {title}
          </h4>
          <p className="text-sm text-amber-700 mt-1">{warning}</p>
        </div>
      </div>

      <div
        className={clsx(
          'grid gap-2',
          `grid-cols-${baseColumns}`,
          `sm:grid-cols-${smColumns}`,
          `md:grid-cols-${mdColumns}`,
          `lg:grid-cols-${lgColumns}`
        )}
        role="list"
        aria-label="Lista de códigos de respaldo"
      >
        {codes.map((code, index) => (
          <button
            key={index}
            type="button"
            onClick={() => copyable && copyCode(index, code)}
            disabled={!copyable}
            className={clsx(
              'relative group p-3 text-center font-mono text-sm bg-white rounded-lg border transition-all duration-200',
              'focus:outline-none focus:ring-2 focus:ring-clebc-primary focus:ring-offset-2',
              copiedIndices.has(index)
                ? 'border-green-400 bg-green-50 text-green-700 ring-1 ring-green-400'
                : 'border-clebc-secondary-light/50 hover:border-clebc-primary hover:bg-clebc-background'
            )}
            title={copiedIndices.has(index) ? '¡Copiado!' : 'Copiar código al portapapeles'}
            role="listitem"
            aria-label={`Código de respaldo ${index + 1}: ${formatCode(code)}`}
            aria-pressed={copiedIndices.has(index)}
          >
            {copiedIndices.has(index) ? (
              <div className="flex flex-col items-center gap-1">
                <Check className="w-5 h-5 text-green-600" aria-hidden="true" />
                <span className="text-xs font-medium text-green-700">Copiado</span>
              </div>
            ) : (
              <>
                <span className="block tracking-wider select-all" aria-hidden="true">
                  {formatCode(code)}
                </span>
                {copyable && (
                  <Copy className="absolute top-1.5 right-1.5 w-4 h-4 text-clebc-text-secondary opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none" aria-hidden="true" />
                )}
              </>
            )}
            <span className="sr-only">
              {copiedIndices.has(index) ? 'Copiado al portapapeles' : `Código: ${formatCode(code)}`}
            </span>
          </button>
        ))}
      </div>

      {showDownload && (
        <div className="pt-2">
          <button
            type="button"
            onClick={handleDownload}
            className={clsx(
              'btn btn-secondary w-full sm:w-auto flex items-center justify-center gap-2',
              downloaded && 'bg-green-100 text-green-700 border-green-300'
            )}
            aria-label={downloaded ? 'Descarga completada' : `Descargar ${codes.length} códigos de respaldo`}
          >
            <Download className="w-4 h-4" aria-hidden="true" />
            {downloaded ? (
              <>
                <Check className="w-4 h-4" aria-hidden="true" />
                Descargado
              </>
            ) : (
              `Descargar ${codes.length} códigos (.txt)`
            )}
          </button>
        </div>
      )}
    </div>
  )
}

interface BackupCodesCompactProps {
  codes: string[]
  onCopy?: (code: string, index: number) => void
  copiedIndices?: Set<number>
  maxVisible?: number
  className?: string
}

export function BackupCodesCompact({
  codes,
  onCopy,
  copiedIndices = new Set(),
  maxVisible = 10,
  className,
}: BackupCodesCompactProps) {
  const [expanded, setExpanded] = useState(false)
  const visibleCodes = expanded ? codes : codes.slice(0, maxVisible)
  const hasMore = codes.length > maxVisible

  const copyCode = useCallback(
    (index: number, code: string) => {
      navigator.clipboard.writeText(code)
      onCopy?.(code, index)
    },
    [onCopy]
  )

  const formatCode = (code: string) => code.match(/.{1,4}/g)?.join(' ') ?? code

  return (
    <div className={clsx('space-y-2', className)} role="region" aria-label="Códigos de respaldo">
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2" role="list">
        {visibleCodes.map((code, _idx) => {
          const realIndex = codes.indexOf(code)
          const isCopied = copiedIndices.has(realIndex)
          return (
            <button
              key={realIndex}
              type="button"
              onClick={() => copyCode(realIndex, code)}
              className={clsx(
                'p-2 text-center font-mono text-xs bg-white rounded border transition-colors',
                'focus:outline-none focus:ring-2 focus:ring-clebc-primary focus:ring-offset-1',
                isCopied
                  ? 'border-green-400 bg-green-50 text-green-700'
                  : 'border-clebc-secondary-light/50 hover:border-clebc-primary'
              )}
              title={isCopied ? '¡Copiado!' : 'Copiar código'}
              role="listitem"
              aria-label={`Código ${realIndex + 1}: ${formatCode(code)}`}
              aria-pressed={isCopied}
            >
              {isCopied ? (
                <Check className="w-4 h-4 mx-auto text-green-600" aria-hidden="true" />
              ) : (
                <span className="block tracking-wider select-all" aria-hidden="true">
                  {formatCode(code)}
                </span>
              )}
            </button>
          )
        })}
      </div>

      {hasMore && (
        <button
          type="button"
          onClick={() => setExpanded(!expanded)}
          className="text-sm text-clebc-primary hover:underline w-full sm:w-auto mx-auto sm:mx-0 flex items-center justify-center gap-1"
          aria-expanded={expanded}
          aria-controls="backup-codes-expanded"
        >
          {expanded ? (
            <>
              <span>Mostrar menos</span>
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" /></svg>
            </>
          ) : (
            <>
              <span>Ver {codes.length - maxVisible} más</span>
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" /></svg>
            </>
          )}
        </button>
      )}
    </div>
  )
}