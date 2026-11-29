/* CLEBC Design Tokens - TypeScript Types */
/* Generated from tokens.json - Do not edit directly */

export interface DesignTokens {
  color: ColorTokens;
  spacing: SpacingTokens;
  typography: TypographyTokens;
  borderRadius: BorderRadiusTokens;
  shadow: ShadowTokens;
  breakpoints: BreakpointTokens;
  zIndex: ZIndexTokens;
  transition: TransitionTokens;
  animation: AnimationTokens;
}

export interface ColorTokens {
  primary: string;
  primaryHover: string;
  primaryLight: string;
  primaryLighter: string;
  secondary: string;
  secondaryLight: string;
  background: string;
  card: string;
  text: string;
  textSecondary: string;
  textMuted: string;
  textInverse: string;
  border: string;
  borderLight: string;
  success: string;
  successLight: string;
  warning: string;
  warningLight: string;
  error: string;
  errorLight: string;
  info: string;
  infoLight: string;
}

export interface SpacingTokens {
  0: string;
  1: string;
  2: string;
  3: string;
  4: string;
  5: string;
  6: string;
  8: string;
  10: string;
  12: string;
  16: string;
  20: string;
  24: string;
}

export interface TypographyTokens {
  fontFamily: {
    sans: string[];
    mono: string[];
  };
  fontSize: {
    xs: string;
    sm: string;
    base: string;
    lg: string;
    xl: string;
    '2xl': string;
    '3xl': string;
    '4xl': string;
    '5xl': string;
  };
  fontWeight: {
    normal: number;
    medium: number;
    semibold: number;
    bold: number;
  };
  lineHeight: {
    tight: number;
    normal: number;
    relaxed: number;
  };
  letterSpacing: {
    tight: string;
    normal: string;
    wide: string;
    wider: string;
  };
}

export interface BorderRadiusTokens {
  none: string;
  sm: string;
  md: string;
  lg: string;
  xl: string;
  '2xl': string;
  full: string;
  card: string;
}

export interface ShadowTokens {
  none: string;
  sm: string;
  md: string;
  lg: string;
  xl: string;
  card: string;
  cardHover: string;
  modal: string;
}

export interface BreakpointTokens {
  sm: string;
  md: string;
  lg: string;
  xl: string;
  '2xl': string;
}

export interface ZIndexTokens {
  hide: number;
  base: number;
  dropdown: number;
  sticky: number;
  fixed: number;
  modalBackdrop: number;
  modal: number;
  popover: number;
  tooltip: number;
  toast: number;
}

export interface TransitionTokens {
  fast: string;
  normal: string;
  slow: string;
}

export interface AnimationTokens {
  spin: string;
  pulse: string;
  bounce: string;
}

/* Light Theme Tokens */
export const lightTokens: DesignTokens = {
  color: {
    primary: '#FC8C12',
    primaryHover: '#F98F1D',
    primaryLight: '#FC9F3B',
    primaryLighter: '#FDAF5B',
    secondary: '#EFDCC3',
    secondaryLight: '#DED0C0',
    background: '#E6E0DB',
    card: '#FFFFFF',
    text: '#333333',
    textSecondary: '#666666',
    textMuted: '#999999',
    textInverse: '#FFFFFF',
    border: '#DED0C0',
    borderLight: '#EFDCC3',
    success: '#27AE60',
    successLight: '#E8F5E9',
    warning: '#F39C12',
    warningLight: '#FFF3E0',
    error: '#E74C3C',
    errorLight: '#FDEDEC',
    info: '#3498DB',
    infoLight: '#EBF5FB',
  },
  spacing: {
    0: '0',
    1: '0.25rem',
    2: '0.5rem',
    3: '0.75rem',
    4: '1rem',
    5: '1.25rem',
    6: '1.5rem',
    8: '2rem',
    10: '2.5rem',
    12: '3rem',
    16: '4rem',
    20: '5rem',
    24: '6rem',
  },
  typography: {
    fontFamily: {
      sans: ['Inter', 'system-ui', 'sans-serif'],
      mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
    },
    fontSize: {
      xs: '0.75rem',
      sm: '0.875rem',
      base: '1rem',
      lg: '1.125rem',
      xl: '1.25rem',
      '2xl': '1.5rem',
      '3xl': '1.875rem',
      '4xl': '2.25rem',
      '5xl': '3rem',
    },
    fontWeight: {
      normal: 400,
      medium: 500,
      semibold: 600,
      bold: 700,
    },
    lineHeight: {
      tight: 1.25,
      normal: 1.5,
      relaxed: 1.75,
    },
    letterSpacing: {
      tight: '-0.025em',
      normal: '0',
      wide: '0.025em',
      wider: '0.05em',
    },
  },
  borderRadius: {
    none: '0',
    sm: '0.25rem',
    md: '0.375rem',
    lg: '0.5rem',
    xl: '0.75rem',
    '2xl': '1rem',
    full: '9999px',
    card: '0.75rem',
  },
  shadow: {
    none: 'none',
    sm: '0 1px 2px 0 rgb(0 0 0 / 0.05)',
    md: '0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)',
    lg: '0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)',
    xl: '0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)',
    card: '0 2px 8px rgba(0, 0, 0, 0.08)',
    cardHover: '0 4px 16px rgba(0, 0, 0, 0.12)',
    modal: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
  },
  breakpoints: {
    sm: '640px',
    md: '768px',
    lg: '1024px',
    xl: '1280px',
    '2xl': '1536px',
  },
  zIndex: {
    hide: -1,
    base: 0,
    dropdown: 1000,
    sticky: 1100,
    fixed: 1200,
    modalBackdrop: 1300,
    modal: 1400,
    popover: 1500,
    tooltip: 1600,
    toast: 1700,
  },
  transition: {
    fast: '150ms',
    normal: '200ms',
    slow: '300ms',
  },
  animation: {
    spin: 'spin 1s linear infinite',
    pulse: 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
    bounce: 'bounce 1s infinite',
  },
};

/* Dark Theme Tokens */
export const darkTokens: DesignTokens = {
  ...lightTokens,
  color: {
    primary: '#FC8C12',
    primaryHover: '#F98F1D',
    primaryLight: '#FC9F3B',
    primaryLighter: '#FDAF5B',
    secondary: '#EFDCC3',
    secondaryLight: '#DED0C0',
    background: '#1a1a1a',
    card: '#2d2d2d',
    text: '#F5F5F5',
    textSecondary: '#B0B0B0',
    textMuted: '#808080',
    textInverse: '#1a1a1a',
    border: '#444444',
    borderLight: '#555555',
    success: '#4ADE80',
    successLight: '#14532D',
    warning: '#FBBF24',
    warningLight: '#78350F',
    error: '#F87171',
    errorLight: '#7F1D1D',
    info: '#60A5FA',
    infoLight: '#1E3A5F',
  },
};

/* Token getter for runtime usage */
export function getTokens(theme: 'light' | 'dark' = 'light'): DesignTokens {
  return theme === 'dark' ? darkTokens : lightTokens;
}

/* CSS-in-JS helper */
export const tokens = lightTokens;

export default tokens;