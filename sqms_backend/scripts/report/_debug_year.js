const fs = require('fs');
const vm = require('vm');
const file = 'D:\\SQMS\\sqms_backend\\scripts\\report\\PointX2026年度软件质量报告.html';
const html = fs.readFileSync(file, 'utf-8');
const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
const script = scriptMatch[1];
const sandbox = {
  console,
  document: { getElementById: () => ({ innerHTML: '', textContent: '' }), addEventListener(ev, cb){ sandbox.__domReady = cb; } },
  Math, Object, JSON, Array, String, Number, parseInt, isNaN
};
vm.createContext(sandbox);
vm.runInContext(script, sandbox);
// 手动检查聚合数据
console.log('EMBEDDED_DATA exists:', typeof sandbox.EMBEDDED_DATA);
if (sandbox.EMBEDDED_DATA) {
  console.log('meta:', JSON.stringify(sandbox.EMBEDDED_DATA.meta).slice(0,200));
  console.log('modules keys:', Object.keys(sandbox.EMBEDDED_DATA.modules || {}));
  const m = sandbox.EMBEDDED_DATA.modules;
  if (m && m.defect) console.log('defect.total:', m.defect.total, 'close_rate:', m.defect.close_rate);
  if (m && m.release) console.log('release.total:', m.release.total);
  if (m && m.project_mgmt) console.log('pm.total:', m.project_mgmt.total);
}
// 检查 aggregatePeriodData 是否返回有效数据
console.log('\n--- 测试 aggregatePeriodData 直接调用 ---');
if (sandbox.aggregatePeriodData) {
  const res = sandbox.aggregatePeriodData(sandbox._PERIOD_MONTHS);
  console.log('result.modules keys:', Object.keys(res.modules || {}));
  console.log('result.meta.month:', res.meta && res.meta.month);
}
// 触发渲染看结果
if (sandbox.__domReady) sandbox.__domReady();
console.log('\nAfter render - body length:', sandbox.document.getElementById('reportBody').innerHTML.length);
