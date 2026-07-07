# SQMS Backend

本目录是软件质量管理系统（SQMS）的后端项目目录，按《SQMS-AI实现开发系统SOP操作手册》V1.3 第 7 章的顺序初始化。

## 当前已完成

- 已创建本地开发数据库：`sqms_dev`
- 已生成并执行初始化脚本：`sql/init.sql`
- 已落下首版核心表：账号权限、项目、工作项、缺陷、发版、市场问题、审计、模板、月报任务
- 已创建后端基础目录骨架，便于继续使用 `FastAPI + SQLAlchemy + Pydantic + Alembic`
- 已补齐首版可运行底座：环境配置、数据库会话、统一响应、健康检查、就绪检查、Swagger 文档入口

## 目录说明

- `app/main.py`：FastAPI 启动入口
- `app/core/`：配置、异常、权限、日志等公共底座
- `app/db/`：数据库连接、会话、Base 声明
- `app/models/`：ORM 模型
- `app/schemas/`：请求/响应模型
- `app/services/`：业务逻辑层
- `app/api/`：接口路由层
- `app/utils/`：通用工具函数
- `sql/init.sql`：数据库初始化脚本
- `tests/`：后续测试目录

## 本地数据库信息

- Host：`127.0.0.1`
- Port：`3306`
- Database：`sqms_dev`
- Username：`root`
- Password：`123456`

## 当前可用接口

- `GET /`：后端服务入口说明
- `GET /health`：服务存活检查
- `GET /health/ready`：服务就绪检查（含数据库连接）
- `GET /docs`：Swagger 在线接口文档

## 本地启动步骤

1. 进入目录：`D:\SQMS\sqms_backend`
2. 确认 `.env` 已存在，默认已按本地数据库写好
3. 安装依赖：

```bash
C:\Users\admin\.workbuddy\binaries\python\envs\default\Scripts\pip.exe install -r requirements.txt
```

4. 启动服务：

```bash
set PYTHONPATH=D:\SQMS\sqms_backend && C:\Users\admin\.workbuddy\binaries\python\envs\default\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

5. 浏览器打开：
   - `http://127.0.0.1:8000/health`
   - `http://127.0.0.1:8000/health/ready`
   - `http://127.0.0.1:8000/docs`

## 下一步建议（严格按 SOP 第7章继续）

1. 建立统一异常类与全局异常处理
2. 新增登录验证码、账号登录、权限校验接口
3. 抽出用户、角色、权限 ORM 模型和 Pydantic Schema
4. 对接前端登录页与管理员菜单权限
5. 引入 Alembic，补充迁移流程而不是只依赖 `sql/init.sql`
