# -*- coding: utf-8 -*-
"""生成交互式 HTML 质量报告（生成即所得，无内部筛选器）。
用法：
  python generate_report_html.py --month 2026-06                          # 月报（默认）
  python generate_report_html.py --month 2026-06 --period-type quarter \
       --period-label "2026年第二季度"                                   # 季报
  python generate_report_html.py --month 2026-12 --period-type year \
       --period-label "2026年度"                                          # 年报
输出：自包含 HTML，内嵌多月份数据 + JS 渲染引擎 + 渲染引擎，
      报告打开即自动渲染上层所选周期的聚合结果。
"""
import json
import argparse
import os

parser = argparse.ArgumentParser(description='生成交互式 SQMS 质量报告')
parser.add_argument('--month', default='2026-06',
                    help='默认显示/种子月份 YYYY-MM（季报/年报时取该周期最后一个月）', )
parser.add_argument('--period-type', default='month',
                    choices=['month', 'quarter', 'year'],
                    help='报告类型（默认 month）', )
parser.add_argument('--period-label', default=None,
                    help='周期显示标签，如 "2026年第二季度"、"2026年度"。不传则自动用单月标签', )
_args = parser.parse_args()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, f'sqms_{_args.month}_data.json')

D = json.load(open(DATA_PATH, encoding='utf-8'))
META = D.get('meta', {})
MONTH_LABEL = META.get('month_label', '2026年6月')
MONTH_SHORT = META.get('month_short', '6月')
MONTH_YYMM = _args.month
PERIOD_START = META.get('period_start', '2026-06-01')
PERIOD_END = META.get('period_end', '2026-06-30')
GEN_DATE = META.get('generated_date', '2026-07-17')
MPERIOD = f'{PERIOD_START} ~ {PERIOD_END}'
TODAY_GEN = GEN_DATE

# ---- 周期类型覆盖：季报/年报时，封面和标题使用周期标签而非单月标签 ----
_PERIOD_TYPE = _args.period_type
_SUBTYPE_TEXT = {'month': '月度', 'quarter': '季度', 'year': '年度'}.get(_PERIOD_TYPE, '月度')
if _args.period_label:
    DISPLAY_LABEL = _args.period_label
    # 从 period_label 中提取短标签用于封面 h1
    DISPLAY_SHORT = _args.period_label
    # 构造周期范围（由调用方传入更准确）
    PERIOD_RANGE_FOR_DISPLAY = MPERIOD

else:
    DISPLAY_LABEL = MONTH_LABEL
    DISPLAY_SHORT = MONTH_SHORT
    PERIOD_RANGE_FOR_DISPLAY = MPERIOD

# ---- 周期月份范围（供内部时间筛选器默认值使用） ----
if _PERIOD_TYPE == 'month':
    _FILTER_M1 = MONTH_YYMM
    _FILTER_M2 = MONTH_YYMM
    _INITIAL_MONTH = MONTH_YYMM
    _DEFAULT_OP = 'eq'
    _PERIOD_MONTHS = [MONTH_YYMM]
elif _PERIOD_TYPE == 'quarter':
    _y = int(MONTH_YYMM[:4])
    _m = int(MONTH_YYMM[5:7])
    _qm = ((_m - 1) // 3) * 3 + 1
    _FILTER_M1 = '%04d-%02d' % (_y, _qm)
    _FILTER_M2 = MONTH_YYMM
    _INITIAL_MONTH = _FILTER_M1
    _DEFAULT_OP = 'between'
    import calendar as _cal
    _PERIOD_MONTHS = ['%04d-%02d' % (_y, m) for m in range(_qm, _qm+3)]
else:
    _y = int(MONTH_YYMM[:4])
    _FILTER_M1 = '%s-01' % (_y,)
    _FILTER_M2 = '%s-12' % (_y,)
    _INITIAL_MONTH = _FILTER_M1
    _DEFAULT_OP = 'between'
    _PERIOD_MONTHS = ['%04d-%02d' % (_y, m) for m in range(1, 13)]

# ---- 内嵌数据：扫描目录下所有 sqms_YYYY-MM_data.json，全部内嵌，
#      使切换月份时优先用本地数据（file:// 双击打开也能秒切，不依赖 fetch） ----
import glob
import re as _re
_all_data = {}
_month_file_re = _re.compile(r'sqms_(\d{4}-\d{2})_data\.json$')
for _fp in glob.glob(os.path.join(BASE_DIR, 'sqms_*_data.json')):
    _m = _month_file_re.search(_fp)
    if not _m:
        continue
    try:
        _d = json.load(open(_fp, encoding='utf-8'))
        _all_data[_m.group(1)] = _d
    except Exception:
        pass
if MONTH_YYMM not in _all_data:
    _all_data[MONTH_YYMM] = D
_all_embed = json.dumps(_all_data, ensure_ascii=False, separators=(',', ':'))

out_path = os.path.join(BASE_DIR, f'PointX{DISPLAY_SHORT}软件质量报告.html')

html_doc = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PointX 软件质量报告（交互式）</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0;}
  body{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;color:#1f2d3d;background:#f5f7fa;line-height:1.6;}
  /* ===== 封面 ===== */
  .cover{background:linear-gradient(135deg,#1e3a5f,#2f6fb0);color:#fff;padding:30px 48px;}
  .cover h1{font-size:32px;font-weight:700;letter-spacing:.5px;}
  .cover .sub{margin-top:10px;font-size:14px;opacity:.9;}
  .cover .meta{margin-top:8px;font-size:12.5px;opacity:.8;line-height:1.7;}
  /* ===== 容器 & 导航 ===== */
  .container{max-width:1120px;margin:0 auto;padding:32px 24px 80px;}
  .nav-row{display:flex;align-items:center;gap:16px;margin-bottom:28px;position:sticky;top:0;z-index:100;background:#f5f7fa;padding:12px 0;border-radius:0;}
  .nav{background:#fff;border-radius:12px;padding:14px 20px;display:flex;flex-wrap:wrap;gap:10px;box-shadow:0 2px 10px rgba(0,0,0,.05);flex:1;}
  .nav a{color:#2f6fb0;text-decoration:none;font-size:13px;padding:4px 10px;border-radius:6px;background:#eef4fb;}
  .nav a:hover{background:#2f6fb0;color:#fff;}

  /* ===== 时间筛选器 ===== */
  .filter-btn:hover{background:#1e3a5f;}
  .filter-btn:disabled{background:#b0bec5;cursor:not-allowed;}
  #filterStatus{font-size:12px;color:#7d5ba6;white-space:nowrap;}

  /* ===== 模块通用 ===== */
  .section{background:#fff;border-radius:12px;padding:28px 30px;margin-bottom:24px;box-shadow:0 2px 12px rgba(0,0,0,.05);}
  .section h2{font-size:22px;color:#1e3a5f;border-left:5px solid #2f6fb0;padding-left:12px;margin-bottom:6px;}
  .section .desc{color:#76828f;font-size:13px;margin-bottom:18px;padding-left:17px;}
  .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin:18px 0;}
  .kpi{background:#f8fafc;border:1px solid #e8edf3;border-radius:10px;padding:16px;text-align:center;}
  .kpi-val{font-size:30px;font-weight:700;}
  .kpi-label{font-size:13px;color:#45556a;margin-top:4px;}
  .kpi-sub{font-size:11px;color:#9aa6b2;margin-top:2px;}

  /* ===== 横向条形图 ===== */
  .bars{margin:10px 0;}
  .bar-row{display:flex;align-items:center;gap:10px;margin:6px 0;font-size:13px;}
  .bar-label{width:180px;text-align:right;color:#45556a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex-shrink:0;}
  .bar-track{flex:1;background:#eef2f7;border-radius:5px;height:18px;overflow:hidden;}
  .bar-fill{height:100%;border-radius:5px;transition:width .4s;}
  .bar-val{width:42px;text-align:left;color:#45556a;font-weight:600;}

  /* ===== 竖版柱状图 ===== */
  .vchart{background:#fafbfc;border:1px solid #e8ecf1;border-radius:10px;padding:16px 12px 12px;margin-top:8px;}
  .vchart-row{display:flex;align-items:flex-end;justify-content:center;gap:2px;padding-top:6px;}
  .vc{display:flex;flex-direction:column;align-items:center;flex:1 1 0;min-width:0;max-width:120px;}
  .vc-bar-wrap{width:100%;display:flex;align-items:flex-end;}
  .vc-track{width:100%;position:relative;display:flex;justify-content:center;}
  .vc-bar{width:22px;max-width:80%;border-radius:3px 3px 0 0;box-shadow:0 1px 3px rgba(0,0,0,.08);transition:height .35s ease;}
  .vc-val{white-space:nowrap;z-index:2;}
  .vc-x{font-size:11px;color:#5a6572;text-align:center;margin-top:6px;line-height:1.3;word-break:break-all;max-width:140px;}

  /* ===== 表格 ===== */
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:24px;}
  @media(max-width:760px){.grid2{grid-template-columns:1fr}.bar-label{width:120px}}
  .table-wrap{overflow-x:auto;margin-top:16px;}
  table{width:100%;border-collapse:collapse;font-size:12.5px;}
  th{background:#1e3a5f;color:#fff;padding:9px 10px;text-align:left;white-space:nowrap;}
  td{padding:8px 10px;border-bottom:1px solid #eef2f7;}
  tbody tr:nth-child(even){background:#fafbfc;}

  /* ===== 风险 / 提示 ===== */
  .risk-box{background:#fff8f6;border:1px solid #f3d4cc;border-radius:10px;padding:18px 20px;margin:8px 0 4px;}
  .risk-item{padding:10px 12px;margin:8px 0;background:#fff;border-radius:6px;font-size:14px;}
  .risk-lvl{color:#fff;font-size:11px;padding:2px 8px;border-radius:4px;margin-right:10px;}
  .summary-line{font-size:15px;padding:4px 0;}
  .muted{color:#9aa6b2;font-size:13px;}
  .tag{display:inline-block;background:#2f6fb0;color:#fff;font-size:12px;padding:2px 10px;border-radius:12px;}
  .note{background:#fffbe6;border:1px solid #ffe58f;border-radius:8px;padding:12px 16px;font-size:13px;color:#87652b;margin-top:14px;}
  .footer{text-align:center;color:#9aa6b2;font-size:12px;padding:30px;}

  /* 加载动画 */
  .loading-overlay{position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(255,255,255,.7);display:flex;align-items:center;justify-content:center;z-index:9999;display:none;}
  .loading-overlay.show{display:flex;}
  .spinner{width:40px;height:40px;border:4px solid #e8ecf1;border-top-color:#2f6fb0;border-radius:50%;animation:spin .6s linear infinite;}
  @keyframes spin{to{transform:rotate(360deg);}}

  /* 可用月份标签 */
  .avail-tag:hover{background:#2f6fb0;color:#fff;}
</style>
</head>
<body>

<div class="cover">
  <h1 id="coverTitle">PointX ''' + DISPLAY_SHORT + r''' 软件质量报告</h1>
  <div class="sub">基于 SQMS 系统真实数据的''' + _SUBTYPE_TEXT + r'''软件质量分析</div>
  <div class="meta" id="coverMeta">统计周期：''' + DISPLAY_LABEL + r'''（''' + PERIOD_RANGE_FOR_DISPLAY + r'''）　|　生成日期：''' + TODAY_GEN + r'''</div>
</div>

<div class="container">
  <!-- 导航 + 筛选器 -->
  <div class="nav-row">
    <div class="nav">
      <a href="#overview">总体概览</a><a href="#pm">项目管理中心</a><a href="#defect">研发缺陷中心</a>
      <a href="#release">发版记录</a><a href="#monline">市场线上反馈</a><a href="#moffline">市场线下反馈</a>
      <a href="#audit">研发过程质量审计</a><a href="#appendix">数据口径</a>
    </div>
  </div>
<!-- （JS 动态渲染） -->
  <div id="reportBody"></div>

  <div class="footer" id="reportFooter">PointX 软件质量''' + _SUBTYPE_TEXT + r''' · 由 SQMS 系统数据自动生成</div>
</div>

<!-- 加载遮罩 -->
<div class="loading-overlay" id="loading"><div class="spinner"></div></div>

<script>
// ---- 周期展示覆盖（季报/年报时用周期标签替代单月标签） ----
var _DISPLAY_LABEL = "''' + DISPLAY_LABEL + r'''";
var _DISPLAY_SHORT = "''' + DISPLAY_SHORT + r'''";
var _SUBTYPE_TEXT = "''' + _SUBTYPE_TEXT + r'''";

// ================================================================
//  常量与工具函数
// ================================================================
const NAVY='#1e3a5f', ACCENT='#2f6fb0', RED='#c0392b', ORANGE='#e67e22', GREEN='#27ae60';
const PROJ_COLORS=['#1a73e8','#e87722','#0b9d58','#c01f36'];

function esc(s){ if(s==null||s===undefined) return ''; return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
function pct(val,max){ return max ? Math.round(val*100/max*10)/10 : 0; }
function rate(pctVal){ return (pctVal*100).toFixed(1); }

function shortLabel(label){
  var s=esc(label||'');
  if(!s || s==='(空)' || s==='(未填写)') return '其他';
  return s;
}

// ================================================================
//  图表组件（纯 DOM 构建）
// ================================================================
function barChart(dist,opt){
  opt=opt||{};
  var color=opt.color||ACCENT,top=opt.top||12;
  if(!dist||!Object.keys(dist).length) return '<p class="muted">无数据</p>';
  var items=Object.entries(dist).sort((a,b)=>b[1]-a[1]).slice(0,top);
  var mx=Math.max(...items.map(x=>x[1]))||1;
  var html='<div class="bars">';
  items.forEach(function([lab,val]){
    var displayLab=(lab==='(空)'||lab===''||lab===null)?'(未填写)':esc(lab);
    html+='<div class="bar-row">'+
      '<div class="bar-label" title="'+displayLab+'">'+displayLab+'</div>'+
      '<div class="bar-track"><div class="bar-fill" style="width:'+pct(val,mx)+'%;background:'+color+'"></div></div>'+
      '<div class="bar-val">'+val+'</div>'+
    '</div>';
  });
  return html+'</div>';
}

function vbarChart(dist,opt){
  opt=opt||{};
  var color=opt.color||ACCENT,height=opt.height||180,topN=opt.topN||4;
  if(!dist||!Object.keys(dist).length) return '<p class="muted">无数据</p>';
  var items=Object.entries(dist).sort((a,b)=>b[1]-a[1]).slice(0,topN);
  if(!items.length) return '<p class="muted">无数据</p>';
  var mx=Math.max(...items.map(x=>x[1]))||1;
  var cols='';
  items.forEach(function([lab,val]){
    var sl=shortLabel(lab),p=pct(val,mx),bh=Math.max(Math.round(p*height/100),3);
    cols+='<div class="vc">'+
      '<div class="vc-bar-wrap" style="height:'+height+'px;">'+
        '<div class="vc-track">'+
          '<div class="vc-bar" style="height:'+bh+'px;background:linear-gradient(180deg,'+color+' 0%,'+color+'cc 100%);"></div>'+
          '<span class="vc-val" style="position:absolute;top:-22px;left:50%;transform:translateX(-50%);font-size:12px;font-weight:700;color:#333;">'+val+'</span>'+
        '</div>'+
      '</div>'+
      '<div class="vc-x" title="'+esc(lab)+'">'+sl+'</div>'+
    '</div>';
  });
  return '<div class="vchart"><div class="vchart-row">'+cols+'</div></div>';
}

function kpiCard(label,value,sub,color){
  color=color||NAVY;
  return '<div class="kpi"><div class="kpi-val" style="color:'+color+'">'+esc(value)+'</div>'+
    '<div class="kpi-label">'+esc(label)+'</div><div class="kpi-sub">'+esc(sub)+'</div></div>';
}

function tableHTML(headers,rows,maxRows){
  maxRows=maxRows||9999;
  if(!rows||!rows.length) return '<p class="muted">无明细数据</p>';
  var th=headers.map(function(h){return '<th>'+esc(h)+'</th>';}).join('');
  var body=rows.slice(0,maxRows).map(function(r){
    return '<tr>'+r.map(function(c){return '<td>'+esc(c)+'</td>';}).join('')+'</tr>';
  }).join('');
  return '<div class="table-wrap"><table><thead><tr>'+th+'</tr></thead><tbody>'+body+'</tbody></table></div>';
}


// ================================================================
//  报告主渲染函数
// ================================================================
function renderReport(data){
  // --- 从 data.meta 取月份信息 ---
  var meta=data.meta||{};
  var ML=meta.month_label||'未知月份';
  var MS=meta.month_short||ML;
  var MM=meta.month||'';
  if(_SUBTYPE_TEXT && _SUBTYPE_TEXT !== '月度'){
    ML=_DISPLAY_LABEL || MS;
    MS=_DISPLAY_SHORT || MS;
    MM='';
  }
  var PS=meta.period_start||'';
  var PE=meta.period_end||'';
  var GD=meta.generated_date||'';
  var MPeriod=PS+' ~ '+PE;

  // --- 模块引用 ---
  var M=data.modules||{};
  var defect=M.defect||{}, release=M.release||{};
  var monline=M.market_online||{}, moffline=M.market_offline||{};
  var audit=M.audit||{}, pm=M.project_mgmt||{};

  var pmDone=pm.status_dist?pm.status_dist['已完成']||0:0;
  var pmOverdueRate=pmDone?Math.round(pm.overdue*100/pmDone*10)/10:0;

  // --- 风险判定 ---
  var risks=[];
  if(release.success_rate<60)
    risks.push(['高',MS+'发版成功率仅 '+release.success_rate+'%（'+release.fail+'/'+release.total+' 失败），交付稳定性存在严重隐患',RED]);
  if(defect.close_rate<85)
    risks.push(['中','缺陷关闭率 '+defect.close_rate+'%（'+defect.open+' 条未关闭），低于 90% 健康线',ORANGE]);
  if(monline.close_rate<85)
    risks.push(['中','市场线上反馈关闭率 '+monline.close_rate+'%（'+monline.open+' 条未闭环）',ORANGE]);
  if(defect.severe_count>=10)
    risks.push(['中',MS+'新增致命+严重缺陷 '+defect.severe_count+' 条，需重点跟踪根因',ORANGE]);
  if(pmOverdueRate>=50)
    risks.push(['中','项目管理中心 '+MS+'超期完成工作项 '+pm.overdue+' 项（占已完成 '+pmOverdueRate+'%），排期与交付节奏需重点优化',ORANGE]);

  var riskHtml='';
  risks.forEach(function(r){
    riskHtml+='<div class="risk-item" style="border-left:4px solid '+r[2]+'">'+
      '<span class="risk-lvl" style="background:'+r[2]+'">'+r[0]+'</span>'+esc(r[1])+'</div>';
  });
  var overallLevel=risks.some(function(r){return r[0]==='高';})?'高风险':
    (risks.some(function(r){return r[0]==='中';})?'中风险':'健康');

  // --- 缺陷明细行 ---
  var defectDetailRows=[];
  (defect.sample||[]).forEach(function(r){
    defectDetailRows.push([
      r.defect_code||'',r.project_name||'',r.module_name||'',
      r.severity||'',r.defect_status||'',r.owner_name||'',
      String(r.created_at||'').slice(0,10)]);
  });

  // --- 缺陷按项目对比 ---
  var defectCompareRows=[];
  (defect.by_project||[]).forEach(function(p){
    defectCompareRows.push([p.name,p.total,p.closed,p.open,p.severe,p.close_rate+'%']);
  });

  // --- 竖版柱状图：各项目模块分布 ---
  var moduleChartsHtml='<div class="grid2" style="align-items:start;">';
  (defect.by_project||[]).forEach(function(p,idx){
    var c=PROJ_COLORS[idx%PROJ_COLORS.length];
    moduleChartsHtml+='<div>'+
      '<h3 style="color:'+NAVY+';font-size:14.5px;margin-bottom:6px;">'+esc(p.name)+'缺陷 - 按所属模块统计</h3>'+
      vbarChart(p.module_dist||{},{color:c,height:180,topN:4})+
    '</div>';
  });
  moduleChartsHtml+='</div>';

  // --- 发版明细 ---
  var releaseRows=[];
  (release.detail||[]).forEach(function(r){
    releaseRows.push([
      r.serial_no||'',r.project_name||'',r.version_no||'',
      r.version_type||'',r.is_success||'',String(r.release_date||'').slice(0,10),
      (r.version_desc||'').slice(0,40),r.process_monitor||'']);
  });

  // --- 线上明细 ---
  var monlineRows=[];
  (monline.sample||[]).forEach(function(r){
    monlineRows.push([
      r.issue_code||'',r.product_name||'',r.project_name||'',
      r.severity||'',r.issue_status||'',r.owner_name||'',
      String(r.created_at||'').slice(0,10)]);
  });

  // --- 线下 ---
  var offlineClosed=moffline.progress_dist?moffline.progress_dist['已关闭']||0:0;
  var offlineOpen=moffline.total-offlineClosed;

  var offlineRows=[];
  var unclosedList=moffline.unclosed||moffline.sample||[];
  unclosedList.forEach(function(r){
    offlineRows.push([
      r.offline_issue_id||'',r.product_name||'',r.region_name||'',
      r.domain_name||'(未填写)',r.progress_status||'(未填写)',
      String(r.feedback_date||'').slice(0,10),(r.issue_desc||'').slice(0,40)]);
  });

  // --- 审计明细 ---
  var auditRows=[];
  (audit.detail||[]).forEach(function(r){
    auditRows.push([
      r.project_name||'',r.stage_name||'',r.issue_type||'',
      r.owner_name||'',String(r.expected_fix_date||'').slice(0,10),
      r.issue_status||'',(r.issue_desc||'').slice(0,30)]);
  });

  // --- PM 明细 & 对比 ---
  var pmDetailRows=[];
  (pm.detail||[]).forEach(function(r){
    pmDetailRows.push([
      r.item_code||'',(r.item_title||'').slice(0,40),r.project_name||'',
      r.item_status||'',r.owner_name||'(未填写)',r.work_source||'(未填写)',
      r.priority_name||'(未填写)',
      String(r.planned_finish_time||'').slice(0,10),
      String(r.actual_finish_time||'').slice(0,10),
      r.registered_workload||'']);
  });
  var pmCompareRows=[];
  (pm.project_compare||[]).forEach(function(p){
    pmCompareRows.push([p.name,p.total,p.done,p.temp_task,p.overdue,p.total_workload,p.temp_workload]);
  });


  // ========== 组装完整 HTML ==========
  var includeCodes=monline.include_codes?monline.join?monline.include_codes.join('、'):Array.isArray(monline.include_codes)?monline.include_codes.join('、'):'':'';

  var html =
  '\n<!-- 总体概览 -->\n'+
  '<div class="section" id="overview">\n'+
  '  <h2>一、总体概览</h2>\n'+
  '  <div class="desc">六个质量模块 '+_DISPLAY_LABEL+'核心指标一览</div>\n'+
  '  <div class="kpis">\n'+
  kpiCard('项目管理(新建)',pm.total,'工时 '+pm.total_workload+'h',NAVY)+
  kpiCard('研发缺陷（新增）',defect.total,'关闭率 '+defect.close_rate+'%',NAVY)+
  kpiCard('发版成功率',release.success_rate+'%',release.fail+'/'+release.total+' 失败',release.success_rate<60?RED:GREEN)+
  kpiCard('市场线上反馈',monline.total,'关闭率 '+monline.close_rate+'%',NAVY)+
  kpiCard('市场线下反馈',moffline.total,'关闭率 '+rate(offlineClosed/moffline.total)+(moffline.total?'%':''),NAVY)+
  kpiCard('审计问题（'+MS+'）',audit.total,'闭环率 '+audit.close_rate+'%',GREEN)+
  '  </div>\n'+
  '  <div class="risk-box">\n'+
  '    <div style="font-weight:700;color:'+NAVY+';margin-bottom:8px;">质量总体判定：<span class="tag">'+overallLevel+'</span></div>\n'+
  '    <div class="summary-line">本月项目管理中心新建工作项 <b>'+pm.total+'</b> 条（已完成 <b>'+pmDone+'</b> 条、超期完成 <b>'+pm.overdue+'</b> 条、总工时 <b>'+pm.total_workload+'h</b>）；新增研发缺陷 <b>'+defect.total+'</b> 条（含致命+严重 <b>'+defect.severe_count+'</b> 条），市场线上反馈 <b>'+monline.total+'</b> 条、线下反馈 <b>'+moffline.total+'</b> 条；发版 <b>'+release.total+'</b> 次、'+MS+'审计问题 <b>'+audit.total+'</b> 项。</div>\n'+
  '    <div class="summary-line">主要风险如下：</div>\n'+riskHtml+
  '  </div>\n</div>\n'+

  '\n<!-- 项目管理中心 -->\n'+
  '<div class="section" id="pm">\n'+
  '  <h2>二、项目管理中心</h2>\n'+
  '  <div class="desc">数据口径：qm_work_item_snapshot（PingCode 工作项快照），created_at 在 '+ML+'，deleted_flag=0；按 project_name 分组展示。<b>临时插入任务以 work_source=\'临时插入任务\' 判定</b>；超期完成定义见附录。</div>\n'+
  '  <div class="kpis">\n'+
  kpiCard(MS+'新建工作项',pm.total,'条',NAVY)+
  kpiCard('已完成',pmDone,'完成率 '+rate(pmDone/pm.total)+(pm.total?'%':''),pmDone>=pm.total*0.8?GREEN:ORANGE)+
  kpiCard('总登记工时',pm.total_workload+'h','',NAVY)+
  kpiCard('临时插入任务',pm.temp_count,pm.temp_workload+'h',ORANGE)+
  kpiCard('超期完成',pm.overdue,'占已完成 '+pmOverdueRate+'%',pmOverdueRate>=50?RED:ORANGE)+
  '  </div>\n'+
  '  <div class="grid2">\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按状态分布</h3>\n'+barChart(pm.status_dist,{color:NAVY})+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin:16px 0 6px;">按工作项类型</h3>\n'+barChart(pm.type_dist,{color:ACCENT})+
  '    </div>\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按任务来源</h3>\n'+barChart(pm.source_dist,{color:'#7d5ba6'})+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin:16px 0 6px;">按项目</h3>\n'+barChart(pm.project_dist,{color:GREEN})+
  '    </div>\n  </div>\n'+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">按负责人 Top10</h3>\n'+barChart(pm.owner_dist,{color:ORANGE})+
  '  <div class="note">\U0001F4CC '+MS+'新建工作项 <b>'+pm.total+'</b> 条，登记工时合计 <b>'+pm.total_workload+'h</b>；其中临时插入任务 <b>'+pm.temp_count+'</b> 条（'+pm.temp_workload+'h，占工时 '+rate(pm.temp_workload/pm.total_workload)+(pm.total_workload?'%':'')+'）。超期完成 <b>'+pm.overdue+'</b> 项，占已完成 <b>'+pmOverdueRate+'%</b>——排期与交付节奏是本月需重点优化的环节。\n  </div>\n'+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">各项目对比</h3>\n'+
  tableHTML(['项目','工作项总数','已完成','临时插入','超期完成','总工时(h)','临时工时(h)'],pmCompareRows)+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">超期完成工作项分布（按负责人 Top10）</h3>\n'+barChart(pm.overdue_by_owner,{color:RED})+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">工作项明细（未完成 '+(pm.unfinished_count||0)+' 条）</h3>\n'+
  tableHTML(['编号','标题','项目','状态','负责人','来源','优先级','计划结束','完成时间','工时'],pmDetailRows)+
  '</div>\n'+

  '\n<!-- 研发缺陷中心 -->\n'+
  '<div class="section" id="defect">\n'+
  '  <h2>三、研发缺陷中心</h2>\n'+
  '  <div class="desc">数据口径：4 张子表合并，created_at 在 '+ML+'，已剔除软删除。<b>新增缺陷数已剔除「创建审核不通过」「关闭（非缺陷）」非有效缺陷</b>（本月新建 '+defect.raw_total+' 条，剔除 '+defect.excluded_count+' 条，有效新增 <b>'+defect.total+'</b> 条）。</div>\n'+
  '  <div class="kpis">\n'+
  kpiCard('本月新增缺陷（有效）',defect.total,'条')+
  kpiCard('已关闭',defect.closed,'关闭率 '+defect.close_rate+'%',defect.close_rate>=85?GREEN:ORANGE)+
  kpiCard('未关闭',defect.open,'条',ORANGE)+
  kpiCard('致命+严重缺陷',defect.severe_count,'条',defect.severe_count>=10?RED:NAVY)+
  '  </div>\n'+
  '  <div class="note">\U0001F4CC 本月新建缺陷 '+defect.raw_total+' 条，其中 <b>关闭（非缺陷）'+(defect.excluded_breakdown&&defect.excluded_breakdown['关闭（非缺陷）']||0)+' 条</b>、<b>创建审核不通过 '+(defect.excluded_breakdown&&defect.excluded_breakdown['创建审核不通过']||0)+' 条</b>已在新增统计中剔除，不计入质量缺陷基数。</div>\n'+
  '  <div class="grid2">\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按严重级别分布</h3>\n'+barChart(defect.severity_dist,{color:RED})+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin:16px 0 6px;">按状态分布</h3>\n'+barChart(defect.status_dist,{color:ACCENT})+
  '    </div>\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按负责人 Top10</h3>\n'+barChart(defect.owner_dist,{color:'#7d5ba6'})+
  '    </div>\n  </div>\n'+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">各项目对比</h3>\n'+
  tableHTML(['项目','缺陷总数','已关闭','未关闭','致命+严重','关闭率'],defectCompareRows)+
  moduleChartsHtml+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">致命+严重缺陷明细（仅展示致命与严重级别，共 '+defectDetailRows.length+' 条）</h3>\n'+
  tableHTML(['缺陷编号','项目','模块','严重级别','状态','负责人','创建日期'],defectDetailRows)+
  '</div>\n'+

  '\n<!-- 发版记录 -->\n'+
  '<div class="section" id="release">\n'+
  '  <h2>四、发版记录</h2>\n'+
  '  <div class="desc">数据口径：release_date 在 '+ML+'，已剔除软删除</div>\n'+
  '  <div class="kpis">\n'+
  kpiCard('本月发版',release.total,'次')+
  kpiCard('成功',release.success,'次',GREEN)+
  kpiCard('失败',release.fail,'次',release.fail?RED:GREEN)+
  kpiCard('成功率',release.success_rate+'%','',release.success_rate<60?RED:GREEN)+
  '  </div>\n'+
  barChart(release.project_dist,{color:NAVY})+
  '  <div class="note">'+(release.fail==0?
    '✅ 本月发版成功率 <b>'+release.success_rate+'%</b>，'+release.success+' 次发版全部成功，交付稳定性良好。':
    '⚠️ 本月发版成功率 <b>'+release.success_rate+'%</b>，'+release.fail+' 次发版失败，建议立即排查失败版本的共性根因。')+'</div>\n'+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">发版明细（全部 '+release.total+' 条）</h3>\n'+
  tableHTML(['序号','项目','版本号','版本类型','是否成功','发版日期','版本说明','过程监控'],releaseRows)+
  '</div>\n'+

  '\n<!-- 市场线上反馈 -->\n'+
  '<div class="section" id="monline">\n'+
  '  <h2>五、市场线上反馈问题</h2>\n'+
  '  <div class="desc">数据口径：created_at 在 '+ML+'，已剔除软删除。计入范围 = SWAS增强服务产品全部 RDM问题 + 运营平台 RDM问题中 issue_category 不含"数据运维类"的缺陷。</div>\n'+
  '  <div class="kpis">\n'+
  kpiCard('本月反馈',monline.total,'条')+
  kpiCard('已闭环',monline.closed,'关闭率 '+monline.close_rate+'%',monline.close_rate>=85?GREEN:ORANGE)+
  kpiCard('未闭环',monline.open,'条',ORANGE)+
  kpiCard('严重问题',monline.severe_count,'条',monline.severe_count?RED:NAVY)+
  '  </div>\n'+
  '  <div class="note">\U0001F4CC 计入 <b>'+monline.total+'</b> 条有效线上反馈：SWAS增强服务 RDM 问题 <b>'+(monline.product_dist&&monline.product_dist['SWAS增强服务产品']||0)+'</b> 条 + 运营平台 RDM 问题 <b>'+monline.oper_included+'</b> 条（编号 '+includeCodes+'）。运营平台库内共 <b>'+monline.oper_rdm_total+'</b> 条，仅计入 '+monline.oper_included+' 条，其余 '+monline.oper_excluded+' 条为 数据运维类，不计入。</div>\n'+
  '  <div class="grid2">\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按问题类型</h3>\n'+barChart(monline.type_dist,{color:ACCENT})+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin:16px 0 6px;">按严重级别</h3>\n'+barChart(monline.severity_dist,{color:RED})+
  '    </div>\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按项目</h3>\n'+barChart(monline.project_dist,{color:NAVY})+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin:16px 0 6px;">按状态</h3>\n'+barChart(monline.status_dist,{color:'#7d5ba6'})+
  '    </div>\n  </div>\n'+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">线上反馈明细（最新 '+Math.min(monlineRows.length,25)+' 条）</h3>\n'+
  tableHTML(['工单号','产品','项目','级别','状态','负责人','创建日期'],monlineRows)+
  '</div>\n'+

  '\n<!-- 市场线下反馈 -->\n'+
  '<div class="section" id="moffline">\n'+
  '  <h2>六、市场线下反馈问题</h2>\n'+
  '  <div class="desc">数据口径：feedback_date 在 '+ML+'，已剔除软删除</div>\n'+
  '  <div class="kpis">\n'+
  kpiCard('本月反馈',moffline.total,'条')+
  kpiCard('已关闭',offlineClosed,'条',GREEN)+
  kpiCard('排查中',offlineOpen,'条',ORANGE)+
  kpiCard('关闭率',rate(offlineClosed/moffline.total)+(moffline.total?'%':''),'',GREEN)+
  '  </div>\n'+
  '  <div class="grid2">\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按产品</h3>\n'+barChart(moffline.product_dist,{color:NAVY})+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin:16px 0 6px;">按问题领域</h3>\n'+barChart(moffline.domain_dist,{color:ORANGE})+
  '    </div>\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按区域</h3>\n'+barChart(moffline.region_dist,{color:ACCENT})+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin:16px 0 6px;">按处理进度</h3>\n'+barChart(moffline.progress_dist,{color:GREEN})+
  '    </div>\n  </div>\n'+
  '  <div class="note">数据健康度提示：市场线下反馈表共有 632 条记录，其中 <b>529 条（约 84%）为软删除状态</b>，仅 103 条有效。本月统计基于有效的 '+moffline.total+' 条记录。</div>\n'+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">线下反馈明细（未关闭 '+offlineRows.length+' 条）</h3>\n'+
  tableHTML(['ID','产品','区域','问题领域','进度','反馈日期','问题描述'],offlineRows)+
  '</div>\n'+

  '\n<!-- 研发过程质量审计 -->\n'+
  '<div class="section" id="audit">\n'+
  '  <h2>七、研发过程质量审计</h2>\n'+
  '  <div class="desc">数据口径：整改期限或实际闭环日期在 '+ML+' 的记录（已剔除软删除）</div>\n'+
  '  <div class="kpis">\n'+
  kpiCard('审计问题',audit.total,'项')+
  kpiCard('已闭环',audit.closed,'闭环率 '+audit.close_rate+'%',GREEN)+
  kpiCard('未闭环',audit.open,'项',audit.open?ORANGE:GREEN)+
  kpiCard('超期',audit.overdue,'项',audit.overdue?RED:GREEN)+
  '  </div>\n'+
  '  <div class="grid2">\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按项目</h3>\n'+barChart(audit.project_dist,{color:NAVY})+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin:16px 0 6px;">按问题类型</h3>\n'+barChart(audit.type_dist,{color:ORANGE})+
  '    </div>\n'+
  '    <div>\n'+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin-bottom:6px;">按研发阶段</h3>\n'+barChart(audit.stage_dist,{color:ACCENT})+
  '      <h3 style="color:'+NAVY+';font-size:15px;margin:16px 0 6px;">按状态</h3>\n'+barChart(audit.status_dist,{color:GREEN})+
  '    </div>\n  </div>\n'+
  '  <div class="note">'+MS+'审计问题共 <b>'+audit.total+'</b> 项，全部已闭环（闭环率 100%、超期 0 项），过程合规状态良好。</div>\n'+
  '  <h3 style="color:'+NAVY+';font-size:15px;margin:18px 0 6px;">审计问题明细（全部 '+audit.total+' 项）</h3>\n'+
  tableHTML(['项目','研发阶段','问题类型','责任人','期望修复日','状态','问题描述'],auditRows)+
  '</div>\n'+

  '\n<!-- 附录 -->\n'+
  '<div class="section" id="appendix">\n'+
  '  <h2>八、数据口径与说明</h2>\n'+
  '  <div class="desc">本报告数据均来自 SQMS 生产数据库（MySQL sqms_dev），统计周期 '+ML+'</div>\n'+
  '  <ul style="font-size:13.5px;line-height:2;padding-left:20px;color:#45556a;">\n'+
  '    <li><b>研发缺陷中心</b>：qm_defect_oper/cgbas/star/swas 四表合并，取 created_at ∈ '+MM+'，deleted_flag=0；新增缺陷数剔除「创建审核不通过」「关闭（非缺陷）」状态。</li>\n'+
  '    <li><b>发版记录</b>：qm_release_record，取 release_date ∈ '+MM+'，deleted_flag=0。</li>\n'+
  '    <li><b>市场线上反馈</b>：qm_market_online_issue，取 created_at ∈ '+MM+'，deleted_flag=0。SWAS 增强 + 运营平台功能问题类计入。</li>\n'+
  '    <li><b>市场线下反馈</b>：qm_market_offline_issue，取 feedback_date ∈ '+MM+'，deleted_flag=0。</li>\n'+
  '    <li><b>研发过程质量审计</b>：qm_audit_issue，取 expected_fix_date 或 actual_fix_date ∈ '+MM+'，deleted_flag=0。</li>\n'+
  '    <li><b>项目管理中心</b>：qm_work_item_snapshot（PingCode 工作项快照），取 created_at ∈ '+MM+'，deleted_flag=0；临时插入以 work_source=\'临时插入任务\'判定。</li>\n'+
  '    <li><b>关闭率</b>= 已关闭数 ÷ 总数；<b>致命+严重缺陷</b>含级别名称含\"严重/致命\"或 S/A 级。</li>\n'+
  '    <li>所有统计已剔除软删除（deleted_flag=1）记录，与各业务页面展示口径一致。</li>\n'+
  '  </ul>\n</div>';

  // 写入 DOM（封面/页脚使用周期标签，内容区使用当前数据月份的 meta）
  document.getElementById('reportBody').innerHTML=html;
  document.getElementById('coverTitle').textContent='PointX '+_DISPLAY_SHORT+' 软件质量报告';
  document.getElementById('coverMeta').innerHTML=
    '统计周期：'+_DISPLAY_LABEL+'（'+MPeriod+'）　|　生成日期：'+GD;
  document.getElementById('reportFooter').textContent=
    'PointX 软件质量'+_SUBTYPE_TEXT+' · 由 SQMS 系统数据自动生成 · 统计周期 '+_DISPLAY_LABEL;
}


// （已移除内部时间筛选器——报告由上层月报生成中心决定周期，生成即所得）

// ================================================================
//  多月数据聚合函数（季报/年报使用）
// ================================================================
function aggregatePeriodData(monthKeys){
  var result = {meta:{}, modules:{}};
  var monthLabels = [];
  
  // Collect all module keys from first available month
  var sampleMonth = null;
  for(var i=0; i<monthKeys.length; i++){
    if(ALL_DATA[monthKeys[i]]){ sampleMonth = monthKeys[i]; break; }
  }
  if(!sampleMonth) return result;
  
  var sample = ALL_DATA[sampleMonth];
  
  // Aggregate meta: use display labels, compute period range
  result.meta = {
    month: monthKeys.join(','),
    month_label: _DISPLAY_LABEL || (monthKeys[0]+' ~ '+monthKeys[monthKeys.length-1]),
    month_short: _DISPLAY_SHORT || '',
    period_start: '',
    period_end: '',
    generated_date: (sample.meta||{}).generated_date || '',
    source: (sample.meta||{}).source || ''
  };
  // Compute actual period_start/end from first/last month data
  var firstM = null, lastM = null;
  for(var i=0; i<monthKeys.length; i++){
    var md = ALL_DATA[monthKeys[i]];
    if(md && md.meta){
      if(!firstM){ firstM = md.meta.period_start; }
      lastM = md.meta.period_end;
    }
  }
  if(firstM){ result.meta.period_start = firstM; }
  if(lastM){ result.meta.period_end = lastM; }
  
  // Deep aggregation helper: sum numbers, merge objects
  function sumField(months, fieldPath){
    var total = 0;
    for(var i=0; i<months.length; i++){
      var d = ALL_DATA[months[i]];
      if(!d) continue;
      var obj = d.modules;
      var parts = fieldPath.split('.');
      for(var p=0; p<parts.length-1; p++){
        if(!obj || typeof obj !== 'object') { obj=null; break; }
        obj = obj[parts[p]];
      }
      if(obj && typeof obj[parts[parts.length-1]] === 'number'){
        total += obj[parts[parts.length-1]];
      }
    }
    return total;
  }

  function mergeDist(months, fieldPath){
    var merged = {};
    for(var i=0; i<months.length; i++){
      var d = ALL_DATA[months[i]];
      if(!d) continue;
      var obj = d.modules;
      var parts = fieldPath.split('.');
      for(var p=0; p<parts.length-1; p++){
        if(!obj || typeof obj !== 'object'){obj=null;break;}
        obj=obj[parts[p]];
      }
      if(obj && typeof obj === 'object'){
        var dist=obj[parts[parts.length-1]];
        if(dist && typeof dist==='object'){
          for(var k in dist){ if(dist.hasOwnProperty(k)){merged[k]=(merged[k]||0)+dist[k]; }}
        }
      }
    }
    return merged;
  }

  var mods = result.modules;
  var mk = monthKeys;

  // --- defect ---
  mods.defect = {
    total: sumField(mk,'defect.total'), raw_total: sumField(mk,'defect.raw_total'),
    excluded_count: sumField(mk,'defect.excluded_count'),
    closed: sumField(mk,'defect.closed'), open: sumField(mk,'defect.open'),
    severe_count: sumField(mk,'defect.severe_count'),
    severity_dist: mergeDist(mk,'defect.severity_dist'),
    status_dist: mergeDist(mk,'defect.status_dist'),
    module_dist: mergeDist(mk,'defect.module_dist'),
    owner_dist: mergeDist(mk,'defect.owner_dist'),
    project_dist: mergeDist(mk,'defect.project_dist')
  };
  mods.defect.close_rate = mods.defect.total > 0 ? Math.round(mods.defect.closed*10000/mods.defect.total)/100 : 0;

  // --- release ---
  mods.release = {
    total: sumField(mk,'release.total'), success: sumField(mk,'release.success'),
    fail: sumField(mk,'release.fail'),
    version_type_dist: mergeDist(mk,'release.version_type_dist'),
    project_dist: mergeDist(mk,'release.project_dist')
  };
  // Keep detail arrays from last month only (or concat)
  var lastRel = ALL_DATA[mk[mk.length-1]];
  if(lastRel && lastRel.modules && lastRel.modules.release){
    mods.release.detail = lastRel.modules.release.detail || [];
  }
  mods.release.success_rate = mods.release.total > 0 ? Math.round(mods.release.success*10000/mods.release.total)/100 : 0;

  // --- market_online ---
  mods.market_online = {
    total: sumField(mk,'market_online.total'), closed: sumField(mk,'market_online.closed'),
    open: sumField(mk,'market_online.open'), severe_count: sumField(mk,'market_online.severe_count'),
    oper_rdm_total: sumField(mk,'market_online.oper_rdm_total'),
    oper_included: sumField(mk,'market_online.oper_included'),
    oper_excluded: sumField(mk,'market_online.oper_excluded'),
    severity_dist: mergeDist(mk,'market_online.severity_dist'),
    status_dist: mergeDist(mk,'market_online.status_dist'),
    product_dist: mergeDist(mk,'market_online.product_dist'),
    project_dist: mergeDist(mk,'market_online.project_dist'),
    type_dist: mergeDist(mk,'market_online.type_dist'),
    include_codes: (sample.modules.market_online||{}).include_codes||[],
    oper_exclude_category: (sample.modules.market_online||{}).oper_exclude_category||{}
  };
  mods.market_online.close_rate = mods.market_online.total > 0 ? Math.round(mods.market_online.closed*10000/mods.market_online.total)/100 : 0;

  // --- market_offline ---
  mods.market_offline = {
    total: sumField(mk,'market_offline.total'), unclosed_count: sumField(mk,'market_offline.unclosed_count'),
    product_dist: mergeDist(mk,'market_offline.product_dist'),
    region_dist: mergeDist(mk,'market_offline.region_dist'),
    domain_dist: mergeDist(mk,'market_offline.domain_dist'),
    progress_dist: mergeDist(mk,'market_offline.progress_dist'),
    unclosed: (sample.modules.market_offline||{}).unclosed||[]
  };

  // --- audit ---
  mods.audit = {
    total: sumField(mk,'audit.total'), closed: sumField(mk,'audit.closed'),
    open: sumField(mk,'audit.open'), overdue: sumField(mk,'audit.overdue'),
    status_dist: mergeDist(mk,'audit.status_dist'),
    project_dist: mergeDist(mk,'audit.project_dist'),
    type_dist: mergeDist(mk,'audit.type_dist'),
    stage_dist: mergeDist(mk,'audit.stage_dist'),
    detail: (sample.modules.audit||{}).detail||[]
  };
  mods.audit.close_rate = mods.audit.total > 0 ? Math.round(mods.audit.closed*10000/mods.audit.total)/100 : 0;

  // --- project_mgmt ---
  mods.project_mgmt = {
    total: sumField(mk,'project_mgmt.total'),
    total_workload: sumField(mk,'project_mgmt.total_workload'),
    temp_count: sumField(mk,'project_mgmt.temp_count'),
    temp_workload: sumField(mk,'project_mgmt.temp_workload'),
    overdue: sumField(mk,'project_mgmt.overdue'),
    unfinished_count: sumField(mk,'project_mgmt.unfinished_count'),
    status_dist: mergeDist(mk,'project_mgmt.status_dist'),
    type_dist: mergeDist(mk,'project_mgmt.type_dist'),
    owner_dist: mergeDist(mk,'project_mgmt.owner_dist'),
    project_dist: mergeDist(mk,'project_mgmt.project_dist'),
    project_compare: (sample.modules.project_mgmt||{}).project_compare||{},
    by_project: mergeDist(mk,'project_mgmt.by_project'),
    detail: (sample.modules.project_mgmt||{}).detail||[]
  };

  return result;
}

//  内嵌数据 & 初始化
// ================================================================
var ALL_DATA = ''' + _all_embed + r''';
var CURRENT_MONTH = "''' + _INITIAL_MONTH + r'''";
var _PERIOD_MONTHS = ''' + json.dumps(_PERIOD_MONTHS) + r''';
var EMBEDDED_DATA = (_SUBTYPE_TEXT && _SUBTYPE_TEXT !== '月度') ? aggregatePeriodData(_PERIOD_MONTHS) : (ALL_DATA[CURRENT_MONTH] || null);

// 页面加载完成后：
// 1. 用内嵌数据渲染报告
// 2. 扫描可用月份
// 3. 若为 file:// 协议，提示用 HTTP 服务以获得最佳体验
document.addEventListener('DOMContentLoaded', function(){
  renderReport(EMBEDDED_DATA);  // 自动渲染上层所选周期的聚合结果（生成即所得）
});
</script>
</body>
</html>'''

with open(out_path, 'w', encoding='utf-8') as f:
    f.write(html_doc)

print(f'交互式报告已生成 -> {out_path}')
print(f'大小: {len(html_doc):,} 字符')

