/** 月报 / 季报 / 年报 HTML 报告生成接口。 */

import request from './request'

// 按需生成 HTML 报告，返回 { html, filename, months, report_type, period_label, period_range }
// 后端需逐月执行 extract 并合并生成 HTML，耗时较长，因此设置较长超时。
export function generateReport(data) {
  return request.post('/api/report/generate', data, { timeout: 180000 })
}

// 直接下载指定月份的月报 HTML 文件（保留兼容）
export function downloadMonthlyReport(month) {
  return request.get(`/api/report/download/${month}`, { responseType: 'blob' })
}
