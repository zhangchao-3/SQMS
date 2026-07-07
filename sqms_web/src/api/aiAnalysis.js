import { ElMessage } from 'element-plus'
import request from './request'

function buildFilterSummary(filters) {
  if (!filters) return ''
  if (typeof filters === 'object' && !Array.isArray(filters)) {
    return Object.entries(filters).filter(([, v]) => v).map(([k, v]) => `${k}=${v}`).join('；')
  }
  if (!Array.isArray(filters) || !filters.length) return ''
  return filters
    .filter((item) => item && typeof item === 'object')
    .map((item) => `${item.label || ''}=${item.value || ''}`)
    .join('；')
}

export async function fetchAiQualityAnalysis(moduleKey, filters = []) {
  try {
    const isParamsObj = filters && typeof filters === 'object' && !Array.isArray(filters)
    const payload = { module_key: moduleKey }
    if (isParamsObj) {
      payload.filter_params = filters
    } else {
      payload.filters = (Array.isArray(filters) ? filters : []).map((f) => {
        const v = f.value
        const strVal = Array.isArray(v) ? v.filter(Boolean).join(',') : (v ?? '')
        return { label: f.label || '', value: strVal }
      })
    }
    const res = await request.post('/api/ai/analysis', payload, { timeout: 90000 })
    return res
  } catch (err) {
    console.error('AI 分析接口调用失败:', err)
    let msg = 'AI 分析服务暂时不可用，请稍后重试'
    if (err.code === 'ECONNABORTED' || err.message?.includes('timeout')) {
      msg = 'AI 分析请求超时，请稍后重试'
    } else if (!err.response) {
      msg = 'AI 分析网络异常，请检查网络连接'
    }
    ElMessage.error(msg)
    return {
      summary: msg,
      level: '未知',
      tags: [moduleKey],
      bullets: ['后端 AI 接口未响应'],
      suggestions: ['请检查 AI 网关配置'],
      updatedAt: new Date().toISOString().slice(0, 19).replace('T', ' '),
      filterSummary: buildFilterSummary(filters),
      requestId: `${moduleKey}-${Date.now()}`,
      dataDriven: false,
    }
  }
}
