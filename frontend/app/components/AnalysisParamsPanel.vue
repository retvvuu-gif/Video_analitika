<script setup>
import { useAnalyticsStore } from '~/stores/analytics'

const store = useAnalyticsStore()
</script>

<template>
  <!-- 03 Классы объектов -->
  <v-card class="analytics-card pa-5 pa-md-6">
    <div class="d-flex align-center ga-3 mb-4">
      <span class="section-index">03</span>
      <span class="section-title">Классы объектов</span>
    </div>

    <div class="d-flex flex-wrap ga-2">
      <v-chip
        v-for="cls in store.classesConfig.classes"
        :key="cls.key"
        variant="flat"
        class="class-chip"
        :class="
          store.selectedClasses.includes(cls.key)
            ? 'class-chip--selected'
            : 'class-chip--unselected'
        "
        @click="store.toggleClass(cls.key)"
      >
        <span
          class="color-dot mr-2"
          :style="{ backgroundColor: cls.color }"
        />
        <span>{{ cls.label }}</span>
        <v-icon
          v-if="store.selectedClasses.includes(cls.key)"
          end
          size="15"
          color="primary"
        >
          mdi-check
        </v-icon>
      </v-chip>
    </div>

    <v-alert
      v-if="store.selectedClasses.length === 0"
      icon="mdi-alert-circle"
      variant="flat"
      density="compact"
      class="neutral-alert mt-3"
    >
      Выберите хотя бы один класс.
    </v-alert>
  </v-card>
</template>

<style scoped>
.class-chip {
  cursor: pointer;
  font-size: 13.5px !important;
  min-height: 32px !important;
  transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
}

.class-chip--unselected {
  background-color: #FFFFFF !important;
  border: 1px solid #C9CED6 !important;
  color: var(--va-text-secondary) !important;
}

.class-chip--unselected:hover {
  border-color: var(--va-border-dark) !important;
  color: var(--va-text-primary) !important;
}

.class-chip--selected {
  background-color: #EEF0F2 !important;
  border: 1.5px solid #111214 !important;
  color: #111214 !important;
  font-weight: 600 !important;
}
</style>
