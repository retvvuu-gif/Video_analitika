<script setup>
import { computed, ref } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import { ALLOWED_VIDEO_EXTENSIONS } from '~/utils/formatters'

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
  <!-- 01 Видео -->
  <v-card class="analytics-card pa-5 pa-md-6 h-100 d-flex flex-column">
    <div class="d-flex align-center ga-3 mb-5">
      <span class="section-index">01</span>
      <span class="section-title">Видео</span>
    </div>

    <input
      ref="fileInputRef"
      type="file"
      class="d-none"
      :accept="acceptString"
      @change="onFileSelected"
    />

    <div
      class="dropzone pa-6 flex-grow-1 d-flex flex-column align-center justify-center"
      :class="{ 'dropzone--active': isDragging }"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="onDropFile"
      @click="triggerFileDialog"
    >
      <div class="d-flex align-center justify-center flex-wrap ga-3">
        <v-btn
          class="cta-btn"
          height="44"
          :loading="store.loadingDemo"
          :disabled="store.uploadingVideo || demoUnavailable"
          @click.stop="store.loadDemo()"
        >
          Демо-видео
        </v-btn>
        <v-btn
          class="outline-btn px-5"
          height="44"
          :loading="store.uploadingVideo"
          :disabled="store.loadingDemo"
          @click.stop="triggerFileDialog"
        >
          Выбрать файл
        </v-btn>
      </div>
    </div>

    <v-alert
      v-if="demoUnavailable"
      type="info"
      variant="tonal"
      density="compact"
      class="mt-4"
    >
      Демо-видео недоступно — выберите свой файл.
    </v-alert>

    <v-alert
      v-if="store.uploadError"
      type="error"
      variant="tonal"
      density="compact"
      class="mt-4"
      closable
      @click:close="store.uploadError = null"
    >
      {{ store.uploadError }}
    </v-alert>

    <div
      v-if="store.currentVideo"
      class="d-flex align-center justify-space-between ga-3 flex-wrap mt-4 pt-4 video-meta-row"
    >
      <span class="text-14 font-weight-semibold text-truncate">
        {{ store.currentVideo.filename }}
      </span>
      <span class="text-14 secondary-text mono-text">
        {{ store.currentVideo.width }} × {{ store.currentVideo.height }}
      </span>
    </div>
  </v-card>
</template>

<style scoped>
.dropzone {
  min-height: 176px;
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

.video-meta-row {
  border-top: 1px solid var(--va-border-subtle);
}
</style>
