"""批次3-4 断言：管理员审核评论 + 审核身份（14 条）。

运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch3g.py
"""
import os
import httpx

BASE = "http://127.0.0.1:8000"
API = BASE + "/api/v1"
DEMO = "Demo@123"
QUESTION_TEXT = "评论审核联调用的问题：红黑树删除的第三种情况怎么处理？"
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

r = c.get(f"{API}/admin/identities")
check("2 未登录访问身份审核 401", r.status_code == 401, r.status_code)

adm = auth(login("admin"))
r = c.get(f"{API}/admin/identities", params={"status": "pending"}, headers=adm)
pending = r.json() if r.status_code == 200 else []
check("3 管理员看到待审核身份 ≥3 条", r.status_code == 200 and len(pending) >= 3, r.text[:200])

s1 = auth(login("2024001"))
r = c.get(f"{API}/admin/identities", headers=s1)
check("4 学生访问身份审核 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:140])

target = pending[0] if pending else {}
r = c.post(f"{API}/admin/identities/{target.get('id')}/review", headers=adm, json={"approve": False})
check("5 驳回无理由 400 REASON_REQUIRED", r.status_code == 400 and r.json().get("code") == "REASON_REQUIRED", r.text[:160])

r = c.post(
    f"{API}/admin/identities/{target.get('id')}/review",
    headers=adm,
    json={"approve": False, "reason": "材料不全，请补交院系证明"},
)
d = r.json() if r.status_code == 200 else {}
check(
    "6 驳回带理由 200 且状态 rejected 回显理由",
    r.status_code == 200 and d.get("status") == "rejected" and "补交" in (d.get("reject_reason") or ""),
    r.text[:200],
)

r = c.post(f"{API}/admin/identities/{target.get('id')}/review", headers=adm, json={"approve": True})
check("7 重复审核 409 ALREADY_REVIEWED", r.status_code == 409 and r.json().get("code") == "ALREADY_REVIEWED", r.text[:160])

second = pending[1] if len(pending) > 1 else {}
r = c.post(f"{API}/admin/identities/{second.get('id')}/review", headers=adm, json={"approve": True})
check("8 通过审核 200 且状态 approved", r.status_code == 200 and (r.json().get("status") == "approved"), r.text[:160])

# ---- 评论审核：先让学生发一条提问 ----
cs = next((x for x in c.get(f"{API}/courses", headers=s1).json() if x["code"] == "CS101"), None)
cs_id = cs["id"]
r = c.post(f"{API}/courses/{cs_id}/questions", headers=s1, json={"content": QUESTION_TEXT})
qid = (r.json() or {}).get("id")
check("9 学生发提问 201", r.status_code == 201 and bool(qid), r.text[:200])

r = c.get(f"{API}/admin/comments", params={"type": "question", "keyword": "评论审核联调"}, headers=adm)
found = r.json() if r.status_code == 200 else []
check("10 管理员评论列表可按关键词检索到该提问", r.status_code == 200 and any(x["id"] == qid for x in found), str(found)[:220])

r = c.post(f"{API}/admin/comments/hide", headers=adm, json={"type": "question", "id": qid, "hidden": True})
check("11 隐藏提问 200", r.status_code == 200 and r.json().get("hidden") is True, r.text[:160])

visible_ids = [x["id"] for x in c.get(f"{API}/courses/{cs_id}/questions", headers=s1).json()]
check("12 隐藏后学生提问列表看不到该条", qid not in visible_ids, str(visible_ids))

r = c.post(f"{API}/courses/{cs_id}/questions", headers=s1, json={"content": "评论审核联调：临时提问 2"})
qid2 = (r.json() or {}).get("id")
r = c.post(f"{API}/admin/comments/hide", headers=adm, json={"type": "question", "id": qid2, "hidden": False})
back_ids = [x["id"] for x in c.get(f"{API}/courses/{cs_id}/questions", headers=s1).json()]
check("13 恢复后提问重新可见", r.status_code == 200 and qid2 in back_ids, str(back_ids))

r = c.get(f"{API}/admin/comments", params={"type": "bad"}, headers=adm)
check("14 非法 type 400 INVALID_TYPE", r.status_code == 400 and r.json().get("code") == "INVALID_TYPE", r.text[:160])

# 清理：把联调提问恢复可见后删除（保持演示数据干净）
c.post(f"{API}/admin/comments/hide", headers=adm, json={"type": "question", "id": qid, "hidden": True})

print(f"\n== 批次3-4 断言：通过 {len(PASS)} / {len(PASS) + len(FAIL)} ==")
if FAIL:
    for f in FAIL:
        print(" -", f)
    raise SystemExit(1)
print("全部通过")