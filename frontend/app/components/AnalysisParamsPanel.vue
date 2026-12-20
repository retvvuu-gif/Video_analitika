<script setup>
import { computed } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import { formatNumber } from '~/utils/formatters'

const store = useAnalyticsStore()

const strideOptions = [
  { value: 1, label: '1', hint: 'Каждый кадр (макс. точность)' },
  { value: 2, label: '2', hint: 'Каждый 2-й кадр (быстрее на CPU)' },
  { value: 3, label: '3', hint: 'Каждый 3-й кадр (макс. скорость на CPU)' },
]

const selectedStrideHint = computed(() => {
  const found = strideOptions.find((item) => item.value === store.frameStride)
  return found ? found.hint : `Каждый ${store.frameStride}-й кадр`
})
</script>

<template>
  <!-- 03. Параметры детекции и трекинга (полная ширина под верхним рядом) -->
  <v-card class="analytics-card pa-4 pa-md-6">
    <div class="d-flex align-center justify-space-between mb-4 flex-wrap ga-2">
      <div class="d-flex align-center ga-3">
        <span class="section-index">03</span>
        <span class="section-title">Параметры анализа</span>
      </div>

      <div class="d-flex ga-1">
        <v-btn size="x-small" variant="text" color="secondary" class="micro-action-btn" @click="store.selectDefaultClasses()">
          По умолчанию
        </v-btn>
        <v-btn size="x-small" variant="text" color="secondary" class="micro-action-btn" @click="store.selectAllClasses()">
          Все
        </v-btn>
        <v-btn size="x-small" variant="text" color="secondary" class="micro-action-btn" @click="store.clearSelectedClasses()">
          Сброс
        </v-btn>
      </div>
    </div>

    <v-row>
      <!-- Колонка 1: Классы объектов -->
      <v-col cols="12" lg="5">
        <div class="text-caption font-weight-semibold muted-text mb-2 tabular-nums">
          Классы объектов ({{ store.selectedClasses.length }} из {{ store.classesConfig.classes.length }})
        </div>

        <div class="d-flex flex-wrap ga-2">
          <v-chip
            v-for="cls in store.classesConfig.classes"
            :key="cls.key"
            variant="flat"
            size="small"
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
              size="14"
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
          Выберите хотя бы один класс объектов для запуска анализа.
        </v-alert>
      </v-col>

      <!-- Колонка 2: Порог уверенности -->
      <v-col cols="12" md="6" lg="4">
        <div class="d-flex align-center justify-space-between mb-1">
          <span class="text-body-2 font-weight-medium">Порог уверенности (confidence)</span>
          <v-chip size="small" variant="flat" class="accent-pill">
            {{ formatNumber(store.confidence, 2) }}
          </v-chip>
        </div>
        <v-slider
          v-model="store.confidence"
          :min="0.1"
          :max="0.9"
          :step="0.05"
          color="accent"
          hide-details
          thumb-label
        >
          <template #thumb-label="{ modelValue }">
            {{ formatNumber(modelValue, 2) }}
          </template>
        </v-slider>
        <div class="d-flex justify-space-between text-caption muted-text tabular-nums mb-3">
          <span>0,10 (больше находок)</span>
          <span>0,90 (строже)</span>
        </div>

        <v-switch
          v-model="store.enableTracking"
          color="accent"
          density="compact"
          hide-details
          label="Трекинг объектов (ByteTrack)"
        />
        <div class="text-caption muted-text mt-1">
          {{
            store.enableTracking
              ? 'Присваивает уникальный ID каждому объекту и считает пересечения линии/зоны.'
              : 'Выключен: только покадровые обнаружения (без уникальных треков и ROI).'
          }}
        </div>
      </v-col>

      <!-- Колонка 3: Шаг кадров -->
      <v-col cols="12" md="6" lg="3">
        <div class="text-body-2 font-weight-medium mb-2">Шаг кадров (frame stride)</div>
        <v-btn-toggle
          v-model="store.frameStride"
          mandatory
          density="compact"
          class="segmented-pill mb-2"
        >
          <v-btn
            v-for="opt in strideOptions"
            :key="opt.value"
            :value="opt.value"
            size="small"
            class="mono-text"
          >
            ×{{ opt.label }}
          </v-btn>
        </v-btn-toggle>
        <div class="text-caption muted-text">
          {{ selectedStrideHint }}. Значения 2 и 3 ускоряют обработку видео на CPU.
        </div>
      </v-col>
    </v-row>
  </v-card>
</template>

<style scoped>
.class-chip {
  cursor: pointer;
  transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
}

.class-chip--unselected {
  background-color: #FFFFFF !important;
  border: 1px solid #D6D9DF !important;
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

.micro-action-btn:hover {
  color: var(--va-text-primary) !important;
}
</style>
