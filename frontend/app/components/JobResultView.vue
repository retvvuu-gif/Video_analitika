<script setup>
import { computed, ref, watch } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import {
  formatDateTime,
  formatDuration,
  formatNumber,
  getJobStatusMeta,
  getRoiTypeLabel,
} from '~/utils/formatters'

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
      <v-progress-circular indeterminate color="accent" size="40" class="mb-3" />
      <div class="text-body-1 font-weight-semibold">Загружаем данные задачи…</div>
    </v-card>

    <!-- Ошибка запроса -->
    <v-alert
      v-else-if="store.jobError && !job"
      type="error"
      variant="tonal"
      class="mb-2"
    >
      <div class="d-flex align-center justify-space-between flex-wrap ga-2">
        <span>{{ store.jobError }}</span>
        <v-btn size="small" class="outline-btn" @click="store.openSetup()">
          Вернуться к настройке
        </v-btn>
      </div>
    </v-alert>

    <!-- Задача ещё не выбрана -->
    <v-card v-else-if="!job" class="analytics-card pa-10 text-center">
      <v-icon size="44" color="secondary" class="mb-3">mdi-chart-areaspline</v-icon>
      <div class="page-title mb-1">Нет выбранной задачи анализа</div>
      <div class="text-body-2 muted-text mb-5">
        Загрузите видео и запустите анализ либо выберите готовую задачу из истории слева.
      </div>
      <v-btn class="cta-btn" prepend-icon="mdi-plus-circle-outline" @click="store.openSetup()">
        Перейти к настройке анализа
      </v-btn>
    </v-card>

    <!-- Детали активной задачи -->
    <template v-else>
      <v-alert
        v-if="store.jobError"
        type="warning"
        variant="tonal"
        density="compact"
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
        <div class="d-flex align-start justify-space-between flex-wrap ga-4">
          <div>
            <div class="d-flex align-center flex-wrap ga-2 mb-2">
              <h2 class="page-title mb-0">{{ job.filename }}</h2>
              <v-chip
                size="small"
                variant="flat"
                :prepend-icon="statusMeta.icon"
                class="status-chip"
                :class="statusChipClass"
              >
                {{ statusMeta.label }}
              </v-chip>
              <v-chip v-if="job.is_demo" size="x-small" variant="flat" class="meta-pill">
                Демо
              </v-chip>
            </div>

            <div class="d-flex align-center flex-wrap ga-2 text-caption secondary-text mono-text">
              <span>Создана: {{ formatDateTime(job.created_at) }}</span>
              <span v-if="job.video_meta">
                · {{ job.video_meta.width }}×{{ job.video_meta.height }} ·
                {{ formatNumber(job.video_meta.fps, 1) }} FPS ·
                {{ formatDuration(job.video_meta.duration_sec) }}
              </span>
              <span v-if="job.config">
                · Порог: {{ formatNumber(job.config.confidence, 2) }}
                · Шаг: ×{{ job.config.frame_stride }}
                · {{ job.config.enable_tracking ? 'Трекинг вкл.' : 'Трекинг выкл.' }}
                · ROI: {{ getRoiTypeLabel(job.config.roi?.type) }}
              </span>
            </div>
          </div>

          <div class="d-flex align-center flex-wrap ga-2">
            <template v-if="job.status === 'completed'">
              <v-btn
                size="small"
                class="outline-btn"
                prepend-icon="mdi-code-json"
                :loading="store.exportingFormat === 'json'"
                :disabled="Boolean(store.exportingFormat)"
                @click="store.exportJob(job.id, 'json')"
              >
                Экспорт JSON
              </v-btn>
              <v-btn
                size="small"
                class="outline-btn"
                prepend-icon="mdi-file-delimited-outline"
                :loading="store.exportingFormat === 'csv'"
                :disabled="Boolean(store.exportingFormat)"
                @click="store.exportJob(job.id, 'csv')"
              >
                Экспорт CSV
              </v-btn>
            </template>

            <v-btn
              size="small"
              class="cta-btn"
              prepend-icon="mdi-plus"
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
            <v-progress-circular indeterminate color="accent" size="26" width="3" />
            <div>
              <div class="text-body-1 font-weight-semibold">
                {{
                  job.status === 'queued'
                    ? 'Задача поставлена в очередь на обработку…'
                    : 'Идёт детекция и анализ кадров видео…'
                }}
              </div>
              <div class="text-caption muted-text">
                Статус обновляется автоматически каждые 1,5 секунды
              </div>
            </div>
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
        prominent
      >
        <div class="text-subtitle-1 font-weight-semibold mb-1">
          Ошибка при обработке видео
        </div>
        <div class="text-body-2 mb-3">
          {{ job.error_message || 'Сервер не смог завершить обработку видеофайла.' }}
        </div>
        <v-btn class="cta-btn" size="small" @click="store.openSetup()">
          Изменить параметры и повторить
        </v-btn>
      </v-alert>

      <!-- Готовый результат: плеер + дашборд -->
      <template v-else-if="job.status === 'completed'">
        <v-card class="analytics-card pa-5 pa-md-6">
          <div class="d-flex align-center justify-space-between flex-wrap ga-2 mb-4">
            <div class="d-flex align-center ga-3">
              <span class="section-index">01</span>
              <div>
                <div class="section-title">Размеченное видео</div>
                <div class="text-caption muted-text">
                  Рамки объектов, идентификаторы треков и контрольная линия/зона
                </div>
              </div>
            </div>

            <v-btn
              :href="outputVideoUrl"
              target="_blank"
              rel="noopener"
              size="small"
              class="outline-btn"
              append-icon="mdi-open-in-new"
            >
              Открыть видео отдельно
            </v-btn>
          </div>

          <v-alert
            v-if="videoPlaybackError"
            type="warning"
            variant="tonal"
            density="compact"
            class="mb-3"
          >
            Браузер не смог воспроизвести видео напрямую. Вы можете открыть файл по ссылке справа или проверить кодек H.264/FFmpeg на бэкенде.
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
