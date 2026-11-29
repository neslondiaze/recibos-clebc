import { useEffect, useState } from 'react'
import { configuracionApi, resolveApiAssetUrl, type ConfiguracionPublica } from '../services/api'

const DEFAULT_LOGO = '/logo.png'

/**
 * Carga la configuración pública del sistema (logo, institución y nombre).
 * Si el endpoint no está disponible o falla, se usan los valores por defecto
 * sin romper la UI.
 */
export function useConfiguracionPublica() {
  const [config, setConfig] = useState<ConfiguracionPublica | null>(null)
  const [failedUrl, setFailedUrl] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    configuracionApi
      .publica()
      .then((res) => {
        if (!cancelled) setConfig(res.data)
      })
      .catch(() => {
        // Endpoint aún no disponible: se mantiene el logo por defecto.
      })

    return () => {
      cancelled = true
    }
  }, [])

  const candidate = config?.logo_url ? resolveApiAssetUrl(config.logo_url) : DEFAULT_LOGO
  const logoUrl = failedUrl === candidate ? DEFAULT_LOGO : candidate

  return {
    config,
    logoUrl,
    onLogoError: () => setFailedUrl(candidate),
  }
}
