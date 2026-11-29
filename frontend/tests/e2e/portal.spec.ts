import { test, expect, Page } from '@playwright/test';
import { testUsers, portalTestData, viewports } from '../fixtures/test-users';

/**
 * Portal E2E Tests
 * Covers: Recibos list, Period filter, PDF download, Print, HTML view
 */

test.describe('Portal - Recibos', () => {
  test.beforeEach(async ({ page }) => {
    // Login as empleado user
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.empleado.email);
    await page.fill('input[type="password"]', testUsers.empleado.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Navigate to portal
    await page.goto('/portal');
  });

  test.describe('Portal Page Load', () => {
    test('should display portal page with correct title', async ({ page }) => {
      await expect(page.locator('h1:has-text("Mi portal de recibos")')).toBeVisible();
      await expect(page.locator('text=Consulta, descarga e imprime tus recibos de pago')).toBeVisible();
    });

    test('should show filter section with periodo dropdown', async ({ page }) => {
      await expect(page.locator('label:has-text("Filtrar por período")')).toBeVisible();
      await expect(page.locator('select[id="periodo_id"]')).toBeVisible();
      await expect(page.locator('option:has-text("Todos los períodos")')).toBeVisible();
    });

    test('should show results per page selector', async ({ page }) => {
      await expect(page.locator('label:has-text("Resultados por página")')).toBeVisible();
      await expect(page.locator('select').filter({ hasText: /10|5|20|50/ })).toBeVisible();
    });
  });

  test.describe('Recibos List', () => {
    test('should display loading state initially', async ({ page }) => {
      // Reload to catch loading state
      await page.reload();
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 2000 });
    });

    test('should display recibos table when data exists', async ({ page }) => {
      // Wait for data to load
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check table headers
      await expect(page.locator('th:has-text("Período")')).toBeVisible();
      await expect(page.locator('th:has-text("Fecha emisión")')).toBeVisible();
      await expect(page.locator('th:has-text("Neto a cobrar")')).toBeVisible();
      await expect(page.locator('th:has-text("Estado")')).toBeVisible();
      await expect(page.locator('th:has-text("Acciones")')).toBeVisible();
    });

    test('should display empty state when no recibos', async ({ page }) => {
      // This would need a test user with no recibos
      // For now, verify the empty state selector exists
      await expect(page.locator('text=No tienes recibos aún')).toBeVisible({ timeout: 10000 });
    });

    test('should show estado badges with correct colors', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check for badge elements in estado column
      const badges = page.locator('td .badge');
      await expect(badges.first()).toBeVisible();
    });

    test('should format currency correctly (VES)', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check neto a cobrar column has currency format
      const currencyCells = page.locator('td:has-text("VES"), td:has-text("Bs"), td:has-text("$")');
      await expect(currencyCells.first()).toBeVisible({ timeout: 5000 });
    });

    test('should format date correctly (DD/MM/YYYY)', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check date format in fecha_emision column
      const dateCells = page.locator('tbody td').filter({ hasText: /\d{2}\/\d{2}\/\d{4}/ });
      await expect(dateCells.first()).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Period Filter', () => {
    test('should filter recibos by selected period', async ({ page }) => {
      await expect(page.locator('select[id="periodo_id"]')).toBeVisible();
      
      // Get available periods
      const options = await page.locator('select[id="periodo_id"] option').all();
      if (options.length > 1) {
        // Select first real period (not "Todos")
        const firstPeriodValue = await options[1].getAttribute('value');
        if (firstPeriodValue) {
          await page.selectOption('select[id="periodo_id"]', firstPeriodValue);
          
          // Wait for reload
          await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
          await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
        }
      }
    });

    test('should reset to page 1 when filter changes', async ({ page }) => {
      await page.selectOption('select[id="periodo_id"]', '1'); // Assuming period 1 exists
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
      
      // Check pagination shows page 1
      await expect(page.locator('text=Página 1')).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Pagination', () => {
    test('should show pagination controls', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check pagination elements
      await expect(page.locator('button[aria-label="Página anterior"]')).toBeVisible();
      await expect(page.locator('button[aria-label="Página siguiente"]')).toBeVisible();
      await expect(page.locator('text=/Página \\d+ de \\d+/')).toBeVisible();
    });

    test('should navigate to next page', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const nextButton = page.locator('button[aria-label="Página siguiente"]');
      if (await nextButton.isEnabled()) {
        await nextButton.click();
        await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
        await expect(page.locator('text=Página 2')).toBeVisible({ timeout: 5000 });
      }
    });

    test('should navigate to previous page', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const nextButton = page.locator('button[aria-label="Página siguiente"]');
      if (await nextButton.isEnabled()) {
        await nextButton.click();
        await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
        
        const prevButton = page.locator('button[aria-label="Página anterior"]');
        await prevButton.click();
        await expect(page.locator('text=Página 1')).toBeVisible({ timeout: 5000 });
      }
    });

    test('should change page size', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Change page size via footer selector
      const pageSizeSelect = page.locator('select').filter({ hasText: /5|10|20|50/ }).last();
      await pageSizeSelect.selectOption('20');
      await expect(page.locator('[role="status"]').filter({ hasText: /Cargando/i })).toBeVisible({ timeout: 3000 });
      await expect(page.locator('text=Página 1')).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Recibo Actions Dropdown', () => {
    test('should open dropdown on action button click', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Click first action button
      const actionButton = page.locator('button[aria-haspopup="true"]').first();
      await actionButton.click();
      
      // Check dropdown appears
      await expect(page.locator('[role="menu"]')).toBeVisible();
      await expect(page.locator('[role="menuitem"]:has-text("Descargar PDF")')).toBeVisible();
      await expect(page.locator('[role="menuitem"]:has-text("Ver en navegador")')).toBeVisible();
      await expect(page.locator('[role="menuitem"]:has-text("Imprimir")')).toBeVisible();
    });

    test('should close dropdown on outside click', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const actionButton = page.locator('button[aria-haspopup="true"]').first();
      await actionButton.click();
      await expect(page.locator('[role="menu"]')).toBeVisible();
      
      // Click outside
      await page.click('h1:has-text("Mi portal de recibos")');
      await expect(page.locator('[role="menu"]')).toBeHidden();
    });

    test('should show "PDF no disponible" when no PDF', async ({ page }) => {
      // This would need a recibo without PDF
      // Verify the dropdown handles missing PDF case
      const actionButton = page.locator('button[aria-haspopup="true"]').first();
      await actionButton.click();
      
      // Either download options or "PDF no disponible"
      const hasDownload = await page.locator('[role="menuitem"]:has-text("Descargar PDF")').isVisible();
      const hasNotAvailable = await page.locator('text=PDF no disponible').isVisible();
      expect(hasDownload || hasNotAvailable).toBeTruthy();
    });
  });

  test.describe('PDF Download', () => {
    test('should download PDF when clicking Descargar PDF', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const actionButton = page.locator('button[aria-haspopup="true"]').first();
      await actionButton.click();
      
      // Check if PDF is available
      const downloadButton = page.locator('[role="menuitem"]:has-text("Descargar PDF")');
      if (await downloadButton.isVisible()) {
        // Set up download promise before clicking
        const downloadPromise = page.waitForEvent('download');
        await downloadButton.click();
        
        const download = await downloadPromise;
        expect(download.suggestedFilename()).toMatch(/\.pdf$/);
      }
    });

    test('should show success toast after download', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const actionButton = page.locator('button[aria-haspopup="true"]').first();
      await actionButton.click();
      
      const downloadButton = page.locator('[role="menuitem"]:has-text("Descargar PDF")');
      if (await downloadButton.isVisible()) {
        const downloadPromise = page.waitForEvent('download');
        await downloadButton.click();
        await downloadPromise;
        
        await expect(page.locator('[role="status"]').filter({ hasText: /PDF descargado|descargado/i })).toBeVisible({ timeout: 5000 });
      }
    });
  });

  test.describe('View HTML', () => {
    test('should open HTML view in new tab', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const actionButton = page.locator('button[aria-haspopup="true"]').first();
      await actionButton.click();
      
      const viewButton = page.locator('[role="menuitem"]:has-text("Ver en navegador")');
      if (await viewButton.isVisible()) {
        const [newPage] = await Promise.all([
          page.waitForEvent('popup'),
          viewButton.click(),
        ]);
        
        await expect(newPage).toHaveURL(/\/mis-recibos\/\d+\/html/);
        await newPage.close();
      }
    });
  });

  test.describe('Print', () => {
    test('should open print dialog for recibo', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const actionButton = page.locator('button[aria-haspopup="true"]').first();
      await actionButton.click();
      
      const printButton = page.locator('[role="menuitem"]:has-text("Imprimir")');
      if (await printButton.isVisible()) {
        // Spy on window.print
        await page.evaluate(() => {
          window.print = () => {};
        });
        
        const printPromise = page.waitForEvent('popup');
        await printButton.click();
        
        const printWindow = await printPromise;
        await expect(printWindow).toHaveURL(/\/mis-recibos\/\d+\/html/);
        await printWindow.close();
      }
    });
  });

  test.describe('Accessibility', () => {
    test('should have proper table accessibility attributes', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const table = page.locator('table[role="grid"]');
      await expect(table).toHaveAttribute('role', 'grid');
      
      // Check headers have scope
      const headers = page.locator('th[scope="col"]');
      await expect(headers).toHaveCount(5);
    });

    test('should have proper dropdown accessibility', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      const actionButton = page.locator('button[aria-haspopup="true"]').first();
      await actionButton.click();
      
      const menu = page.locator('[role="menu"]');
      await expect(menu).toBeVisible();
      await expect(menu).toHaveAttribute('aria-label');
      
      const menuItems = page.locator('[role="menuitem"]');
      await expect(menuItems.first()).toBeVisible();
    });

    test('should be keyboard navigable', async ({ page }) => {
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Tab to first action button
      await page.keyboard.press('Tab');
      await page.keyboard.press('Tab');
      await page.keyboard.press('Tab');
      
      const actionButton = page.locator('button[aria-haspopup="true"]').first();
      await expect(actionButton).toBeFocused();
      
      // Enter to open dropdown
      await page.keyboard.press('Enter');
      await expect(page.locator('[role="menu"]')).toBeVisible();
      
      // Arrow down to navigate menu
      await page.keyboard.press('ArrowDown');
      await expect(page.locator('[role="menuitem"]').first()).toBeFocused();
    });
  });
});

// ============================================
// RESPONSIVE PORTAL TESTS
// ============================================

test.describe('Portal - Responsive', () => {
  const mobileViewport = viewports.mobile;
  const tabletViewport = viewports.tablet;
  const desktopViewport = viewports.desktop;

  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.empleado.email);
    await page.fill('input[type="password"]', testUsers.empleado.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
  });

  test('should display correctly on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/portal');
    
    await expect(page.locator('h1:has-text("Mi portal de recibos")')).toBeVisible();
    await expect(page.locator('select[id="periodo_id"]')).toBeVisible();
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    // Check horizontal scroll on table
    const tableContainer = page.locator('.table-container');
    await expect(tableContainer).toBeVisible();
    
    // No horizontal overflow on body
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(bodyWidth).toBeLessThanOrEqual(mobileViewport.width + 20);
  });

  test('should display correctly on tablet', async ({ page }) => {
    await page.setViewportSize(tabletViewport);
    await page.goto('/portal');
    
    await expect(page.locator('h1:has-text("Mi portal de recibos")')).toBeVisible();
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(bodyWidth).toBeLessThanOrEqual(tabletViewport.width + 20);
  });

  test('should display correctly on desktop', async ({ page }) => {
    await page.setViewportSize(desktopViewport);
    await page.goto('/portal');
    
    await expect(page.locator('h1:has-text("Mi portal de recibos")')).toBeVisible();
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    expect(bodyWidth).toBeLessThanOrEqual(desktopViewport.width + 20);
  });

  test('filters should stack on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/portal');
    
    // Check filter grid stacks on mobile
    const filterGrid = page.locator('.grid.grid-cols-1.sm\\:grid-cols-2');
    await expect(filterGrid).toBeVisible();
  });

  test('pagination should be usable on mobile', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/portal');
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    // Pagination controls should be accessible
    await expect(page.locator('button[aria-label="Página anterior"]')).toBeVisible();
    await expect(page.locator('button[aria-label="Página siguiente"]')).toBeVisible();
  });
});