"""一键重建演示数据（Railway 免费实例重启回种子后使用）。

背景：免费实例没有持久卷，重启后数据库回到种子状态，CS302 计算机网络
及其 5 条资料会消失。本脚本按固定口径重跑：
    教师建课 -> 管理员审核通过 -> 学生选课 -> 教师导入 5 条资料

幂等设计：课程已存在则不再创建；未通过审核才审核；已选课不再重复选；
资料按标题比对，只补缺失的条目。重复执行不会产生脏数据。

用法（在工程根目录）：
    backend/.venv/Scripts/python.exe scripts/rebuild_demo_data.py
    BASE=http://127.0.0.1:8100 backend/.venv/Scripts/python.exe scripts/rebuild_demo_data.py
可选环境变量：
    BASE           默认 https://baidudazi-production.up.railway.app
    DEMO_PASSWORD  默认 Demo@123
"""

from __future__ import annotations

import os
import sys

import httpx

BASE = os.environ.get("BASE", "https://baidudazi-production.up.railway.app").rstrip("/")
API = BASE + "/api/v1"
PWD = os.environ.get("DEMO_PASSWORD", "Demo@123")

STUDENT, TEACHER, ADMIN = "2024001", "T2001", "admin"

COURSE = {
    "code": "CS302",
    "name": "计算机网络",
    "dept_id": 1,
    "semester": "2026-2027-1",
    "credit": 4,
    "hours": 64,
    "capacity": 60,
    "description": "课程设计演示用真实课件：教材、PPT、教案、60 套试卷与考勤表。",
    "schedule_text": "周二 3-4 节 · 教三201",
    "submit": True,
}

REL = "https://github.com/mengmeng1128/baidudazi/releases/download/"
RESOURCES = [
    {
        "title": "第5章 传输层（课件 PPT）",
        "kind": "ppt",
        "url": REL + "samples-v1/courseware-ch5.pptx",
        "description": "2.4MB 小样，可本站中转下载",
    },
    {
        "title": "第2.2节 教学教案（Word）",
        "kind": "doc",
        "url": REL + "samples-v1/lesson-plan-2-2.doc",
        "description": "101KB 小样，可本站中转下载",
    },
    {
        "title": "第05次 考勤表（Excel）",
        "kind": "other",
        "url": REL + "samples-v1/attendance-05.xls",
        "description": "98KB 小样，可本站中转下载",
    },
    {
        "title": "教材《计算机网络》（PDF 全本 288MB）",
        "kind": "pdf",
        "url": REL + "course-resources-v1/03-.PDF.zip",
        "description": "完整包仅本地演示（启动本地资料服务.bat，127.0.0.1:8911）",
    },
    {
        "title": "期末试卷 60 套（15MB 合集）",
        "kind": "pdf",
        "url": REL + "course-resources-v1/04-.60.zip",
        "description": "完整包仅本地演示（启动本地资料服务.bat，127.0.0.1:8911）",
    },
]

client = httpx.Client(timeout=40.0, trust_env=False)


def step(ok: bool, label: str, extra: str = "") -> None:
    print(f"[{'OK' if ok else 'FAIL'}] {label}" + (f" — {extra}" if extra else ""))


def login(username: str) -> dict[str, str]:
    r = client.post(API + "/auth/login", json={"username": username, "password": PWD})
    r.raise_for_status()
    data = r.json()
    token = data.get("access_token") or data.get("token")
    return {"Authorization": f"Bearer {token}"}


def find_course(headers: dict[str, str]) -> dict | None:
    """教师视角 GET /courses 能拿到自己全部状态的课程。"""
    r = client.get(API + "/courses", headers=headers)
    r.raise_for_status()
    for item in r.json():
        if item.get("code") == COURSE["code"]:
            return item
    return None


def main() -> int:
    print(f"目标站点：{BASE}")
    ht = login(TEACHER)
    ha = login(ADMIN)
    hs = login(STUDENT)

    # 1. 建课（已存在则复用）
    course = find_course(ht)
    if course:
        step(True, f"课程已存在：{course['code']} {course['name']}（id={course['id']}, {course['status']}）")
    else:
        r = client.post(API + "/courses", json=COURSE, headers=ht)
        if r.status_code >= 300:
            step(False, "建课失败", f"{r.status_code} {r.text[:200]}")
            return 1
        course = r.json()
        step(True, f"建课成功：{course['code']} {course['name']}（id={course['id']}）")
    cid = course["id"]

    # 2. 管理员审核（仅 pending / rejected 需要）
    if course.get("status") != "approved":
        r = client.post(API + f"/admin/course-audits/{cid}", json={"action": "approve"}, headers=ha)
        ok = r.status_code < 300
        step(ok, "管理员审核通过" if ok else f"审核失败（{r.status_code}）", "" if ok else r.text[:200])
        if not ok:
            return 1
    else:
        step(True, "课程已是 approved，跳过审核")

    # 3. 学生选课（409 ALREADY_ENROLLED 视为已完成）
    r = client.post(API + f"/enrollments?course_id={cid}", headers=hs)
    if r.status_code < 300:
        step(True, "学生 2024001 选课成功")
    elif r.status_code == 409 and "ALREADY_ENROLLED" in r.text:
        step(True, "学生 2024001 已选该课，跳过")
    else:
        step(False, "选课失败", f"{r.status_code} {r.text[:200]}")
        return 1

    # 4. 资料补齐（按标题比对，只补缺失条目）
    r = client.get(API + f"/courses/{cid}/resources", headers=ht)
    r.raise_for_status()
    existed = {x["title"]: x for x in r.json()}
    missing = [x for x in RESOURCES if x["title"] not in existed]
    if missing:
        r = client.post(API + f"/courses/{cid}/resources/bulk", json={"items": missing}, headers=ht)
        ok = r.status_code < 300
        step(ok, f"补充 {len(missing)} 条资料" if ok else f"资料补充失败（{r.status_code}）",
             "" if ok else r.text[:200])
        if not ok:
            return 1
    else:
        step(True, "5 条资料齐全，跳过")

    # 5. 结果核对
    r = client.get(API + f"/courses/{cid}/resources", headers=hs)
    total = len(r.json()) if r.status_code == 200 else -1
    stu_courses = [x["code"] for x in client.get(API + "/courses", headers=hs).json()]
    step(total == len(RESOURCES), f"学生可见资料 {total} 条 / 期望 {len(RESOURCES)} 条")
    step(COURSE["code"] in stu_courses, f"学生课程列表包含 {COURSE['code']}：{stu_courses}")
    print("\n完成。刷新页面后，学生/教师「资料」页下拉即可看到 计算机网络（王立群）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())