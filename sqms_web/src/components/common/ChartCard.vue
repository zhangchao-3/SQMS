<script setup>
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  title: {
    type: String,
    default: '',
  },
  description: {
    type: String,
    default: '',
  },
  height: {
    type: String,
    default: '260px',
  },
  type: {
    type: String,
    default: 'bar',
    validator: (val) => ['bar', 'line', 'pie'].includes(val),
  },
  trend: {
    type: Array,
    default: () => [],
  },
  bars: {
    type: Array,
    default: () => [],
  },
  legend: {
    type: Array,
    default: () => [],
  },
  option: {
    type: Object,
    default: null,
  },
})

const chartRef = ref(null)
let chartInstance = null

function getBarOption() {
  if (props.bars.length) {
    return {
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
      grid: { left: 50, right: 20, top: 20, bottom: 40 },
        xAxis: {
          type: 'category',
          data: props.bars.map((item) => item.label),
          axisLabel: { color: '#626b7c', fontSize: 16, rotate: props.bars.length > 5 ? 20 : 0, interval: 0 },
          axisTick: { show: false },
        },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#949fb1', fontSize: 11 },
        splitLine: { lineStyle: { color: '#e1e5ec' } },
      },
      series: [
        {
          type: 'bar',
          data: props.bars.map((item) => item.value),
          barWidth: 28,
          itemStyle: {
            borderRadius: [3, 3, 0, 0],
            color: '#164791',
          },
          label: {
            show: true,
            position: 'top',
            fontSize: 14,
            color: '#626b7c',
            formatter: (params) => params.value,
          },
        },
      ],
    }
  }

  if (props.trend.length) {
    return {
      tooltip: { trigger: 'axis' },
      grid: { left: 50, right: 20, top: 20, bottom: 60 },
        xAxis: {
          type: 'category',
          data: props.trend.map((item) => item.label),
          axisLabel: {
            color: '#626b7c',
            fontSize: 12,
            rotate: 30,
            interval: 0,
            overflow: 'truncate',
          width: 60,
        },
        axisTick: { show: false },
      },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#949fb1', fontSize: 11 },
        splitLine: { lineStyle: { color: '#e1e5ec' } },
      },
      series: [
        {
          type: 'bar',
          data: props.trend.map((item) => item.value),
          barWidth: 28,
          itemStyle: {
            borderRadius: [3, 3, 0, 0],
            color: '#164791',
          },
          label: {
            show: true,
            position: 'top',
            fontSize: 12,
            color: '#626b7c',
            formatter: (params) => params.value + '次',
          },
        },
      ],
    }
  }

  return {}
}

function getLineOption() {
  if (props.trend.length) {
    return {
      tooltip: { trigger: 'axis' },
      legend: props.legend.length
        ? {
            data: props.legend.map((l) => l.label),
            bottom: 0,
            textStyle: { color: '#626b7c', fontSize: 12 },
          }
        : undefined,
      grid: { left: 50, right: 20, top: 20, bottom: props.legend.length ? 40 : 30 },
      xAxis: {
        type: 'category',
        data: props.trend.map((item) => item.label),
        axisLabel: { color: '#626b7c', fontSize: 11 },
        axisTick: { show: false },
        boundaryGap: false,
      },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#949fb1', fontSize: 11 },
        splitLine: { lineStyle: { color: '#e1e5ec' } },
      },
      series: [
        {
          type: 'line',
          data: props.trend.map((item) => item.value),
          smooth: true,
          symbol: 'circle',
          symbolSize: 8,
          lineStyle: { width: 3, color: '#164791' },
          itemStyle: { color: '#164791' },
          areaStyle: {
            color: 'rgba(22,71,145,0.06)',
          },
        },
      ],
    }
  }
  return {}
}

function getPieOption() {
  if (props.trend.length) {
    return {
      tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
      legend: {
        orient: 'vertical',
        right: 10,
        top: 'center',
        textStyle: { color: '#626b7c', fontSize: 12 },
      },
      series: [
        {
          type: 'pie',
          radius: ['45%', '70%'],
          center: ['40%', '50%'],
          avoidLabelOverlap: false,
          itemStyle: { borderRadius: 3, borderColor: '#ffffff', borderWidth: 2 },
          label: { show: false },
          emphasis: {
            label: { show: true, fontSize: 14, fontWeight: 'bold' },
          },
          data: props.trend.map((item, index) => ({
            name: item.label,
            value: item.value,
            itemStyle: {
              color: item.color || ['#164791', '#1e7c58', '#c26420', '#7c3aed'][index % 4],
            },
          })),
        },
      ],
    }
  }
  return {}
}

function renderChart() {
  if (!chartRef.value) return

  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
  }

  let option = {}
  if (props.option) {
    option = props.option
  } else if (props.type === 'pie') {
    option = getPieOption()
  } else if (props.type === 'line') {
    option = getLineOption()
  } else {
    option = getBarOption()
  }

  chartInstance.setOption(option, true)
}

function handleResize() {
  chartInstance?.resize()
}

onMounted(() => {
  nextTick(() => {
    renderChart()
    window.addEventListener('resize', handleResize)
  })
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance?.dispose()
  chartInstance = null
})

watch(
  () => [props.trend, props.bars, props.option],
  () => {
    nextTick(renderChart)
  },
  { deep: true }
)
</script>

<template>
  <article class="panel-card chart-card">
    <div class="panel-card__header chart-card__header">
      <h3>{{ title }}</h3>
      <p v-if="description">{{ description }}</p>
    </div>
    <div
      ref="chartRef"
      class="chart-card__canvas chart-card__canvas--inner"
      :style="{ height }"
    ></div>
  </article>
</template>

<style scoped>
.chart-card :deep(.panel-card__header) {
  display: flex;
  flex-direction: row;
  align-items: baseline;
  gap: 12px;
}

.chart-card :deep(.panel-card__header h3) {
  margin: 0;
  white-space: nowrap;
}

.chart-card :deep(.panel-card__header p) {
  margin: 0;
  font-size: 13px;
  color: #949fb1;
}

.chart-card__canvas {
  border-radius: 6px;
  background: #f7f8fa;
}
</style>
