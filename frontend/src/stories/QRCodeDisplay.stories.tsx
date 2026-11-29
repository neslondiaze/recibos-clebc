import type { Meta, StoryObj } from '@storybook/react';
import { QRCodeDisplay, QRCodeDisplayCompact } from '../components/ui/QRCodeDisplay';

const meta: Meta = {
  title: 'UI/QRCodeDisplay',
  component: QRCodeDisplay,
  tags: ['autodocs'],
  argTypes: {
    size: {
      control: 'number',
      description: 'QR code size in pixels',
    },
    showSecret: {
      control: 'boolean',
      description: 'Show secret key for manual entry',
    },
    label: {
      control: 'text',
      description: 'Label for the QR code section',
    },
    instruction: {
      control: 'text',
      description: 'Instruction text below the QR code',
    },
  },
  parameters: {
    docs: {
      description: {
        component: 'QR Code display component for 2FA setup with secret key fallback.',
      },
    },
  },
};

export default meta;
type Story = StoryObj;

// Mock QR code (base64 encoded 1x1 transparent PNG)
const mockQRCode = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const mockSecret = 'JBSWY3DPEHPK3PXP';

// Default QR code display
export const Default: Story = {
  args: {
    qrCodeBase64: mockQRCode,
    secret: mockSecret,
  },
};

// With custom label
export const CustomLabel: Story = {
  args: {
    qrCodeBase64: mockQRCode,
    secret: mockSecret,
    label: 'Configura tu autenticación',
    instruction: 'Escanea con Google Authenticator, Authy u otra app compatible',
  },
};

// Without secret
export const WithoutSecret: Story = {
  args: {
    qrCodeBase64: mockQRCode,
    secret: mockSecret,
    showSecret: false,
  },
};

// Large size
export const Large: Story = {
  args: {
    qrCodeBase64: mockQRCode,
    secret: mockSecret,
    size: 320,
  },
};

// Small size
export const Small: Story = {
  args: {
    qrCodeBase64: mockQRCode,
    secret: mockSecret,
    size: 180,
  },
};

// Compact variant
export const Compact: Story = {
  render: () => (
    <QRCodeDisplayCompact
      qrCodeBase64={mockQRCode}
      secret={mockSecret}
      size={200}
    />
  ),
};

// Compact with copy callback
export const CompactWithCopy: Story = {
  render: () => (
    <QRCodeDisplayCompact
      qrCodeBase64={mockQRCode}
      secret={mockSecret}
      size={200}
      onSecretCopy={() => alert('Clave copiada al portapapeles')}
    />
  ),
};

// Realistic example with longer secret
export const RealisticSecret: Story = {
  args: {
    qrCodeBase64: mockQRCode,
    secret: 'VERYLONGSECRETKEYTHATWOULDBEREALISTIC',
    label: 'Autenticación de dos factores',
    instruction: 'Abre tu app autenticadora y escanea el código QR o ingresa la clave manualmente',
  },
};

// In a card
export const InCard: Story = {
  render: () => (
    <div className="card" style={{ width: '400px' }}>
      <div className="card-header">
        <h3 className="font-semibold text-clebc-text">Configurar 2FA</h3>
      </div>
      <div className="card-body">
        <QRCodeDisplay
          qrCodeBase64={mockQRCode}
          secret={mockSecret}
          size={256}
          label="Escanea el código"
          instruction="Usa Google Authenticator, Authy, Microsoft Authenticator"
        />
      </div>
      <div className="card-footer">
        <button className="btn btn-primary w-full sm:w-auto">Continuar</button>
      </div>
    </div>
  ),
};

// Setup flow step
export const SetupFlow: Story = {
  render: () => (
    <div className="space-y-6 max-w-md">
      <div className="text-center">
        <div className="w-12 h-12 rounded-full bg-clebc-primary/10 flex items-center justify-center mx-auto mb-4">
          <svg className="w-6 h-6 text-clebc-primary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
          </svg>
        </div>
        <h2 className="text-xl font-bold text-clebc-text">Paso 2 de 3</h2>
        <p className="text-clebc-text-secondary mt-1">Escanea el código QR</p>
      </div>

      <QRCodeDisplay
        qrCodeBase64={mockQRCode}
        secret={mockSecret}
        size={256}
        label="Escanea con tu app"
        instruction="Abre Google Authenticator, Authy o Microsoft Authenticator"
      />

      <div className="p-4 bg-clebc-background rounded-lg border border-clebc-secondary-light/50">
        <p className="text-sm text-clebc-text-secondary text-center">
          ¿No puedes escanear? Ingresa la clave manualmente mostrada arriba.
        </p>
      </div>

      <div className="flex gap-3">
        <button className="btn btn-secondary flex-1">Volver</button>
        <button className="btn btn-primary flex-1">Siguiente: Verificar código</button>
      </div>
    </div>
  ),
};

// Playground
export const Playground: Story = {
  args: {
    qrCodeBase64: mockQRCode,
    secret: mockSecret,
    size: 256,
    showSecret: true,
    label: 'Escanea el código QR',
    instruction: 'Escanea con Google Authenticator, Authy, Microsoft Authenticator u otra app autenticadora',
  },
};