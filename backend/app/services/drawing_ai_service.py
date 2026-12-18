"""在线画图的"一键 AI 生成图案"（按文字描述生成笔画，不依赖外部生图服务）。

设计取舍（零预算、可离线演示）：
- 生成的仍是本系统既有的 strokes 笔画格式（[{c,w,p}]），因此画布渲染、保存、教师评图、
  学生端/教师端 SVG 重放全部无需改动；
- 主题由描述里的关键词决定（星空/森林/花/山/海浪/城市/几何/抽象），配色与坐标由描述哈希
  派生的伪随机数生成，同一句话得到同一张图，不同描述得到不同图；
- 未接模型 Key 时 degraded=True，前端会标注"算法生成"；接 Key 后可换成模型直接出笔画。
"""
import hashlib
import json
import random

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.entities import User
from app.services import drawing_service

CANVAS_W = 800
CANVAS_H = 480

PALETTES = [
    ["#2b3a67", "#4a6fa5", "#8fc7e8", "#f6d66b", "#ffffff"],
    ["#1f5f46", "#3f9e63", "#8fd694", "#d9b168", "#f2f7e8"],
    ["#8c3f56", "#d95f7a", "#f6a5b6", "#f7d08a", "#fff5f0"],
    ["#3a2e5c", "#6b4fa0", "#b39ddb", "#ffd1e8", "#ffffff"],
    ["#23405c", "#3d7ea6", "#7ec8c8", "#f2e08a", "#ffffff"],
    ["#5c3a21", "#a06a3f", "#d9a15c", "#f2d7a0", "#fffaf0"],
]

THEMES = {
    "sky": ["星", "夜", "月", "宇宙", "银河", "晚上"],
    "forest": ["树", "林", "森", "叶", "绿化"],
    "flower": ["花", "玫瑰", "朵"],
    "mountain": ["山", "峰", "坡", "岭"],
    "wave": ["海", "浪", "水", "波", "河", "湖"],
    "city": ["城", "楼", "房", "街", "都市"],
    "geometry": ["几何", "方块", "图形", "拼图", "抽象几"],
}

THEME_NAMES = {
    "sky": "星空",
    "forest": "森林",
    "flower": "花朵",
    "mountain": "山景",
    "wave": "海浪",
    "city": "城市",
    "geometry": "几何拼贴",
    "abstract": "抽象图案",
}


def _pick_theme(prompt: str) -> str:
    text = prompt or ""
    for theme, words in THEMES.items():
        if any(w in text for w in words):
            return theme
    return "abstract"


def _seed(prompt: str) -> int:
    return int(hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8], 16)


def _stroke(points, color: str, width: float) -> dict:
    return {"c": color, "w": width, "p": [[round(x, 1), round(y, 1)] for x, y in points]}


def _rect(x1, y1, x2, y2):
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]


def _ellipse(cx, cy, rx, ry, n=44):
    import math

    return [(cx + math.cos(i / n * 2 * math.pi) * rx, cy + math.sin(i / n * 2 * math.pi) * ry) for i in range(n + 1)]


def _quad(a, b, c, n=24):
    """二次贝塞尔曲线点集，用来画弧线与花瓣。"""
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * b[0] + t * t * c[0]
        y = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * b[1] + t * t * c[1]
        pts.append((x, y))
    return pts


def _star(cx, cy, size, palette, rng):
    """四角星：两条交叉短线 + 中心小点，画布上看起来像星星。"""
    out = [
        _stroke([(cx - size, cy), (cx + size, cy)], palette[3], 2),
        _stroke([(cx, cy - size), (cx, cy + size)], palette[3], 2),
    ]
    if rng.random() > 0.45:
        out.append(_stroke([(cx - size * 0.55, cy - size * 0.55), (cx + size * 0.55, cy + size * 0.55)], palette[4], 1.2))
        out.append(_stroke([(cx - size * 0.55, cy + size * 0.55), (cx + size * 0.55, cy - size * 0.55)], palette[4], 1.2))
    return out


def _sky(rng, palette):
    out = []
    for _ in range(rng.randint(9, 15)):
        out += _star(rng.uniform(40, CANVAS_W - 40), rng.uniform(30, CANVAS_H * 0.72), rng.uniform(5, 12), palette, rng)
    mx, my = rng.uniform(120, CANVAS_W - 120), rng.uniform(60, 150)
    out.append(_stroke(_ellipse(mx, my, 30, 30), palette[3], 3))
    out.append(_stroke(_ellipse(mx + 12, my - 8, 24, 24), palette[0], 3))
    for _ in range(6):
        y = rng.uniform(CANVAS_H * 0.74, CANVAS_H - 30)
        x = rng.uniform(0, CANVAS_W - 160)
        out.append(_stroke(_quad((x, y), (x + 80, y - 18), (x + 160, y)), palette[1], 2))
    return out


def _forest(rng, palette):
    out = [_stroke([(0, CANVAS_H - 60), (CANVAS_W, CANVAS_H - 60)], palette[3], 3)]
    for i in range(rng.randint(4, 6)):
        cx = 90 + i * (CANVAS_W - 180) / 5 + rng.uniform(-14, 14)
        h = rng.uniform(140, 230)
        base = CANVAS_H - 60
        out.append(_stroke([(cx, base), (cx, base - h * 0.45)], palette[2], 6))
        for level in range(3):
            w = (h * 0.62) * (1 - level * 0.2)
            top = base - h + level * h * 0.24
            out.append(_stroke([(cx - w, top + h * 0.24), (cx, top), (cx + w, top + h * 0.24), (cx - w, top + h * 0.24)], palette[0], 3))
    for _ in range(14):
        x = rng.uniform(20, CANVAS_W - 20)
        y = rng.uniform(CANVAS_H * 0.66, CANVAS_H - 40)
        out.append(_stroke([(x, y), (x + rng.uniform(6, 16), y - rng.uniform(10, 24))], palette[1], 2))
    return out


def _flower(rng, palette):
    out = []
    for i in range(rng.randint(2, 3)):
        cx = 180 + i * 220 + rng.uniform(-20, 20)
        cy = rng.uniform(150, 240)
        out.append(_stroke([(cx, cy + 40), (cx, CANVAS_H - 60)], palette[1], 4))
        out.append(_stroke(_quad((cx, cy + 90), (cx + 60, cy + 60), (cx + 50, cy + 20)), palette[1], 3))
        petals = rng.randint(6, 8)
        for k in range(petals):
            a = k / petals * 2 * 3.14159
            import math

            px = cx + math.cos(a) * 34
            py = cy + math.sin(a) * 34
            out.append(_stroke(_ellipse(px, py, 26, 26, 28), palette[2], 3))
        out.append(_stroke(_ellipse(cx, cy, 20, 20), palette[3], 3))
    out.append(_stroke([(0, CANVAS_H - 60), (CANVAS_W, CANVAS_H - 60)], palette[3], 2))
    return out


def _mountain(rng, palette):
    out = [_stroke(_ellipse(rng.uniform(120, 260), 110, 34, 34), palette[3], 3)]
    peaks = rng.randint(2, 3)
    for i in range(peaks):
        x = 120 + i * (CANVAS_W - 240) / max(1, peaks - 1) + rng.uniform(-30, 30)
        h = rng.uniform(170, 280)
        base = CANVAS_H - 70
        out.append(_stroke([(x - 150, base), (x, base - h), (x + 150, base)], palette[0], 4))
        out.append(_stroke(_quad((x - 40, base - h * 0.55), (x, base - h * 0.8), (x + 40, base - h * 0.55)), palette[4], 2))
    out.append(_stroke([(0, CANVAS_H - 70), (CANVAS_W, CANVAS_H - 70)], palette[2], 3))
    for _ in range(4):
        x = rng.uniform(0, CANVAS_W - 200)
        y = rng.uniform(60, 140)
        out.append(_stroke(_quad((x, y), (x + 90, y - 22), (x + 190, y)), palette[4], 2))
    return out


def _wave(rng, palette):
    out = []
    for row in range(5):
        y0 = 120 + row * 72
        pts = []
        for x in range(0, CANVAS_W + 1, 12):
            pts.append((x, y0 + 26 * __import__("math").sin(x / 92 + row * 0.8)))
        out.append(_stroke(pts, palette[min(row, len(palette) - 1)], 4 - row * 0.4))
    out.append(_stroke(_ellipse(rng.uniform(200, 600), 90, 40, 40), palette[3], 3))
    return out


def _city(rng, palette):
    out = [_stroke([(0, CANVAS_H - 60), (CANVAS_W, CANVAS_H - 60)], palette[0], 3)]
    x = 40
    while x < CANVAS_W - 60:
        w = rng.uniform(60, 110)
        h = rng.uniform(120, 300)
        top = CANVAS_H - 60 - h
        out.append(_stroke(_rect(x, top, x + w, CANVAS_H - 60), palette[1], 3))
        for row in range(int(h // 46)):
            for col in range(int(w // 34)):
                wx = x + 12 + col * 34
                wy = top + 16 + row * 46
                if wx < x + w - 22 and wy < CANVAS_H - 90:
                    out.append(_stroke(_rect(wx, wy, wx + 16, wy + 16), palette[3], 2))
        x += w + rng.uniform(16, 30)
    return out


def _geometry(rng, palette):
    out = []
    for _ in range(rng.randint(9, 13)):
        kind = rng.choice(["rect", "ellipse", "triangle", "line"])
        color = rng.choice(palette)
        x, y = rng.uniform(40, CANVAS_W - 160), rng.uniform(40, CANVAS_H - 160)
        w, h = rng.uniform(50, 180), rng.uniform(50, 150)
        if kind == "rect":
            out.append(_stroke(_rect(x, y, x + w, y + h), color, rng.uniform(2, 4)))
        elif kind == "ellipse":
            out.append(_stroke(_ellipse(x + w / 2, y + h / 2, w / 2, h / 2), color, rng.uniform(2, 4)))
        elif kind == "triangle":
            out.append(_stroke([(x + w / 2, y), (x + w, y + h), (x, y + h), (x + w / 2, y)], color, rng.uniform(2, 4)))
        else:
            out.append(_stroke([(x, y), (x + w, y + h)], color, rng.uniform(2, 4)))
    return out


def _abstract(rng, palette):
    out = []
    for _ in range(rng.randint(6, 10)):
        cx, cy = rng.uniform(60, CANVAS_W - 60), rng.uniform(60, CANVAS_H - 60)
        out.append(_stroke(_ellipse(cx, cy, rng.uniform(24, 80), rng.uniform(24, 80), 36), rng.choice(palette), rng.uniform(2, 4)))
    for _ in range(4):
        y = rng.uniform(60, CANVAS_H - 60)
        out.append(_stroke(_quad((20, y), (rng.uniform(300, 500), rng.uniform(20, CANVAS_H)), (CANVAS_W - 20, rng.uniform(60, CANVAS_H - 60))), rng.choice(palette), 3))
    for _ in range(16):
        x, y = rng.uniform(20, CANVAS_W - 20), rng.uniform(20, CANVAS_H - 20)
        out.append(_stroke([(x, y), (x + 3, y + 3)], rng.choice(palette), 3))
    return out


BUILDERS = {
    "sky": _sky,
    "forest": _forest,
    "flower": _flower,
    "mountain": _mountain,
    "wave": _wave,
    "city": _city,
    "geometry": _geometry,
    "abstract": _abstract,
}


def generate(db: Session, user: User, prompt: str, course_id: int) -> dict:
    """按描述生成一张图案的 strokes；学生必须已选该课。"""
    prompt = (prompt or "").strip()
    if len(prompt) < 2:
        raise AppError("PROMPT_TOO_SHORT", "描述太短，写两个词以上，例如：星空下的山", 400)
    course = drawing_service._course(db, course_id)
    drawing_service.assert_drawing_course(course)
    sid = drawing_service._student_id(db, user)
    if not drawing_service._enrolled(db, sid, course_id):
        raise AppError("NOT_ENROLLED", "没有选这门课", 403)

    theme = _pick_theme(prompt)
    rng = random.Random(_seed(prompt))
    palette = PALETTES[_seed(prompt) % len(PALETTES)]
    strokes = BUILDERS[theme](rng, palette)
    return {
        "strokes": json.dumps(strokes, ensure_ascii=False),
        "title": f"{THEME_NAMES[theme]} · {prompt[:12]}",
        "theme": theme,
        "degraded": True,
    }