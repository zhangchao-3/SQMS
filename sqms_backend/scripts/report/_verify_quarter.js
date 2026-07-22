const fs = require('fs');
const html = fs.readFileSync('D:\\SQMS\\sqms_backend\\scripts\\report\\PointX2026年第二季度软件质量报告.html', 'utf-8');

// 提取 <script> 块
const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
const script = scriptMatch[1];

// 用 jsdom-free 方式：在 VM 中执行，提供 document 桩对象
const vm = require('vm');
const sandbox = {
  console: console,
  document: {
    _dom: {},
    getElementById(id) {
      this._dom[id] = this._dom[id] || { innerHTML: '', textContent: '', set innerHTML(v){this._innerHTML=v;}, get innerHTML(){return this._innerHTML;} };
      if (!this._dom[id]._initialized) { this._dom[id]._initialized = true; Object.defineProperty(this._dom[id], 'innerHTML', { value:'', writable:true }); Object.defineProperty(this._dom[id], 'textContent', { value:'', writable:true }); }
      return this._dom[id];
    },
    addEventListener(ev, cb) { sandbox.__domReady = cb; }
  },
  Math: Math, Object: Object, JSON: JSON, Array: Array, String: String, Number: Number, parseInt: parseInt, isNaN: isNaN
};

try {
  vm.createContext(sandbox);
  vm.runInContext(script, sandbox);
  // 触发 DOMContentLoaded
  if (sandbox.__domReady) sandbox.__domReady();
  // 检查 reportBody 内容
  const body = sandbox.document.getElementById('reportBody');
  const content = body.innerHTML || body._innerHTML || '';
  console.log('=== 季报渲染验证 ===');
  console.log('reportBody 内容长度:', content.length);
  console.log('包含"总体概览":', content.includes('总体概览'));
  console.log('包含"项目管理中心":', content.includes('项目管理中心'));
  console.log('包含"研发缺陷中心":', content.includes('研发缺陷中心'));
  console.log('包含"发版记录":', content.includes('发版记录'));
  console.log('包含KPI卡片:', content.includes('kpi'));
  console.log('封面标题:', sandbox.document.getElementById('coverTitle').textContent);
} catch(e) {
  console.error('JS执行错误:', e.message);
  console.error(e.stack);
}
