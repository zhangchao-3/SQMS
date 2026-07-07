<script setup>
import { onMounted, ref, computed } from 'vue'
import { ElButton, ElSelect, ElOption, ElMessage, ElTabs, ElTabPane, ElDatePicker } from 'element-plus'
import StatCards from '../../components/common/StatCards.vue'
import ChartCard from '../../components/common/ChartCard.vue'
import TableCard from '../../components/common/TableCard.vue'
import AiAnalysisCard from '../../components/common/AiAnalysisCard.vue'
import { useAiAnalysis } from '../../composables/useAiAnalysis'
import { getDefectList, getDefectStats, syncDefectFromPingcode, getDefectStatsByGroup } from '../../api/defect'

// ─── Tab 分组 ───
const groupTabs = [
  { key: 'oper', label: '运营平台缺陷明细', projects: ['运营平台', '运营平台-新'] },
  { key: 'cgbas', label: 'CGBAS商业版缺陷明细', projects: ['CGBAS商业版', 'CGBAS商业版-新'] },
  { key: 'star', label: 'SWAS星基项目缺陷明细', projects: ['SWAS星基项目-新', 'SWAS星基敏捷项目'] },
  { key: 'swas', label: 'SWAS自运营维护项目缺陷明细', projects: ['SWAS自运营维护项目', 'SWAS自运营维护项目-新'] },
  { key: 'all', label: '缺陷数据分析汇总', projects: ['运营平台', '运营平台-新', 'CGBAS商业版', 'CGBAS商业版-新', 'SWAS星基项目-新', 'SWAS星基敏捷项目', 'SWAS自运营维护项目', 'SWAS自运营维护项目-新'] },
]
const activeGroup = ref('oper')

// ─── 筛选条件 ───
const filterProject = ref([])
const filterSeverity = ref([])
const filterStatus = ref(['创建待审核', '修改中', '重复打开', 'PQA审核', '挂起待解决', '回归测试中', '修改中（回归不通过）', '挂起不解决', '回归测试通过关闭'])
const DEFAULT_CREATED_OP = 'gt'
const DEFAULT_CREATED_VALUE = '2025-12-31'
const filterCreatedOp = ref(DEFAULT_CREATED_OP)
const filterCreatedValue = ref(DEFAULT_CREATED_VALUE)
const filterCreatedRange = ref([])
const filterClosedOp = ref('')
const filterClosedValue = ref('')
const filterClosedRange = ref([])

const DEFAULT_FILTER_VALUES = {
  project: [],
  severity: [],
  status: ['创建待审核', '修改中', '重复打开', 'PQA审核', '挂起待解决', '回归测试中', '修改中（回归不通过）', '挂起不解决', '回归测试通过关闭'],
}

const currentProjects = computed(() => {
  const tab = groupTabs.find((t) => t.key === activeGroup.value)
  return tab ? tab.projects : []
})

const projectOptions = computed(() => [...currentProjects.value])
const severityOptions = ['致命', '严重', '一般', '轻微']
const statusOptions = [
  '创建待审核',
  '创建审核不通过',
  '修改中',
  '重复打开',
  'PQA审核',
  '挂起待解决',
  '回归测试中',
  '修改中（回归不通过）',
  '挂起不解决',
  '回归测试通过关闭',
  '关闭（非缺陷）',
]
const dateOperatorOptions = [
  { label: '＞', value: 'gt' },
  { label: '＜', value: 'lt' },
  { label: '介于', value: 'between' },
]

// ─── 响应式数据 ───
const list = ref([])
const listTotal = ref(0)
const page = ref(1)
const pageSize = ref(10)

const stats = ref({
  total_count: 0,
  by_severity: [],
  by_module: [],
  by_owner: [],
  by_creator: [],
  by_status: [],
})

const openSevereCount = ref(0)
const groupStats = ref([])
const OPEN_SEVERE_STATUSES = [
  '创建待审核',
  '修改中',
  '重复打开',
  'PQA审核',
  '挂起待解决',
  '回归测试中',
  '修改中（回归不通过）',
]

const CLOSED_DEFECT_STATUSES = ['回归测试通过关闭', '挂起不解决']

// ─── 统计卡 ───
const statCards = computed(() => {
  const s = stats.value || { total_count: 0, by_severity: [], by_module: [], by_owner: [], by_status: [] }
  const severe = (s.by_severity || []).filter((i) => i.name === '致命' || i.name === '严重').reduce((a, b) => a + b.count, 0)
  const closed = (s.by_status || [])
    .filter((i) => CLOSED_DEFECT_STATUSES.includes(i.name))
    .reduce((sum, item) => sum + item.count, 0)
  return [
    { label: '缺陷总数', value: String(s.total_count || 0), tip: `涉及 ${(s.by_module || []).length} 个模块` },
    { label: '致命+严重缺陷', value: String(severe), tip: severe > 0 ? '需优先处理严重缺陷' : '无严重缺陷', class: severe > 0 ? 'stat-card--severe' : '' },
    { label: '已关闭缺陷', value: String(closed), tip: s.total_count ? `关闭率 ${(closed / (s.total_count || 1) * 100).toFixed(2)}%` : '' },
    { label: '涉及模块', value: `${(s.by_module || []).length} 个`, tip: (s.by_module || []).map((m) => m.name).join('，') || '暂无' },
    { label: '未关闭的致命+严重缺陷', value: String(openSevereCount.value || 0), tip: '统计状态：创建待审核/修改中/重复打开/PQA审核/挂起待解决/回归测试中/修改中（回归不通过）', class: openSevereCount.value > 0 ? 'stat-card--severe' : '' },
  ]
})

// ─── 图表 ───
const moduleTrend = computed(() => {
  const modules = (stats.value && stats.value.by_module) ? [...stats.value.by_module] : []
  if (!modules.length) return []
  modules.sort((a, b) => b.count - a.count)
  return modules.map((m) => ({
    label: m.name,
    value: m.count,
    display: `${m.count}个`,
    color: '#164791',
  }))
})

const ownerBars = computed(() => {
  const owners = (stats.value && stats.value.by_owner) ? [...stats.value.by_owner] : []
  if (!owners.length) return []
  owners.sort((a, b) => b.count - a.count)
  return owners.map((o) => ({
    label: o.name,
    value: o.count,
    display: `${o.count}个`,
    color: '#225bb8',
  }))
})

const moduleConclusions = computed(() => {
  const s = stats.value
  if (!s || s.total_count === 0) return ['暂无缺陷数据，请确认数据已同步。']
  const modules = [...s.by_module].sort((a, b) => b.count - a.count)
  const mc = []
  if (modules[0]) mc.push(`${modules[0].name} 是当前缺陷最集中的模块（${modules[0].count}个）。`)
  if (modules.length > 1) mc.push(`共涉及 ${modules.length} 个模块，需关注跨模块缺陷关联。`)
  return mc
})

const severityTrend = computed(() => {
  const severities = (stats.value && stats.value.by_severity) ? [...stats.value.by_severity] : []
  if (!severities.length) return []
  const order = ['致命', '严重', '一般', '轻微']
  severities.sort((a, b) => order.indexOf(a.name) - order.indexOf(b.name))
  return severities.map((s) => ({
    label: s.name,
    value: s.count,
    display: `${s.count}个`,
    color: s.name === '致命' || s.name === '严重' ? '#e6a23c' : '#164791',
  }))
})

const severityConclusions = computed(() => {
  const s = stats.value
  if (!s || s.total_count === 0) return ['暂无缺陷等级数据。']
  const severe = (s.by_severity || []).filter((i) => i.name === '致命' || i.name === '严重').reduce((a, b) => a + b.count, 0)
  const sc = []
  if (severe > 0) sc.push(`致命+严重缺陷共 ${severe} 个，占比 ${Math.round(severe / (s.total_count || 1) * 100)}%，需优先处理。`)
  else sc.push('当前无致命+严重缺陷。')
  return sc
})

const ownerConclusions = computed(() => {
  const s = stats.value
  if (!s || s.total_count === 0) return ['暂无负责人数据。']
  const owners = [...s.by_owner].sort((a, b) => b.count - a.count)
  const oc = []
  if (owners[0]) oc.push(`${owners[0].name} 当前在手缺陷最多（${owners[0].count}个）。`)
  oc.push(`共 ${owners.length} 名负责人，建议均衡分配验证资源。`)
  return oc
})

const creatorBars = computed(() => {
  const creators = (stats.value && stats.value.by_creator) ? [...stats.value.by_creator] : []
  if (!creators.length) return []
  creators.sort((a, b) => b.count - a.count)
  return creators.map((c) => ({
    label: c.name,
    value: c.count,
    display: `${c.count}个`,
    color: '#164791',
  }))
})

const creatorConclusions = computed(() => {
  const s = stats.value
  if (!s || s.total_count === 0) return ['暂无创建人数据。']
  const creators = [...(s.by_creator || [])].sort((a, b) => b.count - a.count)
  const cc = []
  if (creators[0]) cc.push(`${creators[0].name} 创建缺陷最多（${creators[0].count}个）。`)
  cc.push(`共 ${creators.length} 名创建人。`)
  return cc
})

const groupChartOption = computed(() => {
  const data = groupStats.value || []
  if (!data.length) return null
  const groups = data.map(d => d.group)
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['致命+严重', '一般', '轻微'], top: 0 },
    grid: { left: 50, right: 20, bottom: 40, top: 40 },
    xAxis: { type: 'category', data: groups, axisLabel: { fontSize: 13, fontWeight: 'bold', color: '#000' } },
    yAxis: { type: 'value', minInterval: 1, name: '缺陷数' },
    series: [
      { name: '致命+严重', type: 'bar', barMaxWidth: 28, barGap: '80%', data: data.map(d => d.severe), itemStyle: { color: '#e6a23c' }, label: { show: true, position: 'top', fontSize: 11, color: '#000' } },
      { name: '一般', type: 'bar', barMaxWidth: 28, data: data.map(d => d.normal), itemStyle: { color: '#164791' }, label: { show: true, position: 'top', fontSize: 11, color: '#000' } },
      { name: '轻微', type: 'bar', barMaxWidth: 28, data: data.map(d => d.minor), itemStyle: { color: '#67c23a' }, label: { show: true, position: 'top', fontSize: 11, color: '#000' } },
    ],
  }
})

// ─── AI 分析 ───
function getCurrentFilters() {
  return buildParams()
}
const { analysis, loading: aiLoading, hasAnalyzed, refreshAnalysis } = useAiAnalysis('defect', getCurrentFilters)

// ─── 数据加载 ───
function buildParams(extra = {}) {
  const params = { ...extra }
  if (activeGroup.value !== 'all') params.group = activeGroup.value
  if (filterProject.value?.length) params.project_name = filterProject.value.join(',')
  if (filterSeverity.value?.length) params.severity = filterSeverity.value.join(',')
  if (filterStatus.value?.length) params.defect_status = filterStatus.value.join(',')
  if (filterCreatedOp.value === 'gt' && filterCreatedValue.value) {
    params.created_start = filterCreatedValue.value
  }
  if (filterCreatedOp.value === 'lt' && filterCreatedValue.value) {
    params.created_end = filterCreatedValue.value
  }
  if (filterCreatedOp.value === 'between' && filterCreatedRange.value?.length === 2) {
    params.created_start = filterCreatedRange.value[0]
    params.created_end = filterCreatedRange.value[1]
  }
  if (filterClosedOp.value === 'gt' && filterClosedValue.value) {
    params.closed_start = filterClosedValue.value
  }
  if (filterClosedOp.value === 'lt' && filterClosedValue.value) {
    params.closed_end = filterClosedValue.value
  }
  if (filterClosedOp.value === 'between' && filterClosedRange.value?.length === 2) {
    params.closed_start = filterClosedRange.value[0]
    params.closed_end = filterClosedRange.value[1]
  }
  return params
}

function buildParamsWithoutStatusSeverity(extra = {}) {
  const params = { ...extra }
  if (activeGroup.value !== 'all') params.group = activeGroup.value
  if (filterProject.value?.length) params.project_name = filterProject.value.join(',')
  if (filterCreatedOp.value === 'gt' && filterCreatedValue.value) {
    params.created_start = filterCreatedValue.value
  }
  if (filterCreatedOp.value === 'lt' && filterCreatedValue.value) {
    params.created_end = filterCreatedValue.value
  }
  if (filterCreatedOp.value === 'between' && filterCreatedRange.value?.length === 2) {
    params.created_start = filterCreatedRange.value[0]
    params.created_end = filterCreatedRange.value[1]
  }
  if (filterClosedOp.value === 'gt' && filterClosedValue.value) {
    params.closed_start = filterClosedValue.value
  }
  if (filterClosedOp.value === 'lt' && filterClosedValue.value) {
    params.closed_end = filterClosedValue.value
  }
  if (filterClosedOp.value === 'between' && filterClosedRange.value?.length === 2) {
    params.closed_start = filterClosedRange.value[0]
    params.closed_end = filterClosedRange.value[1]
  }
  return params
}

async function loadStats() {
  try {
    const res = await getDefectStats(buildParams())
    stats.value = res || { total_count: 0, by_severity: [], by_module: [], by_owner: [], by_status: [] }
  } catch (e) {
    console.error('缺陷统计加载失败:', e)
  }
}

async function loadOpenSevereCount() {
  try {
    const res = await getDefectStats(buildParamsWithoutStatusSeverity({
      severity: '致命,严重',
      defect_status: OPEN_SEVERE_STATUSES.join(','),
    }))
    openSevereCount.value = res?.total_count || 0
  } catch (e) {
    openSevereCount.value = 0
    console.error('未关闭致命严重缺陷统计加载失败:', e)
  }
}

async function loadList() {
  try {
    const res = await getDefectList(buildParams({ page: page.value, page_size: pageSize.value }))
    listTotal.value = res ? res.total : 0
    list.value = res ? res.list : []
  } catch (e) {
    console.error('缺陷列表加载失败:', e)
  }
}

async function loadAllData() {
  await Promise.all([loadStats(), loadList(), loadOpenSevereCount(), loadGroupStats()])
}

async function loadGroupStats() {
  try {
    const res = await getDefectStatsByGroup(buildParams())
    groupStats.value = Array.isArray(res) ? res : []
  } catch (e) {
    groupStats.value = []
  }
}

// ─── Tab 切换 ───
function handleGroupChange() {
  filterProject.value = DEFAULT_FILTER_VALUES.project
  filterSeverity.value = DEFAULT_FILTER_VALUES.severity
  filterStatus.value = DEFAULT_FILTER_VALUES.status
  filterCreatedOp.value = DEFAULT_CREATED_OP
  filterCreatedValue.value = DEFAULT_CREATED_VALUE
  filterCreatedRange.value = []
  filterClosedOp.value = ''
  filterClosedValue.value = ''
  filterClosedRange.value = []
  page.value = 1
  loadAllData().then(() => refreshAnalysis())
}

// ─── 筛选操作 ───
function handleQuery() {
  page.value = 1
  loadAllData().then(() => refreshAnalysis())
}

function handleReset() {
  filterProject.value = DEFAULT_FILTER_VALUES.project
  filterSeverity.value = DEFAULT_FILTER_VALUES.severity
  filterStatus.value = DEFAULT_FILTER_VALUES.status
  filterCreatedOp.value = DEFAULT_CREATED_OP
  filterCreatedValue.value = DEFAULT_CREATED_VALUE
  filterCreatedRange.value = []
  filterClosedOp.value = ''
  filterClosedValue.value = ''
  filterClosedRange.value = []
  page.value = 1
  loadAllData().then(() => refreshAnalysis())
}

function handleCreatedOpChange() {
  filterCreatedValue.value = ''
  filterCreatedRange.value = []
}

function handleClosedOpChange() {
  filterClosedValue.value = ''
  filterClosedRange.value = []
}

function handlePageChange(p) {
  page.value = p
  loadList()
}

function handleSizeChange(s) {
  pageSize.value = s
  page.value = 1
  loadList()
}

const syncing = ref(false)
async function handleSyncPingcode() {
  syncing.value = true
  try {
    const res = await syncDefectFromPingcode()
    ElMessage.success(`同步完成：新增 ${res.created} 条，更新 ${res.updated} 条，跳过 ${res.skipped} 条`)
    if (res.errors && res.errors.length) {
      ElMessage.warning(res.errors.slice(0, 3).join('; '))
    }
    loadAllData().then(() => refreshAnalysis())
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '同步失败')
  } finally {
    syncing.value = false
  }
}

// ─── 明细表列定义 ───
const detailColumns = [
  { key: 'row_index', label: '序号', width: 70 },
  { key: 'defect_code', label: '编号' },
  { key: 'title', label: '标题' },
  { key: 'project_name', label: '所属项目名称' },
  { key: 'module_name', label: '缺陷所属模块' },
  { key: 'severity', label: '缺陷等级' },
  { key: 'defect_status', label: '状态' },
  { key: 'created_at', label: '创建时间' },
  { key: 'closed_at', label: '缺陷关闭时间' },
  { key: 'creator_name', label: '创建人' },
  { key: 'owner_name', label: '负责人' },
]

onMounted(async () => {
  await loadAllData()
})
</script>

<template>
  <div class="page-shell">
    <!-- Tab 切换 -->
    <el-tabs v-model="activeGroup" class="defect-tabs" @tab-change="handleGroupChange">
      <el-tab-pane v-for="tab in groupTabs" :key="tab.key" :label="tab.label" :name="tab.key" />
    </el-tabs>

    <!-- 筛选区 -->
    <div class="page-filter defect-filter">
      <div class="defect-filter__items">
        <div class="defect-filter__item">
          <span class="defect-filter__label">项目</span>
          <el-select v-model="filterProject" multiple collapse-tags collapse-tags-tooltip placeholder="选择项目" style="width: 220px">
            <el-option v-for="opt in projectOptions" :key="opt" :label="opt" :value="opt" />
          </el-select>
        </div>
        <div class="defect-filter__item">
          <span class="defect-filter__label">缺陷等级</span>
          <el-select v-model="filterSeverity" multiple collapse-tags collapse-tags-tooltip placeholder="选择缺陷等级" style="width: 180px">
            <el-option v-for="opt in severityOptions" :key="opt" :label="opt" :value="opt" />
          </el-select>
        </div>
        <div class="defect-filter__item">
          <span class="defect-filter__label">状态</span>
          <el-select v-model="filterStatus" multiple collapse-tags collapse-tags-tooltip placeholder="选择状态" style="width: 220px">
            <el-option v-for="opt in statusOptions" :key="opt" :label="opt" :value="opt" />
          </el-select>
        </div>
        <div class="defect-filter__item">
          <span class="defect-filter__label">创建时间</span>
          <el-select v-model="filterCreatedOp" placeholder="选择" style="width: 90px" @change="handleCreatedOpChange">
            <el-option v-for="opt in dateOperatorOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
          </el-select>
          <el-date-picker
            v-if="filterCreatedOp === 'between'"
            v-model="filterCreatedRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 260px"
          />
          <el-date-picker
            v-else-if="filterCreatedOp"
            v-model="filterCreatedValue"
            type="date"
            placeholder="选择日期"
            value-format="YYYY-MM-DD"
            style="width: 180px"
          />
        </div>
        <div class="defect-filter__item">
          <span class="defect-filter__label">缺陷关闭时间</span>
          <el-select v-model="filterClosedOp" placeholder="选择" style="width: 90px" @change="handleClosedOpChange">
            <el-option v-for="opt in dateOperatorOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
          </el-select>
          <el-date-picker
            v-if="filterClosedOp === 'between'"
            v-model="filterClosedRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 260px"
          />
          <el-date-picker
            v-else-if="filterClosedOp"
            v-model="filterClosedValue"
            type="date"
            placeholder="选择日期"
            value-format="YYYY-MM-DD"
            style="width: 180px"
          />
        </div>
      </div>
      <div class="defect-filter__actions">
        <el-button type="primary" @click="handleQuery">查询</el-button>
        <el-button @click="handleReset">重置</el-button>
        <el-button type="success" :loading="syncing" @click="handleSyncPingcode">
          同步PingCode
        </el-button>
      </div>
    </div>

    <StatCards :items="statCards" />

    <section class="content-grid defect-grid defect-grid--severity">
      <ChartCard
        title="缺陷等级统计"
        description="竖向直方图 — 按缺陷等级统计数量，快速定位高优先级问题。"
        :trend="severityTrend"
        :legend="[{ label: '当前筛选范围缺陷数', color: '#164791' }]"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>等级关注结论</h3>
          <p>缺陷严重性分布分析。</p>
        </div>
        <ul class="insight-list">
          <li v-for="item in severityConclusions" :key="item">{{ item }}</li>
        </ul>
      </article>
    </section>

    <section v-if="activeGroup === 'all' && groupChartOption" class="content-grid defect-grid defect-grid--severity">
      <ChartCard
        title="各项目缺陷数量统计"
        description="按项目对比缺陷等级分布，横坐标为 4 个项目分组。"
        :option="groupChartOption"
        height="340px"
      />
    </section>

    <section v-if="activeGroup !== 'all'" class="content-grid defect-grid defect-grid--module">
      <ChartCard
        title="所属模块分析"
        description="竖向直方图 — 按缺陷所属模块统计，柱高 ∝ 缺陷数量。"
        :trend="moduleTrend"
        :legend="[{ label: '当前筛选范围缺陷数', color: '#164791' }]"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>模块关注结论</h3>
          <p>基于后端统计数据的模块分析说明。</p>
        </div>
        <ul class="insight-list">
          <li v-for="item in moduleConclusions" :key="item">{{ item }}</li>
        </ul>
      </article>
    </section>

    <section v-if="activeGroup !== 'all'" class="content-grid defect-grid defect-grid--owner">
      <ChartCard
        title="负责人分析"
        description="横向指标条 — 各负责人在手缺陷量，反映压力分布。"
        :bars="ownerBars"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>负责人关注结论</h3>
          <p>责任归属与缺陷压力分析。</p>
        </div>
        <ul class="insight-list">
          <li v-for="item in ownerConclusions" :key="item">{{ item }}</li>
        </ul>
      </article>
    </section>

    <section v-if="activeGroup !== 'all'" class="content-grid defect-grid defect-grid--creator">
      <ChartCard
        title="创建人分析"
        description="横向指标条 — 各创建人提交缺陷数量，反映缺陷来源分布。"
        :bars="creatorBars"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>创建人关注结论</h3>
          <p>缺陷提交来源分析。</p>
        </div>
        <ul class="insight-list">
          <li v-for="item in creatorConclusions" :key="item">{{ item }}</li>
        </ul>
      </article>
    </section>

    <TableCard
      title="缺陷明细"
      :columns="detailColumns"
      :rows="list"
      :total="listTotal"
      :current-page="page"
      :page-size="pageSize"
      :show-pagination="true"
      @page-change="handlePageChange"
      @size-change="handleSizeChange"
    >
      <template #cell-row_index="{ index }">
        {{ (page - 1) * pageSize + index + 1 }}
      </template>
    </TableCard>

    <AiAnalysisCard title="AI质量分析" :analysis="analysis" :loading="aiLoading" :hasAnalyzed="hasAnalyzed" @analyze="refreshAnalysis" />
  </div>
</template>

<style scoped>
.defect-tabs {
  margin-bottom: 0;
  padding: 0 4px;
}

.defect-tabs :deep(.el-tabs__header) {
  margin: 0;
}

.defect-tabs :deep(.el-tabs__nav-wrap::after) {
  background-color: #e1e5ec;
  height: 1px;
}

.defect-tabs :deep(.el-tabs__item) {
  font-size: 14px;
  font-weight: 600;
  color: #626b7c;
  height: 42px;
  line-height: 42px;
  border-radius: 6px 6px 0 0;
  transition: all 0.2s;
  padding: 0 20px !important;
}

.defect-tabs :deep(.el-tabs__item:hover) {
  color: #164791;
  background: #e8f0fc;
}

.defect-tabs :deep(.el-tabs__item.is-active) {
  color: #164791;
  background: #e8f0fc;
  font-weight: 700;
}

.defect-tabs :deep(.el-tabs__active-bar) {
  background-color: #164791;
  height: 3px;
  border-radius: 2px;
}

.defect-filter {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: center;
  justify-content: space-between;
  padding: 16px 32px;
  margin-top: -16px;
  background: #ffffff;
  border: 1px solid #e1e5ec;
  border-radius: 8px;
}

.defect-filter__items {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: center;
}

.defect-filter__item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.defect-filter__label {
  font-size: 14px;
  font-weight: 600;
  color: #626b7c;
  white-space: nowrap;
}

.defect-filter__actions {
  display: flex;
  gap: 8px;
}

.defect-grid--module {
  grid-template-columns: 80% 20%;
}

.defect-grid--owner {
  grid-template-columns: 80% 20%;
}

.defect-grid--creator {
  grid-template-columns: 80% 20%;
}

.defect-grid--severity {
  grid-template-columns: 80% 20%;
}

:deep(.stat-grid) {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

:deep(.stat-card--severe) {
  border-color: #e6a23c;
  background: #fdf6ec;
}

:deep(.stat-card--severe .stat-card__value) {
  color: #e6a23c;
}

:deep(.stat-card--severe .stat-card__tip) {
  color: #e6a23c;
}
</style>
