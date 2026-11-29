import type { Meta, StoryObj } from '@storybook/react';
import { fn } from '@storybook/test';

const meta: Meta = {
  title: 'UI/Button',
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
    fullWidth: {
      control: 'boolean',
      description: 'Make button full width',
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
type Story = StoryObj;

// Primary button
export const Primary: Story = {
  args: {
    variant: 'primary',
    children: 'Botón principal',
    onClick: fn(),
  },
};

// Secondary button
export const Secondary: Story = {
  args: {
    variant: 'secondary',
    children: 'Botón secundario',
    onClick: fn(),
  },
};

// Outline button
export const Outline: Story = {
  args: {
    variant: 'outline',
    children: 'Botón outline',
    onClick: fn(),
  },
};

// Ghost button
export const Ghost: Story = {
  args: {
    variant: 'ghost',
    children: 'Botón ghost',
    onClick: fn(),
  },
};

// Danger button
export const Danger: Story = {
  args: {
    variant: 'danger',
    children: 'Botón peligro',
    onClick: fn(),
  },
};

// Small size
export const Small: Story = {
  args: {
    variant: 'primary',
    size: 'sm',
    children: 'Pequeño',
    onClick: fn(),
  },
};

// Large size
export const Large: Story = {
  args: {
    variant: 'primary',
    size: 'lg',
    children: 'Grande',
    onClick: fn(),
  },
};

// Disabled state
export const Disabled: Story = {
  args: {
    variant: 'primary',
    disabled: true,
    children: 'Deshabilitado',
    onClick: fn(),
  },
};

// Loading state
export const Loading: Story = {
  args: {
    variant: 'primary',
    loading: true,
    children: 'Cargando...',
    onClick: fn(),
  },
};

// Full width
export const FullWidth: Story = {
  args: {
    variant: 'primary',
    fullWidth: true,
    children: 'Ancho completo',
    onClick: fn(),
  },
  decorators: [
    (Story) => (
      <div style={{ width: '300px' }}>
        <Story />
      </div>
    ),
  ],
};

// With icon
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
    onClick: fn(),
  },
};

// All variants showcase
export const AllVariants: Story = {
  render: () => (
    <div className="flex flex-wrap gap-4">
      <button className="btn btn-primary">Primary</button>
      <button className="btn btn-secondary">Secondary</button>
      <button className="btn btn-outline">Outline</button>
      <button className="btn btn-ghost">Ghost</button>
      <button className="btn btn-danger">Danger</button>
    </div>
  ),
};

// All sizes showcase
export const AllSizes: Story = {
  render: () => (
    <div className="flex items-center gap-4">
      <button className="btn btn-primary btn-sm">Small</button>
      <button className="btn btn-primary">Medium</button>
      <button className="btn btn-primary btn-lg">Large</button>
    </div>
  ),
};

// Interactive playground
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