/**
 * Utilidades de formateo para la aplicación
 */

/**
 * Formatea una fecha en formato ISO (YYYY-MM-DD) a formato local (DD/MM/YYYY)
 */
export function formatFecha(fecha: string | Date): string {
  if (!fecha) return '—'
  
  const date = typeof fecha === 'string' ? new Date(fecha) : fecha
  
  if (isNaN(date.getTime())) return '—'
  
  return date.toLocaleDateString('es-VE', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric'
  })
}

/**
 * Formatea un número como moneda en Bolívares (Bs.)
 */
export function formatCurrency(valor: number | string | null | undefined): string {
  if (valor === null || valor === undefined || valor === '') return 'Bs. 0,00'
  
  const num = typeof valor === 'string' ? parseFloat(valor) : valor
  
  if (isNaN(num)) return 'Bs. 0,00'
  
  return new Intl.NumberFormat('es-VE', {
    style: 'currency',
    currency: 'VES',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(num).replace('VES', 'Bs.')
}

/**
 * Formatea un número con separadores de miles
 */
export function formatNumber(valor: number | string | null | undefined): string {
  if (valor === null || valor === undefined || valor === '') return '0'
  
  const num = typeof valor === 'string' ? parseFloat(valor) : valor
  
  if (isNaN(num)) return '0'
  
  return new Intl.NumberFormat('es-VE').format(num)
}

/**
 * Formatea un porcentaje
 */
export function formatPercent(valor: number | string | null | undefined, decimales: number = 2): string {
  if (valor === null || valor === undefined || valor === '') return '0%'
  
  const num = typeof valor === 'string' ? parseFloat(valor) : valor
  
  if (isNaN(num)) return '0%'
  
  return `${num.toFixed(decimales)}%`
}

/**
 * Capitaliza la primera letra de un string
 */
export function capitalize(str: string): string {
  if (!str) return ''
  return str.charAt(0).toUpperCase() + str.slice(1).toLowerCase()
}

/**
 * Trunca un texto a una longitud máxima
 */
export function truncate(text: string, maxLength: number): string {
  if (!text || text.length <= maxLength) return text
  return text.slice(0, maxLength) + '...'
}