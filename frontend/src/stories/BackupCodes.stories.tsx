import type { Meta, StoryObj } from '@storybook/react';
import { BackupCodes, BackupCodesCompact } from '../components/ui/BackupCodes';

const meta: Meta = {
  title: 'UI/BackupCodes',
  component: BackupCodes,
  tags: ['autodocs'],
  argTypes: {
    copyable: {
      control: 'boolean',
      description: 'Allow copying individual codes',
    },
    showDownload: {
      control: 'boolean',
      description: 'Show download button',
    },
    columns: {
      control: 'object',
      description: 'Grid columns per breakpoint',
    },
  },
  parameters: {
    docs: {
      description: {
        component: 'Backup codes display for 2FA recovery with copy and download functionality.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

const mockCodes = [
  'A1B2-C3D4',
  'E5F6-G7H8',
  'I9J0-K1L2',
  'M3N4-O5P6',
  'Q7R8-S9T0',
  'U1V2-W3X4',
  'Y5Z6-A7B8',
  'C9D0-E1F2',
  'G3H4-I5J6',
  'K7L8-M9N0',
];

// Default backup codes
export const Default: Story = {
  args: {
    codes: mockCodes,
  },
};

// With custom title and warning
export const CustomMessages: Story = {
  args: {
    codes: mockCodes,
    title: 'Códigos de recuperación',
    warning: 'IMPORTANTE: Guarda estos códigos en un lugar seguro. Cada código solo se puede usar una vez. Si pierdes acceso a tu app autenticadora, usa uno de estos códigos para recuperar tu cuenta.',
  },
};

// Without download button
export const WithoutDownload: Story = {
  args: {
    codes: mockCodes,
    showDownload: false,
  },
};

// Non-copyable (view only)
export const ViewOnly: Story = {
  args: {
    codes: mockCodes,
    copyable: false,
    showDownload: false,
  },
};

// Custom columns
export const CustomColumns: Story = {
  args: {
    codes: mockCodes,
    columns: {
      base: 1,
      sm: 2,
      md: 3,
      lg: 4,
    },
  },
};

// Fewer codes
export const FewCodes: Story = {
  args: {
    codes: mockCodes.slice(0, 4),
  },
};

// More codes
export const ManyCodes: Story = {
  args: {
    codes: Array.from({ length: 20 }, (_, i) => `${String(i + 1).padStart(2, '0')}${String.fromCharCode(65 + (i % 26))}${String.fromCharCode(65 + ((i + 5) % 26))}-${String.fromCharCode(65 + ((i + 10) % 26))}${String.fromCharCode(65 + ((i + 15) % 26))}`),
  },
};

// In a card
export const InCard: Story = {
  render: () => (
    <div className="card" style={{ width: '500px' }}>
      <div className="card-header">
        <h3 className="font-semibold text-clebc-text flex items-center gap-2">
          <svg className="w-5 h-5 text-clebc-primary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
          </svg>
          Códigos de respaldo 2FA
        </h3>
      </div>
      <div className="card-body p-0">
        <BackupCodes
          codes={mockCodes}
          title="Códigos de respaldo"
          warning="Guarda estos códigos en un lugar seguro. Cada código solo funciona una vez."
          showDownload={true}
          downloadFilename="codigos-respaldo-clebc.txt"
        />
      </div>
    </div>
  ),
};

// Compact variant
export const Compact: Story = {
  render: () => (
    <BackupCodesCompact
      codes={mockCodes}
      maxVisible={8}
    />
  ),
};

// Compact with some copied
export const CompactWithCopied: Story = {
  render: () => (
    <BackupCodesCompact
      codes={mockCodes}
      copiedIndices={new Set([0, 2, 5])}
      maxVisible={8}
    />
  ),
};

// Compact with copy callback
export const CompactWithCopy: Story = {
  render: () => (
    <BackupCodesCompact
      codes={mockCodes}
      onCopy={(code, index) => console.log(`Copied code ${index}: ${code}`)}
      maxVisible={10}
    />
  ),
};

// Setup completion flow
export const SetupComplete: Story = {
  render: () => (
    <div className="space-y-6 max-w-md">
      <div className="text-center">
        <div className="w-16 h-16 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-4">
          <svg className="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <h2 className="text-xl font-bold text-clebc-text">¡2FA configurado!</h2>
        <p className="text-clebc-text-secondary mt-1">Tu autenticación de dos factores está activa</p>
      </div>

      <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg">
        <p className="text-sm text-amber-800">
          <strong>Importante:</strong> Guarda tus códigos de respaldo ahora. No podrás verlos de nuevo.
        </p>
      </div>

      <BackupCodes
        codes={mockCodes}
        title="Tus códigos de respaldo"
        warning="Cada código funciona una vez. Guárdalos en un lugar seguro (gestor de contraseñas, papel, etc.)"
        showDownload={true}
        downloadFilename="codigos-2fa-clebc.txt"
      />

      <div className="flex gap-3">
        <button className="btn btn-secondary flex-1">Copiar todos</button>
        <button className="btn btn-primary flex-1">He guardado los códigos</button>
      </div>
    </div>
  ),
};

// Print-friendly layout
export const PrintLayout: Story = {
  render: () => (
    <div className="max-w-md mx-auto p-6 print:bg-white">
      <div className="text-center mb-6">
        <h1 className="text-2xl font-bold text-clebc-text">CLEBC - Códigos de respaldo 2FA</h1>
        <p className="text-clebc-text-secondary mt-1">Generados el: 15/01/2025</p>
      </div>

      <div className="mb-6 p-4 bg-amber-50 border border-amber-200 rounded-lg">
        <p className="text-sm text-amber-800">
          <strong>⚠ IMPORTANTE:</strong> Cada código solo funciona una vez. Guarda esta hoja en un lugar seguro.
        </p>
      </div>

      <BackupCodes
        codes={mockCodes}
        columns={{ base: 2, sm: 3, md: 4, lg: 5 }}
        showDownload={false}
      />

      <div className="mt-6 pt-4 border-t border-clebc-secondary-light/50 text-center text-xs text-clebc-text-secondary">
        <p>Sistema de Recibos CLEBC</p>
        <p>No compartas estos códigos con nadie</p>
      </div>
    </div>
  ),
};

// Playground
export const Playground: Story = {
  args: {
    codes: mockCodes,
    title: 'Códigos de respaldo',
    warning: 'Guarda estos códigos en un lugar seguro. Cada código solo funciona una vez.',
    copyable: true,
    showDownload: true,
    downloadFilename: 'codigos-respaldo-2fa.txt',
    columns: { base: 2, sm: 3, md: 4, lg: 5 },
  },
};