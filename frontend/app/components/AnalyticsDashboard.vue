<script setup>
import { computed, ref, watch } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import {
  formatDuration,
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
  truck: '#64748B',
  bus: '#334155',
  bicycle: '#0D9488',
  motorcycle: '#92400E',
  traffic_light: '#991B1B',
}

const ECHARTS_TOOLTIP_STYLE = {
  backgroundColor: 'rgba(17, 18, 20, 0.92)',
  borderColor: 'rgba(255, 255, 255, 0.12)',
  borderWidth: 1,
  borderRadius: 12,
  padding: [10, 14],
  textStyle: {
    color: '#FFFFFF',
    fontSize: 12,
    fontFamily: 'Manrope, Segoe UI, sans-serif',
  },
}

const barMetricMode = ref('unique_tracks') // 'unique_tracks' | 'frame_detections' | 'roi_count'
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
  if (roi.value?.type === 'zone') return 'Уникальные в зоне'
  return 'Линия / зона подсчёта'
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

// График 1: Статистика по классам (одна честная ось Y, единый архитектурный тил)
const classBarOption = computed(() => {
  const rows = byClassRows.value
  const labels = rows.map((row) => row.label || row.key)

  const metricMetaMap = {
    frame_detections: {
      title: 'Обнаружения на кадрах',
      axisName: 'Обнаружений',
      field: 'frame_detections',
    },
    unique_tracks: {
      title: 'Уникальные объекты',
      axisName: 'Объектов',
      field: 'unique_tracks',
    },
    roi_count: {
      title: roi.value?.type === 'line' ? 'Пересечения линии' : 'В зоне подсчёта',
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
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      ...ECHARTS_TOOLTIP_STYLE,
    },
    legend: { show: false },
    grid: {
      left: 52,
      right: 24,
      top: 40,
      bottom: 38,
    },
    xAxis: {
      type: 'category',
      data: labels,
      axisTick: { show: false },
      axisLabel: { color: '#4B5563', fontSize: 12, interval: 0, rotate: labels.length > 5 ? 18 : 0 },
      axisLine: { lineStyle: { color: '#C9CED6' } },
    },
    yAxis: {
      type: 'value',
      name: metricMeta.axisName,
      minInterval: 1,
      nameTextStyle: { color: '#4B5563', fontSize: 12 },
      axisTick: { show: false },
      axisLine: { show: false },
      splitLine: { lineStyle: { color: '#E4E6EA', type: 'dashed' } },
      axisLabel: { color: '#4B5563', fontSize: 12 },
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
          fontSize: 12,
          formatter: ({ value }) => formatNumber(value),
        },
        data: rows.map((row) => row[metricMeta.field] ?? 0),
      },
    ],
  }
})

// График 2: Динамика по секундам (архитектурный тил + графит + тёплая охра ROI)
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
      nameTextStyle: { color: '#4B5563', fontSize: 12 },
      axisTick: { show: false },
      axisLine: { show: false },
      splitLine: { lineStyle: { color: '#E4E6EA', type: 'dashed' } },
      axisLabel: { color: '#4B5563', fontSize: 12 },
    },
  ]

  if (hasRoiCumulative) {
    yAxis.push({
      type: 'value',
      name: 'Накопл. ROI',
      nameTextStyle: { color: '#92400E', fontSize: 12 },
      axisTick: { show: false },
      axisLine: { show: false },
      splitLine: { show: false },
      axisLabel: { color: '#92400E', fontSize: 12 },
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
      name: 'Обнаружения (всего)',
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
      name: roi.value?.type === 'line' ? 'Накоплено (линия)' : 'Накоплено (зона)',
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
    },
    tooltip: {
      trigger: 'axis',
      ...ECHARTS_TOOLTIP_STYLE,
    },
    legend: {
      top: 4,
      textStyle: { color: '#4B5563', fontSize: 12 },
    },
    grid: {
      left: 48,
      right: hasRoiCumulative ? 56 : 24,
      top: 44,
      bottom: 36,
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: xData,
      axisTick: { show: false },
      axisLabel: { color: '#4B5563', fontSize: 12 },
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
  { title: 'Track ID', key: 'track_id', sortable: true },
  { title: 'Класс', key: 'class_label', sortable: true },
  { title: 'Появление', key: 'first_sec', sortable: true },
  { title: 'Исчезновение', key: 'last_sec', sortable: true },
  { title: 'Кадров', key: 'frames_seen', sortable: true },
  { title: 'Макс. уверенность', key: 'max_confidence', sortable: true },
  { title: 'Линия / зона', key: 'roi_direction', sortable: true },
]
</script>

<template>
  <div v-if="stats" class="d-flex flex-column ga-5">
    <!-- 4 карточки KPI -->
    <v-row dense>
      <!-- KPI 01: Обнаружения на кадрах -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-5">
          <div class="d-flex align-center justify-space-between mb-3 ga-2">
            <span class="kpi-eyebrow">
              <span class="mono-text mr-1">01</span> Обнаружения на кадрах
            </span>
            <div class="kpi-icon-box">
              <v-icon size="18">mdi-radar</v-icon>
            </div>
          </div>
          <div class="kpi-value">
            {{ formatNumber(stats.total_frame_detections) }}
          </div>
          <div class="text-caption secondary-text mt-2 tabular-nums">
            В среднем {{ formatNumber(stats.avg_objects_per_frame, 2) }} об./кадр · обработано
            {{ formatNumber(stats.frames_processed) }} кадр.
          </div>
        </v-card>
      </v-col>

      <!-- KPI 02: Уникальные объекты (трекинг) -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-5" :class="{ 'kpi-card--accent': trackingEnabled }">
          <div class="d-flex align-center justify-space-between mb-3 ga-2">
            <span class="kpi-eyebrow">
              <span class="mono-text mr-1">02</span> Уникальные объекты
            </span>
            <div class="kpi-icon-box">
              <v-icon size="18">mdi-account-multiple-check-outline</v-icon>
            </div>
          </div>

          <template v-if="trackingEnabled">
            <div class="kpi-value">
              {{ formatNumber(stats.total_unique_tracks) }}
            </div>
            <div class="text-caption secondary-text mt-2">
              Подсчёт по уникальным ID (ByteTrack)
            </div>
          </template>
          <template v-else>
            <div class="kpi-muted-value">Трекинг выключен</div>
            <div class="mt-2">
              <v-chip size="x-small" variant="flat" class="status-chip--neutral">
                Только покадровые обнаружения
              </v-chip>
            </div>
          </template>
        </v-card>
      </v-col>

      <!-- KPI 03: Пересечения линии / в зоне -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-5">
          <div class="d-flex align-center justify-space-between mb-3 ga-2">
            <span class="kpi-eyebrow">
              <span class="mono-text mr-1">03</span> {{ roiCardTitle }}
            </span>
            <div class="kpi-icon-box">
              <v-icon size="18">
                {{ roi?.type === 'zone' ? 'mdi-vector-polygon' : 'mdi-vector-line' }}
              </v-icon>
            </div>
          </div>

          <template v-if="!roi">
            <div class="kpi-muted-value">Не задана</div>
            <div class="text-caption secondary-text mt-2">
              Анализ выполнен без линии и зоны
            </div>
          </template>
          <template v-else-if="!trackingEnabled || stats.roi_unique_count === null">
            <div class="kpi-muted-value">Трекинг выключен</div>
            <div class="text-caption secondary-text mt-2">
              Для «{{ roi.name }}» нужен включённый трекинг
            </div>
          </template>
          <template v-else>
            <div class="kpi-value">
              {{ formatNumber(stats.roi_unique_count) }}
            </div>
            <div v-if="roi.type === 'line'" class="d-flex align-center ga-2 mt-2 flex-wrap">
              <v-chip
                size="small"
                variant="flat"
                class="tabular-nums status-chip status-chip--success"
              >
                Вход: {{ formatNumber(stats.roi_crossings_in ?? 0) }}
              </v-chip>
              <v-chip
                size="small"
                variant="flat"
                class="tabular-nums status-chip status-chip--warning"
              >
                Выход: {{ formatNumber(stats.roi_crossings_out ?? 0) }}
              </v-chip>
            </div>
            <div v-else class="text-caption secondary-text mt-2">
              Уникальных объектов в зоне «{{ roi.name }}»
            </div>
          </template>
        </v-card>
      </v-col>

      <!-- KPI 04: Скорость / пик в кадре -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-5">
          <div class="d-flex align-center justify-space-between mb-3 ga-2">
            <span class="kpi-eyebrow">
              <span class="mono-text mr-1">04</span> Скорость / пик в кадре
            </span>
            <div class="kpi-icon-box">
              <v-icon size="18">mdi-speedometer</v-icon>
            </div>
          </div>
          <div class="d-flex align-baseline ga-2 flex-wrap">
            <span class="kpi-value">{{ formatNumber(job.processing_fps, 1) }}</span>
            <span class="text-body-2 muted-text">кадр/с</span>
          </div>
          <div class="text-caption secondary-text mt-2 tabular-nums">
            Пик: <strong>{{ formatNumber(stats.peak_objects_in_frame) }}</strong> об. на
            {{ formatSeconds(stats.peak_timestamp_sec) }} · всего
            {{ formatDuration(job.processing_time_sec) }}
          </div>
        </v-card>
      </v-col>
    </v-row>

    <!-- 2 графика Apache ECharts -->
    <v-row dense>
      <!-- График 1: Статистика по классам -->
      <v-col cols="12" xl="6">
        <v-card class="analytics-card pa-5 pa-md-6 h-100">
          <div class="d-flex align-center justify-space-between flex-wrap ga-3 mb-4">
            <div class="d-flex align-center ga-3">
              <span class="section-index">02</span>
              <div>
                <div class="section-title">Статистика по классам</div>
                <div class="text-caption muted-text">
                  Выберите метрику для сравнения классов на одной шкале
                </div>
              </div>
            </div>

            <v-btn-toggle
              v-model="barMetricMode"
              mandatory
              density="compact"
              class="segmented-pill"
            >
              <v-btn value="unique_tracks" size="small" :disabled="!trackingEnabled">
                Уникальные объекты
              </v-btn>
              <v-btn value="frame_detections" size="small">
                Обнаружения на кадрах
              </v-btn>
              <v-btn value="roi_count" size="small" :disabled="!trackingEnabled || !roi">
                Линия / зона
              </v-btn>
            </v-btn-toggle>
          </div>

          <div
            v-if="byClassRows.length === 0"
            class="d-flex align-center justify-center muted-text text-body-2"
            style="height: 300px"
          >
            Объекты выбранных классов в видео не обнаружены.
          </div>
          <EChartBox v-else :option="classBarOption" height="320px" />
        </v-card>
      </v-col>

      <!-- График 2: Динамика по секундам -->
      <v-col cols="12" xl="6">
        <v-card class="analytics-card pa-5 pa-md-6 h-100">
          <div class="d-flex align-center justify-space-between flex-wrap ga-3 mb-4">
            <div class="d-flex align-center ga-3">
              <span class="section-index">03</span>
              <div>
                <div class="section-title">Динамика по секундам видео</div>
                <div class="text-caption muted-text">
                  Изменение числа обнаружений во времени и накопленный подсчёт по ROI
                </div>
              </div>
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
            class="d-flex align-center justify-center muted-text text-body-2"
            style="height: 300px"
          >
            Нет данных временной шкалы.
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
          <span class="section-title">Сводка по классам объектов</span>
        </div>
        <v-chip size="small" variant="flat" class="status-chip status-chip--neutral mono-text">
          Обнаружено классов: {{ detectedClassesCount }} из {{ totalSelectedClassesCount }}
        </v-chip>
      </div>

      <v-table density="comfortable" class="analytics-table tabular-nums">
        <thead>
          <tr>
            <th>Класс</th>
            <th class="text-right">Обнаружения на кадрах</th>
            <th class="text-right">Уникальные объекты</th>
            <th class="text-right">
              {{ roi?.type === 'line' ? 'Пересечения линии' : 'В зоне / линии' }}
            </th>
            <th class="text-right">Средняя уверенность</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="byClassRows.length === 0">
            <td colspan="5" class="text-center muted-text py-6">
              Обнаружения по выбранным классам отсутствуют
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
                <span class="text-caption muted-text mono-text">({{ row.key }})</span>
              </div>
            </td>
            <td class="text-right font-weight-semibold mono-text">
              {{ formatNumber(row.frame_detections) }}
            </td>
            <td class="text-right mono-text">
              <span v-if="trackingEnabled && row.unique_tracks !== null">
                {{ formatNumber(row.unique_tracks) }}
              </span>
              <span v-else class="text-caption muted-text">Трекинг выкл.</span>
            </td>
            <td class="text-right mono-text">
              <span v-if="trackingEnabled && roi && row.roi_count !== null">
                {{ formatNumber(row.roi_count) }}
              </span>
              <span v-else class="muted-text">—</span>
            </td>
            <td class="text-right">
              <v-chip size="x-small" variant="flat" class="accent-pill">
                {{ formatPercent(row.avg_confidence) }}
              </v-chip>
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Сворачиваемая таблица треков -->
    <v-expansion-panels variant="accordion">
      <v-expansion-panel class="analytics-card" elevation="0">
        <v-expansion-panel-title class="py-4 px-5">
          <div class="d-flex align-center ga-3 flex-wrap">
            <span class="section-index">05</span>
            <v-icon size="18" color="primary">mdi-timeline-text-outline</v-icon>
            <span class="section-title">Детальная таблица треков</span>
            <v-chip
              v-if="trackingEnabled"
              size="small"
              variant="flat"
              class="status-chip status-chip--info mono-text"
            >
              {{ trackRows.length }} треков
            </v-chip>
            <v-chip v-else size="small" variant="flat" class="status-chip status-chip--neutral">
              Трекинг выключен
            </v-chip>
          </div>
        </v-expansion-panel-title>

        <v-expansion-panel-text class="px-3 pb-4">
          <v-alert
            v-if="!trackingEnabled"
            type="info"
            variant="tonal"
            density="compact"
          >
            Для этой задачи трекинг ByteTrack был выключен — индивидуальные треки не формировались.
          </v-alert>

          <template v-else>
            <div class="d-flex align-center justify-space-between flex-wrap ga-3 mb-3">
              <v-select
                v-model="trackClassFilter"
                :items="trackClassFilterOptions"
                label="Фильтр по классу"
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
                label="Только прошедшие линию / зону"
              />
            </div>

            <v-data-table
              :headers="trackTableHeaders"
              :items="filteredTracks"
              :items-per-page="10"
              density="compact"
              class="analytics-table tabular-nums"
              no-data-text="Нет треков по выбранным условиям"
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
