const fs = require('fs');
const vm = require('vm');
const file = 'D:\\SQMS\\sqms_backend\\scripts\\report\\PointX2026年度软件质量报告.html';
const html = fs.readFileSync(file, 'utf-8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

// 持久化 document 对象
const store = {};
const sandbox = {
  console,
  document: {
    getElementById(id){ if(!store[id]) store[id] = { _id:id, innerHTML:'', textContent:'' }; return store[id]; },
    addEventListener(ev, cb){ sandbox.__domReady = cb; }
  },
  Math, Object, JSON, Array, String, Number, parseInt, isNaN
};
vm.createContext(sandbox);
vm.runInContext(script, sandbox);
try { if (sandbox.__domReady) sandbox.__domReady(); } catch(e){ console.error('DOMReady ERROR:', e.message); console.error(e.stack.split('\n').slice(0,6).join('\n')); }
console.log('Final body length:', store['reportBody'] ? store['reportBody'].innerHTML.length : 'N/A');
console.log('Has 总体概览:', store['reportBody'] ? store['reportBody'].innerHTML.includes('总体概览') : false);
