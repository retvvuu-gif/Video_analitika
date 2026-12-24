<script setup lang="ts">
import * as echarts from 'echarts'
import type { ECharts, EChartsOption } from 'echarts'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = withDefaults(
  defineProps<{
    option: EChartsOption
    height?: string
  }>(),
  {
    height: '320px',
  }
)

const containerRef = ref<HTMLDivElement | null>(null)
let chartInstance: ECharts | null = null
let resizeObserver: ResizeObserver | null = null

function renderChart(): void {
  if (!chartInstance || !props.option) return
  chartInstance.setOption(props.option, { notMerge: true })
}

function handleWindowResize(): void {
  chartInstance?.resize()
}

onMounted(() => {
  if (!containerRef.value) return
  chartInstance = echarts.init(containerRef.value)
  renderChart()

  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => {
      chartInstance?.resize()
    })
    resizeObserver.observe(containerRef.value)
  } else {
    window.addEventListener('resize', handleWindowResize)
  }
})

watch(
  () => props.option,
  () => {
    renderChart()
  },
  { deep: true }
)

onBeforeUnmount(() => {
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  } else {
    window.removeEventListener('resize', handleWindowResize)
  }
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
})
</script>

<template>
  <div ref="containerRef" class="echart-box" :style="{ width: '100%', height }" />
</template>

<style scoped>
.echart-box {
  min-height: 220px;
}
</style>
