/** 发版记录业务接口封装。 */

import request from './request'

/**
 * 分页查询发版记录
 * @param {Object} params - { page, page_size, project_name, version_type, release_month, year }
 */
export function getReleaseList(params = {}) {
  return request.get('/api/release/list', { params })
}

/**
 * 获取单条发版记录详情
 * @param {number} releaseId
 */
export function getReleaseDetail(releaseId) {
  return request.get(`/api/release/${releaseId}`)
}

/**
 * 新增发版记录
 * @param {Object} data
 */
export function createRelease(data) {
  return request.post('/api/release/', data)
}

/**
 * 编辑发版记录
 * @param {number} releaseId
 * @param {Object} data
 */
export function updateRelease(releaseId, data) {
  return request.put(`/api/release/${releaseId}`, data)
}

/**
 * 删除发版记录（软删除）
 * @param {number} releaseId
 */
export function deleteRelease(releaseId) {
  return request.delete(`/api/release/${releaseId}`)
}

/**
 * 发版统计概览
 * @param {Object} params - { project_name, version_type, year }
 */
export function getReleaseStats(params = {}) {
  return request.get('/api/release/stats/overview', { params })
}

/**
 * 导出 Excel 发版记录
 */
export function exportReleaseExcel(params = {}) {
  return request.get('/api/release/export', { params, responseType: 'blob' })
}

/**
 * 导入 Excel 发版记录
 * @param {FormData} formData
 */
export function importReleaseExcel(formData) {
  return request.post('/api/release/import', formData)
}
