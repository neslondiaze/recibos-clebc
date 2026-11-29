# Storybook - Guía de Desarrollo

Documentación para configurar, usar y mantener Storybook en el Sistema CLEBC.

## ¿Qué es Storybook?

Storybook es un **entorno de desarrollo de componentes UI** aislado que permite:

- 🎨 **Desarrollar componentes en aislamiento** sin necesidad de la app completa
- 📚 **Documentar componentes** automáticamente con controles interactivos
- 🧪 **Testing visual** y regresión visual
- 👥 **Colaboración** entre diseñadores y developers
- 📦 **Catálogo de componentes** vivo y siempre actualizado

---

## Configuración

### Instalación

```bash
cd frontend
npm install -D @storybook/react-vite @storybook/addon-essentials @storybook/addon-interactions @storybook/addon-docs @storybook/addon-a11y @storybook/addon-viewport @storybook/addon-controls @storybook/addon-backgrounds @chromatic-com/storybook
```

### Estructura de Archivos

```
frontend/
├── .storybook/
│   ├── main.ts              # Configuración principal
│   ├── preview.tsx          # Config global (decoradores, themes)
│   ├── preview-head.html    # Head HTML personalizado
│   └── manager-head.html    # Head para UI de Storybook
├── src/
│   └── stories/             # Stories organizadas por componente
│       ├── Button.stories.tsx
│       ├── Input.stories.tsx
│       ├── Card.stories.tsx
│       ├── Table.stories.tsx
│       ├── Badge.stories.tsx
│       ├── Modal.stories.tsx
│       ├── QRCodeDisplay.stories.tsx
│       ├── BackupCodes.stories.tsx
│       ├── Tabs.stories.tsx
│       ├── Dropdown.stories.tsx
│       ├── Pagination.stories.tsx
│       └── Introduction.stories.mdx
└── src/stories/assets/      # Assets para stories (mock data, imágenes)
```

### Configuración Principal (`.storybook/main.ts`)

```typescript
import type { StorybookConfig } from '@storybook/react-vite';

const config: StorybookConfig = {
  stories: [
    '../src/**/*.mdx',
    '../src/**/*.stories.@(js|jsx|mjs|ts|tsx)'
  ],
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
  viteFinal: async (config) => {
    // Configuración Vite personalizada si necesaria
    return config;
  },
};

export default config;
```

### Preview Global (`.storybook/preview.tsx`)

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
        { name: 'secondary', value: '#EFDCC3' },
      ],
    },
    viewport: {
      viewports: {
        mobile: { name: 'Mobile', styles: { width: '375px', height: '667px' } },
        tablet: { name: 'Tablet', styles: { width: '768px', height: '1024px' } },
        desktop: { name: 'Desktop', styles: { width: '1280px', height: '800px' } },
        wide: { name: 'Wide', styles: { width: '1920px', height: '1080px' } },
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
    docs: {
      description: {
        component: 'Componentes UI del sistema CLEBC',
      },
    },
  },
  globalTypes: {
    theme: {
      description: 'Global theme for components',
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
          <div className="p-4">
            <Story />
          </div>
        </div>
      );
    },
  ],
};

export default preview;
```

---

## Escribiendo Stories

### Estructura Básica

```tsx
// src/stories/Button.stories.tsx
import type { Meta, StoryObj } from '@storybook/react';
import { fn } from '@storybook/test';
import { Button } from '../components/ui/Button';

const meta: Meta<typeof Button> = {
  title: 'UI/Button',
  component: Button,
  tags: ['autodocs'],
  argTypes: {
    variant: {
      control: 'select',
      options: ['primary', 'secondary', 'outline', 'ghost', 'danger'],
      description: 'Visual style variant',
    },
    size: {
      control: 'select',
      options: ['sm', 'md', 'lg'],
      description: 'Button size',
    },
    disabled: {
      control: 'boolean',
      description: 'Whether the button is disabled',
    },
    loading: {
      control: 'boolean',
      description: 'Show loading spinner',
    },
    onClick: { action: 'clicked' },
  },
  parameters: {
    docs: {
      description: {
        component: 'Versatile button component with multiple variants, sizes, and states.',
      },
    },
  },
};

export default meta;
type Story = StoryObj<typeof Button>;
```

### Stories Básicas

```tsx
// Primary button
export const Primary: Story = {
  args: {
    variant: 'primary',
    children: 'Botón principal',
    onClick: fn(),
  },
};

// All variants showcase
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

// All sizes
export const AllSizes: Story = {
  render: () => (
    <div className="flex items-center gap-4">
      <Button variant="primary" size="sm">Small</Button>
      <Button variant="primary" size="md">Medium</Button>
      <Button variant="primary" size="lg">Large</Button>
    </div>
  ),
};

// States
export const Disabled: Story = {
  args: {
    variant: 'primary',
    disabled: true,
    children: 'Deshabilitado',
  },
};

export const Loading: Story = {
  args: {
    variant: 'primary',
    loading: true,
    children: 'Cargando...',
  },
};
```

### Story Interactiva (Playground)

```tsx
export const Playground: Story = {
  args: {
    variant: 'primary',
    size: 'md',
    disabled: false,
    loading: false,
    fullWidth: false,
    children: 'Botón',
    onClick: fn(),
  },
};
```

### Story con Decoradores

```tsx
// Con ancho limitado
export const FullWidth: Story = {
  args: {
    variant: 'primary',
    fullWidth: true,
    children: 'Ancho completo',
  },
  decorators: [
    (Story) => (
      <div style={{ width: '300px' }}>
        <Story />
      </div>
    ),
  ],
};

// Con icono
export const WithIcon: Story = {
  args: {
    variant: 'primary',
    children: (
      <>
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
        </svg>
        Con icono
      </>
    ),
  },
};
```

---

## Documentación MDX

### Página de Introducción

```mdx
// src/stories/Introduction.stories.mdx
import { Meta, Title, Primary, Canvas, ArgsTable } from '@storybook/blocks';
import Button from '../components/ui/Button';

<Meta title="Introduction" />

# Sistema de Componentes CLEBC

Bienvenido al catálogo de componentes del Sistema CLEBC.

## Principios de Diseño

- **Accesibilidad primero**: WCAG 2.1 AA compliant
- **Consistencia**: Design tokens centralizados
- **Composibilidad**: Componentes atómicos y compuestos
- **TypeScript first**: Tipado estricto en todos los componentes

## Inicio Rápido

```tsx
import { Button, Input, Card } from '@/components/ui';

function MiComponente() {
  return (
    <Card>
      <Card.Header>Título</Card.Header>
      <Card.Body>
        <Input label="Email" placeholder="usuario@clebc.cl" />
      </Card.Body>
      <Card.Footer>
        <Button variant="primary">Guardar</Button>
      </Card.Footer>
    </Card>
  );
}
```

## Componentes Disponibles

| Categoría | Componentes |
|-----------|-------------|
| **Atoms** | Button, Input, Badge, Avatar, Spinner |
| **Molecules** | FormField, Modal, Dropdown, Tabs, Pagination |
| **Organisms** | DataTable, QRCodeDisplay, BackupCodes, DataTable |

<Canvas>
  <Story name="UI/Button/Playground" />
</Canvas>

## Temas

El sistema soporta **Light** y **Dark** mode. Usa el selector en la toolbar de Storybook.

## Accesibilidad

Todos los componentes cumplen **WCAG 2.1 AA**:
- Navegación por teclado
- ARIA labels y roles
- Contraste de colores
- Focus management
```

---

## Componentes Complejos

### DataTable con Datos Mock

```tsx
// src/stories/Table.stories.tsx
import type { Meta, StoryObj } from '@storybook/react';
import { DataTable } from '../components/tables/DataTable';

const mockEmployees = [
  { id: '1', name: 'Juan Pérez', email: 'juan@clebc.cl', role: 'Admin', status: 'active' },
  { id: '2', name: 'María González', email: 'maria@clebc.cl', role: 'Employee', status: 'active' },
  { id: '3', name: 'Carlos López', email: 'carlos@clebc.cl', role: 'Employee', status: 'pending' },
];

const columns = [
  { key: 'name', header: 'Nombre', render: (row) => <strong>{row.name}</strong> },
  { key: 'email', header: 'Email' },
  { key: 'role', header: 'Rol' },
  { key: 'status', header: 'Estado', render: (row) => (
    <Badge variant={row.status === 'active' ? 'success' : 'warning'}>{row.status}</Badge>
  )},
];

const meta: Meta = {
  title: 'Organisms/DataTable',
  component: DataTable,
  parameters: {
    docs: { description: { component: 'Data table with sorting, pagination, selection.' } },
  },
};

export default meta;
type Story = StoryObj;

export const Default: Story = {
  render: () => (
    <DataTable
      columns={columns}
      data={mockEmployees}
      keyExtractor={(row) => row.id}
      pagination={{ page: 1, size: 10, total: 3, onPageChange: () => {} }}
    />,
  ),
};

export const WithSelection: Story = {
  render: () => (
    <DataTable
      columns={[
        { key: 'select', header: '', render: () => <input type="checkbox" />, width: '40px' },
        ...columns,
      ]}
      data={mockEmployees}
      keyExtractor={(row) => row.id}
      selection={{
        selectedKeys: new Set(['1']),
        onSelectionChange: () => {},
      }}
    />,
  ),
};

export const WithRowActions: Story = {
  render: () => (
    <DataTable
      columns={columns}
      data={mockEmployees}
      keyExtractor={(row) => row.id}
      rowActions={(row) => [
        { label: 'Ver', icon: <Eye className="w-4 h-4" />, onClick: () => alert(`Ver ${row.name}`) },
        { label: 'Editar', icon: <Edit className="w-4 h-4" />, onClick: () => alert(`Editar ${row.name}`) },
        { divider: true },
        { label: 'Eliminar', icon: <Trash2 className="w-4 h-4" />, danger: true, onClick: () => alert(`Eliminar ${row.name}`) },
      ]}
    />,
  ),
};
```

### Modal con Formulario

```tsx
// src/stories/Modal.stories.tsx
import { useState } from 'react';
import { Modal } from '../components/ui/Modal';
import { Button } from '../components/ui/Button';
import { FormField } from '../components/forms/FormField';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';

const ModalFormExample = () => {
  const [isOpen, setIsOpen] = useState(false);
  
  return (
    <>
      <Button onClick={() => setIsOpen(true)}>Abrir Modal</Button>
      <Modal isOpen={isOpen} onClose={() => setIsOpen(false)} title="Nuevo Empleado" size="lg">
        <form className="space-y-4">
          <FormField label="Nombre completo" required>
            <Input placeholder="Juan Pérez" required />
          </FormField>
          <FormField label="Email" required>
            <Input type="email" placeholder="juan@clebc.cl" required />
          </FormField>
          <div className="grid grid-cols-2 gap-4">
            <FormField label="Cargo" required>
              <Select options={[
                { value: 'dev', label: 'Desarrollador' },
                { value: 'design', label: 'Diseñador' },
              ]} />
            </FormField>
            <FormField label="Departamento" required>
              <Select options={[
                { value: 'tech', label: 'Tecnología' },
                { value: 'hr', label: 'Recursos Humanos' },
              ]} />
            </FormField>
          </div>
          <Modal.Footer>
            <Button variant="secondary" onClick={() => setIsOpen(false)}>Cancelar</Button>
            <Button variant="primary" type="submit">Crear empleado</Button>
          </Modal.Footer>
        </form>
      </Modal>
    </>
  );
};

export const FormModal = {
  render: () => <ModalFormExample />,
};
```

---

## Accesibilidad (a11y)

### Test Automático

Storybook incluye **@storybook/addon-a11y** que ejecuta **axe-core** automáticamente.

```tsx
// En cada story, el panel "Accessibility" muestra:
// ✅ Violaciones de contraste
// ✅ ARIA labels faltantes
// ✅ Orden de tabulación
// ✅ Roles ARIA incorrectos
// ✅ Focus management
```

### Test Manual en Story

```tsx
export const AccessibilityTest: Story = {
  render: () => (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold">Test de Accesibilidad</h3>
      <Button variant="primary">Botón accesible</Button>
      <Button variant="primary" disabled>Botón deshabilitado</Button>
      <Input label="Email" type="email" placeholder="test@ejemplo.com" />
      <FormField label="Requerido" required error="Campo obligatorio">
        <Input />
      </FormField>
    </div>
  ),
  parameters: {
    a11y: {
      config: {
        rules: [
          { id: 'color-contrast', enabled: true },
          { id: 'label', enabled: true },
        ],
      },
    },
  },
};
```

---

## Testing Visual (Chromatic)

### Configuración

```bash
# Instalar Chromatic
npm install -D chromatic

# Ejecutar
npx chromatic --project-token=<token>
```

### GitHub Actions

```yaml
# .github/workflows/chromatic.yml
name: Chromatic

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  chromatic:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      
      - name: Setup Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      
      - name: Install dependencies
        run: cd frontend && npm ci
      
      - name: Build Storybook
        run: cd frontend && npm run build-storybook
      
      - name: Publish to Chromatic
        uses: chromaui/action@v1
        with:
          projectToken: ${{ secrets.CHROMATIC_PROJECT_TOKEN }}
          buildScriptName: build-storybook
          autoAcceptChanges: main
          onlyChanged: true
```

---

## Scripts y Comandos

### package.json Scripts

```json
{
  "scripts": {
    "storybook": "storybook dev -p 6006",
    "build-storybook": "storybook build",
    "storybook:build": "storybook build -o storybook-static",
    "storybook:serve": "npx serve storybook-static -p 6006",
    "chromatic": "chromatic --project-token=<token>",
    "storybook:test": "test-storybook"
  }
}
```

### Comandos Útiles

```bash
# Desarrollo
npm run storybook              # Abre en http://localhost:6006

# Build estático
npm run build-storybook        # Genera storybook-static/

# Preview build
npm run storybook:serve        # Sirve build estático

# Chromatic (visual testing)
npm run chromatic              # Sube a Chromatic

# Testing
npm run storybook:test         # Ejecuta tests de Storybook (Jest + Testing Library)
```

---

## Buenas Prácticas

### ✅ Do's

```tsx
// Usar argTypes para controles
argTypes: {
  variant: {
    control: 'select',
    options: ['primary', 'secondary', 'outline'],
    description: 'Estilo visual del botón',
  },
}

// Usar fn() para handlers
import { fn } from '@storybook/test';
onClick: fn(),

// Documentar con JSDoc en componente
/** Botón principal para acciones principales */
export const Button = ({ variant = 'primary', ... }) => ...

// Stories descriptivas
export const Primary: Story = {
  args: { variant: 'primary', children: 'Guardar cambios' },
};

// Decoradores para contexto
decorators: [
  (Story) => <div className="p-4"><Story /></div>
]
```

### ❌ Don'ts

```tsx
// ❌ Hardcoded values en args
args: { className: 'px-4 py-2 bg-orange-500' }

// ❌ Sin controles para props importantes
// argTypes faltante para variant, size, etc.

// ❌ Stories duplicadas sin propósito
export const Button1: Story = { args: { children: 'A' } }
export const Button2: Story = { args: { children: 'B' } }

// ❌ Sin documentación
// Falta description en meta.parameters.docs
```

---

## Migración y Mantenimiento

### Actualizar Storybook

```bash
# Ver versión actual
npx storybook@latest version

# Actualizar (major)
npx storybook@latest upgrade

# Ver cambios
npx storybook@latest migrate --dry-run
```

### Migración v7 → v8

```bash
# Cambios principales:
# - Framework: @storybook/react-vite (antes @storybook/react)
# - addon-docs incluido en essentials
# - Nuevos argTypes automáticos
# - test-runner integrado

# Ejecutar migración automática
npx storybook@latest upgrade --yes
```

### Limpieza

```bash
# Limpiar cache
rm -rf node_modules/.cache/storybook

# Rebuild limpio
npm run build-storybook
```

---

## Troubleshooting

### Problemas Comunes

| Problema | Solución |
|----------|----------|
| **Puerto 6006 en uso** | `lsof -i :6006` → `kill -9 <PID>` |
| **Styles no cargan** | Verificar `@import '../src/styles/index.css'` en preview.tsx |
| **Componentes no aparecen** | Verificar `stories` glob en main.ts |
| **Decoradores no funcionan** | Verificar sintaxis decorators array |
| **Controls no aparecen** | Verificar `argTypes` en meta |
| **Docs no generan** | Verificar `tags: ['autodocs']` en meta |

### Debug

```bash
# Verbose logging
DEBUG=storybook* npm run storybook

# Ver configuración final
npx storybook@latest print-config
```

---

## Recursos

- [Storybook Docs](https://storybook.js.org/docs)
- [Storybook for React](https://storybook.js.org/docs/react/get-started/install)
- [Writing Stories](https://storybook.js.org/docs/writing-stories)
- [Addons](https://storybook.js.org/addons)
- [Chromatic](https://www.chromatic.com/)
- [Accessibility Testing](https://storybook.js.org/docs/writing-tests/accessibility-testing)