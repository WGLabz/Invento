export const lightTheme = {
  dark: false,
  colors: {
    primary: '#09090B',
    primaryLight: '#27272A',
    primaryDark: '#000000',
    secondary: '#3F3F46',
    secondaryLight: '#52525B',
    secondaryDark: '#18181B',
    success: '#18181B',
    successLight: '#3F3F46',
    successDark: '#000000',
    warning: '#52525B',
    warningLight: '#71717A',
    warningDark: '#27272A',
    error: '#18181B',
    errorLight: '#3F3F46',
    errorDark: '#000000',
    info: '#3F3F46',
    infoLight: '#71717A',
    infoDark: '#18181B',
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
    },
    variables: {
      'font-size-root': '14px',
      'letter-spacing-root': '0px',
    },
  },
  defaults: vuetifyDefaults,
}

export default themeConfig
