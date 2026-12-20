<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useDisplay } from 'vuetify'
import { useAnalyticsStore } from '~/stores/analytics'

const store = useAnalyticsStore()
const { lgAndUp } = useDisplay()

const drawerOpen = ref(true)

const launchIssue = computed(() => {
  if (!store.currentVideo) return ''
  if (store.selectedClasses.length === 0) return 'Выберите хотя бы один класс'
  if (!store.roiValidation.valid) return store.roiValidation.message
  return ''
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
        color="primary"
        @click="drawerOpen = !drawerOpen"
      />

      <div class="d-flex align-center ga-3">
        <div class="brand-mark">
          <v-icon size="18" color="white">mdi-cctv</v-icon>
        </div>
        <span class="brand-title">Сервис видеоаналитики</span>
      </div>

      <v-spacer />

      <!-- Сегментированный переключатель разделов -->
      <v-btn-toggle
        v-model="store.activeTab"
        mandatory
        density="compact"
        class="segmented-pill mr-3 d-none d-md-flex"
      >
        <v-btn value="setup" size="small">
          Подготовка
        </v-btn>
        <v-btn value="results" size="small">
          <span>Результат</span>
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
          {{ store.backendOnline ? 'Сервер готов' : 'Нет связи' }}
        </span>
      </v-chip>
    </v-app-bar>

    <!-- Боковая панель истории задач -->
    <JobHistoryDrawer v-model="drawerOpen" />

    <!-- Основная область -->
    <v-main>
      <v-container fluid class="pa-4 pa-md-6 mx-auto" style="max-width: 1440px">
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
          <v-row align="stretch">
            <v-col cols="12" lg="6">
              <VideoUploadPanel />
            </v-col>
            <v-col cols="12" lg="6">
              <RoiCanvasEditor />
            </v-col>
          </v-row>

          <div class="mt-5">
            <AnalysisParamsPanel />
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
