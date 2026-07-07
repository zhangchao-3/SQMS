/** 市场问题业务接口封装。涵盖线上工单与线下反馈问题。 */

import request from './request'

// ── 线上问题 ──

/** 分页查询线上工单 */
export function getOnlineList(params = {}) {
  return request.get('/api/market/online/list', { params })
}

/** 线上工单统计概览 */
export function getOnlineStats(params = {}) {
  return request.get('/api/market/online/stats/overview', { params })
}

/** 从 PingCode 同步线上工单 */
export function syncOnlineFromPingcode(params = {}) {
  return request.post('/api/market/online/sync/pingcode', null, { params, timeout: 300000 })
}

// ── 线下反馈问题 ──

/** 分页查询线下反馈问题 */
export function getOfflineList(params = {}) {
  return request.get('/api/market/offline/list', { params })
}

/** 获取线下问题详情 */
export function getOfflineDetail(id) {
  return request.get(`/api/market/offline/${id}`)
}

/** 新增线下反馈问题 */
export function createOffline(data) {
  return request.post('/api/market/offline', data)
}

/** 编辑线下反馈问题 */
export function updateOffline(id, data) {
  return request.put(`/api/market/offline/${id}`, data)
}

/** 删除线下反馈问题 */
export function deleteOffline(id) {
  return request.delete(`/api/market/offline/${id}`)
}

/** 获取线下问题附件列表 */
export function getOfflineAttachments(id) {
  return request.get(`/api/market/offline/${id}/attachments`)
}

/** 上传线下问题附件（FormData） */
export function uploadOfflineAttachment(id, formData) {
  // 不显式设置 Content-Type，让浏览器自动生成含 boundary 的正确 multipart/form-data 头
  return request.post(`/api/market/offline/${id}/attachments`, formData)
}

/** 删除线下问题附件 */
export function deleteOfflineAttachment(issueId, attachmentId) {
  return request.delete(`/api/market/offline/${issueId}/attachments/${attachmentId}`)
}

/** 线下反馈问题统计概览 */
export function getOfflineStats(params = {}) {
  return request.get('/api/market/offline/stats/overview', { params })
}

/** 导出线下反馈问题到 Excel */
export function exportOfflineIssues(params = {}) {
  return request.get('/api/market/offline/export', { params, responseType: 'blob' })
}

/** 导入线下反馈问题（FormData） */
export function importOfflineIssues(formData) {
  return request.post('/api/market/offline/import', formData, { timeout: 120000 })
}
