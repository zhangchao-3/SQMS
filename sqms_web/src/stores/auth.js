import { reactive, computed } from 'vue'

// ── auth store（无 Pinia 依赖，用 reactive + localStorage 实现持久化）──
// token 和用户信息都存 localStorage，刷新页面后自动恢复登录态。

const TOKEN_KEY = 'sqms_token'
const USER_KEY = 'sqms_user'

// 从 localStorage 初始化，解析失败则置 null。
function loadUser() {
  try {
    const raw = localStorage.getItem(USER_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

// 响应式状态
const state = reactive({
  token: localStorage.getItem(TOKEN_KEY) || null,
  user: loadUser(),
})

export const useAuthStore = () => {
  // 是否已登录
  const isLoggedIn = computed(() => !!state.token)

  // 当前角色：ADMIN / MEMBER
  const roleCode = computed(() => state.user?.role_code || null)

  // 是否管理员
  const isAdmin = computed(() => state.user?.role_code === 'ADMIN')

  /** 登录成功后保存 token 和用户信息 */
  function setAuth(token, user) {
    state.token = token
    state.user = user
    localStorage.setItem(TOKEN_KEY, token)
    localStorage.setItem(USER_KEY, JSON.stringify(user))
  }

  /** 登出：清除所有本地状态 */
  function clearAuth() {
    state.token = null
    state.user = null
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  return {
    state,
    isLoggedIn,
    roleCode,
    isAdmin,
    setAuth,
    clearAuth,
  }
}
