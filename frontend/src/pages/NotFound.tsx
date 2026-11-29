import { Link } from 'react-router-dom'
import { Home, Search, AlertTriangle } from 'lucide-react'

export default function NotFound() {
  return (
    <div className="page-container flex items-center justify-center p-4">
      <div className="text-center max-w-md">
        <div className="w-24 h-24 mx-auto mb-6 rounded-full bg-clebc-error/10 flex items-center justify-center">
          <AlertTriangle className="w-12 h-12 text-clebc-error" />
        </div>
        <h1 className="text-4xl font-bold text-clebc-text mb-2">404</h1>
        <h2 className="text-xl text-clebc-text-secondary mb-4">Página no encontrada</h2>
        <p className="text-clebc-text-secondary mb-8">
          Lo sentimos, la página que buscas no existe o ha sido movida.
        </p>
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <Link to="/dashboard" className="btn btn-primary">
            <Home className="w-4 h-4" />
            Ir al Dashboard
          </Link>
          <Link to="/login" className="btn btn-outline">
            <Search className="w-4 h-4" />
            Iniciar sesión
          </Link>
        </div>
      </div>
    </div>
  )
}