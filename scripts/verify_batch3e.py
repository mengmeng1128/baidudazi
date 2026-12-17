"""批次3-3 断言：班级分组 + 作业分发（13 条）。

运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch3e.py
"""
import os
import httpx

BASE = "http://127.0.0.1:8000"
API = BASE + "/api/v1"
DEMO = "Demo@123"
PASS: list[str] = []
FAIL: list[str] = []


def check(name: str, cond: bool, info="") -> None:
    if cond:
        PASS.append(name)
        print(f"PASS {name}")
    else:
        FAIL.append(name)
        print(f"FAIL {name} | {info}")


c = httpx.Client(timeout=25.0)


def auth(t: str) -> dict:
    return {"Authorization": f"Bearer {t}"}


def login(username: str) -> str:
    return c.post(f"{API}/auth/login", json={"username": username, "password": DEMO}).json().get("access_token", "")


def sid_of(token: str, course_id: int) -> dict[str, int]:
    rows = c.get(f"{API}/courses/{course_id}/students", headers=auth(token)).json()
    return {r["student_no"]: r["student_id"] for r in rows}


r = c.get(f"{API}/meta/health")
check("1 health 200 且 db=ok", r.status_code == 200 and r.json().get("db") == "ok", r.text[:120])

t1 = login("T2001")
h_t1 = auth(t1)
cs = next((x for x in c.get(f"{API}/courses", headers=h_t1).json() if x["code"] == "CS101"), None)
cs_id = cs["id"]
ids = sid_of(t1, cs_id)

r = c.post(f"{API}/courses/{cs_id}/classes", json={"name": "1 班", "student_ids": [ids["2024001"]]})
check("2 未登录建组 401", r.status_code == 401, r.status_code)

# 清理历史同名组，避免重复运行冲突（直接 SQL 级清理由脚本末尾负责，这里先尝试创建）
r = c.post(
    f"{API}/courses/{cs_id}/classes",
    headers=h_t1,
    json={"name": "1 班", "note": "演示分组", "student_ids": [ids["2024001"], ids["2024003"]]},
)
cls = r.json() if r.status_code == 201 else {}
check("3 教师建组 201 且成员 2 人", r.status_code == 201 and cls.get("member_count") == 2, r.text[:200])

r = c.post(
    f"{API}/courses/{cs_id}/classes",
    headers=h_t1,
    json={"name": "1 班", "student_ids": [ids["2024001"]]},
)
check("4 同名分组 409 CLASS_NAME_TAKEN", r.status_code == 409 and r.json().get("code") == "CLASS_NAME_TAKEN", r.text[:160])

r = c.post(
    f"{API}/courses/{cs_id}/classes",
    headers=h_t1,
    json={"name": "外部班", "student_ids": [99999]},
)
check("5 成员不在本课 403 NOT_ENROLLED", r.status_code == 403 and r.json().get("code") == "NOT_ENROLLED", r.text[:160])

r = c.get(f"{API}/courses/{cs_id}/classes", headers=h_t1)
groups = r.json() if r.status_code == 200 else []
hit = next((g for g in groups if g["name"] == "1 班"), None)
check(
    "6 分组列表返回该组且带成员学号",
    r.status_code == 200 and bool(hit)
    and {m["student_no"] for m in hit["members"]} == {"2024001", "2024003"},
    str(groups)[:220],
)

t2 = login("T2002")
r = c.get(f"{API}/courses/{cs_id}/classes", headers=auth(t2))
check("7 他人课程分组 403 FORBIDDEN", r.status_code == 403 and r.json().get("code") == "FORBIDDEN", r.text[:140])

s1 = login("2024001")
r = c.post(f"{API}/courses/{cs_id}/classes", headers=auth(s1), json={"name": "学生班", "student_ids": [ids["2024001"]]})
check("8 学生建组 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:140])

a_list = c.get(f"{API}/assignments", params={"course_id": cs_id}, headers=h_t1).json()
aid = a_list[0]["id"] if a_list else 0

r = c.post(f"{API}/assignments/{aid}/distribute", headers=h_t1, json={"class_ids": [cls.get("id")]})
d = r.json() if r.status_code == 200 else {}
check(
    "9 分发到「1 班」：visible_to_all=false 且目标 1 个",
    r.status_code == 200 and d.get("visible_to_all") is False and len(d.get("targets") or []) == 1,
    r.text[:220],
)

s3 = login("2024003")
s6 = login("2024006")
in_list = [x["id"] for x in c.get(f"{API}/assignments", headers=auth(s3)).json()]
out_list = [x["id"] for x in c.get(f"{API}/assignments", headers=auth(s6)).json()]
check("10 组内学生仍可见该作业", aid in in_list, str(in_list))
check("11 组外学生看不到该作业", aid not in out_list, str(out_list))

r = c.get(f"{API}/assignments/{aid}/targets", headers=auth(s6))
check("12 学生可查分发目标（只读）", r.status_code == 200 and r.json().get("visible_to_all") is False, r.text[:160])

r = c.post(f"{API}/assignments/{aid}/distribute", headers=h_t1, json={"class_ids": [99999]})
check("13 非法分组 400 INVALID_CLASS", r.status_code == 400 and r.json().get("code") == "INVALID_CLASS", r.text[:160])

# 撤销分发，恢复全课可见（保持种子干净）
r = c.post(f"{API}/assignments/{aid}/distribute", headers=h_t1, json={"class_ids": []})
back = [x["id"] for x in c.get(f"{API}/assignments", headers=auth(s6)).json()]
check("14 撤销分发后组外学生恢复可见", r.status_code == 200 and aid in back, r.text[:120])

print(f"\n== 批次3-3 断言：通过 {len(PASS)} / {len(PASS) + len(FAIL)} ==")
if FAIL:
    for f in FAIL:
        print(" -", f)
    raise SystemExit(1)
print("全部通过")