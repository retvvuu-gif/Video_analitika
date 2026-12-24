<script setup lang="ts">
import { computed, ref } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import { ALLOWED_VIDEO_EXTENSIONS } from '~/utils/formatters'

const store = useAnalyticsStore()
const fileInputRef = ref<HTMLInputElement | null>(null)
const isDragging = ref<boolean>(false)

const acceptString = ALLOWED_VIDEO_EXTENSIONS.join(',')

const demoUnavailable = computed<boolean>(
  () => store.health !== null && store.health.demo_available === false
)

function triggerFileDialog(): void {
  fileInputRef.value?.click()
}

async function onFileSelected(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement | null
  const file = input?.files?.[0]
  if (input) {
    input.value = ''
  }
  if (!file) return
  await store.uploadVideoFile(file)
}

async function onDropFile(event: DragEvent): Promise<void> {
  isDragging.value = false
  const file = event.dataTransfer?.files?.[0]
  if (!file) return
  await store.uploadVideoFile(file)
}
</script>

<template>
  <!-- 01 Видео -->
  <v-card
    class="analytics-card pa-5 pa-md-6"
    :class="{ 'video-card--dragging': isDragging }"
    @dragover.prevent="isDragging = true"
    @dragleave.prevent="isDragging = false"
    @drop.prevent="onDropFile"
  >
    <input
      ref="fileInputRef"
      type="file"
      class="d-none"
      :accept="acceptString"
      @change="onFileSelected"
    />

    <div class="d-flex align-center justify-space-between flex-wrap ga-4">
      <div class="d-flex align-center ga-3 flex-wrap">
        <span class="section-index">01</span>
        <span class="section-title">Видео</span>
        <span
          v-if="store.currentVideo"
          class="text-14 secondary-text mono-text ml-2"
        >
          {{ store.currentVideo.filename }} · {{ store.currentVideo.width }} × {{ store.currentVideo.height }}
        </span>
      </div>

      <div class="d-flex align-center flex-wrap ga-3">
        <v-btn
          class="cta-btn upload-action-btn"
          height="48"
          :loading="store.loadingDemo"
          :disabled="store.uploadingVideo || demoUnavailable"
          @click="store.loadDemo()"
        >
          Демо-видео
        </v-btn>
        <v-btn
          class="outline-btn upload-action-btn"
          height="48"
          :loading="store.uploadingVideo"
          :disabled="store.loadingDemo"
          @click="triggerFileDialog"
        >
          Выбрать файл
        </v-btn>
      </div>
    </div>

    <v-alert
      v-if="demoUnavailable"
      icon="mdi-alert-circle"
      variant="flat"
      density="compact"
      class="neutral-alert mt-4"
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
  </v-card>
</template>

<style scoped>
.video-card--dragging {
  border-color: var(--va-accent) !important;
  background-color: var(--va-accent-soft) !important;
}

.upload-action-btn {
  padding-inline: 26px !important;
  font-size: 15px !important;
}
</style>
