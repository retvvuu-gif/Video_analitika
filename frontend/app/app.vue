<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import logoUrl from '~/assets/images/logo.png'

const store = useAnalyticsStore()

const launchIssue = computed<string>(() => {
  if (!store.currentVideo) return ''
  if (!store.roiValidation.valid) return store.roiValidation.message || ''
  return ''
})

onMounted(async () => {
  await store.init()
})

onBeforeUnmount(() => {
  store.stopPolling()
})
</script>

<template>
  <v-app>
    <!-- Боковая панель истории задач -->
    <JobHistoryDrawer />

    <!-- Основная область -->
    <v-main>
      <v-container fluid class="pa-4 pa-md-6 mx-auto" style="max-width: 1440px">
        <!-- Лого и название без белой полосы -->
        <div class="d-flex align-center ga-4 mb-6 cursor-pointer brand-header" @click="store.openSetup()">
          <img :src="logoUrl" alt="Логотип" class="brand-logo" />
          <span class="brand-title">Сервис видеоаналитики</span>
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
              <strong>Нет связи с сервером.</strong>
              {{ store.healthError || `Проверьте ${store.apiBase}.` }}
            </div>
            <v-btn
              size="small"
              class="outline-btn"
              :loading="store.healthLoading"
              @click="store.init()"
            >
              Повторить
            </v-btn>
          </div>
        </v-alert>

        <!-- Плашка активной фоновой задачи -->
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
                Анализ «{{ store.currentJob.filename }}» — {{ Math.round(store.currentJob.progress ?? 0) }}%
              </span>
            </div>
            <v-btn size="small" class="cta-btn" @click="store.activeTab = 'results'">
              Открыть
            </v-btn>
          </div>
        </v-alert>

        <!-- Вкладка 1: Подготовка и запуск анализа -->
        <template v-if="store.activeTab === 'setup'">
          <div class="d-flex flex-column ga-5">
            <VideoUploadPanel />
            <RoiCanvasEditor />
          </div>

          <!-- Липкая стеклянная панель запуска анализа -->
          <v-card class="sticky-launch-bar pa-4 px-md-6 mt-5">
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
              <span
                class="text-14 font-weight-semibold text-truncate"
                :class="store.currentVideo ? '' : 'secondary-text'"
              >
                {{ store.currentVideo ? store.currentVideo.filename : 'Выберите видео' }}
              </span>

              <div class="d-flex align-center ga-3 flex-wrap">
                <span
                  v-if="launchIssue"
                  class="text-13 secondary-text font-weight-medium"
                >
                  {{ launchIssue }}
                </span>
                <v-btn
                  size="large"
                  height="44"
                  class="cta-btn px-6"
                  :loading="store.startingJob"
                  :disabled="!store.canStartAnalysis"
                  @click="store.startAnalysis()"
                >
                  Запустить анализ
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
