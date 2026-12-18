"""业务常量：所有"规则数字"集中在此，代码里禁止出现魔法值。

改规则只改这里，单测直接引用同名常量。
"""

# ---------- 成绩 ----------
FINAL_SCORE_USUAL_WEIGHT = 0.4
FINAL_SCORE_EXAM_WEIGHT = 0.6
GRADE_WARNING_THRESHOLD = 60.0          # 低于该分数在学情页预警

# ---------- 作业 ----------
DEFAULT_ASSIGNMENT_LATE_ALLOWED = True  # 截止后仍可提交，标记迟交

# ---------- 专注（服务端结算口径） ----------
FOCUS_MIN_PLANNED_MINUTES = 5
FOCUS_MAX_PLANNED_MINUTES = 180
FOCUS_DAILY_CAP_MINUTES = 180           # 每日发放成长值上限
FOCUS_DAILY_MAX_SESSIONS = 8            # 每日计分会话数上限
FOCUS_MIN_EFFECTIVE_SECONDS = 60        # 少于 60 秒不计分
FOCUS_FINISH_BUFFER_SECONDS = 60        # 墙钟时长缓冲，防"到点未结束"多算
FOCUS_MAX_AWAY_SECONDS_PER_LEAVE = 3600  # 单次离开上报上限
FOCUS_HEARTBEAT_ABANDON_SECONDS = 300   # 超过该时长无心跳视为掉线
FOCUS_LEAVE_PENALTY = [                 # (离开次数上限, 系数)
    (2, 1.0),
    (5, 0.8),
    (10_000, 0.5),
]

# ---------- 萌宠成长阶段 ----------
PET_STAGES = [
    ("egg", 0),
    ("baby", 101),
    ("teen", 301),
    ("adult", 701),
]

# ---------- 萌宠种类与衣服 ----------
# 种类：学生可自由更换，不消耗成长值
PET_SPECIES = [
    ("dog", "小狗"),
    ("cat", "小猫"),
    ("sheep", "绵羊"),
]

# 衣服：累计成长值达到 exp_required 即解锁；穿戴不消耗成长值（"用专注时间换衣服"）
# 2026-12 换装改版：每个物种有 6 个造型（基础 + 5 套衣服），衣服图见
# frontend/src/assets/pet/<dog|cat|lamb>-<look>.webp；解锁阈值按累计专注点（1 分钟 = 1 点）
PET_OUTFITS = [
    ("none", "不着装", 0),
    ("hoodie", "休闲卫衣", 60),
    ("cape", "超人披风", 150),
    ("hanfu", "传统汉服", 300),
    ("coat", "冬装围巾", 480),
    ("party", "派对裙", 720),
]

# ---------- 萌宠配饰（帽子/围巾/耳机/眼镜，四个槽位可同时穿戴） ----------
PET_ACC_SLOTS = [
    ("hat", "帽子"),
    ("neck", "围巾 / 项饰"),
    ("ear", "耳机"),
    ("eye", "眼镜"),
]

PET_ACCESSORIES = [
    ("hat", "none", "不戴", 0),
    ("hat", "beanie", "针织帽", 60),
    ("hat", "party", "派对尖帽", 320),
    ("hat", "beret", "贝雷帽", 760),
    ("neck", "none", "不戴", 0),
    ("neck", "knit", "针织围巾", 90),
    ("neck", "bow", "小蝴蝶结", 400),
    ("neck", "bell", "铃铛项圈", 820),
    ("ear", "none", "不戴", 0),
    ("ear", "headphone", "猫耳耳机", 150),
    ("ear", "buds", "无线耳机", 520),
    ("ear", "armor", "战斗耳机", 950),
    ("eye", "none", "不戴", 0),
    ("eye", "round", "圆框眼镜", 200),
    ("eye", "sun", "太阳镜", 600),
    ("eye", "star", "星星眼镜", 1000),
]

# ---------- 在线画图 ----------
# 语言类课程不开放画图：课程名命中关键词即拒绝（前端下拉同步过滤）
DRAWING_UNSUPPORTED_COURSE_KEYWORDS = ("英语",)

# ---------- 演示数据 ----------
DEMO_PASSWORD = "Demo@123"              # 仅种子脚本使用；README 标注演示口令
SEMESTERS = ["2026-2027-1", "2025-2026-2"]