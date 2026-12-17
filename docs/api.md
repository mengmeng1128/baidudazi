# 接口契约（D1 定稿部分）

> 前后端联调以此文件为准；字段名变更必须先改这里再改代码。
> 前缀 `/api/v1`；错误体统一 `{"code","message","detail"}`；鉴权 `Authorization: Bearer <token>`。

## 错误码约定

| HTTP | code | 含义 |
| --- | --- | --- |
| 400 | `BAD_REQUEST` | 参数不合法 |
| 401 | `UNAUTHORIZED` / `TOKEN_EXPIRED` | 未登录 / token 过期 |
| 403 | `FORBIDDEN` / `ROLE_DENIED` | 越权 |
| 404 | `NOT_FOUND` | 资源不存在 |
| 409 | `CONFLICT` | 状态冲突（如重复选课、课程已满） |
| 422 | `VALIDATION_ERROR` | 字段校验失败（detail 为字段错误数组） |
| 500 | `INTERNAL_ERROR` | 服务端异常（不返回堆栈） |

## A1 POST /auth/login

请求：
```json
{ "username": "2024001", "password": "Demo@123" }
```

响应 200：
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user": {
    "id": 3,
    "username": "2024001",
    "real_name": "陈嘉禾",
    "role": "student",
    "profile_id": 1
  }
}
```
失败：401 `{"code":"UNAUTHORIZED","message":"用户名或密码错误"}`（不区分用户不存在/密码错误）；停用账号同为 401。

## A2 GET /auth/me

响应 200：同 `user` 结构。401 表示 token 无效/过期。

## A3 POST /auth/change-password

请求：
```json
{ "old_password": "Demo@123", "new_password": "NewPass@2026" }
```
响应 204。旧密码错误 → 400 `OLD_PASSWORD_MISMATCH`；新密码 <8 位 → 422。

## A4 POST /auth/logout

请求：**必须带** `Authorization: Bearer <token>`（前端 `store.logout()` 已自动携带）。

响应 204。登出做真实失效：把该 token 的 `jti` 写入 `token_blacklist`（带 `expires_at`），
此后同一 token 再访问任何接口返回：

```json
{ "code": "TOKEN_REVOKED", "message": "该登录已退出，请重新登录", "detail": null }
```
（HTTP 401）。黑名单在每次登出时顺带清理 `expires_at < NOW()` 的过期记录，不会无限增长。

## M1 GET /meta/dicts

响应 200：
```json
{
  "depts": [{"id":1,"code":"CS","name":"计算机学院"}],
  "majors": [{"id":1,"dept_id":1,"code":"CS01","name":"计算机科学与技术"}],
  "semesters": ["2026-2027-1","2025-2026-2"]
}
```
任意角色可读（登录后）。

## M2 GET /meta/health

响应 200：
```json
{ "db": "ok", "ai": "degraded", "version": "0.1.0-d1" }
```
`db` 为 `ok`/`error`；`ai` 为 `ok`（已配置 Key）/`degraded`（未配置）。本接口**不实际调用模型**，只看配置。

---

# D1 下午契约（课程 / 审核 / 选课）—— 已定稿

## 共用：CourseOut（课程对象，6 个接口复用）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | int | 课程 id |
| code / name | string | 课程号 / 名称 |
| dept_id / dept_name | int / string | 开课院系 |
| teacher_id / teacher_name | int / string | 任课教师 |
| semester | string | 学期，如 `2026-2027-1` |
| credit | number | 学分（一位小数，如 3.0） |
| hours | int | 学时 |
| capacity / enrolled / remain | int | 容量 / 已选 / 余量（`remain = max(0, capacity-enrolled)`） |
| status | string | `draft` / `pending` / `approved` / `rejected` / `archived` |
| reject_reason | string \| null | 驳回意见（仅 rejected 有值） |
| description / schedule_text | string \| null | 简介 / 上课时间地点（展示用） |
| is_enrolled / can_enroll | bool | 仅学生视角有意义；`can_enroll = approved 且未选且有余量` |

示例：
```json
{
  "id": 6, "code": "CS102", "name": "操作系统原理",
  "dept_id": 1, "dept_name": "计算机学院",
  "teacher_id": 1, "teacher_name": "王立群",
  "semester": "2026-2027-1", "credit": 3.0, "hours": 48,
  "capacity": 30, "enrolled": 0, "remain": 30,
  "status": "pending", "reject_reason": null,
  "description": "进程、内存、文件系统。",
  "schedule_text": "周三 1-2 节 · 教二101",
  "is_enrolled": false, "can_enroll": false
}
```

## C1 GET /courses

Query：`semester?`、`keyword?`（课程名或课程号模糊）、`status?`、`mine?`（教师用）
按角色过滤：学生 → 仅 `approved`；教师 `mine=true` → 自己的全部状态，`false` → 全校 approved；管理员 → 全量。
响应 200：`CourseOut[]`

## C2 GET /courses/{course_id}

响应 200：`CourseOut`；学生看未通过审核的课返回 404（不暴露存在性）；教师看他人课程返回 403。

## C3 POST /courses（teacher）

请求：
```json
{
  "code": "CS102", "name": "操作系统原理", "dept_id": 1, "semester": "2026-2027-1",
  "credit": 3.0, "hours": 48, "capacity": 30,
  "schedule_text": "周三 1-2 节 · 教二101",
  "description": "进程、内存、文件系统。先修：数据结构。",
  "submit": true
}
```
响应 201：`CourseOut`（`submit=true` → `status=pending`；`false` → `draft`）
错误：409 `COURSE_CODE_EXISTS`（同课程号同学期）；403 `ROLE_DENIED`（非教师）。

## C4 PATCH /courses/{course_id}（teacher / admin）

请求（只传要改的字段）：`name?` `credit?` `hours?` `capacity?` `description?` `schedule_text?` `status?`
- 教师：仅可改自己 `draft`/`rejected` 的课；传 `status="pending"` 表示改完重新提交审核（并清空 `reject_reason`）。
- 管理员：可改任意课程的字段，但**不能**通过本接口改状态（走审核接口）。
响应 200：`CourseOut`
错误：403 `FORBIDDEN`（非本人课程）；409 `COURSE_LOCKED`（已 pending/approved 的课教师不能再改）；409 `INVALID_STATUS_TRANSITION`。

## C5 DELETE /courses/{course_id}（admin）

响应 204，`status` 置 `archived`（软删，不物理删除）。

## C6 GET /courses/{course_id}/students（teacher / admin）

响应 200：
```json
[{ "student_id": 1, "student_no": "2024001", "name": "陈嘉禾",
   "class_name": "计科2401", "major_name": "计算机科学与技术",
   "enrolled_at": "2026-12-16 18:40:12" }]
```
错误：403 `FORBIDDEN`（非本人课程）。

## E1 GET /enrollments/my（student）

Query：`semester?`
响应 200：
```json
[{ "enrollment_id": 13, "course_id": 1, "code": "CS101", "name": "数据结构",
   "credit": 4.0, "teacher_name": "王立群", "semester": "2026-2027-1",
   "schedule_text": "周一 3-4 节 · 教三201", "status": "selected",
   "selected_at": "2026-12-16 18:40:12" }]
```

## E2 POST /enrollments?course_id=6（student）

Query：`course_id`（必填）。响应 201：
```json
{
  "enrollment_id": 13,
  "course": { "...": "CourseOut，is_enrolled=true" },
  "remaining": 29
}
```
三重校验失败的错误码（HTTP 409）：
| code | 触发条件 | message 示例 |
| --- | --- | --- |
| `COURSE_NOT_OPEN` | 课程状态不是 approved | 课程当前状态为 pending，暂不可选 |
| `ALREADY_ENROLLED` | 已选过（含并发重复提交） | 你已选过这门课 |
| `COURSE_FULL` | 已选人数 ≥ 容量 | 课程已满（30/30），请选择其他课程 |

实现方式：`SELECT ... FOR UPDATE` 锁课程行 + 事务内 `count(selected)`，避免并发超卖。

## E3 DELETE /enrollments/{enrollment_id}（student）

响应 204。状态置 `dropped` 并留痕，之后可再选回（受名额限制）。
错误：404 `NOT_FOUND`（不是自己的记录）；409 `NOT_ENROLLED`（当前不在已选状态）。

## D1 GET /admin/course-audits（admin）

响应 200（待审列表）：
```json
[{ "course_id": 6, "code": "CS102", "name": "操作系统原理", "teacher_name": "王立群",
   "credit": 3.0, "capacity": 30, "enrolled": 0, "semester": "2026-2027-1",
   "created_at": "2026-12-16 18:35:02" }]
```

## D2 POST /admin/course-audits/{course_id}（admin）

请求：`{"action": "approve"}` 或 `{"action": "reject", "remark": "缺少先修要求说明"}`
响应 200：`CourseOut`（approved / rejected，并写入 `course_audit` 流水）
错误：400 `REMARK_REQUIRED`（驳回不写意见）；409 `INVALID_STATUS`（课程不在 pending）。

---

## 仍待定稿（D2）

- 作业：`GET|POST /assignments`、`GET /assignments/{id}`、`POST /assignments/{id}/submissions`、`GET /assignments/{id}/submissions`、`POST /submissions/{id}/review`、`POST /submissions/{id}/ai-feedback`
- 成绩：`GET /grades/my`、`GET|PUT /courses/{id}/grades`、`GET /grades/alerts`
- AI：`POST /ai/chat`（返回 `degraded`、`sources`）、`/ai/kb` 增删改查
- 专注：`POST /focus/sessions`、`/heartbeat`、`/leave`、`/finish`（幂等）

字段定稿时同步补到本文件，前端不得先按猜测写死字段名。