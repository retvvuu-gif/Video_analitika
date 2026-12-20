<script setup>
import { computed, ref } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import {
  ALLOWED_VIDEO_EXTENSIONS,
  MAX_VIDEO_SIZE_MB,
  formatDuration,
  formatNumber,
} from '~/utils/formatters'

const store = useAnalyticsStore()
const fileInputRef = ref(null)
const isDragging = ref(false)

const acceptString = ALLOWED_VIDEO_EXTENSIONS.join(',')

const strideOptions = [
  { value: 1, label: '1', hint: 'Каждый кадр (макс. точность)' },
  { value: 2, label: '2', hint: 'Каждый 2-й кадр (быстрее на CPU)' },
  { value: 3, label: '3', hint: 'Каждый 3-й кадр (макс. скорость на CPU)' },
]

const selectedStrideHint = computed(() => {
  const found = strideOptions.find((item) => item.value === store.frameStride)
  return found ? found.hint : `Каждый ${store.frameStride}-й кадр`
})

const demoUnavailable = computed(
  () => store.health !== null && store.health.demo_available === false
)

function triggerFileDialog() {
  fileInputRef.value?.click()
}

async function onFileSelected(event) {
  const file = event?.target?.files?.[0]
  if (event?.target) {
    event.target.value = ''
  }
  if (!file) return
  await store.uploadVideoFile(file)
}

async function onDropFile(event) {
  isDragging.value = false
  const file = event?.dataTransfer?.files?.[0]
  if (!file) return
  await store.uploadVideoFile(file)
}
</script>

<template>
  <div class="d-flex flex-column ga-4">
    <!-- 1. Загрузка видео -->
    <v-card class="analytics-card pa-5">
      <div class="d-flex align-center justify-space-between mb-3 flex-wrap ga-2">
        <div class="d-flex align-center ga-2">
          <v-avatar color="primary" variant="tonal" size="30">
            <span class="text-body-2 font-weight-bold">1</span>
          </v-avatar>
          <span class="section-title">Видео для анализа</span>
        </div>
      </div>

      <input
        ref="fileInputRef"
        type="file"
        class="d-none"
        :accept="acceptString"
        @change="onFileSelected"
      />

      <div
        class="dropzone pa-5 text-center"
        :class="{ 'dropzone--active': isDragging }"
        @dragover.prevent="isDragging = true"
        @dragleave.prevent="isDragging = false"
        @drop.prevent="onDropFile"
        @click="triggerFileDialog"
      >
        <v-icon size="32" color="primary" class="mb-2">mdi-cloud-upload-outline</v-icon>
        <div class="text-body-2 font-weight-medium mb-1">
          Запустите демо-видео или загрузите свой файл
        </div>
        <div class="text-caption muted-text">
          Перетащите файл сюда или выберите с диска · {{ ALLOWED_VIDEO_EXTENSIONS.join(', ') }} · до {{ MAX_VIDEO_SIZE_MB }} МБ
        </div>
        <div class="d-flex align-center justify-center flex-wrap ga-3 mt-4">
          <v-btn
            color="primary"
            variant="flat"
            size="default"
            prepend-icon="mdi-movie-open-play-outline"
            :loading="store.loadingDemo"
            :disabled="store.uploadingVideo || demoUnavailable"
            @click.stop="store.loadDemo()"
          >
            Загрузить демо-видео
          </v-btn>
          <v-btn
            color="primary"
            variant="outlined"
            size="default"
            prepend-icon="mdi-file-video-outline"
            :loading="store.uploadingVideo"
            :disabled="store.loadingDemo"
            @click.stop="triggerFileDialog"
          >
            Выбрать видеофайл
          </v-btn>
        </div>
      </div>

      <v-alert
        v-if="demoUnavailable"
        type="info"
        variant="tonal"
        density="compact"
        class="mt-3"
      >
        Встроенное демо-видео недоступно на сервере — загрузите собственный видеофайл.
      </v-alert>

      <v-alert
        v-if="store.uploadError"
        type="error"
        variant="tonal"
        density="compact"
        class="mt-3"
        closable
        @click:close="store.uploadError = null"
      >
        {{ store.uploadError }}
      </v-alert>

      <div v-if="store.currentVideo" class="analytics-subcard pa-3 mt-4">
        <div class="d-flex align-center justify-space-between ga-2 flex-wrap mb-2">
          <div class="d-flex align-center ga-2 text-truncate">
            <v-icon color="success" size="20">mdi-check-circle</v-icon>
            <span class="text-body-2 font-weight-semibold text-truncate">
              {{ store.currentVideo.filename }}
            </span>
          </div>
          <v-chip
            v-if="store.currentVideo.is_demo"
            size="x-small"
            color="primary"
            variant="tonal"
          >
            Демо
          </v-chip>
        </div>

        <div class="d-flex flex-wrap ga-2 text-caption muted-text tabular-nums">
          <v-chip size="x-small" variant="outlined">
            {{ store.currentVideo.width }} × {{ store.currentVideo.height }}
          </v-chip>
          <v-chip size="x-small" variant="outlined">
            {{ formatNumber(store.currentVideo.fps, 1) }} FPS
          </v-chip>
          <v-chip size="x-small" variant="outlined">
            {{ formatNumber(store.currentVideo.frame_count) }} кадров
          </v-chip>
          <v-chip size="x-small" variant="outlined">
            {{ formatDuration(store.currentVideo.duration_sec) }}
          </v-chip>
        </div>
      </div>
    </v-card>

    <!-- 2. Параметры детекции и трекинга -->
    <v-card class="analytics-card pa-5">
      <div class="d-flex align-center justify-space-between mb-3 flex-wrap ga-2">
        <div class="d-flex align-center ga-2">
          <v-avatar color="primary" variant="tonal" size="30">
            <span class="text-body-2 font-weight-bold">2</span>
          </v-avatar>
          <span class="section-title">Параметры анализа</span>
        </div>

        <div class="d-flex ga-1">
          <v-btn size="x-small" variant="text" color="primary" @click="store.selectDefaultClasses()">
            По умолчанию
          </v-btn>
          <v-btn size="x-small" variant="text" color="secondary" @click="store.selectAllClasses()">
            Все
          </v-btn>
          <v-btn size="x-small" variant="text" color="secondary" @click="store.clearSelectedClasses()">
            Сброс
          </v-btn>
        </div>
      </div>

      <div class="text-caption font-weight-medium muted-text mb-2">
        Классы объектов ({{ store.selectedClasses.length }} из {{ store.classesConfig.classes.length }})
      </div>

      <div class="d-flex flex-wrap ga-2 mb-3">
        <v-chip
          v-for="cls in store.classesConfig.classes"
          :key="cls.key"
          :variant="store.selectedClasses.includes(cls.key) ? 'flat' : 'outlined'"
          :color="store.selectedClasses.includes(cls.key) ? 'primary' : undefined"
          class="class-chip"
          size="small"
          @click="store.toggleClass(cls.key)"
        >
          <span
            class="color-dot mr-2"
            :style="{
              backgroundColor: cls.color,
              boxShadow: store.selectedClasses.includes(cls.key)
                ? '0 0 0 2px rgba(255,255,255,0.8)'
                : 'none',
            }"
          />
          <span>{{ cls.label }}</span>
          <v-icon
            v-if="store.selectedClasses.includes(cls.key)"
            end
            size="14"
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
        class="mb-4"
      >
        Выберите хотя бы один класс объектов для запуска анализа.
      </v-alert>

      <v-divider class="my-4" />

      <!-- Порог уверенности -->
      <div class="mb-4">
        <div class="d-flex align-center justify-space-between mb-1">
          <span class="text-body-2 font-weight-medium">Порог уверенности (confidence)</span>
          <v-chip size="small" color="primary" variant="tonal" class="tabular-nums font-weight-bold">
            {{ formatNumber(store.confidence, 2) }}
          </v-chip>
        </div>
        <v-slider
          v-model="store.confidence"
          :min="0.1"
          :max="0.9"
          :step="0.05"
          color="primary"
          hide-details
          thumb-label
        >
          <template #thumb-label="{ modelValue }">
            {{ formatNumber(modelValue, 2) }}
          </template>
        </v-slider>
        <div class="d-flex justify-space-between text-caption muted-text">
          <span>0,10 (больше находок)</span>
          <span>0,90 (строже)</span>
        </div>
      </div>

      <v-divider class="my-4" />

      <!-- Трекинг ByteTrack -->
      <div class="mb-4">
        <v-switch
          v-model="store.enableTracking"
          color="primary"
          density="compact"
          hide-details
          label="Трекинг объектов (ByteTrack)"
        />
        <div class="text-caption muted-text mt-1">
          {{
            store.enableTracking
              ? 'Включён: присваивает уникальный ID каждому объекту и считает пересечения линии/зоны.'
              : 'Выключен: будут собраны только покадровые обнаружения (без уникальных треков и подсчёта ROI).'
          }}
        </div>
      </div>

      <v-divider class="my-4" />

      <!-- Шаг кадров -->
      <div>
        <div class="d-flex align-center justify-space-between mb-2 flex-wrap ga-2">
          <span class="text-body-2 font-weight-medium">Шаг кадров (frame stride)</span>
          <v-btn-toggle
            v-model="store.frameStride"
            mandatory
            color="primary"
            variant="outlined"
            density="compact"
            divided
          >
            <v-btn
              v-for="opt in strideOptions"
              :key="opt.value"
              :value="opt.value"
              size="small"
            >
              ×{{ opt.label }}
            </v-btn>
          </v-btn-toggle>
        </div>
        <div class="text-caption muted-text">
          {{ selectedStrideHint }}. Значения 2 и 3 заметно ускоряют обработку видео на CPU.
        </div>
      </div>
    </v-card>
  </div>
</template>

<style scoped>
.dropzone {
  border: 1.5px dashed #cbd5e1;
  border-radius: 12px;
  background-color: #f8fafc;
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

.dropzone:hover,
.dropzone--active {
  border-color: #2563eb;
  background-color: #eff6ff;
}

.class-chip {
  cursor: pointer;
}
</style>
