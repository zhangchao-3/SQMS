/** 研发缺陷业务接口封装。 */

import request from './request'

/**
 * 分页查询研发缺陷
 * @param {Object} params - { page, page_size, project_name, severity, defect_status, keyword }
 */
export function getDefectList(params = {}) {
  return request.get('/api/defect/list', { params })
}

/**
 * 缺陷统计概览（卡片 + 图表数据）
 * @param {Object} params - { project_name }
 */
export function getDefectStats(params = {}) {
  return request.get('/api/defect/stats/overview', { params })
}

/** 从 PingCode 同步缺陷 */
export function syncDefectFromPingcode(params = {}) {
  return request.post('/api/defect/sync/pingcode', null, { params, timeout: 120000 })
}

/** 按项目分组统计缺陷数量与等级分布 */
export function getDefectStatsByGroup(params = {}) {
  return request.get('/api/defect/stats/by-group', { params })
}
