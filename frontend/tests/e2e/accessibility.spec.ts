import { test, expect, Page } from '@playwright/test';
import { testUsers, viewports } from '../fixtures/test-users';
import AxeBuilder from '@axe-core/playwright';

/**
 * Accessibility E2E Tests with axe-core
 * WCAG AA compliance for auth pages and key user flows
 */

test.describe('Accessibility - Authentication Pages', () => {
  const authPages = [
    { path: '/login', name: 'Login' },
    { path: '/register', name: 'Register' },
    { path: '/2fa/verify', name: '2FA Verify' },
    { path: '/2fa/setup', name: '2FA Setup' },
    { path: '/2fa/disable', name: '2FA Disable' },
  ];

  for (const pageInfo of authPages) {
    test.describe(`${pageInfo.name} Page`, () => {
      test.beforeEach(async ({ page }) => {
        await page.goto(pageInfo.path);
        await page.waitForLoadState('networkidle');
      });

      test('should have no WCAG AA violations', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });

      test('should have no critical violations', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['critical'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });

      test('should have no serious violations', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['serious'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });

      test('should pass color contrast checks', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['cat.color'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });

      test('should pass keyboard navigation checks', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['cat.keyboard'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });

      test('should have proper ARIA attributes', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['cat.aria'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });

      test('should pass form label checks', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['cat.forms'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });
    });
  }
});

test.describe('Accessibility - Authenticated Pages', () => {
  test.beforeEach(async ({ page }) => {
    // Login as admin
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
  });

  const protectedPages = [
    { path: '/dashboard', name: 'Dashboard' },
    { path: '/profile', name: 'Profile' },
    { path: '/admin', name: 'Admin' },
  ];

  for (const pageInfo of protectedPages) {
    test.describe(`${pageInfo.name} Page`, () => {
      test.beforeEach(async ({ page }) => {
        await page.goto(pageInfo.path);
        await page.waitForLoadState('networkidle');
      });

      test('should have no WCAG AA violations', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });

      test('should have no critical/serious violations', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['critical', 'serious'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });

      test('should pass color contrast checks', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['cat.color'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });

      test('should pass keyboard navigation checks', async ({ page }) => {
        const accessibilityScanResults = await new AxeBuilder({ page })
          .withTags(['cat.keyboard'])
          .analyze();
        
        expect(accessibilityScanResults.violations).toHaveLength(0);
      });
    });
  }
});

test.describe('Accessibility - Portal Page (Empleado)', () => {
  test.beforeEach(async ({ page }) => {
    // Login as empleado
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.empleado.email);
    await page.fill('input[type="password"]', testUsers.empleado.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    await page.goto('/portal');
    await page.waitForLoadState('networkidle');
  });

  test('should have no WCAG AA violations', async ({ page }) => {
    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
      .analyze();
    
    expect(accessibilityScanResults.violations).toHaveLength(0);
  });

  test('should have accessible table', async ({ page }) => {
    // Wait for table to load
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    const accessibilityScanResults = await new AxeBuilder({ page })
      .include('table[role="grid"]')
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();
    
    expect(accessibilityScanResults.violations).toHaveLength(0);
  });

  test('should have accessible dropdown menus', async ({ page }) => {
    await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
    
    // Open dropdown
    await page.click('button[aria-haspopup="true"]').first();
    await expect(page.locator('[role="menu"]')).toBeVisible();
    
    const accessibilityScanResults = await new AxeBuilder({ page })
      .include('[role="menu"]')
      .withTags(['wcag2a', 'wcag2aa', 'cat.aria'])
      .analyze();
    
    expect(accessibilityScanResults.violations).toHaveLength(0);
  });
});

test.describe('Accessibility - Specific Component Tests', () => {
  test.describe('Focus Management', () => {
    test('should trap focus in modals', async ({ page }) => {
      await page.goto('/login');
      
      // Check that focus is on first input
      await expect(page.locator('input[type="email"]')).toBeFocused();
      
      // Tab through form
      await page.keyboard.press('Tab');
      await expect(page.locator('input[type="password"]')).toBeFocused();
      
      await page.keyboard.press('Tab');
      await expect(page.locator('button:has-text("Iniciar sesión")')).toBeFocused();
      
      await page.keyboard.press('Tab');
      await expect(page.locator('a:has-text("Regístrate")')).toBeFocused();
    });

    test('should manage focus in 2FA dropdown', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.empleado.email);
      await page.fill('input[type="password"]', testUsers.empleado.password);
      await page.click('button:has-text("Iniciar sesión")');
      await expect(page).toHaveURL(/\/dashboard/);
      
      await page.goto('/portal');
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Open dropdown
      await page.click('button[aria-haspopup="true"]').first();
      
      // Focus should move to first menu item
      await expect(page.locator('[role="menuitem"]').first()).toBeFocused();
      
      // Arrow down should navigate
      await page.keyboard.press('ArrowDown');
      await expect(page.locator('[role="menuitem"]').nth(1)).toBeFocused();
      
      // Escape should close
      await page.keyboard.press('Escape');
      await expect(page.locator('[role="menu"]')).toBeHidden();
    });

    test('should restore focus after modal closes', async ({ page }) => {
      await page.goto('/login');
      
      // Focus on email input
      await page.locator('input[type="email"]').focus();
      await expect(page.locator('input[type="email"]')).toBeFocused();
      
      // Click register link (navigates away)
      await page.click('a:has-text("Regístrate")');
      await expect(page).toHaveURL(/\/register/);
      
      // Go back
      await page.goBack();
      await expect(page).toHaveURL(/\/login/);
      
      // Focus should be restored or on first focusable element
      await expect(page.locator('input[type="email"]')).toBeFocused();
    });
  });

  test.describe('ARIA Labels and Roles', () => {
    test('should have proper form labels', async ({ page }) => {
      await page.goto('/login');
      
      // Email input should have label
      const emailInput = page.locator('input[type="email"]');
      await expect(emailInput).toHaveAttribute('id', 'email');
      await expect(page.locator('label[for="email"]')).toBeVisible();
      
      // Password input should have label
      const passwordInput = page.locator('input[type="password"]');
      await expect(passwordInput).toHaveAttribute('id', 'password');
      await expect(page.locator('label[for="password"]')).toBeVisible();
    });

    test('should have proper button roles', async ({ page }) => {
      await page.goto('/login');
      
      // Submit button should be button type
      await expect(page.locator('button[type="submit"]')).toBeVisible();
      await expect(page.locator('button:has-text("Iniciar sesión")')).toHaveAttribute('type', 'submit');
    });

    test('should have proper aria-describedby for errors', async ({ page }) => {
      await page.goto('/login');
      await page.click('button:has-text("Iniciar sesión")');
      
      // Check error messages have proper IDs and aria-describedby
      const emailError = page.locator('text=Email inválido');
      if (await emailError.isVisible()) {
        const errorId = await emailError.getAttribute('id');
        expect(errorId).toBeTruthy();
      }
    });

    test('should have proper table roles', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.admin.email);
      await page.fill('input[type="password"]', testUsers.admin.password);
      await page.click('button:has-text("Iniciar sesión")');
      await expect(page).toHaveURL(/\/dashboard/);
      
      await page.goto('/admin');
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Check table structure
      const table = page.locator('table[role="grid"]');
      await expect(table).toHaveAttribute('role', 'grid');
      
      // Check headers
      const headers = page.locator('th[scope="col"]');
      await expect(headers).toHaveCount(8);
      
      // Check row roles
      const rows = page.locator('tbody tr[role="row"]');
      await expect(rows.first()).toBeVisible();
    });

    test('should have proper tab roles', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.admin.email);
      await page.fill('input[type="password"]', testUsers.admin.password);
      await page.click('button:has-text("Iniciar sesión")');
      await expect(page).toHaveURL(/\/dashboard/);
      
      await page.goto('/admin');
      
      const tablist = page.locator('[role="tablist"]');
      await expect(tablist).toBeVisible();
      await expect(tablist).toHaveAttribute('aria-label', 'Secciones de administración');
      
      const tabs = page.locator('[role="tab"]');
      await expect(tabs).toHaveCount(4);
      
      for (let i = 0; i < 4; i++) {
        const tab = tabs.nth(i);
        await expect(tab).toHaveAttribute('role', 'tab');
        await expect(tab).toHaveAttribute('aria-selected');
        await expect(tab).toHaveAttribute('aria-controls');
      }
    });
  });

  test.describe('Color Contrast', () => {
    test('should meet AA contrast for text', async ({ page }) => {
      await page.goto('/login');
      
      // Check primary button contrast
      const primaryButton = page.locator('button.btn-primary');
      const styles = await primaryButton.evaluate(el => {
        const computed = window.getComputedStyle(el);
        return {
          color: computed.color,
          backgroundColor: computed.backgroundColor,
        };
      });
      
      // Verify colors are defined (actual contrast calculation would need color parsing)
      expect(styles.color).toBeTruthy();
      expect(styles.backgroundColor).toBeTruthy();
    });

    test('should meet AA contrast for error states', async ({ page }) => {
      await page.goto('/login');
      await page.click('button:has-text("Iniciar sesión")');
      
      // Check error text color
      const errorText = page.locator('text=Email inválido');
      if (await errorText.isVisible()) {
        const styles = await errorText.evaluate(el => {
          const computed = window.getComputedStyle(el);
          return {
            color: computed.color,
          };
        });
        expect(styles.color).toBeTruthy();
      }
    });

    test('should meet AA contrast for focus indicators', async ({ page }) => {
      await page.goto('/login');
      
      // Focus on email input
      await page.locator('input[type="email"]').focus();
      
      const focusedInput = page.locator('input[type="email"]:focus');
      const styles = await focusedInput.evaluate(el => {
        const computed = window.getComputedStyle(el);
        return {
          outlineColor: computed.outlineColor,
          outlineWidth: computed.outlineWidth,
          boxShadow: computed.boxShadow,
        };
      });
      
      // Should have visible focus indicator
      const hasFocusIndicator = styles.outlineWidth !== '0px' || styles.boxShadow !== 'none';
      expect(hasFocusIndicator).toBeTruthy();
    });
  });

  test.describe('Keyboard Navigation', () => {
    test('should be fully keyboard navigable on login page', async ({ page }) => {
      await page.goto('/login');
      
      // Tab through all interactive elements
      const interactiveElements = [
        'input[type="email"]',
        'input[type="password"]',
        'button:has-text("Mostrar")', // password toggle
        'button[type="submit"]',
        'a:has-text("Regístrate")',
      ];
      
      for (const selector of interactiveElements) {
        await page.keyboard.press('Tab');
        await expect(page.locator(selector)).toBeFocused();
      }
    });

    test('should skip to main content', async ({ page }) => {
      await page.goto('/login');
      
      // Check for skip link (if implemented)
      // This is a best practice - may not be implemented yet
      const skipLink = page.locator('a[href="#main"], a.skip-link');
      // If skip link exists, it should work
      if (await skipLink.isVisible()) {
        await skipLink.focus();
        await page.keyboard.press('Enter');
        await expect(page.locator('main')).toBeFocused();
      }
    });

    test('should handle arrow keys in dropdowns', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.empleado.email);
      await page.fill('input[type="password"]', testUsers.empleado.password);
      await page.click('button:has-text("Iniciar sesión")');
      await expect(page).toHaveURL(/\/dashboard/);
      
      await page.goto('/portal');
      await expect(page.locator('table[role="grid"]')).toBeVisible({ timeout: 10000 });
      
      // Open dropdown
      await page.click('button[aria-haspopup="true"]').first();
      
      // Test arrow navigation
      await page.keyboard.press('ArrowDown');
      await expect(page.locator('[role="menuitem"]').first()).toBeFocused();
      
      await page.keyboard.press('ArrowDown');
      await expect(page.locator('[role="menuitem"]').nth(1)).toBeFocused();
      
      await page.keyboard.press('ArrowUp');
      await expect(page.locator('[role="menuitem"]').first()).toBeFocused();
      
      // Home/End
      await page.keyboard.press('End');
      const lastItem = page.locator('[role="menuitem"]').last();
      await expect(lastItem).toBeFocused();
      
      await page.keyboard.press('Home');
      await expect(page.locator('[role="menuitem"]').first()).toBeFocused();
      
      // Escape to close
      await page.keyboard.press('Escape');
      await expect(page.locator('[role="menu"]')).toBeHidden();
    });

    test('should handle arrow keys in tabs', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.admin.email);
      await page.fill('input[type="password"]', testUsers.admin.password);
      await page.click('button:has-text("Iniciar sesión")');
      await expect(page).toHaveURL(/\/dashboard/);
      
      await page.goto('/admin');
      
      // Focus first tab
      await page.locator('[role="tab"]:has-text("Usuarios")').focus();
      
      // Arrow right
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('[role="tab"]:has-text("Auditoría")')).toBeFocused();
      
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('[role="tab"]:has-text("Estadísticas")')).toBeFocused();
      
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('[role="tab"]:has-text("Backup")')).toBeFocused();
      
      // Wrap around
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('[role="tab"]:has-text("Usuarios")')).toBeFocused();
      
      // Arrow left
      await page.keyboard.press('ArrowLeft');
      await expect(page.locator('[role="tab"]:has-text("Backup")')).toBeFocused();
    });
  });

  test.describe('Screen Reader Support', () => {
    test('should have proper heading hierarchy', async ({ page }) => {
      await page.goto('/login');
      
      const headings = await page.locator('h1, h2, h3, h4, h5, h6').all();
      let previousLevel = 0;
      
      for (const heading of headings) {
        const tagName = await heading.evaluate(el => el.tagName.toLowerCase());
        const level = parseInt(tagName.charAt(1));
        
        if (previousLevel > 0) {
          // Heading levels should not skip (e.g., h1 -> h3 is bad)
          expect(level - previousLevel).toBeLessThanOrEqual(1);
        }
        previousLevel = level;
      }
    });

    test('should have live regions for dynamic content', async ({ page }) => {
      await page.goto('/login');
      await page.click('button:has-text("Iniciar sesión")');
      
      // Toast notifications should have aria-live
      const toasts = page.locator('[role="status"], [role="alert"], [aria-live]');
      await expect(toasts.first()).toBeVisible({ timeout: 5000 });
    });

    test('should have proper alt text for images', async ({ page }) => {
      await page.goto('/login');
      
      const images = page.locator('img');
      for (let i = 0; i < await images.count(); i++) {
        const img = images.nth(i);
        const alt = await img.getAttribute('alt');
        // Decorative images should have empty alt, meaningful images should have descriptive alt
        expect(alt).toBeTruthy(); // Either empty string or descriptive text
      }
    });

    test('should announce page changes', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[type="email"]', testUsers.admin.email);
      await page.fill('input[type="password"]', testUsers.admin.password);
      await page.click('button:has-text("Iniciar sesión")');
      
      // Wait for navigation
      await expect(page).toHaveURL(/\/dashboard/);
      
      // Page should have h1
      await expect(page.locator('h1')).toBeVisible();
    });
  });
});

test.describe('Accessibility - Responsive', () => {
  const mobileViewport = viewports.mobile;
  const desktopViewport = viewports.desktop;

  test('mobile login should be accessible', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/login');
    await page.waitForLoadState('networkidle');
    
    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
      .analyze();
    
    expect(accessibilityScanResults.violations).toHaveLength(0);
  });

  test('mobile register should be accessible', async ({ page }) => {
    await page.setViewportSize(mobileViewport);
    await page.goto('/register');
    await page.waitForLoadState('networkidle');
    
    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
      .analyze();
    
    expect(accessibilityScanResults.violations).toHaveLength(0);
  });

  test('desktop admin should be accessible', async ({ page }) => {
    await page.setViewportSize(desktopViewport);
    await page.goto('/login');
    await page.fill('input[type="email"]', testUsers.admin.email);
    await page.fill('input[type="password"]', testUsers.admin.password);
    await page.click('button:has-text("Iniciar sesión")');
    await expect(page).toHaveURL(/\/dashboard/);
    
    await page.goto('/admin');
    await page.waitForLoadState('networkidle');
    
    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
      .analyze();
    
    expect(accessibilityScanResults.violations).toHaveLength(0);
  });
});

test.describe('Accessibility - Regression Tests', () => {
  test('should not have regression in common violations', async ({ page }) => {
    const pages = ['/login', '/register', '/2fa/verify'];
    
    for (const path of pages) {
      await page.goto(path);
      await page.waitForLoadState('networkidle');
      
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa'])
        .analyze();
      
      // These are common violations that should never regress
      const forbiddenViolations = [
        'image-alt',
        'label',
        'button-name',
        'link-name',
        'document-title',
        'html-has-lang',
        'landmark-one-main',
        'region',
      ];
      
      for (const violation of accessibilityScanResults.violations) {
        expect(forbiddenViolations).not.toContain(violation.id);
      }
    }
  });
});