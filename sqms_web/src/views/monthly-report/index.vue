<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { generateReport } from '../../api/report'

const reportType = ref('month')
const month = ref('2026-06')
const year = ref(2026)
const quarter = ref(2)
const loading = ref(false)
const html = ref('')
const filename = ref('')
const months = ref([])
const periodLabel = ref('')
const periodRange = ref('')
const error = ref('')

const yearOptions = computed(() => {
  const now = new Date().getFullYear()
  const list = []
  for (let y = now + 1; y >= 2024; y -= 1) list.push(y)
  return list
})

const reportTypeLabel = computed(() => {
  return reportType.value === 'month' ? '月报' : reportType.value === 'quarter' ? '季报' : '年报'
})

async function handleGenerate() {
  error.value = ''
  const payload = { report_type: reportType.value }

  if (reportType.value === 'month') {
    if (!month.value) {
      ElMessage.warning('请选择月份')
      return
    }
    payload.month = month.value
  } else if (reportType.value === 'quarter') {
    if (!year.value || !quarter.value) {
      ElMessage.warning('请选择年份和季度')
      return
    }
    payload.year = year.value
    payload.quarter = quarter.value
  } else if (reportType.value === 'year') {
    if (!year.value) {
      ElMessage.warning('请选择年份')
      return
    }
    payload.year = year.value
  }

  loading.value = true
  try {
    const resp = await generateReport(payload)
    html.value = resp.html
    filename.value = resp.filename
    months.value = resp.months || []
    periodLabel.value = resp.period_label || ''
    periodRange.value = resp.period_range || ''
    ElMessage.success(`已生成${reportTypeLabel.value}，共包含 ${months.value.length} 个月数据`)
  } catch (e) {
    error.value = e?.detail || e?.message || '报告生成失败'
    ElMessage.error('报告生成失败，请查看下方错误信息')
  } finally {
    loading.value = false
  }
}

function handleDownload() {
  if (!html.value) {
    ElMessage.warning('请先生成报告')
    return
  }
  const blob = new Blob([html.value], { type: 'text/html;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename.value || 'report.html'
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}
</script>

<template>
  <div class="report-gen">
    <div class="filter-bar">
      <span class="title">月报生成中心</span>

      <el-select v-model="reportType" style="width: 120px">
        <el-option label="月报" value="month" />
        <el-option label="季报" value="quarter" />
        <el-option label="年报" value="year" />
      </el-select>

      <template v-if="reportType === 'month'">
        <el-date-picker
          v-model="month"
          type="month"
          value-format="YYYY-MM"
          format="YYYY-MM"
          placeholder="选择月份"
          style="width: 150px"
        />
      </template>

      <template v-else-if="reportType === 'quarter'">
        <el-select v-model="year" style="width: 120px">
          <el-option v-for="y in yearOptions" :key="y" :label="`${y}年`" :value="y" />
        </el-select>
        <el-select v-model="quarter" style="width: 120px">
          <el-option label="第一季度" :value="1" />
          <el-option label="第二季度" :value="2" />
          <el-option label="第三季度" :value="3" />
          <el-option label="第四季度" :value="4" />
        </el-select>
      </template>

      <template v-else>
        <el-select v-model="year" style="width: 120px">
          <el-option v-for="y in yearOptions" :key="y" :label="`${y}年`" :value="y" />
        </el-select>
      </template>

      <el-button type="primary" :loading="loading" @click="handleGenerate">
        生成{{ reportTypeLabel }}
      </el-button>
      <el-button :disabled="!html" @click="handleDownload">下载 HTML</el-button>

      <span v-if="periodLabel" class="hint">已生成：{{ periodLabel }}</span>
    </div>

    <el-alert
      v-if="error"
      :title="error"
      type="error"
      show-icon
      closable
      class="err"
    />

    <div v-if="periodLabel" class="summary-bar">
      <span class="summary-item"><strong>报告类型：</strong>{{ reportTypeLabel }}</span>
      <span class="summary-item"><strong>统计周期：</strong>{{ periodLabel }}</span>
      <span class="summary-item"><strong>范围：</strong>{{ periodRange }}</span>
      <span class="summary-item"><strong>包含月份：</strong>{{ months.join('、') }}</span>
    </div>

    <div class="preview">
      <iframe v-if="html" :srcdoc="html" class="preview-frame"></iframe>
      <el-empty v-else description="选择月报、季报或年报后点击生成，报告将在此预览" class="empty" />
    </div>
  </div>
</template>

<style scoped>
.report-gen {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.filter-bar {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.06);
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.title {
  font-size: 16px;
  font-weight: 700;
  color: #0d1b3e;
  margin-right: 8px;
}
.hint {
  color: #7a8594;
  font-size: 13px;
  margin-left: 4px;
}
.err {
  margin-bottom: 12px;
}
.summary-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  padding: 12px 16px;
  margin-bottom: 12px;
  border-radius: 12px;
  background: #f8fbff;
  border: 1px solid #dce8ff;
  color: #415066;
  font-size: 13px;
}
.summary-item strong {
  color: #0d1b3e;
}
.preview {
  flex: 1;
  min-height: 640px;
  background: #f5f7fa;
  border-radius: 12px;
  overflow: hidden;
}
.preview-frame {
  width: 100%;
  height: 100%;
  min-height: 640px;
  border: 0;
  background: #fff;
}
.empty {
  padding-top: 120px;
}
</style>
