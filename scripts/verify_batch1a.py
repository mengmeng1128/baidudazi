"""批次1-1 断言：作业提交支持图片上传（11 条）。

前置：后端已启动（含 /api/v1/uploads 与静态 /uploads）、数据库已建 submission_image 表。
运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch1a.py
"""
import os
import base64
import sys

import httpx

BASE = "http://127.0.0.1:8000"
API = BASE + "/api/v1"
PASS: list[str] = []
FAIL: list[str] = []

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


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


r = c.get(f"{API}/meta/health")
check("1 health 200 且 db=ok", r.status_code == 200 and r.json().get("db") == "ok", r.text[:120])

# 未登录上传
r = c.post(f"{API}/uploads", files={"file": ("a.png", PNG_1PX, "image/png")})
check("2 未登录上传 401", r.status_code == 401, r.status_code)

token = c.post(f"{API}/auth/login", json={"username": "2024001", "password": "Demo@123"}).json()["access_token"]

# 正常上传
r = c.post(f"{API}/uploads", headers=auth(token), files={"file": ("a.png", PNG_1PX, "image/png")})
up = r.json() if r.status_code == 200 else {}
check("3 上传 PNG 200 且返回 /uploads/ 地址",
      r.status_code == 200 and str(up.get("url", "")).startswith("/uploads/"), r.text[:160])
url1 = up.get("url", "")

# 静态访问
r = c.get(BASE + url1) if url1 else None
check("4 上传后可通过 /uploads 静态访问（200 + image/png）",
      bool(r) and r.status_code == 200 and "image/png" in r.headers.get("content-type", ""),
      r.status_code if r else "no url")

# 类型限制
r = c.post(f"{API}/uploads", headers=auth(token), files={"file": ("a.txt", b"hello", "text/plain")})
check("5 非图片类型 415 UNSUPPORTED_TYPE",
      r.status_code == 415 and r.json().get("code") == "UNSUPPORTED_TYPE", r.text[:120])

# 大小限制（6MB）
big = PNG_1PX + b"\x00" * (6 * 1024 * 1024)
r = c.post(f"{API}/uploads", headers=auth(token), files={"file": ("big.png", big, "image/png")})
check("6 超过 5MB 返回 413 FILE_TOO_LARGE",
      r.status_code == 413 and r.json().get("code") == "FILE_TOO_LARGE", r.text[:120])

# 取一个学生可提交的作业
assignments = c.get(f"{API}/assignments", headers=auth(token)).json()
target = next((a for a in assignments if not a["submitted"]), assignments[0])
aid = target["id"]

# 外链被拒
r = c.post(f"{API}/assignments/{aid}/submissions", headers=auth(token),
           json={"content_text": "外链测试", "image_urls": ["http://evil.example/x.png"]})
check("7 非本站图片地址 400 INVALID_IMAGE_URL",
      r.status_code == 400 and r.json().get("code") == "INVALID_IMAGE_URL", r.text[:120])

# 正常提交带图
r = c.post(f"{API}/assignments/{aid}/submissions", headers=auth(token),
           json={"content_text": "带一张图的提交（批次1-1 断言）", "image_urls": [url1]})
sub = r.json() if r.status_code == 200 else {}
check("8 提交带 1 张图成功且回显 images", r.status_code == 200 and sub.get("images") == [url1], r.text[:160])

# 详情回显
r = c.get(f"{API}/assignments/{aid}", headers=auth(token))
check("9 作业详情返回 images == 提交的地址", r.json().get("images") == [url1], r.json().get("images"))

# 第二张图 + 重新提交（替换语义 + 去重）
r2 = c.post(f"{API}/uploads", headers=auth(token), files={"file": ("b.png", PNG_1PX, "image/png")})
url2 = r2.json().get("url", "")
r = c.post(f"{API}/assignments/{aid}/submissions", headers=auth(token),
           json={"content_text": "覆盖提交：两张图", "image_urls": [url1, url2, url2]})
check("10 重提交 2 张（含重复自动去重）", r.status_code == 200 and r.json().get("images") == [url1, url2], r.text[:160])
r = c.get(f"{API}/assignments/{aid}", headers=auth(token))
check("11 详情回显 2 张且顺序保持", r.json().get("images") == [url1, url2], r.json().get("images"))

# 教师列表能看到配图（评图基础）：用 T2001 自己名下课程的作业，避免越权 403
teacher = c.post(f"{API}/auth/login", json={"username": "T2001", "password": "Demo@123"}).json()["access_token"]
my_assignments = c.get(f"{API}/assignments", headers=auth(teacher)).json()
rows = []
for item in my_assignments:
    resp = c.get(f"{API}/assignments/{item['id']}/submissions", headers=auth(teacher))
    data = resp.json() if resp.status_code == 200 else []
    if data:
        rows = data
        break
check("12 教师提交列表每条含 images 列表", bool(rows) and all(isinstance(x.get("images"), list) for x in rows),
      rows[:1])

# 超 6 张：pydantic 的 max_length 先拦（422），service 再拦（400），两者都算明确拒绝
over = [f"/uploads/fake{i}.png" for i in range(7)]
r = c.post(f"{API}/assignments/{aid}/submissions", headers=auth(token),
           json={"content_text": "超数量", "image_urls": over})
check("13 超过 6 张被拒（400 TOO_MANY_IMAGES 或 422 字段校验）",
      r.status_code in (400, 422) and ("TOO_MANY_IMAGES" in r.text or "at most 6" in r.text), r.text[:160])

total = len(PASS) + len(FAIL)
print(f"\n== 结果 {len(PASS)}/{total} 通过 ==")
if FAIL:
    print("FAIL 项：" + "；".join(FAIL))
sys.exit(0 if not FAIL else 1)