warning: in the working copy of 'sqms_web/src/views/dashboard/index.vue', LF will be replaced by CRLF the next time Git touches it
[1mdiff --git a/sqms_web/src/views/dashboard/index.vue b/sqms_web/src/views/dashboard/index.vue[m
[1mindex a3a2849..de081ef 100644[m
[1m--- a/sqms_web/src/views/dashboard/index.vue[m
[1m+++ b/sqms_web/src/views/dashboard/index.vue[m
[36m@@ -1,11 +1,13 @@[m
 <script setup>[m
[31m-import { onMounted, reactive, computed, ref } from 'vue'[m
[32m+[m[32mimport { onMounted, onBeforeUnmount, reactive, computed, ref } from 'vue'[m
 import { useRouter } from 'vue-router'[m
 import { useAuthStore } from '../../stores/auth'[m
 import FilterPanel from '../../components/common/FilterPanel.vue'[m
 import AiAnalysisCard from '../../components/common/AiAnalysisCard.vue'[m
 import { useAiAnalysis } from '../../composables/useAiAnalysis'[m
 import { getDashboardOverview } from '../../api/dashboard'[m
[32m+[m[32mimport request from '../../api/request'[m
[32m+[m[32mimport { ElMessage, ElMessageBox } from 'element-plus'[m
 [m
 const router = useRouter()[m
 const auth = useAuthStore()[m
[36m@@ -15,6 +17,32 @@[m [mfunction handleLogout() {[m
   router.push('/login')[m
 }[m
 [m
[32m+[m[32m// 重启系统[m
[32m+[m[32masync function handleRestart() {[m
[32m+[m[32m  try {[m
[32m+[m[32m    await ElMessageBox.confirm('确定要重启后端服务吗？重启期间系统将短暂不可用。', '重启确认', {[m
[32m+[m[32m      confirmButtonText: '确定重启',[m
[32m+[m[32m      cancelButtonText: '取消',[m
[32m+[m[32m      type: 'warning',[m
[32m+[m[32m    })[m
[32m+[m[32m  } catch {[m
[32m+[m[32m    return[m
[32m+[m[32m  }[m
[32m+[m[32m  try {[m
[32m+[m[32m    console.log('[restart] sending request...')[m
[32m+[m[32m    const res = await request.get('/api/system/restart')[m
[32m+[m[32m    console.log('[restart] response:', res)[m
[32m+[m[32m    if (res.success) {[m
[32m+[m[32m      ElMessage.success('系统正在重启，请等待 5 秒后刷新页面')[m
[32m+[m[32m    } else {[m
[32m+[m[32m      ElMessage.error(res.message || '重启失败')[m
[32m+[m[32m    }[m
[32m+[m[32m  } catch (e) {[m
[32m+[m[32m    console.error('[restart] error:', e, 'response:', e.response?.data)[m
[32m+[m[32m    ElMessage.error('重启请求失败：' + JSON.stringify(e.response?.data || e.message))[m
[32m+[m[32m  }[m
[32m+[m[32m}[m
[32m+[m
 // 筛选[m
 const filters = reactive([[m
   { key: 'month', type: 'date', label: '统计月份', value: '2026-07', defaultValue: '2026-07' },[m
[36m@@ -39,7 +67,8 @@[m [mfunction updateTime() {[m
   const pad = n => String(n).padStart(2, '0')[m
   currentTime.value = `${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`[m
 }[m
[31m-setInterval(updateTime, 1000)[m
[32m+[m[32mconst _timer = setInterval(updateTime, 1000)[m
[32m+[m[32monBeforeUnmount(() => clearInterval(_timer))[m
 updateTime()[m
 [m
 // 指标计算[m
[36m@@ -111,6 +140,7 @@[m [monMounted(() => { loadData() })[m
         <span class="dash-status"><span class="dash-dot" /> ONLINE</span>[m
         <span class="dash-clock">{{ currentTime }}</span>[m
         <span class="dash-user">{{ auth.state.user?.display_name || auth.state.user?.login_account }}</span>[m
[32m+[m[32m        <button v-if="auth.isAdmin" class="dash-restart" @click="handleRestart">重启服务</button>[m
         <button class="dash-logout" @click="handleLogout">退出</button>[m
       </div>[m
     </header>[m
[36m@@ -205,6 +235,11 @@[m [monMounted(() => { loadData() })[m
               <span class="dash-project-metric__value">{{ proj.release_total }}</span>[m
               <span class="dash-project-metric__sub">成功 {{ proj.release_success }}</span>[m
             </div>[m
[32m+[m[32m            <div class="dash-project-metric">[m
[32m+[m[32m              <span class="dash-project-metric__label">本月新增市场线上反馈问题</span>[m
[32m+[m[32m              <span class="dash-project-metric__value">{{ proj.market_online_count ?? 0 }}</span>[m
[32m+[m[32m              <span class="dash-project-metric__sub">按统计月份统计的新增问题数，非历史累计总量</span>[m
[32m+[m[32m            </div>[m
           </div>[m
         </div>[m
       </div>[m
[36m@@ -279,6 +314,12 @@[m [monMounted(() => { loadData() })[m
 @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.4} }[m
 .dash-clock { font-size: 12px; color: #5a6a7a; font-family: monospace; }[m
 .dash-user { font-size: 13px; color: #8a9aaa; }[m
[32m+[m[32m.dash-restart {[m
[32m+[m[32m  padding: 4px 12px; border: 1px solid #1a3a2a; border-radius: 4px;[m
[32m+[m[32m  background: transparent; color: #00e676; font-size: 12px; cursor: pointer;[m
[32m+[m[32m  margin-right: 8px;[m
[32m+[m[32m}[m
[32m+[m[32m.dash-restart:hover { background: #0d1a14; }[m
 .dash-logout {[m
   padding: 4px 12px; border: 1px solid #3a1a1a; border-radius: 4px;[m
   background: transparent; color: #ff5252; font-size: 12px; cursor: pointer;[m
