import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'
import { VDataTable, VDataTableServer, VDataTableVirtual } from 'vuetify/components'
import 'vuetify/styles'
import '@mdi/font/css/materialdesignicons.css'
import { default as designTheme } from '@/theme.js'

export default createVuetify({
  components: {
    ...components,
    VDataTable,
    VDataTableServer,
    VDataTableVirtual,
  },
  directives,
  theme: designTheme.theme,
  icons: {
    defaultSet: 'mdi',
  },
  defaults: {
    global: { ripple: false },
    VCard: { rounded: 'sm', elevation: 0 },
    VBtn: { rounded: 'sm', elevation: 0, style: 'text-transform: none; letter-spacing: 0;' },
    VChip: { rounded: 'sm' },
    VTextField: { rounded: 'sm', variant: 'outlined', density: 'compact' },
    VSelect: { rounded: 'sm', variant: 'outlined', density: 'compact' },
    VAutocomplete: { rounded: 'sm', variant: 'outlined', density: 'compact' },
    VTextarea: { rounded: 'sm', variant: 'outlined', density: 'compact' },
    VAlert: { rounded: 'sm' },
    VSheet: { rounded: 'sm' },
    VListItem: { rounded: 'sm' },
    VMenu: { rounded: 'sm' },
    VDialog: { rounded: 'sm' },
  },
})
