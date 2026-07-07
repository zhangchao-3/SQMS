/** 首页总览业务接口封装。 */

import request from './request'

/** 获取首页总览聚合数据 */
export function getDashboardOverview(params = {}) {
  return request.get('/api/dashboard/overview', { params })
}
