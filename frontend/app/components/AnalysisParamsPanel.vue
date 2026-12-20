<script setup>
import { useAnalyticsStore } from '~/stores/analytics'
import { formatNumber } from '~/utils/formatters'

const store = useAnalyticsStore()

const strideOptions = [
  { value: 1, label: '×1' },
  { value: 2, label: '×2' },
  { value: 3, label: '×3' },
]
</script>

<template>
  <!-- 03 Параметры -->
  <v-card class="analytics-card pa-5 pa-md-6">
    <div class="d-flex align-center ga-3 mb-5">
      <span class="section-index">03</span>
      <span class="section-title">Параметры</span>
    </div>

    <v-row align="center">
      <!-- Классы объектов -->
      <v-col cols="12" lg="5">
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
          type="warning"
          variant="tonal"
          density="compact"
          class="mt-3"
        >
          Выберите хотя бы один класс.
        </v-alert>
      </v-col>

      <!-- Порог уверенности -->
      <v-col cols="12" md="6" lg="3">
        <div class="d-flex align-center justify-space-between mb-1">
          <span class="text-14 font-weight-medium">Порог</span>
          <span class="text-14 font-weight-semibold mono-text">
            {{ formatNumber(store.confidence, 2) }}
          </span>
        </div>
        <v-slider
          v-model="store.confidence"
          :min="0.1"
          :max="0.9"
          :step="0.05"
          color="accent"
          hide-details
        />
      </v-col>

      <!-- Трекинг -->
      <v-col cols="6" md="3" lg="2">
        <v-switch
          v-model="store.enableTracking"
          color="accent"
          density="compact"
          hide-details
          label="Трекинг"
        />
      </v-col>

      <!-- Шаг кадров -->
      <v-col cols="6" md="3" lg="2">
        <div class="d-flex flex-column align-start align-lg-end">
          <span class="text-14 font-weight-medium mb-2">Шаг кадров</span>
          <v-btn-toggle
            v-model="store.frameStride"
            mandatory
            density="compact"
            class="segmented-pill"
          >
            <v-btn
              v-for="opt in strideOptions"
              :key="opt.value"
              :value="opt.value"
              size="small"
              class="mono-text"
            >
              {{ opt.label }}
            </v-btn>
          </v-btn-toggle>
        </div>
      </v-col>
    </v-row>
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
