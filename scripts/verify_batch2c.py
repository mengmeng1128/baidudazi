"""批次2-2 断言：在线画图与教师评图（12 条）。

运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch2c.py
"""
import os
import json

import httpx
import pymysql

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


STROKES = json.dumps(
    [
        {"c": "#c96a3d", "w": 4, "p": [[60, 80], [120, 140], [180, 90]]},
        {"c": "#2c3e70", "w": 2, "p": [[200, 200], [260, 220]]},
    ],
    ensure_ascii=False,
)

# 1 health
r = c.get(f"{API}/meta/health")
check("1 health 200 且 db=ok", r.status_code == 200 and r.json().get("db") == "ok", r.text[:120])

t1 = login("T2001")
h_t1 = auth(t1)
s1 = login("2024001")
h_s1 = auth(s1)

r = c.get(f"{API}/courses", headers=h_t1)
cs101 = next((x for x in r.json() if x.get("code") == "CS101"), None)
cs_id = cs101["id"] if cs101 else 0

# 2 未登录
r = c.get(f"{API}/courses/{cs_id}/drawings")
check("2 未登录查看画作 401", r.status_code == 401, r.status_code)

# 3 学生保存画作
r = c.post(f"{API}/courses/{cs_id}/drawings", headers=h_s1, json={"title": "断言用画作", "strokes": STROKES})
dr = r.json() if r.status_code == 201 else {}
check(
    "3 学生保存画作 201 且回填课程名/学生名",
    r.status_code == 201 and dr.get("title") == "断言用画作" and dr.get("course_name") == cs101.get("name")
    and bool(dr.get("student_name")),
    r.text[:220],
)
did = dr.get("id", 0)

# 4 非法 JSON
r = c.post(f"{API}/courses/{cs_id}/drawings", headers=h_s1, json={"title": "坏数据", "strokes": "not-a-json"})
check("4 非法笔画 JSON 400 INVALID_STROKES", r.status_code == 400 and r.json().get("code") == "INVALID_STROKES", r.text[:140])

# 5 空笔画数组
r = c.post(f"{API}/courses/{cs_id}/drawings", headers=h_s1, json={"title": "空画", "strokes": "[]"})
check("5 空笔画 400 INVALID_STROKES", r.status_code == 400 and r.json().get("code") == "INVALID_STROKES", r.text[:140])

# 6 学生只看自己的
r = c.get(f"{API}/courses/{cs_id}/drawings", headers=h_s1)
mine = r.json() if r.status_code == 200 else []
s2 = login("2024002")
s2_draw = c.get(f"{API}/courses/{cs_id}/drawings", headers=auth(s2)).json() if s2 else []
check(
    "6 学生列表只含本人作品",
    all(x.get("student_id") == mine[0]["student_id"] for x in mine) if mine else False,
    f"mine={len(mine)} other={len(s2_draw)}",
)

# 7 教师看到全部（含学生名）
r = c.get(f"{API}/courses/{cs_id}/drawings", headers=h_t1)
allrows = r.json() if r.status_code == 200 else []
row = next((x for x in allrows if x.get("id") == did), None)
check("7 教师列表含该作品且带学号姓名", bool(row) and bool(row.get("student_no")) and bool(row.get("student_name")), str(row)[:200])

# 8 未选课学生不能交
unenrolled = None
r = c.get(f"{API}/courses/{cs_id}/students", headers=h_t1)
enrolled = {x["student_no"] for x in r.json()} if r.status_code == 200 else set()
for no in ("2024002", "2024003", "2024004", "2024005", "2024006", "2024007", "2024008"):
    if no not in enrolled:
        unenrolled = no
        break
if unenrolled:
    tk = login(unenrolled)
    r = c.post(f"{API}/courses/{cs_id}/drawings", headers=auth(tk), json={"title": "越界画", "strokes": STROKES})
    check(f"8 未选课学生 {unenrolled} 提交 403 NOT_ENROLLED", r.status_code == 403 and r.json().get("code") == "NOT_ENROLLED", r.text[:140])
else:
    check("8 未选课学生提交 403 NOT_ENROLLED", False, "所有学生都选了 CS101")

# 9 教师评图
r = c.post(f"{API}/drawings/{did}/review", headers=h_t1, json={"review": "线条很干净，坐标系可以再标一下。"})
rv = r.json() if r.status_code == 200 else {}
check(
    "9 教师评图 200 且 is_reviewed=true",
    r.status_code == 200 and rv.get("is_reviewed") is True and "坐标系" in rv.get("review", ""),
    r.text[:200],
)

# 10 学生能看到评语
r = c.get(f"{API}/courses/{cs_id}/drawings", headers=h_s1)
mine = r.json() if r.status_code == 200 else []
row = next((x for x in mine if x.get("id") == did), None)
check("10 学生端能看到教师评语", bool(row) and "坐标系" in row.get("review", ""), str(row)[:200])

# 11 他人课程评图 403
t2 = login("T2002")
r = c.post(f"{API}/drawings/{did}/review", headers=auth(t2), json={"review": "越权评语"})
check("11 他人课程评图 403 FORBIDDEN", r.status_code == 403 and r.json().get("code") == "FORBIDDEN", r.text[:120])

# 12 学生评图 403
r = c.post(f"{API}/drawings/{did}/review", headers=h_s1, json={"review": "自己评"})
check("12 学生对画作评图 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:120])

# 清理
conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password=os.environ.get("DB_PASSWORD", ""),
                       database="ai_edu_jw", charset="utf8mb4", autocommit=True)
try:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM draw_work")
finally:
    conn.close()

print(f"\n== 批次2-2 断言：通过 {len(PASS)} / {len(PASS) + len(FAIL)} ==")
if FAIL:
    for f in FAIL:
        print(" -", f)
    raise SystemExit(1)
print("全部通过")