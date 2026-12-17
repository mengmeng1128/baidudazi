"""批次1-4 断言：课前预习（教师发布/修改、学生查看/标记已读、隔离与校验），13 条。

前置：后端已启动；数据库已建 prestudy / prestudy_read（scripts/setup_db.py 会自动建）。
运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch1d.py
"""
import os
import httpx
import pymysql

BASE = "http://127.0.0.1:8000"
API = BASE + "/api/v1"
PASS: list[str] = []
FAIL: list[str] = []
DEMO = "Demo@123"


def check(name: str, cond: bool, info="") -> None:
    if cond:
        PASS.append(name)
        print(f"PASS {name}")
    else:
        FAIL.append(name)
        print(f"FAIL {name} | {info}")


c = httpx.Client(timeout=25.0)


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def login(username: str) -> str:
    r = c.post(f"{API}/auth/login", json={"username": username, "password": DEMO})
    return r.json().get("access_token", "")


# 1 health
r = c.get(f"{API}/meta/health")
check("1 health 200 且 db=ok", r.status_code == 200 and r.json().get("db") == "ok", r.text[:120])

# 2 未登录
r = c.get(f"{API}/prestudies/my")
check("2 未登录 GET /prestudies/my 401", r.status_code == 401, r.status_code)

t1 = login("T2001")
h_t1 = auth(t1)
s1 = login("2024001")
h_s1 = auth(s1)

# 取 CS101 的 id
r = c.get(f"{API}/courses", headers=h_t1)
courses = r.json() if r.status_code == 200 else []
cs101 = next((x for x in courses if x.get("code") == "CS101"), None)
check("3 教师能取到 CS101 课程", bool(cs101), r.text[:160])
cs_id = cs101["id"] if cs101 else 0

# 4 教师发布预习
r = c.post(
    f"{API}/courses/{cs_id}/prestudies",
    headers=h_t1,
    json={
        "title": "断言用预习任务",
        "content": "阅读 3.1 节，写出两个边界的处理思路。",
        "resource_url": "https://example.com/x",
        "deadline": "2026-12-28 20:00:00",
    },
)
created = r.json() if r.status_code == 201 else {}
check(
    "4 教师发布预习 201 且返回 course_name/read_count",
    r.status_code == 201 and created.get("title") == "断言用预习任务"
    and created.get("course_name") == cs101.get("name") and created.get("read_count") == 0,
    r.text[:200],
)
pid = created.get("id", 0)

# 5 学生我的预习能看到且未读
r = c.get(f"{API}/prestudies/my", headers=h_s1)
mine = r.json() if r.status_code == 200 else []
target = next((x for x in mine if x.get("id") == pid), None)
check("5 学生「我的预习」含该条且 is_read=false", bool(target) and target.get("is_read") is False, r.text[:200])

# 6 标记已读
r = c.post(f"{API}/prestudies/{pid}/read", headers=h_s1)
first = r.json() if r.status_code == 200 else {}
check("6 学生标记已读 200 且 is_read=true", r.status_code == 200 and first.get("is_read") is True, r.text[:160])

# 7 幂等：再标一次 read_at 不变
r = c.post(f"{API}/prestudies/{pid}/read", headers=h_s1)
second = r.json() if r.status_code == 200 else {}
check(
    "7 重复标记幂等（read_at 相同）",
    second.get("read_at") == first.get("read_at") and bool(first.get("read_at")),
    f"{first} vs {second}",
)

# 8 教师看课程预习：read_count 已变 1，class_size 等于在选人数
r = c.get(f"{API}/courses/{cs_id}/prestudies", headers=h_t1)
lst = r.json() if r.status_code == 200 else []
row = next((x for x in lst if x.get("id") == pid), None)
check(
    "8 教师端 read_count=1 且带 class_size",
    bool(row) and row.get("read_count") == 1 and row.get("class_size", 0) >= 1,
    str(row)[:200],
)

# 9 未选课学生看不到（遍历学生找一个未选 CS101 的）
unenrolled = None
for no in ("2024002", "2024003", "2024004", "2024005", "2024006", "2024007", "2024008"):
    tk = login(no)
    if not tk:
        continue
    rr = c.get(f"{API}/courses/{cs_id}/prestudies", headers=auth(tk))
    if rr.status_code == 403 and rr.json().get("code") == "NOT_ENROLLED":
        unenrolled = no
        break
if unenrolled:
    check(f"9 未选课学生 {unenrolled} 访问 403 NOT_ENROLLED", True)
else:
    r = c.get(f"{API}/courses/{cs_id}/prestudies", headers=h_s1)
    check("9 未选课学生 403 NOT_ENROLLED", False, "所有学生都选了 CS101，未能验证（条件不成立）")

# 10 教师不能动他人课程
t2 = login("T2002")
r = c.post(
    f"{API}/courses/{cs_id}/prestudies",
    headers=auth(t2),
    json={"title": "越权预习", "content": "不应写入"},
)
check("10 他人课程发布 403 FORBIDDEN", r.status_code == 403 and r.json().get("code") == "FORBIDDEN", r.text[:120])

# 11 学生不能发布
r = c.post(f"{API}/courses/{cs_id}/prestudies", headers=h_s1, json={"title": "x", "content": "y"})
check("11 学生发布预习 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:120])

# 12 非法 deadline
r = c.post(
    f"{API}/courses/{cs_id}/prestudies",
    headers=h_t1,
    json={"title": "时间格式错", "content": "x", "deadline": "2026/12/28"},
)
check("12 非法时间 400 INVALID_DEADLINE", r.status_code == 400 and r.json().get("code") == "INVALID_DEADLINE", r.text[:120])

# 13 PATCH 改标题
r = c.patch(f"{API}/prestudies/{pid}", headers=h_t1, json={"title": "断言用预习任务（改）"})
check(
    "13 教师修改标题生效",
    r.status_code == 200 and r.json().get("title") == "断言用预习任务（改）",
    r.text[:160],
)

# 清理：删掉本次新建的预习（含级联的已读记录），保留种子数据
if pid:
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password=os.environ.get("DB_PASSWORD", ""),
                           database="ai_edu_jw", charset="utf8mb4", autocommit=True)
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM prestudy_read WHERE prestudy_id = %s", (pid,))
            cur.execute("DELETE FROM prestudy WHERE id = %s", (pid,))
    finally:
        conn.close()

print(f"\n== 批次1-4 断言：通过 {len(PASS)} / {len(PASS) + len(FAIL)} ==")
if FAIL:
    for f in FAIL:
        print(" -", f)
    raise SystemExit(1)
print("全部通过")