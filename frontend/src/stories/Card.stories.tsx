import type { Meta, StoryObj } from '@storybook/react';

const meta: Meta = {
  title: 'UI/Card',
  tags: ['autodocs'],
  argTypes: {
    variant: {
      control: 'select',
      options: ['default', 'bordered', 'elevated'],
      description: 'Card visual variant',
    },
    padding: {
      control: 'select',
      options: ['none', 'sm', 'md', 'lg'],
      description: 'Card padding',
    },
    hoverable: {
      control: 'boolean',
      description: 'Enable hover effect',
    },
  },
  parameters: {
    docs: {
      description: {
        component: 'Flexible card component with header, body, and footer sections.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

// Basic card
export const Basic: Story = {
  render: () => (
    <div className="card" style={{ width: '350px' }}>
      <div className="card-body">
        <h3 className="text-lg font-semibold text-clebc-text mb-2">Título de la tarjeta</h3>
        <p className="text-clebc-text-secondary">Esta es una tarjeta básica con contenido de ejemplo.</p>
      </div>
    </div>
  ),
};

// Card with header
export const WithHeader: Story = {
  render: () => (
    <div className="card" style={{ width: '350px' }}>
      <div className="card-header">
        <h3 className="font-semibold text-clebc-text">Encabezado</h3>
      </div>
      <div className="card-body">
        <p className="text-clebc-text-secondary">Contenido de la tarjeta con encabezado separado.</p>
      </div>
    </div>
  ),
};

// Card with footer
export const WithFooter: Story = {
  render: () => (
    <div className="card" style={{ width: '350px' }}>
      <div className="card-body">
        <h3 className="text-lg font-semibold text-clebc-text mb-2">Tarjeta con pie</h3>
        <p className="text-clebc-text-secondary">Esta tarjeta tiene un pie de página con acciones.</p>
      </div>
      <div className="card-footer">
        <button className="btn btn-secondary btn-sm">Cancelar</button>
        <button className="btn btn-primary btn-sm">Guardar</button>
      </div>
    </div>
  ),
};

// Complete card
export const Complete: Story = {
  render: () => (
    <div className="card" style={{ width: '350px' }}>
      <div className="card-header">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-clebc-text">Recibo de sueldo</h3>
          <span className="badge badge-success">Pagado</span>
        </div>
      </div>
      <div className="card-body space-y-3">
        <div className="flex justify-between">
          <span className="text-clebc-text-secondary">Período</span>
          <span className="font-medium text-clebc-text">Enero 2025</span>
        </div>
        <div className="flex justify-between">
          <span className="text-clebc-text-secondary">Neto a pagar</span>
          <span className="font-bold text-clebc-primary text-lg">$450,000</span>
        </div>
      </div>
      <div className="card-footer">
        <button className="btn btn-outline btn-sm">Ver detalle</button>
        <button className="btn btn-primary btn-sm">Descargar PDF</button>
      </div>
    </div>
  ),
};

// Card grid
export const CardGrid: Story = {
  render: () => (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      {[1, 2, 3, 4, 5, 6].map((i) => (
        <div key={i} className="card">
          <div className="card-body">
            <h4 className="font-semibold text-clebc-text mb-1">Tarjeta {i}</h4>
            <p className="text-sm text-clebc-text-secondary">Descripción breve de la tarjeta número {i}</p>
          </div>
          <div className="card-footer">
            <button className="btn btn-ghost btn-sm">Acción</button>
          </div>
        </div>
      ))}
    </div>
  ),
};

// Employee card example
export const EmployeeCard: Story = {
  render: () => (
    <div className="card" style={{ width: '350px' }}>
      <div className="card-body">
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-full bg-clebc-primary/10 flex items-center justify-center">
            <svg className="w-8 h-8 text-clebc-primary" fill="currentColor" viewBox="0 0 24 24">
              <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
            </svg>
          </div>
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-clebc-text truncate">María González</h3>
            <p className="text-sm text-clebc-text-secondary">Desarrolladora Senior</p>
            <p className="text-xs text-clebc-text-secondary">Ing. Informática • 5 años</p>
          </div>
          <span className="badge badge-clebc">Activo</span>
        </div>
      </div>
      <div className="card-footer">
        <button className="btn btn-ghost btn-sm">Ver perfil</button>
        <button className="btn btn-primary btn-sm">Editar</button>
      </div>
    </div>
  ),
};

// Receipt card example
export const ReceiptCard: Story = {
  render: () => (
    <div className="card" style={{ width: '350px' }}>
      <div className="card-header">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-semibold text-clebc-text">Recibo de sueldo</h3>
            <p className="text-sm text-clebc-text-secondary">Enero 2025</p>
          </div>
          <span className="badge badge-success">Disponible</span>
        </div>
      </div>
      <div className="card-body space-y-3">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-xs text-clebc-text-secondary uppercase tracking-wider">Básico</p>
            <p className="font-semibold text-clebc-text">$300,000</p>
          </div>
          <div>
            <p className="text-xs text-clebc-text-secondary uppercase tracking-wider">Bonos</p>
            <p className="font-semibold text-clebc-text">$120,000</p>
          </div>
          <div>
            <p className="text-xs text-clebc-text-secondary uppercase tracking-wider">Descuentos</p>
            <p className="font-semibold text-clebc-error">-$45,000</p>
          </div>
          <div>
            <p className="text-xs text-clebc-text-secondary uppercase tracking-wider">Neto</p>
            <p className="font-bold text-clebc-primary text-lg">$375,000</p>
          </div>
        </div>
      </div>
      <div className="card-footer">
        <button className="btn btn-outline btn-sm flex-1 sm:flex-initial">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
          </svg>
          Descargar
        </button>
        <button className="btn btn-primary btn-sm flex-1 sm:flex-initial">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
          </svg>
          Ver online
        </button>
      </div>
    </div>
  ),
};

// Interactive states
export const InteractiveStates: Story = {
  render: () => (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <div className="card">
        <div className="card-body text-center py-8">
          <svg className="w-12 h-12 text-clebc-primary mx-auto mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <h4 className="font-semibold text-clebc-text">Default</h4>
          <p className="text-sm text-clebc-text-secondary mt-1">Estado normal</p>
        </div>
      </div>
      <div className="card hover:shadow-card-hover transition-shadow duration-200 cursor-pointer">
        <div className="card-body text-center py-8">
          <svg className="w-12 h-12 text-clebc-primary mx-auto mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5M7.188 2.239l.777 2.897M5.136 7.965l-2.898-.777M13.95 4.05l-2.122 2.122m-5.657 5.656l-2.12 2.122" />
          </svg>
          <h4 className="font-semibold text-clebc-text">Hoverable</h4>
          <p className="text-sm text-clebc-text-secondary mt-1">Elevación al pasar ratón</p>
        </div>
      </div>
      <div className="card ring-2 ring-clebc-primary">
        <div className="card-body text-center py-8">
          <svg className="w-12 h-12 text-clebc-primary mx-auto mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
          </svg>
          <h4 className="font-semibold text-clebc-text">Selected</h4>
          <p className="text-sm text-clebc-text-secondary mt-1">Con borde de enfoque</p>
        </div>
      </div>
    </div>
  ),
};

// Playground
export const Playground: Story = {
  render: () => (
    <div className="card" style={{ width: '350px' }}>
      <div className="card-header">
        <h3 className="font-semibold text-clebc-text">Título</h3>
      </div>
      <div className="card-body">
        <p className="text-clebc-text-secondary">Contenido de la tarjeta editable en el playground.</p>
      </div>
      <div className="card-footer">
        <button className="btn btn-secondary btn-sm">Cancelar</button>
        <button className="btn btn-primary btn-sm">Aceptar</button>
      </div>
    </div>
  ),
};