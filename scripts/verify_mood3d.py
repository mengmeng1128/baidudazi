"""树洞 3D 化改造断言：放下心事 → 星星（字段 / 权限 / 校验 / 幂等）。

用独立 SQLite 库跑（本机 MySQL 服务未启动），避免污染演示库。
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

os.environ["DB_URL"] = "sqlite:///./data/mood_test.db"
os.environ["APP_ENV"] = "test"
os.environ["APP_SECRET_KEY"] = "test-key-for-assertions-only"

DB_FILE = BACKEND / "data" / "mood_test.db"
if DB_FILE.exists():
    DB_FILE.unlink()

boot = subprocess.run(
    [sys.executable, str(ROOT / "scripts" / "init_sqlite.py")],
    env={**os.environ},
    capture_output=True,
    text=True,
)
if boot.returncode != 0:
    print("初始化数据库失败:\n", boot.stdout[-600:], boot.stderr[-900:])
    raise SystemExit(1)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)

PASS, FAIL = [], []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f"  -> {detail}" if detail and not cond else ""))


def login(username: str) -> dict:
    r = client.post("/api/v1/auth/login", json={"username": username, "password": "Demo@123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def pick_course(headers: dict) -> int:
    r = client.get("/api/v1/courses/my-enrollments", headers=headers)
    if r.status_code != 200:
        r = client.get("/api/v1/enrollments/my", headers=headers)
    assert r.status_code == 200, r.text
    items = r.json()
    selected = [c for c in items if c.get("status") == "selected"]
    assert selected, "种子数据里没有已选课程"
    return selected[0]["course_id"]


stu = login("2024001")
other = login("2024006")
course_id = pick_course(stu)

# 1) 建一条心事
r = client.post(
    "/api/v1/mood/whispers",
    headers=stu,
    json={"course_id": course_id, "content": "最近总担心这门课过不了，夜里会想很多。", "branch": "leaf", "slot": 2, "mood": "anxious"},
)
check("创建心事 201", r.status_code == 201, r.text[:200])
whisper = r.json()
wid = whisper["id"]
check("新心事默认未放下", whisper["is_resolved"] is False and whisper["star_color"] == "", str(whisper)[:160])

# 2) 放下 → 变成星星
r = client.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=stu, json={"color": "#7FB3FF"})
check("放下接口 200", r.status_code == 200, r.text[:200])
star = r.json()
check("is_resolved=true", star["is_resolved"] is True)
check("星星颜色写入", star["star_color"] == "#7FB3FF", star["star_color"])
check("星星位置自动分配", ":" in star["star_pos"] and all(p.isdigit() for p in star["star_pos"].split(":")), star["star_pos"])
check("resolved_at 有值", bool(star["resolved_at"]))
first_pos = star["star_pos"]

# 3) 重复放下 = 改色（幂等，位置不变）
r = client.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=stu, json={"color": "#FF9EB5"})
check("改色 200", r.status_code == 200, r.text[:160])
check("颜色已更新", r.json()["star_color"] == "#FF9EB5", r.json().get("star_color", ""))
check("位置保持不变", r.json()["star_pos"] == first_pos, r.json().get("star_pos", ""))

# 4) 自定义位置
r = client.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=stu, json={"color": "#FFE07A", "star_pos": "42:66"})
check("可指定位置", r.status_code == 200 and r.json()["star_pos"] == "42:66", r.text[:160])

# 5) 非法颜色 → 422
r = client.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=stu, json={"color": "blue"})
check("非法颜色 422", r.status_code == 422, str(r.status_code))

# 6) 非法位置 → 400
r = client.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=stu, json={"color": "#FFFFFF", "star_pos": "bad"})
check("非法位置 400", r.status_code == 400, r.text[:160])

# 7) 别人的心事 → 403
r = client.patch(f"/api/v1/mood/whispers/{wid}/resolve", headers=other, json={"color": "#FFFFFF"})
check("他人心事 403", r.status_code == 403, r.text[:160])

# 8) 未登录 → 401
r = client.patch(f"/api/v1/mood/whispers/{wid}/resolve", json={"color": "#FFFFFF"})
check("未登录 401", r.status_code == 401, str(r.status_code))

# 9) 列表回带新字段
r = client.get("/api/v1/mood/whispers/my", headers=stu)
row = next((w for w in r.json() if w["id"] == wid), None)
check("列表含星星字段", row is not None and row["is_resolved"] is True and row["star_color"] == "#FFE07A", str(row)[:160])

# 10) 教师/管理员视图不受影响
tea = login("T2001")
r = client.get(f"/api/v1/courses/{course_id}/mood/whispers", headers=tea)
check("教师班级树洞 200", r.status_code == 200, r.text[:160])

print(f"\n结果：{len(PASS)}/{len(PASS) + len(FAIL)} 通过")
if FAIL:
    print("失败项:", FAIL)
    raise SystemExit(1)