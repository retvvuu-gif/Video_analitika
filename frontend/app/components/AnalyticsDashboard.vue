<script setup>
import { computed, ref, watch } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import {
  formatNumber,
  formatPercent,
  formatSeconds,
  getRoiDirectionMeta,
} from '~/utils/formatters'

const props = defineProps({
  job: {
    type: Object,
    required: true,
  },
})

const store = useAnalyticsStore()

const ARCHITECTURAL_CLASS_PALETTE = {
  car: '#111214',
  person: '#0F766E',
  truck: '#475569',
  bus: '#334155',
  bicycle: '#0D9488',
  motorcycle: '#92400E',
  traffic_light: '#991B1B',
}

const ECHARTS_TOOLTIP_STYLE = {
  backgroundColor: 'rgba(17, 18, 20, 0.94)',
  borderColor: 'rgba(255, 255, 255, 0.14)',
  borderWidth: 1,
  borderRadius: 12,
  padding: [10, 14],
  textStyle: {
    color: '#FFFFFF',
    fontSize: 13,
    fontFamily: 'Manrope, Segoe UI, sans-serif',
  },
}

const barMetricMode = ref('unique_tracks')
const timelineByClass = ref(false)
const trackClassFilter = ref('all')
const trackOnlyRoi = ref(false)

const stats = computed(() => props.job?.stats || null)
const config = computed(() => props.job?.config || {})
const roi = computed(() => config.value?.roi || null)

const trackingEnabled = computed(() => {
  if (config.value?.enable_tracking === false) return false
  if (stats.value && stats.value.total_unique_tracks === null) return false
  return true
})

const byClassRows = computed(() => stats.value?.by_class || [])
const timelineRows = computed(() => stats.value?.timeline || [])
const trackRows = computed(() => stats.value?.tracks || [])

const detectedClassesCount = computed(() =>
  byClassRows.value.filter((row) => Number(row.frame_detections) > 0).length
)

const totalSelectedClassesCount = computed(() =>
  Math.max(config.value?.classes?.length || 0, byClassRows.value.length)
)

watch(
  [() => props.job?.id, trackingEnabled, roi],
  () => {
    barMetricMode.value = trackingEnabled.value ? 'unique_tracks' : 'frame_detections'
  },
  { immediate: true }
)

const roiCardTitle = computed(() => {
  if (roi.value?.type === 'line') return 'Пересечения линии'
  if (roi.value?.type === 'zone') return 'В зоне подсчёта'
  return 'Область подсчёта'
})

function getChartClassColor(key, fallback) {
  return ARCHITECTURAL_CLASS_PALETTE[key] || fallback || '#0F766E'
}

function getTrackDirectionChipClass(direction, crossedRoi, roiType) {
  const meta = getRoiDirectionMeta(direction, crossedRoi, roiType)
  if (meta.color === 'success') return 'status-chip--success'
  if (meta.color === 'warning') return 'status-chip--warning'
  if (meta.color === 'primary') return 'status-chip--info'
  return 'status-chip--neutral'
}

// График 1: Статистика по классам (одна ось Y, контрастный текст >= 13px)
const classBarOption = computed(() => {
  const rows = byClassRows.value
  const labels = rows.map((row) => row.label || row.key)

  const metricMetaMap = {
    frame_detections: {
      title: 'Обнаружения',
      axisName: 'Обнаружений',
      field: 'frame_detections',
    },
    unique_tracks: {
      title: 'Уникальные',
      axisName: 'Объектов',
      field: 'unique_tracks',
    },
    roi_count: {
      title: roi.value?.type === 'line' ? 'Линия' : 'Зона',
      axisName: 'Объектов',
      field: 'roi_count',
    },
  }

  const effectiveMode =
    barMetricMode.value === 'roi_count' && (!trackingEnabled.value || !roi.value)
      ? trackingEnabled.value
        ? 'unique_tracks'
        : 'frame_detections'
      : barMetricMode.value === 'unique_tracks' && !trackingEnabled.value
        ? 'frame_detections'
        : barMetricMode.value

  const metricMeta = metricMetaMap[effectiveMode] || metricMetaMap.frame_detections

  return {
    textStyle: {
      fontFamily: 'Manrope, Segoe UI, sans-serif',
      color: '#111214',
      fontSize: 13,
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      ...ECHARTS_TOOLTIP_STYLE,
    },
    legend: { show: false },
    grid: {
      left: 56,
      right: 24,
      top: 40,
      bottom: 42,
    },
    xAxis: {
      type: 'category',
      data: labels,
      axisTick: { show: false },
      axisLabel: { color: '#374151', fontSize: 13, interval: 0, rotate: labels.length > 5 ? 18 : 0 },
      axisLine: { lineStyle: { color: '#C9CED6' } },
    },
    yAxis: {
      type: 'value',
      name: metricMeta.axisName,
      minInterval: 1,
      nameTextStyle: { color: '#374151', fontSize: 13 },
      axisTick: { show: false },
      axisLine: { show: false },
      splitLine: { lineStyle: { color: '#E4E6EA', type: 'dashed' } },
      axisLabel: { color: '#374151', fontSize: 13 },
    },
    series: [
      {
        name: metricMeta.title,
        type: 'bar',
        barMaxWidth: 40,
        itemStyle: {
          color: '#0F766E',
          borderRadius: [8, 8, 2, 2],
        },
        emphasis: {
          itemStyle: {
            color: '#111214',
          },
        },
        label: {
          show: true,
          position: 'top',
          color: '#111214',
          fontWeight: 700,
          fontSize: 13,
          formatter: ({ value }) => formatNumber(value),
        },
        data: rows.map((row) => row[metricMeta.field] ?? 0),
      },
    ],
  }
})

// График 2: Динамика по секундам (контрастный текст >= 13px)
const timelineChartOption = computed(() => {
  const rows = timelineRows.value
  const xData = rows.map((item) => `${item.second} с`)
  const hasRoiCumulative =
    Boolean(roi.value) &&
    trackingEnabled.value &&
    rows.some((item) => item.roi_cumulative !== null && item.roi_cumulative !== undefined)

  const yAxis = [
    {
      type: 'value',
      name: 'В кадре',
      nameTextStyle: { color: '#374151', fontSize: 13 },
      axisTick: { show: false },
      axisLine: { show: false },
      splitLine: { lineStyle: { color: '#E4E6EA', type: 'dashed' } },
      axisLabel: { color: '#374151', fontSize: 13 },
    },
  ]

  if (hasRoiCumulative) {
    yAxis.push({
      type: 'value',
      name: 'ROI',
      nameTextStyle: { color: '#92400E', fontSize: 13 },
      axisTick: { show: false },
      axisLine: { show: false },
      splitLine: { show: false },
      axisLabel: { color: '#92400E', fontSize: 13 },
    })
  }

  const series = []

  if (timelineByClass.value && byClassRows.value.length > 0) {
    for (const cls of byClassRows.value) {
      const color = getChartClassColor(cls.key, cls.color || store.classColorMap[cls.key])
      series.push({
        name: cls.label || cls.key,
        type: 'line',
        smooth: 0.3,
        showSymbol: false,
        yAxisIndex: 0,
        lineStyle: { width: 2, color },
        itemStyle: { color },
        areaStyle: { opacity: 0.08, color },
        data: rows.map((item) => item.by_class?.[cls.key] ?? 0),
      })
    }
  } else {
    series.push({
      name: 'Обнаружения',
      type: 'line',
      smooth: 0.3,
      showSymbol: rows.length <= 20,
      yAxisIndex: 0,
      lineStyle: { width: 2.5, color: '#0F766E' },
      itemStyle: { color: '#0F766E' },
      areaStyle: {
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(15, 118, 110, 0.20)' },
            { offset: 1, color: 'rgba(15, 118, 110, 0.01)' },
          ],
        },
      },
      data: rows.map((item) => item.total_detections ?? 0),
    })

    const hasUniqueActive =
      trackingEnabled.value &&
      rows.some((item) => item.unique_active !== null && item.unique_active !== undefined)
    if (hasUniqueActive) {
      series.push({
        name: 'Активные треки',
        type: 'line',
        smooth: 0.3,
        showSymbol: false,
        yAxisIndex: 0,
        lineStyle: { width: 2, color: '#111214' },
        itemStyle: { color: '#111214' },
        data: rows.map((item) => item.unique_active ?? 0),
      })
    }
  }

  if (hasRoiCumulative) {
    series.push({
      name: roi.value?.type === 'line' ? 'Линия (накопл.)' : 'Зона (накопл.)',
      type: 'line',
      step: 'end',
      showSymbol: false,
      yAxisIndex: 1,
      lineStyle: { width: 2, type: 'dashed', color: '#92400E' },
      itemStyle: { color: '#92400E' },
      data: rows.map((item) => item.roi_cumulative ?? 0),
    })
  }

  return {
    textStyle: {
      fontFamily: 'Manrope, Segoe UI, sans-serif',
      color: '#111214',
      fontSize: 13,
    },
    tooltip: {
      trigger: 'axis',
      ...ECHARTS_TOOLTIP_STYLE,
    },
    legend: {
      top: 4,
      textStyle: { color: '#374151', fontSize: 13 },
    },
    grid: {
      left: 52,
      right: hasRoiCumulative ? 56 : 24,
      top: 48,
      bottom: 38,
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: xData,
      axisTick: { show: false },
      axisLabel: { color: '#374151', fontSize: 13 },
      axisLine: { lineStyle: { color: '#C9CED6' } },
    },
    yAxis,
    series,
  }
})

// Фильтрация таблицы треков
const trackClassFilterOptions = computed(() => {
  const options = [{ title: 'Все классы', value: 'all' }]
  const seen = new Set()
  for (const track of trackRows.value) {
    if (!seen.has(track.class_key)) {
      seen.add(track.class_key)
      options.push({
        title: track.class_label || store.classLabelMap[track.class_key] || track.class_key,
        value: track.class_key,
      })
    }
  }
  return options
})

const filteredTracks = computed(() => {
  return trackRows.value.filter((track) => {
    if (trackClassFilter.value !== 'all' && track.class_key !== trackClassFilter.value) {
      return false
    }
    if (trackOnlyRoi.value && !track.crossed_roi) {
      return false
    }
    return true
  })
})

const trackTableHeaders = [
  { title: 'ID', key: 'track_id', sortable: true },
  { title: 'Класс', key: 'class_label', sortable: true },
  { title: 'Начало', key: 'first_sec', sortable: true },
  { title: 'Конец', key: 'last_sec', sortable: true },
  { title: 'Кадров', key: 'frames_seen', sortable: true },
  { title: 'Уверенность', key: 'max_confidence', sortable: true },
  { title: 'ROI', key: 'roi_direction', sortable: true },
]
</script>

<template>
  <div v-if="stats" class="d-flex flex-column ga-5">
    <!-- 4 чистые KPI-карточки -->
    <v-row dense>
      <!-- KPI 1 -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-6">
          <div class="kpi-label mb-3">Обнаружения</div>
          <div class="kpi-value">
            {{ formatNumber(stats.total_frame_detections) }}
          </div>
        </v-card>
      </v-col>

      <!-- KPI 2 -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-6" :class="{ 'kpi-card--accent': trackingEnabled }">
          <div class="kpi-label mb-3">Уникальные объекты</div>
          <div v-if="trackingEnabled" class="kpi-value">
            {{ formatNumber(stats.total_unique_tracks) }}
          </div>
          <div v-else class="kpi-state-value mt-2">
            Трекинг выключен
          </div>
        </v-card>
      </v-col>

      <!-- KPI 3 -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-6">
          <div class="kpi-label mb-3">{{ roiCardTitle }}</div>

          <div v-if="!roi" class="kpi-state-value mt-2">
            Не задана
          </div>
          <div v-else-if="!trackingEnabled || stats.roi_unique_count === null" class="kpi-state-value mt-2">
            Трекинг выключен
          </div>
          <template v-else>
            <div class="kpi-value">
              {{ formatNumber(stats.roi_unique_count) }}
            </div>
            <div v-if="roi.type === 'line'" class="kpi-subline mt-2">
              Вход {{ formatNumber(stats.roi_crossings_in ?? 0) }} · Выход {{ formatNumber(stats.roi_crossings_out ?? 0) }}
            </div>
          </template>
        </v-card>
      </v-col>

      <!-- KPI 4 -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-6">
          <div class="kpi-label mb-3">Скорость / пик</div>
          <div class="d-flex align-baseline ga-2 flex-wrap">
            <span class="kpi-value">{{ formatNumber(job.processing_fps, 1) }}</span>
            <span class="text-14 secondary-text">к/с</span>
          </div>
          <div class="kpi-subline mt-2">
            Пик в кадре: {{ formatNumber(stats.peak_objects_in_frame) }}
          </div>
        </v-card>
      </v-col>
    </v-row>

    <!-- 2 графика Apache ECharts -->
    <v-row dense>
      <!-- График 1 -->
      <v-col cols="12" xl="6">
        <v-card class="analytics-card pa-5 pa-md-6 h-100">
          <div class="d-flex align-center justify-space-between flex-wrap ga-3 mb-5">
            <div class="d-flex align-center ga-3">
              <span class="section-index">02</span>
              <span class="section-title">Статистика по классам</span>
            </div>

            <v-btn-toggle
              v-model="barMetricMode"
              mandatory
              density="compact"
              class="segmented-pill"
            >
              <v-btn value="unique_tracks" size="small" :disabled="!trackingEnabled">
                Уникальные
              </v-btn>
              <v-btn value="frame_detections" size="small">
                Обнаружения
              </v-btn>
              <v-btn value="roi_count" size="small" :disabled="!trackingEnabled || !roi">
                Линия / зона
              </v-btn>
            </v-btn-toggle>
          </div>

          <div
            v-if="byClassRows.length === 0"
            class="d-flex align-center justify-center secondary-text text-14"
            style="height: 300px"
          >
            Объекты не обнаружены
          </div>
          <EChartBox v-else :option="classBarOption" height="320px" />
        </v-card>
      </v-col>

      <!-- График 2 -->
      <v-col cols="12" xl="6">
        <v-card class="analytics-card pa-5 pa-md-6 h-100">
          <div class="d-flex align-center justify-space-between flex-wrap ga-3 mb-5">
            <div class="d-flex align-center ga-3">
              <span class="section-index">03</span>
              <span class="section-title">Динамика по секундам</span>
            </div>

            <v-switch
              v-model="timelineByClass"
              color="accent"
              density="compact"
              hide-details
              label="По классам"
            />
          </div>

          <div
            v-if="timelineRows.length === 0"
            class="d-flex align-center justify-center secondary-text text-14"
            style="height: 300px"
          >
            Нет данных
          </div>
          <EChartBox v-else :option="timelineChartOption" height="320px" />
        </v-card>
      </v-col>
    </v-row>

    <!-- Таблица сводки по классам -->
    <v-card class="analytics-card pa-5 pa-md-6">
      <div class="d-flex align-center justify-space-between flex-wrap ga-2 mb-4">
        <div class="d-flex align-center ga-3">
          <span class="section-index">04</span>
          <span class="section-title">Сводка по классам</span>
        </div>
        <span class="text-13 secondary-text mono-text font-weight-semibold">
          Обнаружено классов: {{ detectedClassesCount }} из {{ totalSelectedClassesCount }}
        </span>
      </div>

      <v-table density="comfortable" class="analytics-table tabular-nums">
        <thead>
          <tr>
            <th>Класс</th>
            <th class="text-right">Обнаружения</th>
            <th class="text-right">Уникальные</th>
            <th class="text-right">
              {{ roi?.type === 'line' ? 'Линия' : 'Область' }}
            </th>
            <th class="text-right">Уверенность</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="byClassRows.length === 0">
            <td colspan="5" class="text-center secondary-text py-6">
              Обнаружения отсутствуют
            </td>
          </tr>
          <tr v-for="row in byClassRows" :key="row.key">
            <td>
              <div class="d-flex align-center ga-2">
                <span
                  class="color-dot"
                  :style="{ backgroundColor: row.color || store.classColorMap[row.key] || '#0F766E' }"
                />
                <span class="font-weight-semibold">{{ row.label || row.key }}</span>
              </div>
            </td>
            <td class="text-right font-weight-semibold mono-text">
              {{ formatNumber(row.frame_detections) }}
            </td>
            <td class="text-right mono-text">
              <span v-if="trackingEnabled && row.unique_tracks !== null">
                {{ formatNumber(row.unique_tracks) }}
              </span>
              <span v-else class="secondary-text">Выкл.</span>
            </td>
            <td class="text-right mono-text">
              <span v-if="trackingEnabled && roi && row.roi_count !== null">
                {{ formatNumber(row.roi_count) }}
              </span>
              <span v-else class="secondary-text">—</span>
            </td>
            <td class="text-right mono-text font-weight-semibold">
              {{ formatPercent(row.avg_confidence) }}
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Сворачиваемая таблица треков -->
    <v-expansion-panels variant="accordion">
      <v-expansion-panel class="analytics-card" elevation="0">
        <v-expansion-panel-title class="py-4 px-6">
          <div class="d-flex align-center ga-3 flex-wrap">
            <span class="section-index">05</span>
            <span class="section-title">Треки</span>
            <span class="text-13 secondary-text mono-text font-weight-semibold">
              {{ trackingEnabled ? trackRows.length : 'Выкл.' }}
            </span>
          </div>
        </v-expansion-panel-title>

        <v-expansion-panel-text class="px-4 pb-4">
          <div v-if="!trackingEnabled" class="text-14 secondary-text py-2">
            Трекинг был выключен.
          </div>

          <template v-else>
            <div class="d-flex align-center justify-space-between flex-wrap ga-3 mb-4">
              <v-select
                v-model="trackClassFilter"
                :items="trackClassFilterOptions"
                label="Класс"
                density="compact"
                hide-details
                style="max-width: 240px"
              />

              <v-switch
                v-if="roi"
                v-model="trackOnlyRoi"
                color="accent"
                density="compact"
                hide-details
                label="Только ROI"
              />
            </div>

            <v-data-table
              :headers="trackTableHeaders"
              :items="filteredTracks"
              :items-per-page="10"
              density="compact"
              class="analytics-table tabular-nums"
              no-data-text="Нет треков"
            >
              <template #item.track_id="{ item }">
                <span class="font-weight-semibold mono-text">#{{ item.track_id }}</span>
              </template>

              <template #item.class_label="{ item }">
                <div class="d-flex align-center ga-2">
                  <span
                    class="color-dot"
                    :style="{
                      backgroundColor: store.classColorMap[item.class_key] || '#0F766E',
                    }"
                  />
                  <span>{{ item.class_label || store.classLabelMap[item.class_key] || item.class_key }}</span>
                </div>
              </template>

              <template #item.first_sec="{ item }">
                <span class="mono-text">{{ formatSeconds(item.first_sec) }}</span>
              </template>

              <template #item.last_sec="{ item }">
                <span class="mono-text">{{ formatSeconds(item.last_sec) }}</span>
              </template>

              <template #item.frames_seen="{ item }">
                <span class="mono-text">{{ formatNumber(item.frames_seen) }}</span>
              </template>

              <template #item.max_confidence="{ item }">
                <span class="mono-text">{{ formatPercent(item.max_confidence) }}</span>
              </template>

              <template #item.roi_direction="{ item }">
                <v-chip
                  size="small"
                  variant="flat"
                  class="status-chip"
                  :class="getTrackDirectionChipClass(item.roi_direction, item.crossed_roi, roi?.type)"
                >
                  {{ getRoiDirectionMeta(item.roi_direction, item.crossed_roi, roi?.type).label }}
                </v-chip>
              </template>
            </v-data-table>
          </template>
        </v-expansion-panel-text>
      </v-expansion-panel>
    </v-expansion-panels>
  </div>
</template>
