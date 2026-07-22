-- SQMS 开发库初始化脚本
-- 目标：按 SOP 第7章先落数据库基础能力，覆盖账号权限、项目、缺陷、发版、市场问题、审计、模板、月报任务等核心表。
-- 执行方式：mysql -h127.0.0.1 -P3306 -uroot -p123456 < sql/init.sql

CREATE DATABASE IF NOT EXISTS sqms_dev DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE sqms_dev;

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE TABLE IF NOT EXISTS sys_role (
    role_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '角色ID',
    role_code VARCHAR(50) NOT NULL COMMENT '角色编码',
    role_name VARCHAR(50) NOT NULL COMMENT '角色名称',
    role_desc VARCHAR(255) DEFAULT NULL COMMENT '角色说明',
    enabled_flag TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY uk_sys_role_code (role_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统角色表';

CREATE TABLE IF NOT EXISTS sys_user (
    user_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '用户ID',
    user_name VARCHAR(50) NOT NULL COMMENT '用户姓名',
    login_account VARCHAR(50) NOT NULL COMMENT '登录账号',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码摘要',
    role_code VARCHAR(50) NOT NULL COMMENT '当前主角色编码',
    role_name VARCHAR(50) NOT NULL COMMENT '当前主角色名称',
    account_status VARCHAR(20) NOT NULL DEFAULT 'ENABLED' COMMENT '账号状态',
    mobile VARCHAR(20) DEFAULT NULL COMMENT '手机号',
    email VARCHAR(100) DEFAULT NULL COMMENT '邮箱',
    dept_name VARCHAR(100) DEFAULT NULL COMMENT '所属部门',
    product_line VARCHAR(100) DEFAULT NULL COMMENT '所属产品线',
    last_login_time DATETIME DEFAULT NULL COMMENT '最近登录时间',
    last_login_ip VARCHAR(50) DEFAULT NULL COMMENT '最近登录IP',
    fail_count INT NOT NULL DEFAULT 0 COMMENT '连续失败次数',
    lock_until DATETIME DEFAULT NULL COMMENT '锁定截止时间',
    first_login_flag TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否首次登录',
    remark VARCHAR(500) DEFAULT NULL COMMENT '备注',
    created_by VARCHAR(50) DEFAULT 'system' COMMENT '创建人',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_by VARCHAR(50) DEFAULT 'system' COMMENT '修改人',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '修改时间',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    UNIQUE KEY uk_sys_user_login_account (login_account),
    KEY idx_sys_user_role_code (role_code),
    KEY idx_sys_user_account_status (account_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统用户表';

CREATE TABLE IF NOT EXISTS sys_permission (
    permission_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '权限ID',
    permission_type VARCHAR(30) NOT NULL COMMENT '权限类型',
    permission_code VARCHAR(50) NOT NULL COMMENT '权限编码',
    permission_name VARCHAR(100) NOT NULL COMMENT '权限名称',
    permission_desc VARCHAR(255) DEFAULT NULL COMMENT '权限说明',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    UNIQUE KEY uk_sys_permission_code (permission_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统权限表';

CREATE TABLE IF NOT EXISTS sys_role_permission (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
    role_id BIGINT NOT NULL COMMENT '角色ID',
    permission_code VARCHAR(50) NOT NULL COMMENT '权限编码',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    UNIQUE KEY uk_role_permission (role_id, permission_code),
    CONSTRAINT fk_role_permission_role FOREIGN KEY (role_id) REFERENCES sys_role(role_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色权限关系表';

CREATE TABLE IF NOT EXISTS sys_login_log (
    log_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '日志ID',
    user_id BIGINT DEFAULT NULL COMMENT '用户ID',
    login_account VARCHAR(50) NOT NULL COMMENT '登录账号',
    login_result VARCHAR(20) NOT NULL COMMENT '登录结果',
    fail_reason VARCHAR(255) DEFAULT NULL COMMENT '失败原因',
    login_ip VARCHAR(50) DEFAULT NULL COMMENT '登录IP',
    client_info VARCHAR(255) DEFAULT NULL COMMENT '终端标识',
    login_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '登录时间',
    captcha_pass_flag TINYINT(1) DEFAULT NULL COMMENT '验证码是否通过',
    remark VARCHAR(255) DEFAULT NULL COMMENT '备注',
    KEY idx_login_log_account_time (login_account, login_time),
    KEY idx_login_log_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='登录日志表';

CREATE TABLE IF NOT EXISTS sys_captcha_record (
    captcha_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '记录ID',
    captcha_code VARCHAR(10) NOT NULL COMMENT '验证码值',
    session_id VARCHAR(100) NOT NULL COMMENT '关联会话ID',
    expire_time DATETIME NOT NULL COMMENT '失效时间',
    used_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否已使用',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    KEY idx_captcha_session_id (session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='验证码记录表';

CREATE TABLE IF NOT EXISTS qm_project (
    project_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '项目ID',
    project_code VARCHAR(50) NOT NULL COMMENT '项目编码',
    project_name VARCHAR(100) NOT NULL COMMENT '项目名称',
    product_name VARCHAR(100) NOT NULL COMMENT '所属产品',
    folder_name VARCHAR(100) DEFAULT NULL COMMENT '文件夹',
    project_status VARCHAR(30) NOT NULL DEFAULT 'IN_PROGRESS' COMMENT '项目状态',
    owner_name VARCHAR(50) DEFAULT NULL COMMENT '负责人',
    start_date DATE DEFAULT NULL COMMENT '开始日期',
    planned_end_date DATE DEFAULT NULL COMMENT '计划完成日期',
    actual_end_date DATE DEFAULT NULL COMMENT '实际完成日期',
    risk_level VARCHAR(20) DEFAULT 'MEDIUM' COMMENT '风险等级',
    summary VARCHAR(500) DEFAULT NULL COMMENT '项目概述',
    created_by VARCHAR(50) DEFAULT 'system' COMMENT '创建人',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_by VARCHAR(50) DEFAULT 'system' COMMENT '修改人',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '修改时间',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    UNIQUE KEY uk_qm_project_code (project_code),
    KEY idx_qm_project_name (project_name),
    KEY idx_qm_project_status (project_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目主表';

CREATE TABLE IF NOT EXISTS qm_work_item_snapshot (
    item_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '工作项ID',
    project_id BIGINT NOT NULL COMMENT '项目ID',
    project_name VARCHAR(100) NOT NULL COMMENT '项目名称快照',
    folder_name VARCHAR(100) DEFAULT NULL COMMENT '文件夹',
    item_type VARCHAR(30) NOT NULL COMMENT '工作项类型',
    item_title VARCHAR(200) NOT NULL COMMENT '工作项标题',
    item_status VARCHAR(30) NOT NULL COMMENT '状态',
    owner_name VARCHAR(50) DEFAULT NULL COMMENT '负责人',
    planned_finish_time DATETIME DEFAULT NULL COMMENT '计划完成时间',
    actual_finish_time DATETIME DEFAULT NULL COMMENT '实际完成时间',
    is_temp_task TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否临时插入任务',
    progress_desc VARCHAR(500) DEFAULT NULL COMMENT '进展说明',
    risk_desc VARCHAR(500) DEFAULT NULL COMMENT '风险提示',
    source_system VARCHAR(50) DEFAULT 'PingCode' COMMENT '来源系统',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    KEY idx_work_item_project_id (project_id),
    KEY idx_work_item_status (item_status),
    KEY idx_work_item_type (item_type),
    CONSTRAINT fk_work_item_project FOREIGN KEY (project_id) REFERENCES qm_project(project_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目工作项快照表';

CREATE TABLE IF NOT EXISTS qm_defect (
    defect_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '缺陷ID',
    defect_code VARCHAR(50) NOT NULL COMMENT '缺陷单号',
    title VARCHAR(200) NOT NULL COMMENT '缺陷标题',
    project_name VARCHAR(100) NOT NULL COMMENT '所属项目',
    product_name VARCHAR(100) NOT NULL COMMENT '所属产品',
    module_name VARCHAR(100) NOT NULL COMMENT '所属模块',
    owner_name VARCHAR(50) DEFAULT NULL COMMENT '缺陷负责人',
    severity VARCHAR(20) NOT NULL COMMENT '严重性',
    defect_status VARCHAR(30) NOT NULL COMMENT '状态',
    source_system VARCHAR(50) DEFAULT 'PingCode' COMMENT '数据来源',
    created_at DATETIME NOT NULL COMMENT '创建时间',
    closed_at DATETIME DEFAULT NULL COMMENT '关闭时间',
    description TEXT DEFAULT NULL COMMENT '缺陷描述',
    root_cause VARCHAR(500) DEFAULT NULL COMMENT '根因说明',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    UNIQUE KEY uk_qm_defect_code (defect_code),
    KEY idx_qm_defect_project (project_name),
    KEY idx_qm_defect_owner (owner_name),
    KEY idx_qm_defect_status (defect_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='研发缺陷表';

CREATE TABLE IF NOT EXISTS qm_release_record (
    release_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '发版ID',
    serial_no INT DEFAULT NULL COMMENT '序号',
    business_type VARCHAR(50) NOT NULL COMMENT '业务类型',
    project_name VARCHAR(100) NOT NULL COMMENT '项目名称',
    version_no VARCHAR(50) NOT NULL COMMENT '版本号',
    version_desc VARCHAR(500) NOT NULL COMMENT '版本说明',
    version_type VARCHAR(30) NOT NULL COMMENT '版本类型',
    release_date DATE NOT NULL COMMENT '发版日期',
    is_success VARCHAR(20) NOT NULL COMMENT '是否成功',
    process_monitor VARCHAR(20) NOT NULL COMMENT '过程监控',
    created_by VARCHAR(50) DEFAULT 'system' COMMENT '创建人',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_by VARCHAR(50) DEFAULT 'system' COMMENT '修改人',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '修改时间',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    UNIQUE KEY uk_release_project_version (project_name, version_no),
    KEY idx_release_date (release_date),
    KEY idx_release_project (project_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='发版记录表';

CREATE TABLE IF NOT EXISTS qm_market_online_issue (
    issue_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '线上问题ID',
    issue_title VARCHAR(200) NOT NULL COMMENT '标题',
    product_name VARCHAR(100) NOT NULL COMMENT '所属产品',
    project_name VARCHAR(100) NOT NULL COMMENT '所属项目',
    issue_type VARCHAR(50) NOT NULL COMMENT '类型',
    severity VARCHAR(20) NOT NULL COMMENT '严重性',
    found_version VARCHAR(50) DEFAULT NULL COMMENT '问题发现版本',
    issue_category VARCHAR(50) DEFAULT NULL COMMENT '问题类型',
    creator_name VARCHAR(50) DEFAULT NULL COMMENT '创建人',
    owner_name VARCHAR(50) DEFAULT NULL COMMENT '责任人',
    expect_close_at DATE DEFAULT NULL COMMENT '期望解决时间',
    closed_at DATE DEFAULT NULL COMMENT '问题关闭时间',
    issue_status VARCHAR(30) NOT NULL COMMENT '状态',
    source_system VARCHAR(50) DEFAULT 'PingCode' COMMENT '来源系统',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    KEY idx_market_online_project (project_name),
    KEY idx_market_online_status (issue_status),
    KEY idx_market_online_severity (severity)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='市场线上反馈问题表';

CREATE TABLE IF NOT EXISTS qm_market_offline_issue (
    offline_issue_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '线下问题ID',
    device_sn VARCHAR(100) NOT NULL COMMENT '设备SN',
    controller_sn VARCHAR(100) DEFAULT NULL COMMENT '控制器SN',
    feedback_date DATE NOT NULL COMMENT '日期',
    reporter_name VARCHAR(50) NOT NULL COMMENT '反馈人',
    region_name VARCHAR(50) DEFAULT NULL COMMENT '区域',
    product_name VARCHAR(50) NOT NULL COMMENT '产品',
    project_name VARCHAR(100) DEFAULT NULL COMMENT '所属项目',
    domain_name VARCHAR(50) NOT NULL COMMENT '问题领域',
    issue_desc TEXT NOT NULL COMMENT '问题描述',
    root_cause VARCHAR(500) DEFAULT NULL COMMENT '问题根因',
    progress_status VARCHAR(30) NOT NULL COMMENT '进展',
    progress_detail VARCHAR(500) DEFAULT NULL COMMENT '详细进展',
    remark VARCHAR(500) DEFAULT NULL COMMENT '备注',
    created_by VARCHAR(50) DEFAULT 'system' COMMENT '创建人',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_by VARCHAR(50) DEFAULT 'system' COMMENT '修改人',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '修改时间',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    KEY idx_market_offline_project (project_name),
    KEY idx_market_offline_product (product_name),
    KEY idx_market_offline_status (progress_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='市场线下反馈问题表';

CREATE TABLE IF NOT EXISTS qm_market_offline_attachment (
    attachment_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '附件ID',
    offline_issue_id BIGINT NOT NULL COMMENT '线下问题ID',
    file_name VARCHAR(255) NOT NULL COMMENT '文件名',
    file_type VARCHAR(30) DEFAULT NULL COMMENT '文件类型',
    file_size_kb INT DEFAULT NULL COMMENT '文件大小KB',
    file_path VARCHAR(500) DEFAULT NULL COMMENT '文件路径',
    uploader_name VARCHAR(50) DEFAULT NULL COMMENT '上传人',
    uploaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '上传时间',
    upload_status VARCHAR(20) NOT NULL DEFAULT 'UPLOADED' COMMENT '上传状态',
    CONSTRAINT fk_offline_attachment_issue FOREIGN KEY (offline_issue_id) REFERENCES qm_market_offline_issue(offline_issue_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='线下问题附件表';

CREATE TABLE IF NOT EXISTS qm_audit_issue (
    audit_issue_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '审计问题ID',
    project_name VARCHAR(100) NOT NULL COMMENT '项目',
    version_or_sprint VARCHAR(100) DEFAULT NULL COMMENT '发版版本或Sprint',
    stage_name VARCHAR(50) NOT NULL COMMENT '整体开发活动阶段',
    issue_type VARCHAR(50) NOT NULL COMMENT '问题类型',
    owner_name VARCHAR(50) NOT NULL COMMENT '责任人',
    expected_fix_date DATE NOT NULL COMMENT '期望整改日期',
    issue_desc TEXT NOT NULL COMMENT '审计问题描述及进展',
    issue_status VARCHAR(30) NOT NULL DEFAULT '待整改' COMMENT '问题状态',
    actual_fix_date DATE DEFAULT NULL COMMENT '实际整改日期',
    image_label VARCHAR(100) DEFAULT NULL COMMENT '截图标识',
    remark VARCHAR(500) DEFAULT NULL COMMENT '备注',
    created_by VARCHAR(50) DEFAULT 'system' COMMENT '创建人',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_by VARCHAR(50) DEFAULT 'system' COMMENT '修改人',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '修改时间',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    KEY idx_audit_project (project_name),
    KEY idx_audit_status (issue_status),
    KEY idx_audit_stage (stage_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审计与闭环问题表';

CREATE TABLE IF NOT EXISTS qm_audit_attachment (
    attachment_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '附件ID',
    audit_issue_id BIGINT NOT NULL COMMENT '审计问题ID',
    file_name VARCHAR(255) NOT NULL COMMENT '文件名',
    file_path VARCHAR(500) DEFAULT NULL COMMENT '文件路径',
    file_size_kb INT DEFAULT NULL COMMENT '文件大小KB',
    uploaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '上传时间',
    CONSTRAINT fk_audit_attachment_issue FOREIGN KEY (audit_issue_id) REFERENCES qm_audit_issue(audit_issue_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审计问题附件表';

CREATE TABLE IF NOT EXISTS qm_template_version (
    template_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '模板ID',
    template_name VARCHAR(150) NOT NULL COMMENT '模板名称',
    template_version VARCHAR(50) NOT NULL COMMENT '模板版本',
    scope_desc VARCHAR(200) DEFAULT NULL COMMENT '适用范围',
    publish_status VARCHAR(30) NOT NULL COMMENT '发布状态',
    ai_block_desc VARCHAR(255) DEFAULT NULL COMMENT 'AI设计板块',
    owner_name VARCHAR(50) DEFAULT NULL COMMENT '最后维护人',
    published_at DATETIME DEFAULT NULL COMMENT '发布时间',
    description VARCHAR(500) DEFAULT NULL COMMENT '说明',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    UNIQUE KEY uk_template_version (template_name, template_version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='模板版本表';

CREATE TABLE IF NOT EXISTS qm_template_block (
    block_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '板块ID',
    template_id BIGINT NOT NULL COMMENT '模板ID',
    block_name VARCHAR(100) NOT NULL COMMENT '板块名称',
    block_type VARCHAR(50) NOT NULL COMMENT '板块类型',
    display_order INT NOT NULL DEFAULT 1 COMMENT '显示顺序',
    field_mapping_desc VARCHAR(500) DEFAULT NULL COMMENT '字段映射说明',
    completion_rate DECIMAL(5,2) DEFAULT 0 COMMENT '完成度',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    CONSTRAINT fk_template_block_template FOREIGN KEY (template_id) REFERENCES qm_template_version(template_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='模板板块表';

CREATE TABLE IF NOT EXISTS qm_report_task (
    report_task_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '月报任务ID',
    report_name VARCHAR(150) NOT NULL COMMENT '月报名称',
    report_month CHAR(7) NOT NULL COMMENT '月报月份',
    template_version VARCHAR(50) NOT NULL COMMENT '模板版本',
    task_status VARCHAR(30) NOT NULL COMMENT '任务状态',
    duration_desc VARCHAR(50) DEFAULT NULL COMMENT '耗时描述',
    operator_name VARCHAR(50) DEFAULT NULL COMMENT '操作人',
    output_file_path VARCHAR(500) DEFAULT NULL COMMENT '产出文件路径',
    fail_reason VARCHAR(500) DEFAULT NULL COMMENT '失败原因',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    deleted_flag TINYINT(1) NOT NULL DEFAULT 0 COMMENT '删除标识',
    KEY idx_report_month (report_month),
    KEY idx_report_status (task_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='月报生成任务表';

INSERT INTO sys_role (role_code, role_name, role_desc, enabled_flag)
VALUES
    ('ADMIN', '管理员', '可访问全部页面，维护账号权限、模板管理、页面编排规则、系统配置', 1),
    ('MEMBER', '普通成员', '可访问业务页面，生成月报、查看看板、编辑分析说明', 1)
ON DUPLICATE KEY UPDATE
    role_name = VALUES(role_name),
    role_desc = VALUES(role_desc),
    enabled_flag = VALUES(enabled_flag);

INSERT INTO sys_permission (permission_type, permission_code, permission_name, permission_desc)
VALUES
    ('PAGE', 'PAGE_HOME', '首页总览', '访问首页总览'),
    ('PAGE', 'PAGE_PROJECT', '项目管理中心', '访问项目管理中心'),
    ('PAGE', 'PAGE_DEFECT', '研发缺陷中心', '访问研发缺陷中心'),
    ('PAGE', 'PAGE_RELEASE', '发版记录', '访问发版记录页面'),
    ('PAGE', 'PAGE_MARKET_ONLINE', '市场线上反馈问题', '访问市场线上反馈问题页面'),
    ('PAGE', 'PAGE_MARKET_OFFLINE', '市场线下反馈问题', '访问市场线下反馈问题页面'),
    ('PAGE', 'PAGE_AUDIT', '审计与闭环', '访问审计与闭环页面'),
    ('PAGE', 'PAGE_TEMPLATE', '模板管理', '访问模板管理页面'),
    ('PAGE', 'PAGE_REPORT', '月报生成中心', '访问月报生成中心'),
    ('ACTION', 'ACTION_EXPORT', '导出报告', '导出月报或数据'),
    ('ACTION', 'ACTION_IMPORT_RELEASE', '导入发版记录', '导入Excel发版记录'),
    ('ACTION', 'ACTION_EDIT_ANALYSIS', '编辑分析说明', '编辑业务说明、结论、整改进展'),
    ('ACTION', 'ACTION_MANAGE_USER', '管理账号', '创建、禁用、重置用户')
ON DUPLICATE KEY UPDATE
    permission_name = VALUES(permission_name),
    permission_desc = VALUES(permission_desc);

INSERT INTO sys_user (
    user_name, login_account, password_hash, role_code, role_name, account_status,
    mobile, email, dept_name, product_line, first_login_flag, remark, created_by, updated_by
) VALUES (
    '系统管理员', 'admin', 'admin123', 'ADMIN', '管理员', 'ENABLED',
    '13800138000', 'admin@sqms.local', '软件质量部', '星地一体软件', 0, '开发环境初始化管理员账号，后续请改为加密密码', 'system', 'system'
)
ON DUPLICATE KEY UPDATE
    user_name = VALUES(user_name),
    role_code = VALUES(role_code),
    role_name = VALUES(role_name),
    account_status = VALUES(account_status),
    mobile = VALUES(mobile),
    email = VALUES(email),
    dept_name = VALUES(dept_name),
    product_line = VALUES(product_line),
    updated_by = 'system';

INSERT INTO qm_project (
    project_code, project_name, product_name, folder_name, project_status, owner_name,
    start_date, planned_end_date, risk_level, summary, created_by, updated_by
) VALUES
    ('PSKY-2026-001', 'PointSky 航测平台升级', 'PointSky', '需求开发', 'IN_PROGRESS', '张三', '2026-05-20', '2026-06-28', 'MEDIUM', '核心页面已提测，等待接口联调完成', 'system', 'system'),
    ('PNET-2026-002', 'PointNet 设备接入优化', 'PointNet', '缺陷修复', 'IN_PROGRESS', '李四', '2026-05-18', '2026-06-25', 'HIGH', '高优先级缺陷关闭后准备灰度验证', 'system', 'system'),
    ('CGBAS-2026-003', 'CGBAS 版本发布准备', 'CGBAS', '版本准备', 'TODO', '王五', '2026-06-01', '2026-06-30', 'MEDIUM', '测试报告待归档，发布单待审批', 'system', 'system'),
    ('OPS-2026-004', '运营平台 审计整改闭环', '运营平台', '审计整改', 'IN_PROGRESS', '赵六', '2026-05-28', '2026-06-20', 'HIGH', '跨部门协同整改推进中', 'system', 'system')
ON DUPLICATE KEY UPDATE
    project_name = VALUES(project_name),
    product_name = VALUES(product_name),
    folder_name = VALUES(folder_name),
    project_status = VALUES(project_status),
    owner_name = VALUES(owner_name),
    planned_end_date = VALUES(planned_end_date),
    risk_level = VALUES(risk_level),
    summary = VALUES(summary);

-- ── 知识库缓存表 ──

CREATE TABLE IF NOT EXISTS qm_wiki_space (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
    space_id VARCHAR(64) NOT NULL COMMENT 'PingCode 空间 ID',
    name VARCHAR(200) NOT NULL COMMENT '空间名称',
    identifier VARCHAR(64) DEFAULT '' COMMENT '空间标识符',
    description TEXT COMMENT '空间描述',
    synced_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '最后同步时间',
    UNIQUE KEY uk_wiki_space_id (space_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识空间缓存表';

CREATE TABLE IF NOT EXISTS qm_wiki_page (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
    page_id VARCHAR(64) NOT NULL COMMENT 'PingCode 页面 ID',
    space_id VARCHAR(64) NOT NULL COMMENT '所属空间 ID',
    parent_id VARCHAR(64) DEFAULT NULL COMMENT '父页面 ID（NULL = 根页面）',
    name VARCHAR(500) NOT NULL COMMENT '页面标题',
    content LONGTEXT COMMENT 'Markdown 正文',
    word_count INT DEFAULT 0 COMMENT '字数统计',
    readings INT DEFAULT 0 COMMENT '阅读次数',
    is_archived TINYINT DEFAULT 0 COMMENT '是否归档',
    published_at DATETIME DEFAULT NULL COMMENT '发布时间',
    created_by_name VARCHAR(100) DEFAULT '' COMMENT '创建人姓名',
    updated_at_source DATETIME DEFAULT NULL COMMENT 'PingCode 端最后更新时间',
    synced_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '最后同步时间',
    UNIQUE KEY uk_wiki_page_id (page_id),
    KEY ix_wiki_page_space (space_id),
    KEY ix_wiki_page_space_parent (space_id, parent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识页面缓存表';

SET FOREIGN_KEY_CHECKS = 1;
