const fs = require('fs');
const vm = require('vm');

function verify(file, expectLabel) {
  if (!fs.existsSync(file)) { console.log(`\n⚠️ ${expectLabel}: 文件不存在 ${file}`); return; }
  const html = fs.readFileSync(file, 'utf-8');
  const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
  const script = scriptMatch[1];
  const sandbox = {
    console: console,
    document: {
      getElementById(id) {
        return { _id: id, innerHTML: '', textContent: '' };
      },
      addEventListener(ev, cb) { sandbox.__domReady = cb; }
    },
    Math, Object, JSON, Array, String, Number, parseInt, isNaN
  };
  try {
    vm.createContext(sandbox);
    vm.runInContext(script, sandbox);
    if (sandbox.__domReady) sandbox.__domReady();
    const body = sandbox.document.getElementById('reportBody');
    const content = body.innerHTML || '';
    console.log(`\n=== ${expectLabel} ===`);
    console.log('reportBody 长度:', content.length);
    console.log('总体概览:', content.includes('总体概览'));
    console.log('项目管理中心:', content.includes('项目管理中心'));
    console.log('研发缺陷中心:', content.includes('研发缺陷中心'));
    console.log('发版记录:', content.includes('发版记录'));
    console.log('市场线上反馈:', content.includes('市场线上反馈'));
    console.log('市场线下反馈:', content.includes('市场线下反馈'));
    console.log('审计:', content.includes('研发过程质量审计'));
    console.log('封面:', sandbox.document.getElementById('coverTitle').textContent);
  } catch(e) {
    console.error(`❌ ${expectLabel} JS错误:`, e.message);
  }
}

// 月报(6月) - 用已存在数据
verify('D:\\SQMS\\sqms_backend\\scripts\\report\\PointX2026年6月软件质量报告.html', '月报(6月)');
// 年报(2026) - 用现有 3/4/5/6月数据测试不崩溃（真实使用需12月数据）
verify('D:\\SQMS\\sqms_backend\\scripts\\report\\PointX2026年度软件质量报告.html', '年报(2026,部分月份)');
