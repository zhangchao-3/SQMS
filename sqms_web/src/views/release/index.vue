<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import FilterPanel from '../../components/common/FilterPanel.vue'
import StatCards from '../../components/common/StatCards.vue'
import ChartCard from '../../components/common/ChartCard.vue'
import TableCard from '../../components/common/TableCard.vue'
import PageIntro from '../../components/common/PageIntro.vue'
import AiAnalysisCard from '../../components/common/AiAnalysisCard.vue'
import { useAiAnalysis } from '../../composables/useAiAnalysis'
import { getReleaseList, createRelease, updateRelease, deleteRelease, getReleaseStats, exportReleaseExcel, importReleaseExcel } from '../../api/release'

const filters = ref([
  { key: 'release_date', type: 'date-compare', label: '发版日期', value: { op: '', date: '', range: [] }, defaultValue: { op: '', date: '', range: [] }, operatorOptions: [
    { label: '＞', value: 'gt' },
    { label: '＜', value: 'lt' },
    { label: '介于', value: 'between' },
  ], startPlaceholder: '开始日期', endPlaceholder: '结束日期', placeholder: '选择日期', dateFormat: 'YYYY-MM-DD', valueFormat: 'YYYY-MM-DD', width: '220px', singleWidth: '180px' },
  { key: 'project_name', type: 'select', label: '项目名称', value: '全部项目', defaultValue: '全部项目', options: [
    { label: '全部项目', value: '全部项目' },
    { label: 'PointSky', value: 'PointSky' },
    { label: 'PointNet国内自运营', value: 'PointNet国内自运营' },
    { label: 'PointNet海外自运营', value: 'PointNet海外自运营' },
    { label: '运营平台', value: '运营平台' },
    { label: 'CGBASPro', value: 'CGBASPro' },
  ]},
  { key: 'version_type', type: 'select', label: '版本类型', value: '全部类型', defaultValue: '全部类型', options: [
    { label: '全部类型', value: '全部类型' },
    { label: '正式版', value: '正式版' },
    { label: 'hotfix版', value: 'hotfix版' },
  ]},
])

const actions = [
  { label: '查询', type: 'primary' },
  { label: '重置', type: 'default' },
  { label: '导入', type: 'default' },
  { label: '导出', type: 'default' },
  { label: '新增', type: 'primary' },
]

// 筛选条件 refs
const filterProject = ref('')
const filterType = ref('')

// 业务数据
const loading = ref(false)
const stats = ref({ total_count: 0, success_count: 0, fail_count: 0, by_project: [], by_month: [] })
const list = ref([])
const listTotal = ref(0)
const page = ref(1)
const pageSize = ref(10)

// 带序号的列表数据
const numberedList = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return list.value.map((item, idx) => ({ ...item, row_number: start + idx + 1 }))
})

// 新增/编辑表单
const showForm = ref(false)
const editId = ref(null)
const formRef = ref(null)
const form = reactive({
  business_type: '',
  project_name: '',
  version_no: '',
  version_desc: '',
  version_type: '',
  release_date: '',
  is_success: '',
  process_monitor: [],
})

const rules = {
  business_type: [{ required: true, message: '请输入业务类型', trigger: 'blur' }],
  project_name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  version_no: [{ required: true, message: '请输入版本号', trigger: 'blur' }],
  version_desc: [{ required: true, message: '请输入版本说明', trigger: 'blur' }],
  version_type: [{ required: true, message: '请输入版本类型', trigger: 'blur' }],
  release_date: [{ required: true, message: '请选择发版日期', trigger: 'change' }],
  is_success: [{ required: true, message: '请输入是否成功', trigger: 'blur' }],
  process_monitor: [{ required: true, message: '请选择过程监控', trigger: 'change' }],
}

const tableColumns = [
  { key: 'row_number', label: '序号' },
  { key: 'business_type', label: '业务类型' },
  { key: 'project_name', label: '项目名称' },
  { key: 'version_no', label: '版本号' },
  { key: 'version_desc', label: '版本说明' },
  { key: 'version_type', label: '版本类型' },
  { key: 'release_date', label: '发版日期' },
  { key: 'is_success', label: '是否成功' },
  { key: 'process_monitor', label: '过程监控' },
  { key: 'action', label: '操作' },
]

function getCurrentFilters() {
  // 返回筛选参数对象（与 loadStats/loadList 一致），供后端 AI 分析跟随筛选
  const params = {}
  if (filterProject.value && filterProject.value !== '全部项目') params.project_name = filterProject.value
  if (filterType.value && filterType.value !== '全部类型') params.version_type = filterType.value
  const fd = filters.value[0]?.value
  if (fd?.op === 'gt' && fd.date) params.release_date_start = fd.date
  if (fd?.op === 'lt' && fd.date) params.release_date_end = fd.date
  if (fd?.op === 'between' && fd.range?.length === 2) {
    params.release_date_start = fd.range[0]
    params.release_date_end = fd.range[1]
  }
  return params
}

const { analysis, loading: aiLoading, hasAnalyzed, refreshAnalysis } = useAiAnalysis('release', getCurrentFilters)

async function loadStats() {
  try {
    const params = {}
    if (filterProject.value && filterProject.value !== '全部项目') params.project_name = filterProject.value
    if (filterType.value && filterType.value !== '全部类型') params.version_type = filterType.value
    const fd = filters.value[0].value
    if (fd?.op === 'gt' && fd.date) params.release_date_start = fd.date
    if (fd?.op === 'lt' && fd.date) params.release_date_end = fd.date
    if (fd?.op === 'between' && fd.range?.length === 2) {
      params.release_date_start = fd.range[0]
      params.release_date_end = fd.range[1]
    }
    const res = await getReleaseStats(params)
    stats.value = res || { total_count: 0, success_count: 0, fail_count: 0, by_project: [], by_month: [] }
  } catch (e) {
    console.error('发版统计加载失败:', e)
  }
}

async function loadList() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (filterProject.value && filterProject.value !== '全部项目') params.project_name = filterProject.value
    if (filterType.value && filterType.value !== '全部类型') params.version_type = filterType.value
    const fd = filters.value[0].value
    if (fd?.op === 'gt' && fd.date) params.release_date_start = fd.date
    if (fd?.op === 'lt' && fd.date) params.release_date_end = fd.date
    if (fd?.op === 'between' && fd.range?.length === 2) {
      params.release_date_start = fd.range[0]
      params.release_date_end = fd.range[1]
    }
    const res = await getReleaseList(params)
    listTotal.value = res ? res.total : 0
    list.value = res && res.list ? res.list : []
  } catch (e) {
    console.error('发版列表加载失败:', e)
  }
  finally { loading.value = false }
}

async function loadAll() {
  await Promise.all([loadStats(), loadList()])
}

function resetForm() {
  editId.value = null
  form.business_type = ''
  form.project_name = ''
  form.version_no = ''
  form.version_desc = ''
  form.version_type = ''
  form.release_date = ''
  form.is_success = ''
  form.process_monitor = []
}

function openAdd() {
  resetForm()
  showForm.value = true
}

function openEdit(row) {
  editId.value = row.release_id
  form.business_type = row.business_type
  form.project_name = row.project_name
  form.version_no = row.version_no
  form.version_desc = row.version_desc
  form.version_type = row.version_type
  form.release_date = row.release_date
  form.is_success = row.is_success
  form.process_monitor = row.process_monitor ? row.process_monitor.split(',').map(s => s.trim()).filter(Boolean) : []
  showForm.value = true
}

async function handleSave() {
  if (!formRef.value) return
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  try {
    const payload = { ...form, process_monitor: Array.isArray(form.process_monitor) ? form.process_monitor.join(',') : form.process_monitor }
    if (editId.value) {
      await updateRelease(editId.value, payload)
    } else {
      await createRelease(payload)
    }
    ElMessage.success(editId.value ? '更新成功' : '新增成功')
    showForm.value = false
    resetForm()
    await loadAll()
  } catch (e) {
    const msg = e.response?.data?.detail || e.response?.data?.message || e.message || (editId.value ? '更新失败' : '新增失败')
    ElMessage.error(msg)
    console.error(e)
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm('确定删除这条发版记录？', '确认删除', {
      confirmButtonText: '确认', cancelButtonText: '取消', type: 'warning',
    })
    await deleteRelease(row.release_id)
    ElMessage.success('删除成功')
    await loadAll()
  } catch (e) {
    if (e !== 'cancel') { ElMessage.error('删除失败'); console.error(e) }
  }
}

// 导入导出
const showImport = ref(false)
const uploading = ref(false)
const selectedFile = ref(null)
const fileInputRef = ref(null)

async function handleExport() {
  try {
    const res = await exportReleaseExcel({ year: 2026 })
    const blob = new Blob([res], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `发版记录_${new Date().toISOString().slice(0, 10)}.xlsx`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (e) {
    ElMessage.error('导出失败')
    console.error(e)
  }
}

function openImport() {
  selectedFile.value = null
  showImport.value = true
}

function onDrop(e) {
  const file = e.dataTransfer.files[0]
  if (file && (file.name.endsWith('.xlsx') || file.name.endsWith('.xls'))) {
    selectedFile.value = file
  } else {
    ElMessage.warning('请选择 .xlsx 或 .xls 文件')
  }
}

function onFileInputChange(e) {
  const file = e.target.files[0]
  if (file) selectedFile.value = file
}

function removeFile() {
  selectedFile.value = null
}

async function handleImportUpload() {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }
  uploading.value = true
  const fd = new FormData()
  fd.append('file', selectedFile.value)
  try {
    const res = await importReleaseExcel(fd)
    ElMessage.success(`导入完成：新增 ${res.created} 条，跳过 ${res.skipped} 行`)
    if (res.errors && res.errors.length > 0) {
      ElMessage.warning(`导入成功但有 ${res.errors.length} 个问题，详见控制台`)
      console.warn('导入警告:', res.errors)
    }
    showImport.value = false
    selectedFile.value = null
    await loadAll()
  } catch (e) {
    const msg = e.response?.data?.message || e.message || '导入失败'
    ElMessage.error(msg)
    console.error(e)
    fileInputRef.value?.clearFiles()
    selectedFile.value = null
  } finally {
    uploading.value = false
  }
}

const statCards = ref([
  { label: '筛选后发版总数', value: '0', tip: '当前按 2026 年全量口径统计' },
  { label: '成功发版次数', value: '0', tip: '' },
  { label: '失败发版次数', value: '0', tip: '' },
  { label: '按项目分布', value: '0个项目', tip: '' },
])

function updateStatCards() {
  const s = stats.value
  statCards.value = [
    { label: '筛选后发版总数', value: String(s.total_count), tip: '全量统计' },
    { label: '成功发版次数', value: String(s.success_count), tip: `成功率 ${s.total_count ? Math.round(s.success_count / s.total_count * 100) : 0}%` },
    { label: '失败发版次数', value: String(s.fail_count), tip: s.fail_count > 0 ? '需关注复盘' : '暂无失败记录' },
    { label: '按项目分布', value: `${s.by_project.length}个项目`, tip: s.by_project.map((p) => `${p.name}(${p.count})`).join('，') || '暂无' },
  ]
}

// 直方图数据从 API 统计转换
function buildReleaseTrend() {
  return stats.value.by_project.map((p) => ({
    label: p.name,
    value: p.count,
    display: `${p.count}次`,
  }))
}

function buildMonthBars() {
  return stats.value.by_month.map((m) => ({
    label: m.month,
    value: m.count,
    display: `${m.count}次`,
  }))
}

function handleFiltersUpdate(newItems) {
  newItems.forEach((item, index) => {
    if (filters.value[index]) {
      filters.value[index].value = item.value
    }
  })
  // 同步到筛选 refs
  const f = filters.value.reduce((acc, cur) => { acc[cur.key] = cur.value; return acc }, {})
  filterProject.value = f.project_name || ''
  filterType.value = f.version_type || ''
}

function handleFilterAction(action) {
  if (action.label === '查询') {
    page.value = 1
    loadAll().then(() => {
      updateStatCards()
      refreshAnalysis()
    })
  } else if (action.label === '重置') {
    filterProject.value = ''
    filterType.value = ''
    filters.value.forEach(f => { f.value = f.defaultValue || '' })
    page.value = 1
    loadAll().then(() => {
      updateStatCards()
      refreshAnalysis()
    })
  } else if (action.label === '导入') {
    openImport()
  } else if (action.label === '导出') {
    handleExport()
  } else if (action.label === '新增') {
    openAdd()
  }
}

onMounted(async () => {
  await loadAll()
  updateStatCards()
})
</script>

<template>
  <div class="page-shell">
    <StatCards :items="statCards" />

    <FilterPanel :items="filters" :actions="actions" :show-labels="true" @action="handleFilterAction" @update:items="handleFiltersUpdate" />

    <section class="content-grid release-grid">
      <ChartCard
        title="发版统计直方图"
        description="按项目汇总当前筛选条件下的发版次数。"
        :trend="buildReleaseTrend()"
      />
      <ChartCard
        v-if="stats.by_month.length > 0"
        title="按月发版趋势"
        description="按月份展示发版次数变化。"
        :trend="buildMonthBars()"
      />
    </section>

    <TableCard
      title="发版记录明细"
      :columns="tableColumns"
      :rows="numberedList"
      :total="listTotal"
      :pageSize="pageSize"
      :currentPage="page"
      :showPagination="true"
      @page-change="page = $event; loadList()"
      @size-change="pageSize = $event; page = 1; loadList()"
    >
      <template #cell-action="{ row }">
        <span style="display:flex;gap:8px;">
          <button class="primary-btn" style="padding:2px 8px;font-size:12px;" @click="openEdit(row)">编辑</button>
          <button class="secondary-btn" style="padding:2px 8px;font-size:12px;" @click="handleDelete(row)">删除</button>
        </span>
      </template>
    </TableCard>

    <!-- 新增 / 编辑弹窗 -->
    <el-dialog
      v-model="showForm"
      :title="editId ? '编辑发版记录' : '新增发版记录'"
      width="600px"
      :close-on-click-modal="false"
      @closed="resetForm"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="业务类型" prop="business_type">
          <el-select v-model="form.business_type" placeholder="请选择业务类型" style="width: 100%">
            <el-option label="自运营" value="自运营" />
            <el-option label="商业版" value="商业版" />
          </el-select>
        </el-form-item>
        <el-form-item label="项目名称" prop="project_name">
          <el-select v-model="form.project_name" placeholder="请选择项目名称" style="width: 100%">
            <el-option label="PointSky" value="PointSky" />
            <el-option label="PointNet国内自运营" value="PointNet国内自运营" />
            <el-option label="PointNet海外自运营" value="PointNet海外自运营" />
            <el-option label="运营平台" value="运营平台" />
            <el-option label="CGBASPro" value="CGBASPro" />
          </el-select>
        </el-form-item>
        <el-form-item label="版本号" prop="version_no">
          <el-input v-model="form.version_no" placeholder="PS-2.4.0" />
        </el-form-item>
        <el-form-item label="版本说明" prop="version_desc">
          <el-input v-model="form.version_desc" placeholder="版本说明" />
        </el-form-item>
        <el-form-item label="版本类型" prop="version_type">
          <el-select v-model="form.version_type" placeholder="请选择版本类型" style="width: 100%">
            <el-option label="正式版" value="正式版" />
            <el-option label="hotfix版" value="hotfix版" />
          </el-select>
        </el-form-item>
        <el-form-item label="发版日期" prop="release_date">
          <el-date-picker
            v-model="form.release_date"
            type="date"
            placeholder="选择日期"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="是否成功" prop="is_success">
          <el-select v-model="form.is_success" placeholder="请选择是否成功" style="width: 100%">
            <el-option label="是" value="是" />
            <el-option label="否" value="否" />
          </el-select>
        </el-form-item>
        <el-form-item label="过程监控" prop="process_monitor">
          <el-select v-model="form.process_monitor" multiple placeholder="请选择过程监控" style="width: 100%">
            <el-option label="测试报告" value="测试报告" />
            <el-option label="配置检查" value="配置检查" />
            <el-option label="发版行事历" value="发版行事历" />
            <el-option label="checklist" value="checklist" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showForm = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>

    <!-- 导入弹窗 -->
    <el-dialog v-model="showImport" title="导入发版记录" width="480px" :close-on-click-modal="false" @closed="removeFile">
      <p style="margin-bottom:12px;color:#626b7c;font-size:14px;">
        导入模板字段顺序：业务类型、项目名称、版本号、版本说明、版本类型、发版日期、是否成功、过程监控
      </p>
      <div
        class="import-drop-zone"
        :class="{ 'has-file': selectedFile }"
        @dragover.prevent
        @drop.prevent="onDrop"
        @click="$refs.fileInputRef.click()"
      >
        <input ref="fileInputRef" type="file" accept=".xlsx,.xls" style="display:none" @change="onFileInputChange" />
        <template v-if="selectedFile">
          <div style="font-size: 14px; color: #2d3748;">{{ selectedFile.name }}</div>
          <div style="font-size: 12px; color: #949fb1; margin-top: 4px;">点击更换文件</div>
        </template>
        <template v-else>
          <div style="font-size: 28px; color: #cbd5e1; margin-bottom: 8px;">+</div>
<div style="font-size: 14px; color: #626b7c;">将文件拖到此处，或点击选择</div>
            <div style="font-size: 12px; color: #949fb1; margin-top: 4px;">支持 .xlsx / .xls 格式</div>
        </template>
      </div>
      <template #footer>
        <el-button @click="showImport = false" :disabled="uploading">取消</el-button>
        <el-button type="primary" :loading="uploading" :disabled="!selectedFile" @click="handleImportUpload">
          上传
        </el-button>
      </template>
    </el-dialog>

    <AiAnalysisCard title="AI质量分析" :analysis="analysis" :loading="aiLoading" :hasAnalyzed="hasAnalyzed" @analyze="refreshAnalysis" />
  </div>
</template>
