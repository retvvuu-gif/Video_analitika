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

// График 1: Статистика по классам (ECharts bar с одной честной осью Y)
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
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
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
      axisLabel: { color: '#334155', interval: 0, rotate: labels.length > 5 ? 18 : 0 },
      axisLine: { lineStyle: { color: '#CBD5E1' } },
    },
    yAxis: {
      type: 'value',
      name: metricMeta.axisName,
      minInterval: 1,
      nameTextStyle: { color: '#64748B', fontSize: 12 },
      splitLine: { lineStyle: { color: '#E2E8F0' } },
      axisLabel: { color: '#64748B' },
    },
    series: [
      {
        name: metricMeta.title,
        type: 'bar',
        barMaxWidth: 44,
        label: {
          show: true,
          position: 'top',
          color: '#0F172A',
          fontWeight: 600,
          fontSize: 12,
          formatter: ({ value }) => formatNumber(value),
        },
        data: rows.map((row) => ({
          value: row[metricMeta.field] ?? 0,
          itemStyle: {
            color: row.color || store.classColorMap[row.key] || '#2563EB',
            borderRadius: [6, 6, 0, 0],
          },
        })),
      },
    ],
  }
})

// График 2: Динамика по секундам (ECharts line/area)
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
      nameTextStyle: { color: '#64748B', fontSize: 11 },
      splitLine: { lineStyle: { color: '#E2E8F0' } },
      axisLabel: { color: '#64748B' },
    },
  ]

  if (hasRoiCumulative) {
    yAxis.push({
      type: 'value',
      name: 'Накопл. ROI',
      nameTextStyle: { color: '#D97706', fontSize: 11 },
      splitLine: { show: false },
      axisLabel: { color: '#D97706' },
    })
  }

  const series = []

  if (timelineByClass.value && byClassRows.value.length > 0) {
    for (const cls of byClassRows.value) {
      const color = cls.color || store.classColorMap[cls.key] || '#2563EB'
      series.push({
        name: cls.label || cls.key,
        type: 'line',
        smooth: true,
        showSymbol: false,
        yAxisIndex: 0,
        lineStyle: { width: 2, color },
        itemStyle: { color },
        areaStyle: { opacity: 0.12, color },
        data: rows.map((item) => item.by_class?.[cls.key] ?? 0),
      })
    }
  } else {
    series.push({
      name: 'Обнаружения (всего)',
      type: 'line',
      smooth: true,
      showSymbol: rows.length <= 20,
      yAxisIndex: 0,
      lineStyle: { width: 2.5, color: '#2563EB' },
      itemStyle: { color: '#2563EB' },
      areaStyle: {
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(37, 99, 235, 0.25)' },
            { offset: 1, color: 'rgba(37, 99, 235, 0.02)' },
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
        smooth: true,
        showSymbol: false,
        yAxisIndex: 0,
        lineStyle: { width: 2, color: '#16A34A' },
        itemStyle: { color: '#16A34A' },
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
      lineStyle: { width: 2.5, type: 'dashed', color: '#D97706' },
      itemStyle: { color: '#D97706' },
      data: rows.map((item) => item.roi_cumulative ?? 0),
    })
  }

  return {
    tooltip: {
      trigger: 'axis',
    },
    legend: {
      top: 4,
      textStyle: { color: '#334155', fontSize: 12 },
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
      axisLabel: { color: '#64748B' },
      axisLine: { lineStyle: { color: '#CBD5E1' } },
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
  <div v-if="stats" class="d-flex flex-column ga-4">
    <!-- 4 карточки KPI -->
    <v-row dense>
      <!-- KPI 1: Обнаружения на кадрах -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-4">
          <div class="d-flex align-center justify-space-between mb-2">
            <span class="text-caption font-weight-semibold muted-text">
              Обнаружения на кадрах
            </span>
            <v-avatar color="primary" variant="tonal" size="32">
              <v-icon size="18">mdi-radar</v-icon>
            </v-avatar>
          </div>
          <div class="kpi-value">
            {{ formatNumber(stats.total_frame_detections) }}
          </div>
          <div class="text-caption muted-text mt-2 tabular-nums">
            В среднем {{ formatNumber(stats.avg_objects_per_frame, 2) }} об./кадр · обработано
            {{ formatNumber(stats.frames_processed) }} кадр.
          </div>
        </v-card>
      </v-col>

      <!-- KPI 2: Уникальные объекты (трекинг) -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-4">
          <div class="d-flex align-center justify-space-between mb-2">
            <span class="text-caption font-weight-semibold muted-text">
              Уникальные объекты (трекинг)
            </span>
            <v-avatar :color="trackingEnabled ? 'success' : 'secondary'" variant="tonal" size="32">
              <v-icon size="18">mdi-account-multiple-check-outline</v-icon>
            </v-avatar>
          </div>

          <template v-if="trackingEnabled">
            <div class="kpi-value">
              {{ formatNumber(stats.total_unique_tracks) }}
            </div>
            <div class="text-caption muted-text mt-2">
              Подсчёт по уникальным ID (ByteTrack)
            </div>
          </template>
          <template v-else>
            <div class="kpi-muted-value">Трекинг выключен</div>
            <div class="mt-2">
              <v-chip size="x-small" color="secondary" variant="tonal">
                Доступны только покадровые обнаружения
              </v-chip>
            </div>
          </template>
        </v-card>
      </v-col>

      <!-- KPI 3: Пересечения линии / в зоне -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-4">
          <div class="d-flex align-center justify-space-between mb-2">
            <span class="text-caption font-weight-semibold muted-text">
              {{ roiCardTitle }}
            </span>
            <v-avatar color="warning" variant="tonal" size="32">
              <v-icon size="18">
                {{ roi?.type === 'zone' ? 'mdi-vector-polygon' : 'mdi-vector-line' }}
              </v-icon>
            </v-avatar>
          </div>

          <template v-if="!roi">
            <div class="kpi-muted-value">Не задана</div>
            <div class="text-caption muted-text mt-2">
              Анализ выполнен без линии и зоны
            </div>
          </template>
          <template v-else-if="!trackingEnabled || stats.roi_unique_count === null">
            <div class="kpi-muted-value">Трекинг выключен</div>
            <div class="text-caption muted-text mt-2">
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
                color="success"
                variant="tonal"
                class="tabular-nums status-chip status-chip--success"
              >
                Вход: {{ formatNumber(stats.roi_crossings_in ?? 0) }}
              </v-chip>
              <v-chip size="small" color="warning" variant="tonal" class="tabular-nums status-chip">
                Выход: {{ formatNumber(stats.roi_crossings_out ?? 0) }}
              </v-chip>
            </div>
            <div v-else class="text-caption muted-text mt-2">
              Уникальных объектов в зоне «{{ roi.name }}»
            </div>
          </template>
        </v-card>
      </v-col>

      <!-- KPI 4: Скорость / пик в кадре -->
      <v-col cols="12" sm="6" lg="3">
        <v-card class="kpi-card pa-4">
          <div class="d-flex align-center justify-space-between mb-2">
            <span class="text-caption font-weight-semibold muted-text">
              Скорость / пик в кадре
            </span>
            <v-avatar color="info" variant="tonal" size="32">
              <v-icon size="18">mdi-speedometer</v-icon>
            </v-avatar>
          </div>
          <div class="d-flex align-baseline ga-2 flex-wrap">
            <span class="kpi-value">{{ formatNumber(job.processing_fps, 1) }}</span>
            <span class="text-body-2 muted-text">кадр/с</span>
          </div>
          <div class="text-caption muted-text mt-2 tabular-nums">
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
        <v-card class="analytics-card pa-5 h-100">
          <div class="d-flex align-center justify-space-between flex-wrap ga-2 mb-3">
            <div>
              <div class="section-title">Статистика по классам</div>
              <div class="text-caption muted-text">
                Выберите метрику для сравнения классов на одной шкале
              </div>
            </div>

            <v-btn-toggle
              v-model="barMetricMode"
              mandatory
              density="compact"
              color="primary"
              variant="outlined"
              divided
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
        <v-card class="analytics-card pa-5 h-100">
          <div class="d-flex align-center justify-space-between flex-wrap ga-2 mb-3">
            <div>
              <div class="section-title">Динамика по секундам видео</div>
              <div class="text-caption muted-text">
                Изменение числа обнаружений во времени и накопленный подсчёт по ROI
              </div>
            </div>

            <v-switch
              v-model="timelineByClass"
              color="primary"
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
    <v-card class="analytics-card pa-5">
      <div class="d-flex align-center justify-space-between flex-wrap ga-2 mb-3">
        <div class="section-title">Сводка по классам объектов</div>
        <v-chip size="small" variant="tonal" color="secondary" class="status-chip tabular-nums">
          Обнаружено классов: {{ detectedClassesCount }} из {{ totalSelectedClassesCount }}
        </v-chip>
      </div>

      <v-table density="comfortable" class="tabular-nums">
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
                  :style="{ backgroundColor: row.color || store.classColorMap[row.key] || '#2563EB' }"
                />
                <span class="font-weight-medium">{{ row.label || row.key }}</span>
                <span class="text-caption muted-text">({{ row.key }})</span>
              </div>
            </td>
            <td class="text-right font-weight-medium">
              {{ formatNumber(row.frame_detections) }}
            </td>
            <td class="text-right">
              <span v-if="trackingEnabled && row.unique_tracks !== null">
                {{ formatNumber(row.unique_tracks) }}
              </span>
              <span v-else class="text-caption muted-text">Трекинг выкл.</span>
            </td>
            <td class="text-right">
              <span v-if="trackingEnabled && roi && row.roi_count !== null">
                {{ formatNumber(row.roi_count) }}
              </span>
              <span v-else class="muted-text">—</span>
            </td>
            <td class="text-right">
              <v-chip size="x-small" color="primary" variant="tonal">
                {{ formatPercent(row.avg_confidence) }}
              </v-chip>
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Сворачиваемая таблица треков -->
    <v-expansion-panels variant="accordion">
      <v-expansion-panel class="analytics-card" elevation="0" rounded="lg">
        <v-expansion-panel-title>
          <div class="d-flex align-center ga-3 flex-wrap">
            <v-icon color="primary">mdi-timeline-text-outline</v-icon>
            <span class="section-title">Детальная таблица треков</span>
            <v-chip
              v-if="trackingEnabled"
              size="x-small"
              color="primary"
              variant="tonal"
              class="tabular-nums"
            >
              {{ trackRows.length }} треков
            </v-chip>
            <v-chip v-else size="x-small" color="secondary" variant="tonal">
              Трекинг выключен
            </v-chip>
          </div>
        </v-expansion-panel-title>

        <v-expansion-panel-text>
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
                color="primary"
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
              class="tabular-nums"
              no-data-text="Нет треков по выбранным условиям"
            >
              <template #item.track_id="{ item }">
                <span class="font-weight-semibold">#{{ item.track_id }}</span>
              </template>

              <template #item.class_label="{ item }">
                <div class="d-flex align-center ga-2">
                  <span
                    class="color-dot"
                    :style="{
                      backgroundColor: store.classColorMap[item.class_key] || '#2563EB',
                    }"
                  />
                  <span>{{ item.class_label || store.classLabelMap[item.class_key] || item.class_key }}</span>
                </div>
              </template>

              <template #item.first_sec="{ item }">
                {{ formatSeconds(item.first_sec) }}
              </template>

              <template #item.last_sec="{ item }">
                {{ formatSeconds(item.last_sec) }}
              </template>

              <template #item.max_confidence="{ item }">
                {{ formatPercent(item.max_confidence) }}
              </template>

              <template #item.roi_direction="{ item }">
                <v-chip
                  size="small"
                  :color="getRoiDirectionMeta(item.roi_direction, item.crossed_roi, roi?.type).color"
                  variant="tonal"
                  class="status-chip"
                  :class="{
                    'status-chip--success':
                      getRoiDirectionMeta(item.roi_direction, item.crossed_roi, roi?.type).color === 'success',
                  }"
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
