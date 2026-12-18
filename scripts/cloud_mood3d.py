"""云端（Railway）3D 树洞功能复验：健康、登录、埋心事、放下变星、改色、非法入参、列表字段。"""
import os
import sys

import httpx

BASE = os.environ.get("BASE", "https://baidudazi-production.up.railway.app")
c = httpx.Client(base_url=BASE, timeout=150.0, trust_env=False)


def show(tag, r, n=200):
    print(f"[{tag}] {r.status_code} {r.text[:n]}")


r = c.get("/api/v1/meta/health")
show("health", r, 120)
if r.status_code != 200:
    sys.exit(1)

r = c.post("/api/v1/auth/login", json={"username": "2024001", "password": "Demo@123"})
show("login", r, 80)
if r.status_code != 200:
    sys.exit(1)
H = {"Authorization": f"Bearer {r.json()['access_token']}"}

r = c.get("/api/v1/enrollments/my", headers=H)
rows = r.json()
sel = [e for e in rows if e.get("status") == "selected"]
if not sel:
    print("no selected enrollment")
    sys.exit(1)
cid = sel[0]["course_id"]
print("course_id", cid)

r = c.post(
    "/api/v1/mood/whispers",
    headers=H,
    json={
        "course_id": cid,
        "content": "云端复验：想把担心这门课挂科的心事放下，让它变成一颗星星。",
        "branch": "leaf",
        "slot": 1,
        "mood": "anxious",
    },
)
show("create", r, 200)
if r.status_code != 201:
    print("RESULT", {"created": False, "hint": "PATCH 路由或新字段未部署"})
    sys.exit(2)
wid = r.json()["id"]
print("whisper_id", wid, "is_resolved", r.json().get("is_resolved"))

r = c.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=H, json={"color": "#9FE7C6"})
show("resolve", r, 280)
ok1 = r.status_code == 200 and r.json().get("is_resolved") is True and r.json().get("star_color") == "#9FE7C6"
pos = r.json().get("star_pos") if r.status_code == 200 else None
print("star_pos", pos, "resolved_at", (r.json().get("resolved_at") if r.status_code == 200 else None))

r = c.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=H, json={"color": "#FF7A7A"})
ok2 = r.status_code == 200 and r.json().get("star_color") == "#FF7A7A" and r.json().get("star_pos") == pos

r = c.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=H, json={"color": "blue"})
ok3 = r.status_code == 422

r = c.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=H, json={"color": "#FFFFFF", "star_pos": "bad"})
ok4 = r.status_code == 400

r = c.get("/api/v1/mood/whispers/my", headers=H)
hit = [x for x in r.json() if x.get("id") == wid]
row = hit[0] if hit else {}
ok5 = row.get("is_resolved") is True and row.get("star_color") == "#FF7A7A"

print("RESULT", {
    "resolve_200": ok1,
    "recolor_keep_pos": ok2,
    "bad_color_422": ok3,
    "bad_pos_400": ok4,
    "list_new_fields": ok5,
})