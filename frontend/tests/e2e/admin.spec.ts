import { test, expect, Page } from '@playwright/test';
import { testUsers, adminTestData, viewports } from '../fixtures/test-users';

/**
 * Admin E2E Tests
 * Covers: Users tab, Auditoría tab, Estadísticas tab, Backup tab, Filters
 */

test.describe('Admin Panel', () => {
  test.beforeEach(async ({ page }) => {
    // Login as admin user
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Navigate to admin
    await page.goto('/admin');
  });

  test.describe('Admin Page Load', () => {
    test('should display admin page with correct title', async ({ page }) => {
      await expect(page.locator('h1:has-text("Administración")')).toBeVisible();
      await expect(page.locator('text=Gestión de usuarios, auditoría y configuración del sistema')).toBeVisible();
    });

    test('should show all four tabs', async ({ page }) => {
      await expect(page.locator('[role="tablist"]')).toBeVisible();
      await expect(page.locator('[role="tab"]:has-text("Usuarios")')).toBeVisible();
      await expect(page.locator('[role="tab"]:has-text("Auditoría")')).toBeVisible();
      await expect(page.locator('[role="tab"]:has-text("Estadísticas")')).toBeVisible();
      await expect(page.locator('[role="tab"]:has-text("Backup")')).toBeVisible();
    });

    test('should have "Usuarios" tab active by default', async ({ page }) => {
      const usuariosTab = page.locator('[role="tab"]:has-text("Usuarios")');
      await expect(usuariosTab).toHaveAttribute('aria-selected', 'true');
      await expect(page.locator('#panel-usuarios')).toBeVisible();
    });
  });

  test.describe('Tab Navigation', () => {
    test('should switch tabs on click', async ({ page }) => {
      // Click Auditoría tab
      await page.click('[role="tab"]:has-text("Auditoría")');
      await expect(page.locator('[role="tab"]:has-text("Auditoría")')).toHaveAttribute('aria-selected', 'true');
      await expect(page.locator('#panel-auditoria')).toBeVisible();
      
      // Click Estadísticas tab
      await page.click('[role="tab"]:has-text("Estadísticas")');
      await expect(page.locator('[role="tab"]:has-text("Estadísticas")')).toHaveAttribute('aria-selected', 'true');
      await expect(page.locator('#panel-estadisticas')).toBeVisible();
      
      // Click Backup tab
      await page.click('[role="tab"]:has-text("Backup")');
      await expect(page.locator('[role="tab"]:has-text("Backup")')).toHaveAttribute('aria-selected', 'true');
      await expect(page.locator('#panel-backup')).toBeVisible();
      
      // Back to Usuarios
      await page.click('[role="tab"]:has-text("Usuarios")');
      await expect(page.locator('#panel-usuarios')).toBeVisible();
    });

    test('should support keyboard navigation between tabs', async ({ page }) => {
      // Focus first tab
      await page.locator('[role="tab"]:has-text("Usuarios")').focus();
      await expect(page.locator('[role="tab"]:has-text("Usuarios")')).toBeFocused();
      
      // Arrow right to next tab
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('[role="tab"]:has-text("Auditoría")')).toBeFocused();
      await expect(page.locator('[role="tab"]:has-text("Auditoría")')).toHaveAttribute('aria-selected', 'true');
      
      // Arrow right again
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('[role="tab"]:has-text("Estadísticas")')).toBeFocused();
      
      // Arrow right again
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('[role="tab"]:has-text("Backup")')).toBeFocused();
      
      // Arrow right should wrap to first
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('[role="tab"]:has-text("Usuarios")')).toBeFocused();
      
      // Arrow left should go back
      await page.keyboard.press('ArrowLeft');
      await expect(page.locator('[role="tab"]:has-text("Backup")')).toBeFocused();
      
      // Home should go to first
      await page.keyboard.press('End');
      await expect(page.locator('[role="tab"]:has-text("Backup")')).toBeFocused();
      
      await page.keyboard.press('Home');
      await expect(page.locator('[role="tab"]:has-text("Usuarios")')).toBeFocused();
    });
  });

  // ============================================
  // USUARIOS TAB TESTS
  // ============================================

  test.describe('Usuarios Tab', () => {
    test.beforeEach(async ({ page }) => {
      // Ensure we're on usuarios tab
      await page.click('[role="tab"]:has-text("Usuarios")');
      await expect(page.locator('#panel-usuarios')).toBeVisible();
    });

    test('should display users table with correct columns', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check headers
      await expect(page.locator('th:has-text("Usuario")')).toBeVisible();
      await expect(page.locator('th:has-text("Email")')).toBeVisible();
      await expect(page.locator('th:has-text("Cédula")')).toBeVisible();
      await expect(page.locator('th:has-text("Rol")')).toBeVisible();
      await expect(page.locator('th:has-text("2FA")')).toBeVisible();
      await expect(page.locator('th:has-text("Último acceso")')).toBeVisible();
      await expect(page.locator('th:has-text("Estado")')).toBeVisible();
      await expect(page.locator('th:has-text("Acciones")')).toBeVisible();
    });

    test('should show filters for usuarios', async ({ page }) => {
      await expect(page.locator('label:has-text("Filtrar por rol")')).toBeVisible();
      await expect(page.locator('select[id="rol_filter"]')).toBeVisible();
      await expect(page.locator('option:has-text("Todos")')).toBeVisible();
      await expect(page.locator('option:has-text("Administrador")')).toBeVisible();
      await expect(page.locator('option:has-text("Recursos Humanos")')).toBeVisible();
      await expect(page.locator('option:has-text("Empleado")')).toBeVisible();
      
      await expect(page.locator('label:has-text("Estado")')).toBeVisible();
      await expect(page.locator('select[id="activo_filter"]')).toBeVisible();
      await expect(page.locator('option:has-text("Activos")')).toBeVisible();
      await expect(page.locator('option:has-text("Inactivos")')).toBeVisible();
      
      await expect(page.locator('label:has-text("Por página")')).toBeVisible();
      await expect(page.locator('select[id="page_size_usuarios"]')).toBeVisible();
    });

    test('should filter users by role', async ({ page }) => {
      await page.selectOption('select[id="rol_filter"]', 'admin');
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check all visible users have admin role
      const roleBadges = page.locator('tbody .badge:has-text("Administrador")');
      const rowCount = await page.locator('tbody tr').count();
      expect(await roleBadges.count()).toBe(rowCount);
    });

    test('should filter users by active status', async ({ page }) => {
      await page.selectOption('select[id="activo_filter"]', 'true');
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check all visible users are active
      const activeBadges = page.locator('tbody .badge-success:has-text("Activo")');
      const rowCount = await page.locator('tbody tr').count();
      expect(await activeBadges.count()).toBe(rowCount);
    });

    test('should change user role via dropdown', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Find a user row with role dropdown
      const roleSelect = page.locator('tbody select[aria-label*="Cambiar rol"]').first();
      if (await roleSelect.isVisible()) {
        const currentRole = await roleSelect.inputValue();
        const newRole = currentRole === 'admin' ? 'rrhh' : 'admin';
        
        await roleSelect.selectOption(newRole);
        
        // Should show success toast
        await expect(page.locator('[role="status"]').filter({ hasText: /Rol actualizado/i })).toBeVisible({ timeout: 5000 });
        
        // Verify role changed
        await expect(roleSelect).toHaveValue(newRole);
      }
    });

    test('should show 2FA status badge', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check 2FA column has badges
      const twofaBadges = page.locator('tbody td:nth-child(6) .badge');
      await expect(twofaBadges.first()).toBeVisible();
    });

    test('should format last access date correctly', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check date format in último acceso column
      const dateCells = page.locator('tbody td:nth-child(7)');
      await expect(dateCells.first()).toContainText(/\d{2}\/\d{2}\/\d{4}/);
    });

    test('should paginate users', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check pagination controls
      await expect(page.locator('button[aria-label="Página anterior"]')).toBeVisible();
      await expect(page.locator('button[aria-label="Página siguiente"]')).toBeVisible();
      await expect(page.locator('text=/Página \\d+ de \\d+/')).toBeVisible();
    });
  });

  // ============================================
  // AUDITORÍA TAB TESTS
  // ============================================

  test.describe('Auditoría Tab', () => {
    test.beforeEach(async ({ page }) => {
      await page.click('[role="tab"]:has-text("Auditoría")');
      await expect(page.locator('#panel-auditoria')).toBeVisible();
    });

    test('should display auditoría table with correct columns', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check headers
      await expect(page.locator('th:has-text("Fecha")')).toBeVisible();
      await expect(page.locator('th:has-text("Usuario")')).toBeVisible();
      await expect(page.locator('th:has-text("Acción")')).toBeVisible();
      await expect(page.locator('th:has-text("Entidad")')).toBeVisible();
      await expect(page.locator('th:has-text("IP")')).toBeVisible();
    });

    test('should show filters for auditoría', async ({ page }) => {
      await expect(page.locator('label:has-text("Acción")')).toBeVisible();
      await expect(page.locator('select[id="accion_filter"]')).toBeVisible();
      await expect(page.locator('option:has-text("LOGIN")')).toBeVisible();
      await expect(page.locator('option:has-text("2FA_VERIFIED")')).toBeVisible();
      
      await expect(page.locator('label:has-text("Entidad")')).toBeVisible();
      await expect(page.locator('select[id="entidad_filter"]')).toBeVisible();
      await expect(page.locator('option:has-text("Usuarios")')).toBeVisible();
      await expect(page.locator('option:has-text("Empleados")')).toBeVisible();
      await expect(page.locator('option:has-text("Recibos")')).toBeVisible();
      
      await expect(page.locator('label:has-text("Desde")')).toBeVisible();
      await expect(page.locator('input[id="fecha_desde"][type="date"]')).toBeVisible();
      
      await expect(page.locator('label:has-text("Hasta")')).toBeVisible();
      await expect(page.locator('input[id="fecha_hasta"][type="date"]')).toBeVisible();
    });

    test('should filter by action', async ({ page }) => {
      await page.selectOption('select[id="accion_filter"]', 'LOGIN');
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check all visible rows have LOGIN action
      const actionBadges = page.locator('tbody .badge-clebc:has-text("LOGIN")');
      const rowCount = await page.locator('tbody tr').count();
      expect(await actionBadges.count()).toBe(rowCount);
    });

    test('should filter by entity', async ({ page }) => {
      await page.selectOption('select[id="entidad_filter"]', 'usuarios');
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check all visible rows have usuarios entity
      const entityCells = page.locator('tbody td:nth-child(4)');
      const rowCount = await page.locator('tbody tr').count();
      for (let i = 0; i < rowCount; i++) {
        await expect(entityCells.nth(i)).toContainText('usuarios');
      }
    });

    test('should filter by date range', async ({ page }) => {
      const today = new Date().toISOString().split('T')[0];
      const lastWeek = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];
      
      await page.fill('input[id="fecha_desde"]', lastWeek);
      await page.fill('input[id="fecha_hasta"]', today);
      
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    });

    test('should show clear filters button when filters applied', async ({ page }) => {
      await page.selectOption('select[id="accion_filter"]', 'LOGIN');
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
      
      await expect(page.locator('button:has-text("Limpiar filtros")')).toBeVisible();
    });

    test('should clear all filters', async ({ page }) => {
      await page.selectOption('select[id="accion_filter"]', 'LOGIN');
      await page.selectOption('select[id="entidad_filter"]', 'usuarios');
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
      
      await page.click('button:has-text("Limpiar filtros")');
      
      // Check filters reset
      await expect(page.locator('select[id="accion_filter"]')).toHaveValue('');
      await expect(page.locator('select[id="entidad_filter"]')).toHaveValue('');
      await expect(page.locator('input[id="fecha_desde"]')).toHaveValue('');
      await expect(page.locator('input[id="fecha_hasta"]')).toHaveValue('');
    });

    test('should paginate auditoría', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      await expect(page.locator('button[aria-label="Página anterior"]')).toBeVisible();
      await expect(page.locator('button[aria-label="Página siguiente"]')).toBeVisible();
      await expect(page.locator('text=/Página \\d+ de \\d+/')).toBeVisible();
    });

    test('should format date time correctly', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check date format in fecha column
      const dateCells = page.locator('tbody td:first-child');
      await expect(dateCells.first()).toContainText(/\d{2}\/\d{2}\/\d{4}/);
    });
  });

  // ============================================
  // ESTADÍSTICAS TAB TESTS
  // ============================================

  test.describe('Estadísticas Tab', () => {
    test.beforeEach(async ({ page }) => {
      await page.click('[role="tab"]:has-text("Estadísticas")');
      await expect(page.locator('#panel-estadisticas')).toBeVisible();
    });

    test('should display four main stat cards', async ({ page }) => {
      await expect(page.locator('text=Total usuarios')).toBeVisible();
      await expect(page.locator('text=Empleados activos')).toBeVisible();
      await expect(page.locator('text=Recibos generados')).toBeVisible();
      await expect(page.locator('text=Cargas procesadas')).toBeVisible();
    });

    test('should show stat values', async ({ page }) => {
      // Wait for stats to load
      await expect(page.locator('text=Total usuarios').locator('..').locator('text=/\\d+/')).toBeVisible({ timeout: 10000 });
    });

    test('should display role distribution chart', async ({ page }) => {
      await expect(page.locator('text=Distribución por rol')).toBeVisible({ timeout: 10000 });
      await expect(page.locator('text=Administradores')).toBeVisible();
      await expect(page.locator('text=RRHH')).toBeVisible();
      await expect(page.locator('text=Empleados')).toBeVisible();
    });

    test('should display recent activity stats', async ({ page }) => {
      await expect(page.locator('text=Actividad reciente')).toBeVisible({ timeout: 10000 });
      await expect(page.locator('text=Logins (24h)')).toBeVisible();
      await expect(page.locator('text=Logins fallidos')).toBeVisible();
      await expect(page.locator('text=2FA verificaciones')).toBeVisible();
    });

    test('should display period stats', async ({ page }) => {
      await expect(page.locator('text=Períodos')).toBeVisible({ timeout: 10000 });
      await expect(page.locator('text=Abiertos')).toBeVisible();
      await expect(page.locator('text=Procesando')).toBeVisible();
      await expect(page.locator('text=Cerrados')).toBeVisible();
    });
  });

  // ============================================
  // BACKUP TAB TESTS
  // ============================================

  test.describe('Backup Tab', () => {
    test.beforeEach(async ({ page }) => {
      await page.click('[role="tab"]:has-text("Backup")');
      await expect(page.locator('#panel-backup')).toBeVisible();
    });

    test('should display backup section', async ({ page }) => {
      await expect(page.locator('text=Backup de base de datos')).toBeVisible();
      await expect(page.locator('text=Descarga una copia completa de la base de datos SQLite')).toBeVisible();
    });

    test('should have download backup button', async ({ page }) => {
      await expect(page.locator('button:has-text("Descargar backup SQLite")')).toBeVisible();
    });

    test('should show loading state during backup generation', async ({ page }) => {
      const downloadButton = page.locator('button:has-text("Descargar backup SQLite")');
      
      // Click and check loading state
      await downloadButton.click();
      
      // Should show generating message
      await expect(page.locator('text=Generando backup...')).toBeVisible({ timeout: 5000 });
    });

    test('should download backup file', async ({ page }) => {
      const downloadButton = page.locator('button:has-text("Descargar backup SQLite")');
      
      const downloadPromise = page.waitForEvent('download', { timeout: 30000 });
      await downloadButton.click();
      
      const download = await downloadPromise;
      expect(download.suggestedFilename()).toMatch(/backup_clebc_.*\.sqlite/);
    });

    test('should show backup contents info', async ({ page }) => {
      await expect(page.locator('text=El archivo incluirá:')).toBeVisible();
      await expect(page.locator('text=Usuarios y roles')).toBeVisible();
      await expect(page.locator('text=Empleados y datos de nómina')).toBeVisible();
      await expect(page.locator('text=Períodos y recibos generados')).toBeVisible();
      await expect(page.locator('text=Registros de auditoría completos')).toBeVisible();
      await expect(page.locator('text=Cargas masivas procesadas')).toBeVisible();
      await expect(page.locator('text=Configuración del sistema')).toBeVisible();
    });
  });

  // ============================================
  // ACCESSIBILITY TESTS
  // ============================================

  test.describe('Admin - Accessibility', () => {
    test('tabs should have proper ARIA attributes', async ({ page }) => {
      const tablist = page.locator('[role="tablist"]');
      await expect(tablist).toHaveAttribute('aria-label', 'Secciones de administración');
      
      const tabs = page.locator('[role="tab"]');
      for (let i = 0; i < await tabs.count(); i++) {
        const tab = tabs.nth(i);
        await expect(tab).toHaveAttribute('role', 'tab');
        await expect(tab).toHaveAttribute('aria-selected');
        await expect(tab).toHaveAttribute('aria-controls');
        await expect(tab).toHaveAttribute('id');
      }
    });

    test('tabpanels should have proper ARIA attributes', async ({ page }) => {
      const panels = [
        { tab: 'Usuarios', panel: 'panel-usuarios' },
        { tab: 'Auditoría', panel: 'panel-auditoria' },
        { tab: 'Estadísticas', panel: 'panel-estadisticas' },
        { tab: 'Backup', panel: 'panel-backup' },
      ];
      
      for (const { tab, panel } of panels) {
        await page.click(`[role="tab"]:has-text("${tab}")`);
        const panelEl = page.locator(`#${panel}`);
        await expect(panelEl).toHaveAttribute('role', 'tabpanel');
        await expect(panelEl).toHaveAttribute('aria-labelledby', `tab-${tab.toLowerCase()}`);
      }
    });

    test('tables should have proper accessibility', async ({ page }) => {
      await page.click('[role="tab"]:has-text("Usuarios")');
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const table = page.locator('table[role="grid"]');
      await expect(table).toHaveAttribute('role', 'grid');
      
      const headers = page.locator('th[scope="col"]');
      await expect(headers).toHaveCount(8);
    });

    test('form controls should have labels', async ({ page }) => {
      await page.click('[role="tab"]:has-text("Auditoría")');
      await expect(page.locator('#panel-auditoria')).toBeVisible();
      
      // Check all selects have labels
      const selects = page.locator('select[id]');
      for (let i = 0; i < await selects.count(); i++) {
        const select = selects.nth(i);
        const id = await select.getAttribute('id');
        await expect(page.locator(`label[for="${id}"]`)).toBeVisible();
      }
      
      // Check date inputs have labels
      await expect(page.locator('label[for="fecha_desde"]')).toBeVisible();
      await expect(page.locator('label[for="fecha_hasta"]')).toBeVisible();
    });

    test('should be keyboard navigable', async ({ page }) => {
      await page.click('[role="tab"]:has-text("Usuarios")');
      
      // Tab through filters
      await page.keyboard.press('Tab');
      await expect(page.locator('select[id="rol_filter"]')).toBeFocused();
      
      await page.keyboard.press('Tab');
      await expect(page.locator('select[id="activo_filter"]')).toBeFocused();
      
      await page.keyboard.press('Tab');
      await expect(page.locator('select[id="page_size_usuarios"]')).toBeFocused();
      
      // Tab to table
      await page.keyboard.press('Tab');
      const table = page.locator('table[role="grid"]');
      await expect(table).toBeFocused();
    });
  });
});

// ============================================
// RESPONSIVE ADMIN TESTS
// ============================================

test.describe('Admin - Responsive', () => {
  const mobileViewport = viewports.mobile;
  const desktopViewport = viewports.desktop;

  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
  });

  test('should display correctly on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/admin');
    
    await expect(page.locator('h1:has-text("Administración")')).toBeVisible();
    await expect(page.locator('[role="tablist"]')).toBeVisible();
    
    // Tabs should be horizontally scrollable
    const tablist = page.locator('[role="tablist"]');
    await expect(tablist).toHaveCSS('overflow-x', 'auto');
    
    // Check no horizontal overflow
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(bodyWidth).toBeLessThanOrEqual(mobileViewport.width + 20);
  });

  test('should display correctly on desktop', async ({ page }) => {
    await page.setViewportSize(desktopViewport);
    await page.goto('/admin');
    
    await expect(page.locator('h1:has-text("Administración")')).toBeVisible();
    await expect(page.locator('[role="tablist"]')).toBeVisible();
    
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(bodyWidth).toBeLessThanOrEqual(desktopViewport.width + 20);
  });

  test('stats cards should stack on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/admin');
    await page.click('[role="tab"]:has-text("Estadísticas")');
    await expect(page.locator('#panel-estadisticas')).toBeVisible();
    
    // Check grid stacks on mobile
    const statsGrid = page.locator('.grid.grid-cols-1.md\\:grid-cols-2.lg\\:grid-cols-4');
    await expect(statsGrid).toBeVisible();
  });

  test('auditoría filters should stack on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/admin');
    await page.click('[role="tab"]:has-text("Auditoría")');
    await expect(page.locator('#panel-auditoria')).toBeVisible();
    
    // Check filter grid
    const filterGrid = page.locator('.flex.flex-col.sm\\:flex-row');
    await expect(filterGrid).toBeVisible();
  });

  test('users table should be horizontally scrollable on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/admin');
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    const tableContainer = page.locator('.table-container');
    await expect(tableContainer).toBeVisible();
    await expect(tableContainer).toHaveCSS('overflow-x', 'auto');
  });
});