/** 项目管理业务接口封装。 */

import request from './request'

// ── 项 目 ──

/**
 * 分页查询项目列表
 * @param {Object} params - { page, page_size, project_status, keyword }
 */
export function getProjectList(params = {}) {
  return request.get('/api/project/list', { params })
}

/**
 * 获取项目选项列表（下拉 / 筛选用）
 */
export function getProjectOptions() {
  return request.get('/api/project/options')
}

// ── 工作项 ──

/**
 * 分页查询工作项
 * @param {Object} params - { page, page_size, project_id, folder_name, item_type, item_status, keyword }
 */
export function getWorkItemList(params = {}) {
  return request.get('/api/project/workitem/list', { params })
}

/**
 * 工作项统计概览
 * @param {Object} params - { project_id, item_type }
 */
export function getWorkItemStats(params = {}) {
  return request.get('/api/project/workitem/stats', { params })
}

/**
 * 获取迭代名称选项列表
 * @param {Object} params - { group }
 */
export function getSprintOptions(params = {}) {
  return request.get('/api/project/sprint/options', { params })
}

/**
 * 从 PingCode 同步工作项
 */
export function syncWorkitemsFromPingcode(params = {}) {
  return request.post('/api/project/workitem/sync/pingcode', null, { params, timeout: 300000 })
}

/**
 * 按项目维度统计工作项总数、临时插入任务数、超期完成数
 */
export function getWorkItemStatsByProject(params = {}) {
  return request.get('/api/project/workitem/stats/by-project', { params })
}
