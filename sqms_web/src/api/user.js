import request from './request'

export function getUsers() {
  return request.get('/api/auth/users')
}

export function createUser(data) {
  return request.post('/api/auth/users', data)
}

export function toggleUserStatus(userId, account_status) {
  return request.put(`/api/auth/users/${userId}/status`, { account_status })
}

export function resetPassword(userId, password) {
  return request.put(`/api/auth/users/${userId}/password`, { password })
}
