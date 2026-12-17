# AI 赋能高校教务管理系统

课程设计项目：三角色（学生 / 教师 / 教务管理员）一体化教务系统，含 AI 数字人助教与专注萌宠两个亮点。
技术栈：Vue3 + Vite + TypeScript + Element Plus + Pinia + Vue Router ｜ FastAPI + SQLAlchemy + MySQL 8 ｜ bcrypt + JWT。
所有数据为虚构种子数据，不接真实教务系统，不采集真实师生信息。

## 当前进度（D1 上午骨架）

- [x] 目录结构与工程骨架（前后端分离，一套前端工程内含三角色路由）
- [x] 建表 SQL：`scripts/schema.sql`，21 张表，可直接执行
- [x] 登录链路：bcrypt 哈希校验 + JWT 签发、`/auth/me`、改密
- [x] 三角色路由守卫（前端）与角色依赖（后端）双重隔离，越权返回 403
- [x] 种子数据脚本：`scripts/seed.py`（12 个账号 / 5 门课程 / 基础字典）
- [ ] D1 下午起：课程审核、选课、作业、成绩等主线接口与页面

## 环境要求

| 项 | 本机实测 | 说明 |
| --- | --- | --- |
| Python | **3.12.0**（`py -3.12`） | 原约束 3.11，本机未安装；**已与用户确认改用 3.12**，代码未使用 3.12 专有语法 |
| Node.js | 22.x（npm 10.x） | Vite 5 要求 Node ≥ 18 |
| MySQL | 8.0.30（`D:\mysql\anzhuang`） | 需 8.0+，用到生成列与 ngram 全文索引 |
| 浏览器 | Chrome / Edge / Safari | 手机浏览器需 ≥360px 宽 |

## 启动步骤

### 1. 数据库

```bash
# 建库 + 建表（21 张）
mysql -uroot -p < scripts/schema.sql
```

### 2. 后端

```bash
cd backend
cp ../.env.example .env          # 填写 DB_PASSWORD（本机 MySQL root 密码）与 APP_SECRET_KEY
py -3.12 -m venv .venv           # 已创建可跳过
source .venv/Scripts/activate    # Git Bash；PowerShell 用 .venv\Scripts\Activate.ps1
pip install -r requirements.txt  # 已安装可跳过
uvicorn app.main:app --reload --port 8000
```

接口文档：http://127.0.0.1:8000/docs
健康检查：http://127.0.0.1:8000/api/v1/meta/health （`{"db":"ok"}` 表示数据库已连通）

### 2.1 灌入种子数据（仓库根目录，另开一个终端）

```bash
backend/.venv/Scripts/python.exe scripts/seed.py            # 首次灌入
backend/.venv/Scripts/python.exe scripts/seed.py --reset    # 演示前复位重灌
```

### 3. 前端

```bash
cd frontend
npm install
npm run dev                    # http://localhost:5173
```

Vite 已配置代理：`/api` → `http://127.0.0.1:8000`。

## 演示账号（均为虚构，密码统一 `Demo@123`）

| 角色 | 用户名 | 说明 |
| --- | --- | --- |
| 教务管理员 | `admin` | 审核课程、用户管理、公告、知识库 |
| 教师 | `T2001` | 王立群，数据结构 |
| 学生 | `2024001` | 陈嘉禾，计科 2401 |

> 演示口令只用于课程演示，部署到任何对外环境前必须改掉。

## 目录结构

```
ai-edu-jw/
├─ scripts/          schema.sql（21 表）、seed.py（种子数据）
├─ docs/             api.md（接口契约）、后续：demo-script.md、验收自测记录
├─ backend/
│  └─ app/
│     ├─ core/       config（配置）、security（bcrypt+JWT）、errors（统一错误体）、constants
│     ├─ db/         base、session
│     ├─ models/     ORM 映射（表结构以 scripts/schema.sql 为准）
│     ├─ schemas/    请求/响应模型
│     ├─ repositories/ 数据访问
│     ├─ services/   业务逻辑
│     └─ api/v1/     路由：auth、meta，后续 course/enrollment/assignment/grade/ai/focus
├─ frontend/
│  └─ src/           api（http 封装）、stores、router（守卫）、layouts、views（auth/student/teacher/admin）
└─ .env.example
```

## 表结构约定

- 表结构唯一来源是 `scripts/schema.sql`；ORM 模型只做映射，不通过 `create_all` 建表，避免两套定义漂移。
- 时间统一 UTC+8；成绩总评 `grade.final_score` 为 MySQL 生成列（平时 40% + 期末 60%），前端只展示不重算。
- 密码只存 bcrypt 哈希（`VARCHAR(60)`，Cost=12），任何表不出现明文。

## 已知限制（3 天冲刺版）

- 教师端/管理端仅保证桌面与 360px 不破版，不做精细移动适配。
- AI 未配置 Key 时走降级链路（返回知识库原文并标记 `degraded`），不报错但回答质量下降。
- 单测覆盖结算公式、选课校验、审核状态机、AI 防抄校验四项核心规则，不做覆盖率要求。