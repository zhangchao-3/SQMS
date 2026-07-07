<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

function goBack() {
  router.push('/dashboard')
}
</script>

<template>
  <div class="forbidden-page">
    <div class="forbidden-card">
      <div class="forbidden-icon">🔒</div>
      <h2 class="forbidden-title">无访问权限</h2>
      <p class="forbidden-desc">当前账号为普通成员，该页面仅限管理员访问。</p>
      <button type="button" class="primary-btn" @click="goBack">返回首页</button>
    </div>
  </div>
</template>
