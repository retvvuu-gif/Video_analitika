<script setup lang="ts">
import type { EChartsOption, SeriesOption, YAXisComponentOption } from 'echarts'
import { computed, ref, watch } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import type { ClassStatsRow, JobDetail, RoiType, TrackRow } from '~/types/analytics'
import {
  formatNumber,
  formatPercent,
  formatSeconds,
  getRoiDirectionMeta,
} from '~/utils/formatters'

type BarMetricMode = 'unique_tracks' | 'frame_detections' | 'roi_count'

const props = defineProps<{
  job: JobDetail
}>()

const store = useAnalyticsStore()

const ARCHITECTURAL_CLASS_PALETTE: Record<string, string> = {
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
  padding: [10, 14] as [number, number],
  textStyle: {
    color: '#FFFFFF',
    fontSize: 13,
    fontFamily: 'Manrope, Segoe UI, sans-serif',
  },
}

const barMetricMode = ref<BarMetricMode>('unique_tracks')
const timelineByClass = ref<boolean>(false)
const activeResultClasses = ref<string[]>([])
const trackOnlyRoi = ref<boolean>(false)

const stats = computed(() => props.job?.stats || null)
const config = computed(() => props.job?.config || null)
const roi = computed(() => config.value?.roi || null)

const trackingEnabled = computed<boolean>(() => {
  if (config.value?.enable_tracking === false) return false
  if (stats.value && stats.value.total_unique_tracks === null) return false
  return true
})

const byClassRows = computed<ClassStatsRow[]>(() => stats.value?.by_class || [])
const timelineRows = computed(() => stats.value?.timeline || [])
const trackRows = computed<TrackRow[]>(() => stats.value?.tracks || [])

// Показываем в фильтрах только реально найденные классы (если 0 — кнопка отсутствует)
const detectedClassRows = computed<ClassStatsRow[]>(() =>
  byClassRows.value.filter((row) => Number(row.frame_detections) > 0)
)

const isFilteredByClass = computed<boolean>(
  () => activeResultClasses.value.length > 0 && activeResultClasses.value.length < detectedClassRows.value.length
)

const visibleClassRows = computed<ClassStatsRow[]>(() => {
  if (!isFilteredByClass.value) return detectedClassRows.value
  const allowed = new Set(activeResultClasses.value)
  return detectedClassRows.value.filter((row) => allowed.has(row.key))
})

const totalSelectedClassesCount = computed<number>(() =>
  Math.max(config.value?.classes?.length || 0, byClassRows.value.length)
)

watch(
  () => props.job?.id,
  () => {
    activeResultClasses.value = []
    trackOnlyRoi.value = false
  }
)

watch(
  [() => props.job?.id, trackingEnabled, roi],
  () => {
    barMetricMode.value = trackingEnabled.value ? 'unique_tracks' : 'frame_detections'
  },
  { immediate: true }
)

function toggleResultClass(key: string): void {
  const idx = activeResultClasses.value.indexOf(key)
  if (idx >= 0) {
    activeResultClasses.value.splice(idx, 1)
  } else {
    activeResultClasses.value.push(key)
  }
}

function resetResultClassFilter(): void {
  activeResultClasses.value = []
}

function getFilterChipCount(row: ClassStatsRow): number {
  if (trackingEnabled.value && row.unique_tracks !== null) {
    return row.unique_tracks
  }
  return row.frame_detections
}

// Пересчёт KPI под выбранные фильтры классов
const filteredTotalDetections = computed<number>(() => {
  if (!isFilteredByClass.value) {
    return stats.value?.total_frame_detections ?? 0
  }
  return visibleClassRows.value.reduce((acc, row) => acc + Number(row.frame_detections || 0), 0)
})

const filteredUniqueTracks = computed<number | null>(() => {
  if (!trackingEnabled.value) return null
  if (!isFilteredByClass.value) {
    return stats.value?.total_unique_tracks ?? 0
  }
  return visibleClassRows.value.reduce((acc, row) => acc + Number(row.unique_tracks || 0), 0)
})

const filteredRoiStats = computed<{
  total: number | null
  inCount: number
  outCount: number
}>(() => {
  if (!roi.value || !trackingEnabled.value || stats.value?.roi_unique_count === null) {
    return { total: null, inCount: 0, outCount: 0 }
  }
  if (!isFilteredByClass.value) {
    return {
      total: stats.value?.roi_unique_count ?? 0,
      inCount: stats.value?.roi_crossings_in ?? 0,
      outCount: stats.value?.roi_crossings_out ?? 0,
    }
  }
  const allowed = new Set(activeResultClasses.value)
  const matchingRoiTracks = trackRows.value.filter(
    (tr) => tr.crossed_roi && allowed.has(tr.class_key)
  )
  return {
    total: matchingRoiTracks.length,
    inCount: matchingRoiTracks.filter((tr) => tr.roi_direction === 'in').length,
    outCount: matchingRoiTracks.filter((tr) => tr.roi_direction === 'out').length,
  }
})

const roiCardTitle = computed<string>(() => {
  if (roi.value?.type === 'line') return 'Пересечения линии'
  if (roi.value?.type === 'zone') return 'В зоне подсчёта'
  return 'Область подсчёта'
})

function getChartClassColor(key: string, fallback?: string): string {
  return ARCHITECTURAL_CLASS_PALETTE[key] || fallback || '#0F766E'
}

function getTrackDirectionChipClass(
  direction: string | null | undefined,
  crossedRoi: boolean,
  roiType: RoiType | null | undefined
): string {
  const meta = getRoiDirectionMeta(direction, crossedRoi, roiType)
  if (meta.color === 'success') return 'status-chip--success'
  if (meta.color === 'warning') return 'status-chip--warning'
  if (meta.color === 'primary') return 'status-chip--info'
  return 'status-chip--neutral'
}

// График 1: Статистика по классам (с учётом выбранных фильтров)
const classBarOption = computed<EChartsOption>(() => {
  const rows = visibleClassRows.value
  const labels = rows.map((row) => row.label || row.key)

  const metricMetaMap: Record<
    BarMetricMode,
    { title: string; axisName: string; field: keyof Pick<ClassStatsRow, 'frame_detections' | 'unique_tracks' | 'roi_count'> }
  > = {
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

  const effectiveMode: BarMetricMode =
    barMetricMode.value === 'roi_count' && (!trackingEnabled.value || !roi.value)
      ? trackingEnabled.value
        ? 'unique_tracks'
        : 'frame_detections'
      : barMetricMode.value === 'unique_tracks' && !trackingEnabled.value
        ? 'frame_detections'
        : barMetricMode.value

  const metricMeta = metricMetaMap[effectiveMode]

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
          formatter: (params: unknown) => {
            const p = params as { value?: number }
            return formatNumber(p.value)
          },
        },
        data: rows.map((row) => Number(row[metricMeta.field] ?? 0)),
      },
    ],
  }
})

// График 2: Динамика по секундам (с чистой непересекающейся легендой)
const timelineChartOption = computed<EChartsOption>(() => {
  const rows = timelineRows.value
  const xData = rows.map((item) => `${item.second} с`)
  const hasRoiCumulative =
    !isFilteredByClass.value &&
    Boolean(roi.value) &&
    trackingEnabled.value &&
    rows.some((item) => item.roi_cumulative !== null && item.roi_cumulative !== undefined)

  const yAxis: YAXisComponentOption[] = [
    {
      type: 'value',
      name: 'В кадре',
      nameGap: 14,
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
      nameGap: 14,
      nameTextStyle: { color: '#92400E', fontSize: 13 },
      axisTick: { show: false },
      axisLine: { show: false },
      splitLine: { show: false },
      axisLabel: { color: '#92400E', fontSize: 13 },
    })
  }

  const series: SeriesOption[] = []

  if ((timelineByClass.value || isFilteredByClass.value) && visibleClassRows.value.length > 0) {
    for (const cls of visibleClassRows.value) {
      const color = getChartClassColor(cls.key, cls.color || store.classColorMap[cls.key])
      series.push({
        name: cls.label || cls.key,
        type: 'line',
        smooth: 0.3,
        showSymbol: false,
        yAxisIndex: 0,
        lineStyle: { width: 2.2, color },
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
      type: 'scroll',
      top: 0,
      left: 'center',
      itemGap: 18,
      textStyle: { color: '#374151', fontSize: 13 },
    },
    grid: {
      left: 54,
      right: hasRoiCumulative ? 56 : 24,
      top: 62,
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

// Фильтрация таблицы треков по выбранным классам и ROI
const filteredTracks = computed<TrackRow[]>(() => {
  const allowed = isFilteredByClass.value ? new Set(activeResultClasses.value) : null
  return trackRows.value.filter((track) => {
    if (allowed && !allowed.has(track.class_key)) {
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
    <!-- Фильтр по реально найденным на видео классам (если 0 — чип отсутствует) -->
    <v-card v-if="detectedClassRows.length > 0" class="analytics-card pa-4 px-md-6">
      <div class="d-flex align-center justify-space-between flex-wrap ga-3">
        <div class="d-flex align-center flex-wrap ga-2">
          <v-chip
            variant="flat"
            class="filter-chip"
            :class="!isFilteredByClass ? 'filter-chip--active' : 'filter-chip--idle'"
            @click="resetResultClassFilter"
          >
            Все классы
          </v-chip>

          <v-chip
            v-for="row in detectedClassRows"
            :key="row.key"
            variant="flat"
            class="filter-chip"
            :class="
              activeResultClasses.includes(row.key)
                ? 'filter-chip--active'
                : 'filter-chip--idle'
            "
            @click="toggleResultClass(row.key)"
          >
            <span
              class="color-dot mr-2"
              :style="{ backgroundColor: row.color || store.classColorMap[row.key] || '#0F766E' }"
            />
            <span>{{ row.label || row.key }}</span>
            <span class="mono-text ml-2 filter-chip__count">
              {{ formatNumber(getFilterChipCount(row)) }}
            </span>
          </v-chip>
        </div>

        <span class="text-13 secondary-text mono-text font-weight-semibold">
          Найдено классов: {{ detectedClassRows.length }} из {{ totalSelectedClassesCount }}
        </span>
      </div>
    </v-card>

    <!-- 4 чистые KPI-карточки -->
    <v-row dense>
      <!-- KPI 1 -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-6">
          <div class="kpi-label mb-3">Обнаружения</div>
          <div class="kpi-value">
            {{ formatNumber(filteredTotalDetections) }}
          </div>
        </v-card>
      </v-col>

      <!-- KPI 2 -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-6" :class="{ 'kpi-card--accent': trackingEnabled }">
          <div class="kpi-label mb-3">Уникальные объекты</div>
          <div v-if="trackingEnabled" class="kpi-value">
            {{ formatNumber(filteredUniqueTracks) }}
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
          <div v-else-if="!trackingEnabled || filteredRoiStats.total === null" class="kpi-state-value mt-2">
            Трекинг выключен
          </div>
          <template v-else>
            <div class="kpi-value">
              {{ formatNumber(filteredRoiStats.total) }}
            </div>
            <div v-if="roi.type === 'line'" class="kpi-subline mt-2">
              Вход {{ formatNumber(filteredRoiStats.inCount) }} · Выход {{ formatNumber(filteredRoiStats.outCount) }}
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
            v-if="visibleClassRows.length === 0"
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
              v-if="!isFilteredByClass"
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
          Показано: {{ visibleClassRows.length }} из {{ detectedClassRows.length }}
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
          <tr v-if="visibleClassRows.length === 0">
            <td colspan="5" class="text-center secondary-text py-6">
              Обнаружения отсутствуют
            </td>
          </tr>
          <tr v-for="row in visibleClassRows" :key="row.key">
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
              {{ trackingEnabled ? filteredTracks.length : 'Выкл.' }}
            </span>
          </div>
        </v-expansion-panel-title>

        <v-expansion-panel-text class="px-4 pb-4">
          <div v-if="!trackingEnabled" class="text-14 secondary-text py-2">
            Трекинг был выключен.
          </div>

          <template v-else>
            <div v-if="roi" class="d-flex align-center justify-end mb-4">
              <v-switch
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

<style scoped>
.filter-chip {
  cursor: pointer;
  font-size: 13.5px !important;
  min-height: 34px !important;
  transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
}

.filter-chip--idle {
  background-color: #FFFFFF !important;
  border: 1px solid #C9CED6 !important;
  color: var(--va-text-secondary) !important;
}

.filter-chip--idle:hover {
  border-color: var(--va-border-dark) !important;
  color: var(--va-text-primary) !important;
}

.filter-chip--active {
  background-color: #EEF0F2 !important;
  border: 1.5px solid #111214 !important;
  color: #111214 !important;
  font-weight: 600 !important;
}

.filter-chip__count {
  font-size: 12.5px;
  color: var(--va-text-secondary);
}
</style>
