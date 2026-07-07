<script setup>
import { computed } from 'vue'

// AI 分析卡在多个核心页面复用，统一承接"摘要 / 判断 / 建议动作 / 当前筛选条件"。
const props = defineProps({
  title: {
    type: String,
    default: 'AI质量分析',
  },
  loading: {
    type: Boolean,
    default: false,
  },
  hasAnalyzed: {
    type: Boolean,
    default: false,
  },
  analysis: {
    type: Object,
    default: () => ({
      summary: '',
      level: '',
      updatedAt: '',
      tags: [],
      bullets: [],
      suggestions: [],
      filterSummary: '',
    }),
  },
})

const emit = defineEmits(['analyze'])

// 根据风险等级切换 badge 样式，让用户在视觉上先看到轻重缓急。
const levelClass = computed(() => {
  if (props.analysis.level?.includes('高')) return 'is-high'
  if (props.analysis.level?.includes('中')) return 'is-medium'
  return 'is-low'
})

function handleAnalyze() {
  emit('analyze')
}
</script>

<template>
  <article class="panel-card ai-analysis-card">
    <div class="panel-card__header ai-analysis-card__header">
      <div>
        <h3>{{ title }}</h3>
        <p v-if="!hasAnalyzed && !loading">点击"AI分析"按钮，基于当前数据生成质量分析报告。</p>
        <p v-else-if="loading" class="ai-analysis-card__loading-text">
          <span class="ai-analysis-card__spinner"></span>
          AI 正在分析当前数据，预计需要 5~15 秒...
        </p>
        <p v-else>上次分析结果（{{ analysis.updatedAt || '未知时间' }}）</p>
      </div>
      <div class="ai-analysis-card__meta">
        <span class="ai-analysis-card__badge" :class="levelClass">{{ analysis.level || '待分析' }}</span>
        <button
          class="ai-analysis-card__btn"
          :disabled="loading"
          @click="handleAnalyze"
        >
          {{ loading ? '分析中...' : 'AI分析' }}
        </button>
      </div>
    </div>

    <div v-if="loading" class="ai-analysis-card__loading-overlay">
      <div class="ai-analysis-card__loading-box">
        <span class="ai-analysis-card__spinner ai-analysis-card__spinner--lg"></span>
        <p>AI 正在分析数据，请稍候...</p>
      </div>
    </div>

    <div v-else-if="!hasAnalyzed" class="ai-analysis-card__empty">
      <p>暂无分析结果，点击右上角"AI分析"按钮开始分析。</p>
    </div>

    <template v-else>
      <div class="ai-analysis-card__summary">
        <strong>分析摘要</strong>
        <p>{{ analysis.summary }}</p>
      </div>

      <div v-if="analysis.tags?.length" class="ai-analysis-card__tags">
        <span v-for="tag in analysis.tags" :key="tag" class="ai-analysis-card__tag">{{ tag }}</span>
      </div>

      <div v-if="analysis.filterSummary" class="ai-analysis-card__filters">
        <span class="ai-analysis-card__filters-label">当前筛选：</span>
        <span>{{ analysis.filterSummary }}</span>
      </div>

      <div class="ai-analysis-card__grid">
        <section class="ai-analysis-card__section">
          <h4>核心判断</h4>
          <ul class="ai-analysis-list">
            <li v-for="item in analysis.bullets" :key="item">{{ item }}</li>
          </ul>
        </section>

        <section class="ai-analysis-card__section">
          <h4>建议动作</h4>
          <ul class="ai-analysis-list">
            <li v-for="item in analysis.suggestions" :key="item">{{ item }}</li>
          </ul>
        </section>
      </div>
    </template>
  </article>
</template>

<style scoped>
.ai-analysis-card {
  position: relative;
}

.ai-analysis-card__loading-text {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #409eff;
}

.ai-analysis-card__loading-overlay {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 160px;
  background: rgba(255, 255, 255, 0.85);
  border-radius: 6px;
  margin: 0 16px 16px;
}

.ai-analysis-card__loading-box {
  text-align: center;
  color: #606266;
  font-size: 14px;
}

.ai-analysis-card__loading-box p {
  margin-top: 12px;
}

.ai-analysis-card__spinner {
  display: inline-block;
  width: 16px;
  height: 16px;
  border: 2px solid #e0e0e0;
  border-top-color: #409eff;
  border-radius: 50%;
  animation: ai-spin 0.8s linear infinite;
}

.ai-analysis-card__spinner--lg {
  width: 32px;
  height: 32px;
  border-width: 3px;
}

@keyframes ai-spin {
  to { transform: rotate(360deg); }
}
</style>
