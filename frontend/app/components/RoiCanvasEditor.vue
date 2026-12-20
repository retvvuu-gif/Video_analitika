<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import { clampNormalized } from '~/utils/formatters'

const store = useAnalyticsStore()

const canvasRef = ref(null)
const containerRef = ref(null)

const imageObj = ref(null)
const imageLoading = ref(false)
const imageError = ref(null)
const hoverPoint = ref(null)
const dragIndex = ref(-1)
const naturalSize = ref({ width: 1280, height: 720 })

let resizeObserver = null

const modeHint = computed(() => {
  if (store.roiMode === 'none') {
    return 'Объекты будут распознаваться по всему кадру без линии и зоны подсчёта.'
  }
  if (store.roiMode === 'line') {
    if (store.roiPoints.length === 0) {
      return 'Кликните на кадре в 2 точках, чтобы провести линию подсчёта пересечений.'
    }
    if (store.roiPoints.length === 1) {
      return 'Поставьте вторую точку линии. После этого точки можно перетаскивать.'
    }
    return 'Линия готова. Вы можете перетаскивать маркеры 1 и 2 для точной настройки.'
  }
  if (store.roiMode === 'zone') {
    if (store.roiClosed) {
      return `Полигон замкнут (${store.roiPoints.length} вершин). Вершины можно перетаскивать мышкой.`
    }
    if (store.roiPoints.length < 3) {
      return `Кликайте на кадре, чтобы расставить вершины зоны (нужно от 3 до 12 точек, сейчас: ${store.roiPoints.length}).`
    }
    return `Точек: ${store.roiPoints.length} из 12. Нажмите «Замкнуть» или кликните по первой точке (1).`
  }
  return ''
})

const canvasStatusBadge = computed(() => {
  if (store.roiMode === 'line') {
    return `Линия · ${store.roiPoints.length}/2`
  }
  if (store.roiMode === 'zone') {
    return `Зона · ${store.roiPoints.length}/12${store.roiClosed ? ' · замкнута' : ''}`
  }
  return 'Полный кадр'
})

function loadPreviewImage(url) {
  imageError.value = null
  if (!url) {
    imageObj.value = null
    imageLoading.value = false
    return
  }

  imageLoading.value = true
  const img = new Image()
  img.crossOrigin = 'anonymous'
  img.onload = () => {
    imageObj.value = img
    naturalSize.value = {
      width: img.naturalWidth || store.currentVideo?.width || 1280,
      height: img.naturalHeight || store.currentVideo?.height || 720,
    }
    imageLoading.value = false
    nextTick(() => drawCanvas())
  }
  img.onerror = () => {
    imageObj.value = null
    imageLoading.value = false
    imageError.value = 'Не удалось загрузить превью-кадр видео. Проверьте подключение к бэкенду.'
  }
  img.src = url
}

function getCanvasMetrics() {
  const canvas = canvasRef.value
  const container = containerRef.value
  if (!canvas || !container) return null

  const cssWidth = Math.max(240, container.clientWidth)
  const ratio = naturalSize.value.height / Math.max(1, naturalSize.value.width)
  const cssHeight = Math.round(cssWidth * ratio)
  const dpr = Math.min(window.devicePixelRatio || 1, 2)

  return { canvas, cssWidth, cssHeight, dpr }
}

function drawCanvas() {
  const metrics = getCanvasMetrics()
  if (!metrics) return
  const { canvas, cssWidth, cssHeight, dpr } = metrics

  if (canvas.width !== Math.round(cssWidth * dpr) || canvas.height !== Math.round(cssHeight * dpr)) {
    canvas.width = Math.round(cssWidth * dpr)
    canvas.height = Math.round(cssHeight * dpr)
  }
  canvas.style.width = `${cssWidth}px`
  canvas.style.height = `${cssHeight}px`

  const ctx = canvas.getContext('2d')
  if (!ctx) return

  ctx.save()
  ctx.scale(dpr, dpr)
  ctx.clearRect(0, 0, cssWidth, cssHeight)

  if (imageObj.value) {
    ctx.drawImage(imageObj.value, 0, 0, cssWidth, cssHeight)
  } else {
    ctx.fillStyle = '#111214'
    ctx.fillRect(0, 0, cssWidth, cssHeight)
  }

  const pts = store.roiPoints.map((pt) => ({
    x: pt.x * cssWidth,
    y: pt.y * cssHeight,
  }))

  if (store.roiMode === 'line' && pts.length > 0) {
    drawLineOverlay(ctx, pts, cssWidth, cssHeight)
  } else if (store.roiMode === 'zone' && pts.length > 0) {
    drawZoneOverlay(ctx, pts, cssWidth, cssHeight)
  }

  ctx.restore()
}

function drawPointMarker(ctx, x, y, index, highlight = false) {
  ctx.save()
  ctx.beginPath()
  ctx.arc(x, y, highlight ? 11 : 9, 0, Math.PI * 2)
  ctx.fillStyle = highlight ? '#16A34A' : '#111214'
  ctx.fill()
  ctx.lineWidth = 2.5
  ctx.strokeStyle = '#FFFFFF'
  ctx.stroke()

  ctx.fillStyle = '#FFFFFF'
  ctx.font = '600 10px "JetBrains Mono", monospace'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(String(index + 1), x, y + 0.5)
  ctx.restore()
}

function drawBadge(ctx, text, x, y) {
  if (!text) return
  ctx.save()
  ctx.font = '600 12px Manrope, "Segoe UI", sans-serif'
  const paddingX = 12
  const textWidth = ctx.measureText(text).width
  const boxW = textWidth + paddingX * 2
  const boxH = 26
  const left = Math.max(8, x - boxW / 2)
  const top = Math.max(8, y - boxH / 2)

  ctx.fillStyle = 'rgba(17, 18, 20, 0.78)'
  ctx.beginPath()
  ctx.roundRect(left, top, boxW, boxH, 999)
  ctx.fill()

  ctx.lineWidth = 1
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.22)'
  ctx.stroke()

  ctx.fillStyle = '#FFFFFF'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(text, left + boxW / 2, top + boxH / 2 + 0.5)
  ctx.restore()
}

function drawLineOverlay(ctx, pts, cssWidth, cssHeight) {
  const first = pts[0]
  const second = pts.length >= 2 ? pts[1] : null

  if (!second && hoverPoint.value) {
    const hx = hoverPoint.value.x * cssWidth
    const hy = hoverPoint.value.y * cssHeight
    ctx.save()
    ctx.setLineDash([6, 6])
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.92)'
    ctx.lineWidth = 2
    ctx.beginPath()
    ctx.moveTo(first.x, first.y)
    ctx.lineTo(hx, hy)
    ctx.stroke()
    ctx.restore()
  }

  if (second) {
    ctx.save()
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.92)'
    ctx.lineWidth = 6
    ctx.lineCap = 'round'
    ctx.beginPath()
    ctx.moveTo(first.x, first.y)
    ctx.lineTo(second.x, second.y)
    ctx.stroke()

    ctx.strokeStyle = '#0D9488'
    ctx.lineWidth = 3.5
    ctx.beginPath()
    ctx.moveTo(first.x, first.y)
    ctx.lineTo(second.x, second.y)
    ctx.stroke()

    const mx = (first.x + second.x) / 2
    const my = (first.y + second.y) / 2
    const dx = second.x - first.x
    const dy = second.y - first.y
    const len = Math.hypot(dx, dy) || 1
    const nx = -dy / len
    const ny = dx / len
    const arrowLen = 18

    ctx.strokeStyle = '#F59E0B'
    ctx.lineWidth = 2.5
    ctx.beginPath()
    ctx.moveTo(mx - nx * 10, my - ny * 10)
    ctx.lineTo(mx + nx * arrowLen, my + ny * arrowLen)
    ctx.stroke()
    ctx.restore()

    drawBadge(ctx, store.roiName || 'Контрольная линия', mx, my - 20)
  }

  pts.forEach((pt, idx) => drawPointMarker(ctx, pt.x, pt.y, idx))
}

function drawZoneOverlay(ctx, pts, cssWidth, cssHeight) {
  const isClosed = store.roiClosed || pts.length >= 12

  ctx.save()
  ctx.beginPath()
  ctx.moveTo(pts[0].x, pts[0].y)
  for (let i = 1; i < pts.length; i += 1) {
    ctx.lineTo(pts[i].x, pts[i].y)
  }
  if (isClosed && pts.length >= 3) {
    ctx.closePath()
    ctx.fillStyle = 'rgba(13, 148, 136, 0.22)'
    ctx.fill()
  }

  ctx.lineWidth = 5
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.92)'
  ctx.lineJoin = 'round'
  ctx.stroke()

  ctx.lineWidth = 2.8
  ctx.strokeStyle = '#0D9488'
  ctx.stroke()
  ctx.restore()

  if (!isClosed && hoverPoint.value && pts.length < 12) {
    const last = pts[pts.length - 1]
    const hx = hoverPoint.value.x * cssWidth
    const hy = hoverPoint.value.y * cssHeight
    ctx.save()
    ctx.setLineDash([6, 6])
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.92)'
    ctx.lineWidth = 2
    ctx.beginPath()
    ctx.moveTo(last.x, last.y)
    ctx.lineTo(hx, hy)
    ctx.stroke()
    ctx.restore()
  }

  let highlightFirst = false
  if (!isClosed && pts.length >= 3 && hoverPoint.value) {
    const hx = hoverPoint.value.x * cssWidth
    const hy = hoverPoint.value.y * cssHeight
    if (Math.hypot(hx - pts[0].x, hy - pts[0].y) <= 16) {
      highlightFirst = true
    }
  }

  if (isClosed && pts.length >= 3) {
    const cx = pts.reduce((acc, p) => acc + p.x, 0) / pts.length
    const cy = pts.reduce((acc, p) => acc + p.y, 0) / pts.length
    drawBadge(ctx, store.roiName || 'Контрольная зона', cx, cy)
  }

  pts.forEach((pt, idx) => drawPointMarker(ctx, pt.x, pt.y, idx, idx === 0 && highlightFirst))
}

function getPointerNormalized(event) {
  const canvas = canvasRef.value
  if (!canvas) return null
  const rect = canvas.getBoundingClientRect()
  if (!rect.width || !rect.height) return null
  const px = event.clientX - rect.left
  const py = event.clientY - rect.top
  return {
    px,
    py,
    width: rect.width,
    height: rect.height,
    x: clampNormalized(px / rect.width),
    y: clampNormalized(py / rect.height),
  }
}

function findHitPointIndex(px, py, width, height) {
  for (let i = 0; i < store.roiPoints.length; i += 1) {
    const pt = store.roiPoints[i]
    const dist = Math.hypot(pt.x * width - px, pt.y * height - py)
    if (dist <= 15) {
      return i
    }
  }
  return -1
}

function onPointerDown(event) {
  if (store.roiMode === 'none' || !imageObj.value) return
  const pos = getPointerNormalized(event)
  if (!pos) return

  const hitIdx = findHitPointIndex(pos.px, pos.py, pos.width, pos.height)

  if (
    store.roiMode === 'zone' &&
    !store.roiClosed &&
    hitIdx === 0 &&
    store.roiPoints.length >= 3
  ) {
    store.setRoiPoints([...store.roiPoints], true)
    return
  }

  if (hitIdx >= 0) {
    dragIndex.value = hitIdx
    canvasRef.value?.setPointerCapture?.(event.pointerId)
    return
  }

  if (store.roiMode === 'line') {
    if (store.roiPoints.length < 2) {
      const next = [...store.roiPoints, { x: pos.x, y: pos.y }]
      store.setRoiPoints(next, next.length === 2)
    }
  } else if (store.roiMode === 'zone') {
    if (!store.roiClosed && store.roiPoints.length < 12) {
      const next = [...store.roiPoints, { x: pos.x, y: pos.y }]
      store.setRoiPoints(next, next.length >= 12)
    }
  }
}

function onPointerMove(event) {
  if (store.roiMode === 'none' || !imageObj.value) return
  const pos = getPointerNormalized(event)
  if (!pos) return

  hoverPoint.value = { x: pos.x, y: pos.y }

  if (dragIndex.value >= 0) {
    const next = store.roiPoints.map((pt, idx) =>
      idx === dragIndex.value ? { x: pos.x, y: pos.y } : pt
    )
    store.setRoiPoints(next, store.roiClosed)
  } else {
    drawCanvas()
  }
}

function onPointerUp(event) {
  if (dragIndex.value >= 0) {
    dragIndex.value = -1
    canvasRef.value?.releasePointerCapture?.(event.pointerId)
  }
}

function onPointerLeave() {
  hoverPoint.value = null
  if (dragIndex.value < 0) {
    drawCanvas()
  }
}

function undoLastPoint() {
  if (store.roiPoints.length === 0) return
  const next = store.roiPoints.slice(0, -1)
  store.setRoiPoints(next, false)
}

function closePolygon() {
  if (store.roiMode === 'zone' && store.roiPoints.length >= 3) {
    store.setRoiPoints([...store.roiPoints], true)
  }
}

watch(
  () => store.previewUrl,
  (url) => {
    loadPreviewImage(url)
  },
  { immediate: true }
)

watch(
  [() => store.roiMode, () => store.roiPoints, () => store.roiClosed, () => store.roiName],
  () => {
    nextTick(() => drawCanvas())
  },
  { deep: true }
)

onMounted(() => {
  if (containerRef.value && typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => drawCanvas())
    resizeObserver.observe(containerRef.value)
  }
})

onBeforeUnmount(() => {
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
})
</script>

<template>
  <v-card class="analytics-card pa-4 pa-md-6 h-100 d-flex flex-column">
    <div class="d-flex align-center justify-space-between mb-3 flex-wrap ga-2">
      <div class="d-flex align-center ga-3">
        <span class="section-index">02</span>
        <span class="section-title">Линия и зона подсчёта (ROI)</span>
      </div>

      <v-btn-toggle
        :model-value="store.roiMode"
        mandatory
        density="compact"
        class="segmented-pill"
        @update:model-value="store.setRoiMode($event)"
      >
        <v-btn value="none" size="small">Без зоны</v-btn>
        <v-btn value="line" size="small" prepend-icon="mdi-vector-line">Линия подсчёта</v-btn>
        <v-btn value="zone" size="small" prepend-icon="mdi-vector-polygon">Зона подсчёта</v-btn>
      </v-btn-toggle>
    </div>

    <div class="text-caption muted-text mb-3">
      {{ modeHint }}
    </div>

    <v-alert
      v-if="!store.enableTracking && store.roiMode !== 'none'"
      type="info"
      variant="tonal"
      density="compact"
      class="mb-3"
    >
      Трекинг ByteTrack выключен: для подсчёта пересечений линии или уникальных объектов в зоне включите трекинг.
    </v-alert>

    <!-- Панель управления ROI -->
    <div
      v-if="store.roiMode !== 'none'"
      class="d-flex align-center justify-space-between flex-wrap ga-2 mb-3"
    >
      <v-text-field
        v-model="store.roiName"
        label="Название линии / зоны"
        density="compact"
        hide-details
        style="max-width: 280px"
      />

      <div class="d-flex align-center ga-2 flex-wrap">
        <v-btn
          v-if="store.roiMode === 'zone'"
          size="small"
          class="accent-tonal-btn"
          prepend-icon="mdi-check-all"
          :disabled="store.roiPoints.length < 3 || store.roiClosed"
          @click="closePolygon"
        >
          Замкнуть
        </v-btn>

        <v-btn
          size="small"
          class="outline-btn"
          prepend-icon="mdi-undo"
          :disabled="store.roiPoints.length === 0"
          @click="undoLastPoint"
        >
          Назад
        </v-btn>

        <v-btn
          size="small"
          class="outline-btn outline-btn--danger"
          prepend-icon="mdi-eraser"
          :disabled="store.roiPoints.length === 0"
          @click="store.clearRoi()"
        >
          Очистить
        </v-btn>
      </div>
    </div>

    <!-- Превью-кадр + Canvas -->
    <div ref="containerRef" class="flex-grow-1 d-flex flex-column justify-center">
      <div
        v-if="!store.currentVideo"
        class="empty-preview d-flex flex-column align-center justify-center text-center pa-5"
      >
        <v-icon size="34" color="secondary" class="mb-2">mdi-image-filter-center-focus</v-icon>
        <div class="text-body-2 font-weight-semibold mb-1">Превью-кадр появится после загрузки видео</div>
        <div class="text-caption muted-text" style="max-width: 420px">
          Загрузите собственный файл или нажмите «Загрузить демо-видео», чтобы задать контрольную линию или полигональную зону подсчёта.
        </div>
      </div>

      <div v-else-if="imageLoading" class="empty-preview d-flex flex-column align-center justify-center pa-8">
        <v-progress-circular indeterminate color="accent" size="34" class="mb-3" />
        <div class="text-body-2 muted-text">Загружаем превью-кадр…</div>
      </div>

      <v-alert v-else-if="imageError" type="error" variant="tonal" class="my-2">
        <div class="d-flex align-center justify-space-between flex-wrap ga-2">
          <span>{{ imageError }}</span>
          <v-btn size="x-small" class="outline-btn" @click="loadPreviewImage(store.previewUrl)">
            Повторить
          </v-btn>
        </div>
      </v-alert>

      <div v-show="store.currentVideo && !imageLoading && !imageError" class="roi-canvas-shell">
        <div class="roi-glass-badge mono-text">
          {{ canvasStatusBadge }}
        </div>
        <canvas
          ref="canvasRef"
          class="roi-canvas"
          :style="{
            cursor:
              store.roiMode === 'none'
                ? 'default'
                : dragIndex >= 0
                  ? 'grabbing'
                  : 'crosshair',
          }"
          @pointerdown="onPointerDown"
          @pointermove="onPointerMove"
          @pointerup="onPointerUp"
          @pointerleave="onPointerLeave"
        />
      </div>
    </div>

    <!-- Статус валидации и нормализованные координаты -->
    <div v-if="store.roiMode !== 'none'" class="mt-3">
      <v-alert
        v-if="!store.roiValidation.valid"
        type="warning"
        variant="tonal"
        density="compact"
        class="mb-2"
      >
        {{ store.roiValidation.message }}
      </v-alert>

      <div
        v-if="store.roiPoints.length > 0"
        class="d-flex align-center flex-wrap ga-2 text-caption muted-text"
      >
        <span class="font-weight-semibold">Координаты [0..1]:</span>
        <v-chip
          v-for="(pt, idx) in store.roiPoints"
          :key="idx"
          size="x-small"
          variant="flat"
          class="meta-pill"
        >
          {{ idx + 1 }}: ({{ pt.x.toFixed(2) }}, {{ pt.y.toFixed(2) }})
        </v-chip>
      </div>
    </div>
  </v-card>
</template>

<style scoped>
.empty-preview {
  min-height: 170px;
  border: 1px dashed var(--va-border-strong);
  border-radius: var(--va-radius-media);
  background-color: #F7F8F9;
}

.roi-glass-badge {
  position: absolute;
  top: 12px;
  left: 12px;
  z-index: 2;
  pointer-events: none;
  padding: 5px 12px;
  border-radius: var(--va-radius-pill);
  font-size: 11.5px;
  font-weight: 600;
  color: #FFFFFF;
  background: var(--va-glass-dark);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.2);
}
</style>
