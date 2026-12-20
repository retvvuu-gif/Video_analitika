<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useDisplay } from 'vuetify'
import { useAnalyticsStore } from '~/stores/analytics'
import { formatNumber } from '~/utils/formatters'

const store = useAnalyticsStore()
const { lgAndUp } = useDisplay()

const drawerOpen = ref(true)

const launchHint = computed(() => {
  if (!store.currentVideo) {
    return 'Сначала выберите видео или демо'
  }
  if (store.selectedClasses.length === 0) {
    return 'Выберите хотя бы один класс объектов'
  }
  if (!store.roiValidation.valid) {
    return store.roiValidation.message
  }
  return `Готово к запуску: ${store.currentVideo.filename}`
})

onMounted(async () => {
  drawerOpen.value = lgAndUp.value
  await store.init()
})

onBeforeUnmount(() => {
  store.stopPolling()
})
</script>

<template>
  <v-app>
    <!-- Верхняя стеклянная шапка -->
    <v-app-bar flat height="68" class="app-header-glass px-2 px-md-4">
      <v-app-bar-nav-icon
        color="secondary"
        @click="drawerOpen = !drawerOpen"
      />

      <div class="d-flex align-center ga-3">
        <div class="brand-mark">
          <v-icon size="18" color="white">mdi-cctv</v-icon>
        </div>
        <div class="d-flex flex-column">
          <span class="brand-title">Сервис видеоаналитики</span>
          <span class="text-caption muted-text d-none d-sm-inline" style="line-height: 1.15">
            Детекция, трекинг и подсчёт объектов
          </span>
        </div>
      </div>

      <v-spacer />

      <!-- Сегментированный переключатель разделов -->
      <v-btn-toggle
        v-model="store.activeTab"
        mandatory
        density="compact"
        class="segmented-pill mr-3 d-none d-md-flex"
      >
        <v-btn value="setup" size="small" prepend-icon="mdi-tune-variant">
          Подготовка и запуск
        </v-btn>
        <v-btn value="results" size="small" prepend-icon="mdi-chart-box-outline">
          <span>Результат и аналитика</span>
          <v-progress-circular
            v-if="store.isCurrentJobRunning"
            indeterminate
            size="13"
            width="2"
            color="accent"
            class="ml-2"
          />
        </v-btn>
      </v-btn-toggle>

      <!-- Статус бэкенда -->
      <v-chip
        size="small"
        variant="flat"
        class="mr-1 status-chip cursor-pointer"
        :class="store.backendOnline ? 'status-chip--success' : 'status-chip--error'"
        @click="store.checkHealth()"
      >
        <span
          class="status-dot mr-2"
          :style="{
            backgroundColor: store.backendOnline ? '#166534' : '#991B1B',
          }"
        />
        <span class="d-none d-sm-inline">
          {{
            store.backendOnline
              ? `Сервер готов${store.health?.model ? ` · ${store.health.model}` : ''}`
              : 'Нет связи с сервером'
          }}
        </span>
      </v-chip>
    </v-app-bar>

    <!-- Боковая панель истории задач -->
    <JobHistoryDrawer v-model="drawerOpen" />

    <!-- Основная область -->
    <v-main>
      <v-container fluid class="pa-4 pa-md-6 mx-auto" style="max-width: 1480px">
        <!-- Мобильный переключатель разделов -->
        <div class="d-flex d-md-none mb-4">
          <v-btn-toggle
            v-model="store.activeTab"
            mandatory
            density="compact"
            class="segmented-pill w-100"
          >
            <v-btn value="setup" class="flex-grow-1" size="small">Подготовка</v-btn>
            <v-btn value="results" class="flex-grow-1" size="small">
              Результат
              <v-progress-circular
                v-if="store.isCurrentJobRunning"
                indeterminate
                size="12"
                width="2"
                color="accent"
                class="ml-2"
              />
            </v-btn>
          </v-btn-toggle>
        </div>

        <!-- Предупреждение о недоступности бэкенда -->
        <v-alert
          v-if="!store.backendOnline && !store.healthLoading"
          type="error"
          variant="tonal"
          class="mb-4"
        >
          <div class="d-flex align-center justify-space-between flex-wrap ga-2">
            <div>
              <strong>Нет связи с сервером анализа.</strong>
              {{ store.healthError || `Убедитесь, что backend запущен на ${store.apiBase}.` }}
            </div>
            <v-btn
              size="small"
              class="outline-btn"
              prepend-icon="mdi-refresh"
              :loading="store.healthLoading"
              @click="store.init()"
            >
              Проверить снова
            </v-btn>
          </div>
        </v-alert>

        <!-- Плашка активной фоновой задачи при просмотре вкладки настройки -->
        <v-alert
          v-if="store.activeTab === 'setup' && store.isCurrentJobRunning && store.currentJob"
          type="info"
          variant="tonal"
          class="mb-4"
        >
          <div class="d-flex align-center justify-space-between flex-wrap ga-2">
            <div class="d-flex align-center ga-2">
              <v-progress-circular indeterminate size="18" width="2" color="accent" />
              <span class="tabular-nums">
                Выполняется анализ «{{ store.currentJob.filename }}» ({{ Math.round(store.currentJob.progress ?? 0) }}%)
              </span>
            </div>
            <v-btn size="small" class="cta-btn" @click="store.activeTab = 'results'">
              Открыть ход анализа
            </v-btn>
          </div>
        </v-alert>

        <!-- Вкладка 1: Подготовка и запуск анализа -->
        <template v-if="store.activeTab === 'setup'">
          <v-row align="stretch">
            <v-col cols="12" lg="6">
              <VideoUploadPanel />
            </v-col>
            <v-col cols="12" lg="6">
              <RoiCanvasEditor />
            </v-col>
          </v-row>

          <div class="mt-4">
            <AnalysisParamsPanel />
          </div>

          <!-- Липкая стеклянная панель запуска анализа -->
          <v-card class="sticky-launch-bar pa-4 px-md-6 mt-4">
            <v-alert
              v-if="store.jobError"
              type="error"
              variant="tonal"
              density="compact"
              class="mb-3"
              closable
              @click:close="store.jobError = null"
            >
              {{ store.jobError }}
            </v-alert>

            <div class="d-flex align-center justify-space-between flex-wrap ga-3">
              <div class="d-flex flex-column">
                <span
                  class="text-body-2 font-weight-semibold"
                  :class="{ 'secondary-text': !store.currentVideo }"
                >
                  {{
                    store.currentVideo
                      ? `${store.currentVideo.filename} · ${store.currentVideo.width}×${store.currentVideo.height}`
                      : 'Сначала выберите видео или демо'
                  }}
                </span>
                <span class="text-caption secondary-text mono-text">
                  Классов: {{ store.selectedClasses.length }} · Порог: {{ formatNumber(store.confidence, 2) }}
                  · {{ store.enableTracking ? 'ByteTrack вкл.' : 'Без трекинга' }}
                  · Шаг: ×{{ store.frameStride }}
                  · ROI:
                  {{
                    store.roiMode === 'none'
                      ? 'без зоны'
                      : store.roiMode === 'line'
                        ? `линия (${store.roiPoints.length}/2)`
                        : `зона (${store.roiPoints.length} верш.)`
                  }}
                </span>
              </div>

              <div class="d-flex align-center ga-3 flex-wrap">
                <span
                  v-if="store.currentVideo && !store.canStartAnalysis"
                  class="text-caption muted-text font-weight-medium"
                >
                  {{ launchHint }}
                </span>
                <v-btn
                  size="large"
                  height="44"
                  class="cta-btn px-6"
                  prepend-icon="mdi-play-circle-outline"
                  :loading="store.startingJob"
                  :disabled="!store.canStartAnalysis"
                  @click="store.startAnalysis()"
                >
                  Запустить анализ видео
                </v-btn>
              </div>
            </div>
          </v-card>
        </template>

        <!-- Вкладка 2: Результат и аналитика -->
        <template v-else>
          <JobResultView />
        </template>
      </v-container>
    </v-main>
  </v-app>
</template>

<style scoped>
.cursor-pointer {
  cursor: pointer;
}
</style>
