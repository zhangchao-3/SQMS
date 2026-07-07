/** 审计与闭环业务接口封装。 */

import request from './request'

/** 分页查询审计问题 */
export function getAuditList(params = {}) {
  return request.get('/api/audit/list', { params })
}

/** 获取审计问题详情 */
export function getAuditDetail(id) {
  return request.get(`/api/audit/${id}`)
}

/** 新增审计问题 */
export function createAudit(data) {
  return request.post('/api/audit', data)
}

/** 编辑审计问题 */
export function updateAudit(id, data) {
  return request.put(`/api/audit/${id}`, data, { timeout: 30000 })
}

/** 删除审计问题 */
export function deleteAudit(id) {
  return request.delete(`/api/audit/${id}`)
}

/** 获取审计附件列表 */
export function getAuditAttachments(id) {
  return request.get(`/api/audit/${id}/attachments`)
}

/** 上传审计附件（FormData） */
export function uploadAuditAttachment(id, formData) {
  // 不显式设置 Content-Type，让浏览器自动生成含 boundary 的正确 multipart/form-data 头
  return request.post(`/api/audit/${id}/attachments`, formData)
}

/** 删除审计附件 */
export function deleteAuditAttachment(issueId, attachmentId) {
  return request.delete(`/api/audit/${issueId}/attachments/${attachmentId}`)
}

/** 审计问题统计概览 */
export function getAuditStats(params = {}) {
  return request.get('/api/audit/stats/overview', { params })
}

/** 导出审计问题 Excel */
export function exportAuditIssues(params = {}) {
  return request.get('/api/audit/export', { params, responseType: 'blob' })
}

/** 导入审计问题 Excel */
export function importAuditIssues(formData) {
  return request.post('/api/audit/import', formData, { timeout: 120000 })
}
