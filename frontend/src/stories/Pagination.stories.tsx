import type { Meta, StoryObj } from '@storybook/react';
import { useState } from 'react';
import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight } from 'lucide-react';

const meta: Meta = {
  title: 'UI/Pagination',
  tags: ['autodocs'],
  parameters: {
    docs: {
      description: {
        component: 'Pagination component for navigating through pages of data.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

const Pagination = ({
  currentPage,
  totalPages,
  onPageChange,
  showFirstLast = true,
  showPrevNext = true,
  maxVisiblePages = 5,
  size = 'md',
  className = '',
}: {
  currentPage: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  showFirstLast?: boolean;
  showPrevNext?: boolean;
  maxVisiblePages?: number;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}) => {
  const sizeClasses = {
    sm: 'px-2.5 py-1.5 text-xs',
    md: 'px-3 py-1.5 text-sm',
    lg: 'px-4 py-2 text-base',
  };

  const buttonSizeClasses = {
    sm: 'h-7 w-7',
    md: 'h-9 w-9',
    lg: 'h-10 w-10',
  };

  const getVisiblePages = () => {
    if (totalPages <= maxVisiblePages) {
      return Array.from({ length: totalPages }, (_, i) => i + 1);
    }

    const half = Math.floor(maxVisiblePages / 2);
    let start = Math.max(1, currentPage - half);
    let end = Math.min(totalPages, start + maxVisiblePages - 1);

    if (end - start + 1 < maxVisiblePages) {
      start = Math.max(1, end - maxVisiblePages + 1);
    }

    return Array.from({ length: end - start + 1 }, (_, i) => start + i);
  };

  const visiblePages = getVisiblePages();

  return (
    <nav className={`flex items-center justify-center gap-1 ${className}`} aria-label="Paginación">
      {showFirstLast && (
        <button
          type="button"
          onClick={() => onPageChange(1)}
          disabled={currentPage === 1}
          className={`btn btn-ghost ${buttonSizeClasses[size]} ${currentPage === 1 ? 'opacity-50 cursor-not-allowed' : ''}`}
          aria-label="Primera página"
          aria-disabled={currentPage === 1}
        >
          <ChevronsLeft className="w-4 h-4" aria-hidden="true" />
        </button>
      )}

      {showPrevNext && (
        <button
          type="button"
          onClick={() => onPageChange(currentPage - 1)}
          disabled={currentPage === 1}
          className={`btn btn-ghost ${buttonSizeClasses[size]} ${currentPage === 1 ? 'opacity-50 cursor-not-allowed' : ''}`}
          aria-label="Página anterior"
          aria-disabled={currentPage === 1}
        >
          <ChevronLeft className="w-4 h-4" aria-hidden="true" />
        </button>
      )}

      {visiblePages[0] > 1 && (
        <>
          <button
            type="button"
            onClick={() => onPageChange(1)}
            className={`btn ${currentPage === 1 ? 'btn-primary' : 'btn-ghost'} ${buttonSizeClasses[size]}`}
            aria-label="Página 1"
            aria-current={currentPage === 1 ? 'page' : undefined}
          >
            1
          </button>
          {visiblePages[0] > 2 && (
            <span className={`flex items-center ${buttonSizeClasses[size]} text-clebc-text-secondary`}>...</span>
          )}
        </>
      )}

      {visiblePages.map((page) => (
        <button
          key={page}
          type="button"
          onClick={() => onPageChange(page)}
          className={`btn ${currentPage === page ? 'btn-primary' : 'btn-ghost'} ${buttonSizeClasses[size]}`}
          aria-label={`Página ${page}`}
          aria-current={currentPage === page ? 'page' : undefined}
        >
          {page}
        </button>
      ))}

      {visiblePages[visiblePages.length - 1] < totalPages && (
        <>
          {visiblePages[visiblePages.length - 1] < totalPages - 1 && (
            <span className={`flex items-center ${buttonSizeClasses[size]} text-clebc-text-secondary`}>...</span>
          )}
          <button
            type="button"
            onClick={() => onPageChange(totalPages)}
            className={`btn ${currentPage === totalPages ? 'btn-primary' : 'btn-ghost'} ${buttonSizeClasses[size]}`}
            aria-label={`Página ${totalPages}`}
            aria-current={currentPage === totalPages ? 'page' : undefined}
          >
            {totalPages}
          </button>
        </>
      )}

      {showPrevNext && (
        <button
          type="button"
          onClick={() => onPageChange(currentPage + 1)}
          disabled={currentPage === totalPages}
          className={`btn btn-ghost ${buttonSizeClasses[size]} ${currentPage === totalPages ? 'opacity-50 cursor-not-allowed' : ''}`}
          aria-label="Página siguiente"
          aria-disabled={currentPage === totalPages}
        >
          <ChevronRight className="w-4 h-4" aria-hidden="true" />
        </button>
      )}

      {showFirstLast && (
        <button
          type="button"
          onClick={() => onPageChange(totalPages)}
          disabled={currentPage === totalPages}
          className={`btn btn-ghost ${buttonSizeClasses[size]} ${currentPage === totalPages ? 'opacity-50 cursor-not-allowed' : ''}`}
          aria-label="Última página"
          aria-disabled={currentPage === totalPages}
        >
          <ChevronsRight className="w-4 h-4" aria-hidden="true" />
        </button>
      )}
    </nav>
  );
};

// Default pagination
export const Default: Story = {
  render: () => {
    const [page, setPage] = useState(1);
    return (
      <div className="space-y-4">
        <Pagination currentPage={page} totalPages={10} onPageChange={setPage} />
        <p className="text-center text-sm text-clebc-text-secondary">Página {page} de 10</p>
      </div>
    );
  },
};

// Many pages
export const ManyPages: Story = {
  render: () => {
    const [page, setPage] = useState(5);
    return (
      <div className="space-y-4">
        <Pagination currentPage={page} totalPages={50} onPageChange={setPage} />
        <p className="text-center text-sm text-clebc-text-secondary">Página {page} de 50</p>
      </div>
    );
  },
};

// First page
export const FirstPage: Story = {
  render: () => {
    const [page, setPage] = useState(1);
    return (
      <div className="space-y-4">
        <Pagination currentPage={page} totalPages={10} onPageChange={setPage} />
        <p className="text-center text-sm text-clebc-text-secondary">Primera página</p>
      </div>
    );
  },
};

// Last page
export const LastPage: Story = {
  render: () => {
    const [page, setPage] = useState(10);
    return (
      <div className="space-y-4">
        <Pagination currentPage={page} totalPages={10} onPageChange={setPage} />
        <p className="text-center text-sm text-clebc-text-secondary">Última página</p>
      </div>
    );
  },
};

// Small size
export const Small: Story = {
  render: () => {
    const [page, setPage] = useState(3);
    return (
      <div className="space-y-4">
        <Pagination currentPage={page} totalPages={10} onPageChange={setPage} size="sm" />
        <p className="text-center text-sm text-clebc-text-secondary">Tamaño pequeño</p>
      </div>
    );
  },
};

// Large size
export const Large: Story = {
  render: () => {
    const [page, setPage] = useState(3);
    return (
      <div className="space-y-4">
        <Pagination currentPage={page} totalPages={10} onPageChange={setPage} size="lg" />
        <p className="text-center text-sm text-clebc-text-secondary">Tamaño grande</p>
      </div>
    );
  },
};

// Without first/last buttons
export const WithoutFirstLast: Story = {
  render: () => {
    const [page, setPage] = useState(3);
    return (
      <div className="space-y-4">
        <Pagination currentPage={page} totalPages={10} onPageChange={setPage} showFirstLast={false} />
        <p className="text-center text-sm text-clebc-text-secondary">Sin botones primera/última</p>
      </div>
    );
  },
};

// Without prev/next buttons
export const WithoutPrevNext: Story = {
  render: () => {
    const [page, setPage] = useState(3);
    return (
      <div className="space-y-4">
        <Pagination currentPage={page} totalPages={10} onPageChange={setPage} showPrevNext={false} />
        <p className="text-center text-sm text-clebc-text-secondary">Sin botones anterior/siguiente</p>
      </div>
    );
  },
};

// Minimal (only page numbers)
export const Minimal: Story = {
  render: () => {
    const [page, setPage] = useState(3);
    return (
      <div className="space-y-4">
        <Pagination
          currentPage={page}
          totalPages={10}
          onPageChange={setPage}
          showFirstLast={false}
          showPrevNext={false}
        />
        <p className="text-center text-sm text-clebc-text-secondary">Mínimo: solo números</p>
      </div>
    );
  },
};

// Table with pagination
export const WithTable: Story = {
  render: () => {
    const [page, setPage] = useState(1);
    const totalPages = 5;
    const rowsPerPage = 5;
    const allData = Array.from({ length: 25 }, (_, i) => ({
      id: i + 1,
      name: `Empleado ${i + 1}`,
      role: ['Desarrollador', 'Diseñador', 'Analista', 'Gerente', 'Soporte'][i % 5],
      dept: ['Tecnología', 'Diseño', 'Datos', 'Dirección', 'IT'][i % 5],
    }));
    const start = (page - 1) * rowsPerPage;
    const pageData = allData.slice(start, start + rowsPerPage);

    return (
      <div className="space-y-4">
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Nombre</th>
                <th>Cargo</th>
                <th>Departamento</th>
              </tr>
            </thead>
            <tbody>
              {pageData.map((row) => (
                <tr key={row.id}>
                  <td>{row.id}</td>
                  <td className="font-medium">{row.name}</td>
                  <td>{row.role}</td>
                  <td>{row.dept}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination currentPage={page} totalPages={totalPages} onPageChange={setPage} />
        <p className="text-center text-sm text-clebc-text-secondary">
          Mostrando {start + 1} - {Math.min(start + rowsPerPage, allData.length)} de {allData.length} resultados
        </p>
      </div>
    );
  },
};

// Receipt pagination example
export const ReceiptPagination: Story = {
  render: () => {
    const [page, setPage] = useState(1);
    return (
      <div className="space-y-4 max-w-2xl">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-clebc-text">Historial de recibos</h3>
          <span className="text-sm text-clebc-text-secondary">12 recibos totales</span>
        </div>
        <div className="space-y-3">
          {['Ene 2025', 'Dic 2024', 'Nov 2024', 'Oct 2024'].map((period, i) => (
            <div key={i} className="flex items-center justify-between p-3 bg-clebc-background rounded-lg border border-clebc-secondary-light/50">
              <div>
                <p className="font-medium text-clebc-text">{period}</p>
                <p className="text-sm text-clebc-text-secondary">Emitido el 05/{String(2 + i).padStart(2, '0')}/2025</p>
              </div>
              <div className="flex items-center gap-3">
                <span className="font-bold text-clebc-primary text-lg">$450,000</span>
                <span className="badge badge-success">Pagado</span>
                <button className="btn btn-ghost btn-sm" aria-label="Descargar">⬇️</button>
              </div>
            </div>
          ))}
        </div>
        <Pagination currentPage={page} totalPages={3} onPageChange={setPage} />
      </div>
    );
  },
};

// Playground
export const Playground: Story = {
  render: () => {
    const [page, setPage] = useState(3);
    return (
      <div className="space-y-4">
        <Pagination
          currentPage={page}
          totalPages={10}
          onPageChange={setPage}
          showFirstLast={true}
          showPrevNext={true}
          maxVisiblePages={5}
          size="md"
        />
      </div>
    );
  },
};