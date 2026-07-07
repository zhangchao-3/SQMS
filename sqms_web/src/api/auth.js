import request from './request'

// ── 认证相关接口封装 ──

/**
 * 获取验证码
 * 返回 { session_id, captcha_svg }
 */
export function getCaptcha() {
  return request.get('/api/auth/captcha')
}

/**
 * 账号密码 + 验证码登录
 * @param {string} login_account
 * @param {string} password
 * @param {string} captcha_code
 * @param {string} session_id
 * 返回 { access_token, token_type, user_id, login_account, role_code, display_name }
 */
export function login({ login_account, password, captcha_code, session_id }) {
  return request.post('/api/auth/login', {
    login_account,
    password,
    captcha_code,
    session_id,
  })
}

/**
 * 获取当前登录用户信息（需要 token）
 */
export function getMe() {
  return request.get('/api/auth/me')
}
