import type { Meta, StoryObj } from '@storybook/react';
import { fn } from '@storybook/test';

const meta: Meta = {
  title: 'UI/Input',
  tags: ['autodocs'],
  argTypes: {
    type: {
      control: 'select',
      options: ['text', 'email', 'password', 'number', 'tel', 'url', 'date'],
      description: 'Input type',
    },
    size: {
      control: 'select',
      options: ['sm', 'md', 'lg'],
      description: 'Input size',
    },
    disabled: {
      control: 'boolean',
      description: 'Whether the input is disabled',
    },
    required: {
      control: 'boolean',
      description: 'Whether the input is required',
    },
    error: {
      control: 'text',
      description: 'Error message to display',
    },
    helperText: {
      control: 'text',
      description: 'Helper text below input',
    },
    placeholder: {
      control: 'text',
      description: 'Placeholder text',
    },
    label: {
      control: 'text',
      description: 'Label text',
    },
    value: {
      control: 'text',
      description: 'Input value',
    },
    onChange: { action: 'changed' },
    onBlur: { action: 'blurred' },
    onFocus: { action: 'focused' },
  },
  parameters: {
    docs: {
      description: {
        component: 'Form input component with label, error states, helper text, and multiple sizes.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

// Default input
export const Default: Story = {
  args: {
    label: 'Email',
    placeholder: 'usuario@ejemplo.com',
    type: 'email',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};

// With helper text
export const WithHelperText: Story = {
  args: {
    label: 'Contraseña',
    type: 'password',
    placeholder: '********',
    helperText: 'Mínimo 8 caracteres con mayúscula, número y símbolo',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};

// With error
export const WithError: Story = {
  args: {
    label: 'Email',
    type: 'email',
    placeholder: 'usuario@ejemplo.com',
    value: 'invalid-email',
    error: 'Formato de email inválido',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};

// Required field
export const Required: Story = {
  args: {
    label: 'Nombre completo *',
    placeholder: 'Juan Pérez',
    required: true,
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};

// Disabled
export const Disabled: Story = {
  args: {
    label: 'Campo deshabilitado',
    placeholder: 'No editable',
    disabled: true,
    value: 'Valor fijo',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};

// Small size
export const Small: Story = {
  args: {
    label: 'Input pequeño',
    placeholder: 'Tamaño sm',
    size: 'sm',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};

// Large size
export const Large: Story = {
  args: {
    label: 'Input grande',
    placeholder: 'Tamaño lg',
    size: 'lg',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};

// Number input
export const Number: Story = {
  args: {
    label: 'Cantidad',
    type: 'number',
    placeholder: '0',
    helperText: 'Solo números',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};

// Date input
export const Date: Story = {
  args: {
    label: 'Fecha',
    type: 'date',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};

// Without label
export const WithoutLabel: Story = {
  args: {
    placeholder: 'Buscar...',
    size: 'md',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
  decorators: [
    (Story) => (
      <div className="w-64">
        <Story />
      </div>
    ),
  ],
};

// Form example
export const FormExample: Story = {
  render: () => (
    <form className="space-y-4 max-w-md">
      <div className="space-y-1.5">
        <label className="label">Nombre completo</label>
        <input
          type="text"
          className="input"
          placeholder="Juan Pérez"
          required
        />
      </div>
      <div className="space-y-1.5">
        <label className="label">Email</label>
        <input
          type="email"
          className="input"
          placeholder="juan@ejemplo.com"
          required
        />
      </div>
      <div className="space-y-1.5">
        <label className="label">Contraseña</label>
        <input
          type="password"
          className="input"
          placeholder="********"
        />
        <p className="text-xs text-clebc-text-secondary">Mínimo 8 caracteres</p>
      </div>
      <button type="submit" className="btn btn-primary w-full">Registrarse</button>
    </form>
  ),
};

// Playground
export const Playground: Story = {
  args: {
    label: 'Etiqueta',
    placeholder: 'Placeholder',
    type: 'text',
    size: 'md',
    disabled: false,
    required: false,
    error: '',
    helperText: '',
    value: '',
    onChange: fn(),
    onBlur: fn(),
    onFocus: fn(),
  },
};