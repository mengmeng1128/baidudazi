"""批次2-1 断言：班级空间（签到 / 点名 / 提问 / 讨论），16 条。

前置：后端已启动；数据库已建 5 张 class_* 表。
运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch2a.py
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


c = httpx.Client(timeout=25.0)


def auth(t: str) -> dict:
    return {"Authorization": f"Bearer {t}"}


def login(username: str) -> str:
    return c.post(f"{API}/auth/login", json={"username": username, "password": DEMO}).json().get("access_token", "")


def find_unenrolled(cs_id: int, token_t1: str) -> str | None:
    """找一个没选 CS101 的学生（用教师名单对照）。"""
    r = c.get(f"{API}/courses/{cs_id}/students", headers=auth(token_t1))
    enrolled = {x["student_no"] for x in r.json()} if r.status_code == 200 else set()
    for no in ("2024002", "2024003", "2024004", "2024005", "2024006", "2024007", "2024008"):
        if no not in enrolled:
            return no
    return None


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
r = c.get(f"{API}/courses/{cs_id}/checkins")
check("2 未登录访问签到列表 401", r.status_code == 401, r.status_code)

# 3 教师发起签到
r = c.post(f"{API}/courses/{cs_id}/checkins", headers=h_t1, json={"title": "第 2 章随堂签到", "minutes": 10})
ck = r.json() if r.status_code == 201 else {}
check(
    "3 教师发起签到 201，4 位码 + 开放中 + 带在选人数",
    r.status_code == 201 and len(ck.get("code", "")) == 4 and ck.get("is_open") is True and ck.get("total", 0) >= 1,
    r.text[:200],
)
ck_id, ck_code = ck.get("id", 0), ck.get("code", "")
total = ck.get("total", 0)

# 4 学生正确码签到
r = c.post(f"{API}/checkins/{ck_id}/checkin", headers=h_s1, json={"code": ck_code})
first = r.json() if r.status_code == 200 else {}
check(
    "4 学生凭正确码签到 200 且计数 1",
    r.status_code == 200 and first.get("checked") is True and first.get("checked_count") == 1,
    r.text[:160],
)

# 5 重复签到幂等
r = c.post(f"{API}/checkins/{ck_id}/checkin", headers=h_s1, json={"code": ck_code})
second = r.json() if r.status_code == 200 else {}
check(
    "5 重复签到幂等（时间相同、计数仍 1）",
    second.get("checked_at") == first.get("checked_at") and second.get("checked_count") == 1,
    f"{first} vs {second}",
)

# 6 错误码
r = c.post(f"{API}/checkins/{ck_id}/checkin", headers=h_s1, json={"code": "0000" if ck_code != "0000" else "1111"})
check("6 错误签到码 400 WRONG_CODE", r.status_code == 400 and r.json().get("code") == "WRONG_CODE", r.text[:120])

# 7 未选课学生签到 403
unenrolled = find_unenrolled(cs_id, t1)
if unenrolled:
    tk = login(unenrolled)
    r = c.post(f"{API}/checkins/{ck_id}/checkin", headers=auth(tk), json={"code": ck_code})
    check(f"7 未选课学生 {unenrolled} 签到 403 NOT_ENROLLED", r.status_code == 403 and r.json().get("code") == "NOT_ENROLLED", r.text[:120])
else:
    check("7 未选课学生签到 403 NOT_ENROLLED", False, "所有学生都选了 CS101（条件不成立）")

# 8 教师看签到详情含名单
r = c.get(f"{API}/checkins/{ck_id}", headers=h_t1)
det = r.json() if r.status_code == 200 else {}
names = [x.get("name") for x in det.get("records", [])]
check(
    "8 教师签到详情含已签到名单（检查人数与 checked 一致）",
    r.status_code == 200 and det.get("checked") == 1 and len(det.get("records", [])) == 1 and bool(names),
    r.text[:200],
)

# 9 随机点名
r = c.post(f"{API}/courses/{cs_id}/rollcalls/random", headers=h_t1)
cand = r.json() if r.status_code == 200 else {}
check(
    "9 随机点名返回本课学生（学号/姓名/班级）",
    r.status_code == 200 and cand.get("student_id") and bool(cand.get("student_no")) and bool(cand.get("name")),
    r.text[:160],
)

# 10 记录点名结果
r = c.post(
    f"{API}/courses/{cs_id}/rollcalls",
    headers=h_t1,
    json={"student_id": cand.get("student_id", 0), "result": "present"},
)
rc = r.json() if r.status_code == 201 else {}
check("10 记录点名 present 201", r.status_code == 201 and rc.get("result") == "present", r.text[:160])

# 11 非法点名结果
r = c.post(f"{API}/courses/{cs_id}/rollcalls", headers=h_t1, json={"student_id": cand.get("student_id", 0), "result": "late2"})
check("11 非法点名结果 400 INVALID_RESULT", r.status_code == 400 and r.json().get("code") == "INVALID_RESULT", r.text[:120])

# 12 学生提问
r = c.post(f"{API}/courses/{cs_id}/questions", headers=h_s1, json={"content": "老师，链表的删除为什么要先找前驱？"})
q = r.json() if r.status_code == 201 else {}
check("12 学生提问 201 且 status=open", r.status_code == 201 and q.get("status") == "open", r.text[:160])

# 13 教师回答
r = c.post(f"{API}/questions/{q.get('id', 0)}/answer", headers=h_t1, json={"answer": "因为单链表只能顺着 next 往后走，要改前驱的 next 指针。"})
ans = r.json() if r.status_code == 200 else {}
check(
    "13 教师回答 200 且 status=answered 带回答内容",
    r.status_code == 200 and ans.get("status") == "answered" and "前驱" in ans.get("answer", ""),
    r.text[:200],
)

# 14 讨论：学生 + 教师各发一条，列表可见两条
r1 = c.post(f"{API}/courses/{cs_id}/discussions", headers=h_s1, json={"content": "这周的链表作业大家做到第几题了？"})
r2 = c.post(f"{API}/courses/{cs_id}/discussions", headers=h_t1, json={"content": "有问题可以先在讨论区互帮，我晚上统一回。"})
lst = c.get(f"{API}/courses/{cs_id}/discussions", headers=h_s1).json()
check(
    "14 讨论：学生与教师各发一条且列表可见",
    r1.status_code == 201 and r2.status_code == 201 and len(lst) >= 2
    and any(x.get("role") == "teacher" for x in lst),
    f"{r1.status_code}/{r2.status_code}/{len(lst)}",
)

# 15 他人课程越权
t2 = login("T2002")
r = c.post(f"{API}/courses/{cs_id}/checkins", headers=auth(t2), json={"title": "越权签到"})
check("15 他人课程发起签到 403 FORBIDDEN", r.status_code == 403 and r.json().get("code") == "FORBIDDEN", r.text[:120])

# 16 学生不能发起签到
r = c.post(f"{API}/courses/{cs_id}/checkins", headers=h_s1, json={"title": "学生签到"})
check("16 学生发起签到 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:120])

# 清理：班级空间表在种子里没有数据，直接清空本次产生的记录
conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password=os.environ.get("DB_PASSWORD", ""),
                       database="ai_edu_jw", charset="utf8mb4", autocommit=True)
try:
    with conn.cursor() as cur:
        for table in ("class_checkin_record", "class_checkin", "class_rollcall", "class_question", "class_discussion"):
            cur.execute(f"DELETE FROM {table}")
finally:
    conn.close()

print(f"\n== 批次2-1 断言：通过 {len(PASS)} / {len(PASS) + len(FAIL)} ==")
if FAIL:
    for f in FAIL:
        print(" -", f)
    raise SystemExit(1)
print("全部通过")