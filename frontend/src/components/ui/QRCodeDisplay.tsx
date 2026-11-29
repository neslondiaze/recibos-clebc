import { QrCode, Smartphone, Camera } from 'lucide-react'

interface QRCodeDisplayProps {
  /** Base64 encoded QR code image */
  qrCodeBase64: string
  /** Secret key for manual entry */
  secret: string
  /** Size of the QR code in pixels (default: 256) */
  size?: number
  /** Custom alt text for accessibility */
  altText?: string
  /** Whether to show the secret key for manual entry */
  showSecret?: boolean
  /** Label for the QR code section */
  label?: string
  /** Instruction text below the QR code */
  instruction?: string
}

export function QRCodeDisplay({
  qrCodeBase64,
  secret,
  size = 256,
  altText = 'Código QR para configuración de autenticación de dos factores',
  showSecret = true,
  label = 'Escanea el código QR',
  instruction = 'Escanea con Google Authenticator, Authy, Microsoft Authenticator u otra app autenticadora',
}: QRCodeDisplayProps) {
  return (
    <div className="text-center space-y-4" role="region" aria-label="Configuración de 2FA">
      <h3 className="font-medium text-clebc-text flex items-center justify-center gap-2">
        <QrCode className="w-5 h-5 text-clebc-primary" aria-hidden="true" />
        {label}
      </h3>

      <div className="inline-block p-4 bg-white rounded-lg border border-clebc-secondary-light/50 shadow-sm">
        <img
          src={`data:image/png;base64,${qrCodeBase64}`}
          alt={altText}
          width={size}
          height={size}
          className="block"
          style={{ width: size, height: size }}
          aria-describedby="qr-instruction"
        />
      </div>

      <p id="qr-instruction" className="text-sm text-clebc-text-secondary text-balance max-w-xs mx-auto">
        {instruction}
      </p>

      {showSecret && (
        <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50" role="region" aria-label="Clave secreta para entrada manual">
          <h4 className="font-medium text-clebc-text mb-2 flex items-center justify-center gap-2">
            <Smartphone className="w-4 h-4 text-clebc-primary" aria-hidden="true" />
            Clave secreta (entrada manual)
          </h4>
          <p className="text-xs text-clebc-text-secondary text-center mb-3">
            Si no puedes escanear el código, ingresa esta clave en tu app autenticadora
          </p>
          <div className="font-mono text-lg tracking-wider text-center bg-white px-4 py-3 rounded border border-clebc-secondary-light/50 select-all break-all" role="text" aria-label={`Clave secreta: ${secret}`}>
            {secret}
          </div>
          <p className="mt-2 text-xs text-clebc-text-secondary text-center">
            <kbd className="px-1.5 py-0.5 bg-white border border-clebc-secondary-light/50 rounded text-clebc-text-secondary font-mono">Ctrl/Cmd + A</kbd>{' '}para seleccionar todo
          </p>
        </div>
      )}
    </div>
  )
}

export function QRCodeDisplayCompact({
  qrCodeBase64,
  secret,
  size = 200,
  altText = 'Código QR para 2FA',
  onSecretCopy,
}: {
  qrCodeBase64: string
  secret: string
  size?: number
  altText?: string
  onSecretCopy?: () => void
}) {
  return (
    <div className="text-center space-y-3">
      <div className="inline-block p-3 bg-white rounded-lg border border-clebc-secondary-light/50">
        <img
          src={`data:image/png;base64,${qrCodeBase64}`}
          alt={altText}
          width={size}
          height={size}
          className="block"
          style={{ width: size, height: size }}
        />
      </div>

      {secret && (
        <div className="text-sm">
          <p className="font-mono text-base tracking-wider text-center bg-clebc-background px-3 py-2 rounded border border-clebc-secondary-light/50 select-all break-all" role="text" aria-label={`Clave secreta: ${secret}`}>
            {secret}
          </p>
          {onSecretCopy && (
            <button
              type="button"
              onClick={onSecretCopy}
              className="mt-2 text-xs text-clebc-primary hover:underline flex items-center justify-center gap-1 mx-auto"
              aria-label="Copiar clave secreta"
            >
              <Camera className="w-3 h-3" aria-hidden="true" />
              Copiar clave
            </button>
          )}
        </div>
      )}
    </div>
  )
}