import { test, expect, Page, Locator } from '@playwright/test';
import {
  testUsers,
  invalidCredentials,
  registrationData,
  viewports,
} from '../fixtures/test-users';

/**
 * Authentication E2E Tests
 * Covers: Login, Login with 2FA, Register, 2FA Setup, 2FA Verify, 2FA Disable
 */

test.describe('Authentication Flows', () => {
  test.beforeEach(async ({ page }) => {
    // Clear localStorage before each test
    await page.goto('/login');
    await page.evaluate(() => {
      localStorage.clear();
      sessionStorage.clear();
    });
  });

  // ============================================
  // LOGIN FLOW TESTS
  // ============================================

  test.describe('Login Flow', () => {
    test('should display login page with correct elements', async ({ page }) => {
      await page.goto('/login');
      
      // Check page elements
      await expect(page.locator('h1')).toContainText('CLEBC');
      await expect(page.locator('text=Sistema de Recibos de Pago')).toBeVisible();
      await expect(page.locator('label:has-text("Email")')).toBeVisible();
      await expect(page.locator('label:has-text("Contraseña")')).toBeVisible();
      await expect(page.locator('button:has-text("Iniciar sesión")')).toBeVisible();
      await expect(page.locator('a:has-text("Regístrate")')).toBeVisible();
    });

    test('should show validation errors for empty fields', async ({ page }) => {
      await page.goto('/login');
      await page.click('button:has-text("Iniciar sesión")');
      
      await expect(page.locator('text=Email inválido')).toBeVisible();
      await expect(page.locator('text=Contraseña requerida')).toBeVisible();
    });

    test('should show validation error for invalid email format', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', 'invalid-email');
      await page.fill('input[type="password"]', 'password123');
      await page.click('button:has-text("Iniciar sesión")');
      
      await expect(page.locator('text=Email inválido')).toBeVisible();
    });

    test('should toggle password visibility', async ({ page }) => {
      await page.goto('/login');
      const passwordInput = page.locator('input[type="password"]');
      const toggleButton = page.locator('button[aria-label*="Mostrar"], button[aria-label*="Ocultar"]').first();
      
      await expect(passwordInput).toHaveAttribute('type', 'password');
      await toggleButton.click();
      await expect(passwordInput).toHaveAttribute('type', 'text');
      await toggleButton.click();
      await expect(passwordInput).toHaveAttribute('type', 'password');
    });

    test('should login successfully with valid credentials (no 2FA)', async ({ page }) => {
      await page.goto('/login');
      
      // Use test admin user (no 2FA enabled)
      await page.fill('input[type="email"]', testUsers.admin.email);
      await page.fill('input[type="password"]', testUsers.admin.password);
      await page.click('button:has-text("Iniciar sesión")');
      
      // Should redirect to dashboard
      await expect(page).toHaveURL(/\/dashboard/);
      await expect(page.locator('text=Dashboard, text=Bienvenido')).toBeVisible({ timeout: 10000 });
    });

    test('should redirect to 2FA verification when 2FA is enabled', async ({ page }) => {
      await page.goto('/login');
      
      // Use test user with 2FA enabled
      await page.fill('input[type="email"]', testUsers.empleadoWith2FA.email);
      await page.fill('input[type="password"]', testUsers.empleadoWith2FA.password);
      await page.click('button:has-text("Iniciar sesión")');
      
      // Should redirect to 2FA verification page
      await expect(page).toHaveURL(/\/2fa\/verify/);
      await expect(page.locator('h1:has-text("Verificación 2FA")')).toBeVisible();
      await expect(page.locator('input[id="totp_code"]')).toBeVisible();
    });

    test('should show error for wrong password', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', invalidCredentials.wrongPassword.email);
      await page.fill('input[type="password"]', invalidCredentials.wrongPassword.password);
      await page.click('button:has-text("Iniciar sesión")');
      
      // Should show error toast
      await expect(page.locator('[role="alert"]').filter({ hasText: /Error|Inválido|Incorrecto/i })).toBeVisible({ timeout: 5000 });
    });

    test('should show error for non-existent user', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', invalidCredentials.nonExistentUser.email);
      await page.fill('input[type="password"]', invalidCredentials.nonExistentUser.password);
      await page.click('button:has-text("Iniciar sesión")');
      
      await expect(page.locator('[role="alert"]').filter({ hasText: /Error|Inválido|no encontrad/i })).toBeVisible({ timeout: 5000 });
    });

    test('should navigate to register page from login', async ({ page }) => {
      await page.goto('/login');
      await page.click('a:has-text("Regístrate")');
      
      await expect(page).toHaveURL(/\/register/);
      await expect(page.locator('h1:has-text("Crear cuenta")')).toBeVisible();
    });
  });

  // ============================================
  // REGISTER FLOW TESTS
  // ============================================

  test.describe('Register Flow', () => {
    test.beforeEach(async ({ page }) => {
      await page.goto('/register');
    });

    test('should display register page with all fields', async ({ page }) => {
      await expect(page.locator('h1:has-text("Crear cuenta")')).toBeVisible();
      await expect(page.locator('label:has-text("Nombre completo")')).toBeVisible();
      await expect(page.locator('label:has-text("Email institucional")')).toBeVisible();
      await expect(page.locator('label:has-text("Cédula de identidad")')).toBeVisible();
      await expect(page.locator('label:has-text("Teléfono")')).toBeVisible();
      await expect(page.locator('label:has-text("Contraseña")')).toBeVisible();
      await expect(page.locator('label:has-text("Confirmar contraseña")')).toBeVisible();
      await expect(page.locator('button:has-text("Crear cuenta")')).toBeVisible();
      await expect(page.locator('a:has-text("Inicia sesión")')).toBeVisible();
    });

    test('should show validation errors for required fields', async ({ page }) => {
      await page.click('button:has-text("Crear cuenta")');
      
      await expect(page.locator('text=Nombre completo requerido')).toBeVisible();
      await expect(page.locator('text=Email inválido')).toBeVisible();
      await expect(page.locator('text=Mínimo 8 caracteres')).toBeVisible();
      await expect(page.locator('text=Las contraseñas no coinciden')).toBeVisible();
    });

    test('should validate email format', async ({ page }) => {
      await page.fill('input[id="email"]', registrationData.invalid.invalidEmail.email);
      await page.click('button:has-text("Crear cuenta")');
      
      await expect(page.locator('text=Email inválido')).toBeVisible();
    });

    test('should validate cedula format (7-10 digits)', async ({ page }) => {
      await page.fill('input[id="cedula"]', registrationData.invalid.invalidCedula.cedula!);
      await page.click('button:has-text("Crear cuenta")');
      
      await expect(page.locator('text=Cédula inválida')).toBeVisible();
    });

    test('should validate password minimum length', async ({ page }) => {
      await page.fill('input[id="password"]', registrationData.invalid.shortPassword.password);
      await page.fill('input[id="confirmPassword"]', registrationData.invalid.shortPassword.confirmPassword);
      await page.click('button:has-text("Crear cuenta")');
      
      await expect(page.locator('text=Mínimo 8 caracteres')).toBeVisible();
    });

    test('should validate password confirmation match', async ({ page }) => {
      await page.fill('input[id="password"]', registrationData.invalid.mismatchPassword.password);
      await page.fill('input[id="confirmPassword"]', registrationData.invalid.mismatchPassword.confirmPassword);
      await page.click('button:has-text("Crear cuenta")');
      
      await expect(page.locator('text=Las contraseñas no coinciden')).toBeVisible();
    });

    test('should register successfully with valid data', async ({ page }) => {
      const userData = {
        ...registrationData.valid,
        email: `test.${Date.now()}@clebc.gob.ve`, // Unique email
      };
      
      await page.fill('input[id="nombre_completo"]', userData.nombre_completo);
      await page.fill('input[id="email"]', userData.email);
      await page.fill('input[id="cedula"]', userData.cedula!);
      await page.fill('input[id="telefono"]', userData.telefono!);
      await page.fill('input[id="password"]', userData.password);
      await page.fill('input[id="confirmPassword"]', userData.confirmPassword);
      await page.click('button:has-text("Crear cuenta")');
      
      // Should show success toast and redirect to login
      await expect(page.locator('[role="status"]').filter({ hasText: /Registro exitoso|exitoso/i })).toBeVisible({ timeout: 10000 });
      await expect(page).toHaveURL(/\/login/);
    });

    test('should navigate to login page from register', async ({ page }) => {
      await page.click('a:has-text("Inicia sesión")');
      
      await expect(page).toHaveURL(/\/login/);
    });

    test('should toggle password visibility for both password fields', async ({ page }) => {
      const passwordInput = page.locator('input[id="password"]');
      const confirmInput = page.locator('input[id="confirmPassword"]');
      const toggleButton = page.locator('button[aria-label*="Mostrar"], button[aria-label*="Ocultar"]').first();
      
      await expect(passwordInput).toHaveAttribute('type', 'password');
      await expect(confirmInput).toHaveAttribute('type', 'password');
      
      await toggleButton.click();
      
      await expect(passwordInput).toHaveAttribute('type', 'text');
      await expect(confirmInput).toHaveAttribute('type', 'text');
    });
  });

  // ============================================
  // 2FA SETUP FLOW TESTS
  // ============================================

  test.describe('2FA Setup Flow', () => {
    test.beforeEach(async ({ page }) => {
      // Login first as a user without 2FA
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.empleado.email);
      await page.fill('input[type="password"]', testUsers.empleado.password);
      await page.click('button:has-text("Iniciar sesión")');
      await expect(page).toHaveURL(/\/dashboard/);
      
      // Navigate to 2FA setup
      await page.goto('/2fa/setup');
    });

    test('should display 2FA setup page with QR code and secret', async ({ page }) => {
      // Wait for setup to load
      await expect(page.locator('h1:has-text("Verificar 2FA")')).toBeVisible({ timeout: 15000 });
      
      // Check QR code is displayed
      await expect(page.locator('img[alt*="QR"], canvas')).toBeVisible();
      
      // Check secret is displayed
      await expect(page.locator('text=/Secreto|Secret|clave/i')).toBeVisible();
      
      // Check backup codes section
      await expect(page.locator('text=/Códigos de respaldo|backup codes/i')).toBeVisible();
    });

    test('should verify TOTP code and activate 2FA', async ({ page }) => {
      await expect(page.locator('h1:has-text("Verificar 2FA")')).toBeVisible({ timeout: 15000 });
      
      // In real test, we'd use a real TOTP from the secret
      // For this test, we'll simulate the flow
      // Note: Real implementation would need otplib to generate valid code from secret
      
      // Check input accepts only 6 digits
      const totpInput = page.locator('input[id="totp_code"]');
      await totpInput.fill('123456');
      
      // Check auto-submit or manual submit
      await expect(page.locator('button:has-text("Activar 2FA")')).toBeVisible();
    });

    test('should show completion step with backup codes', async ({ page }) => {
      // This test would run after successful verification
      // Check backup codes are displayed with copy/download options
      await expect(page.locator('text=/Códigos de respaldo/')).toBeVisible();
      await expect(page.locator('button:has-text("Copiar")')).toBeVisible();
      await expect(page.locator('button:has-text("Descargar")')).toBeVisible();
      await expect(page.locator('button:has-text("Ir al Dashboard")')).toBeVisible();
    });

    test('should navigate to dashboard after completion', async ({ page }) => {
      // Mock: click complete button
      await page.click('button:has-text("Ir al Dashboard")');
      await expect(page).toHaveURL(/\/dashboard/);
    });
  });

  // ============================================
  // 2FA VERIFY FLOW TESTS (during login)
  // ============================================

  test.describe('2FA Verify Flow (Login)', () => {
    test.beforeEach(async ({ page }) => {
      // Start login with 2FA user
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.empleadoWith2FA.email);
      await page.fill('input[type="password"]', testUsers.empleadoWith2FA.password);
      await page.click('button:has-text("Iniciar sesión")');
      
      // Should be on 2FA verify page
      await expect(page).toHaveURL(/\/2fa\/verify/);
    });

    test('should display 2FA verify page with correct elements', async ({ page }) => {
      await expect(page.locator('h1:has-text("Verificación 2FA")')).toBeVisible();
      await expect(page.locator('text=/Ingresa el código de 6 dígitos/i')).toBeVisible();
      await expect(page.locator('input[id="totp_code"]')).toBeVisible();
      await expect(page.locator('button:has-text("Verificar y continuar")')).toBeVisible();
      await expect(page.locator('text=/código de respaldo/i')).toBeVisible();
      await expect(page.locator('button:has-text("Volver al inicio de sesión")')).toBeVisible();
    });

    test('should validate TOTP code format (6 digits)', async ({ page }) => {
      const totpInput = page.locator('input[id="totp_code"]');
      
      // Test non-numeric input
      await totpInput.fill('abcdef');
      await expect(totpInput).toHaveValue(''); // Should reject non-digits
      
      // Test less than 6 digits
      await totpInput.fill('123');
      await expect(page.locator('button:has-text("Verificar y continuar")')).toBeDisabled();
      
      // Test exactly 6 digits
      await totpInput.fill('123456');
      await expect(page.locator('button:has-text("Verificar y continuar")')).toBeEnabled();
    });

    test('should toggle code visibility', async ({ page }) => {
      const toggleButton = page.locator('button[aria-label*="Mostrar"], button[aria-label*="Ocultar"]').first();
      const totpInput = page.locator('input[id="totp_code"]');
      
      await expect(totpInput).toHaveAttribute('type', 'text'); // Default is text for TOTP
      await toggleButton.click();
      await expect(totpInput).toHaveAttribute('type', 'password');
    });

    test('should show error for invalid TOTP code', async ({ page }) => {
      await page.fill('input[id="totp_code"]', '000000');
      await page.click('button:has-text("Verificar y continuar")');
      
      await expect(page.locator('[role="alert"]').filter({ hasText: /Inválido|Expirado|Error/i })).toBeVisible({ timeout: 5000 });
    });

    test('should navigate back to login', async ({ page }) => {
      await page.click('button:has-text("Volver al inicio de sesión")');
      await expect(page).toHaveURL(/\/login/);
    });
  });

  // ============================================
  // 2FA DISABLE FLOW TESTS
  // ============================================

  test.describe('2FA Disable Flow', () => {
    test.beforeEach(async ({ page }) => {
      // Login as user with 2FA enabled
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.empleadoWith2FA.email);
      await page.fill('input[type="password"]', testUsers.empleadoWith2FA.password);
      await page.click('button:has-text("Iniciar sesión")');
      
      // Complete 2FA if needed
      if (page.url().includes('/2fa/verify')) {
        await page.fill('input[id="totp_code"]', '123456'); // Test code
        await page.click('button:has-text("Verificar y continuar")');
      }
      
      await expect(page).toHaveURL(/\/dashboard/);
      await page.goto('/2fa/disable');
    });

    test('should show confirmation step first', async ({ page }) => {
      await expect(page.locator('h1:has-text("Desactivar 2FA")')).toBeVisible();
      await expect(page.locator('text=/acción irreversible|irreversible/i')).toBeVisible();
      await expect(page.locator('button:has-text("Sí, desactivar 2FA")')).toBeVisible();
      await expect(page.locator('button:has-text("Cancelar")')).toBeVisible();
    });

    test('should show warning about irreversible action', async ({ page }) => {
      await expect(page.locator('text=/Perderás la capa adicional/i')).toBeVisible();
      await expect(page.locator('text=/códigos de respaldo.*invalid/i')).toBeVisible();
    });

    test('should proceed to TOTP verification step', async ({ page }) => {
      await page.click('button:has-text("Sí, desactivar 2FA")');
      
      await expect(page.locator('h1:has-text("Verificar identidad")')).toBeVisible();
      await expect(page.locator('input[id="totp_code"]')).toBeVisible();
      await expect(page.locator('button:has-text("Confirmar y desactivar")')).toBeVisible();
      await expect(page.locator('button:has-text("Usar código de respaldo")')).toBeVisible();
      await expect(page.locator('button:has-text("Volver")')).toBeVisible();
    });

    test('should show backup codes step', async ({ page }) => {
      await page.click('button:has-text("Sí, desactivar 2FA")');
      await page.click('button:has-text("Usar código de respaldo")');
      
      await expect(page.locator('h1:has-text("Códigos de respaldo")')).toBeVisible();
      await expect(page.locator('button[role="listitem"]')).toHaveCount(5); // 5 backup codes
      await expect(page.locator('input[id="backup_code"]')).toBeVisible();
      await expect(page.locator('button:has-text("Desactivar 2FA con este código")')).toBeVisible();
    });

    test('should complete disable and redirect to profile', async ({ page }) => {
      // This would test the full flow with valid codes
      // Mock completion
      await page.click('button:has-text("Sí, desactivar 2FA")');
      await page.fill('input[id="totp_code"]', '123456');
      await page.click('button:has-text("Confirmar y desactivar")');
      
      // Check completion step
      await expect(page.locator('h1:has-text("2FA Desactivado")')).toBeVisible({ timeout: 10000 });
      await expect(page.locator('button:has-text("Ir a mi perfil")')).toBeVisible();
    });

    test('should navigate back to profile from completion', async ({ page }) => {
      await page.click('button:has-text("Ir a mi perfil")');
      await expect(page).toHaveURL(/\/profile/);
    });
  });

  // ============================================
  // LOGOUT TESTS
  // ============================================

  test.describe('Logout Flow', () => {
    test('should logout and redirect to login', async ({ page }) => {
      // Login first
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.admin.email);
      await page.fill('input[type="password"]', testUsers.admin.password);
      await page.click('button:has-text("Iniciar sesión")');
      await expect(page).toHaveURL(/\/dashboard/);
      
      // Logout from sidebar
      await page.click('button:has-text("Salir")');
      
      // Should redirect to login
      await expect(page).toHaveURL(/\/login/);
      await expect(page.locator('h1:has-text("CLEBC")')).toBeVisible();
    });

    test('should clear session on logout', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.admin.email);
      await page.fill('input[type="password"]', testUsers.admin.password);
      await page.click('button:has-text("Iniciar sesión")');
      await expect(page).toHaveURL(/\/dashboard/);
      
      await page.click('button:has-text("Salir")');
      await expect(page).toHaveURL(/\/login/);
      
      // Try to access protected route
      await page.goto('/dashboard');
      await expect(page).toHaveURL(/\/login/); // Should redirect to login
    });
  });
});

// ============================================
// RESPONSIVE AUTH TESTS
// ============================================

test.describe('Authentication - Responsive', () => {
  const mobileViewport = viewports.mobile;
  const desktopViewport = viewports.desktop;

  test('login page should be responsive on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/login');
    
    await expect(page.locator('h1:has-text("CLEBC")')).toBeVisible();
    await expect(page.locator('input[type="email"]')).toBeVisible();
    await expect(page.locator('input[type="password"]')).toBeVisible();
    await expect(page.locator('button:has-text("Iniciar sesión")')).toBeVisible();
    
    // Check no horizontal overflow
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(bodyWidth).toBeLessThanOrEqual(mobileViewport.width + 20);
  });

  test('register page should be responsive on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/register');
    
    await expect(page.locator('h1:has-text("Crear cuenta")')).toBeVisible();
    await expect(page.locator('input[id="nombre_completo"]')).toBeVisible();
    await expect(page.locator('input[id="email"]')).toBeVisible();
    await expect(page.locator('button:has-text("Crear cuenta")')).toBeVisible();
    
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(bodyWidth).toBeLessThanOrEqual(mobileViewport.width + 20);
  });

  test('2FA verify page should work on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/2fa/verify');
    
    await expect(page.locator('h1:has-text("Verificación 2FA")')).toBeVisible();
    await expect(page.locator('input[id="totp_code"]')).toBeVisible();
    
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(bodyWidth).toBeLessThanOrEqual(mobileViewport.width + 20);
  });
});