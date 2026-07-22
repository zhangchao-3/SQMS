const fs = require('fs');
const vm = require('vm');
const file = 'D:\\SQMS\\sqms_backend\\scripts\\report\\PointX2026年度软件质量报告.html';
const html = fs.readFileSync(file, 'utf-8');
const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
let script = scriptMatch[1];

// 在 renderReport 函数内插入调试断点
// 找到 renderReport 函数定义，包裹 try-catch
script = script.replace(
  'function renderReport(data){',
  'function renderReport(data){ try {'
);
// 在 renderReport 返回前插入日志（找到 'document.getElementById(\'reportBody\').innerHTML=html;' 前）
script = script.replace(
  "  document.getElementById('reportBody').innerHTML=html;",
  "  console.log('renderReport 中段检查: defect.total=' + (data.modules.defect?data.modules.defect.total:'NA') + ' html_len=' + html.length); document.getElementById('reportBody').innerHTML=html;"
);
// 在 renderReport 函数结尾的 } 前插入 catch
script = script.replace(
  "}\n\n// （已移除内部时间筛选器",
  "} catch(e) { console.error('renderReport ERROR:', e.message); console.error(e.stack.split('\\n').slice(0,8).join('\\n')); }\n\n// （已移除内部时间筛选器"
);

const sandbox = { console, document: { getElementById: () => ({ innerHTML:'', textContent:'' }), addEventListener(ev, cb){ sandbox.__domReady = cb; } }, Math, Object, JSON, Array, String, Number, parseInt, isNaN };
vm.createContext(sandbox);
vm.runInContext(script, sandbox);
if (sandbox.__domReady) { try { sandbox.__domReady(); } catch(e){ console.error('DOMReady ERROR:', e.message); } }
console.log('Final body length:', sandbox.document.getElementById('reportBody').innerHTML.length);
