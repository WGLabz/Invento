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
    VCard: { rounded: 'sm' },
    VBtn: { rounded: 'sm' },
    VChip: { rounded: 'sm' },
    VTextField: { rounded: 'sm' },
    VSelect: { rounded: 'sm' },
    VAutocomplete: { rounded: 'sm' },
    VTextarea: { rounded: 'sm' },
    VAlert: { rounded: 'sm' },
    VSheet: { rounded: 'sm' },
    VListItem: { rounded: 'sm' },
    VMenu: { rounded: 'sm' },
    VDialog: { rounded: 'sm' },
  },
})
