<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Key } from '@element-plus/icons-vue'
import { getUsers, createUser, toggleUserStatus, resetPassword } from '../../api/user'

const users = ref([])
const loading = ref(false)

const dialogVisible = ref(false)
const form = ref({
  user_name: '',
  login_account: '',
  password: '123456',
  role_code: 'MEMBER',
  dept_name: '',
  product_line: '',
  mobile: '',
  email: '',
})
const submitting = ref(false)

async function loadUsers() {
  loading.value = true
  try {
    const res = await getUsers()
    users.value = res?.data || []
  } catch (e) {
    ElMessage.error('加载用户列表失败')
  } finally {
    loading.value = false
  }
}

async function handleCreate() {
  if (!form.value.user_name || !form.value.login_account || !form.value.password) {
    ElMessage.warning('请填写必填项')
    return
  }
  submitting.value = true
  try {
    await createUser(form.value)
    ElMessage.success('创建成功')
    dialogVisible.value = false
    form.value = { user_name: '', login_account: '', password: '123456', role_code: 'MEMBER', dept_name: '', product_line: '', mobile: '', email: '' }
    loadUsers()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '创建失败')
  } finally {
    submitting.value = false
  }
}

async function handleToggleStatus(row) {
  const newStatus = row.account_status === 'ENABLED' ? 'DISABLED' : 'ENABLED'
  const label = newStatus === 'DISABLED' ? '停用' : '启用'
  try {
    await ElMessageBox.confirm(`确定要${label}用户「${row.user_name}」吗？`, '确认', { type: 'warning' })
    await toggleUserStatus(row.user_id, newStatus)
    ElMessage.success(`${label}成功`)
    loadUsers()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('操作失败')
  }
}

async function handleResetPassword(row) {
  try {
    await ElMessageBox.confirm(`确定要重置「${row.user_name}」的密码为 123456 吗？`, '重置密码', { type: 'warning' })
    await resetPassword(row.user_id, '123456')
    ElMessage.success('密码已重置为 123456')
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('重置失败')
  }
}

function formatTime(val) {
  if (!val) return '--'
  const d = new Date(val)
  if (isNaN(d.getTime())) return '--'
  return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`
}

onMounted(loadUsers)
</script>

<template>
  <div>
    <section class="content-grid project-grid project-grid--status" style="grid-template-columns: 1fr">
      <div class="panel-card">
        <div class="panel-card__header" style="flex-direction: row; justify-content: space-between; align-items: center">
          <h3>用户管理</h3>
          <div style="display: flex; gap: 8px">
            <el-button :icon="Refresh" circle @click="loadUsers" />
            <el-button type="primary" :icon="Plus" @click="dialogVisible = true">新增用户</el-button>
          </div>
        </div>

        <el-table :data="users" v-loading="loading" stripe border style="width: 100%">
          <el-table-column label="序号" width="60" align="center">
            <template #default="{ $index }">{{ $index + 1 }}</template>
          </el-table-column>
          <el-table-column prop="user_name" label="姓名" width="120" />
          <el-table-column prop="login_account" label="账号" width="140" />
          <el-table-column prop="role_name" label="角色" width="100" />
          <el-table-column prop="dept_name" label="部门" width="140" show-overflow-tooltip />
          <el-table-column prop="product_line" label="产品线" width="140" show-overflow-tooltip />
          <el-table-column label="状态" width="90" align="center">
            <template #default="{ row }">
              <el-tag :type="row.account_status === 'ENABLED' ? 'success' : 'info'" size="small">
                {{ row.account_status === 'ENABLED' ? '启用' : '停用' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="最后登录" width="160">
            <template #default="{ row }">{{ formatTime(row.last_login_time) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{ row }">
              <el-button size="small" :type="row.account_status === 'ENABLED' ? 'warning' : 'success'" link @click="handleToggleStatus(row)">
                {{ row.account_status === 'ENABLED' ? '停用' : '启用' }}
              </el-button>
              <el-button size="small" type="primary" link :icon="Key" @click="handleResetPassword(row)">重置密码</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </section>

    <!-- 新增用户弹窗 -->
    <el-dialog v-model="dialogVisible" title="新增用户" width="520px" destroy-on-close>
      <el-form label-width="80px" label-position="right">
        <el-form-item label="姓名" required>
          <el-input v-model="form.user_name" placeholder="请输入姓名" />
        </el-form-item>
        <el-form-item label="账号" required>
          <el-input v-model="form.login_account" placeholder="请输入登录账号" />
        </el-form-item>
        <el-form-item label="密码" required>
          <el-input v-model="form.password" placeholder="默认 123456" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role_code" style="width: 100%">
            <el-option label="普通成员" value="MEMBER" />
            <el-option label="管理员" value="ADMIN" />
          </el-select>
        </el-form-item>
        <el-form-item label="部门">
          <el-input v-model="form.dept_name" placeholder="可选" />
        </el-form-item>
        <el-form-item label="产品线">
          <el-input v-model="form.product_line" placeholder="可选" />
        </el-form-item>
        <el-form-item label="手机">
          <el-input v-model="form.mobile" placeholder="可选" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleCreate">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>
