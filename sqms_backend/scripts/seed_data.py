"""种子数据填充脚本 — 为发版记录、研发缺陷、工作项快照表写入示例数据。

用法：python scripts/seed_data.py
依赖：需在 sqms_backend 目录下运行，项目 venv 已安装依赖。
"""

import sys
from datetime import date, datetime, timedelta
from pathlib import Path

# 确保项目根目录在 sys.path 中
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.release import QmReleaseRecord
from app.models.defect import QmDefectOper, QmDefectCgbas, QmDefectStar, QmDefectSwas
from app.models.project import QmWorkItemSnapshot


def seed_release_records(db: Session) -> int:
    """写入发版记录种子数据。"""

    existing = db.query(QmReleaseRecord).count()
    if existing > 0:
        print(f"  [SKIP] qm_release_record 已有 {existing} 条数据，跳过")
        return 0

    records = [
        # --- PointSky ---
        ("产品发布", "PointSky", "v1.0.0", "PointSky 航测平台首次正式发布，包含航测基础功能", "正式版", date(2026, 1, 15), "成功", "通过"),
        ("产品发布", "PointSky", "v1.1.0", "新增三维重建模块，优化航线规划算法", "正式版", date(2026, 3, 22), "成功", "通过"),
        ("产品发布", "PointSky", "v1.1.1", "修复航测数据导出偶发崩溃问题", "hotfix版", date(2026, 4, 8), "成功", "通过"),
        ("产品发布", "PointSky", "v1.2.0", "新增多光谱影像分析、AI 地物识别功能", "正式版", date(2026, 6, 5), "成功", "通过"),

        # --- PointNet ---
        ("产品发布", "PointNet", "v2.0.0", "设备接入模块重构，支持 TCP/UDP 双协议", "正式版", date(2026, 2, 20), "成功", "通过"),
        ("产品发布", "PointNet", "v2.0.1", "修复网络断连后设备状态不同步问题", "hotfix版", date(2026, 3, 10), "成功", "通过"),
        ("产品发布", "PointNet", "v2.1.0", "新增 MQTT 协议适配，支持边缘计算节点", "正式版", date(2026, 5, 18), "成功", "通过"),
        ("产品发布", "PointNet", "v2.1.1", "修复并发连接数过高时内存泄漏", "hotfix版", date(2026, 5, 28), "失败", "不通过"),

        # --- CGBAS ---
        ("产品发布", "CGBAS", "v3.0.0", "CGBAS 版本管理系统上线，支持版本追溯", "正式版", date(2026, 1, 28), "成功", "通过"),
        ("产品发布", "CGBAS", "v3.1.0", "新增版本对比与差异分析功能", "正式版", date(2026, 4, 12), "成功", "通过"),
        ("产品发布", "CGBAS", "v3.1.1", "修复历史版本回溯时数据丢失", "hotfix版", date(2026, 5, 6), "成功", "通过"),
        ("产品发布", "CGBAS", "v3.2.0", "新增自动化测试报告关联与版本质量评分", "正式版", date(2026, 6, 10), "成功", "通过"),

        # --- 运营平台 ---
        ("业务优化", "运营平台", "v1.0.0", "运营平台首次上线，包含基础数据看板", "正式版", date(2026, 2, 5), "成功", "通过"),
        ("业务优化", "运营平台", "v1.1.0", "新增自定义报表、数据导出功能", "正式版", date(2026, 3, 18), "成功", "通过"),
        ("业务优化", "运营平台", "v1.1.1", "修复大数据量导出超时问题", "hotfix版", date(2026, 4, 25), "成功", "通过"),
        ("业务优化", "运营平台", "v1.2.0", "新增审计日志与操作追溯，数据权限细化", "正式版", date(2026, 6, 2), "成功", "通过"),
    ]

    for i, (biz_type, proj, ver, desc, vtype, rdate, success, monitor) in enumerate(records, 1):
        record = QmReleaseRecord(
            serial_no=i,
            business_type=biz_type,
            project_name=proj,
            version_no=ver,
            version_desc=desc,
            version_type=vtype,
            release_date=rdate,
            is_success=success,
            process_monitor=monitor,
            created_by="seed_data",
            updated_by="seed_data",
        )
        db.add(record)

    db.commit()
    print(f"  [OK] qm_release_record 写入 {len(records)} 条记录")
    return len(records)


def seed_defects(db: Session) -> int:
    """写入研发缺陷种子数据。"""

    from app.models.defect_groups import get_model_by_group, _PROJECT_NAME_TO_GROUP
    
    # 检查所有缺陷表是否已有数据
    total_existing = 0
    for group in ['oper', 'cgbas', 'star', 'swas']:
        model = get_model_by_group(group)
        if model:
            total_existing += db.query(model).count()
    
    if total_existing > 0:
        print(f"  [SKIP] 缺陷表已有 {total_existing} 条数据，跳过")
        return 0

    defects = [
        # 运营平台缺陷
        ("BUG-OPS-001", "大数据量导出按钮点击无响应", "运营平台", "运营平台", "数据导出", "张三", "S2", "已关闭", datetime(2026, 2, 20, 9, 0), datetime(2026, 2, 24, 17, 0), "前端未做异步导出，同步阻塞主线程", "Synchronous XHR replaced"),
        ("BUG-OPS-002", "自定义报表筛选条件AND/OR逻辑错误", "运营平台", "运营平台", "报表引擎", "李四", "S1", "已关闭", datetime(2026, 3, 8, 13, 0), datetime(2026, 3, 11, 10, 0), "条件树解析时AND/OR优先级错误", "缺少括号分组逻辑"),
        ("BUG-OPS-003", "审计日志查询跨天时区偏移1小时", "运营平台", "运营平台", "审计日志", "王五", "S3", "已关闭", datetime(2026, 4, 15, 10, 0), datetime(2026, 4, 16, 14, 0), "MySQL时区设置与业务服务器不一致", None),
        ("BUG-OPS-004", "权限变更后缓存未失效导致越权", "运营平台", "运营平台", "权限管理", "赵六", "S1", "已关闭", datetime(2026, 5, 2, 9, 0), datetime(2026, 5, 2, 18, 0), "Redis权限缓存TTL未与数据库同步刷新", "角色变更未触发缓存键删除"),
        ("BUG-OPS-005", "看板图表在Safari浏览器渲染错位", "运营平台", "运营平台", "数据看板", "张三", "S4", "进行中", datetime(2026, 6, 8, 11, 0), None, "CSS Grid兼容性问题", None),

        # CGBAS缺陷
        ("BUG-CGBAS-001", "版本对比页面大文件差异计算超时", "CGBAS商业版", "CGBAS商业版", "版本对比", "王五", "S2", "已关闭", datetime(2026, 2, 8, 10, 0), datetime(2026, 2, 12, 15, 0), "diff算法未做分块处理导致O(n^2)", "全量diff不适用于10MB+文件"),
        ("BUG-CGBAS-002", "历史版本回溯时二进制文件损坏", "CGBAS商业版", "CGBAS商业版", "版本回溯", "张三", "S1", "已关闭", datetime(2026, 3, 15, 14, 0), datetime(2026, 3, 18, 16, 0), "二进制文件存储时编码转换错误", "未以二进制模式写入文件"),
        ("BUG-CGBAS-003", "并发提交版本时唯一索引冲突", "CGBAS商业版", "CGBAS商业版", "版本管理", "李四", "S3", "已关闭", datetime(2026, 4, 10, 9, 0), datetime(2026, 4, 11, 10, 0), "无乐观锁，并发写导致重复版本号", None),
        ("BUG-CGBAS-004", "版本质量评分加权计算不准确", "CGBAS商业版", "CGBAS商业版", "质量评分", "赵六", "S3", "进行中", datetime(2026, 5, 22, 11, 0), None, "权重配置表缺少默认值", None),
        ("BUG-CGBAS-005", "自动化测试报告解析失败率约3%", "CGBAS商业版", "CGBAS商业版", "测试关联", "王五", "S2", "进行中", datetime(2026, 6, 5, 8, 0), None, "XML解析器未处理非标准格式", None),

        # SWAS星基缺陷
        ("BUG-SWAS-001", "三维模型加载卡顿导致页面无响应", "SWAS星基项目-新", "SWAS星基项目-新", "三维重建", "张三", "S1", "已关闭", datetime(2026, 1, 10, 9, 0), datetime(2026, 1, 14, 17, 0), "模型LOD级别切换时CPU占用100%", "未做LOD分帧加载优化"),
        ("BUG-SWAS-002", "航线规划导出KML坐标偏移", "SWAS星基项目-新", "SWAS星基项目-新", "航线规划", "李四", "S2", "已关闭", datetime(2026, 2, 5, 10, 0), datetime(2026, 2, 8, 11, 0), "GCJ02/WGS84坐标转换参数未对齐", "坐标系转换配置遗漏"),
        ("BUG-SWAS-003", "正射影像拼接边缘有明显色差", "SWAS星基项目-新", "SWAS星基项目-新", "影像处理", "王五", "S2", "已关闭", datetime(2026, 2, 20, 14, 0), datetime(2026, 2, 25, 16, 0), "色差校正算法未覆盖拼接边界", "拼接边缘未触发色彩均衡"),
        ("BUG-SWAS-004", "多光谱影像NDVI计算值异常偏高", "SWAS星基项目-新", "SWAS星基项目-新", "影像处理", "张三", "S2", "进行中", datetime(2026, 5, 15, 9, 0), None, "特定波段定标系数引用错误", "定标文件更新后未同步参数"),
        ("BUG-SWAS-005", "任务列表翻页后筛选条件丢失", "SWAS星基项目-新", "SWAS星基项目-新", "任务管理", "赵六", "S3", "进行中", datetime(2026, 6, 1, 10, 0), None, "前端分页参数未与筛选条件联带", None),

        # SWAS自运营维护缺陷
        ("BUG-SWAS-006", "TCP长连接持续48小时后自动断开", "SWAS自运营维护项目", "SWAS自运营维护项目", "设备接入", "张三", "S1", "已关闭", datetime(2026, 1, 15, 8, 0), datetime(2026, 1, 20, 18, 0), "TCP keepalive 配置缺失", "未设置SO_KEEPALIVE"),
        ("BUG-SWAS-007", "UDP丢包率超过5%时设备状态误报离线", "SWAS自运营维护项目", "SWAS自运营维护项目", "设备接入", "李四", "S2", "已关闭", datetime(2026, 2, 12, 11, 0), datetime(2026, 2, 18, 14, 0), "心跳超时阈值未适配弱网环境", "阈值一刀切未分场景配置"),
        ("BUG-SWAS-008", "MQTT断线重连后订阅Topic丢失", "SWAS自运营维护项目", "SWAS自运营维护项目", "MQTT适配", "王五", "S1", "已关闭", datetime(2026, 3, 5, 9, 0), datetime(2026, 3, 8, 17, 0), "重连时未重新订阅持久化Topic", "cleanSession参数设置错误"),
        ("BUG-SWAS-009", "并发1000+设备时CPU使用率持续90%+", "SWAS自运营维护项目", "SWAS自运营维护项目", "设备接入", "张三", "S1", "已关闭", datetime(2026, 4, 20, 13, 0), datetime(2026, 4, 28, 10, 0), "线程池配置过小导致任务排队", "默认线程数为CPU核数"),
        ("BUG-SWAS-010", "设备配置下发偶发超时未回滚", "SWAS自运营维护项目", "SWAS自运营维护项目", "设备管理", "赵六", "S2", "进行中", datetime(2026, 5, 10, 15, 0), None, "下发超时后未触发配置回滚", None),
    ]

    count = 0
    for defect in defects:
        project_name = defect[2]
        group = _PROJECT_NAME_TO_GROUP.get(project_name)
        if not group:
            print(f"  [WARN] 项目 '{project_name}' 不在分组映射中，跳过")
            continue
        
        model = get_model_by_group(group)
        if not model:
            continue
        
        db.add(model(
            defect_code=defect[0],
            title=defect[1],
            project_name=defect[2],
            product_name=defect[3],
            module_name=defect[4],
            owner_name=defect[5],
            severity=defect[6],
            defect_status=defect[7],
            created_at=defect[8],
            closed_at=defect[9],
            description=defect[10],
            root_cause=defect[11],
            source_system="PingCode",
        ))
        count += 1

    db.commit()
    print(f"  [OK] 缺陷写入 {count} 条记录")
    return count


def seed_work_items(db: Session) -> int:
    """写入工作项快照种子数据。按 product_name 关联已有项目的 project_id。"""

    existing = db.query(QmWorkItemSnapshot).count()
    if existing > 0:
        print(f"  [SKIP] qm_work_item_snapshot 已有 {existing} 条数据，跳过")
        return 0

    # 按 product_name 映射 project_id 和完整 project_name
    from app.models.project import QmProject
    products = {
        p.product_name: {"id": p.project_id, "full_name": p.project_name}
        for p in db.query(QmProject).all()
    }
    print(f"  [INFO] 产品映射: {products}")

    now = datetime(2026, 6, 12, 10, 0, 0)
    work_items = [
        # --- PointSky (project_id from DB) ---
        ("PointSky", "需求开发", "需求", "航测任务创建与管理", "已完成", "张三", now - timedelta(days=60), now - timedelta(days=35)),
        ("PointSky", "需求开发", "需求", "三维点云可视化", "已完成", "李四", now - timedelta(days=55), now - timedelta(days=30)),
        ("PointSky", "需求开发", "需求", "多光谱影像分析", "进行中", "王五", now - timedelta(days=30), now + timedelta(days=10)),
        ("PointSky", "需求开发", "需求", "AI地物识别引擎", "进行中", "张三", now - timedelta(days=20), now + timedelta(days=20)),
        ("PointSky", "缺陷修复", "缺陷", "三维模型加载卡顿修复", "已完成", "李四", now - timedelta(days=25), now - timedelta(days=20)),
        ("PointSky", "缺陷修复", "任务", "航线规划算法调优", "已完成", "赵六", now - timedelta(days=45), now - timedelta(days=38)),
        ("PointSky", "需求开发", "任务", "Web端UI适配平板设备", "进行中", "赵六", now - timedelta(days=15), now + timedelta(days=5)),
        ("PointSky", "需求开发", "需求", "航测报告自动生成", "待开始", "王五", now + timedelta(days=5), now + timedelta(days=35)),
        ("PointSky", "需求开发", "缺陷", "NDVI计算异常修复(临时)", "进行中", "张三", now - timedelta(days=5), now + timedelta(days=2)),

        # --- PointNet (project_id from DB) ---
        ("PointNet", "缺陷修复", "缺陷", "TCP长连接断开修复", "已完成", "张三", now - timedelta(days=55), now - timedelta(days=50)),
        ("PointNet", "缺陷修复", "缺陷", "MQTT重连订阅丢失修复", "已完成", "王五", now - timedelta(days=50), now - timedelta(days=47)),
        ("PointNet", "需求开发", "需求", "UDP协议栈升级", "已完成", "李四", now - timedelta(days=40), now - timedelta(days=25)),
        ("PointNet", "需求开发", "需求", "边缘计算节点管理", "进行中", "张三", now - timedelta(days=25), now + timedelta(days=10)),
        ("PointNet", "需求开发", "任务", "设备OTA升级平台", "进行中", "赵六", now - timedelta(days=18), now + timedelta(days=8)),
        ("PointNet", "缺陷修复", "缺陷", "并发连接内存泄漏修复", "进行中", "李四", now - timedelta(days=10), now + timedelta(days=3)),
        ("PointNet", "需求开发", "需求", "设备配置模板管理", "待开始", "王五", now + timedelta(days=3), now + timedelta(days=25)),

        # --- CGBAS (project_id from DB) ---
        ("CGBAS", "版本准备", "需求", "版本对比功能开发", "已完成", "王五", now - timedelta(days=50), now - timedelta(days=40)),
        ("CGBAS", "版本准备", "需求", "版本回溯引擎", "已完成", "张三", now - timedelta(days=45), now - timedelta(days=38)),
        ("CGBAS", "版本准备", "缺陷", "二进制文件损坏修复", "已完成", "张三", now - timedelta(days=35), now - timedelta(days=33)),
        ("CGBAS", "版本准备", "需求", "版本质量评分模型", "进行中", "赵六", now - timedelta(days=20), now + timedelta(days=7)),
        ("CGBAS", "版本准备", "任务", "测试报告解析适配", "进行中", "王五", now - timedelta(days=12), now + timedelta(days=5)),
        ("CGBAS", "版本准备", "需求", "版本发布工作流引擎", "待开始", "李四", now + timedelta(days=2), now + timedelta(days=30)),
        ("CGBAS", "版本准备", "缺陷", "并发提交版本号冲突修复", "已关闭", "李四", now - timedelta(days=40), now - timedelta(days=39)),

        # --- 运营平台 (project_id from DB) ---
        ("运营平台", "审计整改", "需求", "自定义报表引擎", "已完成", "张三", now - timedelta(days=55), now - timedelta(days=45)),
        ("运营平台", "审计整改", "需求", "数据导出异步化改造", "已完成", "张三", now - timedelta(days=48), now - timedelta(days=43)),
        ("运营平台", "审计整改", "缺陷", "导出超时修复", "已完成", "李四", now - timedelta(days=42), now - timedelta(days=40)),
        ("运营平台", "审计整改", "需求", "审计日志可视化", "已完成", "王五", now - timedelta(days=38), now - timedelta(days=30)),
        ("运营平台", "审计整改", "缺陷", "权限缓存越权修复", "已完成", "赵六", now - timedelta(days=28), now - timedelta(days=27)),
        ("运营平台", "审计整改", "任务", "跨部门协作看板", "进行中", "李四", now - timedelta(days=15), now + timedelta(days=10)),
        ("运营平台", "审计整改", "需求", "操作追溯链可视化", "进行中", "王五", now - timedelta(days=10), now + timedelta(days=12)),
        ("运营平台", "审计整改", "缺陷", "Safari图表渲染修复", "进行中", "张三", now - timedelta(days=3), now + timedelta(days=2)),
        ("运营平台", "审计整改", "任务", "数据权限粒度细化", "待开始", "赵六", now + timedelta(days=7), now + timedelta(days=28)),
    ]

    for item in work_items:
        proj_name, folder, item_type, title, status, owner, planned, actual = item
        prod = products.get(proj_name)
        if prod is None:
            print(f"  [WARN] 未找到产品 '{proj_name}'，跳过工作项: {title}")
            continue

        db.add(QmWorkItemSnapshot(
            project_id=prod["id"],
            project_name=prod["full_name"],
            folder_name=folder,
            item_type=item_type,
            item_title=title,
            item_status=status,
            owner_name=owner,
            planned_finish_time=planned,
            actual_finish_time=actual if status in ("已完成", "已关闭") else None,
            is_temp_task=0,
            source_system="PingCode",
        ))

    db.commit()
    print(f"  [OK] qm_work_item_snapshot 写入 {len(work_items)} 条记录")
    return len(work_items)


def main():
    print("=== SQMS 种子数据填充 ===")
    db = SessionLocal()
    try:
        n1 = seed_release_records(db)
        n2 = seed_defects(db)
        n3 = seed_work_items(db)
        print(f"\n=== 完成: 发版 {n1} + 缺陷 {n2} + 工作项 {n3} ===")
    except Exception as e:
        db.rollback()
        print(f"\n[ERROR] {e}", file=sys.stderr)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
