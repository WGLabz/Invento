import { createVuetify } from 'vuetify'
import 'vuetify/styles'
import '@mdi/font/css/materialdesignicons.css'
import { default as designTheme, vuetifyDefaults } from '@/theme.js'

export default createVuetify({
  theme: designTheme.theme,
  icons: {
    defaultSet: 'mdi',
  },
  defaults: vuetifyDefaults,
})
