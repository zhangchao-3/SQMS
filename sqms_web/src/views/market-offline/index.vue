<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import FilterPanel from '../../components/common/FilterPanel.vue'
import StatCards from '../../components/common/StatCards.vue'
import ChartCard from '../../components/common/ChartCard.vue'
import TableCard from '../../components/common/TableCard.vue'
import AiAnalysisCard from '../../components/common/AiAnalysisCard.vue'
import { useAiAnalysis } from '../../composables/useAiAnalysis'
import {
  getOfflineList, getOfflineDetail, createOffline, updateOffline, deleteOffline,
  getOfflineAttachments, uploadOfflineAttachment, deleteOfflineAttachment,
  getOfflineStats, exportOfflineIssues, importOfflineIssues,
} from '../../api/market'

// 筛选状态
const tablePage = ref(1)
const tablePageSize = ref(10)

const filters = ref([
  { key: 'feedback_date', type: 'date-compare', label: '日期', value: { op: 'gt', date: '2025-12-31', range: [] }, defaultValue: { op: 'gt', date: '2025-12-31', range: [] }, operatorOptions: [
    { label: '＞', value: 'gt' },
    { label: '＜', value: 'lt' },
    { label: '介于', value: 'between' },
  ], startPlaceholder: '开始日期', endPlaceholder: '结束日期', placeholder: '选择日期', dateFormat: 'YYYY-MM-DD', valueFormat: 'YYYY-MM-DD', width: '220px', singleWidth: '180px' },
  { key: 'product_name', type: 'select', label: '产品', value: '全部产品', defaultValue: '全部产品', options: [
    { label: '全部产品', value: '全部产品' },
    { label: '农业', value: '农业' },
    { label: '测绘', value: '测绘' },
    { label: '三维', value: '三维' },
  ]},
  { key: 'project_name', type: 'select', label: '所属项目', value: '全部项目', defaultValue: '全部项目', options: [
    { label: '全部项目', value: '全部项目' },
    { label: 'PointNet', value: 'PointNet' },
    { label: 'PointSky', value: 'PointSky' },
    { label: '运营平台', value: '运营平台' },
  ]},
  { key: 'domain_name', type: 'select', label: '问题领域', value: '全部领域', defaultValue: '全部领域', options: computed(() => [
    { label: '全部领域', value: '全部领域' },
    ...(stats.value.by_domain || []).map(d => ({ label: d.name || '未分类', value: d.name || '未分类' })),
  ])},
  { key: 'progress_status', type: 'select', label: '状态', value: '全部进展', defaultValue: '全部进展', options: computed(() => [
    { label: '全部进展', value: '全部进展' },
    ...(stats.value.by_progress || []).map(p => ({ label: p.name || '未知', value: p.name || '未知' })),
  ])},
])

function getFilterValue(key) {
  const item = filters.value.find(f => f.key === key)
  if (!item || item.value === item.defaultValue || item.value === '') return undefined
  return item.value
}

const actions = [
  { label: '查询', type: 'primary' },
  { label: '新增录入', type: 'primary' },
  { label: '导入', type: 'primary' },
  { label: '导出', type: 'default' },
]

// 数据状态
const stats = ref({ total_count: 0, by_product: [], by_domain: [], by_progress: [] })
const tableData = reactive({ list: [], total: 0 })
const loading = ref(false)

// 弹窗表单
const showModal = ref(false)
const editingId = ref(null)
const form = reactive({
  device_sn: '', controller_sn: '', feedback_date: '', reporter_name: '',
  region_name: '', product_name: '', project_name: '', domain_name: '',
  issue_desc: '', root_cause: '', progress_status: '排查中', progress_detail: '', remark: '',
  images: [],
})

function openCreate() {
  editingId.value = null
  Object.keys(form).forEach(k => {
    if (k === 'images') form[k] = []
    else form[k] = ''
  })
  form.progress_status = '排查中'
  form.feedback_date = new Date().toISOString().slice(0, 10)
  showModal.value = true
}

async function openEdit(row) {
  try {
    editingId.value = row.offline_issue_id
    const detail = await getOfflineDetail(row.offline_issue_id)
    Object.keys(form).forEach(k => {
      if (k === 'images') { form[k] = [] }
      else if (detail[k] !== undefined) { form[k] = detail[k] || '' }
    })
    showModal.value = true
  } catch (e) {
    ElMessage.error('获取问题详情失败')
    console.error(e)
  }
}

const formRef = ref(null)

const rules = reactive({})

// 导入弹窗
const showImport = ref(false)
const importFile = ref(null)
const fileInput = ref(null)
const uploading = ref(false)

function removeFile() {
  importFile.value = null
}

async function handleExport() {
  try {
    const params = {}
    const product = getFilterValue('product_name')
    const project = getFilterValue('project_name')
    const domain = getFilterValue('domain_name')
    const status = getFilterValue('progress_status')
    if (product) params.product_name = product
    if (project) params.project_name = project
    if (domain) params.domain_name = domain
    if (status) params.progress_status = status

    const blob = await exportOfflineIssues(params)
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `offline_issues_${new Date().toISOString().slice(0, 10)}.xlsx`
    document.body.appendChild(a)
    a.click()
    a.remove()
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (e) {
    ElMessage.error('导出失败')
    console.error(e)
  }
}

async function handleImportConfirm() {
  if (!importFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }
  uploading.value = true
  const fd = new FormData()
  fd.append('file', importFile.value)
  try {
    const res = await importOfflineIssues(fd)
    ElMessage.success(`导入完成：新增 ${res.created} 条，替换 ${res.updated || 0} 条，跳过 ${res.skipped} 行`)
    if (res.errors && res.errors.length > 0) {
      ElMessage.warning(`有 ${res.errors.length} 个问题：\n` + res.errors.join('\n'))
    }
    showImport.value = false
    importFile.value = null
    fetchData()
  } catch (e) {
    const msg = e.response?.data?.message || e.response?.data?.detail || e.message || '导入失败'
    ElMessage.error(msg)
    console.error(e)
    fileInput.value?.clearFiles()
    importFile.value = null
  } finally {
    uploading.value = false
  }
}

async function handleSave() {
  const payload = { ...form }
  delete payload.images
  try {
    if (editingId.value) {
      await updateOffline(editingId.value, payload)
      ElMessage.success('更新成功')
    } else {
      await createOffline(payload)
      ElMessage.success('新增成功')
    }
    showModal.value = false
    fetchData()
  } catch (e) {
    const msg = e.response?.data?.detail || e.message || (editingId.value ? '更新失败' : '新增失败')
    ElMessage.error(msg)
    console.error(e)
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(`确认删除问题「${row.issue_desc?.slice(0, 20)}...」？`, '确认删除', {
      confirmButtonText: '确认', cancelButtonText: '取消', type: 'warning',
    })
    await deleteOffline(row.offline_issue_id)
    ElMessage.success('删除成功')
    fetchData()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
      console.error(e)
    }
  }
}

// 附件
const attachmentList = ref([])
const attachmentIssueId = ref(null)

async function loadAttachments(issueId) {
  attachmentIssueId.value = issueId
  try {
    const res = await getOfflineAttachments(issueId)
    attachmentList.value = res || []
  } catch {
    attachmentList.value = []
    ElMessage.error('加载附件列表失败')
  }
}

async function handleUpload(issueId, event) {
  const file = event.target.files[0]
  if (!file) return
  if (file.size > 10 * 1024 * 1024) {
    ElMessage.warning('文件大小不能超过 10MB')
    event.target.value = ''
    return
  }
  const fd = new FormData()
  fd.append('file', file)
  try {
    await uploadOfflineAttachment(issueId, fd)
    ElMessage.success('上传成功')
    loadAttachments(issueId)
  } catch (e) {
    ElMessage.error('上传失败')
    console.error(e)
  }
}

async function handleDeleteAttachment(issueId, attId) {
  try {
    await deleteOfflineAttachment(issueId, attId)
    ElMessage.success('附件已删除')
    loadAttachments(issueId)
  } catch (e) {
    ElMessage.error('删除附件失败')
    console.error(e)
  }
}

// 统计数据
const statCards = computed(() => {
  const total = stats.value.total_count || 0
  const closed = (stats.value.by_progress || []).filter(p => p.name === '已关闭').reduce((s, p) => s + (p.count || 0), 0)
  const investigating = (stats.value.by_progress || []).filter(p => p.name === '排查中').reduce((s, p) => s + (p.count || 0), 0)
  return [
    { label: '本月线下反馈总量', value: String(total), tip: '来自市场手工录入' },
    { label: '排查中问题', value: String(investigating), tip: '需跟进排查进展' },
    { label: '已关闭', value: String(closed), tip: `关闭率 ${total ? (closed / total * 100).toFixed(2) : '0.00'}%` },
    { label: '附件统计', value: '-', tip: '选择问题后查看附件' },
  ]
})

const productTrend = computed(() =>
  (stats.value.by_product || []).map(p => ({
    label: p.name || '未知',
    value: p.count || 0,
  }))
)

const domainBars = computed(() =>
  (stats.value.by_domain || [])
    .map(d => ({ label: d.name || '未分类', value: d.count || 0 }))
    .sort((a, b) => b.value - a.value)
)


// 表格
const tableColumns = [
  { key: '_index', label: '序号', width: 60 },
  { key: 'device_sn', label: '设备SN', width: 120 },
  { key: 'controller_sn', label: '控制器SN', width: 120 },
  { key: 'feedback_date', label: '日期', width: 100 },
  { key: 'reporter_name', label: '反馈人', width: 80 },
  { key: 'region_name', label: '区域', width: 80 },
  { key: 'product_name', label: '产品', width: 80 },
  { key: 'project_name', label: '所属项目', width: 120 },
  { key: 'domain_name', label: '问题领域', width: 100 },
  { key: 'issue_desc', label: '问题描述', minWidth: 250 },
  { key: 'root_cause', label: '问题根因', minWidth: 200 },
  { key: 'progress_status', label: '状态', width: 80 },
  { key: 'actions', label: '操作', width: 120, fixed: 'right' },
]

const tableRows = computed(() =>
  (tableData.list || []).map((r, i) => ({
    ...r,
    _index: (tablePage.value - 1) * tablePageSize.value + i + 1,
    // actions 列由 slot 渲染，此处不需要填充 HTML 字符串
  }))
)

// 数据加载
async function fetchData() {
  loading.value = true
  try {
    const p = getFilterValue('product_name')
    const proj = getFilterValue('project_name')
    const d = getFilterValue('domain_name')
    const s = getFilterValue('progress_status')
    const fd = getFilterValue('feedback_date')

    const params = { page: tablePage.value, page_size: tablePageSize.value }
    if (p) params.product_name = p
    if (proj) params.project_name = proj
    if (d) params.domain_name = d
    if (s) params.progress_status = s
    // 日期筛选：传递操作符(gt/lt/between)让后端选择正确的比较符
    const dateOp = fd?.op ? String(fd.op) : undefined
    if (fd?.op === 'gt' && fd.date) { params.feedback_date_start = fd.date; params.date_op = 'gt' }
    else if (fd?.op === 'lt' && fd.date) { params.feedback_date_end = fd.date; params.date_op = 'lt' }
    else if (fd?.op === 'between' && fd.range?.length === 2) {
      params.feedback_date_start = fd.range[0]
      params.feedback_date_end = fd.range[1]
      params.date_op = 'between'
    }

    const [listRes, statsRes] = await Promise.all([
      getOfflineList(params),
      getOfflineStats({ product_name: p, project_name: proj, domain_name: d, progress_status: s, feedback_date_start: params.feedback_date_start, feedback_date_end: params.feedback_date_end, date_op: dateOp }),
    ])
    tableData.list = listRes.list || []
    tableData.total = listRes.total || 0
    stats.value = statsRes || { total_count: 0, by_product: [], by_domain: [], by_progress: [] }
  } catch (e) {
    const detail = e.response?.data?.message || e.response?.data?.detail || e.message
    ElMessage.error('数据加载失败：' + detail)
    console.error('市场线下数据加载失败:', e.response?.data || e)
  } finally {
    loading.value = false
  }
}

// AI 联动
function getCurrentFilters() {
  return filters.value
}
const { analysis, loading: aiLoading, hasAnalyzed, refreshAnalysis } = useAiAnalysis('marketOffline', getCurrentFilters)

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
  } else if (action.label === '新增录入') {
    openCreate()
  } else if (action.label === '导入') {
    showImport.value = true
  } else if (action.label === '导出') {
    handleExport()
  }
}

onMounted(() => {
  fetchData()
})
</script>

<template>
  <div class="page-shell">
    <FilterPanel :items="filters" :actions="actions" :show-labels="true" @action="handleFilterAction" @update:items="handleFiltersUpdate" />

    <StatCards :items="statCards" />

    <section class="content-grid defect-grid" style="grid-template-columns: 1fr 2fr;">
      <ChartCard
        title="产品问题量分布"
        description="按终端产品口径汇总线下反馈量"
        :trend="productTrend"
        :legend="[{ label: '产品反馈量', color: '#164791' }]"
      />
      <ChartCard
        title="问题领域分布"
        description="按问题领域分类，识别线下反馈的主要根因来源"
        :bars="domainBars"
      />
    </section>

    <!-- 录入弹窗 -->
    <el-dialog
      v-model="showModal"
      :title="editingId ? '编辑线下反馈问题' : '新增线下反馈问题'"
      width="720px"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px" label-position="right">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="设备 SN" prop="device_sn">
              <el-input v-model="form.device_sn" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="控制器 SN">
              <el-input v-model="form.controller_sn" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="日期" prop="feedback_date">
              <el-input v-model="form.feedback_date" type="date" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="反馈人" prop="reporter_name">
              <el-input v-model="form.reporter_name" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="区域">
              <el-input v-model="form.region_name" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="产品" prop="product_name">
              <el-select v-model="form.product_name" placeholder="请选择产品">
                <el-option label="农业" value="农业" />
                <el-option label="测绘" value="测绘" />
                <el-option label="三维" value="三维" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="所属项目">
              <el-select v-model="form.project_name" placeholder="请选择项目">
                <el-option label="PointNet" value="PointNet" />
                <el-option label="PointSky" value="PointSky" />
                <el-option label="运营平台" value="运营平台" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="问题描述" prop="issue_desc">
          <el-input v-model="form.issue_desc" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="问题根因">
          <el-input v-model="form.root_cause" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="问题领域" prop="domain_name">
          <el-select v-model="form.domain_name" placeholder="请选择问题领域" style="width: 100%">
            <el-option label="测站问题" value="测站问题" />
            <el-option label="固件问题" value="固件问题" />
            <el-option label="网络问题" value="网络问题" />
            <el-option label="现场环境" value="现场环境" />
            <el-option label="软件问题" value="软件问题" />
          </el-select>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="状态" prop="progress_status">
              <el-select v-model="form.progress_status" placeholder="请选择">
                <el-option label="排查中" value="排查中" />
                <el-option label="已修复" value="已修复" />
                <el-option label="待确认" value="待确认" />
                <el-option label="已关闭" value="已关闭" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="详细进展">
              <el-input v-model="form.progress_detail" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="可输入文字备注，或在下方上传截图" />
        </el-form-item>
        <el-form-item label="截图">
          <el-upload
            v-model:file-list="form.images"
            action="#"
            list-type="picture-card"
            :auto-upload="false"
            accept="image/*"
            multiple
            :limit="5"
          >
            <el-icon><Plus /></el-icon>
            <template #tip>
              <div class="el-upload__tip">最多上传5张截图</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="handleSave">保存</el-button>
        <el-button @click="showModal = false">取消</el-button>
      </template>
    </el-dialog>

    <!-- 导入弹窗 -->
    <el-dialog v-model="showImport" title="导入线下反馈问题" width="520px" :close-on-click-modal="false" @closed="removeFile">
      <el-alert
        type="warning"
        :closable="false"
        show-icon
        style="margin-bottom:16px;"
      >
        <template #title>
          <span>请确保文件为 <b>标准 Excel (.xlsx)</b> 格式。如使用 WPS，请先【另存为】→【Excel 工作簿 (.xlsx)】再上传。</span>
        </template>
      </el-alert>
      <p style="margin-bottom:12px;color:#626b7c;font-size:14px;">
        导入模板字段顺序：设备SN、控制器SN、日期、反馈人、区域、产品、所属项目、问题描述、问题根因、问题领域、状态、详细进展、备注
      </p>
      <div style="margin-bottom:12px;">
        <el-button type="primary" link @click="handleExport">
          <el-icon><Download /></el-icon>下载空白模板
        </el-button>
      </div>
      <el-upload
        ref="fileInput"
        accept=".xlsx,.xls,.csv"
        :auto-upload="false"
        :limit="1"
        :on-change="(file) => { importFile = file.raw }"
        :on-exceed="() => ElMessage.warning('只能选择一个文件')"
        drag
      >
        <el-icon style="font-size:40px;color:#909399;margin-bottom:8px;"><Plus /></el-icon>
        <div>拖拽文件到此处，或<em>点击上传</em></div>
        <template #tip>
          <div class="el-upload__tip">支持 .xlsx / .xls / .csv 格式（推荐 .xlsx）</div>
        </template>
      </el-upload>
      <template #footer>
        <el-button @click="showImport = false" :disabled="uploading">取消</el-button>
        <el-button type="primary" @click="handleImportConfirm" :loading="uploading">确认导入</el-button>
      </template>
    </el-dialog>

    <TableCard
      title="市场线下反馈问题明细"
      :columns="tableColumns"
      :rows="tableRows"
      :loading="loading"
      :total="tableData.total"
      :page-size="tablePageSize"
      :current-page="tablePage"
      show-pagination
      @page-change="(p) => { tablePage = p; fetchData() }"
      @size-change="(s) => { tablePageSize = s; tablePage = 1; fetchData() }"
    >
      <template #cell-actions="{ row }">
        <button class="link-btn" @click="openEdit(row)">编辑</button>
        <button class="link-btn danger" @click="handleDelete(row)">删除</button>
      </template>
    </TableCard>

    <AiAnalysisCard title="AI质量分析（市场线下）" :analysis="analysis" :loading="aiLoading" :hasAnalyzed="hasAnalyzed" @analyze="refreshAnalysis" />
  </div>
</template>
