/**
 * Test user fixtures for E2E testing
 * These users should exist in the test database or be created via API
 */

export interface TestUser {
  email: string;
  password: string;
  nombre_completo: string;
  rol: 'admin' | 'rrhh' | 'empleado';
  cedula?: string;
  telefono?: string;
  twoFAEnabled?: boolean;
  backupCodes?: string[];
}

// Base test users - these should be created in the test database
export const testUsers: Record<string, TestUser> = {
  admin: {
    email: 'admin@clebc.gob.ve',
    password: 'Admin123!',
    nombre_completo: 'Administrador Principal',
    rol: 'admin',
    cedula: '12345678',
    telefono: '+58 412 1111111',
    twoFAEnabled: false,
  },
  rrhh: {
    email: 'rrhh@clebc.gob.ve',
    password: 'Rrhh123!',
    nombre_completo: 'Usuario RRHH',
    rol: 'rrhh',
    cedula: '23456789',
    telefono: '+58 412 2222222',
    twoFAEnabled: false,
  },
  empleado: {
    email: 'empleado@clebc.gob.ve',
    password: 'Empleado123!',
    nombre_completo: 'Juan Pérez',
    rol: 'empleado',
    cedula: '34567890',
    telefono: '+58 412 3333333',
    twoFAEnabled: false,
  },
  empleadoWith2FA: {
    email: 'empleado2fa@clebc.gob.ve',
    password: 'Empleado123!',
    nombre_completo: 'María González',
    rol: 'empleado',
    cedula: '45678901',
    telefono: '+58 412 4444444',
    twoFAEnabled: true,
    backupCodes: ['A1B2-C3D4', 'E5F6-G7H8', 'I9J0-K1L2', 'M3N4-O5P6', 'Q7R8-S9T0'],
  },
  newUser: {
    email: 'nuevo@clebc.gob.ve',
    password: 'Nuevo123!',
    nombre_completo: 'Nuevo Usuario Test',
    rol: 'empleado',
    cedula: '56789012',
    telefono: '+58 412 5555555',
    twoFAEnabled: false,
  },
};

// Helper to get user by role
export function getUserByRole(role: TestUser['rol']): TestUser {
  return Object.values(testUsers).find(u => u.rol === role) || testUsers.empleado;
}

// Valid TOTP code generator (for testing with known secret)
// In real tests, use the actual TOTP from the test user's authenticator app
// For CI, we use a known secret that generates predictable codes
export const testTOTPSecret = 'JBSWY3DPEHPK3PXP'; // Base32 for "testsecret"
export const testTOTPCode = '123456'; // Placeholder - in real tests use otplib to generate

// Invalid credentials for negative testing
export const invalidCredentials = {
  wrongPassword: {
    email: 'admin@clebc.gob.ve',
    password: 'WrongPassword123!',
  },
  nonExistentUser: {
    email: 'nonexistent@clebc.gob.ve',
    password: 'Password123!',
  },
  invalidEmail: {
    email: 'not-an-email',
    password: 'Password123!',
  },
  shortPassword: {
    email: 'admin@clebc.gob.ve',
    password: '123',
  },
};

// Registration test data
export const registrationData = {
  valid: {
    nombre_completo: 'Usuario de Prueba',
    email: 'test.registro@clebc.gob.ve',
    cedula: '99999999',
    telefono: '+58 412 9999999',
    password: 'TestPassword123!',
    confirmPassword: 'TestPassword123!',
  },
  invalid: {
    shortNombre: {
      nombre_completo: 'A',
      email: 'test@clebc.gob.ve',
      password: 'Test123!',
      confirmPassword: 'Test123!',
    },
    invalidEmail: {
      nombre_completo: 'Test User',
      email: 'invalid-email',
      password: 'Test123!',
      confirmPassword: 'Test123!',
    },
    invalidCedula: {
      nombre_completo: 'Test User',
      email: 'test@clebc.gob.ve',
      cedula: '123',
      password: 'Test123!',
      confirmPassword: 'Test123!',
    },
    shortPassword: {
      nombre_completo: 'Test User',
      email: 'test@clebc.gob.ve',
      password: '123',
      confirmPassword: '123',
    },
    mismatchPassword: {
      nombre_completo: 'Test User',
      email: 'test@clebc.gob.ve',
      password: 'Test123!',
      confirmPassword: 'Different123!',
    },
  },
};

// Portal test data
export const portalTestData = {
  periodos: [
    { id: 1, nombre: 'Enero 2025 - Quincena 1' },
    { id: 2, nombre: 'Enero 2025 - Quincena 2' },
    { id: 3, nombre: 'Febrero 2025 - Quincena 1' },
  ],
  recibos: [
    {
      id: 1,
      periodo_nombre: 'Enero 2025 - Quincena 1',
      fecha_emision: '2025-01-15',
      neto_a_cobrar: 1500000,
      estado: 'entregado',
      archivo_pdf_path: '/storage/recibos/1.pdf',
    },
    {
      id: 2,
      periodo_nombre: 'Enero 2025 - Quincena 2',
      fecha_emision: '2025-01-31',
      neto_a_cobrar: 1500000,
      estado: 'generado',
      archivo_pdf_path: '/storage/recibos/2.pdf',
    },
  ],
};

// Admin test data
export const adminTestData = {
  usuarios: [
    {
      id: 1,
      email: 'admin@clebc.gob.ve',
      nombre_completo: 'Administrador Principal',
      cedula: '12345678',
      rol: 'admin',
      activo: true,
      two_fa_enabled: false,
      ultimo_acceso: '2025-01-15T10:30:00',
      creado_en: '2024-01-01T00:00:00',
    },
    {
      id: 2,
      email: 'rrhh@clebc.gob.ve',
      nombre_completo: 'Usuario RRHH',
      cedula: '23456789',
      rol: 'rrhh',
      activo: true,
      two_fa_enabled: true,
      ultimo_acceso: '2025-01-14T15:45:00',
      creado_en: '2024-01-02T00:00:00',
    },
    {
      id: 3,
      email: 'empleado@clebc.gob.ve',
      nombre_completo: 'Juan Pérez',
      cedula: '34567890',
      rol: 'empleado',
      activo: true,
      two_fa_enabled: false,
      ultimo_acceso: '2025-01-15T08:00:00',
      creado_en: '2024-01-03T00:00:00',
    },
    {
      id: 4,
      email: 'inactivo@clebc.gob.ve',
      nombre_completo: 'Usuario Inactivo',
      cedula: '44444444',
      rol: 'empleado',
      activo: false,
      two_fa_enabled: false,
      ultimo_acceso: '2024-12-01T00:00:00',
      creado_en: '2024-02-01T00:00:00',
    },
  ],
  auditoria: [
    {
      id: 1,
      usuario_id: 1,
      usuario_email: 'admin@clebc.gob.ve',
      accion: 'LOGIN',
      entidad: 'usuarios',
      entidad_id: 1,
      detalle: 'Inicio de sesión exitoso',
      ip_origen: '192.168.1.100',
      user_agent: 'Mozilla/5.0...',
      creado_en: '2025-01-15T10:30:00',
    },
    {
      id: 2,
      usuario_id: 2,
      usuario_email: 'rrhh@clebc.gob.ve',
      accion: 'CREATE_EMPLEADO',
      entidad: 'empleados',
      entidad_id: 5,
      detalle: 'Creado empleado nuevo',
      ip_origen: '192.168.1.101',
      user_agent: 'Mozilla/5.0...',
      creado_en: '2025-01-15T11:00:00',
    },
  ],
  stats: {
    total_usuarios: 10,
    empleados_activos: 8,
    recibos_generados: 150,
    cargas_procesadas: 5,
    usuarios_por_rol: { admin: 2, rrhh: 3, empleado: 5 },
    logins_24h: 25,
    logins_fallidos_24h: 3,
    verificaciones_2fa_24h: 18,
    periodos_abiertos: 1,
    periodos_procesando: 0,
    periodos_cerrados: 10,
  },
};

// Breakpoints for responsive testing
export const breakpoints = {
  mobile: 375,
  tablet: 768,
  desktop: 1280,
  largeDesktop: 1440,
};

// Viewport configurations
export const viewports = {
  mobile: { width: 375, height: 667 },
  mobileLandscape: { width: 667, height: 375 },
  tablet: { width: 768, height: 1024 },
  desktop: { width: 1280, height: 720 },
  largeDesktop: { width: 1440, height: 900 },
  // Custom sizes for specific tests
  smallMobile: { width: 320, height: 568 },
  ipadMini: { width: 768, height: 1024 },
  ipadPro: { width: 1024, height: 1366 },
};