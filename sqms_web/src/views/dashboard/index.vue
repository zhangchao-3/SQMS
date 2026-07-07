<script setup>
import { onMounted, reactive, computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import FilterPanel from '../../components/common/FilterPanel.vue'
import AiAnalysisCard from '../../components/common/AiAnalysisCard.vue'
import { useAiAnalysis } from '../../composables/useAiAnalysis'
import { getDashboardOverview } from '../../api/dashboard'

const router = useRouter()
const auth = useAuthStore()

function handleLogout() {
  auth.clearAuth()
  router.push('/login')
}

// 筛选
const filters = reactive([
  { key: 'month', type: 'date', label: '统计月份', value: '2026-07', defaultValue: '2026-07' },
])
const actions = [{ label: '查询', type: 'primary' }]

// 数据
const loading = ref(false)
const data = ref({
  total_projects: 0, active_projects: 0,
  work_total: 0, work_done: 0, work_active: 0,
  defect_total: 0, defect_closed: 0, defect_critical: 0,
  monthly_releases: 0, monthly_releases_ok: 0,
  audit_total: 0, audit_closed: 0,
  work_by_status: [], defect_by_severity: [], project_summary: [],
})

// 实时时钟
const currentTime = ref('')
function updateTime() {
  const now = new Date()
  const pad = n => String(n).padStart(2, '0')
  currentTime.value = `${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`
}
setInterval(updateTime, 1000)
updateTime()

// 指标计算
const workCompletionRate = computed(() => data.value.work_total ? Math.round(data.value.work_done / data.value.work_total * 100) : 0)
const defectCloseRate = computed(() => data.value.defect_total ? (data.value.defect_closed / data.value.defect_total * 100).toFixed(1) : '0.0')
const releaseSuccessRate = computed(() => data.value.monthly_releases ? Math.round(data.value.monthly_releases_ok / data.value.monthly_releases * 100) : 0)
const auditCloseRate = computed(() => data.value.audit_total ? Math.round(data.value.audit_closed / data.value.audit_total * 100) : 0)
const criticalDefectRate = computed(() => data.value.defect_total ? (data.value.defect_critical / data.value.defect_total * 100).toFixed(1) : '0.0')

const STAT_COLORS = { '已完成': '#00e676', '进行中': '#00e5ff', '待处理': '#ffab40', '已关闭': '#00e676', '其他': '#7c4dff' }
const SEVERITY_COLORS = { '致命': '#ff5252', '严重': '#ff9100', '一般': '#ffab40', '轻微': '#69f0ae', '其他': '#7c4dff' }
const PROJECT_COLORS = ['#00e5ff', '#00e676', '#ffab40', '#ff5252']

function getStatusColor(name) {
  return STAT_COLORS[name] || '#00e5ff'
}
function getSeverityColor(name) {
  return SEVERITY_COLORS[name] || '#7c4dff'
}
function getBarMax(items) {
  return Math.max(...items.map(i => i.count), 1)
}

// AI 分析
function getCurrentFilters() { return filters.map(f => ({ label: f.label, value: f.value })) }
const { analysis, loading: aiLoading, hasAnalyzed, refreshAnalysis } = useAiAnalysis('dashboard', getCurrentFilters)

// 数据加载
async function loadData() {
  loading.value = true
  try {
    const params = {}
    filters.forEach(f => { if (f.value) params[f.key] = f.value })
    const res = await getDashboardOverview(params)
    if (res?.data) data.value = res.data
  } catch (e) {
    console.error('首页数据加载失败:', e)
  } finally {
    loading.value = false
  }
}

function handleFilterAction(action) {
  if (action.label === '查询') { loadData(); refreshAnalysis() }
}

function handleFiltersUpdate(newItems) {
  newItems.forEach((item, index) => { if (filters[index]) filters[index].value = item.value })
}

onMounted(() => { loadData() })
</script>

<template>
  <div class="dash">
    <!-- 顶部标题栏 -->
    <header class="dash-header">
      <div class="dash-header__left">
        <span class="dash-logo">◆</span>
        <div>
          <h1 class="dash-title">Quality Operations Console</h1>
          <p class="dash-subtitle">OVERALL QUALITY DASHBOARD</p>
        </div>
      </div>
      <div class="dash-header__center">
        <FilterPanel :items="filters" :actions="actions" :show-labels="true" @action="handleFilterAction" @update:items="handleFiltersUpdate" />
      </div>
      <div class="dash-header__right">
        <span class="dash-status"><span class="dash-dot" /> ONLINE</span>
        <span class="dash-clock">{{ currentTime }}</span>
        <span class="dash-user">{{ auth.state.user?.display_name || auth.state.user?.login_account }}</span>
        <button class="dash-logout" @click="handleLogout">退出</button>
      </div>
    </header>

    <!-- 核心指标卡片 -->
    <section class="dash-stats">
      <div class="dash-stat">
        <p class="dash-stat__label">工作项总数</p>
        <p class="dash-stat__value">{{ data.work_total }}</p>
        <p class="dash-stat__sub">完成率 <span class="dash-stat__highlight">{{ workCompletionRate }}%</span> · 进行中 {{ data.work_active }}</p>
      </div>
      <div class="dash-stat">
        <p class="dash-stat__label">缺陷总数</p>
        <p class="dash-stat__value">{{ data.defect_total }}</p>
        <p class="dash-stat__sub">关闭率 <span class="dash-stat__highlight">{{ defectCloseRate }}%</span> · 致命+严重 <span class="dash-stat__warn">{{ data.defect_critical }}</span></p>
      </div>
      <div class="dash-stat">
        <p class="dash-stat__label">本月发版</p>
        <p class="dash-stat__value">{{ data.monthly_releases }}</p>
        <p class="dash-stat__sub">成功率 <span class="dash-stat__highlight">{{ releaseSuccessRate }}%</span> · 成功 {{ data.monthly_releases_ok }}</p>
      </div>
      <div class="dash-stat">
        <p class="dash-stat__label">审计问题</p>
        <p class="dash-stat__value">{{ data.audit_total }}</p>
        <p class="dash-stat__sub">闭环率 <span class="dash-stat__highlight">{{ auditCloseRate }}%</span> · 已关闭 {{ data.audit_closed }}</p>
      </div>
    </section>

    <!-- 图表区域 -->
    <section class="dash-charts">
      <!-- 工作项状态分布 -->
      <div class="dash-card">
        <h3 class="dash-card__title">工作项状态分布</h3>
        <p class="dash-card__desc">全部项目工作项状态概览</p>
        <div class="dash-bars">
          <div v-for="item in data.work_by_status" :key="item.name" class="dash-bar">
            <span class="dash-bar__label">{{ item.name }}</span>
            <div class="dash-bar__track">
              <div class="dash-bar__fill" :style="{ width: (item.count / getBarMax(data.work_by_status) * 100) + '%', background: getStatusColor(item.name) }"></div>
            </div>
            <span class="dash-bar__value">{{ item.count }}</span>
          </div>
        </div>
      </div>

      <!-- 缺陷严重性分布 -->
      <div class="dash-card">
        <h3 class="dash-card__title">缺陷严重性分布</h3>
        <p class="dash-card__desc">全部项目缺陷等级分布</p>
        <div class="dash-bars">
          <div v-for="item in data.defect_by_severity" :key="item.name" class="dash-bar">
            <span class="dash-bar__label">{{ item.name }}</span>
            <div class="dash-bar__track">
              <div class="dash-bar__fill" :style="{ width: (item.count / getBarMax(data.defect_by_severity) * 100) + '%', background: getSeverityColor(item.name) }"></div>
            </div>
            <span class="dash-bar__value">{{ item.count }}</span>
          </div>
        </div>
      </div>
    </section>

    <!-- 各项目质量概览 -->
    <section class="dash-projects">
      <h3 class="dash-section-title">项目质量概览</h3>
      <p class="dash-section-desc">四大项目核心质量指标对比</p>
      <div class="dash-project-grid">
        <div v-for="(proj, i) in data.project_summary" :key="proj.name" class="dash-project-card">
          <div class="dash-project-card__header" :style="{ borderColor: PROJECT_COLORS[i] }">
            <h4 class="dash-project-card__name">{{ proj.name }}</h4>
          </div>
          <div class="dash-project-card__body">
            <div class="dash-project-metric">
              <span class="dash-project-metric__label">工作项</span>
              <span class="dash-project-metric__value">{{ proj.work_total }}</span>
              <span class="dash-project-metric__sub">完成 {{ proj.work_done }} · 超期 {{ proj.work_overdue }}</span>
              <div class="dash-project-metric__bar">
                <div class="dash-project-metric__fill" :style="{ width: proj.completion_rate + '%', background: '#00e676' }"></div>
              </div>
              <span class="dash-project-metric__pct">{{ proj.completion_rate }}%</span>
            </div>
            <div class="dash-project-metric">
              <span class="dash-project-metric__label">缺陷</span>
              <span class="dash-project-metric__value">{{ proj.defect_total }}</span>
              <span class="dash-project-metric__sub">关闭 {{ proj.defect_closed }} · 致命+严重 {{ proj.defect_critical }}</span>
              <div class="dash-project-metric__bar">
                <div class="dash-project-metric__fill" :style="{ width: proj.defect_close_rate + '%', background: '#00e5ff' }"></div>
              </div>
              <span class="dash-project-metric__pct">{{ proj.defect_close_rate }}%</span>
            </div>
            <div class="dash-project-metric">
              <span class="dash-project-metric__label">发版</span>
              <span class="dash-project-metric__value">{{ proj.release_total }}</span>
              <span class="dash-project-metric__sub">成功 {{ proj.release_success }}</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- AI 分析 -->
    <section class="dash-ai">
      <AiAnalysisCard title="AI质量分析" :analysis="analysis" :loading="aiLoading" :hasAnalyzed="hasAnalyzed" @analyze="refreshAnalysis" />
    </section>
  </div>
</template>

<style scoped>
.dash {
  min-height: 100vh;
  background: #0b1420;
  color: #c8d6e5;
  padding: 0 24px 40px;
}

/* 顶部标题栏 */
.dash-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 0;
  border-bottom: 1px solid #1a2a3a;
  margin-bottom: 20px;
  gap: 20px;
}
.dash-header__left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}
.dash-logo { font-size: 28px; color: #00e5ff; }
.dash-title { font-size: 18px; font-weight: 700; color: #fff; margin: 0; }
.dash-subtitle { font-size: 10px; color: #5a6a7a; letter-spacing: 2px; margin: 2px 0 0; }
.dash-header__center { flex: 1; max-width: 500px; }
.dash-header__center :deep(.filter-panel) {
  background: transparent;
  border: none;
  padding: 0;
  gap: 8px;
}
.dash-header__center :deep(.filter-panel__label) { color: #7a8a9a; font-size: 12px; }
.dash-header__center :deep(.el-select__wrapper),
.dash-header__center :deep(.el-input__wrapper) {
  background: #0d1926;
  border-color: #1a2a3a;
  box-shadow: none;
}
.dash-header__center :deep(.el-select__placeholder),
.dash-header__center :deep(.el-input__inner) { color: #c8d6e5; }
.dash-header__center :deep(.el-button--primary) {
  background: #00e5ff;
  border-color: #00e5ff;
  color: #0b1420;
}
.dash-header__right {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-shrink: 0;
}
.dash-status { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #00e676; }
.dash-dot {
  width: 8px; height: 8px; border-radius: 50%; background: #00e676;
  display: inline-block; animation: pulse 2s infinite;
}
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.4} }
.dash-clock { font-size: 12px; color: #5a6a7a; font-family: monospace; }
.dash-user { font-size: 13px; color: #8a9aaa; }
.dash-logout {
  padding: 4px 12px; border: 1px solid #3a1a1a; border-radius: 4px;
  background: transparent; color: #ff5252; font-size: 12px; cursor: pointer;
}
.dash-logout:hover { background: #1a0d0d; }

/* 核心指标卡片 */
.dash-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}
.dash-stat {
  background: linear-gradient(135deg, #111d2b 0%, #162236 100%);
  border: 1px solid #1a2a3a;
  border-radius: 12px;
  padding: 20px;
  position: relative;
  overflow: hidden;
}
.dash-stat::before {
  content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
  background: linear-gradient(90deg, #00e5ff, #00e676);
}
.dash-stat__label { font-size: 13px; color: #5a6a7a; margin: 0 0 8px; }
.dash-stat__value { font-size: 36px; font-weight: 700; color: #fff; margin: 0; line-height: 1.2; }
.dash-stat__sub { font-size: 12px; color: #5a6a7a; margin: 8px 0 0; }
.dash-stat__highlight { color: #00e676; font-weight: 600; }
.dash-stat__warn { color: #ff5252; font-weight: 600; }

/* 图表区域 */
.dash-charts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}
.dash-card {
  background: #111d2b;
  border: 1px solid #1a2a3a;
  border-radius: 12px;
  padding: 20px;
}
.dash-card__title { font-size: 15px; font-weight: 700; color: #fff; margin: 0 0 4px; }
.dash-card__desc { font-size: 12px; color: #5a6a7a; margin: 0 0 16px; }

/* 柱状图 */
.dash-bars { display: flex; flex-direction: column; gap: 10px; }
.dash-bar { display: grid; grid-template-columns: 100px 1fr 50px; align-items: center; gap: 12px; }
.dash-bar__label { font-size: 13px; color: #8a9aaa; text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dash-bar__track { height: 24px; background: #1a2a3a; border-radius: 4px; overflow: hidden; }
.dash-bar__fill { height: 100%; border-radius: 4px; transition: width 0.6s ease; min-width: 2px; }
.dash-bar__value { font-size: 14px; font-weight: 600; color: #c8d6e5; text-align: right; }

/* 各项目质量概览 */
.dash-projects { margin-bottom: 20px; }
.dash-section-title { font-size: 16px; font-weight: 700; color: #fff; margin: 0 0 4px; }
.dash-section-desc { font-size: 12px; color: #5a6a7a; margin: 0 0 16px; }
.dash-project-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
.dash-project-card {
  background: #111d2b;
  border: 1px solid #1a2a3a;
  border-radius: 12px;
  overflow: hidden;
}
.dash-project-card__header {
  border-left: 4px solid;
  padding: 14px 16px 10px;
  border-bottom: 1px solid #1a2a3a;
}
.dash-project-card__name { font-size: 14px; font-weight: 700; color: #fff; margin: 0; }
.dash-project-card__body { padding: 14px 16px; }
.dash-project-metric { margin-bottom: 14px; }
.dash-project-metric:last-child { margin-bottom: 0; }
.dash-project-metric__label { font-size: 12px; color: #5a6a7a; }
.dash-project-metric__value { font-size: 22px; font-weight: 700; color: #fff; margin-left: 8px; }
.dash-project-metric__sub { display: block; font-size: 11px; color: #5a6a7a; margin-top: 2px; }
.dash-project-metric__bar { height: 6px; background: #1a2a3a; border-radius: 3px; margin-top: 6px; overflow: hidden; }
.dash-project-metric__fill { height: 100%; border-radius: 3px; transition: width 0.6s ease; }
.dash-project-metric__pct { font-size: 12px; color: #5a6a7a; margin-top: 2px; display: inline-block; }

/* AI 分析 */
.dash-ai { margin-top: 20px; }
.dash-ai :deep(.panel-card) {
  background: #111d2b;
  border-color: #1a2a3a;
}
.dash-ai :deep(.panel-card__header h3) { color: #fff; }
.dash-ai :deep(.panel-card__header p) { color: #5a6a7a; }
.dash-ai :deep(.ai-analysis-card__btn) {
  background: #00e5ff;
  border-color: #00e5ff;
  color: #0b1420;
}
.dash-ai :deep(.ai-analysis-card__empty) { color: #5a6a7a; }
.dash-ai :deep(.ai-analysis-card__summary strong) { color: #00e5ff; }
.dash-ai :deep(.ai-analysis-card__summary p) { color: #c8d6e5; }
.dash-ai :deep(.ai-analysis-card__tag) {
  background: rgba(0, 229, 255, 0.1);
  color: #00e5ff;
  border-color: rgba(0, 229, 255, 0.3);
}
.dash-ai :deep(.ai-analysis-card__section h4) { color: #fff; }
.dash-ai :deep(.ai-analysis-card__section li) { color: #8a9aaa; }
.dash-ai :deep(.ai-analysis-card__filters) { color: #5a6a7a; }
.dash-ai :deep(.ai-analysis-card__filters-label) { color: #7a8a9a; }
.dash-ai :deep(.ai-analysis-card__badge) { border-color: #1a2a3a; }
.dash-ai :deep(.ai-analysis-card__loading-overlay) { background: rgba(11, 29, 43, 0.9); }
.dash-ai :deep(.ai-analysis-card__loading-box) { color: #8a9aaa; }
</style>
