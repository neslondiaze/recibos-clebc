# Componentes UI - Guía de Desarrollo

Documentación técnica de los componentes UI del Sistema CLEBC.

## Visión General

El sistema de componentes sigue **Atomic Design** y **Compound Components Pattern**:

```
Atoms → Molecules → Organisms → Templates → Pages
```

### Principios

| Principio | Descripción |
|-----------|-------------|
| **Composibilidad** | Componentes pequeños, reutilizables, combinables |
| **Accesibilidad** | WCAG 2.1 AA, ARIA, navegación teclado |
| **Consistencia** | Design Tokens, Tailwind CSS, CSS Variables |
| **Type Safety** | TypeScript strict, props tipadas |
| **Performance** | React.memo, lazy loading, code splitting |
| **Testing** | Storybook stories, unit tests, a11y tests |

---

## Componentes Atómicos (Atoms)

### Button

```tsx
// src/components/ui/Button.tsx
interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  fullWidth?: boolean;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
}
```

**Variantes:**
- `primary` - Acción principal (naranja CLEBC)
- `secondary` - Acción secundaria (beige)
- `outline` - Borde naranja, fondo transparente
- `ghost` - Solo texto, hover fondo
- `danger` - Acciones destructivas (rojo)

**Ejemplo:**
```tsx
<Button variant="primary" size="md" loading={isSaving} onClick={handleSave}>
  <Save className="w-4 h-4" />
  Guardar
</Button>

<Button variant="danger" size="sm" onClick={handleDelete}>
  Eliminar
</Button>
```

### Input

```tsx
interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
}
```

**Estados:**
- Default
- Focus (anillo naranja)
- Error (borde rojo, mensaje)
- Disabled
- Con helper text

**Ejemplo:**
```tsx
<Input
  label="Email"
  type="email"
  placeholder="usuario@clebc.cl"
  error={errors.email?.message}
  helperText="Usa tu email corporativo"
  value={formData.email}
  onChange={handleChange}
/>
```

### Badge

```tsx
interface BadgeProps {
  variant?: 'success' | 'warning' | 'error' | 'info' | 'clebc' | 'default';
  size?: 'sm' | 'md' | 'lg';
  dot?: boolean;           // Indicador circular
  removable?: boolean;     // Botón × para tags
  onRemove?: () => void;
  children: React.ReactNode;
}
```

**Variantes:**
- `success` - Verde (Activo, Pagado)
- `warning` - Amarillo (Pendiente)
- `error` - Rojo (Error, Rechazado)
- `info` - Azul (Información)
- `clebc` - Naranja marca (CLEBC)
- `default` - Gris neutro

**Ejemplo:**
```tsx
<Badge variant="success" dot>Activo</Badge>
<Badge variant="warning" removable onRemove={handleRemove}>Pendiente</Badge>
<Badge variant="clebc">CLEBC</Badge>
```

### Card

```tsx
interface CardProps {
  variant?: 'default' | 'bordered' | 'elevated';
  padding?: 'none' | 'sm' | 'md' | 'lg';
  hoverable?: boolean;
  className?: string;
  children: React.ReactNode;
}

// Sub-componentes
<Card.Header>...</Card.Header>
<Card.Body>...</Card.Body>
<Card.Footer>...</Card.Footer>
```

**Ejemplo:**
```tsx
<Card variant="default" hoverable>
  <Card.Header>
    <h3>Recibo Enero 2025</h3>
    <Badge variant="success">Pagado</Badge>
  </Card.Header>
  <Card.Body>
    <p>Líquido: $450,000</p>
  </Card.Body>
  <Card.Footer>
    <Button variant="outline" size="sm">Ver detalle</Button>
    <Button variant="primary" size="sm">Descargar PDF</Button>
  </Card.Footer>
</Card>
```

---

## Componentes Moleculares (Molecules)

### FormField

```tsx
interface FormFieldProps {
  label: string;
  required?: boolean;
  error?: string;
  helperText?: string;
  children: React.ReactNode;
  className?: string;
}
```

**Ejemplo:**
```tsx
<FormField label="Email" required error={errors.email}>
  <Input type="email" value={email} onChange={handleChange} />
</FormField>
```

### Modal

```tsx
interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  size?: 'sm' | 'md' | 'lg' | 'xl' | 'full';
  children: React.ReactNode;
  footer?: React.ReactNode;
  closeOnOverlayClick?: boolean;
  closeOnEscape?: boolean;
}

// Sub-componentes
<Modal.Header>...</Modal.Header>
<Modal.Body>...</Modal.Body>
<Modal.Footer>...</Modal.Footer>
```

**Ejemplo:**
```tsx
<Modal isOpen={isOpen} onClose={close} title="Confirmar eliminación" size="sm">
  <Modal.Body>
    <AlertTriangle className="w-12 h-12 text-amber-500 mx-auto mb-4" />
    <p className="text-center">¿Eliminar este recibo? No se puede deshacer.</p>
  </Modal.Body>
  <Modal.Footer>
    <Button variant="secondary" onClick={close}>Cancelar</Button>
    <Button variant="danger" onClick={confirmDelete}>Eliminar</Button>
  </Modal.Footer>
</Modal>
```

### Dropdown

```tsx
interface DropdownProps {
  trigger: React.ReactNode;
  items: DropdownItem[];
  align?: 'left' | 'right';
  disabled?: boolean;
}

interface DropdownItem {
  label: string;
  icon?: React.ReactNode;
  onClick?: () => void;
  danger?: boolean;
  disabled?: boolean;
  divider?: boolean;
}
```

**Ejemplo:**
```tsx
<Dropdown
  trigger={<MoreVertical className="w-5 h-5" />}
  align="right"
  items={[
    { label: 'Ver', icon: <Eye className="w-4 h-4" />, onClick: handleView },
    { label: 'Editar', icon: <Edit className="w-4 h-4" />, onClick: handleEdit },
    { divider: true },
    { label: 'Eliminar', icon: <Trash2 className="w-4 h-4" />, danger: true, onClick: handleDelete }
  ]}
/>
```

### Table

```tsx
interface Column<T> {
  key: string;
  header: string;
  render?: (row: T, index: number) => React.ReactNode;
  sortable?: boolean;
  width?: string;
  align?: 'left' | 'center' | 'right';
}

interface DataTableProps<T> {
  columns: Column<T>[];
  data: T[];
  keyExtractor: (row: T) => string;
  pagination?: {
    page: number;
    size: number;
    total: number;
    onPageChange: (page: number) => void;
  };
  sorting?: {
    column: string;
    direction: 'asc' | 'desc';
    onSort: (column: string) => void;
  };
  selection?: {
    selectedKeys: Set<string>;
    onSelectionChange: (keys: Set<string>) => void;
  };
  rowActions?: (row: T) => DropdownItem[];
  loading?: boolean;
  emptyMessage?: string;
}
```

**Ejemplo:**
```tsx
const columns: Column<Employee>[] = [
  { key: 'name', header: 'Nombre', render: (row) => <strong>{row.full_name}</strong> },
  { key: 'email', header: 'Email' },
  { key: 'department', header: 'Departamento' },
  { key: 'status', header: 'Estado', render: (row) => <Badge variant={getStatusVariant(row.status)}>{row.status}</Badge> },
];

<DataTable
  columns={columns}
  data={employees}
  keyExtractor={(e) => e.id}
  pagination={{ page, size, total, onPageChange }}
  sorting={{ column: sortColumn, direction: sortDirection, onSort }}
  rowActions={(row) => [
    { label: 'Ver', icon: <Eye />, onClick: () => handleView(row) },
    { label: 'Editar', icon: <Edit />, onClick: () => handleEdit(row) },
    { divider: true },
    { label: 'Eliminar', icon: <Trash2 />, danger: true, onClick: () => handleDelete(row) }
  ]}
/>
```

---

## Componentes Organismos (Organisms)

### QRCodeDisplay

```tsx
interface QRCodeDisplayProps {
  qrCodeBase64: string;
  secret: string;
  size?: number;
  altText?: string;
  showSecret?: boolean;
  label?: string;
  instruction?: string;
}
```

**Ejemplo:**
```tsx
<QRCodeDisplay
  qrCodeBase64={qrCode}
  secret={secret}
  size={256}
  label="Escanea para configurar 2FA"
  instruction="Usa Google Authenticator, Authy o Microsoft Authenticator"
/>
```

### BackupCodes

```tsx
interface BackupCodesProps {
  codes: string[];
  title?: string;
  warning?: string;
  copyable?: boolean;
  showDownload?: boolean;
  downloadFilename?: string;
  columns?: { base?: number; sm?: number; md?: number; lg?: number };
  onCopy?: (code: string, index: number) => void;
}

interface BackupCodesCompactProps {
  codes: string[];
  onCopy?: (code: string, index: number) => void;
  copiedIndices?: Set<number>;
  maxVisible?: number;
}
```

**Ejemplo:**
```tsx
<BackupCodes
  codes={backupCodes}
  title="Códigos de respaldo 2FA"
  warning="Guarda estos códigos. Cada uno funciona una sola vez."
  showDownload
  downloadFilename="codigos-2fa-clebc.txt"
  onCopy={(code, index) => toast.success(`Código ${index + 1} copiado`)}
/>
```

### Tabs

```tsx
interface Tab {
  label: string;
  disabled?: boolean;
  icon?: React.ReactNode;
}

interface TabsProps {
  tabs: Tab[];
  defaultActive?: number;
  children: React.ReactNode; // TabPanel components
  onChange?: (index: number) => void;
}
```

**Ejemplo:**
```tsx
<Tabs
  tabs={[
    { label: 'Perfil', icon: <User className="w-4 h-4" /> },
    { label: 'Recibos', icon: <FileText className="w-4 h-4" /> },
    { label: 'Configuración', icon: <Settings className="w-4 h-4" /> },
  ]}
  defaultActive={0}
>
  <TabPanel>Perfil content</TabPanel>
  <TabPanel>Recibos content</TabPanel>
  <TabPanel>Config content</TabPanel>
</Tabs>
```

### Pagination

```tsx
interface PaginationProps {
  currentPage: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  showFirstLast?: boolean;
  showPrevNext?: boolean;
  maxVisiblePages?: number;
  size?: 'sm' | 'md' | 'lg';
}
```

**Ejemplo:**
```tsx
<Pagination
  currentPage={page}
  totalPages={totalPages}
  onPageChange={setPage}
  showFirstLast
  showPrevNext
  maxVisiblePages={5}
/>
```

---

## Patrones de Uso

### Compound Components

```tsx
// Card con sub-componentes tipados
<Card>
  <Card.Header>
    <h3>Título</h3>
  </Card.Header>
  <Card.Body>
    Contenido
  </Card.Body>
  <Card.Footer>
    <Button>Guardar</Button>
  </Card.Footer>
</Card>

// Modal con sub-componentes
<Modal isOpen={open} onClose={close}>
  <Modal.Header>Título</Modal.Header>
  <Modal.Body>Contenido</Modal.Body>
  <Modal.Footer>
    <Button onClick={close}>Cerrar</Button>
  </Modal.Footer>
</Modal>
```

### Render Props / Slots

```tsx
// DataTable con render personalizado
<DataTable
  columns={[
    { key: 'name', header: 'Nombre' },
    { 
      key: 'actions', 
      header: 'Acciones',
      render: (row) => (
        <Dropdown
          trigger={<MoreVertical />}
          items={[
            { label: 'Ver', onClick: () => view(row) },
            { label: 'Editar', onClick: () => edit(row) },
          ]}
        />
      )
    }
  ]}
  data={data}
/>
```

### Controlled vs Uncontrolled

```tsx
// Controlled (recomendado para forms)
const [value, setValue] = useState('');
<Input value={value} onChange={e => setValue(e.target.value)} />

// Uncontrolled (simple inputs)
<Input defaultValue="Valor inicial" ref={inputRef} />
```

---

## Accesibilidad (a11y)

### Checklist por Componente

| Componente | Requisitos a11y |
|------------|-----------------|
| **Button** | `type="button"`, `aria-label` si solo icono, `disabled` prop |
| **Input** | `label` asociado, `aria-describedby` para error/helper, `aria-invalid` |
| **Modal** | `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, focus trap, `Esc` cierra |
| **Dropdown** | `role="menu"`, `aria-haspopup`, `aria-expanded`, navegación teclado |
| **Tabs** | `role="tablist"`, `role="tab"`, `aria-selected`, `aria-controls`, paneles `role="tabpanel"` |
| **Table** | `scope="col"` en headers, `aria-sort` si sortable |
| **Modal** | Focus trap, restore focus al cerrar, `Esc` cierra |
| **QRCodeDisplay** | `role="region"`, `aria-label`, `alt` en imagen |
| **BackupCodes** | `role="list"`, `role="listitem"`, `aria-label` en botones |

### Focus Management

```tsx
// Hook para focus trap en modales
function useFocusTrap(isOpen: boolean, containerRef: RefObject<HTMLElement>) {
  useEffect(() => {
    if (!isOpen) return;
    
    const container = containerRef.current;
    if (!container) return;
    
    const focusableElements = container.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );
    
    const firstElement = focusableElements[0];
    const lastElement = focusableElements[focusableElements.length - 1];
    
    firstElement?.focus();
    
    function handleTab(e: KeyboardEvent) {
      if (e.key !== 'Tab') return;
      
      if (e.shiftKey) {
        if (document.activeElement === firstElement) {
          e.preventDefault();
          lastElement.focus();
        }
      } else {
        if (document.activeElement === lastElement) {
          e.preventDefault();
          firstElement.focus();
        }
      }
    }
    
    container.addEventListener('keydown', handleTab);
    return () => container.removeEventListener('keydown', handleTab);
  }, [isOpen]);
}
```

### ARIA Live Regions

```tsx
// Para notificaciones dinámicas
<div aria-live="polite" aria-atomic="true" className="sr-only">
  {notificationMessage}
</div>

// Para errores de formulario
<div id="email-error" aria-live="assertive" className="sr-only">
  {emailError}
</div>
```

---

## Testing de Componentes

### Storybook Stories

```tsx
// Button.stories.tsx
import type { Meta, StoryObj } from '@storybook/react';
import { Button } from './Button';

const meta: Meta<typeof Button> = {
  title: 'UI/Button',
  component: Button,
  tags: ['autodocs'],
  argTypes: {
    variant: {
      control: 'select',
      options: ['primary', 'secondary', 'outline', 'ghost', 'danger'],
    },
    size: {
      control: 'select',
      options: ['sm', 'md', 'lg'],
    },
  },
};

export default meta;
type Story = StoryObj;

export const Primary: Story = {
  args: { variant: 'primary', children: 'Botón principal' },
};

export const AllVariants: Story = {
  render: () => (
    <div className="flex flex-wrap gap-4">
      <Button variant="primary">Primary</Button>
      <Button variant="secondary">Secondary</Button>
      <Button variant="outline">Outline</Button>
      <Button variant="ghost">Ghost</Button>
      <Button variant="danger">Danger</Button>
    </div>
  ),
};

export const Playground: Story = {
  args: {
    variant: 'primary',
    size: 'md',
    disabled: false,
    loading: false,
    children: 'Botón',
  },
};
```

### Unit Tests (Vitest + Testing Library)

```tsx
// Button.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { Button } from './Button';

describe('Button', () => {
  it('renders children', () => {
    render(<Button>Click me</Button>);
    expect(screen.getByRole('button', { name: 'Click me' })).toBeInTheDocument();
  });

  it('applies variant classes', () => {
    render(<Button variant="danger">Delete</Button>);
    const button = screen.getByRole('button');
    expect(button).toHaveClass('btn-danger');
  });

  it('shows loading state', () => {
    render(<Button loading>Save</Button>);
    expect(screen.getByRole('button')).toBeDisabled();
    expect(screen.getByTestId('spinner')).toBeInTheDocument();
  });

  it('calls onClick handler', () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>Click</Button>);
    fireEvent.click(screen.getByRole('button'));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('does not call onClick when disabled', () => {
    const handleClick = vi.fn();
    render(<Button disabled onClick={handleClick}>Click</Button>);
    fireEvent.click(screen.getByRole('button'));
    expect(handleClick).not.toHaveBeenCalled();
  });
});
```

### Accessibility Tests

```tsx
// a11y.test.tsx
import { render } from '@testing-library/react';
import { axe, toHaveNoViolations } from 'jest-axe';
import { Modal } from './Modal';

expect.extend(toHaveNoViolations);

describe('Modal a11y', () => {
  it('should have no accessibility violations', async () => {
    const { container } = render(
      <Modal isOpen={true} onClose={() => {}} title="Test">
        <Modal.Body>Content</Modal.Body>
      </Modal>
    );
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
```

---

## Storybook Documentation

### Configuración `.storybook/main.ts`

```typescript
import type { StorybookConfig } from '@storybook/react-vite';

const config: StorybookConfig = {
  stories: ['../src/**/*.mdx', '../src/**/*.stories.@(js|jsx|mjs|ts|tsx)'],
  addons: [
    '@storybook/addon-links',
    '@storybook/addon-essentials',
    '@storybook/addon-interactions',
    '@storybook/addon-docs',
    '@storybook/addon-a11y',
    '@storybook/addon-viewport',
    '@storybook/addon-controls',
    '@storybook/addon-backgrounds',
    '@chromatic-com/storybook',
  ],
  framework: {
    name: '@storybook/react-vite',
    options: {},
  },
  docs: {
    autodocs: 'tag',
  },
  staticDirs: ['../public'],
};

export default config;
```

### Preview Global `.storybook/preview.tsx`

```tsx
import type { Preview } from '@storybook/react';
import React from 'react';
import '../src/styles/index.css';

const preview: Preview = {
  parameters: {
    actions: { argTypesRegex: '^on[A-Z].*' },
    controls: {
      matchers: {
        color: /(background|color)$/i,
        date: /Date$/i,
      },
    },
    backgrounds: {
      default: 'light',
      values: [
        { name: 'light', value: '#E6E0DB' },
        { name: 'dark', value: '#1a1a1a' },
        { name: 'white', value: '#FFFFFF' },
      ],
    },
    viewport: {
      viewports: {
        mobile: { name: 'Mobile', styles: { width: '375px', height: '667px' } },
        tablet: { name: 'Tablet', styles: { width: '768px', height: '1024px' } },
        desktop: { name: 'Desktop', styles: { width: '1280px', height: '800px' } },
      },
    },
    a11y: {
      config: {
        rules: [
          { id: 'color-contrast', enabled: true },
          { id: 'label', enabled: true },
        ],
      },
    },
  },
  globalTypes: {
    theme: {
      description: 'Global theme',
      defaultValue: 'light',
      toolbar: {
        title: 'Theme',
        icon: 'circlehollow',
        items: ['light', 'dark'],
        dynamicTitle: true,
      },
    },
  },
  decorators: [
    (Story, context) => {
      const theme = context.globals.theme;
      return (
        <div className={theme === 'dark' ? 'dark' : ''} data-theme={theme}>
          <Story />
        </div>
      );
    },
  ],
};

export default preview;
```

---

## Performance

### Optimizaciones Recomendadas

```tsx
// React.memo para componentes puros
const Button = React.memo<ButtonProps>(({ children, ...props }) => {
  return <button {...props}>{children}</button>;
});

// useMemo para cálculos costosos
const sortedData = useMemo(() => 
  data.sort((a, b) => a.name.localeCompare(b.name)), 
  [data]
);

// useCallback para handlers
const handleClick = useCallback((id: string) => {
  onItemClick(id);
}, [onItemClick]);

// Lazy loading para componentes pesados
const Chart = lazy(() => import('./Chart'));

// Suspense boundary
<Suspense fallback={<Skeleton />}>
  <Chart data={data} />
</Suspense>
```

### Virtualización (Listas Grandes)

```tsx
// react-window para listas > 100 items
import { FixedSizeList as List } from 'react-window';

function VirtualizedList({ items }) {
  const Row = ({ index, style }) => (
    <div style={style}>
      <EmployeeRow employee={items[index]} />
    </div>
  );

  return (
    <List
      height={600}
      itemCount={items.length}
      itemSize={80}
      width="100%"
    >
      {Row}
    </List>
  );
}
```

---

## Migración y Versionado

### Breaking Changes Checklist

- [ ] Actualizar TypeScript interfaces
- [ ] Actualizar Storybook stories
- [ ] Actualizar tests
- [ ] Actualizar documentación
- [ ] Agregar deprecation warnings
- [ ] Comunicar en changelog
- [ ] SemVer bump apropiado

### Deprecation Pattern

```tsx
// En componente legacy
import { warn } from '@/utils/logger';

export const LegacyButton = ({ variant = 'primary', ...props }) => {
  warn('LegacyButton is deprecated. Use Button instead.', 'deprecation');
  return <Button {...props} />;
}

// En tipos
interface LegacyButtonProps {
  /** @deprecated Use Button instead */
  variant?: 'primary' | 'secondary';
}
```