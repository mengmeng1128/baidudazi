"""D1 下午接口验收脚本（22+ 条断言）。

用法（仓库根目录，密码通过环境变量传入，不写进任何文件）：
    DB_PASSWORD=****** backend/.venv/Scripts/python.exe scripts/verify_d1pm.py

覆盖：三角色登录、课程审核状态机、选课三重校验、资源级隔离、登出后 token 立即失效、种子数据计数。
脚本自身不做任何写入准备，请先跑 setup_db.py --reset 保证数据干净。
"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402

c = TestClient(app)
results: list[bool] = []


def check(name: str, cond: bool, detail: object = "") -> None:
    results.append(bool(cond))
    suffix = f"  |  {detail}" if detail != "" else ""
    print(("  PASS  " if cond else "  FAIL  ") + name + suffix)


def login(username: str, password: str = "Demo@123"):
    return c.post("/api/v1/auth/login", json={"username": username, "password": password})


def H(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def main() -> int:
    r_admin, r_teacher, r_student = login("admin"), login("T2001"), login("2024001")
    all_ok = all(r.status_code == 200 for r in (r_admin, r_teacher, r_student))
    roles = [r.json()["user"]["role"] for r in (r_admin, r_teacher, r_student)] if all_ok else \
        [r.status_code for r in (r_admin, r_teacher, r_student)]
    check("1 三账号登录 → 200", all_ok, roles)
    if not all_ok:
        print("登录失败，后续断言无法继续")
        return 1

    at, tt, st = r_admin.json()["access_token"], r_teacher.json()["access_token"], r_student.json()["access_token"]

    # 院系 id 不硬编码：从字典接口取第一个，兼容 reset 后自增变化
    dicts = c.get("/api/v1/meta/dicts", headers=H(at)).json()
    dept_id = dicts["depts"][0]["id"]

    payload = {
        "code": "CS102", "name": "操作系统原理", "dept_id": dept_id, "semester": "2026-2027-1",
        "credit": 3.0, "hours": 48, "capacity": 30,
        "schedule_text": "周三 1-2 节 · 教二101",
        "description": "进程、内存、文件系统。先修：数据结构。",
    }

    r = c.post("/api/v1/courses", json=payload, headers=H(st))
    check("2 学生建课 → 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED",
          f"{r.status_code} {r.json().get('code')}")

    r = c.get("/api/v1/admin/course-audits", headers=H(st))
    check("3 学生查审核列表 → 403", r.status_code == 403, r.status_code)

    r = c.post("/api/v1/courses", json=payload, headers=H(tt))
    new_id = r.json().get("id") if r.status_code == 201 else None
    check("4 教师建课 → 201 pending", r.status_code == 201 and r.json().get("status") == "pending",
          f"{r.status_code} {r.json().get('status')}")

    r = c.post("/api/v1/courses", json=payload, headers=H(tt))
    check("5 同课程号同学期 → 409 COURSE_CODE_EXISTS",
          r.status_code == 409 and r.json().get("code") == "COURSE_CODE_EXISTS",
          f"{r.status_code} {r.json().get('code')}")

    r = c.get("/api/v1/courses", headers=H(st))
    codes = [x["code"] for x in r.json()]
    check("6 学生列表不含待审课 CS102", "CS102" not in codes, codes)

    r = c.get(f"/api/v1/courses/{new_id}", headers=H(st))
    check("7 学生看待审课详情 → 404", r.status_code == 404, r.status_code)

    r = c.get("/api/v1/admin/course-audits", headers=H(at))
    check("8 待审列表含新课程", any(x["course_id"] == new_id for x in r.json()), f"待审 {len(r.json())} 门")

    r = c.post(f"/api/v1/admin/course-audits/{new_id}", json={"action": "reject"}, headers=H(at))
    check("9 驳回不带意见 → 400 REMARK_REQUIRED",
          r.status_code == 400 and r.json().get("code") == "REMARK_REQUIRED",
          f"{r.status_code} {r.json().get('code')}")

    r = c.post(f"/api/v1/admin/course-audits/{new_id}",
               json={"action": "reject", "remark": "缺少先修要求说明"}, headers=H(at))
    check("10 驳回带意见 → rejected 且回显意见",
          r.status_code == 200 and r.json().get("status") == "rejected"
          and r.json().get("reject_reason") == "缺少先修要求说明",
          r.json().get("status"))

    r = c.patch(f"/api/v1/courses/{new_id}",
                json={"description": "进程、内存、文件系统。先修：数据结构。", "status": "pending"}, headers=H(tt))
    check("11 驳回后修改并重提 → pending",
          r.status_code == 200 and r.json().get("status") == "pending",
          f"{r.status_code} {r.json().get('status')}")

    r = c.post(f"/api/v1/admin/course-audits/{new_id}", json={"action": "approve"}, headers=H(at))
    check("12 审核通过 → approved，remain=30",
          r.status_code == 200 and r.json().get("status") == "approved" and r.json().get("remain") == 30,
          f'{r.json().get("status")} remain={r.json().get("remain")}')

    r = c.patch(f"/api/v1/courses/{new_id}", json={"capacity": 29}, headers=H(tt))
    check("13 已通过课程教师再改 → 409 COURSE_LOCKED",
          r.status_code == 409 and r.json().get("code") == "COURSE_LOCKED",
          f"{r.status_code} {r.json().get('code')}")

    r = c.post("/api/v1/enrollments", params={"course_id": new_id}, headers=H(st))
    enrollment_id = r.json().get("enrollment_id") if r.status_code == 201 else None
    check("14 学生选课 → 201，remaining=29",
          r.status_code == 201 and r.json().get("remaining") == 29,
          f'{r.status_code} remaining={r.json().get("remaining")}')

    r = c.post("/api/v1/enrollments", params={"course_id": new_id}, headers=H(st))
    check("15 重复选课 → 409 ALREADY_ENROLLED",
          r.status_code == 409 and r.json().get("code") == "ALREADY_ENROLLED",
          f"{r.status_code} {r.json().get('code')}")

    r = c.get("/api/v1/courses", params={"keyword": "算法设计"}, headers=H(at))
    cs301 = next((x for x in r.json() if x["code"] == "CS301"), None)
    r = c.post("/api/v1/enrollments", params={"course_id": cs301["id"]}, headers=H(st))
    check("16 选待审课程 → 409 COURSE_NOT_OPEN",
          r.status_code == 409 and r.json().get("code") == "COURSE_NOT_OPEN",
          f"{r.status_code} {r.json().get('code')}")

    r = c.delete(f"/api/v1/enrollments/{enrollment_id}", headers=H(st))
    check("17 退课 → 204", r.status_code == 204, r.status_code)

    r = c.post("/api/v1/enrollments", params={"course_id": new_id}, headers=H(st))
    enrollment_id = r.json().get("enrollment_id") if r.status_code == 201 else enrollment_id
    check("18 退课后可再选 → 201", r.status_code == 201, r.status_code)

    r = c.patch(f"/api/v1/courses/{new_id}", json={"capacity": 1}, headers=H(at))
    check("19 管理员改容量 → 200 capacity=1",
          r.status_code == 200 and r.json().get("capacity") == 1,
          f'{r.status_code} capacity={r.json().get("capacity")}')

    st2 = login("2024002").json()["access_token"]
    r = c.post("/api/v1/enrollments", params={"course_id": new_id}, headers=H(st2))
    check("20 名额已满 → 409 COURSE_FULL",
          r.status_code == 409 and r.json().get("code") == "COURSE_FULL",
          f'{r.status_code} {r.json().get("code")} {r.json().get("message")}')

    tt2 = login("T2002").json()["access_token"]
    r = c.post("/api/v1/courses",
               json={"code": "XX9", "name": "T2002 的课", "dept_id": dept_id, "semester": "2026-2027-1",
                     "credit": 2, "hours": 32}, headers=H(tt2))
    other_id = r.json().get("id")
    r = c.patch(f"/api/v1/courses/{other_id}", json={"name": "改名"}, headers=H(tt))
    check("21 教师改他人课程 → 403 FORBIDDEN",
          r.status_code == 403 and r.json().get("code") == "FORBIDDEN",
          f"{r.status_code} {r.json().get('code')}")

    r = c.get(f"/api/v1/courses/{other_id}/students", headers=H(tt))
    check("22 教师查他人课名单 → 403", r.status_code == 403, r.status_code)

    r = c.get(f"/api/v1/courses/{new_id}/students", headers=H(tt))
    check("23 本人课程名单含 2024001",
          r.status_code == 200 and any(x["student_no"] == "2024001" for x in r.json()),
          [x["student_no"] for x in r.json()])

    r = c.get("/api/v1/enrollments/my", headers=H(st))
    mine = [x["code"] for x in r.json()]
    check("24 我的选课含 CS101 与 CS102", {"CS101", "CS102"} <= set(mine), mine)

    before = c.get("/api/v1/auth/me", headers=H(st)).status_code == 200
    logout = c.post("/api/v1/auth/logout", headers=H(st)).status_code == 204
    r = c.get("/api/v1/auth/me", headers=H(st))
    check("25 登出链路：me 200 → logout 204 → me 401 TOKEN_REVOKED",
          before and logout and r.status_code == 401 and r.json().get("code") == "TOKEN_REVOKED",
          f"{before}/{logout}/{r.status_code} {r.json().get('code')}")

    r = c.get("/api/v1/enrollments/my", headers=H(st))
    check("26 登出后业务接口同样 401", r.status_code == 401, r.status_code)

    r = c.get("/api/v1/auth/me", headers=H(tt))
    check("27 其他账号 token 不受影响", r.status_code == 200, r.status_code)

    db = SessionLocal()
    try:
        black = db.execute(text("SELECT COUNT(*) FROM token_blacklist")).scalar()
        check("28 黑名单写入 1 条", black == 1, black)

        print("  --- 种子计数 ---")
        for tbl in ["course", "enrollment", "assignment", "submission", "submission_review", "grade",
                    "kb_doc", "kb_chunk", "notice", "focus_session", "focus_daily_stat", "pet"]:
            n = db.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar()
            print(f"  [种子] {tbl}: {n}")

        warn = db.execute(text("SELECT COUNT(*) FROM grade WHERE final_score < 58")).scalar()
        rows = db.execute(text("SELECT ROUND(final_score,1) FROM grade WHERE final_score < 58")).fetchall()
        late = db.execute(text("SELECT COUNT(*) FROM submission WHERE is_late = 1")).scalar()
        check("29 2 名学生总评 <58", warn == 2, [r[0] for r in rows])
        check("30 1 条迟交提交", late == 1, late)
    finally:
        db.close()

    passed = sum(1 for x in results if x)
    print(f"\n结果：{passed}/{len(results)} 通过")
    return 0 if passed == len(results) else 2


if __name__ == "__main__":
    raise SystemExit(main())