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
try {
  vm.createContext(sandbox);
  vm.runInContext(script, sandbox);
  if (sandbox.__domReady) sandbox.__domReady();
  console.log('OK, body length:', sandbox.document.getElementById('reportBody').innerHTML.length);
} catch(e) { console.error('JS ERROR:', e.message); console.error(e.stack.split('\n').slice(0,5).join('\n')); }
