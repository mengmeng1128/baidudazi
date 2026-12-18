import os, httpx
BASE = os.environ.get("BASE", "https://baidudazi-production.up.railway.app")
c = httpx.Client(base_url=BASE, timeout=120.0, trust_env=False)
r = c.post("/api/v1/auth/login", json={"username": "2024001", "password": "Demo@123"})
print("login", r.status_code)
H = {"Authorization": f"Bearer {r.json()['access_token']}"}

r = c.post("/api/v1/assistant/messages", headers=H, json={"question": "选课怎么操作？"})
print("assistant", r.status_code, r.text[:400])

r = c.post("/api/v1/focus/sessions", headers=H, json={"planned_minutes": 25})
print("focus start", r.status_code, r.text[:300])
sid = r.json().get("session_id") if r.status_code == 201 else None
if sid:
    r2 = c.get("/api/v1/focus/status", headers=H)
    print("status after start", r2.status_code, r2.text[:300])
    r3 = c.post(f"/api/v1/focus/sessions/{sid}/heartbeat", headers=H, json={})
    print("heartbeat", r3.status_code, r3.text[:300])
