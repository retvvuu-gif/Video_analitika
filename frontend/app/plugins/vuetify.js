import { createVuetify } from 'vuetify'
import { aliases, mdi } from 'vuetify/iconsets/mdi'
import { ru } from 'vuetify/locale'

const lightAnalyticsTheme = {
  dark: false,
  colors: {
    background: '#F4F6FA',
    surface: '#FFFFFF',
    'surface-variant': '#EEF2F7',
    primary: '#2563EB',
    'primary-darken-1': '#1D4ED8',
    secondary: '#475569',
    success: '#166534',
    warning: '#D97706',
    error: '#DC2626',
    info: '#0891B2',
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
      defaultTheme: 'lightAnalyticsTheme',
      themes: {
        lightAnalyticsTheme,
      },
    },
    defaults: {
      VCard: {
        elevation: 0,
        rounded: 'lg',
      },
      VBtn: {
        rounded: 'lg',
        style: 'text-transform: none; letter-spacing: 0;',
      },
      VAlert: {
        rounded: 'lg',
      },
      VChip: {
        rounded: 'lg',
      },
      VTextField: {
        variant: 'outlined',
        density: 'comfortable',
      },
      VSelect: {
        variant: 'outlined',
        density: 'comfortable',
      },
    },
  })

  nuxtApp.vueApp.use(vuetify)
})
