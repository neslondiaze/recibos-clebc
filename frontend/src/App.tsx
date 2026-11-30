import { Routes, Route, Outlet } from 'react-router-dom'
import Layout from './components/Layout'
import Login from './pages/Login'
import Register from './pages/Register'
import TwoFASetup from './pages/TwoFASetup'
import TwoFAVerify from './pages/TwoFAVerify'
import TwoFADisable from './pages/TwoFADisable'
import Dashboard from './pages/Dashboard'
import Empleados from './pages/Empleados'
import EmpleadoForm from './pages/EmpleadoForm'
import EmpleadoRecibos from './pages/EmpleadoRecibos'
import Periodos from './pages/Periodos'
import Cargas from './pages/Cargas'
import Recibos from './pages/Recibos'
import Portal from './pages/Portal'
import Admin from './pages/Admin'
import Profile from './pages/Profile'
import TestComponents from './pages/TestComponents'
import NotFound from './pages/NotFound'
import ProtectedRoute, { PublicRoute } from './components/ProtectedRoute'

function App() {
  return (
    <Routes>
      {/* Rutas públicas */}
      <Route
        path="/login"
        element={
          <PublicRoute>
            <Login />
          </PublicRoute>
        }
      />
      <Route
        path="/register"
        element={
          <PublicRoute>
            <Register />
          </PublicRoute>
        }
      />
      <Route
        path="/2fa/setup"
        element={
          <ProtectedRoute>
            <TwoFASetup />
          </ProtectedRoute>
        }
      />
      <Route
        path="/2fa/verify"
        element={
          <PublicRoute>
            <TwoFAVerify />
          </PublicRoute>
        }
      />
      <Route
        path="/2fa/disable"
        element={
          <ProtectedRoute>
            <TwoFADisable />
          </ProtectedRoute>
        }
      />

      {/* Rutas protegidas con layout */}
      <Route
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/profile" element={<Profile />} />
        
        {/* RRHH y Admin */}
        <Route
          element={
            <ProtectedRoute allowedRoles={['admin', 'rrhh']}>
              <Outlet />
            </ProtectedRoute>
          }
        >
          <Route path="/empleados" element={<Empleados />} />
          <Route path="/empleados/nuevo" element={<EmpleadoForm />} />
          <Route path="/empleados/:id/editar" element={<EmpleadoForm />} />
          <Route path="/empleados/:id/recibos" element={<EmpleadoRecibos />} />
          <Route path="/periodos" element={<Periodos />} />
          <Route path="/cargas" element={<Cargas />} />
          <Route path="/recibos" element={<Recibos />} />
        </Route>

        {/* Solo Admin */}
        <Route
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <Outlet />
            </ProtectedRoute>
          }
        >
          <Route path="/admin" element={<Admin />} />
          <Route path="/test-components" element={<TestComponents />} />
        </Route>

        {/* Empleado (portal) */}
        <Route
          element={
            <ProtectedRoute allowedRoles={['empleado']}>
              <Outlet />
            </ProtectedRoute>
          }
        >
          <Route path="/portal" element={<Portal />} />
        </Route>
      </Route>

      {/* 404 */}
      <Route path="*" element={<NotFound />} />
    </Routes>
  )
}

export default App