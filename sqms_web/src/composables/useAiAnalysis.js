import { ref, onMounted } from 'vue'
import { fetchAiQualityAnalysis } from '../api/aiAnalysis'

// localStorage 缓存 key 前缀
const CACHE_PREFIX = 'sqms_ai_analysis_'

// 统一封装页面底部 AI 分析联动：各模块只需提供模块 key 和当前筛选条件。
// 页面挂载时自动触发一次分析；后续点击"AI分析"按钮手动刷新。
export function useAiAnalysis(moduleKey, getFilters) {
  // 从 localStorage 读取上次缓存（用于首次渲染占位）
  const cacheKey = CACHE_PREFIX + moduleKey
  let cached = null
  try {
    const raw = localStorage.getItem(cacheKey)
    cached = raw ? JSON.parse(raw) : null
  } catch {
    cached = null
  }

  const analysis = ref(
    cached || {
      summary: '',
      level: '',
      updatedAt: '',
      tags: [],
      bullets: [],
      suggestions: [],
      filterSummary: '',
      requestId: '',
    }
  )
  const loading = ref(false)
  const hasAnalyzed = ref(!!cached)

  // 执行 AI 分析
  async function refreshAnalysis() {
    loading.value = true
    try {
      const filters = typeof getFilters === 'function' ? getFilters() : []
      const result = await fetchAiQualityAnalysis(moduleKey, filters)
      analysis.value = result
      hasAnalyzed.value = true
      // 缓存到 localStorage
      try {
        localStorage.setItem(cacheKey, JSON.stringify(result))
      } catch {
        // 缓存写入失败静默忽略
      }
    } finally {
      loading.value = false
    }
  }

  // AI 分析仅在用户点击按钮时触发，不自动加载

  return {
    analysis,
    loading,
    hasAnalyzed,
    refreshAnalysis,
  }
}
