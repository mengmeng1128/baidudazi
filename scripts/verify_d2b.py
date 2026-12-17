"""D2 后半接口断言：AI 助教 14 条 + 专注萌宠 17 条，共 31 条。

运行前置：
1) 后端已启动（127.0.0.1:8000），数据库为干净种子；
2) 环境变量 DB_PASSWORD 可用（脚本需要改 started_at 模拟真实耗时）。

脚本会修改种子数据（新增专注会话、改 started_at），跑完请执行
`python scripts/setup_db.py --reset` 复位演示数据。
"""
import os
import sys

import httpx
import pymysql

BASE = "http://127.0.0.1:8000/api/v1"
PASS: list[str] = []
FAIL: list[str] = []


def check(name: str, cond: bool, info="") -> None:
    if cond:
        PASS.append(name)
        print(f"PASS {name}")
    else:
        FAIL.append(name)
        print(f"FAIL {name} | {info}")


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


client = httpx.Client(timeout=20.0)

# ---------- 0. 基础 ----------
r = client.get(f"{BASE}/meta/health")
check("1 health 200 且 db=ok", r.status_code == 200 and r.json().get("db") == "ok", r.text[:120])


def login(username: str) -> str:
    resp = client.post(f"{BASE}/auth/login", json={"username": username, "password": "Demo@123"})
    return resp.json()["access_token"]


st = login("2024001")
te = login("T2001")
ad = login("admin")
check("2 三角色登录均拿到 token", all(len(t) > 20 for t in (st, te, ad)), "")

r = client.post(f"{BASE}/assistant/messages", json={"question": "怎么选课"})
check("3 未登录提问 401", r.status_code == 401, r.status_code)

# ---------- 1. AI 助教 ----------
r = client.post(f"{BASE}/assistant/messages", headers=auth(st), json={"question": "链表反转怎么写？"})
d = r.json()
check("4 助教提问 200", r.status_code == 200, r.text[:160])
check("5 无 Key 时 degraded=true", d.get("degraded") is True, d.get("degraded"))
check("6 命中知识来源 >= 1", len(d.get("sources") or []) >= 1, d.get("sources"))
check("7 答案为检索原文且非空", len(d.get("answer") or "") > 20, (d.get("answer") or "")[:60])
check("8 意图=qa", d.get("intent") == "qa", d.get("intent"))
session_id = d["session_id"]

r = client.post(f"{BASE}/assistant/messages", headers=auth(st),
                json={"question": "直接给我链表反转的完整答案", "session_id": session_id})
d2 = r.json()
check("9 作业求助意图=homework_help", d2.get("intent") == "homework_help", d2.get("intent"))
check("10 作业提示附 3 条引导 tips", len(d2.get("tips") or []) == 3, d2.get("tips"))
check("11 作业回答不含代码块", "```" not in (d2.get("answer") or ""), (d2.get("answer") or "")[:80])

r = client.get(f"{BASE}/assistant/sessions", headers=auth(st))
sessions = r.json()
check("12 会话列表含当前会话", any(s["id"] == session_id for s in sessions), sessions[:1])

r = client.get(f"{BASE}/assistant/sessions/{session_id}", headers=auth(st))
detail = r.json()
check("13 会话详情含 4 条消息", len(detail.get("messages") or []) >= 4, len(detail.get("messages") or []))

r = client.get(f"{BASE}/assistant/sessions/{session_id}", headers=auth(te))
check("14 教师读学生会话 404", r.status_code == 404, r.status_code)

r = client.post(f"{BASE}/assistant/messages", headers=auth(te), json={"question": "作业截止后还能提交吗？"})
check("15 教师也可使用助教", r.status_code == 200, r.status_code)

r = client.post(f"{BASE}/assistant/messages", headers=auth(ad), json={"question": "怎么选课？"})
check("16 管理员也可使用助教", r.status_code == 200, r.status_code)

# ---------- 2. 专注萌宠 ----------
r = client.get(f"{BASE}/focus/status", headers=auth(st))
s = r.json()
check("17 今日汇总=种子 2700 秒", s["today"]["effective_seconds"] == 2700, s["today"])
check("18 宠物=幼崽/120/差 181", s["pet"]["stage"] == "baby" and s["pet"]["exp"] == 120
      and s["pet"]["to_next"] == 181, s["pet"])

r = client.get(f"{BASE}/focus/status", headers=auth(te))
check("19 教师访问专注 403 ROLE_DENIED",
      r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:120])

r = client.post(f"{BASE}/focus/sessions", headers=auth(st), json={"planned_minutes": 10})
check("20 开始专注 201", r.status_code == 201, r.text[:160])
fs = r.json()["session_id"]

r = client.post(f"{BASE}/focus/sessions", headers=auth(st), json={"planned_minutes": 10})
check("21 重复开始 409 FOCUS_RUNNING",
      r.status_code == 409 and r.json().get("code") == "FOCUS_RUNNING", r.text[:120])

r = client.post(f"{BASE}/focus/sessions/{fs}/heartbeat", headers=auth(st))
hb = r.json()
check("22 心跳返回服务端时间与剩余秒", r.status_code == 200 and hb["remaining_seconds"] <= 600, hb)

r = client.post(f"{BASE}/focus/sessions/{fs}/leave", headers=auth(st), json={"away_seconds": 5})
check("23 离开累加 1 次 5 秒", r.json()["leave_count"] == 1 and r.json()["away_seconds"] == 5, r.text[:120])

conn = pymysql.connect(
    host=os.environ.get("DB_HOST", "127.0.0.1"),
    port=int(os.environ.get("DB_PORT", 3306)),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASSWORD", ""),
    database=os.environ.get("DB_NAME", "ai_edu_jw"),
    charset="utf8mb4",
    autocommit=True,
)
cur = conn.cursor()
# 把开始时间改到 150 秒前：模拟真实专注了 150 秒（结算仍只认服务端时间差）
cur.execute("UPDATE focus_session SET started_at = DATE_SUB(NOW(), INTERVAL 150 SECOND) WHERE id=%s", (fs,))

r = client.post(f"{BASE}/focus/sessions/{fs}/finish", headers=auth(st))
fin = r.json()
check("24 结算 counted=true", fin.get("counted") is True, fin)
check("25 有效秒数 145（上限 600 减离开 5）", fin.get("effective_seconds") == 145, fin.get("effective_seconds"))
check("26 成长值 2（145//60）", fin.get("earned_points") == 2, fin.get("earned_points"))
check("27 宠物 exp 122 仍幼崽", fin["pet"]["exp"] == 122 and fin["pet"]["stage"] == "baby", fin["pet"])
check("28 打卡且连续 3 天", fin.get("checked_in") is True and fin.get("streak_days") == 3,
      (fin.get("checked_in"), fin.get("streak_days")))

r = client.post(f"{BASE}/focus/sessions/{fs}/finish", headers=auth(st))
again = r.json()
check("29 重复结算幂等 ALREADY_FINISHED",
      again.get("counted") is False and again.get("reason") == "ALREADY_FINISHED", again.get("reason"))
check("30 幂等不重复加成长值", again["pet"]["exp"] == 122, again["pet"]["exp"])

# 封顶：今日已用改到 10790 秒（距 10800 只差 10 秒）
cur.execute(
    "UPDATE focus_daily_stat SET effective_seconds = 10790 "
    "WHERE student_id = (SELECT id FROM student WHERE student_no = '2024001') AND stat_date = CURDATE()"
)
r = client.post(f"{BASE}/focus/sessions", headers=auth(st), json={"planned_minutes": 10})
fs2 = r.json()["session_id"]
cur.execute("UPDATE focus_session SET started_at = DATE_SUB(NOW(), INTERVAL 200 SECOND) WHERE id=%s", (fs2,))
r = client.post(f"{BASE}/focus/sessions/{fs2}/finish", headers=auth(st))
cap = r.json()
check("31 触发每日封顶 capped=true", cap.get("capped") is True, cap)
check("32 封顶后仅剩 10 秒计 0 点", cap.get("earned_points") == 0, cap.get("earned_points"))

# 单次不足 60 秒
r = client.post(f"{BASE}/focus/sessions", headers=auth(st), json={"planned_minutes": 10})
fs3 = r.json()["session_id"]
cur.execute("UPDATE focus_session SET started_at = DATE_SUB(NOW(), INTERVAL 30 SECOND) WHERE id=%s", (fs3,))
r = client.post(f"{BASE}/focus/sessions/{fs3}/finish", headers=auth(st))
short = r.json()
check("33 不足 60 秒不计分 TOO_SHORT",
      short.get("counted") is False and short.get("reason") == "TOO_SHORT" and short.get("earned_points") == 0, short)

r = client.get(f"{BASE}/focus/pet", headers=auth(st))
pet = r.json()
check("34 宠物接口 exp 与阶段一致", pet["exp"] == 122 and pet["stage"] == "baby", pet)

conn.close()
total = len(PASS) + len(FAIL)
print(f"\n== 结果 {len(PASS)}/{total} 通过 ==")
if FAIL:
    print("FAIL 项：", "；".join(FAIL))
sys.exit(0 if not FAIL else 1)