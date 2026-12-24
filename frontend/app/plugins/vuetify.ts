import { createVuetify, type ThemeDefinition } from 'vuetify'
import { aliases, mdi } from 'vuetify/iconsets/mdi'
import { ru } from 'vuetify/locale'

const minimalAnalyticsTheme: ThemeDefinition = {
  dark: false,
  colors: {
    background: '#F2F3F4',
    surface: '#FFFFFF',
    'surface-variant': '#EAECEF',
    'on-background': '#111214',
    'on-surface': '#111214',
    'on-surface-variant': '#374151',
    primary: '#111214',
    'primary-darken-1': '#23262B',
    accent: '#0F766E',
    secondary: '#374151',
    success: '#166534',
    warning: '#92400E',
    error: '#991B1B',
    info: '#0F766E',
  },
}

export default defineNuxtPlugin((nuxtApp) => {
  const vuetify = createVuetify({
    ssr: false,
    locale: {
      locale: 'ru',
      fallback: 'ru',
      messages: { ru },
    },
    icons: {
      defaultSet: 'mdi',
      aliases,
      sets: { mdi },
    },
    theme: {
      defaultTheme: 'minimalAnalyticsTheme',
      themes: {
        minimalAnalyticsTheme,
      },
    },
    defaults: {
      VAppBar: {
        flat: true,
        elevation: 0,
        height: 68,
      },
      VNavigationDrawer: {
        elevation: 0,
      },
      VCard: {
        elevation: 0,
        rounded: 'xl',
      },
      VBtn: {
        elevation: 0,
        rounded: 'pill',
        style: 'text-transform: none; letter-spacing: -0.01em; font-weight: 500;',
      },
      VBtnToggle: {
        rounded: 'pill',
        density: 'compact',
        divided: false,
      },
      VChip: {
        rounded: 'pill',
      },
      VAlert: {
        rounded: 'lg',
        variant: 'tonal',
      },
      VTextField: {
        variant: 'outlined',
        density: 'compact',
        rounded: 'lg',
        color: 'primary',
      },
      VSelect: {
        variant: 'outlined',
        density: 'compact',
        rounded: 'lg',
        color: 'primary',
      },
      VSlider: {
        color: 'accent',
      },
      VSwitch: {
        color: 'accent',
      },
      VProgressLinear: {
        color: 'accent',
      },
    },
  })

  nuxtApp.vueApp.use(vuetify)
})
