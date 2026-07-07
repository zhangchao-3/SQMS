<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import FilterPanel from '../../components/common/FilterPanel.vue'
import StatCards from '../../components/common/StatCards.vue'
import ChartCard from '../../components/common/ChartCard.vue'
import TableCard from '../../components/common/TableCard.vue'
import PageIntro from '../../components/common/PageIntro.vue'
import AiAnalysisCard from '../../components/common/AiAnalysisCard.vue'
import { useAiAnalysis } from '../../composables/useAiAnalysis'
import {
  getTaskList, getTaskDetail, createTask, updateTask, deleteTask, getTaskStats,
} from '../../api/report'

const introTags = ['月报生成', 'PPT产出', 'AI摘要复用', '模板调用']
const introMetrics = [
  { label: '默认模板', value: '公司通用质量月报模板' },
  { label: '当前焦点', value: '生成稳定性' },
]

// 筛选
const filterMonth = ref('')
const filterTaskStatus = ref('')
const filterKeyword = ref('')
const tablePage = ref(1)
const tablePageSize = ref(20)

const filters = ref([
  { key: 'report_month', type: 'date', label: '统计月份', value: '', defaultValue: '' },
  { key: 'task_status', type: 'select', label: '生成状态', value: '全部状态', defaultValue: '全部状态', options: [
    { label: '全部状态', value: '全部状态' },
    { label: '待生成', value: '待生成' },
    { label: '生成中', value: '生成中' },
    { label: '已完成', value: '已完成' },
    { label: '失败', value: '失败' },
  ]},
  { key: 'keyword', type: 'input', label: '关键字', value: '', defaultValue: '' },
])

const actions = [
  { label: '生成月报', type: 'primary' },
  { label: '查询', type: 'default' },
  { label: '重置', type: 'default' },
]

// 数据
const stats = ref({ total_count: 0, completed_count: 0, pending_count: 0, failed_count: 0 })
const tableData = reactive({ list: [], total: 0 })
const loading = ref(false)

// 弹窗
const showModal = ref(false)
const editingId = ref(null)
const form = reactive({
  report_name: '', report_month: '', template_version: '',
  task_status: '待生成', duration_desc: '', output_file_path: '',
})

const formRef = ref(null)

const rules = {
  report_name: [{ required: true, message: '请输入报告名称', trigger: 'blur' }],
  report_month: [{ required: true, message: '请选择报告月份', trigger: 'change' }],
}

function openCreate() {
  editingId.value = null
  form.report_name = ''; form.report_month = new Date().toISOString().slice(0, 7)
  form.template_version = ''; form.task_status = '待生成'
  form.duration_desc = ''; form.output_file_path = ''
  showModal.value = true
}

async function openEdit(row) {
  editingId.value = row.report_task_id
  try {
    const detail = await getTaskDetail(row.report_task_id)
    form.report_name = detail.report_name || ''; form.report_month = detail.report_month || ''
    form.template_version = detail.template_version || ''; form.task_status = detail.task_status || '待生成'
    form.duration_desc = detail.duration_desc || ''; form.output_file_path = detail.output_file_path || ''
  } catch { /* keep */ }
  showModal.value = true
}

async function handleSave() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  if (editingId.value) {
    await updateTask(editingId.value, { ...form })
  } else {
    await createTask({ ...form })
  }
  showModal.value = false
  fetchData()
}

async function handleDelete(row) {
  if (!confirm(`确认删除月报任务「${row.report_name}」？`)) return
  await deleteTask(row.report_task_id)
  fetchData()
}

// 统计
const statCards = computed(() => [
  { label: '本月生成次数', value: String(stats.value.total_count || 0), tip: '含正式生成与预览试跑' },
  { label: '成功生成', value: String(stats.value.completed_count || 0), tip: '状态为"已完成"的任务' },
  { label: '待处理', value: String(stats.value.pending_count || 0), tip: '待生成或生成中的任务' },
  { label: '失败', value: String(stats.value.failed_count || 0), tip: '需排查原因' },
])

// 图表
const moduleCoverageTrend = computed(() => {
  const items = tableData.list || []
  const completed = items.filter(t => t.task_status === '已完成').length
  const total = items.length || 1
  return [
    { label: '任务完成率', value: Math.round(completed / total * 100), display: `${Math.round(completed / total * 100)}%`, color: '#164791' },
    { label: '模板调用率', value: items.filter(t => t.template_version).length / total * 100 || 50, display: '-', color: '#1e7c58' },
    { label: '产出率', value: items.filter(t => t.output_file_path).length / total * 100 || 30, display: '-', color: '#c26420' },
    { label: '人工复核率', value: 60, display: '-', color: '#7c3aed' },
  ]
})

const generationBars = computed(() => {
  const total = stats.value.total_count || 1
  return [
    { label: '模板准备', value: Math.round(stats.value.completed_count / total * 100) || 50, display: '-', color: '#1e7c58' },
    { label: '数据抓取', value: 81, display: '-', color: '#164791' },
    { label: 'AI摘要填充', value: 74, display: '-', color: '#7c3aed' },
    { label: 'PPT导出', value: 85, display: '-', color: '#c26420' },
  ]
})

// 表格
const tableColumns = [
  { key: 'report_name', label: '报告名称' },
  { key: 'report_month', label: '月份' },
  { key: 'template_version', label: '模板版本' },
  { key: 'task_status', label: '生成状态' },
  { key: 'duration_desc', label: '耗时' },
  { key: 'updated_at', label: '更新时间' },
  { key: 'actions', label: '操作' },
]

const tableRows = computed(() =>
  (tableData.list || []).map((r, i) => ({
    ...r,
    _index: i + 1,
    // actions 列由 slot 渲染
  }))
)

// 数据加载
async function fetchData() {
  loading.value = true
  try {
    const params = { page: tablePage.value, page_size: tablePageSize.value }
    if (filterMonth.value) params.report_month = filterMonth.value
    if (filterTaskStatus.value) params.task_status = filterTaskStatus.value
    if (filterKeyword.value) params.keyword = filterKeyword.value

    const [listRes, statsRes] = await Promise.all([
      getTaskList(params),
      getTaskStats(),
    ])
    tableData.list = listRes.list || []
    tableData.total = listRes.total || 0
    stats.value = statsRes || { total_count: 0, completed_count: 0, pending_count: 0, failed_count: 0 }
  } catch (e) {
    console.error('月报任务加载失败:', e)
  } finally {
    loading.value = false
  }
}

// AI 联动
function getCurrentFilters() { return filters.value }
const { analysis, loading: aiLoading, hasAnalyzed, refreshAnalysis } = useAiAnalysis('monthlyReport', getCurrentFilters)

function handleFiltersUpdate(newItems) {
  newItems.forEach((item, index) => {
    if (filters.value[index]) {
      filters.value[index].value = item.value
    }
  })
}

function handleFilterAction(action) {
  if (action.label === '查询') { tablePage.value = 1; fetchData(); refreshAnalysis() }
  else if (action.label === '重置') { filterMonth.value = ''; filterTaskStatus.value = ''; filterKeyword.value = ''; tablePage.value = 1; fetchData(); refreshAnalysis() }
  else if (action.label === '生成月报') { openCreate() }
}

onMounted(() => { fetchData() })
</script>

<template>
  <div class="page-shell">
    <PageIntro
      eyebrow="Monthly Report Center"
      title="月报生成中心"
      description="月报生成中心负责调用统一模板和各模块 AI 分析结果，输出质量月报 PPT，并跟踪章节准备、生成状态和产出记录。"
      :tags="introTags"
      :metrics="introMetrics"
    />

    <FilterPanel :items="filters" :actions="actions" @action="handleFilterAction" @update:items="handleFiltersUpdate" />

    <StatCards :items="statCards" />

    <section class="content-grid release-grid">
      <ChartCard
        title="模块覆盖率"
        description="展示当前月报已成功接入的核心模块覆盖情况。"
        :trend="moduleCoverageTrend"
        :legend="[{ label: '月报章节覆盖率', color: '#164791' }]"
      />
      <ChartCard
        title="生成准备度分析"
        description="从模板准备、数据抓取、AI摘要填充和 PPT 导出稳定性四个维度评估。"
        :bars="generationBars"
      />
    </section>

    <section class="content-grid release-grid">
      <article class="panel-card monthly-workflow-card">
        <div class="panel-card__header">
          <h3>生成流程</h3>
          <p>按照"选模板 → 汇总数据 → 生成章节 → 导出 PPT"的步骤推进。</p>
        </div>
        <div class="template-block-list">
          <div class="template-block-item">
            <div class="template-block-item__head"><span class="template-block-item__title">选择月份与模板</span><span class="audit-chip chip-green">已完成</span></div>
            <div class="template-block-item__desc">按月份选择统计范围，并绑定当前正式模板版本。</div>
          </div>
          <div class="template-block-item">
            <div class="template-block-item__head"><span class="template-block-item__title">汇总模块数据与 AI 分析</span><span class="audit-chip chip-blue">进行中</span></div>
            <div class="template-block-item__desc">聚合首页、发版、审计、市场问题等模块数据。</div>
          </div>
          <div class="template-block-item">
            <div class="template-block-item__head"><span class="template-block-item__title">生成章节预览与人工校对</span><span class="audit-chip chip-orange">待处理</span></div>
            <div class="template-block-item__desc">对目录、正文页摘要和图表说明进行人工修订。</div>
          </div>
          <div class="template-block-item">
            <div class="template-block-item__head"><span class="template-block-item__title">导出 PPT 与记录归档</span><span class="audit-chip chip-orange">待处理</span></div>
            <div class="template-block-item__desc">完成导出后写入生成台账。</div>
          </div>
        </div>
      </article>

      <article class="panel-card monthly-chapter-card">
        <div class="panel-card__header">
          <h3>章节预览与校对重点</h3>
          <p>按月报章节查看当前生成状态。</p>
        </div>
        <div class="template-block-list">
          <div v-if="!tableData.list.length" style="padding:16px;color:#949fb1">暂无月报任务，请点击"生成月报"创建</div>
          <div v-for="task in tableData.list.slice(0, 4)" :key="task.report_task_id" class="template-block-item">
            <div class="template-block-item__head">
              <span class="template-block-item__title">{{ task.report_name }}</span>
              <span class="audit-chip" :class="task.task_status === '已完成' ? 'chip-green' : task.task_status === '生成中' ? 'chip-blue' : 'chip-orange'">{{ task.task_status }}</span>
            </div>
            <div class="template-block-item__desc">{{ task.report_month }} · 模板 {{ task.template_version }} · {{ task.duration_desc || '待生成' }}</div>
          </div>
        </div>
      </article>
    </section>

    <!-- 弹窗 -->
    <el-dialog
      v-model="showModal"
      :title="editingId ? '编辑月报任务' : '新建月报生成任务'"
      width="600px"
      :close-on-click-modal="false"
      @close="showModal = false"
    >
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="报告名称" prop="report_name">
          <el-input v-model="form.report_name" placeholder="如：2026年06月软件质量月报" />
        </el-form-item>
        <el-form-item label="报告月份" prop="report_month">
          <el-input v-model="form.report_month" type="month" />
        </el-form-item>
        <el-form-item label="模板版本">
          <el-input v-model="form.template_version" placeholder="如：V2.3.0" />
        </el-form-item>
        <el-form-item label="生成状态">
          <el-select v-model="form.task_status" placeholder="请选择生成状态">
            <el-option label="待生成" value="待生成" />
            <el-option label="生成中" value="生成中" />
            <el-option label="已完成" value="已完成" />
            <el-option label="失败" value="失败" />
          </el-select>
        </el-form-item>
        <el-form-item label="耗时">
          <el-input v-model="form.duration_desc" placeholder="如：2分05秒" />
        </el-form-item>
        <el-form-item label="输出路径">
          <el-input v-model="form.output_file_path" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="handleSave">保存</el-button>
        <el-button @click="showModal = false">取消</el-button>
      </template>
    </el-dialog>

    <TableCard title="月报生成记录" :columns="tableColumns" :rows="tableRows">
      <template #cell-actions="{ row }">
        <button class="link-btn" @click="openEdit(row)">编辑</button>
        <button class="link-btn danger" @click="handleDelete(row)">删除</button>
      </template>
    </TableCard>

    <AiAnalysisCard title="AI质量分析（月报生成）" :analysis="analysis" :loading="aiLoading" :hasAnalyzed="hasAnalyzed" @analyze="refreshAnalysis" />
  </div>
</template>
