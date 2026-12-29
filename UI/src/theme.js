export const lightTheme = {
  dark: false,
  colors: {
    primary: '#059669',
    primaryLight: '#10B981',
    primaryDark: '#047857',
    secondary: '#3F3F46',
    secondaryLight: '#52525B',
    secondaryDark: '#18181B',
    success: '#15803D',
    successLight: '#16A34A',
    successDark: '#166534',
    warning: '#B45309',
    warningLight: '#D97706',
    warningDark: '#92400E',
    error: '#B91C1C',
    errorLight: '#DC2626',
    errorDark: '#991B1B',
    info: '#2563EB',
    infoLight: '#3B82F6',
    infoDark: '#1D4ED8',
    background: '#FAFAFA',
    surface: '#FFFFFF',
    surfaceVariant: '#F4F4F5',
    textPrimary: '#09090B',
    textSecondary: '#52525B',
    textTertiary: '#71717A',
    textInverse: '#FFFFFF',
    borderLight: '#E4E4E7',
    borderDefault: '#D4D4D8',
    borderDark: '#71717A',
    overlay: 'rgba(9, 9, 11, 0.04)',
    hoverOverlay: 'rgba(9, 9, 11, 0.06)',
    divider: '#E4E4E7',
    disabled: '#D4D4D8',
  },
}

export const darkTheme = {
  dark: true,
  colors: {
    primary: '#10B981',
    primaryLight: '#34D399',
    primaryDark: '#059669',
    secondary: '#A1A1AA',
    secondaryLight: '#D4D4D8',
    secondaryDark: '#71717A',
    success: '#4ADE80',
    successLight: '#86EFAC',
    successDark: '#22C55E',
    warning: '#FBBF24',
    warningLight: '#FCD34D',
    warningDark: '#F59E0B',
    error: '#F87171',
    errorLight: '#FCA5A5',
    errorDark: '#EF4444',
    info: '#60A5FA',
    infoLight: '#93C5FD',
    infoDark: '#3B82F6',
    background: '#09090B',
    surface: '#111113',
    surfaceVariant: '#18181B',
    textPrimary: '#FAFAFA',
    textSecondary: '#A1A1AA',
    textTertiary: '#71717A',
    textInverse: '#09090B',
    borderLight: '#27272A',
    borderDefault: '#3F3F46',
    borderDark: '#52525B',
    overlay: 'rgba(250, 250, 250, 0.04)',
    hoverOverlay: 'rgba(250, 250, 250, 0.08)',
    divider: '#27272A',
    disabled: '#3F3F46',
  },
}

export const vuetifyDefaults = {
  global: {
    ripple: false,
  },
  VBtn: {
    style: 'text-transform: none; letter-spacing: 0;',
    rounded: 'sm',
    elevation: 0,
  },
  VCard: {
    rounded: 'sm',
    elevation: 0,
  },
  VTextField: {
    rounded: 'sm',
    variant: 'outlined',
    density: 'compact',
  },
  VTextarea: {
    rounded: 'sm',
    variant: 'outlined',
    density: 'compact',
  },
  VSelect: {
    rounded: 'sm',
    variant: 'outlined',
    density: 'compact',
  },
  VAutocomplete: {
    rounded: 'sm',
    variant: 'outlined',
    density: 'compact',
  },
  VDialog: {
    rounded: 'sm',
    elevation: 4,
  },
  VChip: {
    rounded: 'sm',
  },
}

const themeConfig = {
  theme: {
    defaultTheme: 'light',
    themes: {
      light: lightTheme,
      dark: darkTheme,
    },
    variables: {
      'font-size-root': '14px',
      'letter-spacing-root': '0px',
    },
  },
  defaults: vuetifyDefaults,
}

export default themeConfig
