<script setup>
import { ref } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import {
  formatDateTime,
  formatNumber,
  getJobStatusMeta,
  getRoiTypeLabel,
} from '~/utils/formatters'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: true,
  },
})

const emit = defineEmits(['update:modelValue'])

const store = useAnalyticsStore()
const jobPendingDelete = ref(null)

function askDelete(job) {
  jobPendingDelete.value = job
}

async function confirmDelete() {
  if (!jobPendingDelete.value) return
  const targetId = jobPendingDelete.value.id
  jobPendingDelete.value = null
  await store.removeJob(targetId)
}

function handleSelectJob(jobId) {
  store.selectJob(jobId)
}
</script>

<template>
  <v-navigation-drawer
    :model-value="props.modelValue"
    width="320"
    color="surface"
    class="history-drawer"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="pa-4 d-flex flex-column h-100">
      <div class="d-flex align-center justify-space-between mb-3">
        <div class="d-flex align-center ga-2">
          <span class="section-title">История задач</span>
          <v-chip size="x-small" color="primary" variant="tonal" class="tabular-nums">
            {{ store.jobs.length }}
          </v-chip>
        </div>

        <v-btn
          icon="mdi-refresh"
          variant="text"
          size="small"
          color="secondary"
          title="Обновить список задач"
          :loading="store.jobsLoading"
          @click="store.fetchJobs()"
        />
      </div>

      <v-btn
        block
        color="primary"
        variant="flat"
        prepend-icon="mdi-plus"
        class="mb-4"
        @click="store.openSetup()"
      >
        Новый анализ
      </v-btn>

      <v-alert
        v-if="store.jobsError"
        type="error"
        variant="tonal"
        density="compact"
        class="mb-3"
      >
        {{ store.jobsError }}
      </v-alert>

      <div class="flex-grow-1 overflow-y-auto pr-1">
        <div v-if="store.jobsLoading && store.jobs.length === 0" class="py-6 text-center">
          <v-progress-circular indeterminate color="primary" size="28" />
        </div>

        <div
          v-else-if="store.jobs.length === 0"
          class="analytics-subcard pa-5 text-center muted-text text-caption"
        >
          <v-icon size="32" color="secondary" class="mb-2">mdi-history</v-icon>
          <div>История пока пуста. Запустите первый анализ видео.</div>
        </div>

        <div v-else class="d-flex flex-column">
          <div
            v-for="item in store.jobs"
            :key="item.id"
            class="job-list-item pa-3 cursor-pointer"
            :class="{
              'job-list-item--active': store.selectedJobId === item.id,
            }"
            @click="handleSelectJob(item.id)"
          >
            <div class="d-flex align-start justify-space-between ga-1 mb-1">
              <div class="text-body-2 font-weight-semibold text-truncate" :title="item.filename">
                {{ item.filename }}
              </div>

              <v-btn
                icon="mdi-trash-can-outline"
                size="x-small"
                variant="text"
                color="secondary"
                title="Удалить задачу"
                :loading="store.deletingJobId === item.id"
                @click.stop="askDelete(item)"
              />
            </div>

            <div class="d-flex align-center flex-wrap ga-1 mb-2">
              <v-chip
                size="small"
                :color="getJobStatusMeta(item.status).color"
                variant="tonal"
                class="status-chip"
                :class="{ 'status-chip--success': getJobStatusMeta(item.status).color === 'success' }"
              >
                {{ getJobStatusMeta(item.status).label }}
                <template v-if="item.status === 'processing'">
                  · {{ Math.round(item.progress ?? 0) }}%
                </template>
              </v-chip>

              <v-chip v-if="item.is_demo" size="x-small" color="primary" variant="outlined">
                Демо
              </v-chip>

              <v-chip v-if="item.roi_type" size="x-small" variant="outlined" color="secondary">
                {{ getRoiTypeLabel(item.roi_type) }}
              </v-chip>
            </div>

            <v-progress-linear
              v-if="item.status === 'queued' || item.status === 'processing'"
              :model-value="item.progress ?? 0"
              :indeterminate="item.status === 'queued' && !item.progress"
              color="primary"
              height="4"
              rounded
              class="mb-2"
            />

            <div
              v-if="item.status === 'completed'"
              class="d-flex flex-wrap ga-2 text-caption muted-text tabular-nums mb-1"
            >
              <span>Кадры: {{ formatNumber(item.total_frame_detections) }}</span>
              <span>
                · Треки:
                {{
                  item.total_unique_tracks !== null
                    ? formatNumber(item.total_unique_tracks)
                    : 'выкл.'
                }}
              </span>
              <span v-if="item.roi_unique_count !== null">
                · ROI: {{ formatNumber(item.roi_unique_count) }}
              </span>
            </div>

            <div
              v-if="item.status === 'failed' && item.error_message"
              class="text-caption text-error text-truncate mb-1"
              :title="item.error_message"
            >
              {{ item.error_message }}
            </div>

            <div class="text-caption muted-text tabular-nums">
              {{ formatDateTime(item.created_at) }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Подтверждение удаления -->
    <v-dialog :model-value="Boolean(jobPendingDelete)" max-width="420" @update:model-value="!$event && (jobPendingDelete = null)">
      <v-card class="pa-5">
        <div class="text-h6 font-weight-semibold mb-2">Удалить задачу?</div>
        <div class="text-body-2 muted-text mb-5">
          Задача для файла «{{ jobPendingDelete?.filename }}», размеченное видео и её статистика будут удалены без возможности восстановления.
        </div>
        <div class="d-flex justify-end ga-2">
          <v-btn variant="text" color="secondary" @click="jobPendingDelete = null">
            Отмена
          </v-btn>
          <v-btn color="error" variant="flat" @click="confirmDelete">
            Удалить
          </v-btn>
        </div>
      </v-card>
    </v-dialog>
  </v-navigation-drawer>
</template>

<style scoped>
.history-drawer {
  border-right: 1px solid #e2e8f0 !important;
}

.cursor-pointer {
  cursor: pointer;
}
</style>
