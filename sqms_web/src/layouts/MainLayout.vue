<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

// 普通成员可见的菜单项
const commonMenuList = [
  { title: '首页总览', path: '/dashboard', badge: 'Overview' },
  { title: '项目管理中心', path: '/project-management', badge: 'Project' },
  { title: '研发缺陷中心', path: '/defect', badge: 'Defect' },
  { title: '研发过程质量审计', path: '/audit', badge: 'Audit' },
  { title: '发版记录', path: '/release', badge: 'Release' },
  { title: '市场线上反馈问题', path: '/market-online', badge: 'Market Online' },
  { title: '市场线下反馈问题', path: '/market-offline', badge: 'Market Offline' },
  { title: '月报生成中心', path: '/monthly-report', badge: 'Monthly Report' },
]

// 管理员专属菜单项
const adminMenuList = [
  { title: '模板管理', path: '/template-management', badge: 'Template · Admin' },
  { title: '用户管理', path: '/user-management', badge: 'User · Admin' },
]

// 根据角色合并菜单：管理员能看到专属入口，普通成员看不到。
const menuList = computed(() => {
  if (auth.isAdmin.value) {
    return [...commonMenuList, ...adminMenuList]
  }
  return commonMenuList
})

const currentTitle = computed(() => route.meta?.title || '软件质量管理系统')
const currentDesc = computed(() => route.meta?.subtitle || '')

function goPage(path) {
  if (route.path !== path) {
    router.push(path)
  }
}
</script>

<template>
  <div class="sqms-layout">
    <aside class="sqms-sidebar">
      <!-- Logo 区 -->
      <div class="sqms-logo sqms-logo--panel">
        <div class="sqms-logo__mark">SQ</div>
        <div>
          <div class="sqms-logo__title">SQMS</div>
          <div class="sqms-logo__desc">软件质量管理系统</div>
        </div>
      </div>

      <!-- 导航菜单 -->
      <nav class="sqms-menu">
        <!-- 普通菜单 -->
        <button
          v-for="item in commonMenuList"
          :key="item.path"
          type="button"
          class="sqms-menu__item"
          :class="{ 'is-active': route.path === item.path }"
          @click="goPage(item.path)"
        >
          <div>
            <div class="sqms-menu__title">{{ item.title }}</div>
            <div class="sqms-menu__desc">{{ item.badge }}</div>
          </div>
          <span class="sqms-menu__arrow">→</span>
        </button>

        <!-- 管理员专区，仅 ADMIN 可见 -->
        <template v-if="auth.isAdmin.value">
          <div class="sqms-menu__divider">管理员专区</div>
          <button
            v-for="item in adminMenuList"
            :key="item.path"
            type="button"
            class="sqms-menu__item sqms-menu__item--admin"
            :class="{ 'is-active': route.path === item.path }"
            @click="goPage(item.path)"
          >
            <div>
              <div class="sqms-menu__title">{{ item.title }}</div>
              <div class="sqms-menu__desc">{{ item.badge }}</div>
            </div>
            <span class="sqms-menu__arrow">→</span>
          </button>
        </template>
      </nav>
    </aside>

    <div class="sqms-main">
      <header class="sqms-header sqms-header--rich">
        <div>
          <span class="sqms-header__eyebrow">Quality Operations Console</span>
          <h1 class="sqms-header__title">{{ currentTitle }}</h1>
          <p class="sqms-header__subtitle">{{ currentDesc }}</p>
        </div>
      </header>

      <main class="sqms-content">
        <router-view />
      </main>
    </div>
  </div>
</template>
