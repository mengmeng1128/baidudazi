"""批次3-2 断言：学生画像聚合（9 条）。

运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch3c.py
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


r = c.get(f"{API}/meta/health")
check("1 health 200 且 db=ok", r.status_code == 200 and r.json().get("db") == "ok", r.text[:120])

t1 = login("T2001")
h_t1 = auth(t1)
cs_id = next((x["id"] for x in c.get(f"{API}/courses", headers=h_t1).json() if x["code"] == "CS101"), 0)

r = c.get(f"{API}/courses/{cs_id}/student-profiles")
check("2 未登录访问画像 401", r.status_code == 401, r.status_code)

r = c.get(f"{API}/courses/{cs_id}/student-profiles", headers=h_t1)
rows = r.json() if r.status_code == 200 else []
check(
    "3 教师拿到画像列表且字段齐全",
    r.status_code == 200 and len(rows) >= 1
    and all(k in rows[0] for k in ("student_no", "name", "final_score", "assignment_total", "submitted",
                                   "missing", "late", "focus_minutes", "checkin_total", "checkin_done",
                                   "whispers", "is_warning")),
    r.text[:260],
)

by_no = {x["student_no"]: x for x in rows}

w = by_no.get("2024003")
check(
    "4 2024003 总评≈53.0 且 is_warning=true",
    bool(w) and w.get("final_score") is not None and abs(w["final_score"] - 53.0) < 0.6 and w.get("is_warning") is True,
    str(w)[:200],
)

n = by_no.get("2024001")
check(
    "5 2024001 总评≈88.8 且无预警",
    bool(n) and n.get("final_score") is not None and abs(n["final_score"] - 88.8) < 0.6 and n.get("is_warning") is False,
    str(n)[:200],
)

check(
    "6 作业总数与该课作业数一致（CS101 为 2）且缺失数合理",
    bool(n) and n.get("assignment_total") == 2 and n.get("missing") == max(0, 2 - (n.get("submitted") or 0)),
    str(n)[:200],
)

s1 = login("2024001")
r = c.get(f"{API}/courses/{cs_id}/student-profiles", headers=auth(s1))
check("7 学生访问画像 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:140])

t2 = login("T2002")
r = c.get(f"{API}/courses/{cs_id}/student-profiles", headers=auth(t2))
check("8 他人课程画像 403 FORBIDDEN", r.status_code == 403 and r.json().get("code") == "FORBIDDEN", r.text[:140])

r = c.get(f"{API}/courses/99999/student-profiles", headers=h_t1)
check("9 不存在课程 404 NOT_FOUND", r.status_code == 404 and r.json().get("code") == "NOT_FOUND", r.text[:140])

print(f"\n== 批次3-2 断言：通过 {len(PASS)} / {len(PASS) + len(FAIL)} ==")
if FAIL:
    for f in FAIL:
        print(" -", f)
    raise SystemExit(1)
print("全部通过")