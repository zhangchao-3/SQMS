<script setup>
// 空状态组件用于没有接入真实数据、或页面暂时没有可展示内容时的占位提示。
defineProps({
  title: {
    type: String,
    default: '暂无数据',
  },
  description: {
    type: String,
    default: '后续接入真实接口后会在这里展示内容。',
  },
})
</script>

<template>
  <article class="panel-card empty-block">
    <div class="empty-block__icon">∅</div>
    <h3>{{ title }}</h3>
    <p>{{ description }}</p>
  </article>
</template>
