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
  getTemplateList, getTemplateDetail, createTemplate, updateTemplate,
  publishTemplate, deleteTemplate, getTemplateStats,
} from '../../api/report'

const introTags = ['管理员专区', 'PPT模板', '页面编排规则', '发布管理']
const introMetrics = [
  { label: '基础模板', value: '公司通用质量月报模板' },
  { label: '当前焦点', value: '模板发布与版本管理' },
]

// 筛选
const filterStatus = ref('')
const filterKeyword = ref('')
const tablePage = ref(1)
const tablePageSize = ref(20)

const filters = ref([
  { key: 'status', type: 'select', label: '模板状态', value: '全部状态', defaultValue: '全部状态', options: [
    { label: '全部状态', value: '全部状态' },
    { label: '已发布', value: '已发布' },
    { label: '草稿', value: '草稿' },
  ]},
  { key: 'keyword', type: 'input', label: '关键字', value: '', defaultValue: '' },
])

const actions = [
  { label: '新建模板版本', type: 'primary' },
  { label: '查询', type: 'default' },
  { label: '重置', type: 'default' },
]

// 数据
const stats = ref({ total_count: 0, published_count: 0, draft_count: 0 })
const tableData = reactive({ list: [], total: 0 })
const loading = ref(false)

// 弹窗
const showModal = ref(false)
const editingId = ref(null)
const form = reactive({
  template_name: '公司通用质量月报模板',
  template_version: '',
  scope_desc: '',
  publish_status: '草稿',
  description: '',
  blocks: [],
})

// 表单引用
const formRef = ref(null)

// 表单校验规则
const formRules = reactive({
  template_name: [
    { required: true, message: '请输入模板名称', trigger: 'blur' }
  ],
  template_version: [
    { required: true, message: '请输入模板版本', trigger: 'blur' }
  ]
})

const blockFormRules = reactive({
  block_name: [
    { required: true, message: '请输入板块名称', trigger: 'blur' }
  ]
})

// 板块编辑
const blockForm = reactive({
  block_name: '', block_type: 'content', display_order: 1,
  field_mapping_desc: '', completion_rate: 80,
})

function addBlock() {
  if (!blockForm.block_name) return
  form.blocks.push({ ...blockForm })
  blockForm.block_name = ''; blockForm.block_type = 'content'
  blockForm.display_order = form.blocks.length + 1
  blockForm.field_mapping_desc = ''; blockForm.completion_rate = 80
}

function removeBlock(i) { form.blocks.splice(i, 1) }

async function openCreate() {
  editingId.value = null
  form.template_name = '公司通用质量月报模板'
  form.template_version = ''
  form.scope_desc = ''
  form.publish_status = '草稿'
  form.description = ''
  form.blocks = []
  showModal.value = true
}

async function openEdit(row) {
  editingId.value = row.template_id
  try {
    const detail = await getTemplateDetail(row.template_id)
    form.template_name = detail.template_name || ''
    form.template_version = detail.template_version || ''
    form.scope_desc = detail.scope_desc || ''
    form.publish_status = detail.publish_status || '草稿'
    form.description = detail.description || ''
    form.blocks = detail.blocks || []
  } catch { /* keep current */ }
  showModal.value = true
}

async function handleSave() {
  try {
    await formRef.value.validate()
  } catch {
    ElMessage.error('请填写必填项')
    return
  }
  const payload = {
    template_name: form.template_name,
    template_version: form.template_version,
    scope_desc: form.scope_desc,
    publish_status: form.publish_status,
    description: form.description,
    blocks: form.blocks,
  }
  if (editingId.value) {
    await updateTemplate(editingId.value, payload)
  } else {
    await createTemplate(payload)
  }
  showModal.value = false
  fetchData()
}

async function handlePublish(row) {
  if (!confirm(`确认发布模板「${row.template_name} ${row.template_version}」？`)) return
  await publishTemplate(row.template_id, { owner_name: 'admin' })
  fetchData()
}

async function handleDelete(row) {
  if (!confirm(`确认删除模板「${row.template_name} ${row.template_version}」？`)) return
  await deleteTemplate(row.template_id)
  fetchData()
}

// 统计
const statCards = computed(() => [
  { label: '模板总数', value: String(stats.value.total_count || 0), tip: '含草稿/已发布/已归档' },
  { label: '已发布模板', value: String(stats.value.published_count || 0), tip: '当前正式使用态模板' },
  { label: '草稿模板', value: String(stats.value.draft_count || 0), tip: '待完善后发布' },
  { label: '数据链路', value: '实时', tip: '接口直连后端模板管理' },
])

// 图表（基于板块统计）
const templateUsageTrend = computed(() => {
  const allBlocks = []
  tableData.list.forEach(t => {
    (t.blocks || []).forEach(b => { allBlocks.push(b) })
  })
  const map = {}
  allBlocks.forEach(b => { map[b.block_type] = (map[b.block_type] || 0) + 1 })
  return Object.entries(map).map(([k, v]) => ({
    label: k, value: v * 20, display: `${v}块`, color: '#164791',
  }))
})

const blockCompletionBars = computed(() => {
  const blocks = []
  tableData.list.forEach(t => { (t.blocks || []).forEach(b => blocks.push(b)) })
  const map = {}
  blocks.forEach(b => { const n = b.block_name || b.block_type; map[n] = Math.max(map[n] || 0, b.completion_rate || 0) })
  return Object.entries(map).slice(0, 6).map(([k, v]) => ({
    label: k, value: v, display: `${v}%`, color: '#1e7c58',
  }))
})

const versionConclusions = computed(() => {
  const items = tableData.list || []
  if (!items.length) return ['暂无模板数据，请点击查询加载。']
  return items.slice(0, 4).map(t => `${t.template_name} ${t.template_version} (${t.publish_status})：${t.description || '暂无说明'}`)
})

// 表格
const tableColumns = [
  { key: 'template_version', label: '模板版本' },
  { key: 'template_name', label: '模板名称' },
  { key: 'scope_desc', label: '适用板块' },
  { key: 'publish_status', label: '状态' },
  { key: 'updated_at', label: '更新时间' },
  { key: 'description', label: '说明' },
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
    if (filterStatus.value) params.publish_status = filterStatus.value
    if (filterKeyword.value) params.keyword = filterKeyword.value

    const [listRes, statsRes] = await Promise.all([
      getTemplateList(params),
      getTemplateStats(),
    ])
    tableData.list = listRes.list || []
    tableData.total = listRes.total || 0
    stats.value = statsRes || { total_count: 0, published_count: 0, draft_count: 0 }
  } catch (e) {
    console.error('模板数据加载失败:', e)
  } finally {
    loading.value = false
  }
}

// AI 联动
function getCurrentFilters() { return filters.value }
const { analysis, loading: aiLoading, hasAnalyzed, refreshAnalysis } = useAiAnalysis('templateManagement', getCurrentFilters)

function handleFiltersUpdate(newItems) {
  newItems.forEach((item, index) => {
    if (filters.value[index]) {
      filters.value[index].value = item.value
    }
  })
}

function handleFilterAction(action) {
  if (action.label === '查询') { tablePage.value = 1; fetchData(); refreshAnalysis() }
  else if (action.label === '重置') { filterStatus.value = ''; filterKeyword.value = ''; tablePage.value = 1; fetchData(); refreshAnalysis() }
  else if (action.label === '新建模板版本') { openCreate() }
}

onMounted(() => { fetchData() })
</script>

<template>
  <div class="page-shell">
    <PageIntro
      eyebrow="Template Management"
      title="模板管理"
      description="管理员可在此维护公司通用质量月报模板，围绕模板版本、页面编排规则、AI 设计板块和发布状态进行统一管理。"
      :tags="introTags"
      :metrics="introMetrics"
    />

    <FilterPanel :items="filters" :actions="actions" @action="handleFilterAction" @update:items="handleFiltersUpdate" />

    <StatCards :items="statCards" />

    <section class="content-grid release-grid">
      <ChartCard
        title="模板板块使用热度"
        description="按板块类型统计当前模板配置的调用热度。"
        :trend="templateUsageTrend"
        :legend="[{ label: '板块调用占比', color: '#164791' }]"
      />
      <article class="panel-card insight-card">
        <div class="panel-card__header">
          <h3>版本关注结论</h3>
          <p>结合模板调用热度与板块配置状态，快速识别当前最该优先处理的模板维护项。</p>
        </div>
        <ul class="insight-list">
          <li v-for="(item, i) in versionConclusions" :key="i">{{ item }}</li>
        </ul>
      </article>
    </section>

    <section class="content-grid release-grid">
      <ChartCard
        title="模板配置完成度"
        description="展示各板块的配置准备程度。"
        :bars="blockCompletionBars"
      />
      <article class="panel-card template-block-card">
        <div class="panel-card__header">
          <h3>页面编排规则与板块状态</h3>
          <p>以首页、目录、章节分隔页和正文页为核心，维护每类模板板块的责任人与当前状态。</p>
        </div>
        <div class="template-block-list">
          <div v-if="!tableData.list.length" style="padding:16px;color:#949fb1">暂无模板数据</div>
          <div v-for="tpl in tableData.list" :key="tpl.template_id" class="template-block-item">
            <div class="template-block-item__head">
              <span class="template-block-item__title">{{ tpl.template_name }} {{ tpl.template_version }}</span>
              <span class="audit-chip" :class="tpl.publish_status === '已发布' ? 'chip-green' : tpl.publish_status === '草稿' ? 'chip-orange' : 'chip-blue'">{{ tpl.publish_status }}</span>
            </div>
            <div class="template-block-item__meta">板块数：{{ (tpl.blocks || []).length }} · {{ tpl.scope_desc }}</div>
            <div class="template-block-item__desc">{{ tpl.description || '暂无说明' }}</div>
          </div>
        </div>
      </article>
    </section>

    <!-- 弹窗 -->
    <el-dialog
      v-model="showModal"
      :title="editingId ? '编辑模板版本' : '新建模板版本'"
      width="760px"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="formRules" label-width="100px" label-position="right">
        <el-form-item label="模板名称" prop="template_name">
          <el-input v-model="form.template_name" placeholder="请输入模板名称" />
        </el-form-item>
        <el-form-item label="模板版本" prop="template_version">
          <el-input v-model="form.template_version" placeholder="请输入模板版本" />
        </el-form-item>
        <el-form-item label="适用范围">
          <el-input v-model="form.scope_desc" placeholder="请输入适用范围" />
        </el-form-item>
        <el-form-item label="发布状态">
          <el-select v-model="form.publish_status" placeholder="请选择发布状态">
            <el-option label="草稿" value="草稿" />
            <el-option label="已发布" value="已发布" />
            <el-option label="已归档" value="已归档" />
          </el-select>
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="请输入说明" />
        </el-form-item>
      </el-form>

      <!-- 板块编辑 -->
      <div style="margin-top:16px;padding:12px;background:#f7f8fa;border-radius:8px">
        <h4 style="margin:0 0 8px">AI 设计板块</h4>
        <div v-for="(b, i) in form.blocks" :key="i" style="display:flex;align-items:center;gap:8px;padding:4px 0;border-bottom:1px solid #e1e5ec">
          <span style="flex:1;font-size:13px">{{ b.block_name }} ({{ b.block_type }}) - {{ b.completion_rate }}%</span>
          <el-button type="danger" text @click="removeBlock(i)">删除</el-button>
        </div>
        <div v-if="!form.blocks.length" style="color:#949fb1;font-size:13px;padding:4px 0">暂无板块，请添加</div>
        <el-form :model="blockForm" :rules="blockFormRules" inline style="margin-top:8px">
          <el-form-item prop="block_name">
            <el-input v-model="blockForm.block_name" placeholder="板块名称" style="flex:1;min-width:100px" />
          </el-form-item>
          <el-form-item>
            <el-select v-model="blockForm.block_type" style="width:100px">
              <el-option label="cover" value="cover" />
              <el-option label="toc" value="toc" />
              <el-option label="divider" value="divider" />
              <el-option label="content" value="content" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-input v-model.number="blockForm.display_order" type="number" placeholder="排序" style="width:60px" />
          </el-form-item>
          <el-form-item>
            <el-input v-model.number="blockForm.completion_rate" type="number" placeholder="完成度%" style="width:80px" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="addBlock">+ 添加板块</el-button>
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <el-button type="primary" @click="handleSave">保存模板</el-button>
        <el-button @click="showModal = false">取消</el-button>
      </template>
    </el-dialog>

    <TableCard title="模板版本台账" :columns="tableColumns" :rows="tableRows">
      <template #cell-actions="{ row }">
        <button class="link-btn" @click="openEdit(row)">编辑</button>
        <button class="link-btn" @click="handlePublish(row)">发布</button>
        <button class="link-btn danger" @click="handleDelete(row)">删除</button>
      </template>
    </TableCard>

    <AiAnalysisCard title="AI质量分析（模板管理）" :analysis="analysis" :loading="aiLoading" :hasAnalyzed="hasAnalyzed" @analyze="refreshAnalysis" />
  </div>
</template>
