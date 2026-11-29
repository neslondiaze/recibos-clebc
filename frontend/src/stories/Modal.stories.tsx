import type { Meta, StoryObj } from '@storybook/react';
import { useState } from 'react';

const meta: Meta = {
  title: 'UI/Modal',
  tags: ['autodocs'],
  parameters: {
    docs: {
      description: {
        component: 'Modal dialog component with overlay, header, body, and footer.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

// Basic modal wrapper for stories
const ModalWrapper = ({ isOpen, onClose, children, title, size = 'md' }: {
  isOpen: boolean;
  onClose: () => void;
  children: React.ReactNode;
  title?: string;
  size?: 'sm' | 'md' | 'lg' | 'xl' | 'full';
}) => {
  if (!isOpen) return null;

  const sizeClasses = {
    sm: 'max-w-sm',
    md: 'max-w-md',
    lg: 'max-w-lg',
    xl: 'max-w-xl',
    full: 'max-w-4xl',
  };

  return (
    <div className="modal-overlay" onClick={onClose} role="dialog" aria-modal="true" aria-labelledby={title ? 'modal-title' : undefined}>
      <div
        className={`modal ${sizeClasses[size]} mx-4`}
        onClick={(e) => e.stopPropagation()}
        role="document"
      >
        {title && (
          <div className="modal-header">
            <h3 id="modal-title" className="font-semibold text-clebc-text">{title}</h3>
            <button
              type="button"
              onClick={onClose}
              className="btn btn-ghost btn-sm text-clebc-text-secondary hover:text-clebc-text"
              aria-label="Cerrar modal"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        )}
        <div className="modal-body">{children}</div>
      </div>
    </div>
  );
};

// Basic modal
export const Basic: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(true);
    return (
      <div>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)} title="Título del modal">
          <p className="text-clebc-text-secondary">Este es un modal básico con contenido de ejemplo.</p>
        </ModalWrapper>
      </div>
    );
  },
};

// Modal with actions
export const WithActions: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(true);
    return (
      <div>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)} title="Confirmar acción">
          <p className="text-clebc-text-secondary mb-4">¿Estás seguro de que quieres eliminar este elemento? Esta acción no se puede deshacer.</p>
          <div className="modal-footer">
            <button className="btn btn-secondary" onClick={() => setIsOpen(false)}>Cancelar</button>
            <button className="btn btn-danger" onClick={() => setIsOpen(false)}>Eliminar</button>
          </div>
        </ModalWrapper>
      </div>
    );
  },
};

// Form modal
export const FormModal: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(true);
    return (
      <div>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)} title="Nuevo empleado" size="lg">
          <form className="space-y-4">
            <div className="space-y-1.5">
              <label className="label">Nombre completo</label>
              <input type="text" className="input" placeholder="Juan Pérez" required />
            </div>
            <div className="space-y-1.5">
              <label className="label">Email</label>
              <input type="email" className="input" placeholder="juan@ejemplo.com" required />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="label">Cargo</label>
                <select className="input">
                  <option value="">Seleccionar cargo</option>
                  <option value="dev">Desarrollador</option>
                  <option value="design">Diseñador</option>
                  <option value="admin">Administrativo</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <label className="label">Departamento</label>
                <select className="input">
                  <option value="">Seleccionar depto</option>
                  <option value="tech">Tecnología</option>
                  <option value="hr">Recursos Humanos</option>
                  <option value="finance">Finanzas</option>
                </select>
              </div>
            </div>
            <div className="modal-footer">
              <button type="button" className="btn btn-secondary" onClick={() => setIsOpen(false)}>Cancelar</button>
              <button type="submit" className="btn btn-primary">Crear empleado</button>
            </div>
          </form>
        </ModalWrapper>
      </div>
    );
  },
};

// Large modal
export const Large: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(true);
    return (
      <div>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)} title="Modal grande" size="lg">
          <div className="space-y-4">
            <p className="text-clebc-text-secondary">Este modal tiene el tamaño large (max-w-lg).</p>
            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 bg-clebc-background rounded-lg">
                <h4 className="font-medium text-clebc-text mb-2">Sección 1</h4>
                <p className="text-sm text-clebc-text-secondary">Contenido de la primera sección</p>
              </div>
              <div className="p-4 bg-clebc-background rounded-lg">
                <h4 className="font-medium text-clebc-text mb-2">Sección 2</h4>
                <p className="text-sm text-clebc-text-secondary">Contenido de la segunda sección</p>
              </div>
            </div>
          </div>
          <div className="modal-footer">
            <button className="btn btn-secondary" onClick={() => setIsOpen(false)}>Cerrar</button>
          </div>
        </ModalWrapper>
      </div>
    );
  },
};

// Small modal
export const Small: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(true);
    return (
      <div>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)} title="Modal pequeño" size="sm">
          <p className="text-clebc-text-secondary">Modal pequeño (max-w-sm) para confirmaciones simples.</p>
          <div className="modal-footer">
            <button className="btn btn-secondary" onClick={() => setIsOpen(false)}>No</button>
            <button className="btn btn-primary" onClick={() => setIsOpen(false)}>Sí</button>
          </div>
        </ModalWrapper>
      </div>
    );
  },
};

// Full screen modal
export const FullScreen: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(true);
    return (
      <div>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)} title="Modal pantalla completa" size="full">
          <div className="space-y-4">
            <p className="text-clebc-text-secondary">Modal a pantalla completa (max-w-4xl) para flujos complejos.</p>
            <div className="grid grid-cols-3 gap-4">
              {[1, 2, 3].map((i) => (
                <div key={i} className="p-4 bg-clebc-background rounded-lg">
                  <h4 className="font-medium text-clebc-text mb-2">Paso {i}</h4>
                  <p className="text-sm text-clebc-text-secondary">Descripción del paso {i}</p>
                </div>
              ))}
            </div>
          </div>
          <div className="modal-footer">
            <button className="btn btn-secondary" onClick={() => setIsOpen(false)}>Anterior</button>
            <button className="btn btn-primary">Siguiente</button>
          </div>
        </ModalWrapper>
      </div>
    );
  },
};

// Modal without header
export const NoHeader: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(true);
    return (
      <div>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)}>
          <div className="text-center py-8">
            <svg className="w-16 h-16 text-clebc-success mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <h3 className="text-xl font-semibold text-clebc-text mb-2">¡Operación exitosa!</h3>
            <p className="text-clebc-text-secondary mb-6">Los cambios se han guardado correctamente.</p>
            <button className="btn btn-primary" onClick={() => setIsOpen(false)}>Continuar</button>
          </div>
        </ModalWrapper>
      </div>
    );
  },
};

// Confirmation dialog
export const ConfirmDialog: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(true);
    return (
      <div>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)} title="Eliminar registro" size="sm">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-12 h-12 rounded-full bg-clebc-error/10 flex items-center justify-center flex-shrink-0">
              <svg className="w-6 h-6 text-clebc-error" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </div>
            <div>
              <p className="font-medium text-clebc-text">¿Eliminar permanentemente?</p>
              <p className="text-sm text-clebc-text-secondary">Esta acción no se puede deshacer.</p>
            </div>
          </div>
          <div className="modal-footer">
            <button className="btn btn-secondary" onClick={() => setIsOpen(false)}>Cancelar</button>
            <button className="btn btn-danger" onClick={() => setIsOpen(false)}>Eliminar</button>
          </div>
        </ModalWrapper>
      </div>
    );
  },
};

// Interactive trigger
export const Interactive: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(false);
    return (
      <div>
        <button className="btn btn-primary" onClick={() => setIsOpen(true)}>
          Abrir modal
        </button>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)} title="Modal interactivo">
          <p className="text-clebc-text-secondary">Este modal se abrió al hacer clic en el botón.</p>
          <div className="modal-footer">
            <button className="btn btn-secondary" onClick={() => setIsOpen(false)}>Cerrar</button>
          </div>
        </ModalWrapper>
      </div>
    );
  },
};

// Playground
export const Playground: Story = {
  render: () => {
    const [isOpen, setIsOpen] = useState(true);
    return (
      <div>
        <ModalWrapper isOpen={isOpen} onClose={() => setIsOpen(false)} title="Playground" size="md">
          <p className="text-clebc-text-secondary">Modifica los props en el panel de controles.</p>
          <div className="modal-footer">
            <button className="btn btn-secondary" onClick={() => setIsOpen(false)}>Cerrar</button>
          </div>
        </ModalWrapper>
      </div>
    );
  },
};