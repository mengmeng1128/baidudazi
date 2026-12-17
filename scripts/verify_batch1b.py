"""批次1-2 断言：萌宠选种类 + 衣服解锁与穿戴（12 条）。

前置：后端已启动；数据库 pet 表已有 species/outfit 列（scripts/setup_db.py 会自动补列）。
运行：DB_PASSWORD=<你的MySQL密码> backend/.venv/Scripts/python.exe scripts/verify_batch1b.py
"""
import os
import httpx

BASE = "http://127.0.0.1:8000"
API = BASE + "/api/v1"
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


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# 1 health
r = c.get(f"{API}/meta/health")
check("1 health 200 且 db=ok", r.status_code == 200 and r.json().get("db") == "ok", r.text[:120])

# 2 未登录
r = c.get(f"{API}/focus/pet")
check("2 未登录 GET /focus/pet 401", r.status_code == 401, r.status_code)

token = c.post(f"{API}/auth/login", json={"username": "2024001", "password": "Demo@123"}).json()["access_token"]
h = auth(token)

# 3 基线：种类 + 衣服柜
r = c.get(f"{API}/focus/pet", headers=h)
pet = r.json() if r.status_code == 200 else {}
outfits = pet.get("outfits", [])
check(
    "3 GET /focus/pet 200 且 species=dog、衣服柜 10 件",
    r.status_code == 200 and pet.get("species") == "dog" and pet.get("species_name") == "小狗"
    and len(outfits) == 10,
    r.text[:220],
)

# 4 解锁标记与成长值一致
exp = pet.get("exp", 0)
by_id = {o["id"]: o for o in outfits}
consistent = all(o["unlocked"] == (exp >= o["exp_required"]) for o in outfits)
check("4 衣服解锁标记与累计成长值一致", consistent, f"exp={exp}")

# 5 选种类 cat
r = c.post(f"{API}/focus/pet/species", headers=h, json={"species": "cat"})
cat = r.json() if r.status_code == 200 else {}
check(
    "5 选择小猫：species=cat、species_name=小猫、成长值不变",
    r.status_code == 200 and cat.get("species") == "cat" and cat.get("species_name") == "小猫"
    and cat.get("exp") == exp,
    r.text[:160],
)

# 6 非法种类
r = c.post(f"{API}/focus/pet/species", headers=h, json={"species": "rabbit"})
check("6 非法种类 400 INVALID_SPECIES", r.status_code == 400 and r.json().get("code") == "INVALID_SPECIES", r.text[:120])

# 7 未解锁衣服被拒（若衣服已全部解锁则跳过，记为条件通过）
locked = [o for o in outfits if not o["unlocked"]]
if locked:
    r = c.post(f"{API}/focus/pet/outfit", headers=h, json={"outfit_id": locked[0]["id"]})
    check(
        "7 未解锁衣服 409 OUTFIT_LOCKED",
        r.status_code == 409 and r.json().get("code") == "OUTFIT_LOCKED",
        r.text[:160],
    )
else:
    check("7 未解锁衣服 409 OUTFIT_LOCKED", True, "全部已解锁（跳过）")

# 8 穿戴已解锁衣服
wearable = [o for o in outfits if o["unlocked"] and o["id"] != "none"]
target = wearable[-1] if wearable else None
if target:
    r = c.post(f"{API}/focus/pet/outfit", headers=h, json={"outfit_id": target["id"]})
    worn = r.json() if r.status_code == 200 else {}
    wearing = [o["id"] for o in worn.get("outfits", []) if o["wearing"]]
    check(
        f"8 穿戴「{target['name']}」：outfit={target['id']} 且标记唯一",
        r.status_code == 200 and worn.get("outfit") == target["id"]
        and worn.get("outfit_name") == target["name"] and wearing == [target["id"]],
        r.text[:200],
    )
else:
    check("8 穿戴已解锁衣服", False, "无可用衣服")

# 9 脱下
r = c.post(f"{API}/focus/pet/outfit", headers=h, json={"outfit_id": "none"})
off = r.json() if r.status_code == 200 else {}
check(
    "9 脱下衣服：outfit=none、outfit_name=不着装",
    r.status_code == 200 and off.get("outfit") == "none" and off.get("outfit_name") == "不着装",
    r.text[:160],
)

# 10 不存在的衣服
r = c.post(f"{API}/focus/pet/outfit", headers=h, json={"outfit_id": "jetpack"})
check("10 不存在的衣服 400 INVALID_OUTFIT", r.status_code == 400 and r.json().get("code") == "INVALID_OUTFIT", r.text[:120])

# 11 /focus/status 内嵌宠物同样含新字段
r = c.get(f"{API}/focus/status", headers=h)
st = r.json() if r.status_code == 200 else {}
spet = st.get("pet", {})
check(
    "11 /focus/status 的 pet 也含 species 与 outfits",
    r.status_code == 200 and "species" in spet and len(spet.get("outfits", [])) == 10,
    r.text[:200],
)

# 12 教师访问 403
t = c.post(f"{API}/auth/login", json={"username": "T2001", "password": "Demo@123"}).json()["access_token"]
r = c.get(f"{API}/focus/pet", headers=auth(t))
check("12 教师访问 /focus/pet 403", r.status_code == 403, r.status_code)

# 复位：种类恢复小狗
c.post(f"{API}/focus/pet/species", headers=h, json={"species": "dog"})

print(f"\n== 批次1-2 断言：通过 {len(PASS)} / {len(PASS) + len(FAIL)} ==")
if FAIL:
    print("失败项：")
    for f in FAIL:
        print(" -", f)
    raise SystemExit(1)
print("全部通过")