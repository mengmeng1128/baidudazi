"""云端五项复验（接口层）：助教问答 / 专注自定义时长 / 画图 AI 生成 / 萌宠配饰 / 树洞不带分类字段。"""
import os
import sys

import httpx

BASE = os.environ.get("BASE", "https://baidudazi-production.up.railway.app")
c = httpx.Client(base_url=BASE, timeout=150.0, trust_env=False)
R = {}


def chk(name, ok, detail=""):
    R[name] = {"ok": bool(ok), "detail": str(detail)[:180]}
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)[:180]))


r = c.post("/api/v1/auth/login", json={"username": "2024001", "password": "Demo@123"})
chk("login", r.status_code == 200, r.text[:120])
H = {"Authorization": f"Bearer {r.json()['access_token']}"}

# 1) 助教
r = c.post("/api/v1/assistant/messages", headers=H, json={"question": "作业不会写怎么办？"})
body = r.json() if r.status_code == 200 else {}
chk("助教可问答", r.status_code == 200 and len(body.get("answer", "")) > 10 and isinstance(body.get("tips"), list),
    r.text[:200])

# 2) 专注：自定义 7 分钟（旧下限 10 会 422，新 5~180 应 201）
r = c.post("/api/v1/focus/sessions", headers=H, json={"planned_minutes": 7})
started = r.status_code == 201
sid = r.json().get("session_id") if started else None
chk("专注自定义 7 分钟可开始", started and r.json().get("planned_minutes") == 7, r.text[:200])
if sid:
    r2 = c.post(f"/api/v1/focus/sessions/{sid}/heartbeat", headers=H, json={})
    rem = r2.json().get("remaining_seconds") if r2.status_code == 200 else None
    chk("心跳剩余秒数正常（约 420）", r2.status_code == 200 and isinstance(rem, int) and 380 <= rem <= 420, r2.text[:180])
    r3 = c.post(f"/api/v1/focus/sessions/{sid}/finish", headers=H)
    chk("结束结算可返回", r3.status_code == 200, r3.text[:180])
    chk("超范围时长被拒（181 分钟 422）", c.post("/api/v1/focus/sessions", headers=H, json={"planned_minutes": 181}).status_code == 422)

# 3) 画图 AI 生成
r = c.post("/api/v1/drawings/ai-generate", headers=H, json={"prompt": "星空下的山", "course_id": 1})
ok = r.status_code == 200 and len(r.json().get("strokes", "")) > 200
chk("画图一键 AI 生成", ok, r.text[:200])
if ok:
    strokes = r.json()["strokes"]
    chk("生成笔画是合法数组", strokes.strip().startswith("[") and "p" in strokes, strokes[:120])

# 4) 萌宠配饰
r = c.post("/api/v1/focus/pet/accessory", headers=H, json={"slot": "hat", "item": "beanie"})
acc = r.json().get("accessories", {}) if r.status_code == 200 else {}
chk("戴上针织帽", r.status_code == 200 and acc.get("hat") == "beanie", r.text[:200])
r = c.post("/api/v1/focus/pet/accessory", headers=H, json={"slot": "neck", "item": "knit"})
acc = r.json().get("accessories", {}) if r.status_code == 200 else {}
chk("再戴针织围巾（两槽并存）", r.status_code == 200 and acc.get("hat") == "beanie" and acc.get("neck") == "knit", r.text[:200])
r = c.post("/api/v1/focus/pet/accessory", headers=H, json={"slot": "hat", "item": "none"})
chk("摘下帽子", r.status_code == 200 and r.json().get("accessories", {}).get("hat") is None, r.text[:200])
chk("未解锁配饰 409", c.post("/api/v1/focus/pet/accessory", headers=H, json={"slot": "hat", "item": "beret"}).status_code == 409)
chk("非法槽位 400", c.post("/api/v1/focus/pet/accessory", headers=H, json={"slot": "tail", "item": "beanie"}).status_code == 400)

# 5) 树洞：即便前端不再让选，接口仍兼容默认值
r = c.post("/api/v1/mood/whispers", headers=H, json={"course_id": 1, "content": "五项复验时埋的一条心事。", "branch": "leaf", "slot": 2, "mood": "calm"})
chk("树洞仍可埋心事（兼容）", r.status_code == 201, r.text[:200])

failed = [k for k, v in R.items() if not v["ok"]]
print("\nRESULT", f"{len(R) - len(failed)}/{len(R)}", "failed:", failed)
sys.exit(1 if failed else 0)