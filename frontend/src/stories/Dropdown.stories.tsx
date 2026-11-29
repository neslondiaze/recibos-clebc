import type { Meta, StoryObj } from '@storybook/react';
import { useState, useRef, useEffect } from 'react';
import { MoreVertical, User, Settings, LogOut, Edit, Trash2, Download, Share2, Bell, Shield, HelpCircle } from 'lucide-react';

const meta: Meta = {
  title: 'UI/Dropdown',
  tags: ['autodocs'],
  parameters: {
    docs: {
      description: {
        component: 'Dropdown menu component for actions and navigation.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

const DropdownMenu = ({ trigger, items, align = 'right' }: {
  trigger: React.ReactNode;
  items: { label: string; icon?: React.ReactNode; onClick?: () => void; danger?: boolean; disabled?: boolean; divider?: boolean }[];
  align?: 'left' | 'right';
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node) &&
          triggerRef.current && !triggerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleItemClick = (onClick?: () => void) => {
    onClick?.();
    setIsOpen(false);
  };

  return (
    <div className="relative inline-block" ref={dropdownRef}>
      <button
        ref={triggerRef}
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="btn btn-ghost btn-sm"
        aria-haspopup="true"
        aria-expanded={isOpen}
        aria-label="Abrir menú"
      >
        {trigger}
      </button>

      {isOpen && (
        <div
          className={`dropdown ${align === 'right' ? 'right-0' : 'left-0'}`}
          role="menu"
          aria-orientation="vertical"
        >
          {items.map((item, index) => (
            item.divider ? (
              <hr key={index} className="border-t border-clebc-secondary-light/50 my-1" role="separator" />
            ) : (
              <button
                key={index}
                type="button"
                onClick={() => handleItemClick(item.onClick)}
                disabled={item.disabled}
                className={`dropdown-item ${item.danger ? 'text-clebc-error' : ''} ${item.disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
                role="menuitem"
                aria-disabled={item.disabled}
              >
                {item.icon && <span className="w-4 h-4 flex-shrink-0">{item.icon}</span>}
                <span className="flex-1 text-left">{item.label}</span>
              </button>
            )
          ))}
        </div>
      )}
    </div>
  );
};

// Basic dropdown
export const Basic: Story = {
  render: () => (
    <DropdownMenu
      trigger={<MoreVertical className="w-5 h-5" />}
      items={[
        { label: 'Ver detalles', icon: <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" /></svg>, onClick: () => alert('Ver') },
        { label: 'Editar', icon: <Edit className="w-4 h-4" />, onClick: () => alert('Editar') },
        { label: 'Descargar', icon: <Download className="w-4 h-4" />, onClick: () => alert('Descargar') },
        { divider: true },
        { label: 'Eliminar', icon: <Trash2 className="w-4 h-4" />, danger: true, onClick: () => alert('Eliminar') },
      ]}
    />
  ),
};

// User menu dropdown
export const UserMenu: Story = {
  render: () => (
    <DropdownMenu
      trigger={
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-full bg-clebc-primary/10 flex items-center justify-center">
            <User className="w-5 h-5 text-clebc-primary" />
          </div>
          <span className="hidden sm:block text-sm font-medium text-clebc-text">Juan Pérez</span>
          <svg className="w-4 h-4 text-clebc-text-secondary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      }
      align="right"
      items={[
        { label: 'Mi perfil', icon: <User className="w-4 h-4" />, onClick: () => alert('Perfil') },
        { label: 'Configuración', icon: <Settings className="w-4 h-4" />, onClick: () => alert('Configuración') },
        { label: 'Seguridad', icon: <Shield className="w-4 h-4" />, onClick: () => alert('Seguridad') },
        { divider: true },
        { label: 'Ayuda', icon: <HelpCircle className="w-4 h-4" />, onClick: () => alert('Ayuda') },
        { divider: true },
        { label: 'Cerrar sesión', icon: <LogOut className="w-4 h-4" />, danger: true, onClick: () => alert('Logout') },
      ]}
    />
  ),
};

// Action dropdown (for table rows)
export const ActionMenu: Story = {
  render: () => (
    <div className="flex items-center gap-2">
      <span className="text-clebc-text-secondary">Registro #1234</span>
      <DropdownMenu
        trigger={<MoreVertical className="w-5 h-5 text-clebc-text-secondary hover:text-clebc-text" />}
        items={[
          { label: 'Ver', icon: <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" /></svg>, onClick: () => alert('Ver') },
          { label: 'Editar', icon: <Edit className="w-4 h-4" />, onClick: () => alert('Editar') },
          { label: 'Duplicar', icon: <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" /></svg>, onClick: () => alert('Duplicar') },
          { divider: true },
          { label: 'Descargar PDF', icon: <Download className="w-4 h-4" />, onClick: () => alert('PDF') },
          { label: 'Compartir', icon: <Share2 className="w-4 h-4" />, onClick: () => alert('Compartir') },
          { divider: true },
          { label: 'Eliminar', icon: <Trash2 className="w-4 h-4" />, danger: true, onClick: () => alert('Eliminar') },
        ]}
      />
    </div>
  ),
};

// Notification dropdown
export const NotificationMenu: Story = {
  render: () => (
    <DropdownMenu
      trigger={
        <button className="btn btn-ghost btn-sm relative" aria-label="Notificaciones">
          <Bell className="w-5 h-5" />
          <span className="absolute -top-1 -right-1 w-4 h-4 bg-clebc-error text-white text-xs rounded-full flex items-center justify-center">3</span>
        </button>
      }
      align="right"
      items={[
        { label: 'Nuevo recibo disponible', icon: <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>, onClick: () => alert('Recibo') },
        { label: 'Recordatorio: vencimiento', icon: <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>, onClick: () => alert('Recordatorio') },
        { label: 'Sistema actualizado', icon: <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>, onClick: () => alert('Sistema') },
        { divider: true },
        { label: 'Ver todas', icon: <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" /></svg>, onClick: () => alert('Todas') },
      ]}
    />
  ),
};

// Dropdown with disabled items
export const WithDisabled: Story = {
  render: () => (
    <DropdownMenu
      trigger={<MoreVertical className="w-5 h-5" />}
      items={[
        { label: 'Disponible', onClick: () => alert('OK') },
        { label: 'También disponible', onClick: () => alert('OK') },
        { label: 'Deshabilitado', disabled: true },
        { divider: true },
        { label: 'Peligroso', danger: true, onClick: () => alert('Danger') },
      ]}
    />
  ),
});

// Left aligned
export const LeftAligned: Story = {
  render: () => (
    <DropdownMenu
      align="left"
      trigger={<MoreVertical className="w-5 h-5" />}
      items={[
        { label: 'Opción 1', onClick: () => alert('1') },
        { label: 'Opción 2', onClick: () => alert('2') },
        { label: 'Opción 3', onClick: () => alert('3') },
      ]}
    />
  ),
);

// In table row context
export const InTableRow: Story = {
  render: () => (
    <div className="table-container" style={{ width: '600px' }}>
      <table className="table">
        <thead>
          <tr>
            <th>Empleado</th>
            <th>Cargo</th>
            <th>Depto</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td className="font-medium">Juan Pérez</td>
            <td>Desarrollador</td>
            <td>Tecnología</td>
            <td>
              <DropdownMenu
                trigger={<MoreVertical className="w-5 h-5 text-clebc-text-secondary hover:text-clebc-text" />}
                items={[
                  { label: 'Ver perfil', icon: <User className="w-4 h-4" />, onClick: () => alert('Ver') },
                  { label: 'Editar', icon: <Edit className="w-4 h-4" />, onClick: () => alert('Editar') },
                  { divider: true },
                  { label: 'Eliminar', icon: <Trash2 className="w-4 h-4" />, danger: true, onClick: () => alert('Eliminar') },
                ]}
              />
            </td>
          </tr>
          <tr>
            <td className="font-medium">María González</td>
            <td>Diseñadora</td>
            <td>Diseño</td>
            <td>
              <DropdownMenu
                trigger={<MoreVertical className="w-5 h-5 text-clebc-text-secondary hover:text-clebc-text" />}
                items={[
                  { label: 'Ver perfil', icon: <User className="w-4 h-4" />, onClick: () => alert('Ver') },
                  { label: 'Editar', icon: <Edit className="w-4 h-4" />, onClick: () => alert('Editar') },
                  { divider: true },
                  { label: 'Eliminar', icon: <Trash2 className="w-4 h-4" />, danger: true, onClick: () => alert('Eliminar') },
                ]}
              />
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  ),
};

// Playground
export const Playground: Story = {
  render: () => (
    <DropdownMenu
      trigger={<MoreVertical className="w-5 h-5" />}
      items={[
        { label: 'Acción 1', onClick: () => alert('1') },
        { label: 'Acción 2', onClick: () => alert('2') },
        { divider: true },
        { label: 'Peligrosa', danger: true, onClick: () => alert('Danger') },
      ]}
    />
  ),
};