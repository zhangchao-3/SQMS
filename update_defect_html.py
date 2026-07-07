import re

file = 'sqms-prototype.html'
with open(file, 'r', encoding='utf-8') as f:
    c = f.read()

# 1. 区块一：给四个指标卡数字和趋势加 id
c = c.replace(
    '<div class="metric-value" style="color:var(--orange);">38</div><div class="metric-trend warn">较上月 +6</div>',
    '<div class="metric-value" style="color:var(--orange);" id="dNew">38</div><div class="metric-trend warn" id="dNewTrend">较上月 +6</div>'
)
c = c.replace(
    '<div class="metric-value" style="color:var(--green);">31</div><div class="metric-trend up">关闭率 82%</div>',
    '<div class="metric-value" style="color:var(--green);" id="dClosed">31</div><div class="metric-trend up" id="dClosedTrend">关闭率 82%</div>'
)
c = c.replace(
    '<div class="metric-value" style="color:var(--red);">5</div><div class="metric-trend down">需重点清理</div>',
    '<div class="metric-value" style="color:var(--red);" id="dSevere">5</div><div class="metric-trend down" id="dSevereTrend">需重点清理</div>'
)
c = c.replace(
    '<div class="metric-value">5.8天</div><div class="metric-trend warn">接口服务偏慢</div>',
    '<div class="metric-value" id="dAvgDays">5.8天</div><div class="metric-trend warn" id="dAvgTrend">接口服务偏慢</div>'
)

# 2. 区块二：改为竖向直方图（横轴=模块，纵轴=数量）
old2 = (
    '<div class="section-header"><div class="section-title"><h3>分析区块二：缺陷所属模块分布</h3><p id="defectModuleSubtitle">展示所有项目的缺陷模块分布（横向对比），便于识别问题热点区域。</p></div><div class="page-tag">分析区块 02</div></div>\n'
    '        <!-- 横向条形图区域 -->\n'
    '        <div id="defectModuleChart" style="padding:8px 0 4px 0;"></div>\n'
    '        <!-- 模块关注结论（图表下方） -->\n'
    '        <div id="defectModuleConclusion" style="margin-top:16px; padding:14px 18px; background:#f7faff; border-radius:12px; border-left:4px solid var(--blue-2);">\n'
    '          <div style="font-weight:600;font-size:13.5px;color:var(--text);margin-bottom:8px;">📌 模块关注结论</div>\n'
    '          <ul id="defectModuleConclusionList" style="margin:0;padding-left:20px;font-size:13px;color:var(--text);line-height:1.9;"></ul>\n'
    '        </div>'
)
new2 = (
    '<div class="section-header"><div class="section-title"><h3>分析区块二：缺陷所属模块分布</h3><p id="defectModuleSubtitle">横轴 = 所属模块，纵轴 = 缺陷数量，柱状图直观对比各模块缺陷集中度。</p></div><div class="page-tag">分析区块 02</div></div>\n'
    '        <!-- 竖向直方图：横轴=所属模块，纵轴=数量 -->\n'
    '        <div id="defectHistogramWrap" style="padding:12px 0 4px 0;text-align:center;">\n'
    '          <canvas id="defectHistogram" width="680" height="280" style="max-width:100%;height:auto;background:#fff;border-radius:12px;padding:8px;"></canvas>\n'
    '        </div>\n'
    '        <!-- 模块关注结论（图表下方） -->\n'
    '        <div id="defectModuleConclusion" style="margin-top:16px; padding:14px 18px; background:#f7faff; border-radius:12px; border-left:4px solid var(--blue-2);">\n'
    '          <div style="font-weight:600;font-size:13.5px;color:var(--text);margin-bottom:8px;">📌 模块关注结论</div>\n'
    '          <ul id="defectModuleConclusionList" style="margin:0;padding-left:20px;font-size:13px;color:var(--text);line-height:1.9;"></ul>\n'
    '        </div>'
)
c = c.replace(old2, new2)

# 3. 区块三：负责人表格加 thead/tbody id，结论区加 id
old3 = (
    '<div class="section-header"><div class="section-title"><h3>分析区块三：缺陷负责人分布</h3><p>增加缺陷负责人展示，便于跟踪当前责任归属和处理压力。</p></div><div class="page-tag">分析区块 03</div></div>\n'
    '        <div class="layout-2">\n'
    '          <div class="subpanel">\n'
    '            <h4>负责人缺陷在手量</h4>\n'
    '            <table class="table">\n'
    '              <tr><th>缺陷负责人</th><th>负责项目</th><th>在手缺陷</th><th>严重缺陷</th><th>平均关闭时长</th></tr>\n'
    '              <tr><td>李工</td><td>运营平台</td><td>9</td><td>2</td><td>6.4天</td></tr>\n'
    '              <tr><td>王工</td><td>CGBAS</td><td>8</td><td>1</td><td>5.9天</td></tr>\n'
    '              <tr><td>张工</td><td>PointSky</td><td>6</td><td>1</td><td>4.2天</td></tr>\n'
    '            </table>\n'
    '          </div>\n'
    '          <div class="subpanel">\n'
    '            <h4>负责人关注结论</h4>\n'
    '            <ul>\n'
    '              <li>李工当前在手缺陷最多，重点集中在接口服务</li>\n'
    '              <li>王工负责的 CGBAS 缺陷关闭节奏需持续跟踪</li>\n'
    '              <li>张工负责的 PointSky 缺陷处理较稳定</li>\n'
    '            </ul>\n'
    '          </div>\n'
    '        </div>'
)
new3 = (
    '<div class="section-header"><div class="section-title"><h3>分析区块三：缺陷负责人分布</h3><p>增加缺陷负责人展示，便于跟踪当前责任归属和处理压力。</p></div><div class="page-tag">分析区块 03</div></div>\n'
    '        <div class="layout-2">\n'
    '          <div class="subpanel">\n'
    '            <h4>负责人缺陷在手量</h4>\n'
    '            <table class="table" id="defectOwnerTable">\n'
    '              <thead><tr><th>缺陷负责人</th><th>负责项目</th><th>在手缺陷</th><th>严重缺陷</th><th>平均关闭时长</th></tr></thead>\n'
    '              <tbody id="defectOwnerBody"></tbody>\n'
    '            </table>\n'
    '          </div>\n'
    '          <div class="subpanel">\n'
    '            <h4>负责人关注结论</h4>\n'
    '            <ul id="defectOwnerConclusion">\n'
    '              <li>李工当前在手缺陷最多，重点集中在接口服务</li>\n'
    '              <li>王工负责的 CGBAS 缺陷关闭节奏需持续跟踪</li>\n'
    '              <li>张工负责的 PointSky 缺陷处理较稳定</li>\n'
    '            </ul>\n'
    '          </div>\n'
    '        </div>'
)
c = c.replace(old3, new3)

# 4. 区块四：缺陷明细表格加 thead/tbody id
old4 = (
    '<div class="section-header"><div class="section-title"><h3>分析区块四：缺陷明细</h3><p>明细字段对齐 PingCode 缺陷模块，补充缺陷所属模块和缺陷负责人展示。</p></div><div class="page-tag">分析区块 04</div></div>\n'
    '        <table class="table">\n'
    '          <tr><th>缺陷单号</th><th>标题</th><th>所属项目</th><th>缺陷所属模块</th><th>缺陷负责人</th><th>严重性</th><th>状态</th><th>创建时间</th><th>关闭时间</th><th>数据来源</th></tr>\n'
    '          <tr><td>PG-10288</td><td>接口兼容问题导致回滚</td><td>运营平台</td><td>接口服务</td><td>李工</td><td><span class="chip red">S1</span></td><td><span class="chip blue">待验证</span></td><td>2026-05-18 16:40</td><td>2026-05-28 19:15</td><td><span class="chip blue">PingCode缺陷模块</span></td></tr>\n'
    '          <tr><td>PG-10302</td><td>报表导出偶发乱码</td><td>PointNet</td><td>报表导出</td><td>周工</td><td><span class="chip orange">S2</span></td><td><span class="chip green">已关闭</span></td><td>2026-05-20 09:10</td><td>2026-05-22 14:03</td><td><span class="chip blue">PingCode缺陷模块</span></td></tr>\n'
    '          <tr><td>PG-10337</td><td>权限切换后菜单缓存未刷新</td><td>PointSky</td><td>权限中心</td><td>张工</td><td><span class="chip orange">S2</span></td><td><span class="chip green">已关闭</span></td><td>2026-05-26 11:27</td><td>2026-05-27 18:41</td><td><span class="chip blue">PingCode缺陷模块</span></td></tr>\n'
    '        </table>'
)
new4 = (
    '<div class="section-header"><div class="section-title"><h3>分析区块四：缺陷明细</h3><p>明细字段对齐 PingCode 缺陷模块，补充缺陷所属模块和缺陷负责人展示。</p></div><div class="page-tag">分析区块 04</div></div>\n'
    '        <table class="table" id="defectDetailTable">\n'
    '          <thead><tr><th>缺陷单号</th><th>标题</th><th>所属项目</th><th>缺陷所属模块</th><th>缺陷负责人</th><th>严重性</th><th>状态</th><th>创建时间</th><th>关闭时间</th><th>数据来源</th></tr></thead>\n'
    '          <tbody id="defectDetailBody"></tbody>\n'
    '        </table>'
)
c = c.replace(old4, new4)

with open(file, 'w', encoding='utf-8') as f:
    f.write(c)

print('HTML updated successfully')

# 验证
checks = [
    'id="dNew"', 'id="dClosed"', 'id="dSevere"', 'id="dAvgDays"',
    'id="defectHistogram"', 'id="defectOwnerBody"', 'id="defectDetailBody"',
    'id="defectOwnerConclusion"',
]
for s in checks:
    print('  OK' if s in c else '  MISSING: ' + s)
