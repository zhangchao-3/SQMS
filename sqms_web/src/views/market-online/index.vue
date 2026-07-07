<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import FilterPanel from '../../components/common/FilterPanel.vue'
import StatCards from '../../components/common/StatCards.vue'
import ChartCard from '../../components/common/ChartCard.vue'
import TableCard from '../../components/common/TableCard.vue'
import AiAnalysisCard from '../../components/common/AiAnalysisCard.vue'
import { useAiAnalysis } from '../../composables/useAiAnalysis'
import { getOnlineList, getOnlineStats, syncOnlineFromPingcode } from '../../api/market'

const groupTabs = [
  { key: 'swas_online', label: 'SWAS增强服务产品', projects: ['SWAS增强服务产品', 'CGBAS商业版', '监测自运营', 'SWAS自运营维护项目', 'PointSky', '问题解决任务', '测站运维'] },
  { key: 'oper_online', label: '运营平台', projects: ['运营平台'] },
  { key: 'swas_test', label: 'SWAS增强服务（提测单）', projects: ['PointNet', 'PointSky', 'CGBASPro', '监测自运营', '运营平台'], product: 'SWAS增强服务（提测单）' },
]

const activeGroup = ref('swas_online')
const tablePage = ref(1)
const tablePageSize = ref(10)

const currentProjects = computed(() => {
  const tab = groupTabs.find((t) => t.key === activeGroup.value)
  return tab ? tab.projects : []
})

const currentProduct = computed(() => {
  const tab = groupTabs.find((t) => t.key === activeGroup.value)
  return tab ? (tab.product || null) : null
})

const TAB_FILTER_DEFAULTS = {
  swas_online: {
    severity: ['致命', '严重', '一般', '轻微', '未分级'],
    issue_type: ['RDM问题'],
    issue_category: ['功能问题', '性能问题', '算法问题', '数据运维类', '环境部署类'],
    status: ['关闭已解决', '完成', '正在发布', '问题受理中', '已关闭', '已完成', '待处理', '挂起不解决', '提出人确认', '进行中', '修改中', '关闭', '工单需求已转化', '【需求】已完成', '【需求】已关闭', '回归测试中', '挂起待定位', '测试确认问题'],
  },
  oper_online: {
    severity: ['致命', '严重', '一般', '轻微', '未分级'],
    issue_type: ['RDM问题'],
    issue_category: ['功能问题', '性能问题', '算法问题'],
  },
  swas_test: {
    severity: [],
    issue_type: [],
    issue_category: [],
    status: [],
  },
}

const filters = ref(activeGroup.value === 'swas_test' ? [
  { key: 'status', type: 'select', label: '状态', multiple: true, value: [], defaultValue: [], options: [
    { label: '关闭已解决', value: '关闭已解决' },
    { label: '完成', value: '完成' },
    { label: '关闭（非问题）', value: '关闭（非问题）' },
    { label: '正在发布', value: '正在发布' },
    { label: '问题受理中', value: '问题受理中' },
    { label: '已关闭', value: '已关闭' },
    { label: '已完成', value: '已完成' },
    { label: '待处理', value: '待处理' },
    { label: '挂起不解决', value: '挂起不解决' },
    { label: '提出人确认', value: '提出人确认' },
    { label: '进行中', value: '进行中' },
    { label: '修改中', value: '修改中' },
    { label: '关闭', value: '关闭' },
    { label: '工单需求已转化', value: '工单需求已转化' },
    { label: '【需求】已完成', value: '【需求】已完成' },
    { label: '【需求】已关闭', value: '【需求】已关闭' },
    { label: '回归测试中', value: '回归测试中' },
    { label: '挂起待定位', value: '挂起待定位' },
    { label: '测试确认问题', value: '测试确认问题' },
  ]},
  { key: 'project_name', type: 'select', label: '所属项目', multiple: true, value: [], defaultValue: [], options: [
    { label: 'PointNet', value: 'PointNet' },
    { label: 'PointSky', value: 'PointSky' },
    { label: 'CGBASPro', value: 'CGBASPro' },
    { label: '监测自运营', value: '监测自运营' },
    { label: '运营平台', value: '运营平台' },
  ]},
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
] : [
  { key: 'severity', type: 'select', label: '严重性', multiple: true, value: ['致命', '严重', '一般', '轻微', '未分级'], defaultValue: ['致命', '严重', '一般', '轻微', '未分级'], options: [
    { label: '致命', value: '致命' },
    { label: '严重', value: '严重' },
    { label: '一般', value: '一般' },
    { label: '轻微', value: '轻微' },
    { label: '需求类', value: '需求类' },
    { label: '运维类', value: '运维类' },
    { label: '未分级', value: '未分级' },
  ]},
  { key: 'issue_type', type: 'select', label: '类型', multiple: true, value: ['RDM问题'], defaultValue: ['RDM问题'], options: [
    { label: 'RDM问题', value: 'RDM问题' },
    { label: '提测单', value: '提测单' },
    { label: '需求', value: '需求' },
    { label: '数据运维类及环境部署', value: '数据运维类及环境部署' },
    { label: '技术支持', value: '技术支持' },
    { label: '缺陷', value: '缺陷' },
  ]},
  { key: 'issue_category', type: 'select', label: '问题类型', multiple: true, value: ['功能问题', '性能问题', '算法问题', '数据运维类', '环境部署类'], defaultValue: ['功能问题', '性能问题', '算法问题', '数据运维类', '环境部署类'], options: [
    { label: '功能问题', value: '功能问题' },
    { label: '性能问题', value: '性能问题' },
    { label: '算法问题', value: '算法问题' },
    { label: '需求问题', value: '需求问题' },
    { label: '环境部署类', value: '环境部署类' },
    { label: '数据运维类', value: '数据运维类' },
    { label: '缺陷', value: '缺陷' },
  ]},
  { key: 'status', type: 'select', label: '状态', multiple: true, value: ['关闭已解决', '完成', '正在发布', '问题受理中', '已关闭', '已完成', '待处理', '挂起不解决', '提出人确认', '进行中', '修改中', '关闭', '工单需求已转化', '【需求】已完成', '【需求】已关闭', '回归测试中', '挂起待定位', '测试确认问题'], defaultValue: ['关闭已解决', '完成', '正在发布', '问题受理中', '已关闭', '已完成', '待处理', '挂起不解决', '提出人确认', '进行中', '修改中', '关闭', '工单需求已转化', '【需求】已完成', '【需求】已关闭', '回归测试中', '挂起待定位', '测试确认问题'], options: [
    { label: '关闭已解决', value: '关闭已解决' },
    { label: '完成', value: '完成' },
    { label: '关闭（非问题）', value: '关闭（非问题）' },
    { label: '正在发布', value: '正在发布' },
    { label: '问题受理中', value: '问题受理中' },
    { label: '已关闭', value: '已关闭' },
    { label: '已完成', value: '已完成' },
    { label: '待处理', value: '待处理' },
    { label: '挂起不解决', value: '挂起不解决' },
    { label: '提出人确认', value: '提出人确认' },
    { label: '进行中', value: '进行中' },
    { label: '修改中', value: '修改中' },
    { label: '关闭', value: '关闭' },
    { label: '工单需求已转化', value: '工单需求已转化' },
    { label: '【需求】已完成', value: '【需求】已完成' },
    { label: '【需求】已关闭', value: '【需求】已关闭' },
    { label: '回归测试中', value: '回归测试中' },
    { label: '挂起待定位', value: '挂起待定位' },
    { label: '测试确认问题', value: '测试确认问题' },
  ]},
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

function getFilterValue(key) {
  const item = filters.value.find(f => f.key === key)
  return item ? item.value : ''
}

const actions = [
  { label: '查询', type: 'primary' },
  { label: '重置', type: 'default' },
  { label: '同步PingCode', type: 'success' },
]

const stats = ref({ total_count: 0, by_severity: [], by_type: [], by_project: [], by_status: [] })
const tableData = reactive({ list: [], total: 0 })
const loading = ref(false)

const statCards = computed(() => {
  const high = (stats.value.by_severity || [])
    .filter(s => s.name === '致命' || s.name === '严重')
    .reduce((sum, s) => sum + (s.count || 0), 0)
  const base = [
    { label: '工单总量', value: String(stats.value.total_count || 0), tip: '来自 PingCode 产品管理模块' },
  ]
  if (activeGroup.value === 'swas_test') {
    const incomplete = (stats.value.by_status || [])
      .filter(s => s.name !== '完成')
      .reduce((sum, s) => sum + (s.count || 0), 0)
    base.push({ label: '未完成的提测单', value: String(incomplete), tip: '状态非"完成"的提测单', class: 'stat-card--warning' })
  } else {
    base.push({ label: '高严重性工单(致命/严重)', value: String(high), tip: '需优先推动关闭', class: 'stat-card--warning' })
  }
  base.push({ label: '统计维度', value: String((stats.value.by_status || []).length), tip: '按严重性、类型、项目、状态多维度统计' })
  const closedStatuses = ['关闭已解决', '正在发布', '提出人确认', '挂起不解决']
  const closedCount = (stats.value.by_status || [])
    .filter(s => closedStatuses.includes(s.name))
    .reduce((sum, s) => sum + (s.count || 0), 0)
  const total = stats.value.total_count || 0
  const rate = total > 0 ? (closedCount / total * 100).toFixed(2) + '%' : '0%'
  base.push({ label: '问题关闭率', value: rate, tip: `分子: ${closedStatuses.join('/')} (共${closedCount}条) / 分母: 全部${total}条`, class: 'stat-card--warning' })
  return base
})

const severityTrend = computed(() => {
  const colorMap = {
    '致命': '#a82c2c',
    '严重': '#c26420',
    '一般': '#949fb1',
    '轻微': '#164791',
    '需求类': '#7c3aed',
    '运维类': '#1e7c58',
    '未分级': '#949fb1',
  }
  return (stats.value.by_severity || []).map(s => ({
    label: s.name || '未分级',
    value: s.count || 0,
    display: `${s.count || 0}条`,
    color: colorMap[s.name] || '#949fb1',
  })).sort((a, b) => b.value - a.value)
})

const typeBars = computed(() =>
  (stats.value.by_type || []).map(t => ({
    label: t.name || '未分类',
    value: t.count || 0,
    display: `${t.count || 0}条`,
    color: '#164791',
  })).sort((a, b) => b.value - a.value)
)

const projectBars = computed(() =>
  (stats.value.by_project || []).map(p => ({
    label: p.name || '未知',
    value: p.count || 0,
    display: `${p.count || 0}条`,
    color: '#225bb8',
  })).sort((a, b) => b.value - a.value)
)

const severityConclusions = computed(() => {
  const items = stats.value.by_severity || []
  if (!items.length) return ['暂无数据，请点击查询加载。']
  return items.map(s => `${s.name || '未分级'} 工单共 ${s.count || 0} 条，请结合明细表跟踪关闭进展。`)
})

const typeConclusions = computed(() => {
  const items = stats.value.by_type || []
  if (!items.length) return ['暂无数据，请点击查询加载。']
  return items.map(t => `${t.name || '未分类'} 共 ${t.count || 0} 条，建议重点关注高频类型。`)
})

const tableColumns = computed(() => {
  const base = [
    { key: 'row_index', label: '序号', width: 70 },
    { key: 'issue_code', label: '编号' },
    { key: 'issue_title', label: '标题' },
    { key: 'issue_type', label: '类型' },
    { key: 'project_name', label: '所属项目' },
  ]
  if (activeGroup.value === 'swas_test') {
    return [
      ...base,
      { key: 'created_at', label: '创建时间' },
      { key: 'issue_status', label: '状态' },
      { key: 'test_smoke_result', label: '测试冒烟结果' },
      { key: 'dev_smoke_result', label: '开发冒烟结果' },
    ]
  }
  return [
    ...base,
    { key: 'severity', label: '严重性' },
    { key: 'issue_status', label: '状态' },
    { key: 'created_at', label: '创建时间' },
    { key: 'issue_category', label: '问题类型' },
    { key: 'owner_name', label: '负责人' },
    { key: 'expect_close_at', label: '期望解决日期' },
    { key: 'closed_at', label: '问题关闭时间' },
    { key: 'remark', label: '根源分析' },
  ]
})

const tableRows = computed(() =>
  (tableData.list || []).map((r, i) => ({ ...r, _index: (tablePage.value - 1) * tablePageSize.value + i + 1 }))
)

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

function handleGroupChange() {
  if (activeGroup.value === 'swas_test') {
    filters.value = [
      { key: 'status', type: 'select', label: '状态', multiple: true, value: [], defaultValue: [], options: [
        { label: '关闭已解决', value: '关闭已解决' },
        { label: '完成', value: '完成' },
        { label: '关闭（非问题）', value: '关闭（非问题）' },
        { label: '正在发布', value: '正在发布' },
        { label: '问题受理中', value: '问题受理中' },
        { label: '已关闭', value: '已关闭' },
        { label: '已完成', value: '已完成' },
        { label: '待处理', value: '待处理' },
        { label: '挂起不解决', value: '挂起不解决' },
        { label: '提出人确认', value: '提出人确认' },
        { label: '进行中', value: '进行中' },
        { label: '修改中', value: '修改中' },
        { label: '关闭', value: '关闭' },
        { label: '工单需求已转化', value: '工单需求已转化' },
        { label: '【需求】已完成', value: '【需求】已完成' },
        { label: '【需求】已关闭', value: '【需求】已关闭' },
        { label: '回归测试中', value: '回归测试中' },
        { label: '挂起待定位', value: '挂起待定位' },
        { label: '测试确认问题', value: '测试确认问题' },
      ]},
      { key: 'project_name', type: 'select', label: '所属项目', multiple: true, value: [], defaultValue: [], options: [
        { label: 'PointNet', value: 'PointNet' },
        { label: 'PointSky', value: 'PointSky' },
        { label: 'CGBASPro', value: 'CGBASPro' },
        { label: '监测自运营', value: '监测自运营' },
        { label: '运营平台', value: '运营平台' },
      ]},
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
    ]
  } else {
    filters.value = [
      { key: 'severity', type: 'select', label: '严重性', multiple: true, value: ['致命', '严重', '一般', '轻微', '未分级'], defaultValue: ['致命', '严重', '一般', '轻微', '未分级'], options: [
        { label: '致命', value: '致命' },
        { label: '严重', value: '严重' },
        { label: '一般', value: '一般' },
        { label: '轻微', value: '轻微' },
        { label: '需求类', value: '需求类' },
        { label: '运维类', value: '运维类' },
        { label: '未分级', value: '未分级' },
      ]},
      { key: 'issue_type', type: 'select', label: '类型', multiple: true, value: ['RDM问题'], defaultValue: ['RDM问题'], options: [
        { label: 'RDM问题', value: 'RDM问题' },
        { label: '提测单', value: '提测单' },
        { label: '需求', value: '需求' },
        { label: '数据运维类及环境部署', value: '数据运维类及环境部署' },
        { label: '技术支持', value: '技术支持' },
        { label: '缺陷', value: '缺陷' },
      ]},
      { key: 'issue_category', type: 'select', label: '问题类型', multiple: true, value: ['功能问题', '性能问题', '算法问题', '数据运维类', '环境部署类'], defaultValue: ['功能问题', '性能问题', '算法问题', '数据运维类', '环境部署类'], options: [
        { label: '功能问题', value: '功能问题' },
        { label: '性能问题', value: '性能问题' },
        { label: '算法问题', value: '算法问题' },
        { label: '需求问题', value: '需求问题' },
        { label: '环境部署类', value: '环境部署类' },
        { label: '数据运维类', value: '数据运维类' },
        { label: '缺陷', value: '缺陷' },
      ]},
      { key: 'status', type: 'select', label: '状态', multiple: true, value: ['关闭已解决', '完成', '正在发布', '问题受理中', '已关闭', '已完成', '待处理', '挂起不解决', '提出人确认', '进行中', '修改中', '关闭', '工单需求已转化', '【需求】已完成', '【需求】已关闭', '回归测试中', '挂起待定位', '测试确认问题'], defaultValue: ['关闭已解决', '完成', '正在发布', '问题受理中', '已关闭', '已完成', '待处理', '挂起不解决', '提出人确认', '进行中', '修改中', '关闭', '工单需求已转化', '【需求】已完成', '【需求】已关闭', '回归测试中', '挂起待定位', '测试确认问题'], options: [
        { label: '关闭已解决', value: '关闭已解决' },
        { label: '完成', value: '完成' },
        { label: '关闭（非问题）', value: '关闭（非问题）' },
        { label: '正在发布', value: '正在发布' },
        { label: '问题受理中', value: '问题受理中' },
        { label: '已关闭', value: '已关闭' },
        { label: '已完成', value: '已完成' },
        { label: '待处理', value: '待处理' },
        { label: '挂起不解决', value: '挂起不解决' },
        { label: '提出人确认', value: '提出人确认' },
        { label: '进行中', value: '进行中' },
        { label: '修改中', value: '修改中' },
        { label: '关闭', value: '关闭' },
        { label: '工单需求已转化', value: '工单需求已转化' },
        { label: '【需求】已完成', value: '【需求】已完成' },
        { label: '【需求】已关闭', value: '【需求】已关闭' },
        { label: '回归测试中', value: '回归测试中' },
        { label: '挂起待定位', value: '挂起待定位' },
        { label: '测试确认问题', value: '测试确认问题' },
      ]},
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
    ]
  }
  tablePage.value = 1
  fetchData()
}

async function fetchData() {
  loading.value = true
  try {
    const params = { page: tablePage.value, page_size: tablePageSize.value }
    const severity = getFilterValue('severity')
    const issueType = getFilterValue('issue_type')
    const issueCategory = getFilterValue('issue_category')
    const status = getFilterValue('status')
    const createdAt = getFilterValue('created_at')

    params.project_name = currentProjects.value.join(',')
    if (currentProduct.value) params.product_name = currentProduct.value
    if (!isDefault('severity')) params.severity = Array.isArray(severity) ? severity.join(',') : severity
    if (!isDefault('issue_type')) params.issue_type = Array.isArray(issueType) ? issueType.join(',') : issueType
    if (!isDefault('issue_category')) params.issue_category = Array.isArray(issueCategory) ? issueCategory.join(',') : issueCategory
    if (!isDefault('status')) params.issue_status = Array.isArray(status) ? status.join(',') : status
    const projectName = getFilterValue('project_name')
    if (!isDefault('project_name') && projectName) {
      const selected = Array.isArray(projectName) ? projectName : [projectName]
      if (selected.length > 0) params.project_name = selected.join(',')
    }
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

    const [listRes, statsRes] = await Promise.all([
      getOnlineList(params),
      getOnlineStats({
        project_name: params.project_name,
        product_name: params.product_name,
        severity: params.severity,
        issue_type: params.issue_type,
        issue_category: params.issue_category,
        issue_status: params.issue_status,
        created_at_start: params.created_at_start,
        created_at_end: params.created_at_end,
      }),
    ])
    tableData.list = listRes.list || []
    tableData.total = listRes.total || 0
    stats.value = statsRes || { total_count: 0, by_severity: [], by_type: [], by_project: [], by_status: [] }
  } catch (e) {
    console.error('市场线上数据加载失败:', e)
  } finally {
    loading.value = false
  }
}

function getCurrentFilters() {
  const params = {}
  const severity = getFilterValue('severity')
  const issueType = getFilterValue('issue_type')
  const issueCategory = getFilterValue('issue_category')
  const status = getFilterValue('status')
  const createdAt = getFilterValue('created_at')

  params.project_name = currentProjects.value.join(',')
  if (!isDefault('severity')) params.severity = Array.isArray(severity) ? severity.join(',') : severity
  if (!isDefault('issue_type')) params.issue_type = Array.isArray(issueType) ? issueType.join(',') : issueType
  if (!isDefault('issue_category')) params.issue_category = Array.isArray(issueCategory) ? issueCategory.join(',') : issueCategory
  if (!isDefault('status')) params.issue_status = Array.isArray(status) ? status.join(',') : status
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
  return params
}
const { analysis, loading: aiLoading, hasAnalyzed, refreshAnalysis } = useAiAnalysis('marketOnline', getCurrentFilters)

function handleFiltersUpdate(newItems) {
  newItems.forEach((item, index) => {
    if (filters.value[index]) {
      filters.value[index].value = item.value
    }
  })
}

function handleFilterAction(action) {
  if (action.label === '查询') {
    tablePage.value = 1
    fetchData()
    refreshAnalysis()
  } else if (action.label === '重置') {
    filters.value.forEach(f => {
      f.value = f.defaultValue !== undefined ? f.defaultValue : (f.multiple ? [] : '')
    })
    tablePage.value = 1
    fetchData()
    refreshAnalysis()
  } else if (action.label === '同步PingCode') {
    handleSyncPingCode()
  }
}

function handlePageChange(page) {
  tablePage.value = page
  fetchData()
}

function handleSizeChange(size) {
  tablePageSize.value = size
  tablePage.value = 1
  fetchData()
}

const syncing = ref(false)
async function handleSyncPingCode() {
  syncing.value = true
  try {
    const res = await syncOnlineFromPingcode()
    ElMessage.success(`同步完成：新增 ${res.created} 条，更新 ${res.updated} 条，跳过 ${res.skipped} 条`)
    if (res.errors && res.errors.length) {
      ElMessage.warning(res.errors.slice(0, 3).join('; '))
    }
    fetchData()
    refreshAnalysis()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '同步失败')
  } finally {
    syncing.value = false
  }
}

let autoSyncTimer = null

async function backgroundSync() {
  try {
    await syncOnlineFromPingcode()
    fetchData()
  } catch {
    // 静默失败，不打扰用户
  }
}

onMounted(() => {
  fetchData()
  backgroundSync()
  autoSyncTimer = setInterval(backgroundSync, 6 * 60 * 60 * 1000)
})

onUnmounted(() => {
  if (autoSyncTimer) {
    clearInterval(autoSyncTimer)
    autoSyncTimer = null
  }
})
</script>

<template>
  <div class="page-shell">
    <el-tabs v-model="activeGroup" class="market-tabs" @tab-change="handleGroupChange">
      <el-tab-pane v-for="tab in groupTabs" :key="tab.key" :label="tab.label" :name="tab.key" />
    </el-tabs>

    <div class="market-filter">
      <FilterPanel :items="filters" :actions="actions" :show-labels="true" @action="handleFilterAction" @update:items="handleFiltersUpdate" />
    </div>

    <div class="compact-stat-grid">
      <StatCards :items="statCards" />
    </div>

    <section v-if="activeGroup !== 'swas_test'" class="content-grid defect-grid">
      <ChartCard
        title="严重性分布"
        description="按严重性级别统计工单量，快速定位高优先级问题集中方向。"
        :trend="severityTrend"
        :legend="[
          { label: '致命', color: '#dc2626' },
          { label: '严重', color: '#ea580c' },
          { label: '一般', color: '#949fb1' },
          { label: '轻微', color: '#164791' },
          { label: '需求类', color: '#7c3aed' },
          { label: '运维类', color: '#059669' },
        ]"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>严重性关注结论</h3>
          <p>结合当前筛选条件，标注高严重性工单的关闭风险与推进建议。</p>
        </div>
        <ul class="insight-list">
          <li v-for="(item, i) in severityConclusions" :key="i">{{ item }}</li>
        </ul>
      </article>
    </section>

    <section class="content-grid release-grid">
      <ChartCard
        title="所属项目工单分布"
        description="按所属项目名称汇总工单量，识别当前市场反馈最集中的产品方向。"
        :bars="projectBars"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>项目风险速览</h3>
          <p>结合工单量与严重性，给出各产品当前的市场反馈质量风险快速判断。</p>
        </div>
        <ul class="insight-list">
          <li v-if="!projectBars.length">暂无数据，请点击查询加载。</li>
          <li v-for="(p, i) in projectBars" :key="i">{{ p.label }} 工单量 {{ p.display }}，建议结合严重性分布持续跟踪。</li>
        </ul>
      </article>
    </section>

    <TableCard
      title="市场线上反馈问题明细"
      :columns="tableColumns"
      :rows="tableRows"
      :total="tableData.total"
      :page-size="tablePageSize"
      :current-page="tablePage"
      show-pagination
      @page-change="handlePageChange"
      @size-change="handleSizeChange"
    >
      <template #cell-row_index="{ index }">
        {{ (tablePage - 1) * tablePageSize + index + 1 }}
      </template>
    </TableCard>

    <AiAnalysisCard title="AI质量分析（市场线上）" :analysis="analysis" :loading="aiLoading" :hasAnalyzed="hasAnalyzed" @analyze="refreshAnalysis" />
  </div>
</template>

<style scoped>
.market-tabs {
  margin-bottom: 0;
  padding: 0 4px;
}

.market-tabs :deep(.el-tabs__header) {
  margin: 0;
}

.compact-stat-grid :deep(.stat-grid) {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.compact-stat-grid :deep(.stat-card) {
  padding: 10px 12px;
}

.compact-stat-grid :deep(.stat-card__label) {
  font-size: 12px;
}

.compact-stat-grid :deep(.stat-card__value) {
  font-size: 20px;
  margin-top: 4px;
}

.compact-stat-grid :deep(.stat-card__tip) {
  font-size: 11px;
  margin-top: 4px;
}

.market-tabs :deep(.el-tabs__nav-wrap::after) {
  background-color: #e1e5ec;
  height: 1px;
}

.market-tabs :deep(.el-tabs__item) {
  font-size: 14px;
  font-weight: 600;
  color: #626b7c;
  height: 42px;
  line-height: 42px;
  border-radius: 6px 6px 0 0;
  transition: all 0.2s;
  padding: 0 20px !important;
}

.market-tabs :deep(.el-tabs__item:hover) {
  color: #164791;
  background: #e8f0fc;
}

.market-tabs :deep(.el-tabs__item.is-active) {
  color: #164791;
  background: #e8f0fc;
  font-weight: 700;
}

.market-tabs :deep(.el-tabs__active-bar) {
  background-color: #164791;
  height: 3px;
  border-radius: 2px;
}

.market-filter {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
}

.market-filter :deep(.page-filter) {
  width: 100%;
}

:deep(.stat-grid) {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

:deep(.stat-card--warning) {
  background: #fffbeb;
  border-color: #fde68a;
}

:deep(.stat-card--warning .stat-card__label) {
  color: #92400e;
}

:deep(.stat-card--warning .stat-card__value) {
  color: #b45309;
}

:deep(.stat-card--warning .stat-card__tip) {
  color: #d97706;
}

.date-filter {
  display: flex;
  align-items: center;
  gap: 8px;
}
.date-filter__label {
  font-size: 14px;
  font-weight: 500;
  color: #626b7c;
  white-space: nowrap;
}
</style>
