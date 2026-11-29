import { test, expect, Page } from '@playwright/test';
import { testUsers, viewports } from '../fixtures/test-users';

/**
 * Responsive Design E2E Tests
 * Tests mobile (<640px) vs desktop layouts across all pages
 */

const testViewports = [
  { name: 'small-mobile', width: 320, height: 568 },    // iPhone SE
  { name: 'mobile', width: 375, height: 667 },          // iPhone 8/12/13 mini
  { name: 'mobile-large', width: 414, height: 896 },    // iPhone 11/12/13 Pro Max
  { name: 'tablet-portrait', width: 768, height: 1024 }, // iPad
  { name: 'tablet-landscape', width: 1024, height: 768 }, // iPad landscape
  { name: 'desktop', width: 1280, height: 720 },        // Standard desktop
  { name: 'desktop-large', width: 1440, height: 900 },  // Large desktop
];

const pagesToTest = [
  { path: '/login', name: 'Login', public: true },
  { path: '/register', name: 'Register', public: true },
  { path: '/2fa/verify', name: '2FA Verify', public: true },
  { path: '/dashboard', name: 'Dashboard', public: false, role: ['admin', 'rrhh', 'empleado'] },
  { path: '/profile', name: 'Profile', public: false, role: ['admin', 'rrhh', 'empleado'] },
  { path: '/empleados', name: 'Empleados', public: false, role: ['admin', 'rrhh'] },
  { path: '/periodos', name: 'Periodos', public: false, role: ['admin', 'rrhh'] },
  { path: '/cargas', name: 'Cargas', public: false, role: ['admin', 'rrhh'] },
  { path: '/recibos', name: 'Recibos', public: false, role: ['admin', 'rrhh'] },
  { path: '/portal', name: 'Portal', public: false, role: ['empleado'] },
  { path: '/admin', name: 'Admin', public: false, role: ['admin'] },
];

test.describe('Responsive Design Tests', () => {
  for (const viewport of testViewports) {
    test.describe(`${viewport.name} (${viewport.width}x${viewport.height})`, () => {
      test.use({ viewport: { width: viewport.width, height: viewport.height } });

      for (const pageInfo of pagesToTest) {
        if (pageInfo.public) {
          test(`${pageInfo.name} page should render correctly`, async ({ page }) => {
            await page.goto(pageInfo.path);
            
            // Check no horizontal overflow
            const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
            expect(bodyWidth).toBeLessThanOrEqual(viewport.width + 20);
            
            // Check page loads without console errors
            const errors: string[] = [];
            page.on('console', msg => {
              if (msg.type() === 'error') errors.push(msg.text());
            });
            
            await page.waitForLoadState('networkidle');
            expect(errors.filter(e => !e.includes('favicon') && !e.includes('manifest'))).toHaveLength(0);
          });
        }
      }

      test('public pages should be accessible', async ({ page }) => {
        // Test login page
        await page.goto('/login');
        await expect(page.locator('h1:has-text("CLEBC")')).toBeVisible();
        await expect(page.locator('input[type="email"]')).toBeVisible();
        await expect(page.locator('button:has-text("Iniciar sesión")')).toBeVisible();
        
        // Test register page
        await page.goto('/register');
        await expect(page.locator('h1:has-text("Crear cuenta")')).toBeVisible();
        await expect(page.locator('input[id="nombre_completo"]')).toBeVisible();
        await expect(page.locator('button:has-text("Crear cuenta")')).toBeVisible();
        
        // Test 2FA verify page
        await page.goto('/2fa/verify');
        await expect(page.locator('h1:has-text("Verificación 2FA")')).toBeVisible();
        await expect(page.locator('input[id="totp_code"]')).toBeVisible();
      });
    });
  }
});

test.describe('Authenticated Responsive Tests', () => {
  // Test with authenticated user for protected routes
  for (const viewport of testViewports.filter(v => v.width >= 375)) {
    test.describe(`${viewport.name} (${viewport.width}x${viewport.height}) - Authenticated`, () => {
      test.use({ viewport: { width: viewport.width, height: viewport.height } });

      test.beforeEach(async ({ page }) => {
        // Login as admin (has access to all routes)
        await page.goto('/login');
        await page.fill('input[type="email"]', testUsers.admin.email);
        await page.fill('input[type="password"]', testUsers.admin.password);
        await page.click('button:has-text("Iniciar sesión")');
        await expect(page).toHaveURL(/\/dashboard/);
      });

      test('dashboard should render correctly', async ({ page }) => {
        await page.goto('/dashboard');
        await expect(page.locator('h1:has-text("Dashboard")')).toBeVisible({ timeout: 10000 });
        
        // Check sidebar behavior
        if (viewport.width < 1024) {
          // Mobile: sidebar should be hidden by default
          const sidebar = page.locator('aside[aria-label="Sidebar"]');
          await expect(sidebar).toHaveCSS('transform', /translateX\(-100%\)/);
        } else {
          // Desktop: sidebar should be visible
          const sidebar = page.locator('aside[aria-label="Sidebar"]');
          await expect(sidebar).toBeVisible();
        }
        
        const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
        expect(bodyWidth).toBeLessThanOrEqual(viewport.width + 20);
      });

      test('layout sidebar should work on mobile', async ({ page }) => {
        await page.goto('/dashboard');
        
        if (viewport.width < 1024) {
          // Click hamburger menu
          await page.click('button[aria-label="Abrir menú"]');
          
          // Sidebar should open
          const sidebar = page.locator('aside[aria-label="Sidebar"]');
          await expect(sidebar).toHaveCSS('transform', 'translateX(0px)');
          
          // Overlay should be visible
          await expect(page.locator('.fixed.inset-0.bg-black\\/50')).toBeVisible();
          
          // Click navigation link
          await page.click('nav a:has-text("Dashboard")');
          
          // Sidebar should close
          await expect(sidebar).toHaveCSS('transform', /translateX\(-100%\)/);
        }
      });

      test('layout sidebar should collapse/expand on desktop', async ({ page }) => {
        if (viewport.width >= 1024) {
          await page.goto('/dashboard');
          
          const sidebar = page.locator('aside[aria-label="Sidebar"]');
          await expect(sidebar).toHaveCSS('width', '256px'); // w-64 = 256px
          
          // Click collapse button
          await page.click('button[aria-label="Colapsar sidebar"]');
          
          await expect(sidebar).toHaveCSS('width', '64px'); // w-16 = 64px
          
          // Click expand button
          await page.click('button[aria-label="Expandir sidebar"]');
          
          await expect(sidebar).toHaveCSS('width', '256px');
        }
      });

      test('profile page should render correctly', async ({ page }) => {
        await page.goto('/profile');
        await expect(page.locator('h1:has-text("Perfil")')).toBeVisible({ timeout: 10000 });
        
        const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
        expect(bodyWidth).toBeLessThanOrEqual(viewport.width + 20);
      });

      test('empleados page should render correctly (admin/rrhh)', async ({ page }) => {
        await page.goto('/empleados');
        await expect(page.locator('h1:has-text("Empleados")')).toBeVisible({ timeout: 10000 });
        
        const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
        expect(bodyWidth).toBeLessThanOrEqual(viewport.width + 20);
      });

      test('portal page should render correctly (empleado)', async ({ page }) => {
        // Need to login as empleado for this
        await page.goto('/login');
        await page.click('button:has-text("Salir")');
        
        await page.fill('input[type="email"]', testUsers.empleado.email);
        await page.fill('input[type="password"]', testUsers.empleado.password);
        await page.click('button:has-text("Iniciar sesión")');
        await expect(page).toHaveURL(/\/dashboard/);
        
        await page.goto('/portal');
        await expect(page.locator('h1:has-text("Mi portal de recibos")')).toBeVisible({ timeout: 10000 });
        
        const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
        expect(bodyWidth).toBeLessThanOrEqual(viewport.width + 20);
      });

      test('admin page should render correctly (admin)', async ({ page }) => {
        await page.goto('/admin');
        await expect(page.locator('h1:has-text("Administración")')).toBeVisible({ timeout: 10000 });
        
        const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
        expect(bodyWidth).toBeLessThanOrEqual(viewport.width + 20);
      });
    });
  }
});

test.describe('Breakpoint-Specific Tests', () => {
  test('mobile navigation drawer should work', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Verify mobile menu button exists
    await expect(page.locator('button[aria-label="Abrir menú"]')).toBeVisible();
    
    // Open sidebar
    await page.click('button[aria-label="Abrir menú"]');
    await expect(page.locator('aside[aria-label="Sidebar"]')).toHaveCSS('transform', 'translateX(0px)');
    
    // Verify navigation links
    await expect(page.locator('nav a:has-text("Dashboard")')).toBeVisible();
    await expect(page.locator('nav a:has-text("Administración")')).toBeVisible();
    
    // Close via overlay click
    await page.click('.fixed.inset-0.bg-black\\/50');
    await expect(page.locator('aside[aria-label="Sidebar"]')).toHaveCSS('transform', /translateX\(-100%\)/);
  });

  test('tablet should show sidebar by default in landscape', async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 768 });
    
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Tablet landscape (1024px) should show sidebar
    await expect(page.locator('aside[aria-label="Sidebar"]')).toBeVisible();
    await expect(page.locator('main')).toHaveCSS('padding-left', '256px'); // lg:pl-64
  });

  test('desktop should show full sidebar with labels', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 720 });
    
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Desktop should show full sidebar
    await expect(page.locator('aside[aria-label="Sidebar"]')).toHaveCSS('width', '256px');
    
    // Navigation labels should be visible
    await expect(page.locator('nav a:has-text("Dashboard") span')).toBeVisible();
    await expect(page.locator('nav a:has-text("Administración") span')).toBeVisible();
    
    // User info should be visible
    await expect(page.locator('aside .flex-1.min-w-0')).toBeVisible();
  });

  test('forms should stack on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/register');
    
    // Form fields should stack vertically
    const formGroups = page.locator('.form-group');
    await expect(formGroups.first()).toBeVisible();
    
    // Check no horizontal scrolling
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(bodyWidth).toBeLessThanOrEqual(395);
  });

  test('tables should be horizontally scrollable on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    await page.goto('/admin');
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    const tableContainer = page.locator('.table-container');
    await expect(tableContainer).toBeVisible();
    await expect(tableContainer).toHaveCSS('overflow-x', 'auto');
  });

  test('cards should stack on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    await page.goto('/admin');
    await page.click('[role="tab"]:has-text("Estadísticas")');
    await expect(page.locator('#panel-estadisticas')).toBeVisible();
    
    // Stat cards should be in single column on mobile
    const statsGrid = page.locator('.grid.grid-cols-1.md\\:grid-cols-2.lg\\:grid-cols-4');
    await expect(statsGrid).toBeVisible();
  });

  test('modals/dropdowns should be positioned correctly on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.empleado.email);
    await page.fill('input[type="password"]', testUsers.empleado.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    await page.goto('/portal');
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    // Open dropdown
    await page.click('button[aria-haspopup="true"]').first();
    
    // Dropdown should be visible and not overflow
    const dropdown = page.locator('[role="menu"]');
    await expect(dropdown).toBeVisible();
    
    // Check dropdown position
    const dropdownBox = await dropdown.boundingBox();
    expect(dropdownBox!.x + dropdownBox!.width).toBeLessThanOrEqual(375);
  });
});

test.describe('Orientation Change Tests', () => {
  test('should handle portrait to landscape on mobile', async ({ page }) => {
    // Start in portrait
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/login');
    
    await expect(page.locator('h1:has-text("CLEBC")')).toBeVisible();
    const portraitWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(portraitWidth).toBeLessThanOrEqual(395);
    
    // Rotate to landscape
    await page.setViewportSize({ width: 667, height: 375 });
    
    await expect(page.locator('h1:has-text("CLEBC")')).toBeVisible();
    const landscapeWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(landscapeWidth).toBeLessThanOrEqual(687);
  });

  test('should handle tablet orientation change', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto('/login');
    
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    const portraitWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(portraitWidth).toBeLessThanOrEqual(788);
    
    // Rotate to landscape
    await page.setViewportSize({ width: 1024, height: 768 });
    
    // Sidebar should now be visible
    await expect(page.locator('aside[aria-label="Sidebar"]')).toBeVisible();
    
    const landscapeWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(landscapeWidth).toBeLessThanOrEqual(1044);
  });
});

test.describe('Touch Target Tests', () => {
  test('mobile touch targets should be at least 44x44px', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/login');
    
    // Check button sizes
    const buttons = page.locator('button, a.btn');
    for (let i = 0; i < await buttons.count(); i++) {
      const button = buttons.nth(i);
      const box = await button.boundingBox();
      if (box) {
        expect(box.width).toBeGreaterThanOrEqual(44);
        expect(box.height).toBeGreaterThanOrEqual(44);
      }
    }
    
    // Check input sizes
    const inputs = page.locator('input[type="email"], input[type="password"], select');
    for (let i = 0; i < await inputs.count(); i++) {
      const input = inputs.nth(i);
      const box = await input.boundingBox();
      if (box) {
        expect(box.height).toBeGreaterThanOrEqual(44);
      }
    }
  });

  test('mobile dropdown items should be touch-friendly', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.empleado.email);
    await page.fill('input[type="password"]', testUsers.empleado.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    await page.goto('/portal');
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    await page.click('button[aria-haspopup="true"]').first();
    
    const menuItems = page.locator('[role="menuitem"]');
    for (let i = 0; i < await menuItems.count(); i++) {
      const item = menuItems.nth(i);
      const box = await item.boundingBox();
      if (box) {
        expect(box.height).toBeGreaterThanOrEqual(44);
      }
    }
  });
});