import type { Meta, StoryObj } from '@storybook/react';
import React, { useState } from 'react';

const meta: Meta = {
  title: 'UI/Tabs',
  tags: ['autodocs'],
  parameters: {
    docs: {
      description: {
        component: 'Tabs component for organizing content into separate panes.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

const TabButton = ({ active, children, onClick, disabled, role, 'aria-selected': ariaSelected, 'aria-controls': ariaControls, id }: {
  active?: boolean;
  children: React.ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  role?: string;
  'aria-selected'?: boolean;
  'aria-controls'?: string;
  id?: string;
}) => (
  <button
    type="button"
    onClick={onClick}
    disabled={disabled}
    role={role}
    aria-selected={ariaSelected}
    aria-controls={ariaControls}
    id={id}
    className={`px-4 py-2.5 text-sm font-medium transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-clebc-primary focus:ring-offset-2 ${disabled ? 'opacity-50 cursor-not-allowed' : ''} ${active ? 'text-clebc-primary border-b-2 border-clebc-primary' : 'text-clebc-text-secondary hover:text-clebc-text hover:border-clebc-secondary-light'} border-b-2 border-transparent`}
  >
    {children}
  </button>
);

const TabPanel = ({ children, active, id, role, 'aria-labelledby': ariaLabelledby }: { children: React.ReactNode; active: boolean; id?: string; role?: string; 'aria-labelledby'?: string }) => (
  <div role={role || "tabpanel"} hidden={!active} className={active ? '' : 'hidden'} id={id} aria-labelledby={ariaLabelledby}>
    {children}
  </div>
);

const TabsComponent = ({ defaultActive = 0, tabs, children }: {
  defaultActive?: number;
  tabs: { label: string; disabled?: boolean }[];
  children: React.ReactNode;
}) => {
  const [activeIndex, setActiveIndex] = useState(defaultActive);
  return (
    <div className="border-b border-clebc-secondary-light/50">
      <nav className="flex gap-1" role="tablist" aria-label="Pestañas">
        {tabs.map((tab, index) => (
          <TabButton
            key={index}
            role="tab"
            aria-selected={activeIndex === index}
            aria-controls={`panel-${index}`}
            id={`tab-${index}`}
            active={activeIndex === index}
            disabled={tab.disabled}
            onClick={() => !tab.disabled && setActiveIndex(index)}
          >
            {tab.label}
          </TabButton>
        ))}
      </nav>
      <div className="py-4">
        {React.Children.toArray(children).map((child, index) => (
          <TabPanel key={index} active={activeIndex === index} id={`panel-${index}`} role="tabpanel" aria-labelledby={`tab-${index}`}>
            {child}
          </TabPanel>
        ))}
      </div>
    </div>
  );
};

// Basic tabs
export const Basic: Story = {
  render: () => (
    <TabsComponent
      tabs={[
        { label: 'Perfil' },
        { label: 'Recibos' },
        { label: 'Configuración' },
      ]}
    >
      <div className="space-y-4">
        <h3 className="font-semibold text-clebc-text">Mi Perfil</h3>
        <p className="text-clebc-text-secondary">Información personal y datos de contacto</p>
      </div>
      <div className="space-y-4">
        <h3 className="font-semibold text-clebc-text">Mis Recibos</h3>
        <p className="text-clebc-text-secondary">Historial de recibos de sueldo</p>
      </div>
      <div className="space-y-4">
        <h3 className="font-semibold text-clebc-text">Configuración</h3>
        <p className="text-clebc-text-secondary">Preferencias y seguridad</p>
      </div>
    </TabsComponent>
  ),
};

// Tabs with icons
export const WithIcons: Story = {
  render: () => (
    <TabsComponent
      tabs={[
        { label: '📋 Recibos' },
        { label: '👥 Empleados' },
        { label: '📊 Reportes' },
        { label: '⚙️ Admin' },
      ]}
    >
      <div><p className="text-clebc-text-secondary">Lista de recibos de sueldo</p></div>
      <div><p className="text-clebc-text-secondary">Gestión de empleados</p></div>
      <div><p className="text-clebc-text-secondary">Reportes y estadísticas</p></div>
      <div><p className="text-clebc-text-secondary">Panel de administración</p></div>
    </TabsComponent>
  ),
};

// Tabs with disabled
export const WithDisabled: Story = {
  render: () => (
    <TabsComponent
      tabs={[
        { label: 'Disponible' },
        { label: 'Pendiente' },
        { label: 'No disponible', disabled: true },
      ]}
    >
      <div><p className="text-clebc-text-secondary">Contenido disponible</p></div>
      <div><p className="text-clebc-text-secondary">Contenido pendiente</p></div>
      <div><p className="text-clebc-text-secondary">Contenido no disponible</p></div>
    </TabsComponent>
  ),
};

// Employee tabs example
export const EmployeeTabs: Story = {
  render: () => (
    <div className="card" style={{ width: '600px' }}>
      <div className="card-header border-b border-clebc-secondary-light/50 pb-0">
        <TabsComponent
          defaultActive={0}
          tabs={[
            { label: 'Datos personales' },
            { label: 'Contrato' },
            { label: 'Recibos' },
            { label: 'Documentos' },
          ]}
        >
          <div className="space-y-4 pt-4">
            <h4 className="font-medium text-clebc-text">Información personal</h4>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div><span className="text-clebc-text-secondary">Nombre:</span> <span className="ml-2 font-medium">Juan Pérez</span></div>
              <div><span className="text-clebc-text-secondary">Email:</span> <span className="ml-2 font-medium">juan@ejemplo.com</span></div>
              <div><span className="text-clebc-text-secondary">Teléfono:</span> <span className="ml-2 font-medium">+56 9 1234 5678</span></div>
              <div><span className="text-clebc-text-secondary">RUT:</span> <span className="ml-2 font-medium">12.345.678-9</span></div>
            </div>
          </div>
          <div className="space-y-4 pt-4">
            <h4 className="font-medium text-clebc-text">Detalles del contrato</h4>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div><span className="text-clebc-text-secondary">Cargo:</span> <span className="ml-2 font-medium">Desarrollador Senior</span></div>
              <div><span className="text-clebc-text-secondary">Depto:</span> <span className="ml-2 font-medium">Tecnología</span></div>
              <div><span className="text-clebc-text-secondary">Tipo:</span> <span className="ml-2 font-medium">Indefinido</span></div>
              <div><span className="text-clebc-text-secondary">Ingreso:</span> <span className="ml-2 font-medium">15/03/2020</span></div>
            </div>
          </div>
          <div className="space-y-4 pt-4">
            <h4 className="font-medium text-clebc-text">Historial de recibos</h4>
            <p className="text-clebc-text-secondary">Ver recibos en la sección de Recibos</p>
          </div>
          <div className="space-y-4 pt-4">
            <h4 className="font-medium text-clebc-text">Documentos adjuntos</h4>
            <p className="text-clebc-text-secondary">Contrato, anexos, certificados</p>
          </div>
        </TabsComponent>
      </div>
    </div>
  ),
};

// Receipt period tabs
export const ReceiptPeriodTabs: Story = {
  render: () => (
    <TabsComponent
      tabs={[
        { label: '2025' },
        { label: '2024' },
        { label: '2023' },
        { label: 'Antiguos' },
      ]}
    >
      <div className="space-y-3">
        <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50">
          <div className="flex justify-between items-center">
            <div>
              <p className="font-medium text-clebc-text">Enero 2025</p>
              <p className="text-sm text-clebc-text-secondary">Emitido: 05/02/2025</p>
            </div>
            <span className="badge badge-success">Pagado</span>
          </div>
        </div>
        <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50">
          <div className="flex justify-between items-center">
            <div>
              <p className="font-medium text-clebc-text">Febrero 2025</p>
              <p className="text-sm text-clebc-text-secondary">Emitido: 05/03/2025</p>
            </div>
            <span className="badge badge-warning">Pendiente</span>
          </div>
        </div>
      </div>
      <div className="space-y-3">
        <p className="text-clebc-text-secondary">Recibos de 2024</p>
      </div>
      <div className="space-y-3">
        <p className="text-clebc-text-secondary">Recibos de 2023</p>
      </div>
      <div className="space-y-3">
        <p className="text-clebc-text-secondary">Recibos anteriores a 2023</p>
      </div>
    </TabsComponent>
  ),
};

// Vertical tabs (using same component, different layout)
export const VerticalLayout: Story = {
  render: () => (
    <div className="flex gap-6">
      <nav className="flex flex-col gap-1 w-40" role="tablist" aria-label="Pestañas verticales">
        {['General', 'Seguridad', 'Notificaciones', 'Avanzado'].map((label, index) => (
          <button
            key={index}
            role="tab"
            className={`px-3 py-2 text-sm font-medium text-left rounded-lg transition-colors ${index === 0 ? 'bg-clebc-primary/10 text-clebc-primary' : 'text-clebc-text-secondary hover:bg-clebc-background hover:text-clebc-text'}`}
          >
            {label}
          </button>
        ))}
      </nav>
      <div className="flex-1">
        <div className="space-y-4">
          <h3 className="font-semibold text-clebc-text">Configuración General</h3>
          <p className="text-clebc-text-secondary">Opciones generales de la aplicación</p>
        </div>
      </div>
    </div>
  ),
};

// Playground
export const Playground: Story = {
  render: () => (
    <TabsComponent
      tabs={[
        { label: 'Pestaña 1' },
        { label: 'Pestaña 2' },
        { label: 'Pestaña 3' },
      ]}
    >
      <div><p>Contenido de la pestaña 1</p></div>
      <div><p>Contenido de la pestaña 2</p></div>
      <div><p>Contenido de la pestaña 3</p></div>
    </TabsComponent>
  ),
};