const fs = require('fs');
const vm = require('vm');

function verify(file, label) {
  if (!fs.existsSync(file)) { console.log(`\n⚠️ ${label}: 文件不存在`); return; }
  const html = fs.readFileSync(file, 'utf-8');
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const store = {};
  const sandbox = {
    console,
    document: { getElementById(id){ if(!store[id]) store[id]={_id:id,innerHTML:'',textContent:''}; return store[id]; }, addEventListener(ev,cb){ sandbox.__domReady=cb; } },
    Math, Object, JSON, Array, String, Number, parseInt, isNaN
  };
  try {
    vm.createContext(sandbox); vm.runInContext(script, sandbox);
    if (sandbox.__domReady) sandbox.__domReady();
    const body = store['reportBody'] ? store['reportBody'].innerHTML : '';
    const mods = ['总体概览','项目管理中心','研发缺陷中心','发版记录','市场线上反馈','市场线下反馈','研发过程质量审计'];
    const ok = mods.every(m => body.includes(m));
    console.log(`\n=== ${label} ===`);
    console.log('body长度:', body.length, ok ? '✅ 全部模块OK' : '❌ 缺失模块');
    console.log('封面:', store['coverTitle'].textContent);
    console.log('页脚:', store['reportFooter'].textContent);
  } catch(e) { console.error(`❌ ${label} JS错误:`, e.message); }
}

verify('D:\\SQMS\\sqms_backend\\scripts\\report\\PointX6月软件质量报告.html', '月报(6月)');
verify('D:\\SQMS\\sqms_backend\\scripts\\report\\PointX2026年第二季度软件质量报告.html', '季报(Q2)');
verify('D:\\SQMS\\sqms_backend\\scripts\\report\\PointX2026年度软件质量报告.html', '年报(2026)');
