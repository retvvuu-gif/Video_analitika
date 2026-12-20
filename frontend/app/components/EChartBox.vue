<script setup>
import * as echarts from 'echarts'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  option: {
    type: Object,
    required: true,
  },
  height: {
    type: String,
    default: '320px',
  },
})

const containerRef = ref(null)
let chartInstance = null
let resizeObserver = null

function renderChart() {
  if (!chartInstance || !props.option) return
  chartInstance.setOption(props.option, { notMerge: true })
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

function handleWindowResize() {
  chartInstance?.resize()
}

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
