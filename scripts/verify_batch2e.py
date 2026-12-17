"""批次2-3 断言：课程视频上传与登记、学生观看（13 条）。

运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch2e.py
"""
import os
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


c = httpx.Client(timeout=40.0)


def auth(t: str) -> dict:
    return {"Authorization": f"Bearer {t}"}


def login(username: str) -> str:
    return c.post(f"{API}/auth/login", json={"username": username, "password": DEMO}).json().get("access_token", "")


# 4 字节 moov 前的 ftyp box（浏览器不校验，仅演示元信息）
FAKE_MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 2048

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
r = c.get(f"{API}/courses/{cs_id}/videos")
check("2 未登录看课程视频 401", r.status_code == 401, r.status_code)

# 3 上传 mp4
r = c.post(f"{API}/uploads", headers=h_t1, files={"file": ("demo.mp4", FAKE_MP4, "video/mp4")})
up = r.json() if r.status_code == 200 else {}
video_url = up.get("url", "")
check(
    "3 上传 mp4 200（kind=video，地址 .mp4）",
    r.status_code == 200 and up.get("kind") == "video" and video_url.endswith(".mp4"),
    r.text[:200],
)

# 4 不支持的视频类型
r = c.post(f"{API}/uploads", headers=h_t1, files={"file": ("a.mov", b"\x00" * 128, "video/quicktime")})
check("4 video/quicktime 415 UNSUPPORTED_TYPE", r.status_code == 415 and r.json().get("code") == "UNSUPPORTED_TYPE", r.text[:140])

# 5 教师登记视频
r = c.post(
    f"{API}/courses/{cs_id}/videos",
    headers=h_t1,
    json={"title": "第 1 章 链表讲解回放", "url": video_url, "size_bytes": len(FAKE_MP4), "content_type": "video/mp4"},
)
vid = r.json() if r.status_code == 201 else {}
check(
    "5 教师登记视频 201（回填课程名/size_mb/作者）",
    r.status_code == 201 and vid.get("course_name") == cs101.get("name") and vid.get("size_bytes", 0) > 0
    and bool(vid.get("author_name")),
    r.text[:220],
)
vid_id = vid.get("id", 0)

# 6 学生列表可见
r = c.get(f"{API}/courses/{cs_id}/videos", headers=h_s1)
lst = r.json() if r.status_code == 200 else []
check(
    "6 学生（已选课）列表含该视频且地址可拼",
    any(x.get("id") == vid_id and x.get("url") == video_url for x in lst),
    r.text[:220],
)

# 7 非 /uploads/ 地址被拒
r = c.post(f"{API}/courses/{cs_id}/videos", headers=h_t1, json={"title": "外链", "url": "https://evil.example/x.mp4"})
check("7 外链地址 400 INVALID_VIDEO_URL", r.status_code == 400 and r.json().get("code") == "INVALID_VIDEO_URL", r.text[:140])

# 8 扩展名不对
r = c.post(f"{API}/courses/{cs_id}/videos", headers=h_t1, json={"title": "错扩展", "url": "/uploads/x.exe"})
check("8 非视频扩展名 400 INVALID_VIDEO_URL", r.status_code == 400 and r.json().get("code") == "INVALID_VIDEO_URL", r.text[:140])

# 9 超大视频
r = c.post(
    f"{API}/courses/{cs_id}/videos",
    headers=h_t1,
    json={"title": "超大", "url": video_url, "size_bytes": 60 * 1024 * 1024},
)
check("9 超过 50MB 413 VIDEO_TOO_LARGE", r.status_code == 413 and r.json().get("code") == "VIDEO_TOO_LARGE", r.text[:140])

# 10 未选课学生看不到
r = c.get(f"{API}/courses/{cs_id}/students", headers=h_t1)
enrolled = {x["student_no"] for x in r.json()} if r.status_code == 200 else set()
unenrolled = next((n for n in ("2024002", "2024003", "2024004", "2024005", "2024006", "2024007", "2024008") if n not in enrolled), None)
if unenrolled:
    r = c.get(f"{API}/courses/{cs_id}/videos", headers=auth(login(unenrolled)))
    check(f"10 未选课学生 {unenrolled} 403 NOT_ENROLLED", r.status_code == 403 and r.json().get("code") == "NOT_ENROLLED", r.text[:140])
else:
    check("10 未选课学生 403 NOT_ENROLLED", False, "所有学生都选了 CS101")

# 11 他人课程登记
t2 = login("T2002")
r = c.post(f"{API}/courses/{cs_id}/videos", headers=auth(t2), json={"title": "越权", "url": video_url, "size_bytes": 100})
check("11 他人课程登记 403 FORBIDDEN", r.status_code == 403 and r.json().get("code") == "FORBIDDEN", r.text[:140])

# 12 学生登记
r = c.post(f"{API}/courses/{cs_id}/videos", headers=h_s1, json={"title": "学生传", "url": video_url, "size_bytes": 100})
check("12 学生登记视频 403 ROLE_DENIED", r.status_code == 403 and r.json().get("code") == "ROLE_DENIED", r.text[:140])

# 13 静态可访问
r = c.get(BASE + video_url) if video_url else None
check(
    "13 视频文件可静态访问（200 + video/mp4）",
    bool(r) and r.status_code == 200 and "video/mp4" in r.headers.get("content-type", ""),
    r.status_code if r else "no url",
)

# 清理：删除登记记录与上传文件
if vid_id:
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password=os.environ.get("DB_PASSWORD", ""),
                           database="ai_edu_jw", charset="utf8mb4", autocommit=True)
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM course_video")
    finally:
        conn.close()
if video_url:
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend", video_url.lstrip("/").replace("/", os.sep))
    if os.path.exists(path):
        os.remove(path)

print(f"\n== 批次2-3 断言：通过 {len(PASS)} / {len(PASS) + len(FAIL)} ==")
if FAIL:
    for f in FAIL:
        print(" -", f)
    raise SystemExit(1)
print("全部通过")