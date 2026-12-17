"""批次3-1 断言：AI 情绪树洞（埋心事 / AI 回应 / 教师介入 / 管理员审核），14 条。

运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch3a.py
"""
import os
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


c = httpx.Client(timeout=30.0)


def auth(t: str) -> dict:
    return {"Authorization": f"Bearer {t}"}


def login(username: str) -> str:
    return c.post(f"{API}/auth/login", json={"username": username, "password": DEMO}).json().get("access_token", "")


# 1 health
r = c.get(f"{API}/meta/health")
check("1 health 200 且 db=ok", r.status_code == 200 and r.json().get("db") == "ok", r.text[:120])

t1 = login("T2001")
h_t1 = auth(t1)
s1 = login("2024001")
h_s1 = auth(s1)
admin = login("admin")
h_admin = auth(admin)

cs_id = next((x["id"] for x in c.get(f"{API}/courses", headers=h_t1).json() if x["code"] == "CS101"), 0)

# 2 未登录
r = c.get(f"{API}/mood/whispers/my")
check("2 未登录看心事 401", r.status_code == 401, r.status_code)

# 3 学生埋心事（叶尖）
r = c.post(
    f"{API}/mood/whispers",
    headers=h_s1,
    json={"course_id": cs_id, "content": "这周期中考试和作业堆在一起，有点喘不过气。", "branch": "leaf", "slot": 3, "mood": "anxious"},
)
w = r.json() if r.status_code == 201 else {}
check(
    "3 埋心事 201（pending + AI 回一句 + 标降级）",
    r.status_code == 201 and w.get("status") == "pending" and bool(w.get("ai_reply"))
    and w.get("ai_degraded") is True and w.get("mine") is True,
    r.text[:240],
)
wid = w.get("id", 0)
ai_reply = w.get("ai_reply", "")

# 4 内容过短
r = c.post(f"{API}/mood/whispers", headers=h_s1, json={"course_id": cs_id, "content": "烦", "branch": "leaf"})
check("4 内容过短 422", r.status_code == 422, r.status_code)

# 5 非法埋藏位置
r = c.post(f"{API}/mood/whispers", headers=h_s1, json={"course_id": cs_id, "content": "测试一下非法位置参数", "branch": "root"})
check("5 非法位置 400 INVALID_BRANCH", r.status_code == 400 and r.json().get("code") == "INVALID_BRANCH", r.text[:140])

# 6 非法心情
r = c.post(f"{API}/mood/whispers", headers=h_s1, json={"course_id": cs_id, "content": "测试一下非法心情参数", "branch": "trunk", "mood": "happy"})
check("6 非法心情 400 INVALID_MOOD", r.status_code == 400 and r.json().get("code") == "INVALID_MOOD", r.text[:140])

# 7 未选课学生不能埋
r = c.get(f"{API}/courses/{cs_id}/students", headers=h_t1)
enrolled = {x["student_no"] for x in r.json()} if r.status_code == 200 else set()
unenrolled = next((n for n in ("2024002", "2024003", "2024004", "2024005", "2024006", "2024007", "2024008") if n not in enrolled), None)
if unenrolled:
    r = c.post(f"{API}/mood/whispers", headers=auth(login(unenrolled)), json={"course_id": cs_id, "content": "我不在这门课但想埋心事试试", "branch": "leaf"})
    check(f"7 未选课学生 {unenrolled} 埋心事 403 NOT_ENROLLED", r.status_code == 403 and r.json().get("code") == "NOT_ENROLLED", r.text[:140])
else:
    check("7 未选课学生埋心事 403 NOT_ENROLLED", False, "所有学生都选了 CS101")

# 8 我的心事能看到 AI 回应
r = c.get(f"{API}/mood/whispers/my", headers=h_s1)
mine = r.json() if r.status_code == 200 else []
target = next((x for x in mine if x.get("id") == wid), None)
check(
    "8 学生「我的心事」含该条且 AI 回应一致",
    bool(target) and target.get("ai_reply") == ai_reply and target.get("status") == "pending",
    r.text[:220],
)

# 9 教师看不到未审核的心事
r = c.get(f"{API}/courses/{cs_id}/mood/whispers", headers=h_t1)
tea_list = r.json() if r.status_code == 200 else []
check(
    "9 教师列表不含未审核心事（隐私保护）",
    r.status_code == 200 and all(x.get("id") != wid for x in tea_list),
    f"count={len(tea_list)}",
)

# 10 教师不能回复未审核的心事
r = c.post(f"{API}/mood/whispers/{wid}/teacher-reply", headers=h_t1, json={"reply": "先别急，我们聊聊。"})
check("10 未审核时教师回复 409 WHISPER_NOT_APPROVED", r.status_code == 409 and r.json().get("code") == "WHISPER_NOT_APPROVED", r.text[:140])

# 11 管理员审核列表能看到 pending
r = c.get(f"{API}/admin/mood/whispers", headers=h_admin, params={"status": "pending"})
pend = r.json() if r.status_code == 200 else []
check(
    "11 管理员 pending 列表含该条（可见原文）",
    any(x.get("id") == wid and x.get("content", "").startswith("这周期中考试") for x in pend),
    r.text[:220],
)

# 12 管理员通过审核
r = c.post(f"{API}/admin/mood/whispers/{wid}/review", headers=h_admin, json={"status": "approved"})
rv = r.json() if r.status_code == 200 else {}
check("12 审核通过 200 且 status=approved", r.status_code == 200 and rv.get("status") == "approved", r.text[:160])

# 13 教师可见并通过审核后可介入
r = c.get(f"{API}/courses/{cs_id}/mood/whispers", headers=h_t1)
tea_list = r.json() if r.status_code == 200 else []
row = next((x for x in tea_list if x.get("id") == wid), None)
check(
    "13 教师可见已审核心事（匿名，不含学生名）",
    bool(row) and row.get("content") is not None and row.get("mine") is False,
    str(row)[:200],
)
r = c.post(f"{API}/mood/whispers/{wid}/teacher-reply", headers=h_t1, json={"reply": "考试周确实压力大，你可以先列三件最重要的事，我们课后聊十分钟。"})
rep = r.json() if r.status_code == 200 else {}
check(
    "14 教师介入 200 且带回复内容与老师姓名",
    r.status_code == 200 and "考试周" in (rep.get("teacher_reply") or "") and bool(rep.get("teacher_name")),
    r.text[:220],
)

# 15 驳回必须给理由
r = c.post(f"{API}/admin/mood/whispers/{wid}/review", headers=h_admin, json={"status": "rejected"})
check("15 驳回无理由 400 REASON_REQUIRED", r.status_code == 400 and r.json().get("code") == "REASON_REQUIRED", r.text[:140])

# 16 学生不能进教师视角 / 教师不能审核
r = c.get(f"{API}/courses/{cs_id}/mood/whispers", headers=h_s1)
check("16 学生访问班级树洞 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:140])
r = c.post(f"{API}/admin/mood/whispers/{wid}/review", headers=h_t1, json={"status": "approved"})
check("17 教师调审核 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:140])
r = c.get(f"{API}/admin/mood/whispers", headers=auth(login("2024002")))
check("18 学生访问审核列表 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:140])

# 清理
conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password=os.environ.get("DB_PASSWORD", ""),
                       database="ai_edu_jw", charset="utf8mb4", autocommit=True)
try:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM mood_whisper")
finally:
    conn.close()

total = len(PASS) + len(FAIL)
print(f"\n== 批次3-1 断言：通过 {len(PASS)} / {total} ==")
if FAIL:
    for f in FAIL:
        print(" -", f)
    raise SystemExit(1)
print("全部通过")