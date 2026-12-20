<script setup>
import { ref } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import { formatNumber, getJobStatusMeta } from '~/utils/formatters'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: true,
  },
})

const emit = defineEmits(['update:modelValue'])

const store = useAnalyticsStore()
const jobPendingDelete = ref(null)

function getStatusChipClass(status) {
  switch (status) {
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
}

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
    width="304"
    class="history-drawer"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="pa-4 d-flex flex-column h-100">
      <div class="d-flex align-center justify-space-between mb-4">
        <div class="d-flex align-center ga-2">
          <span class="section-title">История</span>
          <span class="text-13 secondary-text mono-text font-weight-semibold">
            {{ store.jobs.length }}
          </span>
        </div>

        <v-btn
          icon="mdi-refresh"
          variant="text"
          size="small"
          color="primary"
          title="Обновить"
          :loading="store.jobsLoading"
          @click="store.fetchJobs()"
        />
      </div>

      <v-btn
        variant="outlined"
        height="44"
        class="w-100 new-analysis-btn mb-4"
        prepend-icon="mdi-plus"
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
          <v-progress-circular indeterminate color="accent" size="28" />
        </div>

        <div
          v-else-if="store.jobs.length === 0"
          class="py-6 text-center text-14 secondary-text"
        >
          История пуста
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
            <div class="d-flex align-center justify-space-between ga-2 mb-2">
              <div class="text-14 font-weight-semibold text-truncate" :title="item.filename">
                {{ item.filename }}
              </div>

              <v-btn
                icon="mdi-trash-can-outline"
                size="x-small"
                variant="text"
                color="secondary"
                title="Удалить"
                :loading="store.deletingJobId === item.id"
                @click.stop="askDelete(item)"
              />
            </div>

            <div class="mb-2">
              <v-chip
                size="small"
                variant="flat"
                class="status-chip"
                :class="getStatusChipClass(item.status)"
              >
                {{ getJobStatusMeta(item.status).label }}
                <template v-if="item.status === 'processing'">
                  · {{ Math.round(item.progress ?? 0) }}%
                </template>
              </v-chip>
            </div>

            <v-progress-linear
              v-if="item.status === 'queued' || item.status === 'processing'"
              :model-value="item.progress ?? 0"
              :indeterminate="item.status === 'queued' && !item.progress"
              color="accent"
              bg-color="#E6F4F1"
              height="3"
              rounded="pill"
              class="mb-2"
            />

            <div
              v-if="item.status === 'completed'"
              class="history-metrics-row text-13 secondary-text mono-text"
            >
              <span>Кадры: {{ formatNumber(item.total_frame_detections) }}</span>
              <span v-if="item.total_unique_tracks !== null">
                Треки: {{ formatNumber(item.total_unique_tracks) }}
              </span>
              <span v-if="item.roi_unique_count !== null">
                ROI: {{ formatNumber(item.roi_unique_count) }}
              </span>
            </div>

            <div
              v-if="item.status === 'failed' && item.error_message"
              class="text-13 text-error text-truncate"
              :title="item.error_message"
            >
              {{ item.error_message }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Подтверждение удаления -->
    <v-dialog
      :model-value="Boolean(jobPendingDelete)"
      max-width="400"
      @update:model-value="!$event && (jobPendingDelete = null)"
    >
      <v-card class="analytics-card pa-6">
        <div class="section-title mb-2">Удалить задачу?</div>
        <div class="text-14 secondary-text mb-5">
          «{{ jobPendingDelete?.filename }}» и её результаты будут удалены.
        </div>
        <div class="d-flex justify-end ga-2">
          <v-btn class="outline-btn" @click="jobPendingDelete = null">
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
.cursor-pointer {
  cursor: pointer;
}

.new-analysis-btn {
  flex: 0 0 auto !important;
  height: 44px !important;
  min-height: 44px !important;
  max-height: 44px !important;
  background-color: #FFFFFF !important;
  border: 1px solid var(--va-border-dark) !important;
  color: var(--va-text-primary) !important;
  font-size: 14px !important;
  font-weight: 600 !important;
}

.new-analysis-btn:hover {
  background-color: var(--va-bg-subtle) !important;
}

.history-metrics-row {
  display: flex;
  flex-wrap: wrap;
  column-gap: 12px;
  row-gap: 4px;
}
</style>
