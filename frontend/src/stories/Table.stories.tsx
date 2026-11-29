import type { Meta, StoryObj } from '@storybook/react';

const meta: Meta = {
  title: 'UI/Table',
  tags: ['autodocs'],
  parameters: {
    docs: {
      description: {
        component: 'Data table component with sorting, pagination, and responsive design.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

// Basic table
export const Basic: Story = {
  render: () => (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Email</th>
            <th>Rol</th>
            <th>Estado</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Juan Pérez</td>
            <td>juan@ejemplo.com</td>
            <td>Administrador</td>
            <td><span className="badge badge-success">Activo</span></td>
          </tr>
          <tr>
            <td>María González</td>
            <td>maria@ejemplo.com</td>
            <td>Empleado</td>
            <td><span className="badge badge-success">Activo</span></td>
          </tr>
          <tr>
            <td>Carlos López</td>
            <td>carlos@ejemplo.com</td>
            <td>Empleado</td>
            <td><span className="badge badge-warning">Pendiente</span></td>
          </tr>
          <tr>
            <td>Ana Martínez</td>
            <td>ana@ejemplo.com</td>
            <td>Supervisor</td>
            <td><span className="badge badge-error">Inactivo</span></td>
          </tr>
        </tbody>
      </table>
    </div>
  ),
};

// Table with actions
export const WithActions: Story = {
  render: () => (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th>Empleado</th>
            <th>Cargo</th>
            <th>Departamento</th>
            <th>Sueldo base</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td className="font-medium">Juan Pérez</td>
            <td>Desarrollador Senior</td>
            <td>Tecnología</td>
            <td>$800,000</td>
            <td>
              <div className="flex items-center gap-2">
                <button className="btn btn-ghost btn-sm" aria-label="Ver">👁</button>
                <button className="btn btn-ghost btn-sm" aria-label="Editar">✏️</button>
                <button className="btn btn-ghost btn-sm text-clebc-error" aria-label="Eliminar">🗑</button>
              </div>
            </td>
          </tr>
          <tr>
            <td className="font-medium">María González</td>
            <td>Diseñadora UX</td>
            <td>Diseño</td>
            <td>$750,000</td>
            <td>
              <div className="flex items-center gap-2">
                <button className="btn btn-ghost btn-sm" aria-label="Ver">👁</button>
                <button className="btn btn-ghost btn-sm" aria-label="Editar">✏️</button>
                <button className="btn btn-ghost btn-sm text-clebc-error" aria-label="Eliminar">🗑</button>
              </div>
            </td>
          </tr>
          <tr>
            <td className="font-medium">Carlos López</td>
            <td>Analista QA</td>
            <td>Tecnología</td>
            <td>$650,000</td>
            <td>
              <div className="flex items-center gap-2">
                <button className="btn btn-ghost btn-sm" aria-label="Ver">👁</button>
                <button className="btn btn-ghost btn-sm" aria-label="Editar">✏️</button>
                <button className="btn btn-ghost btn-sm text-clebc-error" aria-label="Eliminar">🗑</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  ),
};

// Receipt table
export const ReceiptTable: Story = {
  render: () => (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th>Período</th>
            <th>Fecha emisión</th>
            <th>Días trabajados</th>
            <th>Sueldo bruto</th>
            <th>Descuentos</th>
            <th>Neto a pagar</th>
            <th>Estado</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td className="font-medium">Enero 2025</td>
            <td>05/02/2025</td>
            <td className="text-center">22</td>
            <td className="text-right">$450,000</td>
            <td className="text-right text-clebc-error">-$67,500</td>
            <td className="text-right font-bold text-clebc-primary">$382,500</td>
            <td><span className="badge badge-success">Pagado</span></td>
            <td>
              <button className="btn btn-ghost btn-sm" aria-label="Descargar PDF">⬇️</button>
            </td>
          </tr>
          <tr>
            <td className="font-medium">Diciembre 2024</td>
            <td>05/01/2025</td>
            <td className="text-center">20</td>
            <td className="text-right">$450,000</td>
            <td className="text-right text-clebc-error">-$67,500</td>
            <td className="text-right font-bold text-clebc-primary">$382,500</td>
            <td><span className="badge badge-success">Pagado</span></td>
            <td>
              <button className="btn btn-ghost btn-sm" aria-label="Descargar PDF">⬇️</button>
            </td>
          </tr>
          <tr>
            <td className="font-medium">Noviembre 2024</td>
            <td>05/12/2024</td>
            <td className="text-center">22</td>
            <td className="text-right">$450,000</td>
            <td className="text-right text-clebc-error">-$67,500</td>
            <td className="text-right font-bold text-clebc-primary">$382,500</td>
            <td><span className="badge badge-success">Pagado</span></td>
            <td>
              <button className="btn btn-ghost btn-sm" aria-label="Descargar PDF">⬇️</button>
            </td>
          </tr>
          <tr>
            <td className="font-medium">Octubre 2024</td>
            <td>05/11/2024</td>
            <td className="text-center">22</td>
            <td className="text-right">$450,000</td>
            <td className="text-right text-clebc-error">-$67,500</td>
            <td className="text-right font-bold text-clebc-primary">$382,500</td>
            <td><span className="badge badge-warning">Pendiente</span></td>
            <td>
              <button className="btn btn-ghost btn-sm" aria-label="Descargar PDF">⬇️</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  ),
};

// Empty state
export const EmptyState: Story = {
  render: () => (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Email</th>
            <th>Rol</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td colSpan={3} className="text-center py-12">
              <div className="flex flex-col items-center gap-3 text-clebc-text-secondary">
                <svg className="w-12 h-12 text-clebc-text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <p className="text-lg">No hay datos disponibles</p>
                <p className="text-sm">Intenta ajustar los filtros de búsqueda</p>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  ),
};

// Loading state
export const LoadingState: Story = {
  render: () => (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Email</th>
            <th>Rol</th>
            <th>Estado</th>
          </tr>
        </thead>
        <tbody>
          {[1, 2, 3, 4].map((i) => (
            <tr key={i}>
              <td><div className="h-4 bg-clebc-secondary-light/50 rounded w-3/4 animate-pulse" /></td>
              <td><div className="h-4 bg-clebc-secondary-light/50 rounded w-1/2 animate-pulse" /></td>
              <td><div className="h-4 bg-clebc-secondary-light/50 rounded w-1/3 animate-pulse" /></td>
              <td><div className="h-4 bg-clebc-secondary-light/50 rounded w-1/4 animate-pulse" /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ),
};

// Responsive table
export const Responsive: Story = {
  render: () => (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Nombre</th>
            <th>Email</th>
            <th>Teléfono</th>
            <th>Dirección</th>
            <th>Ciudad</th>
            <th>País</th>
            <th>Código Postal</th>
            <th>Fecha Registro</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>001</td>
            <td>Juan Pérez García</td>
            <td>juan.perez@ejemplo.com</td>
            <td>+56 9 1234 5678</td>
            <td>Av. Principal 123</td>
            <td>Santiago</td>
            <td>Chile</td>
            <td>7500000</td>
            <td>15/01/2024</td>
          </tr>
          <tr>
            <td>002</td>
            <td>María González López</td>
            <td>maria.gonzalez@ejemplo.com</td>
            <td>+56 9 8765 4321</td>
            <td>Calle Secundaria 456</td>
            <td>Valparaíso</td>
            <td>Chile</td>
            <td>2340000</td>
            <td>20/01/2024</td>
          </tr>
        </tbody>
      </table>
    </div>
  ),
};

// With selection
export const WithSelection: Story = {
  render: () => (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th className="w-12">
              <input type="checkbox" className="w-4 h-4 text-clebc-primary rounded border-clebc-secondary-light" />
            </th>
            <th>Nombre</th>
            <th>Email</th>
            <th>Rol</th>
            <th>Estado</th>
          </tr>
        </thead>
        <tbody>
          <tr className="bg-clebc-primary/5">
            <td><input type="checkbox" className="w-4 h-4 text-clebc-primary rounded border-clebc-secondary-light" checked /></td>
            <td className="font-medium">Juan Pérez</td>
            <td>juan@ejemplo.com</td>
            <td>Administrador</td>
            <td><span className="badge badge-success">Activo</span></td>
          </tr>
          <tr>
            <td><input type="checkbox" className="w-4 h-4 text-clebc-primary rounded border-clebc-secondary-light" /></td>
            <td className="font-medium">María González</td>
            <td>maria@ejemplo.com</td>
            <td>Empleado</td>
            <td><span className="badge badge-success">Activo</span></td>
          </tr>
          <tr>
            <td><input type="checkbox" className="w-4 h-4 text-clebc-primary rounded border-clebc-secondary-light" /></td>
            <td className="font-medium">Carlos López</td>
            <td>carlos@ejemplo.com</td>
            <td>Empleado</td>
            <td><span className="badge badge-warning">Pendiente</span></td>
          </tr>
        </tbody>
      </table>
      <div className="p-4 border-t border-clebc-secondary-light/50 bg-clebc-background/50 flex items-center justify-between">
        <span className="text-sm text-clebc-text-secondary">2 seleccionados</span>
        <div className="flex gap-2">
          <button className="btn btn-secondary btn-sm">Exportar</button>
          <button className="btn btn-danger btn-sm">Eliminar</button>
        </div>
      </div>
    </div>
  ),
};

// Playground
export const Playground: Story = {
  render: () => (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th>Columna 1</th>
            <th>Columna 2</th>
            <th>Columna 3</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Dato 1</td>
            <td>Dato 2</td>
            <td>Dato 3</td>
            <td>
              <button className="btn btn-ghost btn-sm">Acción</button>
            </td>
          </tr>
          <tr>
            <td>Dato 4</td>
            <td>Dato 5</td>
            <td>Dato 6</td>
            <td>
              <button className="btn btn-ghost btn-sm">Acción</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  ),
};