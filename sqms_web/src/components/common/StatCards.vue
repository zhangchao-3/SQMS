<script setup>
// 统计卡组件只承接“标签 / 值 / 提示语”，避免每个页面重复拼同样的展示结构。
defineProps({
  items: {
    type: Array,
    default: () => [],
  },
})
</script>

<template>
  <section class="stat-grid">
    <article v-for="item in items" :key="item.label" class="stat-card" :class="item.class">
      <div class="stat-card__label">{{ item.label }}</div>
      <div class="stat-card__value">{{ item.value }}</div>
      <div v-if="item.tip" class="stat-card__tip" :title="item.tip">{{ item.tip }}</div>
    </article>
  </section>
</template>

<style scoped>
.stat-card__tip {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
