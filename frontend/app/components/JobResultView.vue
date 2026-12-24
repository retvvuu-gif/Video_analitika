<script setup>
import { computed, ref, watch } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import { formatDuration, getJobStatusMeta } from '~/utils/formatters'

const store = useAnalyticsStore()
const api = useApi()
const videoPlaybackError = ref(false)

const job = computed(() => store.currentJob)
const statusMeta = computed(() => getJobStatusMeta(job.value?.status))
const statusChipClass = computed(() => {
  switch (job.value?.status) {
    case 'completed':
      return 'status-chip--success'
    case 'processing':
      return 'status-chip--warning'
    case 'failed':
      return 'status-chip--error'
    case 'queued':
      return 'status-chip--info'
    default:
      return 'status-chip--neutral'
  }
})

const outputVideoUrl = computed(() => {
  if (!job.value || job.value.status !== 'completed') return ''
  return api.getJobVideoUrl(job.value)
})

const progressValue = computed(() => {
  const raw = Number(job.value?.progress ?? 0)
  return Math.min(100, Math.max(0, Math.round(raw)))
})

watch(
  () => job.value?.id,
  () => {
    videoPlaybackError.value = false
  }
)
</script>

<template>
  <div class="d-flex flex-column ga-5">
    <!-- Загрузка выбранной задачи -->
    <v-card v-if="store.jobLoading" class="analytics-card pa-8 text-center">
      <v-progress-circular indeterminate color="accent" size="38" class="mb-3" />
      <div class="text-14 font-weight-semibold">Загрузка задачи…</div>
    </v-card>

    <!-- Ошибка запроса -->
    <v-alert
      v-else-if="store.jobError && !job"
      type="error"
      variant="tonal"
    >
      <div class="d-flex align-center justify-space-between flex-wrap ga-2">
        <span>{{ store.jobError }}</span>
        <v-btn size="small" class="outline-btn" @click="store.openSetup()">
          К настройке
        </v-btn>
      </div>
    </v-alert>

    <!-- Задача ещё не выбрана -->
    <v-card v-else-if="!job" class="analytics-card pa-10 text-center">
      <div class="page-title mb-5">Нет выбранной задачи</div>
      <v-btn class="cta-btn" @click="store.openSetup()">
        Перейти к настройке
      </v-btn>
    </v-card>

    <!-- Детали активной задачи -->
    <template v-else>
      <v-alert
        v-if="store.jobError"
        icon="mdi-alert-circle"
        variant="flat"
        density="compact"
        class="neutral-alert"
        closable
        @click:close="store.jobError = null"
      >
        {{ store.jobError }}
      </v-alert>

      <v-alert
        v-if="store.exportError"
        type="error"
        variant="tonal"
        density="compact"
        closable
        @click:close="store.exportError = null"
      >
        {{ store.exportError }}
      </v-alert>

      <!-- Шапка задачи -->
      <v-card class="analytics-card pa-5 pa-md-6">
        <div class="d-flex align-center justify-space-between flex-wrap ga-4">
          <div class="d-flex align-center flex-wrap ga-3">
            <h2 class="page-title mb-0">{{ job.filename }}</h2>
            <v-chip
              size="small"
              variant="flat"
              class="status-chip"
              :class="statusChipClass"
            >
              {{ statusMeta.label }}
            </v-chip>
            <span v-if="job.video_meta" class="text-14 secondary-text mono-text">
              {{ job.video_meta.width }}×{{ job.video_meta.height }} ·
              {{ formatDuration(job.video_meta.duration_sec) }}
            </span>
          </div>

          <div class="d-flex align-center flex-wrap ga-2">
            <template v-if="job.status === 'completed'">
              <v-btn
                size="small"
                height="38"
                class="outline-btn px-4"
                :loading="store.exportingFormat === 'json'"
                :disabled="Boolean(store.exportingFormat)"
                @click="store.exportJob(job.id, 'json')"
              >
                JSON
              </v-btn>
              <v-btn
                size="small"
                height="38"
                class="outline-btn px-4"
                :loading="store.exportingFormat === 'csv'"
                :disabled="Boolean(store.exportingFormat)"
                @click="store.exportJob(job.id, 'csv')"
              >
                CSV
              </v-btn>
            </template>

            <v-btn
              size="small"
              height="38"
              class="cta-btn px-5"
              @click="store.openSetup()"
            >
              Новый анализ
            </v-btn>
          </div>
        </div>
      </v-card>

      <!-- Прогресс обработки -->
      <v-card
        v-if="job.status === 'queued' || job.status === 'processing'"
        class="analytics-card pa-6"
      >
        <div class="d-flex align-center justify-space-between flex-wrap ga-3 mb-4">
          <div class="d-flex align-center ga-3">
            <v-progress-circular indeterminate color="accent" size="24" width="3" />
            <span class="section-title">
              {{ job.status === 'queued' ? 'В очереди…' : 'Идёт анализ…' }}
            </span>
          </div>

          <div class="progress-percent-hero">
            {{ progressValue }}%
          </div>
        </div>

        <v-progress-linear
          :model-value="progressValue"
          :indeterminate="job.status === 'queued' && progressValue === 0"
          color="accent"
          bg-color="#E6F4F1"
          height="8"
          rounded="pill"
        />
      </v-card>

      <!-- Ошибка задачи -->
      <v-alert
        v-else-if="job.status === 'failed'"
        type="error"
        variant="tonal"
      >
        <div class="text-14 font-weight-semibold mb-1">Ошибка обработки</div>
        <div class="text-14 mb-3">
          {{ job.error_message || 'Не удалось завершить обработку видео.' }}
        </div>
        <v-btn class="cta-btn" size="small" @click="store.openSetup()">
          Повторить
        </v-btn>
      </v-alert>

      <!-- Готовый результат: плеер + дашборд -->
      <template v-else-if="job.status === 'completed'">
        <v-card class="analytics-card pa-5 pa-md-6">
          <div class="d-flex align-center justify-space-between flex-wrap ga-3 mb-4">
            <div class="d-flex align-center ga-3">
              <span class="section-index">01</span>
              <span class="section-title">Размеченное видео</span>
            </div>

            <v-btn
              :href="outputVideoUrl"
              target="_blank"
              rel="noopener"
              size="small"
              height="36"
              class="outline-btn px-4"
            >
              Открыть отдельно
            </v-btn>
          </div>

          <v-alert
            v-if="videoPlaybackError"
            icon="mdi-alert-circle"
            variant="flat"
            density="compact"
            class="neutral-alert mb-3"
          >
            Не удалось воспроизвести видео в браузере — откройте файл по кнопке справа.
          </v-alert>

          <video
            :key="outputVideoUrl"
            :src="outputVideoUrl"
            controls
            playsinline
            preload="metadata"
            class="video-player-frame"
            @error="videoPlaybackError = true"
          />
        </v-card>

        <AnalyticsDashboard :job="job" />
      </template>
    </template>
  </div>
</template>
