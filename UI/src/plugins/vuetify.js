import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'
import { VDataTable, VDataTableServer, VDataTableVirtual } from 'vuetify/components'
import 'vuetify/styles'
import '@mdi/font/css/materialdesignicons.css'
import { default as designTheme, vuetifyDefaults } from '@/theme.js'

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
  defaults: vuetifyDefaults,
})
