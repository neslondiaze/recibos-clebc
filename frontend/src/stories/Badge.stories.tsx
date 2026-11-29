import type { Meta, StoryObj } from '@storybook/react';

const meta: Meta = {
  title: 'UI/Badge',
  tags: ['autodocs'],
  argTypes: {
    variant: {
      control: 'select',
      options: ['success', 'warning', 'error', 'info', 'clebc', 'default'],
      description: 'Badge color variant',
    },
    size: {
      control: 'select',
      options: ['sm', 'md', 'lg'],
      description: 'Badge size',
    },
    dot: {
      control: 'boolean',
      description: 'Show indicator dot',
    },
    removable: {
      control: 'boolean',
      description: 'Show remove button',
    },
  },
  parameters: {
    docs: {
      description: {
        component: 'Status badge component for labels, tags, and indicators.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

// Success badge
export const Success: Story = {
  args: {
    children: 'Activo',
    variant: 'success',
  },
};

// Warning badge
export const Warning: Story = {
  args: {
    children: 'Pendiente',
    variant: 'warning',
  },
};

// Error badge
export const Error: Story = {
  args: {
    children: 'Error',
    variant: 'error',
  },
};

// Info badge
export const Info: Story = {
  args: {
    children: 'Información',
    variant: 'info',
  },
};

// CLEBC brand badge
export const Clebc: Story = {
  args: {
    children: 'CLEBC',
    variant: 'clebc',
  },
};

// Default badge
export const Default: Story = {
  args: {
    children: 'Etiqueta',
    variant: 'default',
  },
};

// All variants
export const AllVariants: Story = {
  render: () => (
    <div className="flex flex-wrap gap-2">
      <span className="badge badge-success">Éxito</span>
      <span className="badge badge-warning">Advertencia</span>
      <span className="badge badge-error">Error</span>
      <span className="badge badge-info">Info</span>
      <span className="badge badge-clebc">CLEBC</span>
      <span className="badge bg-gray-100 text-gray-800">Neutral</span>
    </div>
  ),
};

// With dot indicator
export const WithDot: Story = {
  render: () => (
    <div className="flex flex-wrap gap-2">
      <span className="badge badge-success flex items-center gap-1.5">
        <span className="w-1.5 h-1.5 rounded-full bg-green-500" />
        En línea
      </span>
      <span className="badge badge-warning flex items-center gap-1.5">
        <span className="w-1.5 h-1.5 rounded-full bg-yellow-500" />
        Ocupado
      </span>
      <span className="badge badge-error flex items-center gap-1.5">
        <span className="w-1.5 h-1.5 rounded-full bg-red-500" />
        Desconectado
      </span>
    </div>
  ),
};

// Removable badges (tags)
export const Removable: Story = {
  render: () => (
    <div className="flex flex-wrap gap-2">
      <span className="badge badge-clebc flex items-center gap-1.5">
        TypeScript
        <button className="ml-1 p-0.5 hover:bg-white/30 rounded" aria-label="Eliminar TypeScript">×</button>
      </span>
      <span className="badge badge-success flex items-center gap-1.5">
        React
        <button className="ml-1 p-0.5 hover:bg-white/30 rounded" aria-label="Eliminar React">×</button>
      </span>
      <span className="badge badge-warning flex items-center gap-1.5">
        Node.js
        <button className="ml-1 p-0.5 hover:bg-white/30 rounded" aria-label="Eliminar Node.js">×</button>
      </span>
      <span className="badge badge-info flex items-center gap-1.5">
        PostgreSQL
        <button className="ml-1 p-0.5 hover:bg-white/30 rounded" aria-label="Eliminar PostgreSQL">×</button>
      </span>
    </div>
  ),
};

// Small size
export const Small: Story = {
  render: () => (
    <div className="flex items-center gap-2">
      <span className="badge badge-success text-xs px-2 py-0.5">Pequeño</span>
      <span className="badge badge-warning text-xs px-2 py-0.5">Pequeño</span>
      <span className="badge badge-error text-xs px-2 py-0.5">Pequeño</span>
    </div>
  ),
};

// Large size
export const Large: Story = {
  render: () => (
    <div className="flex items-center gap-2">
      <span className="badge badge-success text-sm px-3 py-1">Grande</span>
      <span className="badge badge-warning text-sm px-3 py-1">Grande</span>
      <span className="badge badge-error text-sm px-3 py-1">Grande</span>
    </div>
  ),
});

// Status examples
export const StatusExamples: Story = {
  render: () => (
    <div className="space-y-3">
      <div className="flex items-center gap-3">
        <span className="w-24 text-sm text-clebc-text-secondary">Usuario:</span>
        <span className="badge badge-success flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-green-500" />
          Activo
        </span>
      </div>
      <div className="flex items-center gap-3">
        <span className="w-24 text-sm text-clebc-text-secondary">Pago:</span>
        <span className="badge badge-warning flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-yellow-500" />
          Pendiente
        </span>
      </div>
      <div className="flex items-center gap-3">
        <span className="w-24 text-sm text-clebc-text-secondary">Sistema:</span>
        <span className="badge badge-error flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-red-500" />
          Caído
        </span>
      </div>
      <div className="flex items-center gap-3">
        <span className="w-24 text-sm text-clebc-text-secondary">Nuevo:</span>
        <span className="badge badge-info flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-blue-500" />
          Disponible
        </span>
      </div>
    </div>
  ),
};

// Role badges
export const RoleBadges: Story = {
  render: () => (
    <div className="flex flex-wrap gap-2">
      <span className="badge badge-clebc">Administrador</span>
      <span className="badge badge-info">Supervisor</span>
      <span className="badge badge-success">Empleado</span>
      <span className="badge badge-warning">Contratista</span>
      <span className="badge bg-gray-100 text-gray-700">Invitado</span>
    </div>
  ),
};

// Payment status badges
export const PaymentStatus: Story = {
  render: () => (
    <div className="space-y-2">
      <div className="flex items-center gap-3">
        <span className="w-32 text-sm text-clebc-text-secondary">Enero 2025:</span>
        <span className="badge badge-success">Pagado</span>
        <span className="text-xs text-clebc-text-secondary">05/02/2025</span>
      </div>
      <div className="flex items-center gap-3">
        <span className="w-32 text-sm text-clebc-text-secondary">Febrero 2025:</span>
        <span className="badge badge-warning">Pendiente</span>
        <span className="text-xs text-clebc-text-secondary">Por pagar 05/03</span>
      </div>
      <div className="flex items-center gap-3">
        <span className="w-32 text-sm text-clebc-text-secondary">Marzo 2025:</span>
        <span className="badge badge-error">Rechazado</span>
        <span className="text-xs text-clebc-text-secondary">Error banco</span>
      </div>
    </div>
  ),
};

// Playground
export const Playground: Story = {
  args: {
    children: 'Etiqueta',
    variant: 'success',
  },
};