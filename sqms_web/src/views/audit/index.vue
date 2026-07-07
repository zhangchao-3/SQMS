<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import FilterPanel from '../../components/common/FilterPanel.vue'
import StatCards from '../../components/common/StatCards.vue'
import ChartCard from '../../components/common/ChartCard.vue'
import AiAnalysisCard from '../../components/common/AiAnalysisCard.vue'
import { useAiAnalysis } from '../../composables/useAiAnalysis'
import {
  getAuditList, getAuditDetail, createAudit, updateAudit, deleteAudit,
  getAuditAttachments, uploadAuditAttachment, deleteAuditAttachment,
  getAuditStats, exportAuditIssues, importAuditIssues,
} from '../../api/audit'

// 筛选
const tablePage = ref(1)
const tablePageSize = ref(10)

const filters = ref([
  { key: 'project_name', type: 'select', label: '项目', value: '全部项目', defaultValue: '全部项目', options: [
    { label: '全部项目', value: '全部项目' },
    { label: 'PointSky', value: 'PointSky' },
    { label: 'PointNet', value: 'PointNet' },
    { label: 'CGBAS', value: 'CGBAS' },
    { label: '运营平台', value: '运营平台' },
  ]},
  { key: 'issue_status', type: 'select', label: '问题状态', value: '全部状态', defaultValue: '全部状态', options: [
    { label: '全部状态', value: '全部状态' },
    { label: '待整改', value: '待整改' },
    { label: '整改中', value: '整改中' },
    { label: '已关闭', value: '已关闭' },
    { label: '超期未闭环', value: '超期未闭环' },
  ]},
  { key: 'stage_name', type: 'select', label: '活动阶段', value: '全部阶段', defaultValue: '全部阶段', options: [
    { label: '全部阶段', value: '全部阶段' },
    { label: '需求评审', value: '需求评审' },
    { label: '版本发布', value: '版本发布' },
    { label: '测试验收', value: '测试验收' },
    { label: '代码审查', value: '代码审查' },
  ]},
  { key: 'keyword', type: 'input', label: '关键字', value: '', defaultValue: '' },
])

const actions = [
  { label: '查询', type: 'default' },
  { label: '重置', type: 'default' },
  { label: '新增', type: 'primary' },
  { label: '导入', type: 'primary' },
  { label: '导出', type: 'default' },
]

// 数据
const stats = ref({ total_count: 0, by_stage: [], by_type: [], by_status: [] })
const tableData = reactive({ list: [], total: 0 })
const loading = ref(false)

// 弹窗
const showModal = ref(false)
const editingId = ref(null)
const formRef = ref(null)
const form = reactive({
  created_at: '', project_name: '', version_or_sprint: '', stage_name: '',
  issue_desc: '', image_label: '', issue_type: '',
  owner_name: '', expected_fix_date: '', issue_status: '', actual_fix_date: '', remark: '',
})

const rules = reactive({})

function openCreate() {
  editingId.value = null
  Object.keys(form).forEach(k => form[k] = '')
  form.issue_status = '待整改'
  form.expected_fix_date = new Date().toISOString().slice(0, 10)
  showModal.value = true
}

async function openEdit(row) {
  editingId.value = row.audit_issue_id
  try {
    const res = await getAuditDetail(row.audit_issue_id)
    const detail = res.data || res
    Object.keys(form).forEach(k => { if (detail[k] !== undefined) form[k] = detail[k] || '' })
  } catch (e) {
    ElMessage.error('加载审计问题详情失败')
    console.error(e)
  }
  showModal.value = true
}

async function handleSave() {
  if (formRef.value) {
    try {
      await formRef.value.validate()
    } catch {
      ElMessage.warning('请填写所有必填字段')
      return
    }
  }
  try {
    if (editingId.value) {
      await updateAudit(editingId.value, { ...form })
    } else {
      await createAudit({ ...form })
    }
    ElMessage.success(editingId.value ? '更新成功' : '创建成功')
    showModal.value = false
    fetchData()
  } catch (e) {
    const msg = e.response?.data?.message || e.response?.data?.detail || e.message || '保存失败'
    ElMessage.error(msg)
    console.error(e)
  }
}

async function handleDelete(row) {
  if (!confirm(`确认删除审计问题「${row.issue_desc?.slice(0, 20)}...」？`)) return
  try {
    await deleteAudit(row.audit_issue_id)
    ElMessage.success('删除成功')
    fetchData()
  } catch (e) {
    ElMessage.error('删除失败')
    console.error(e)
  }
}

// 附件
const attachmentList = ref([])
const attachmentIssueId = ref(null)

async function loadAttachments(issueId) {
  attachmentIssueId.value = issueId
  try { attachmentList.value = await getAuditAttachments(issueId) || [] } catch { attachmentList.value = [] }
}

async function handleUpload(issueId, event) {
  const file = event.target.files[0]
  if (!file) return
  const fd = new FormData(); fd.append('file', file)
  await uploadAuditAttachment(issueId, fd)
  loadAttachments(issueId)
}

async function handleDeleteAttachment(issueId, attId) {
  await deleteAuditAttachment(issueId, attId)
  loadAttachments(issueId)
}

// 统计卡
const statCards = computed(() => {
  const total = stats.value.total_count || 0
  const closed = (stats.value.by_status || []).filter(s => s.name === '已关闭').reduce((a, s) => a + (s.count || 0), 0)
  const overdue = (stats.value.by_status || []).filter(s => s.name === '超期未闭环').reduce((a, s) => a + (s.count || 0), 0)
  const execIssue = (stats.value.by_type || []).filter(t => t.name === '执行不充分').reduce((a, t) => a + (t.count || 0), 0)
  return [
    { label: '本月审计问题', value: String(total), tip: '含审计输出结果与补录记录' },
    { label: '已闭环', value: String(closed), tip: `闭环率 ${total ? Math.round(closed / total * 100) : 0}%` },
    { label: '超期未闭环', value: String(overdue), tip: '需在本周例会重点督办' },
    { label: '执行不充分', value: String(execIssue), tip: '当前最常见问题类型' },
  ]
})

// 图表
const stageTrend = computed(() =>
  (stats.value.by_stage || [])
    .map(s => ({
      label: s.name || '未知',
      value: s.count || 0,
      display: `${s.count || 0}条`,
      color: '#164791',
    }))
    .sort((a, b) => b.value - a.value)
)

const typeBars = computed(() =>
  (stats.value.by_type || [])
    .map(t => ({
      label: t.name || '未知',
      value: t.count || 0,
      display: `${t.count || 0}条`,
      color: '#c26420',
    }))
    .sort((a, b) => b.value - a.value)
)

const stageConclusions = computed(() => {
  const items = stats.value.by_stage || []
  if (!items.length) return ['暂无数据，请点击查询加载。']
  return items.map(s => `${s.name || '未知'} 阶段审计问题 ${s.count || 0} 条，建议按阶段优先级制定整改计划。`)
})

const overdueItems = computed(() =>
  (tableData.list || []).filter(r => r.issue_status === '超期未闭环' || r.issue_status === '整改中').slice(0, 5)
)

// 表格
const tableColumns = [
  { key: '_index', label: '序号' },
  { key: 'project_name', label: '项目' },
  { key: 'version_or_sprint', label: '版本/Sprint' },
  { key: 'stage_name', label: '活动阶段' },
  { key: 'issue_type', label: '问题类型' },
  { key: 'owner_name', label: '责任人' },
  { key: 'expected_fix_date', label: '期望整改日期' },
  { key: 'issue_desc', label: '问题描述' },
  { key: 'issue_status', label: '状态' },
  { key: 'remark', label: '备注' },
]

const tableRows = computed(() =>
  (tableData.list || []).map((r, i) => ({ ...r, _index: (tablePage.value - 1) * tablePageSize.value + i + 1 }))
)

// 数据加载
async function fetchData() {
  loading.value = true
  try {
    const params = { page: tablePage.value, page_size: tablePageSize.value }
    const project = filters.value[0]?.value
    const status = filters.value[1]?.value
    const stage = filters.value[2]?.value
    const keyword = filters.value[3]?.value

    if (project && project !== '全部项目') params.project_name = project
    if (status && status !== '全部状态') params.issue_status = status
    if (stage && stage !== '全部阶段') params.stage_name = stage
    if (keyword) params.keyword = keyword

    const [listRes, statsRes] = await Promise.all([
      getAuditList(params),
      getAuditStats({
        project_name: params.project_name,
        issue_status: params.issue_status,
        stage_name: params.stage_name,
      }),
    ])
    tableData.list = listRes.list || []
    tableData.total = listRes.total || 0
    stats.value = statsRes || { total_count: 0, by_stage: [], by_type: [], by_status: [] }
  } catch (e) {
    console.error('审计数据加载失败:', e)
  } finally {
    loading.value = false
  }
}

// AI 联动
function getCurrentFilters() { return filters.value }
const { analysis, loading: aiLoading, hasAnalyzed, refreshAnalysis } = useAiAnalysis('audit', getCurrentFilters)

function handleFiltersUpdate(newItems) {
  newItems.forEach((item, index) => {
    if (filters.value[index]) {
      filters.value[index].value = item.value
    }
  })
}

function handleFilterAction(action) {
  if (action.label === '查询') { tablePage.value = 1; fetchData(); refreshAnalysis() }
  else if (action.label === '重置') {
    filters.value.forEach(f => { f.value = f.defaultValue !== undefined ? f.defaultValue : '' })
    tablePage.value = 1; fetchData(); refreshAnalysis()
  } else if (action.label === '新增') { openCreate() }
  else if (action.label === '导入') { showImportModal.value = true }
  else if (action.label === '导出') { handleExport() }
}

const showImportModal = ref(false)
const importFile = ref(null)
const importing = ref(false)
const importInputRef = ref(null)

function onImportDrop(e) {
  const file = e.dataTransfer.files[0]
  if (file && (file.name.endsWith('.xlsx') || file.name.endsWith('.xls'))) {
    importFile.value = file
  }
}

function handleExport() {
  const params = {}
  if (filterProject.value) params.project_name = filterProject.value
  if (filterStatus.value) params.issue_status = filterStatus.value
  if (filterStage.value) params.stage_name = filterStage.value
  if (filterKeyword.value) params.keyword = filterKeyword.value
  exportAuditIssues(params).then(res => {
    const blob = new Blob([res], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = '审计问题记录.xlsx'
    a.click()
    URL.revokeObjectURL(url)
  }).catch(() => ElMessage.error('导出失败'))
}

function handleImportFile(e) {
  importFile.value = e.target.files[0]
}

async function handleImportConfirm() {
  if (!importFile.value) { ElMessage.warning('请选择文件'); return }
  importing.value = true
  try {
    const fd = new FormData()
    fd.append('file', importFile.value)
    const res = await importAuditIssues(fd)
    ElMessage.success(`导入完成：新增 ${res.created} 条，跳过 ${res.skipped} 条`)
    if (res.errors && res.errors.length) {
      ElMessage.warning(res.errors.slice(0, 3).join('; '))
    }
    showImportModal.value = false
    importFile.value = null
    fetchData(); refreshAnalysis()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '导入失败')
  } finally { importing.value = false }
}

onMounted(() => { fetchData() })
</script>

<template>
  <div class="page-shell">
    <FilterPanel :items="filters" :actions="actions" @action="handleFilterAction" @update:items="handleFiltersUpdate" />

    <StatCards :items="statCards" />

    <section class="content-grid defect-grid">
      <ChartCard
        title="审计问题阶段分布"
        description="按整体开发活动阶段汇总审计问题数量，识别问题最容易暴露的过程环节。"
        :trend="stageTrend"
        :legend="[{ label: '各阶段审计问题', color: '#164791' }]"
      />
      <ChartCard
        title="问题类型分布"
        description="按执行不充分、流程缺失、文档不规范等类型分类，识别最主要的整改方向。"
        :bars="typeBars"
      />
    </section>

    <!-- 录入弹窗 -->
    <el-dialog
      v-model="showModal"
      :title="editingId ? '编辑审计问题' : '新增审计问题'"
      width="720px"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="120px" label-position="right">
        <el-form-item label="创建时间">
          <el-date-picker v-model="form.created_at" type="datetime" placeholder="选择时间" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="项目">
          <el-input v-model="form.project_name" placeholder="PointSky / PointNet / CGBAS / 运营平台" />
        </el-form-item>
        <el-form-item label="发布版本">
          <el-input v-model="form.version_or_sprint" placeholder="版本号或Sprint" />
        </el-form-item>
        <el-form-item label="整体开发活动阶段">
          <el-input v-model="form.stage_name" placeholder="需求开发 / 软件发版 / 测试用例执行 / 代码评审" />
        </el-form-item>
        <el-form-item label="审计问题描述及进展">
          <el-input v-model="form.issue_desc" type="textarea" :rows="3" placeholder="问题描述" />
        </el-form-item>
        <el-form-item label="截图">
          <el-input v-model="form.image_label" placeholder="截图链接或备注" />
        </el-form-item>
        <el-form-item label="问题类型">
          <el-input v-model="form.issue_type" placeholder="执行不充分 / 流程缺失 / 文档不规范 / 其他" />
        </el-form-item>
        <el-form-item label="责任人">
          <el-input v-model="form.owner_name" />
        </el-form-item>
        <el-form-item label="期望整改日期">
          <el-date-picker v-model="form.expected_fix_date" type="date" placeholder="选择日期" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="问题状态">
          <el-select v-model="form.issue_status" placeholder="请选择" style="width: 100%">
            <el-option label="待整改" value="待整改" />
            <el-option label="整改中" value="整改中" />
            <el-option label="已关闭" value="已关闭" />
          </el-select>
        </el-form-item>
        <el-form-item label="实际整改日期">
          <el-date-picker v-model="form.actual_fix_date" type="date" placeholder="选择日期" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="handleSave">保存</el-button>
        <el-button @click="showModal = false">取消</el-button>
      </template>
    </el-dialog>

    <AiAnalysisCard title="AI质量分析（研发过程质量审计）" :analysis="analysis" :loading="aiLoading" :hasAnalyzed="hasAnalyzed" @analyze="refreshAnalysis" />

    <!-- 明细表 -->
    <article class="panel-card table-card audit-record-card">
      <div class="panel-card__header">
        <h3>审计问题记录列表</h3>
        <p>展示审计输出结果与补录记录，覆盖项目、阶段、问题类型、责任人、整改日期与状态。</p>
      </div>
      <div class="audit-table-wrap">
        <table class="audit-table">
          <thead>
            <tr>
              <th>序号</th><th>项目</th><th>版本/Sprint</th><th>活动阶段</th>
              <th>问题类型</th><th>责任人</th><th>期望整改日期</th>
              <th>问题描述</th><th>状态</th><th>备注</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!tableRows.length"><td colspan="11" style="text-align:center;color:#949fb1;padding:24px">暂无数据</td></tr>
            <tr v-for="row in tableRows" :key="row.audit_issue_id">
              <td>{{ row._index }}</td>
              <td :title="row.project_name"><span class="audit-project-chip">{{ row.project_name }}</span></td>
              <td :title="row.version_or_sprint">{{ row.version_or_sprint }}</td>
              <td :title="row.stage_name">{{ row.stage_name }}</td>
              <td :title="row.issue_type"><span class="audit-chip" :class="row.issue_type === '执行不充分' ? 'chip-orange' : row.issue_type === '流程缺失' ? 'chip-blue' : 'chip-purple'">{{ row.issue_type }}</span></td>
              <td :title="row.owner_name">{{ row.owner_name }}</td>
              <td :title="row.expected_fix_date">{{ row.expected_fix_date }}</td>
              <td :title="row.issue_desc"><div class="audit-desc">{{ row.issue_desc }}</div></td>
              <td :title="row.issue_status"><span class="audit-chip" :class="row.issue_status === '已关闭' ? 'chip-green' : row.issue_status === '整改中' ? 'chip-orange' : 'chip-red'">{{ row.issue_status }}</span></td>
              <td :title="row.remark">{{ row.remark }}</td>
              <td>
                <button class="link-btn" @click="openEdit(row)">编辑</button>
                <button class="link-btn danger" @click="handleDelete(row)">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="audit-table-pagination">
        <el-pagination
          v-model:current-page="tablePage"
          v-model:page-size="tablePageSize"
          :page-sizes="[10, 30, 50]"
          :total="tableData.total"
          layout="total, sizes, prev, pager, next, jumper"
          background
          @size-change="fetchData"
          @current-change="fetchData"
        />
      </div>
    </article>

    <el-dialog v-model="showImportModal" title="导入审计问题" width="480px" :close-on-click-modal="false" destroy-on-close>
      <div style="margin-bottom: 12px; color: #626b7c; font-size: 13px;">
        上传 Excel 文件，字段顺序：创建时间、项目、发布版本、整体开发活动阶段、审计问题描述及进展、截图、问题类型、责任人、期望整改日期、问题状态、实际整改日期、备注。所有字段均可为空。
      </div>
      <div
        class="import-drop-zone"
        :class="{ 'has-file': importFile }"
        @dragover.prevent
        @drop.prevent="onImportDrop"
        @click="$refs.importInputRef.click()"
      >
        <input ref="importInputRef" type="file" accept=".xlsx,.xls" style="display:none" @change="handleImportFile" />
        <template v-if="importFile">
<div style="font-size: 14px; color: #2d3748;">{{ importFile.name }}</div>
            <div style="font-size: 12px; color: #949fb1; margin-top: 4px;">点击更换文件</div>
        </template>
        <template v-else>
          <div style="font-size: 28px; color: #cbd5e1; margin-bottom: 8px;">+</div>
<div style="font-size: 14px; color: #626b7c;">将文件拖到此处，或点击选择</div>
            <div style="font-size: 12px; color: #949fb1; margin-top: 4px;">支持 .xlsx / .xls 格式</div>
        </template>
      </div>
      <template #footer>
        <el-button type="primary" :loading="importing" @click="handleImportConfirm">确认导入</el-button>
        <el-button @click="showImportModal = false; importFile = null">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.audit-table-pagination {
  display: flex;
  justify-content: flex-end;
  padding: 16px 0 4px;
}
</style>
