/** 模板管理与月报生成业务接口封装。 */

import request from './request'

// ── 模板管理 ──

/** 分页查询模板版本列表 */
export function getTemplateList(params = {}) {
  return request.get('/api/report/templates/list', { params })
}

/** 获取模板详情（含板块） */
export function getTemplateDetail(id) {
  return request.get(`/api/report/templates/${id}`)
}

/** 新增模板版本 */
export function createTemplate(data) {
  return request.post('/api/report/templates', data)
}

/** 编辑模板版本 */
export function updateTemplate(id, data) {
  return request.put(`/api/report/templates/${id}`, data)
}

/** 发布模板 */
export function publishTemplate(id, data) {
  return request.post(`/api/report/templates/${id}/publish`, data)
}

/** 删除模板 */
export function deleteTemplate(id) {
  return request.delete(`/api/report/templates/${id}`)
}

/** 模板统计概览 */
export function getTemplateStats() {
  return request.get('/api/report/templates/stats/overview')
}

// ── 月报任务 ──

/** 分页查询月报生成任务 */
export function getTaskList(params = {}) {
  return request.get('/api/report/tasks/list', { params })
}

/** 获取月报任务详情 */
export function getTaskDetail(id) {
  return request.get(`/api/report/tasks/${id}`)
}

/** 创建月报生成任务 */
export function createTask(data) {
  return request.post('/api/report/tasks', data)
}

/** 编辑月报生成任务 */
export function updateTask(id, data) {
  return request.put(`/api/report/tasks/${id}`, data)
}

/** 删除月报任务 */
export function deleteTask(id) {
  return request.delete(`/api/report/tasks/${id}`)
}

/** 月报任务统计概览 */
export function getTaskStats() {
  return request.get('/api/report/tasks/stats/overview')
}
