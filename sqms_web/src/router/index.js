import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import MainLayout from '../layouts/MainLayout.vue'
import LoginView from '../views/login/index.vue'
import DashboardView from '../views/dashboard/index.vue'
import ProjectManagementView from '../views/project-management/index.vue'
import DefectView from '../views/defect/index.vue'
import ReleaseView from '../views/release/index.vue'
import MarketOnlineView from '../views/market-online/index.vue'
import MarketOfflineView from '../views/market-offline/index.vue'
import AuditView from '../views/audit/index.vue'
import TemplateManagementView from '../views/template-management/index.vue'
import MonthlyReportView from '../views/monthly-report/index.vue'
import UserManagementView from '../views/user-management/index.vue'

// requiresAuth：需要登录才能访问
// requiresAdmin：需要管理员角色（ADMIN）
const routes = [
  {
    path: '/login',
    name: 'login',
    component: LoginView,
    meta: { title: '登录', subtitle: '使用账号 + 密码 + 数字验证码进入软件质量管理系统。' },
  },
  {
    path: '/403',
    name: '403',
    component: () => import('../views/error/Forbidden.vue'),
    meta: { title: '无权限' },
  },
  {
    path: '/',
    component: MainLayout,
    redirect: '/dashboard',
    meta: { requiresAuth: true },
    children: [
      {
        path: 'dashboard',
        name: 'dashboard',
        component: DashboardView,
        meta: { title: '首页总览', subtitle: '聚合产品统计与跨产品重点指标，作为系统质量运营总入口。', requiresAuth: true },
      },
      {
        path: 'project-management',
        name: 'project-management',
        component: ProjectManagementView,
        meta: { title: '项目管理中心', subtitle: '围绕项目、文件夹、工作项类型与状态，展示交付过程和进展风险。', requiresAuth: true },
      },
      {
        path: 'defect',
        name: 'defect',
        component: DefectView,
        meta: { title: '研发缺陷中心', subtitle: '聚焦缺陷概览、所属模块分析、负责人分析与缺陷明细。', requiresAuth: true },
      },
      {
        path: 'release',
        name: 'release',
        component: ReleaseView,
        meta: { title: '发版记录', subtitle: '展示发版统计、版本结构、过程监控与手工录入维护能力。', requiresAuth: true },
      },
      {
        path: 'market-online',
        name: 'market-online',
        component: MarketOnlineView,
        meta: { title: '市场线上反馈问题', subtitle: '聚合 PingCode 产品管理工单数据，围绕严重性、类型、关闭状态进行多维分析。', requiresAuth: true },
      },
      {
        path: 'market-offline',
        name: 'market-offline',
        component: MarketOfflineView,
        meta: { title: '市场线下反馈问题', subtitle: '支持现场问题手工录入与附件管理，涵盖设备 SN、根因、进展全链路追踪。', requiresAuth: true },
      },
      {
        path: 'audit',
        name: 'audit',
        component: AuditView,
        meta: { title: '研发过程质量审计', subtitle: '以审计输出结果展示为主，支持 SQA 补录、整改跟踪、超期闭环预警与 AI 质量分析。', requiresAuth: true },
      },
      // ── 管理员专区：requiresAdmin 为 true，普通成员跳转 403 ──
      {
        path: 'template-management',
        name: 'template-management',
        component: TemplateManagementView,
        meta: { title: '模板管理', subtitle: '管理员可维护公司通用质量月报模板、页面编排规则与模板版本发布状态。', requiresAuth: true, requiresAdmin: true },
      },
      {
        path: 'monthly-report',
        name: 'monthly-report',
        component: MonthlyReportView,
        meta: { title: '月报生成中心', subtitle: '基于统一模板与各模块 AI 分析结果，生成质量月报 PPT 并跟踪产出状态。', requiresAuth: true },
      },
      {
        path: 'user-management',
        name: 'user-management',
        component: UserManagementView,
        meta: { title: '用户管理', subtitle: '管理员可创建、启用、停用用户账号并重置密码。', requiresAuth: true, requiresAdmin: true },
      },
    ],
  },
  // 未匹配路由重定向到首页
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// ── 全局前置路由守卫 ──
router.beforeEach((to) => {
  const auth = useAuthStore()

  // 已登录用户访问登录页，直接跳首页
  if (to.name === 'login' && auth.isLoggedIn.value) {
    return { name: 'dashboard' }
  }

  // 需要登录但未登录 → 跳到登录页，并记录目标路由（to.fullPath）
  if (to.meta.requiresAuth && !auth.isLoggedIn.value) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  // 需要管理员但不是管理员 → 跳 403
  if (to.meta.requiresAdmin && !auth.isAdmin.value) {
    return { name: '403' }
  }

  return true
})

export default router
