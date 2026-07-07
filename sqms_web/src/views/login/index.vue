<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getCaptcha, login } from '../../api/auth'
import { useAuthStore } from '../../stores/auth'

const router = useRouter()
const auth = useAuthStore()

// 表单数据
const loginForm = ref({
  login_account: '',
  password: '',
  captcha_code: '',
})

// 验证码状态
const captchaSvg = ref('')       // 后端返回的 SVG 字符串
const sessionId = ref('')         // 后端返回的 session_id
const captchaLoading = ref(false)

// 提交状态
const submitting = ref(false)
const errorMsg = ref('')

/** 加载验证码，点击图片可刷新 */
async function loadCaptcha() {
  captchaLoading.value = true
  try {
    const res = await getCaptcha()
    sessionId.value = res.data.session_id
    captchaSvg.value = res.data.captcha_svg
  } catch {
    captchaSvg.value = ''
    errorMsg.value = '验证码加载失败，请检查后端服务是否启动'
  } finally {
    captchaLoading.value = false
  }
}

/** 提交登录 */
async function handleLogin() {
  errorMsg.value = ''

  if (!loginForm.value.login_account) {
    errorMsg.value = '请输入账号'
    return
  }
  if (!loginForm.value.password) {
    errorMsg.value = '请输入密码'
    return
  }
  if (!loginForm.value.captcha_code) {
    errorMsg.value = '请输入验证码'
    return
  }

  submitting.value = true
  try {
    const res = await login({
      login_account: loginForm.value.login_account,
      password: loginForm.value.password,
      captcha_code: loginForm.value.captcha_code,
      session_id: sessionId.value,
    })

    // 保存 token 和用户信息
    const payload = res.data
    auth.setAuth(payload.access_token, {
      user_id: payload.user.user_id,
      login_account: payload.user.login_account,
      role_code: payload.user.role_code,
      display_name: payload.user.user_name || payload.user.login_account,
    })

    // 跳转到首页总览
    router.push('/dashboard')
  } catch (err) {
    const detail = err.response?.data?.detail || err.response?.data?.message || '登录失败，请重试'
    errorMsg.value = detail
    // 登录失败后刷新验证码
    loadCaptcha()
    loginForm.value.captcha_code = ''
  } finally {
    submitting.value = false
  }
}

// 页面加载时自动获取验证码
onMounted(() => {
  loadCaptcha()
})
</script>

<template>
  <div class="login-page">
    <div class="login-page__hero">
      <div class="login-page__badge">SQMS · 软件质量管理系统</div>
      <h1 class="login-page__title">软件质量管理系统</h1>
      <p class="login-page__text">
        聚合项目管理、研发缺陷、发版记录、市场反馈与审计闭环，由 AI 辅助生成质量月报。
      </p>
      <div class="login-page__tips">
        <span>账号密码登录</span>
        <span>数字验证码校验</span>
        <span>管理员 / 普通成员双角色</span>
      </div>
    </div>

    <div class="login-card">
      <div class="login-card__header">
        <h2 class="login-card__title">登录 SQMS</h2>
        <p class="login-card__desc">账号 + 密码 + 数字验证码</p>
      </div>

      <!-- 错误提示 -->
      <div v-if="errorMsg" class="login-error">{{ errorMsg }}</div>

      <div class="login-form">
        <label>
          <span>账号</span>
          <input
            v-model="loginForm.login_account"
            type="text"
            placeholder="请输入账号（admin）"
            autocomplete="username"
            @keyup.enter="handleLogin"
          />
        </label>

        <label>
          <span>密码</span>
          <input
            v-model="loginForm.password"
            type="password"
            placeholder="请输入密码"
            autocomplete="current-password"
            @keyup.enter="handleLogin"
          />
        </label>

        <!-- 验证码行：输入框 + SVG 图片 -->
        <label class="captcha-row">
          <span>验证码</span>
          <div class="captcha-input-wrap">
            <input
              v-model="loginForm.captcha_code"
              type="text"
              placeholder="请输入右侧数字"
              maxlength="6"
              autocomplete="off"
              @keyup.enter="handleLogin"
            />
            <div
              class="captcha-img"
              :class="{ 'is-loading': captchaLoading }"
              title="点击刷新验证码"
              @click="loadCaptcha"
            >
              <!-- 直接渲染后端返回的 SVG，点击可刷新 -->
              <span v-if="captchaLoading" class="captcha-placeholder">加载中…</span>
              <span
                v-else-if="captchaSvg"
                v-html="captchaSvg"
                class="captcha-svg-wrap"
              />
              <span v-else class="captcha-placeholder captcha-placeholder--error">点击重试</span>
            </div>
          </div>
        </label>

        <button
          type="button"
          class="primary-btn login-card__submit"
          :disabled="submitting"
          @click="handleLogin"
        >
          {{ submitting ? '登录中…' : '登录系统' }}
        </button>
      </div>

      <div class="login-card__footer">
        <span>验证码已由后端生成</span>
      </div>
    </div>
  </div>
</template>
