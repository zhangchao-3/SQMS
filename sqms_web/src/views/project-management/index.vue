<script setup>
import { onMounted, ref, computed, watch } from 'vue'
import { ElMessage, ElTabs, ElTabPane } from 'element-plus'
import FilterPanel from '../../components/common/FilterPanel.vue'
import StatCards from '../../components/common/StatCards.vue'
import ChartCard from '../../components/common/ChartCard.vue'
import TableCard from '../../components/common/TableCard.vue'
import PageIntro from '../../components/common/PageIntro.vue'
import AiAnalysisCard from '../../components/common/AiAnalysisCard.vue'
import { useAiAnalysis } from '../../composables/useAiAnalysis'
import { getWorkItemList, getWorkItemStats, getSprintOptions, syncWorkitemsFromPingcode, getWorkItemStatsByProject } from '../../api/project'

const groupTabs = [
  { key: 'oper', label: '运营平台项目管理', projects: ['运营平台', '运营平台-新'] },
  { key: 'cgbas', label: 'CGBAS商业版项目管理', projects: ['CGBAS商业版', 'CGBAS商业版-新'] },
  { key: 'star', label: 'SWAS星基项目管理', projects: ['SWAS星基项目-新', 'SWAS星基敏捷项目'] },
  { key: 'swas', label: 'SWAS自运营维护项目管理', projects: ['SWAS自运营维护项目', 'SWAS自运营维护项目-新'] },
  { key: 'all', label: '数据分析汇总', projects: ['运营平台', '运营平台-新', 'CGBAS商业版', 'CGBAS商业版-新', 'SWAS星基项目-新', 'SWAS星基敏捷项目', 'SWAS自运营维护项目', 'SWAS自运营维护项目-新'] },
]

const activeGroup = ref('oper')
const page = ref(1)
const pageSize = ref(10)

const filters = ref([
  {
    key: 'project_name',
    type: 'select',
    label: '项目',
    multiple: true,
    value: [],
    defaultValue: [],
    options: [],
  },
  {
    key: 'item_type',
    type: 'select',
    label: '工作项类型',
    multiple: true,
    value: [],
    defaultValue: [],
    options: [],
  },
  {
    key: 'item_status',
    type: 'select',
    label: '状态',
    multiple: true,
    value: [],
    defaultValue: [],
    options: [],
  },
  {
    key: 'sprint_name',
    type: 'select',
    label: '迭代',
    multiple: true,
    value: [],
    defaultValue: [],
    options: [],
  },
  {
    key: 'created_at',
    type: 'date-compare',
    label: '创建时间',
    value: { op: 'gt', date: '2025-12-31', range: [] },
    defaultValue: { op: 'gt', date: '2025-12-31', range: [] },
    operatorOptions: [
      { label: '＞', value: 'gt' },
      { label: '＜', value: 'lt' },
      { label: '介于', value: 'between' },
    ],
    startPlaceholder: '开始日期',
    endPlaceholder: '结束日期',
    placeholder: '选择日期',
    dateFormat: 'YYYY-MM-DD',
    valueFormat: 'YYYY-MM-DD',
    width: '220px',
    singleWidth: '180px',
  },
])

const filterPanelActions = [
  { label: '查询', type: 'primary' },
  { label: '重置', type: 'default' },
  { label: '同步PingCode', type: 'success' },
]

function getFilterValue(key) {
  const item = filters.value.find(f => f.key === key)
  return item ? item.value : ''
}

function isDefault(key) {
  const item = filters.value.find(f => f.key === key)
  if (!item) return true
  const v = item.value
  const dv = item.defaultValue
  if (v === null || v === undefined) return true
  if (Array.isArray(v)) return v.length === 0
  if (typeof v === 'object' && v !== null) {
    if (typeof dv === 'object' && dv !== null) {
      return v.op === dv.op && v.date === dv.date && JSON.stringify(v.range) === JSON.stringify(dv.range)
    }
    return false
  }
  return v === dv || v === ''
}

const workitemList = ref([])
const workitemTotal = ref(0)
const overdueOnly = ref(false)
const stats = ref({ total_count: 0, by_status: [], by_owner: [], by_type: [], by_work_source: [], temp_task_workload_by_owner: [], overdue_total_count: 0, overdue_work_items_by_owner: [], monthly_workload_by_owner: [] })
const projectStats = ref([])
let loadRequestId = 0

const currentProjects = computed(() => {
  const tab = groupTabs.find((t) => t.key === activeGroup.value)
  return tab ? tab.projects : []
})

const projectOptions = computed(() => [...currentProjects.value])
const itemTypeOptions = computed(() => {
  const values = (stats.value?.by_type || []).map((item) => item.name).filter(Boolean)
  return [...values]
})
const itemStatusOptions = computed(() => {
  const values = (stats.value?.by_status || []).map((item) => item.name).filter(Boolean)
  return [...values]
})
const sprintOptions = computed(() => {
  const values = workitemList.value.map((item) => item.sprint_name).filter(Boolean)
  return [...new Set(values)].sort()
})

watch([projectOptions, itemTypeOptions, itemStatusOptions, sprintOptions], ([projects, types, statuses, sprints]) => {
  const projFilter = filters.value.find(f => f.key === 'project_name')
  if (projFilter) projFilter.options = projects.map(p => ({ label: p, value: p }))
  const typeFilter = filters.value.find(f => f.key === 'item_type')
  if (typeFilter) typeFilter.options = types.map(t => ({ label: t, value: t }))
  const statusFilter = filters.value.find(f => f.key === 'item_status')
  if (statusFilter) statusFilter.options = statuses.map(s => ({ label: s, value: s }))
  const sprintFilter = filters.value.find(f => f.key === 'sprint_name')
  if (sprintFilter) sprintFilter.options = sprints.map(s => ({ label: s, value: s }))
}, { immediate: true })

const statCards = computed(() => {
  const s = stats.value || { total_count: 0, by_status: [], by_owner: [], by_type: [] }
  const inProgress = (s.by_status || []).filter((i) => i.name === '进行中').reduce((sum, i) => sum + i.count, 0)
  const done = (s.by_status || []).filter((i) => i.name === '已完成').reduce((sum, i) => sum + i.count, 0)
  return [
    { label: '工作项总数', value: String(s.total_count || 0), tip: `覆盖 ${(s.by_type || []).length} 种类型` },
    { label: '进行中', value: String(inProgress), tip: inProgress ? '需重点跟进中的任务' : '暂无进行中工作项' },
    { label: '已完成', value: String(done), tip: s.total_count ? `完成率 ${Math.round(done / (s.total_count || 1) * 100)}%` : '' },
    { label: '涉及负责人', value: `${(s.by_owner || []).length} 人`, tip: (s.by_owner || []).map((o) => o.name).join('，') || '暂无' },
  ]
})

const statusTrend = computed(() => {
  const items = (stats.value?.by_status || []).slice().sort((a, b) => b.count - a.count)
  return items.map((item) => ({
    label: item.name,
    value: item.count,
    display: `${item.count}个`,
    color: '#164791',
  }))
})

const ownerBars = computed(() => {
  const items = (stats.value?.by_owner || []).slice().sort((a, b) => b.count - a.count)
  return items.map((item) => ({
    label: item.name,
    value: item.count,
    display: `${item.count}个`,
    color: '#225bb8',
  }))
})

const statusConclusions = computed(() => {
  const items = (stats.value?.by_status || []).slice().sort((a, b) => b.count - a.count)
  if (!items.length) return ['暂无工作项数据，请确认数据已同步。']
  const result = []
  if (items[0]) result.push(`${items[0].name} 是当前工作项最集中的状态（${items[0].count}个）。`)
  if (items.length > 1) result.push(`共涉及 ${items.length} 种状态，建议重点关注长时间未流转的工作项。`)
  return result
})

const ownerConclusions = computed(() => {
  const items = (stats.value?.by_owner || []).slice().sort((a, b) => b.count - a.count)
  if (!items.length) return ['暂无负责人数据。']
  const result = []
  if (items[0]) result.push(`${items[0].name} 当前在手工作项最多（${items[0].count}个）。`)
  result.push(`共 ${(stats.value?.by_owner || []).length} 名负责人，建议均衡分配交付压力。`)
  return result
})

const WORK_SOURCE_ORDER = ['产品导入', '迭代策划', '临时插入任务', '未填写']
const workSourceBars = computed(() => {
  const raw = stats.value?.by_work_source || []
  const rawMap = Object.fromEntries(raw.map((item) => [item.name, item.count]))
  return WORK_SOURCE_ORDER.map((name) => ({
    label: name,
    value: rawMap[name] || 0,
    display: `${rawMap[name] || 0}个`,
    color: '#164791',
  }))
})

const workSourceConclusions = computed(() => {
  const raw = stats.value?.by_work_source || []
  const rawMap = Object.fromEntries(raw.map((item) => [item.name, item.count]))
  const total = raw.reduce((sum, item) => sum + item.count, 0)
  if (!total) return ['暂无工作任务来源数据。']
  const result = []
  WORK_SOURCE_ORDER.forEach((name) => {
    const count = rawMap[name] || 0
    const pct = total ? Math.round(count / total * 100) : 0
    result.push(`${name}：${count}个（${pct}%）`)
  })
  return result
})

const PIE_COLORS = ['#164791', '#1e7c58', '#c26420', '#7c3aed', '#dc2626', '#0ea5e9', '#d946ef', '#854d0e', '#64748b', '#be123c']
const tempTaskWorkloadTotal = computed(() => {
  const raw = stats.value?.temp_task_workload_by_owner || []
  const total = raw.reduce((sum, item) => sum + (item.count || 0), 0)
  return Number.isInteger(total) ? total : Number(total.toFixed(1))
})
const tempTaskWorkloadPie = computed(() => {
  const raw = stats.value?.temp_task_workload_by_owner || []
  const sorted = raw.slice().sort((a, b) => b.count - a.count)
  return sorted.map((item, index) => ({
    label: item.name,
    value: item.count,
    display: `${item.count}h`,
    color: PIE_COLORS[index % PIE_COLORS.length],
  }))
})

const tempTaskPieOption = computed(() => {
  const data = tempTaskWorkloadPie.value
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c}h ({d}%)' },
    legend: {
      orient: 'vertical',
      right: 10,
      top: 'center',
      textStyle: { color: '#626b7c', fontSize: 12 },
      formatter: (name) => {
        const item = data.find((d) => d.label === name)
        return item ? `${name}  ${item.value}h` : name
      },
    },
    series: [
      {
        type: 'pie',
        radius: ['45%', '70%'],
        center: ['35%', '50%'],
        avoidLabelOverlap: false,
        itemStyle: { borderRadius: 3, borderColor: '#ffffff', borderWidth: 2 },
        label: {
          show: true,
          position: 'outside',
          formatter: '{b}\n{c}h',
          fontSize: 12,
          color: '#626b7c',
        },
        emphasis: {
          label: { show: true, fontSize: 14, fontWeight: 'bold' },
        },
        data: data.map((item) => ({
          name: item.label,
          value: item.value,
          itemStyle: { color: item.color },
        })),
      },
    ],
  }
})

const OVERDUE_PIE_COLORS = ['#dc2626', '#ea580c', '#d97706', '#ca8a04', '#65a30d', '#16a34a', '#0d9488', '#0284c7', '#2563eb', '#7c3aed']

const MONTHLY_PIE_COLORS = ['#164791', '#1e7c58', '#c26420', '#7c3aed', '#dc2626', '#0ea5e9', '#d946ef', '#854d0e', '#64748b', '#be123c']
const monthlyWorkloadTotal = computed(() => {
  const raw = stats.value?.monthly_workload_by_owner || []
  const total = raw.reduce((sum, item) => sum + (item.count || 0), 0)
  // 修复浮点精度：14666.0000000000002 → 14666
  return Number.isInteger(total) ? total : Number(total.toFixed(1))
})
const monthlyWorkloadPie = computed(() => {
  const raw = stats.value?.monthly_workload_by_owner || []
  const sorted = raw.slice().sort((a, b) => b.count - a.count)
  return sorted.map((item, index) => ({
    label: item.name,
    value: item.count,
    display: `${item.count}h`,
    color: MONTHLY_PIE_COLORS[index % MONTHLY_PIE_COLORS.length],
  }))
})
const monthlyPieOption = computed(() => {
  const data = monthlyWorkloadPie.value
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c}h ({d}%)' },
    legend: {
      orient: 'vertical',
      right: 10,
      top: 'center',
      textStyle: { color: '#626b7c', fontSize: 12 },
      formatter: (name) => {
        const item = data.find((d) => d.label === name)
        return item ? `${name}  ${item.value}h` : name
      },
    },
    series: [
      {
        type: 'pie',
        radius: ['45%', '70%'],
        center: ['35%', '50%'],
        avoidLabelOverlap: false,
        itemStyle: { borderRadius: 3, borderColor: '#ffffff', borderWidth: 2 },
        label: {
          show: true,
          position: 'outside',
          formatter: '{b}\n{c}h',
          fontSize: 12,
          color: '#626b7c',
        },
        emphasis: {
          label: { show: true, fontSize: 14, fontWeight: 'bold' },
        },
        data: data.map((item) => ({
          name: item.label,
          value: item.value,
          itemStyle: { color: item.color },
        })),
      },
    ],
  }
})

const overdueTotalCount = computed(() => stats.value?.overdue_total_count || 0)
const overdueOwnerCount = computed(() => (stats.value?.overdue_work_items_by_owner || []).length)
const overduePie = computed(() => {
  const raw = stats.value?.overdue_work_items_by_owner || []
  const sorted = raw.slice().sort((a, b) => b.count - a.count)
  return sorted.map((item, index) => ({
    label: item.name,
    value: item.count,
    display: `${item.count}项`,
    color: OVERDUE_PIE_COLORS[index % OVERDUE_PIE_COLORS.length],
  }))
})
const overduePieOption = computed(() => {
  const data = overduePie.value
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c}项 ({d}%)' },
    legend: {
      orient: 'vertical',
      right: 10,
      top: 'center',
      textStyle: { color: '#626b7c', fontSize: 12 },
      formatter: (name) => {
        const item = data.find((d) => d.label === name)
        return item ? `${name}  ${item.value}项` : name
      },
    },
    series: [
      {
        type: 'pie',
        radius: ['45%', '70%'],
        center: ['35%', '50%'],
        avoidLabelOverlap: false,
        itemStyle: { borderRadius: 3, borderColor: '#ffffff', borderWidth: 2 },
        label: {
          show: true,
          position: 'outside',
          formatter: '{b}\n{c}项',
          fontSize: 12,
          color: '#626b7c',
        },
        emphasis: {
          label: { show: true, fontSize: 14, fontWeight: 'bold' },
        },
        data: data.map((item) => ({
          name: item.label,
          value: item.value,
          itemStyle: { color: item.color },
        })),
      },
    ],
  }
})

const projectCompareOption = computed(() => {
  const data = projectStats.value || []
  const projects = data.map(d => d.name)
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['工作项总数', '临时插入任务', '超期完成'], top: 0 },
    grid: { left: 50, right: 20, bottom: 40, top: 40 },
    xAxis: { type: 'category', data: projects, axisLabel: { rotate: 0, fontSize: 16, fontWeight: 'bold' } },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      { name: '工作项总数', type: 'bar', barMaxWidth: 28, barGap: '80%', data: data.map(d => d.total), itemStyle: { color: '#164791' }, label: { show: true, position: 'top', fontSize: 11, color: '#000' } },
      { name: '临时插入任务', type: 'bar', barMaxWidth: 28, data: data.map(d => d.temp_task), itemStyle: { color: '#f6993f' }, label: { show: true, position: 'top', fontSize: 11, color: '#000' } },
      { name: '超期完成', type: 'bar', barMaxWidth: 28, data: data.map(d => d.overdue), itemStyle: { color: '#e74c3c' }, label: { show: true, position: 'top', fontSize: 11, color: '#000' } },
    ],
  }
})

const workloadCompareOption = computed(() => {
  const data = projectStats.value || []
  const projects = data.map(d => d.name)
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['总工时', '临时插入任务工时'], top: 0 },
    grid: { left: 60, right: 20, bottom: 40, top: 40 },
    xAxis: { type: 'category', data: projects, axisLabel: { rotate: 0, fontSize: 16, fontWeight: 'bold' } },
    yAxis: { type: 'value', name: '工时(h)', minInterval: 1 },
    series: [
      {
        name: '总工时', type: 'bar', barMaxWidth: 40, barGap: '80%',
        data: data.map(d => d.total_workload ? Number(d.total_workload.toFixed(1)) : 0),
        itemStyle: { color: '#164791' },
        label: { show: true, position: 'top', fontSize: 13, fontWeight: 'bold', color: '#000', formatter: p => p.value + 'h' },
      },
      {
        name: '临时插入任务工时', type: 'bar', barMaxWidth: 40,
        data: data.map(d => {
          const tw = d.temp_workload ? Number(d.temp_workload.toFixed(1)) : 0
          const ratio = d.total_workload ? (d.temp_workload / d.total_workload * 100).toFixed(1) + '%' : '0%'
          return { value: tw, ratio }
        }),
        itemStyle: { color: '#f6993f' },
        label: { show: true, position: 'top', distance: 8, fontSize: 12, fontWeight: 'bold', color: '#000', formatter: p => p.value + 'h (' + p.data.ratio + ')' },
      },
    ],
  }
})

const projectCompareConclusion = computed(() => {
  const d = projectStats.value
  if (!d || !d.length) return '<p>暂无数据</p>'

  const total = d.reduce((s, i) => s + (i.total || 0), 0)
  const temp = d.reduce((s, i) => s + (i.temp_task || 0), 0)
  const overdue = d.reduce((s, i) => s + (i.overdue || 0), 0)
  const tempRatio = total ? (temp / total * 100).toFixed(1) : 0
  const overdueRatio = total ? (overdue / total * 100).toFixed(1) : 0

  const worst = [...d].sort((a, b) => (b.overdue || 0) - (a.overdue || 0))[0]
  const bestTemp = [...d].sort((a, b) => (a.temp_task || 0) - (b.temp_task || 0))[0]

  return `
    <p>全部项目共 <b>${total}</b> 个工作项，其中临时插入 <b>${temp}</b> 项（占 ${tempRatio}%），超期完成 <b>${overdue}</b> 项（占 ${overdueRatio}%）。</p>
    <p style="margin-top:6px">超期完成最多的是 <b>${worst?.group || '--'}</b>（${worst?.overdue || 0} 项），建议重点跟进其排期合理性。</p>
    <p style="margin-top:6px">临时插入最少的是 <b>${bestTemp?.group || '--'}</b>（${bestTemp?.temp_task || 0} 项），可参考其需求管理方式。</p>
  `
})

const workloadCompareConclusion = computed(() => {
  const d = projectStats.value
  if (!d || !d.length) return '<p>暂无数据</p>'

  const totalH = d.reduce((s, i) => s + (i.total_workload || 0), 0)
  const tempH = d.reduce((s, i) => s + (i.temp_workload || 0), 0)
  const tempRatio = totalH ? (tempH / totalH * 100).toFixed(1) : 0

  const worst = [...d].sort((a, b) => (b.temp_workload || 0) - (a.temp_workload || 0))[0]
  const worstRatio = worst?.total_workload ? (worst.temp_workload / worst.total_workload * 100).toFixed(1) : 0

  return `
    <p>全部项目总工时 <b>${totalH.toFixed(1)}h</b>，其中临时插入任务工时 <b>${tempH.toFixed(1)}h</b>（占 ${tempRatio}%）。</p>
    <p style="margin-top:6px">临时工时占比最高的是 <b>${worst?.group || '--'}</b>（${worstRatio}%，${worst?.temp_workload?.toFixed(1) || 0}h），建议减少需求变更以控制额外工时开销。</p>
  `
})

function formatDatetime(val) {
  if (!val) return '--'
  const d = new Date(val)
  if (isNaN(d.getTime())) return '--'
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

function formatEmpty(val) {
  return val || '--'
}

function buildParams(extra = {}) {
  const params = { page: page.value, page_size: pageSize.value, ...extra }
  if (activeGroup.value !== 'all') params.group = activeGroup.value
  const project = getFilterValue('project_name')
  const itemType = getFilterValue('item_type')
  const itemStatus = getFilterValue('item_status')
  const sprintName = getFilterValue('sprint_name')
  const createdAt = getFilterValue('created_at')
  if (project?.length) params.project_name = project.join(',')
  if (itemType?.length) params.item_type = itemType.join(',')
  if (itemStatus?.length) params.item_status = itemStatus.join(',')
  if (sprintName?.length) params.sprint_name = sprintName.join(',')
  if (createdAt?.op === 'gt' && createdAt.date) {
    params.created_at_start = createdAt.date
  }
  if (createdAt?.op === 'lt' && createdAt.date) {
    params.created_at_end = createdAt.date
  }
  if (createdAt?.op === 'between' && createdAt.range?.length === 2) {
    params.created_at_start = createdAt.range[0]
    params.created_at_end = createdAt.range[1]
  }
  if (overdueOnly.value) params.overdue_only = true
  return params
}

function getCurrentFilters() {
  return buildParams()
}

const { analysis, loading: aiLoading, hasAnalyzed, refreshAnalysis } = useAiAnalysis('projectManagement', getCurrentFilters)

async function loadStats() {
  const reqId = loadRequestId
  try {
    const res = await getWorkItemStats(buildParams())
    if (reqId !== loadRequestId) return
    stats.value = res?.data || res || { total_count: 0, by_status: [], by_owner: [], by_type: [], by_work_source: [], temp_task_workload_by_owner: [], overdue_total_count: 0, overdue_work_items_by_owner: [], monthly_workload_by_owner: [] }
  } catch (e) {
    if (reqId !== loadRequestId) return
    console.error('项目管理统计加载失败:', e)
  }
}

async function loadList() {
  const reqId = loadRequestId
  try {
    const res = await getWorkItemList(buildParams())
    if (reqId !== loadRequestId) return
    const data = res?.data || res || { total: 0, list: [] }
    workitemTotal.value = data.total || 0
    workitemList.value = data.list || []
  } catch (e) {
    if (reqId !== loadRequestId) return
    console.error('项目管理列表加载失败:', e)
  }
}

async function loadAllData() {
  const isAll = activeGroup.value === 'all'
  await Promise.all([
    loadStats(),
    loadList(),
    loadSprintOptions(),
    ...(isAll ? [loadProjectStats()] : []),
  ])
}

async function loadSprintOptions() {
  const reqId = loadRequestId
  try {
    const params = activeGroup.value !== 'all' ? { group: activeGroup.value } : {}
    const res = await getSprintOptions(params)
    if (reqId !== loadRequestId) return
    const sprints = Array.isArray(res) ? res : (res?.data || [])
    const sprintFilter = filters.value.find(f => f.key === 'sprint_name')
    if (sprintFilter) sprintFilter.options = sprints.map(s => ({ label: s, value: s }))
  } catch (e) {
    if (reqId !== loadRequestId) return
    console.error('迭代选项加载失败:', e)
  }
}

async function loadProjectStats() {
  const reqId = loadRequestId
  try {
    const params = {}
    const createdAt = getFilterValue('created_at')
    if (createdAt?.op === 'gt' && createdAt.date) params.created_at_start = createdAt.date
    if (createdAt?.op === 'lt' && createdAt.date) params.created_at_end = createdAt.date
    if (createdAt?.op === 'between' && createdAt.range?.length === 2) {
      params.created_at_start = createdAt.range[0]
      params.created_at_end = createdAt.range[1]
    }
    const project = getFilterValue('project_name')
    const itemType = getFilterValue('item_type')
    const itemStatus = getFilterValue('item_status')
    if (project?.length) params.project_name = project.join(',')
    if (itemType?.length) params.item_type = itemType.join(',')
    if (itemStatus?.length) params.item_status = itemStatus.join(',')
    const res = await getWorkItemStatsByProject(params)
    if (reqId !== loadRequestId) return
    projectStats.value = Array.isArray(res) ? res : (res?.data || [])
  } catch (e) {
    if (reqId !== loadRequestId) return
    console.error('项目维度统计加载失败:', e)
  }
}

function handleGroupChange() {
  overdueOnly.value = false
  projectStats.value = []
  filters.value.forEach(f => {
    if (f.key === 'created_at') {
      f.value = { ...f.defaultValue }
    } else {
      f.value = f.defaultValue || []
    }
  })
  page.value = 1
  loadRequestId++
  loadAllData().then(() => refreshAnalysis())
}

const syncing = ref(false)
async function handleSyncPingcode() {
  syncing.value = true
  try {
    const res = await syncWorkitemsFromPingcode()
    ElMessage.success(`同步完成：新增 ${res.created} 条，更新 ${res.updated} 条，跳过 ${res.skipped} 条`)
    loadRequestId++
    loadAllData()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '同步失败')
  } finally {
    syncing.value = false
  }
}

function handleFilterAction(action) {
  if (action.label === '查询') {
    page.value = 1
    loadRequestId++
    loadAllData().then(() => refreshAnalysis())
  } else if (action.label === '重置') {
    overdueOnly.value = false
    filters.value.forEach(f => {
      if (f.key === 'created_at') {
        f.value = { ...f.defaultValue }
      } else {
        f.value = f.defaultValue || []
      }
    })
    page.value = 1
    loadRequestId++
    loadAllData().then(() => refreshAnalysis())
  } else if (action.label === '同步PingCode') {
    handleSyncPingcode()
  }
}

function toggleOverdueOnly() {
  overdueOnly.value = !overdueOnly.value
  page.value = 1
  loadRequestId++
  loadAllData()
}

function handleFiltersUpdate(newItems) {
  newItems.forEach((item, index) => {
    if (filters.value[index]) {
      filters.value[index].value = item.value
    }
  })
}

function handleReset() {
  filters.value.forEach(f => {
    if (f.key === 'created_at') {
      f.value = { ...f.defaultValue }
    } else {
      f.value = f.defaultValue || []
    }
  })
  page.value = 1
  loadAllData().then(() => refreshAnalysis())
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

const tableColumns = [
  { key: 'row_index', label: '序号', width: 70 },
  { key: 'item_code', label: '编号', minWidth: 120, formatter: formatEmpty },
  { key: 'item_title', label: '标题', minWidth: 260, formatter: formatEmpty },
  { key: 'item_status', label: '状态', minWidth: 140, formatter: formatEmpty },
  { key: 'owner_name', label: '负责人', minWidth: 120, formatter: formatEmpty },
  { key: 'sprint_name', label: '迭代', minWidth: 120, formatter: formatEmpty },
  { key: 'parent_work_item', label: '父工作项', minWidth: 220, formatter: formatEmpty },
  { key: 'priority_name', label: '优先级', minWidth: 100, formatter: formatEmpty },
  { key: 'created_at', label: '创建时间', minWidth: 170, formatter: formatDatetime },
  { key: 'version_name', label: '所属发布', minWidth: 140, formatter: formatEmpty },
  { key: 'work_source', label: '工作任务来源', minWidth: 140, formatter: formatEmpty },
  { key: 'start_time', label: '开始时间', minWidth: 170, formatter: formatDatetime },
  { key: 'planned_finish_time', label: '计划结束时间', minWidth: 170, formatter: formatDatetime },
  { key: 'actual_finish_time', label: '完成时间', minWidth: 170, formatter: formatDatetime },
  { key: 'registered_workload', label: '登记工时', minWidth: 100, formatter: formatEmpty },
]

onMounted(async () => {
  await loadAllData()
})
</script>

<template>
  <div class="page-shell">
    <el-tabs v-model="activeGroup" class="project-tabs" @tab-change="handleGroupChange">
      <el-tab-pane v-for="tab in groupTabs" :key="tab.key" :label="tab.label" :name="tab.key" />
    </el-tabs>

    <div class="project-filter">
      <FilterPanel :items="filters" :actions="filterPanelActions" :show-labels="true" @action="handleFilterAction" @update:items="handleFiltersUpdate" />
    </div>

    <StatCards :items="statCards" />

    <section class="content-grid project-grid project-grid--status">
      <ChartCard
        title="工作项状态分布"
        description="按当前筛选范围展示工作项状态结构。"
        :trend="statusTrend"
        :legend="[{ label: '状态工作项数量', color: '#164791' }]"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>状态关注结论</h3>
          <p>基于当前筛选范围的工作项状态分析说明。</p>
        </div>
        <ul class="insight-list">
          <li v-for="item in statusConclusions" :key="item">{{ item }}</li>
        </ul>
      </article>
    </section>

    <section class="content-grid project-grid project-grid--owner">
      <ChartCard
        title="负责人分析"
        description="按负责人统计在手工作项量，反映交付压力分布。"
        :bars="ownerBars"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>负责人关注结论</h3>
          <p>责任归属与交付压力分析。</p>
        </div>
        <ul class="insight-list">
          <li v-for="item in ownerConclusions" :key="item">{{ item }}</li>
        </ul>
      </article>
    </section>

    <section class="content-grid project-grid project-grid--workload">
      <article class="panel-card workload-total-card">
        <div class="workload-total-card__body">
          <p class="workload-total-card__label">月度项目总工时统计</p>
          <p class="workload-total-card__value">{{ monthlyWorkloadTotal }}<span class="workload-total-card__unit">h</span></p>
          <p class="workload-total-card__sub">共 {{ monthlyWorkloadPie.length }} 人参与</p>
        </div>
      </article>
      <ChartCard
        title="月度项目工时分布"
        description="按负责人统计本月登记工时占比。"
        type="pie"
        :trend="monthlyWorkloadPie"
        :option="monthlyPieOption"
        height="300px"
      />
    </section>

    <section class="content-grid project-grid project-grid--owner">
      <ChartCard
        title="工作任务来源分布"
        description="按工作任务来源统计工作项量，识别任务导入渠道结构。"
        :bars="workSourceBars"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>工作任务来源结论</h3>
          <p>分析各来源渠道的工作项占比，辅助优化任务导入流程。</p>
        </div>
        <ul class="insight-list">
          <li v-for="(item, i) in workSourceConclusions" :key="i">{{ item }}</li>
        </ul>
      </article>
    </section>

    <section class="content-grid project-grid project-grid--workload">
      <article class="panel-card workload-total-card">
        <div class="workload-total-card__body">
          <p class="workload-total-card__label">临时插入任务登记工时总计</p>
          <p class="workload-total-card__value">{{ tempTaskWorkloadTotal }}<span class="workload-total-card__unit">h</span></p>
          <p class="workload-total-card__sub">共 {{ tempTaskWorkloadPie.length }} 人参与</p>
        </div>
      </article>
      <ChartCard
        title="临时插入任务耗时分布"
        description="按负责人统计登记工时占比。"
        type="pie"
        :trend="tempTaskWorkloadPie"
        :option="tempTaskPieOption"
        height="300px"
      />
    </section>

    <section class="content-grid project-grid project-grid--workload">
      <article class="panel-card workload-total-card" :class="{ 'workload-total-card--active': overdueOnly }" @click="toggleOverdueOnly" style="cursor: pointer;">
        <div class="workload-total-card__body">
          <p class="workload-total-card__label">超期完成的工作项</p>
          <p class="workload-total-card__value overdue-value">{{ overdueTotalCount }}<span class="workload-total-card__unit">项</span></p>
          <p class="workload-total-card__sub">共 {{ overdueOwnerCount }} 人涉及</p>
          <p v-if="overdueOnly" class="workload-total-card__hint">点击查看全部</p>
          <p v-else class="workload-total-card__hint">点击查看超期数据</p>
        </div>
      </article>
      <ChartCard
        title="超期完成工作项分布"
        description="按负责人统计超期完成的工作项数量占比。超期定义：①工作日内完成时间与计划结束时间之差＞1天；②若计划结束时间为周五，完成时间为下周一不算超期，下周二及之后算超期。"
        type="pie"
        :trend="overduePie"
        :option="overduePieOption"
        height="300px"
      />
    </section>

    <section v-if="activeGroup === 'all'" class="content-grid project-grid project-grid--status">
      <ChartCard
        title="各项目工作项对比"
        description="对比各项目工作项总数、临时插入任务数和超期完成数。"
        :option="projectCompareOption"
        height="340px"
      />
      <div class="panel-card conclusion-card">
        <div class="panel-card__header">
          <h3>结论分析</h3>
        </div>
        <div class="conclusion-card__body" v-html="projectCompareConclusion"></div>
      </div>
    </section>

    <section v-if="activeGroup === 'all'" class="content-grid project-grid project-grid--status">
      <ChartCard
        title="各项目工时对比"
        description="对比各项目总工时与临时插入任务工时及占比。"
        :option="workloadCompareOption"
        height="340px"
      />
      <div class="panel-card conclusion-card">
        <div class="panel-card__header">
          <h3>结论分析</h3>
        </div>
        <div class="conclusion-card__body" v-html="workloadCompareConclusion"></div>
      </div>
    </section>

    <TableCard
      title="工作项明细"
      :columns="tableColumns"
      :rows="workitemList"
      :total="workitemTotal"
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
.project-tabs {
  margin-bottom: 0;
  padding: 0 4px;
}

.project-tabs :deep(.el-tabs__header) {
  margin: 0;
}

.project-tabs :deep(.el-tabs__nav-wrap::after) {
  background-color: #e1e5ec;
  height: 1px;
}

.project-tabs :deep(.el-tabs__item) {
  font-size: 14px;
  font-weight: 600;
  color: #626b7c;
  height: 42px;
  line-height: 42px;
  border-radius: 6px 6px 0 0;
  transition: all 0.2s;
  padding: 0 20px !important;
}

.project-tabs :deep(.el-tabs__item:hover) {
  color: #164791;
  background: #e8f0fc;
}

.project-tabs :deep(.el-tabs__item.is-active) {
  color: #164791;
  background: #e8f0fc;
  font-weight: 700;
}

.project-tabs :deep(.el-tabs__active-bar) {
  background-color: #164791;
  height: 3px;
  border-radius: 2px;
}

.project-filter {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: center;
  justify-content: space-between;
}

.project-filter :deep(.page-filter) {
  width: 100%;
}

.project-filter__items {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: center;
}

.project-filter__item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.project-filter__label {
  font-size: 14px;
  font-weight: 600;
  color: #626b7c;
  white-space: nowrap;
}

.project-filter__actions {
  display: flex;
  gap: 8px;
}

.project-grid--status,
.project-grid--owner {
  grid-template-columns: 80% 20%;
}

.project-grid--workload {
  grid-template-columns: 25% 75%;
}

.workload-total-card {
  display: flex;
  align-items: center;
  justify-content: center;
}

.workload-total-card__body {
  text-align: center;
}

.workload-total-card__label {
  font-size: 14px;
  color: #626b7c;
  margin-bottom: 8px;
}

.workload-total-card__value {
  font-size: 48px;
  font-weight: 700;
  color: #164791;
  line-height: 1.1;
}

.workload-total-card__unit {
  font-size: 20px;
  font-weight: 400;
  color: #949fb1;
  margin-left: 4px;
}

.workload-total-card__sub {
  font-size: 13px;
  color: #949fb1;
  margin-top: 6px;
}

.workload-total-card__hint {
  font-size: 12px;
  color: #3b82f6;
  margin-top: 8px;
}

.workload-total-card--active {
  border: 2px solid #3b82f6;
  background: #eff6ff;
}

.overdue-value {
  color: #dc2626;
}

.conclusion-card {
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.conclusion-card :deep(.panel-card__header h3) {
  margin-bottom: 12px;
}

.conclusion-card__body {
  font-size: 14px;
  line-height: 1.7;
  color: #374151;
}

.conclusion-card__body :deep(b) {
  color: #164791;
  font-weight: 600;
}

.conclusion-card__body :deep(p) {
  margin: 0;
}
</style>
