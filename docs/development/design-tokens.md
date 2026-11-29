# Design Tokens - Guía de Desarrollo

Documentación técnica del sistema de Design Tokens del Sistema CLEBC.

## ¿Qué son los Design Tokens?

Los **Design Tokens** son las decisiones de diseño atomizadas y independientes de plataforma. Son la "fuente de verdad" para todos los valores visuales del sistema.

```
Decisión de Diseño → Token → Múltiples Plataformas
                        ↓
            ┌─────────┼─────────┐
            ▼         ▼         ▼
          Web       Mobile    Design Tools
         (CSS/TS)   (iOS/Android) (Figma)
```

### Beneficios

| Beneficio | Descripción |
|-----------|-------------|
| **Single Source of Truth** | Un cambio en el token = actualización en todas las plataformas |
| **Consistencia** | Imposible tener valores "casi iguales" pero diferentes |
| **Mantenibilidad** | Cambios globales en un solo lugar |
| **Colaboración** | Diseñadores y developers hablan el mismo idioma |
| **Escalabilidad** | Fácil agregar temas (dark mode, high contrast, brand variants) |

---

## Estructura de Tokens

### Categorías Principales

```json
{
  "color": { ... },           # Paleta de colores
  "spacing": { ... },         # Espaciado (escala 4px)
  "typography": { ... },      # Tipografía (familia, tamaño, peso, line-height)
  "borderRadius": { ... },    # Radios de borde
  "shadow": { ... },          # Sombras
  "breakpoints": { ... },     # Media queries
  "zIndex": { ... },          # Capas de apilamiento
  "transition": { ... },      # Transiciones
  "animation": { ... }        # Animaciones
}
```

### Formato de Token (Design Tokens Format)

```json
{
  "color": {
    "primary": {
      "value": "#FC8C12",
      "type": "color",
      "description": "Primary brand color - Orange"
    },
    "primary-hover": {
      "value": "#F98F1D",
      "type": "color"
    }
  },
  "spacing": {
    "4": {
      "value": "1rem",
      "type": "dimension"
    }
  }
}
```

---

## Paleta CLEBC

### Colores Primarios

| Token | Valor | Uso |
|-------|-------|-----|
| `color.primary` | `#FC8C12` | Color principal - Botones primarios, enlaces, acentos |
| `color.primary-hover` | `#F98F1D` | Hover estados primarios |
| `color.primary-light` | `#FC9F3B` | Fondos sutiles, badges |
| `color.primary-lighter` | `#FDAF5B` | Fondos muy sutiles |

### Colores Secundarios

| Token | Valor | Uso |
|-------|-------|-----|
| `color.secondary` | `#EFDCC3` | Beige cálido - Fondos secundarios |
| `color.secondary-light` | `#DED0C0` | Crema suave - Bordes, divisores |

### Colores de Superficie

| Token | Valor | Uso |
|-------|-------|-----|
| `color.background` | `#E6E0DB` | Fondo página principal |
| `color.card` | `#FFFFFF` | Fondos tarjetas, modales, inputs |
| `color.border` | `#DED0C0` | Bordes estándar |
| `color.border-light` | `#EFDCC3` | Bordes sutiles |

### Colores de Texto

| Token | Valor | Uso |
|-------|-------|-----|
| `color.text` | `#333333` | Texto principal |
| `color.text-secondary` | `#666666` | Texto secundario, labels |
| `color.text-muted` | `#999999` | Placeholders, texto deshabilitado |
| `color.text-inverse` | `#FFFFFF` | Texto sobre fondos oscuros |

### Colores Semánticos (Estados)

| Token | Valor Light | Valor Dark | Uso |
|-------|-------------|------------|-----|
| `color.success` | `#27AE60` | `#4ADE80` | Éxito, activo, pagado |
| `color.success-light` | `#E8F5E9` | `#14532D` | Fondos éxito |
| `color.warning` | `#F39C12` | `#FBBF24` | Advertencia, pendiente |
| `color.warning-light` | `#FFF3E0` | `#78350F` | Fondos advertencia |
| `color.error` | `#E74C3C` | `#F87171` | Error, peligro, rechazado |
| `color.error-light` | `#FDEDEC` | `#7F1D1D` | Fondos error |
| `color.info` | `#3498DB` | `#60A5FA` | Información, neutro |
| `color.info-light` | `#EBF5FB` | `#1E3A5F` | Fondos info |

---

## Espaciado (Spacing Scale)

Basado en **4px (0.25rem)** como unidad base.

| Token | Valor | Rem | Px | Uso |
|-------|-------|-----|-----|-----|
| `spacing.0` | `0` | 0 | 0 | Reset |
| `spacing.1` | `0.25rem` | 0.25 | 4 | Micro spacing |
| `spacing.2` | `0.5rem` | 0.5 | 8 | Tight spacing |
| `spacing.3` | `0.75rem` | 0.75 | 12 | Small gaps |
| `spacing.4` | `1rem` | 1 | 16 | **Base unit** |
| `spacing.5` | `1.25rem` | 1.25 | 20 | Medium gaps |
| `spacing.6` | `1.5rem` | 1.5 | 24 | Large gaps |
| `spacing.8` | `2rem` | 2 | 32 | Section spacing |
| `spacing.10` | `2.5rem` | 2.5 | 40 | Large sections |
| `spacing.12` | `3rem` | 3 | 48 | Page sections |
| `spacing.16` | `4rem` | 4 | 64 | Hero spacing |
| `spacing.20` | `5rem` | 5 | 80 | Extra large |
| `spacing.24` | `6rem` | 6 | 96 | Maximum |

### Uso en Tailwind

```javascript
// tailwind.config.js
module.exports = {
  theme: {
    extend: {
      spacing: {
        '0': '0',
        '1': '0.25rem',
        '2': '0.5rem',
        '3': '0.75rem',
        '4': '1rem',
        '5': '1.25rem',
        '6': '1.5rem',
        '8': '2rem',
        '10': '2.5rem',
        '12': '3rem',
        '16': '4rem',
        '20': '5rem',
        '24': '6rem',
      }
    }
  }
}
```

### Clases CSS Generadas

```css
/* Espaciado automático */
.p-4 { padding: 1rem; }
.mx-4 { margin-left: 1rem; margin-right: 1rem; }
.gap-4 { gap: 1rem; }
.space-y-4 > * + * { margin-top: 1rem; }
```

---

## Tipografía

### Familias de Fuente

| Token | Valor | Uso |
|-------|-------|-----|
| `typography.fontFamily.sans` | `['Inter', 'system-ui', 'sans-serif']` | UI general, texto |
| `typography.fontFamily.mono` | `['JetBrains Mono', 'Fira Code', 'monospace']` | Código, números, tablas |

### Tamaños (Fluid Typography)

| Token | Valor | Rem | Px (base 16px) | Uso |
|-------|-------|-----|----------------|-----|
| `typography.fontSize.xs` | `0.75rem` | 0.75 | 12 | Captions, labels pequeños |
| `typography.fontSize.sm` | `0.875rem` | 0.875 | 14 | Body small, secondary text |
| `typography.fontSize.base` | `1rem` | 1 | 16 | **Body principal** |
| `typography.fontSize.lg` | `1.125rem` | 1.125 | 18 | Body large, subtítulos |
| `typography.fontSize.xl` | `1.25rem` | 1.25 | 20 | H4, card titles |
| `typography.fontSize.2xl` | `1.5rem` | 1.5 | 24 | H3, section titles |
| `typography.fontSize.3xl` | `1.875rem` | 1.875 | 30 | H2, page subtitles |
| `typography.fontSize.4xl` | `2.25rem` | 2.25 | 36 | H1, page titles |
| `typography.fontSize.5xl` | `3rem` | 3 | 48 | Hero, marketing |

### Pesos de Fuente

| Token | Valor | Uso |
|-------|-------|-----|
| `typography.fontWeight.normal` | `400` | Body text |
| `typography.fontWeight.medium` | `500` | Labels, emphasis |
| `typography.fontWeight.semibold` | `600` | Subtítulos, emphasis fuerte |
| `typography.fontWeight.bold` | `700` | Títulos, headers |

### Line Height

| Token | Valor | Uso |
|-------|-------|-----|
| `typography.lineHeight.tight` | `1.25` | Headlines, títulos |
| `typography.lineHeight.normal` | `1.5` | **Body text** |
| `typography.lineHeight.relaxed` | `1.75` | Long-form reading |

### Letter Spacing

| Token | Valor | Uso |
|-------|-------|-----|
| `typography.letterSpacing.tight` | `-0.025em` | Headlines grandes |
| `typography.letterSpacing.normal` | `0` | **Default** |
| `typography.letterSpacing.wide` | `0.025em` | Labels, uppercase |
| `typography.letterSpacing.wider` | `0.05em` | Button text, small caps |

---

## Border Radius

| Token | Valor | Rem | Px | Uso |
|-------|-------|-----|-----|-----|
| `borderRadius.none` | `0` | 0 | 0 | Elementos cuadrados |
| `borderRadius.sm` | `0.25rem` | 0.25 | 4 | Inputs pequeños, badges |
| `borderRadius.md` | `0.375rem` | 0.375 | 6 | Inputs, botones |
| `borderRadius.lg` | `0.5rem` | 0.5 | 8 | Cards, modales |
| `borderRadius.xl` | `0.75rem` | 0.75 | 12 | **Cards principales** |
| `borderRadius.2xl` | `1rem` | 1 | 16 | Modales grandes |
| `borderRadius.full` | `9999px` | - | - | Píldoras, avatares |
| `borderRadius.card` | `0.75rem` | 0.75 | 12 | **Alias para cards** |

---

## Sombras (Shadows)

| Token | Valor | Uso |
|-------|-------|-----|
| `shadow.none` | `none` | Sin sombra |
| `shadow.sm` | `0 1px 2px 0 rgb(0 0 0 / 0.05)` | Elementos sutiles |
| `shadow.md` | `0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)` | Cards estándar |
| `shadow.lg` | `0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)` | Modales, dropdowns |
| `shadow.xl` | `0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)` | Modales grandes |
| `shadow.card` | `0 2px 8px rgba(0, 0, 0, 0.08)` | **Cards principales** |
| `shadow.card-hover` | `0 4px 16px rgba(0, 0, 0, 0.12)` | **Cards hover** |
| `shadow.modal` | `0 25px 50px -12px rgba(0, 0, 0, 0.25)` | Modales, overlays |

---

## Breakpoints (Responsive)

| Token | Valor | Dispositivo |
|-------|-------|-------------|
| `breakpoints.sm` | `640px` | Mobile landscape / Small tablet |
| `breakpoints.md` | `768px` | Tablet portrait |
| `breakpoints.lg` | `1024px` | Tablet landscape / Small desktop |
| `breakpoints.xl` | `1280px` | Desktop estándar |
| `breakpoints.2xl` | `1536px` | Large desktop |

### Uso en Tailwind

```css
/* Clases responsive automáticas */
@media (min-width: 640px) { .sm\:block { display: block; } }
@media (min-width: 768px) { .md\:flex { display: flex; } }
@media (min-width: 1024px) { .lg\:grid { display: grid; } }
@media (min-width: 1280px) { .xl\:hidden { display: none; } }
```

---

## Z-Index Scale

| Token | Valor | Uso |
|-------|-------|-----|
| `zIndex.hide` | `-1` | Elementos ocultos visualmente |
| `zIndex.base` | `0` | Contenido normal |
| `zIndex.dropdown` | `1000` | Dropdowns, popovers |
| `zIndex.sticky` | `1100` | Headers sticky |
| `zIndex.fixed` | `1200` | Elementos fixed |
| `zIndex.modal-backdrop` | `1300` | Overlay modales |
| `zIndex.modal` | `1400` | Modales |
| `zIndex.popover` | `1500` | Popovers, tooltips |
| `zIndex.tooltip` | `1600` | Tooltips |
| `zIndex.toast` | `1700` | Notificaciones toast |

---

## Transiciones y Animaciones

### Duraciones

| Token | Valor | Uso |
|-------|-------|-----|
| `transition.fast` | `150ms` | Micro-interacciones, hover |
| `transition.normal` | `200ms` | **Default** - Transiciones estándar |
| `transition.slow` | `300ms` | Transiciones complejas, modales |

### Easings (Curvas de Animación)

```css
/* Easings personalizados */
--ease-out-cubic: cubic-bezier(0.33, 0.66, 0.66, 1);
--ease-in-out-cubic: cubic-bezier(0.65, 0, 0.35, 1);
--ease-out-expo: cubic-bezier(0.19, 1, 0.22, 1);
--ease-spring: cubic-bezier(0.68, -0.55, 0.265, 1.55);
```

### Animaciones Predefinidas

| Token | Valor | Uso |
|-------|-------|-----|
| `animation.spin` | `spin 1s linear infinite` | Spinners, loading |
| `animation.pulse` | `pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite` | Skeletons, loading states |
| `animation.bounce` | `bounce 1s infinite` | Notificaciones, attention |

---

## Dark Mode

### Tokens Específicos Dark

```json
{
  "color": {
    "background": { "value": "#1a1a1a" },
    "card": { "value": "#2d2d2d" },
    "text": { "value": "#F5F5F5" },
    "text-secondary": { "value": "#B0B0B0" },
    "text-muted": { "value": "#808080" },
    "border": { "value": "#444444" },
    "success": { "value": "#4ADE80" },
    "success-light": { "value": "#14532D" },
    "warning": { "value": "#FBBF24" },
    "warning-light": { "value": "#78350F" },
    "error": { "value": "#F87171" },
    "error-light": { "value": "#7F1D1D" }
  }
}
```

### Implementación CSS

```css
/* Light mode (default) */
:root {
  --color-background: #E6E0DB;
  --color-card: #FFFFFF;
  --color-text: #333333;
  /* ... */
}

/* Dark mode automático (prefers-color-scheme) */
@media (prefers-color-scheme: dark) {
  :root {
    --color-background: #1a1a1a;
    --color-card: #2d2d2d;
    --color-text: #F5F5F5;
    /* ... */
  }
}

/* Dark mode manual (class) */
.dark {
  --color-background: #1a1a1a;
  --color-card: #2d2d2d;
  --color-text: #F5F5F5;
  /* ... */
}
```

### Toggle en React

```tsx
// ThemeProvider.tsx
function ThemeProvider({ children }) {
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    if (typeof window !== 'undefined') {
      return (localStorage.getItem('theme') as 'light' | 'dark') || 
             (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    }
    return 'light';
  });

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
    localStorage.setItem('theme', theme);
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme, setTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}
```

---

## Archivos de Exportación

### 1. tokens.json (Source of Truth)

```bash
# Ubicación
design-tokens/tokens.json
```

**Uso:** Source of truth, versionado en Git, CI validation.

### 2. tokens.css (CSS Custom Properties)

```bash
# Ubicación
design-tokens/tokens.css
```

**Uso:** Importar en CSS global
```css
@import 'design-tokens/tokens.css';
```

### 3. tokens.ts (TypeScript)

```bash
# Ubicación
design-tokens/tokens.ts
```

**Uso:** Type-safe en React/TypeScript
```typescript
import { tokens, lightTokens, darkTokens, getTokens } from 'design-tokens';

// Uso
const primaryColor = tokens.color.primary;
const spacing4 = tokens.spacing[4];

// Theme-aware
const currentTokens = getTokens('dark');
```

### 4. figma-tokens.json (Figma Tokens Studio)

```bash
# Ubicación
design-tokens/figma-tokens.json
```

**Uso:** Importar en Figma via **Tokens Studio Plugin**

```bash
# En Figma:
1. Plugins > Tokens Studio
2. Settings > Import > JSON
3. Seleccionar figma-tokens.json
```

---

## Uso en Código

### CSS (Tailwind + Custom Properties)

```css
/* globals.css */
@tailwind base;
@tailwind components;
@tailwind utilities;

@import 'design-tokens/tokens.css';

/* Component styles usando tokens */
.btn-primary {
  @apply bg-[var(--color-primary)] text-white;
  @apply hover:bg-[var(--color-primary-hover)];
  @apply focus:ring-[var(--color-primary)];
}

.card {
  @apply bg-[var(--color-card)] rounded-[var(--radius-card)];
  @apply shadow-[var(--shadow-card)];
  @apply hover:shadow-[var(--shadow-card-hover)];
  @apply transition-shadow duration-[var(--transition-normal)];
}
```

### TypeScript/React

```typescript
// hooks/useTokens.ts
import { tokens, getTokens, lightTokens, darkTokens } from 'design-tokens';

export function useTokens(theme: 'light' | 'dark' = 'light') {
  return getTokens(theme);
}

// Uso en componente
function MyComponent() {
  const { theme } = useTheme();
  const t = useTokens(theme);
  
  return (
    <div style={{
      backgroundColor: t.color.background,
      color: t.color.text,
      padding: t.spacing[4],
      borderRadius: t.borderRadius.card,
      boxShadow: t.shadow.card,
    }}>
      Contenido
    </div>
  );
}
```

### Styled Components / Emotion

```tsx
import styled from '@emotion/styled';
import { tokens } from 'design-tokens';

const Card = styled.div`
  background-color: ${tokens.color.card};
  border-radius: ${tokens.borderRadius.card};
  box-shadow: ${tokens.shadow.card};
  padding: ${tokens.spacing[4]};
  transition: box-shadow ${tokens.transition.normal};
  
  &:hover {
    box-shadow: ${tokens.shadow['card-hover']};
  }
`;
```

### Tailwind Arbitrary Values

```tsx
// Usar tokens directamente en Tailwind
<div className="bg-[var(--color-card)] text-[var(--color-text)] p-4 rounded-[var(--radius-card)] shadow-[var(--shadow-card)]">
  Contenido
</div>

// Con theme() function (si configurado en tailwind.config)
<div className="bg-card text-text p-4 rounded-card shadow-card">
  Contenido
</div>
```

---

## Validación y CI

### Schema Validation

```json
// design-tokens/tokens.schema.json
{
  "$schema": "https://design-tokens.github.io/schemas/format/DesignTokenFormat-2023-08-01.json",
  "type": "object",
  "required": ["color", "spacing", "typography"],
  "properties": {
    "color": { "type": "object" },
    "spacing": { "type": "object" },
    "typography": { "type": "object" }
  }
}
```

### CI Pipeline

```yaml
# .github/workflows/design-tokens.yml
name: Design Tokens Validation

on:
  push:
    paths:
      - 'design-tokens/**'
  pull_request:
    paths:
      - 'design-tokens/**'

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Validate JSON Schema
        run: |
          npx ajv validate -s design-tokens/tokens.schema.json -d design-tokens/tokens.json
      
      - name: Check Token Format
        run: |
          node -e "
            const tokens = require('./design-tokens/tokens.json');
            // Validar estructura requerida
            const required = ['color', 'spacing', 'typography', 'borderRadius', 'shadow'];
            for (const key of required) {
              if (!tokens[key]) throw new Error(\`Missing token category: \${key}\`);
            }
            console.log('✅ All required categories present');
          "
      
      - name: Validate Color Contrast
        run: |
          npx @token-checker/contrast-check design-tokens/tokens.json --level AA
      
      - name: Generate Documentation
        run: |
          npx style-dictionary build --config design-tokens/config.json
```

---

## Migración y Versionado

### Agregar Nuevo Token

```bash
# 1. Agregar a tokens.json
# 2. Regenerar archivos derivados
npm run tokens:build

# 3. Commit
git add design-tokens/
git commit -m "feat(tokens): add new shadow token for elevated cards"
```

### Script de Build

```json
// package.json (root)
{
  "scripts": {
    "tokens:build": "style-dictionary build --config design-tokens/config.json",
    "tokens:validate": "ajv validate -s design-tokens/tokens.schema.json -d design-tokens/tokens.json",
    "tokens:watch": "style-dictionary build --config design-tokens/config.json --watch"
  }
}
```

### Style Dictionary Config

```javascript
// design-tokens/config.json
{
  "source": ["tokens.json"],
  "platforms": {
    "css": {
      "transformGroup": "css",
      "buildPath": "dist/css/",
      "files": [{
        "destination": "tokens.css",
        "format": "css/variables"
      }]
    },
    "ts": {
      "transformGroup": "typescript",
      "buildPath": "dist/ts/",
      "files": [{
        "destination": "tokens.ts",
        "format": "typescript/module-flat"
      }]
    },
    "figma": {
      "transformGroup": "figma",
      "buildPath": "dist/figma/",
      "files": [{
        "destination": "figma-tokens.json",
        "format": "figma/tokens"
      }]
    }
  }
}
```

---

## Mejores Prácticas

### ✅ Do's

```typescript
// Usar tokens semánticos
const styles = {
  background: tokens.color.background,
  text: tokens.color.text,
  primary: tokens.color.primary,
  error: tokens.color.error,
};

// Usar escalas consistentes
padding: tokens.spacing[4];  // 1rem
margin: tokens.spacing[2];   // 0.5rem
gap: tokens.spacing[3];      // 0.75rem

// Usar alias semánticos
borderRadius: tokens.borderRadius.card;  // No .xl directamente
boxShadow: tokens.shadow.card;           // No .md directamente
```

### ❌ Don'ts

```typescript
// Hardcoded values
const styles = {
  background: '#E6E0DB',     // ❌ Hardcoded
  padding: '16px',           // ❌ Hardcoded px
  borderRadius: '12px',      // ❌ Hardcoded
  color: '#FC8C12',          // ❌ Hardcoded brand color
};

// Magic numbers
padding: 4;                  // ❌ Qué unidad?
margin: tokens.spacing[3.5]; // ❌ No existe en escala

// Tokens de bajo nivel directamente
borderRadius: tokens.borderRadius.xl;  // ❌ Usar .card alias
boxShadow: tokens.shadow.md;           // ❌ Usar .card alias
```

---

## Recursos y Herramientas

### Herramientas Recomendadas

| Herramienta | Propósito |
|-------------|-----------|
| **Style Dictionary** | Transform tokens → múltiples plataformas |
| **Tokens Studio (Figma)** | Gestionar tokens en Figma |
| **Specify** | Sync tokens entre código y diseño |
| **Theo** | Alternative a Style Dictionary (Salesforce) |
| **Token Studio CLI** | CLI para Tokens Studio |

### Referencias

- [Design Tokens Format Spec](https://design-tokens.github.io/schemas/format/DesignTokenFormat-2023-08-01.json)
- [Style Dictionary Docs](https://amzn.github.io/style-dictionary/)
- [Tokens Studio Docs](https://tokens.studio/)
- [W3C Design Tokens Community Group](https://www.w3.org/community/design-tokens/)