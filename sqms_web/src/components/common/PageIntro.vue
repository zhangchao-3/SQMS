<script setup>
// 页面导语组件：承接标题、描述、标签和小型指标，帮助每个业务页快速交代“这页是干嘛的”。
defineProps({
  eyebrow: {
    type: String,
    default: '',
  },
  title: {
    type: String,
    default: '',
  },
  description: {
    type: String,
    default: '',
  },
  tags: {
    type: Array,
    default: () => [],
  },
  metrics: {
    type: Array,
    default: () => [],
  },
})
</script>

<template>
  <section class="page-intro panel-card">
    <div class="page-intro__main">
      <span v-if="eyebrow" class="page-intro__eyebrow">{{ eyebrow }}</span>
      <h2 class="page-intro__title">{{ title }}</h2>
      <p class="page-intro__desc">{{ description }}</p>
      <div v-if="tags.length" class="page-intro__tags">
        <span v-for="tag in tags" :key="tag" class="page-intro__tag">{{ tag }}</span>
      </div>
    </div>

    <div v-if="metrics.length" class="page-intro__metrics">
      <article v-for="item in metrics" :key="item.label" class="page-intro__metric">
        <span class="page-intro__metric-label">{{ item.label }}</span>
        <strong class="page-intro__metric-value">{{ item.value }}</strong>
      </article>
    </div>
  </section>
</template>
