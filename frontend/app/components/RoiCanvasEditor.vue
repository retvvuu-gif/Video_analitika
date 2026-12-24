<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAnalyticsStore } from '~/stores/analytics'
import type { NormalizedPoint, RoiMode } from '~/types/analytics'
import { clampNormalized } from '~/utils/formatters'

interface PointPx {
  x: number
  y: number
}

interface CanvasMetrics {
  canvas: HTMLCanvasElement
  cssWidth: number
  cssHeight: number
  dpr: number
}

interface PointerPos {
  px: number
  py: number
  width: number
  height: number
  x: number
  y: number
}

const store = useAnalyticsStore()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const containerRef = ref<HTMLDivElement | null>(null)

const imageObj = ref<HTMLImageElement | null>(null)
const imageLoading = ref<boolean>(false)
const imageError = ref<string | null>(null)
const hoverPoint = ref<NormalizedPoint | null>(null)
const dragIndex = ref<number>(-1)
const naturalSize = ref<{ width: number; height: number }>({ width: 1280, height: 720 })

let resizeObserver: ResizeObserver | null = null

const canvasStatusBadge = computed<string>(() => {
  if (store.roiMode === 'line') {
    return `Линия · ${store.roiPoints.length}/2`
  }
  if (store.roiMode === 'zone') {
    return `Зона · ${store.roiPoints.length}/12${store.roiClosed ? ' · замкнута' : ''}`
  }
  return ''
})

function handleModeChange(mode: RoiMode): void {
  store.setRoiMode(mode)
}

function loadPreviewImage(url: string): void {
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
    imageError.value = 'Не удалось загрузить превью-кадр.'
  }
  img.src = url
}

function getCanvasMetrics(): CanvasMetrics | null {
  const canvas = canvasRef.value
  const container = containerRef.value
  if (!canvas || !container) return null

  const cssWidth = Math.max(240, container.clientWidth)
  const ratio = naturalSize.value.height / Math.max(1, naturalSize.value.width)
  const cssHeight = Math.round(cssWidth * ratio)
  const dpr = Math.min(window.devicePixelRatio || 1, 2)

  return { canvas, cssWidth, cssHeight, dpr }
}

function drawCanvas(): void {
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

  const pts: PointPx[] = store.roiPoints.map((pt) => ({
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

function drawPointMarker(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  index: number,
  highlight = false
): void {
  ctx.save()
  ctx.beginPath()
  ctx.arc(x, y, highlight ? 11 : 9, 0, Math.PI * 2)
  ctx.fillStyle = highlight ? '#16A34A' : '#111214'
  ctx.fill()
  ctx.lineWidth = 2.5
  ctx.strokeStyle = '#FFFFFF'
  ctx.stroke()

  ctx.fillStyle = '#FFFFFF'
  ctx.font = '600 11px "JetBrains Mono", monospace'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(String(index + 1), x, y + 0.5)
  ctx.restore()
}

function drawBadge(ctx: CanvasRenderingContext2D, text: string, x: number, y: number): void {
  if (!text) return
  ctx.save()
  ctx.font = '600 13px Manrope, "Segoe UI", sans-serif'
  const paddingX = 12
  const textWidth = ctx.measureText(text).width
  const boxW = textWidth + paddingX * 2
  const boxH = 28
  const left = Math.max(8, x - boxW / 2)
  const top = Math.max(8, y - boxH / 2)

  ctx.fillStyle = 'rgba(17, 18, 20, 0.84)'
  ctx.beginPath()
  ctx.roundRect(left, top, boxW, boxH, 999)
  ctx.fill()

  ctx.lineWidth = 1
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.24)'
  ctx.stroke()

  ctx.fillStyle = '#FFFFFF'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(text, left + boxW / 2, top + boxH / 2 + 0.5)
  ctx.restore()
}

function drawLineOverlay(
  ctx: CanvasRenderingContext2D,
  pts: PointPx[],
  cssWidth: number,
  cssHeight: number
): void {
  const first = pts[0]
  if (!first) return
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

function drawZoneOverlay(
  ctx: CanvasRenderingContext2D,
  pts: PointPx[],
  cssWidth: number,
  cssHeight: number
): void {
  const first = pts[0]
  if (!first) return
  const isClosed = store.roiClosed || pts.length >= 12

  ctx.save()
  ctx.beginPath()
  ctx.moveTo(first.x, first.y)
  for (let i = 1; i < pts.length; i += 1) {
    const pt = pts[i]
    if (pt) ctx.lineTo(pt.x, pt.y)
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
    if (last) {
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
  }

  let highlightFirst = false
  if (!isClosed && pts.length >= 3 && hoverPoint.value) {
    const hx = hoverPoint.value.x * cssWidth
    const hy = hoverPoint.value.y * cssHeight
    if (Math.hypot(hx - first.x, hy - first.y) <= 16) {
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

function getPointerNormalized(event: PointerEvent): PointerPos | null {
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

function findHitPointIndex(px: number, py: number, width: number, height: number): number {
  for (let i = 0; i < store.roiPoints.length; i += 1) {
    const pt = store.roiPoints[i]
    if (!pt) continue
    const dist = Math.hypot(pt.x * width - px, pt.y * height - py)
    if (dist <= 15) {
      return i
    }
  }
  return -1
}

function onPointerDown(event: PointerEvent): void {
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

function onPointerMove(event: PointerEvent): void {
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

function onPointerUp(event: PointerEvent): void {
  if (dragIndex.value >= 0) {
    dragIndex.value = -1
    canvasRef.value?.releasePointerCapture?.(event.pointerId)
  }
}

function onPointerLeave(): void {
  hoverPoint.value = null
  if (dragIndex.value < 0) {
    drawCanvas()
  }
}

function undoLastPoint(): void {
  if (store.roiPoints.length === 0) return
  const next = store.roiPoints.slice(0, -1)
  store.setRoiPoints(next, false)
}

function closePolygon(): void {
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
  <!-- 02 Область подсчёта -->
  <v-card class="analytics-card pa-5 pa-md-6 h-100 d-flex flex-column">
    <div class="d-flex align-center justify-space-between mb-5 flex-wrap ga-3">
      <div class="d-flex align-center ga-3">
        <span class="section-index">02</span>
        <span class="section-title">Область подсчёта</span>
      </div>

      <v-btn-toggle
        :model-value="store.roiMode"
        mandatory
        density="compact"
        class="segmented-pill"
        @update:model-value="handleModeChange($event as RoiMode)"
      >
        <v-btn value="none" size="small">Нет</v-btn>
        <v-btn value="line" size="small">Линия</v-btn>
        <v-btn value="zone" size="small">Зона</v-btn>
      </v-btn-toggle>
    </div>

    <v-alert
      v-if="!store.enableTracking && store.roiMode !== 'none'"
      type="info"
      variant="tonal"
      density="compact"
      class="mb-4"
    >
      Включите трекинг для подсчёта по линии или зоне.
    </v-alert>

    <!-- Панель управления ROI -->
    <div
      v-if="store.roiMode !== 'none' && store.currentVideo"
      class="d-flex align-center justify-space-between flex-wrap ga-2 mb-4"
    >
      <v-text-field
        v-model="store.roiName"
        label="Название"
        density="compact"
        hide-details
        style="max-width: 240px"
      />

      <div class="d-flex align-center ga-2 flex-wrap">
        <v-btn
          v-if="store.roiMode === 'zone'"
          size="small"
          class="accent-tonal-btn"
          :disabled="store.roiPoints.length < 3 || store.roiClosed"
          @click="closePolygon"
        >
          Замкнуть
        </v-btn>

        <v-btn
          size="small"
          class="outline-btn"
          :disabled="store.roiPoints.length === 0"
          @click="undoLastPoint"
        >
          Назад
        </v-btn>

        <v-btn
          size="small"
          class="outline-btn outline-btn--danger"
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
        class="empty-preview flex-grow-1 d-flex align-center justify-center"
      >
        <v-icon size="32" color="secondary">mdi-image-outline</v-icon>
      </div>

      <div v-else-if="imageLoading" class="empty-preview d-flex align-center justify-center pa-8">
        <v-progress-circular indeterminate color="accent" size="32" />
      </div>

      <v-alert v-else-if="imageError" type="error" variant="tonal" class="my-2">
        <div class="d-flex align-center justify-space-between flex-wrap ga-2">
          <span>{{ imageError }}</span>
          <v-btn size="small" class="outline-btn" @click="loadPreviewImage(store.previewUrl)">
            Повторить
          </v-btn>
        </div>
      </v-alert>

      <div v-show="store.currentVideo && !imageLoading && !imageError" class="roi-canvas-shell">
        <div v-if="canvasStatusBadge" class="roi-glass-badge mono-text">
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

    <v-alert
      v-if="store.roiMode !== 'none' && !store.roiValidation.valid"
      icon="mdi-alert-circle"
      variant="flat"
      density="compact"
      class="neutral-alert mt-4"
    >
      {{ store.roiValidation.message }}
    </v-alert>
  </v-card>
</template>

<style scoped>
.empty-preview {
  min-height: 220px;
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
  font-size: 13px;
  font-weight: 600;
  color: #FFFFFF;
  background: var(--va-glass-dark);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.2);
}
</style>
