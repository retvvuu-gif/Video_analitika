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
  <!-- 01. Загрузка видео -->
  <v-card class="analytics-card pa-4 pa-md-6 h-100 d-flex flex-column">
    <div class="d-flex align-center ga-3 mb-4">
      <span class="section-index">01</span>
      <span class="section-title">Видео для анализа</span>
    </div>

    <input
      ref="fileInputRef"
      type="file"
      class="d-none"
      :accept="acceptString"
      @change="onFileSelected"
    />

    <div
      class="dropzone pa-5 text-center flex-grow-1 d-flex flex-column align-center justify-center"
      :class="{ 'dropzone--active': isDragging }"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="onDropFile"
      @click="triggerFileDialog"
    >
      <v-icon size="28" color="primary" class="mb-2">mdi-cloud-upload-outline</v-icon>
      <div class="text-body-2 font-weight-semibold mb-1">
        Запустите демо-видео или загрузите свой файл
      </div>
      <div class="text-caption muted-text">
        Перетащите файл сюда или выберите с диска · {{ ALLOWED_VIDEO_EXTENSIONS.join(', ') }} · до {{ MAX_VIDEO_SIZE_MB }} МБ
      </div>
      <div class="d-flex align-center justify-center flex-wrap ga-3 mt-4">
        <v-btn
          class="cta-btn"
          height="42"
          prepend-icon="mdi-movie-open-play-outline"
          :loading="store.loadingDemo"
          :disabled="store.uploadingVideo || demoUnavailable"
          @click.stop="store.loadDemo()"
        >
          Загрузить демо-видео
        </v-btn>
        <v-btn
          class="outline-btn"
          height="42"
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
          <v-icon color="success" size="18">mdi-check-circle</v-icon>
          <span class="text-body-2 font-weight-semibold text-truncate">
            {{ store.currentVideo.filename }}
          </span>
        </div>
        <v-chip
          v-if="store.currentVideo.is_demo"
          size="x-small"
          variant="flat"
          class="accent-pill"
        >
          Демо
        </v-chip>
      </div>

      <div class="d-flex flex-wrap ga-2">
        <v-chip size="x-small" variant="flat" class="meta-pill">
          {{ store.currentVideo.width }} × {{ store.currentVideo.height }}
        </v-chip>
        <v-chip size="x-small" variant="flat" class="meta-pill">
          {{ formatNumber(store.currentVideo.fps, 1) }} FPS
        </v-chip>
        <v-chip size="x-small" variant="flat" class="meta-pill">
          {{ formatNumber(store.currentVideo.frame_count) }} кадров
        </v-chip>
        <v-chip size="x-small" variant="flat" class="meta-pill">
          {{ formatDuration(store.currentVideo.duration_sec) }}
        </v-chip>
      </div>
    </div>
  </v-card>
</template>

<style scoped>
.dropzone {
  min-height: 170px;
  border: 1px dashed var(--va-border-strong);
  border-radius: var(--va-radius-media);
  background-color: #F7F8F9;
  cursor: pointer;
  transition: border-color 0.16s ease, background-color 0.16s ease;
}

.dropzone:hover,
.dropzone--active {
  border-color: var(--va-accent);
  background-color: var(--va-accent-soft);
}
</style>
