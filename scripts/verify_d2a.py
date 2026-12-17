"""D2 前半段验收：作业（发布/提交/迟交/批阅/AI 兜底）+ 成绩（批量录入/总评/预警）。

用法（仓库根目录，密码走环境变量，不落盘）：
    DB_PASSWORD=****** backend/.venv/Scripts/python.exe scripts/verify_d2a.py
前置：先跑 scripts/setup_db.py --reset 获得干净种子；脚本末尾会打印剩余数据，跑完建议再 reset 一次。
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


def login(username: str, password: str = "Demo@123") -> str:
    r = c.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, f"login {username} -> {r.status_code} {r.text}"
    return r.json()["access_token"]


def H(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def main() -> int:
    at = login("admin")
    t1 = login("T2001")   # 数据结构
    t2 = login("T2002")   # Web 开发
    s1 = login("2024001")  # 陈嘉禾，选 CS101/CS201/EN101
    s3 = login("2024003")  # 赵子涵，CS101 总评 53.0，且有一条迟交
    s8 = login("2024008")  # 徐文博，仅选 EN101

    # 取课程 id（不硬编码）
    courses = c.get("/api/v1/courses", headers=H(at)).json()
    cs101 = next(x for x in courses if x["code"] == "CS101")
    cs201 = next(x for x in courses if x["code"] == "CS201")
    en101 = next(x for x in courses if x["code"] == "EN101")

    # ---------- 作业 ----------
    r = c.get("/api/v1/assignments", headers=H(s1))
    assignments = r.json() if r.status_code == 200 else []
    check("1 学生作业列表 → 200 且有 3 条", r.status_code == 200 and len(assignments) == 3, len(assignments))

    target = next((a for a in assignments if a["course_name"] == "数据结构" and "第 2 章" in a["title"]), None)
    check("2 作业含截止时间与课程名", target is not None and bool(target["deadline"]), target["deadline"] if target else None)

    r = c.get(f"/api/v1/assignments/{target['id']}", headers=H(s1))
    check("3 作业详情 → 200 submitted=false", r.status_code == 200 and r.json()["submitted"] is False, r.status_code)

    late_item = next((a for a in c.get("/api/v1/assignments", headers=H(s3)).json()
                      if a["title"].startswith("第 1 章")), None)
    check("4 种子里的迟交标记可读（2024003 第 1 章 is_late=true）",
          late_item is not None and late_item["is_late"] is True, late_item["is_late"] if late_item else None)

    r = c.post("/api/v1/assignments", json={"course_id": cs101["id"], "title": "第 3 章 树与遍历",
                                            "content": "实现二叉树前中后序遍历，并说明递归与非递归差异。",
                                            "deadline": "2026-12-28 23:59:59"}, headers=H(t1))
    new_assignment = r.json().get("id") if r.status_code == 200 else None
    check("5 教师发布作业 → 200", r.status_code == 200, f"{r.status_code}")

    r = c.post("/api/v1/assignments", json={"course_id": cs101["id"], "title": "越权作业",
                                            "content": "x", "deadline": "2026-12-28 23:59:59"}, headers=H(t2))
    check("6 教师给他人课程发布 → 403 FORBIDDEN",
          r.status_code == 403 and r.json().get("code") == "FORBIDDEN", f"{r.status_code} {r.json().get('code')}")

    r = c.post("/api/v1/assignments", json={"course_id": cs101["id"], "title": "格式错误",
                                            "content": "x", "deadline": "2026/12/28"}, headers=H(t1))
    check("7 截止时间格式错误 → 400 INVALID_DEADLINE",
          r.status_code == 400 and r.json().get("code") == "INVALID_DEADLINE", f"{r.status_code} {r.json().get('code')}")

    r = c.post(f"/api/v1/assignments/{new_assignment}/submissions", json={"content_text": "先序遍历根左右..."},
               headers=H(s8))
    check("8 未选课学生提交 → 403 NOT_ENROLLED",
          r.status_code == 403 and r.json().get("code") == "NOT_ENROLLED", f"{r.status_code} {r.json().get('code')}")

    r = c.post(f"/api/v1/assignments/{new_assignment}/submissions",
               json={"content_text": "递归实现前中后序，非递归用栈模拟。"}, headers=H(s1))
    first_sub = r.json().get("submission_id") if r.status_code == 200 else None
    check("9 学生提交作业 → 200 且非迟交", r.status_code == 200 and r.json().get("is_late") is False,
          f'{r.status_code} is_late={r.json().get("is_late")}')

    r = c.post(f"/api/v1/assignments/{new_assignment}/submissions",
               json={"content_text": "重写：补上了层序遍历，并对比了递归与非递归的栈深度。"}, headers=H(s1))
    check("10 重复提交 → 覆盖更新（submission_id 不变）",
          r.status_code == 200 and r.json().get("submission_id") == first_sub,
          f'{r.json().get("submission_id")} vs {first_sub}')

    r = c.get(f"/api/v1/assignments/{new_assignment}/submissions", headers=H(t1))
    subs = r.json() if r.status_code == 200 else []
    check("11 教师查看提交列表 → 含 2024001", r.status_code == 200 and any(x["student_no"] == "2024001" for x in subs),
          len(subs))

    r = c.get(f"/api/v1/assignments/{new_assignment}/submissions", headers=H(t2))
    check("12 非任课教师查提交 → 403", r.status_code == 403, r.status_code)

    r = c.post(f"/api/v1/submissions/{first_sub}/review", json={"score": 88, "teacher_comment": "思路清楚，补一句栈深度对比更好。"},
               headers=H(t1))
    check("13 教师批阅 → 200 status=reviewed", r.status_code == 200 and r.json().get("status") == "reviewed",
          f"{r.status_code} {r.json().get('status')}")

    r = c.post(f"/api/v1/submissions/{first_sub}/review", json={"score": 101}, headers=H(t1))
    check("14 分数 101 → 422", r.status_code == 422, r.status_code)

    r = c.post(f"/api/v1/submissions/{first_sub}/review", json={"score": 80}, headers=H(t2))
    check("15 非任课教师批阅 → 403", r.status_code == 403, r.status_code)

    r = c.post(f"/api/v1/submissions/{first_sub}/ai-feedback", headers=H(t1))
    ai = r.json() if r.status_code == 200 else {}
    check("16 无 Key 时 AI 反馈 → 200 degraded=true 且有文案",
          r.status_code == 200 and ai.get("degraded") is True and len(ai.get("ai_comment", "")) > 10,
          f'{r.status_code} source={ai.get("source")} len={len(ai.get("ai_comment", ""))}')

    r = c.get(f"/api/v1/assignments/{new_assignment}", headers=H(s1))
    detail = r.json() if r.status_code == 200 else {}
    check("17 学生看到分数 / 教师评语 / AI 反馈",
          detail.get("score") == 88.0 and bool(detail.get("teacher_comment")) and bool(detail.get("ai_comment")),
          f'score={detail.get("score")}')

    # ---------- 成绩 ----------
    r = c.get("/api/v1/grades/my", headers=H(s1))
    my = r.json() if r.status_code == 200 else {}
    check("18 我的成绩 → 3 门，平均分 86.8（89.2/86.8/84.4）", r.status_code == 200 and len(my.get("items", [])) == 3
          and my.get("avg_score") == 86.8, f'{len(my.get("items", []))} avg={my.get("avg_score")}')

    r = c.get("/api/v1/grades/my", headers=H(s3))
    my3 = r.json()
    check("19 2024003 预警门数 ≥1（CS101 53.0）", my3.get("warning_count", 0) >= 1
          and any(i["final"] == 53.0 and i["is_warning"] for i in my3["items"]),
          [(i["name"], i["final"]) for i in my3["items"]])

    r = c.get(f"/api/v1/courses/{cs101['id']}/grades", headers=H(t1))
    rows = r.json() if r.status_code == 200 else []
    check("20 教师查课程成绩 → 6 名已选学生", r.status_code == 200 and len(rows) == 6, len(rows))

    r = c.get(f"/api/v1/courses/{cs101['id']}/grades", headers=H(t2))
    check("21 非任课教师查成绩 → 403", r.status_code == 403, r.status_code)

    student_ids = {x["student_no"]: x["student_id"] for x in rows}
    r = c.put(f"/api/v1/courses/{cs101['id']}/grades",
              json={"items": [{"student_id": student_ids["2024002"], "usual": 50, "exam": 60},
                              {"student_id": student_ids["2024004"], "usual": 70}]},
              headers=H(t1))
    batch = r.json() if r.status_code == 200 else {}
    check("22 批量录入 → updated=2", r.status_code == 200 and batch.get("updated") == 2, batch)

    r = c.get(f"/api/v1/courses/{cs101['id']}/grades", headers=H(t1))
    updated_row = next(x for x in r.json() if x["student_no"] == "2024002")
    check("23 总评 = 0.4*50 + 0.6*60 = 56.0（生成列）", updated_row["final"] == 56.0 and updated_row["is_warning"],
          f'{updated_row["usual"]}/{updated_row["exam"]} -> {updated_row["final"]}')

    r = c.put(f"/api/v1/courses/{cs101['id']}/grades",
              json={"items": [{"student_id": student_ids["2024002"], "usual": 50, "exam": 60},
                              {"student_id": 999999, "usual": 80}]},
              headers=H(t1))
    batch = r.json() if r.status_code == 200 else {}
    check("24 批量含未选课学生 → failed 1 条并给原因",
          batch.get("updated") == 1 and len(batch.get("failed", [])) == 1, batch.get("failed"))

    r = c.put(f"/api/v1/courses/{cs101['id']}/grades", json={"items": [{"student_id": student_ids["2024001"], "usual": 90}]},
              headers=H(t2))
    check("25 非任课教师批量录入 → 403", r.status_code == 403, r.status_code)

    # ---------- 预警 ----------
    r = c.get("/api/v1/grades/alerts", headers=H(s3))
    alerts3 = r.json()
    check("26 学生预警 → 1 条 CS101（53.0）", alerts3.get("count") == 1 and alerts3["items"][0]["final"] == 53.0,
          [(i["course_name"], i["final"]) for i in alerts3["items"]])

    r = c.get("/api/v1/grades/alerts", headers=H(s1))
    check("27 无预警学生 → count=0", r.json().get("count") == 0, r.json().get("count"))

    r = c.get("/api/v1/grades/alerts", params={"course_id": cs101["id"]}, headers=H(t1))
    course_alerts = r.json()
    names = {i["student_no"] for i in course_alerts["items"]}
    check("28 教师按课程预警 → 含 2024003 与 2024006",
          {"2024003", "2024006"} <= names, sorted(names))

    r = c.get("/api/v1/grades/alerts", headers=H(at))
    check("29 管理员全局预警 → count ≥ 2 且阈值 60",
          r.json().get("count") >= 2 and r.json().get("threshold") == 60.0, r.json().get("count"))

    r = c.get("/api/v1/grades/alerts", params={"course_id": cs101["id"]}, headers=H(t2))
    check("30 教师查他人课程预警 → 403", r.status_code == 403, r.status_code)

    # ---------- 落库侧证 ----------
    db = SessionLocal()
    try:
        logs = db.execute(text("SELECT status, COUNT(*) FROM ai_call_log GROUP BY status")).fetchall()
        checks = db.execute(text("SELECT COUNT(*) FROM submission_review WHERE ai_comment IS NOT NULL")).scalar()
        print(f"  [落库] ai_call_log: {logs}")
        print(f"  [落库] 带 AI 反馈的批阅记录: {checks}")
        check("31 AI 调用已落日志（降级也记）", sum(n for _, n in logs) >= 1, logs)
    finally:
        db.close()

    passed = sum(1 for x in results if x)
    print(f"\n结果：{passed}/{len(results)} 通过")
    return 0 if passed == len(results) else 2


if __name__ == "__main__":
    raise SystemExit(main())