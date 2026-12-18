"""专注萌宠：服务端时间戳计时 + 离开上报 + 结算防刷 + 成长与打卡。

口径（对应方案 8.2 与验收"专注结算正确"）：
- 计时基准只有 started_at（服务端写入）；elapsed = 服务端 now - started_at，前端上报一律不用；
- 有效时长 = min(elapsed, planned 秒) × 离开系数 - 累计离开秒数；
- 离开系数：<=2 次 1.0，<=5 次 0.8，>5 次 0.5；
- 每日封顶 180 分钟、单日最多 8 次计分、单次不足 60 秒不计分；
- finish 幂等：已完成的会话再次调用只回放既有结果，不重复累加成长值；
- 成长值 = 有效分钟数（向下取整），宠物阶段由累计 exp 派生。
"""
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import (
    FOCUS_DAILY_CAP_MINUTES,
    FOCUS_DAILY_MAX_SESSIONS,
    FOCUS_LEAVE_PENALTY,
    FOCUS_MAX_AWAY_SECONDS_PER_LEAVE,
    FOCUS_MIN_EFFECTIVE_SECONDS,
    PET_ACCESSORIES,
    PET_ACC_SLOTS,
    PET_OUTFITS,
    PET_SPECIES,
    PET_STAGES,
)
from app.core.errors import AppError
from app.models.ai_focus import FocusDailyStat, FocusSession, Pet
from app.models.entities import User
from app.repositories import user_repo

STAGE_NAMES = {"egg": "蛋", "baby": "幼崽", "teen": "少年", "adult": "成年"}
SPECIES_NAMES = dict(PET_SPECIES)
OUTFIT_NAMES = {code: name for code, name, _ in PET_OUTFITS}
OUTFIT_REQUIRED = {code: required for code, _, required in PET_OUTFITS}
ACC_SLOT_NAMES = {slot: name for slot, name in PET_ACC_SLOTS}
ACC_NAMES = {(slot, item): name for slot, item, name, _ in PET_ACCESSORIES}
ACC_REQUIRED = {(slot, item): required for slot, item, _, required in PET_ACCESSORIES}


def _parse_accessories(raw: str | None) -> dict[str, str]:
    data: dict[str, str] = {}
    for part in (raw or "").split(","):
        if ":" not in part:
            continue
        slot, item = part.split(":", 1)
        if slot in ACC_SLOT_NAMES and item and item != "none":
            data[slot] = item
    return data


def _dump_accessories(data: dict[str, str]) -> str:
    return ",".join(f"{slot}:{item}" for slot, item in data.items() if item and item != "none")
STATUS_RUNNING = "running"
STATUS_FINISHED = "finished"

DAILY_CAP_SECONDS = FOCUS_DAILY_CAP_MINUTES * 60


def _fmt(value: datetime | None) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else ""


def _student_id(db: Session, user: User) -> int:
    sid = user_repo.get_student_profile_id(db, user.id)
    if sid is None:
        raise AppError("FORBIDDEN", "当前账号没有学生档案", 403)
    return sid


def _today() -> date:
    return date.today()


def _ratio(leave_count: int) -> float:
    for limit, ratio in FOCUS_LEAVE_PENALTY:
        if leave_count <= limit:
            return ratio
    return FOCUS_LEAVE_PENALTY[-1][1]


def _stage_of(exp: int) -> str:
    stage = PET_STAGES[0][0]
    for name, threshold in PET_STAGES:
        if exp >= threshold:
            stage = name
    return stage


def pet_state(pet: Pet) -> dict:
    """萌宠完整状态：成长阶段 + 种类 + 衣服柜（解锁/穿戴）。"""
    exp = pet.exp or 0
    stage = _stage_of(exp)
    next_name, next_threshold = None, None
    for name, threshold in PET_STAGES:
        if threshold > exp:
            next_name, next_threshold = name, threshold
            break
    species = pet.species or "dog"
    outfit = pet.outfit or "none"
    return {
        "nickname": pet.nickname,
        "exp": exp,
        "stage": stage,
        "stage_name": STAGE_NAMES.get(stage, stage),
        "species": species,
        "species_name": SPECIES_NAMES.get(species, species),
        "outfit": outfit,
        "outfit_name": OUTFIT_NAMES.get(outfit, outfit),
        "next_stage": next_name,
        "next_threshold": next_threshold,
        "to_next": (next_threshold - exp) if next_threshold is not None else None,
        "outfits": [
            {
                "id": code,
                "name": name,
                "exp_required": required,
                "unlocked": exp >= required,
                "wearing": code == outfit,
            }
            for code, name, required in PET_OUTFITS
        ],
        "accessories": _parse_accessories(pet.accessories),
        "accessory_items": [
            {
                "slot": slot,
                "slot_name": ACC_SLOT_NAMES[slot],
                "id": item,
                "name": name,
                "exp_required": required,
                "unlocked": exp >= required,
                "wearing": _parse_accessories(pet.accessories).get(slot) == item,
            }
            for slot, item, name, required in PET_ACCESSORIES
        ],
    }


def _get_pet(db: Session, student_id: int, create: bool = True) -> Pet:
    pet = db.execute(select(Pet).where(Pet.student_id == student_id)).scalar_one_or_none()
    if pet is None and create:
        pet = Pet(student_id=student_id, nickname="小专注", exp=0, stage="egg")
        db.add(pet)
        db.commit()
        db.refresh(pet)
    return pet


def _get_daily(db: Session, student_id: int, day: date, create: bool = True) -> FocusDailyStat | None:
    stat = db.execute(
        select(FocusDailyStat).where(
            FocusDailyStat.student_id == student_id, FocusDailyStat.stat_date == day
        )
    ).scalar_one_or_none()
    if stat is None and create:
        stat = FocusDailyStat(student_id=student_id, stat_date=day)
        db.add(stat)
        db.commit()
        db.refresh(stat)
    return stat


def _running_session(db: Session, student_id: int) -> FocusSession | None:
    return db.execute(
        select(FocusSession)
        .where(FocusSession.student_id == student_id, FocusSession.status == STATUS_RUNNING)
        .order_by(FocusSession.id.desc())
    ).scalars().first()


# ---------- 开始 / 心跳 / 离开 ----------
def start(db: Session, user: User, planned_minutes: int) -> dict:
    student_id = _student_id(db, user)
    running = _running_session(db, student_id)
    if running is not None:
        raise AppError("FOCUS_RUNNING", "已有进行中的专注，请先结束它", 409, detail={"session_id": running.id})

    now = datetime.now()
    session = FocusSession(
        student_id=student_id, planned_minutes=planned_minutes, started_at=now, status=STATUS_RUNNING,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    daily = _get_daily(db, student_id, _today())
    used = daily.effective_seconds if daily else 0
    return {
        "session_id": session.id,
        "planned_minutes": planned_minutes,
        "started_at": _fmt(now),
        "server_now": _fmt(datetime.now()),
        "ends_at": _fmt(now + timedelta(minutes=planned_minutes)),
        "today_effective_seconds": used,
        "daily_cap_seconds": DAILY_CAP_SECONDS,
        "remaining_cap_seconds": max(0, DAILY_CAP_SECONDS - used),
    }


def _own_session(db: Session, user: User, session_id: int) -> FocusSession:
    student_id = _student_id(db, user)
    session = db.get(FocusSession, session_id)
    if session is None or session.student_id != student_id:
        raise AppError("NOT_FOUND", "专注会话不存在", 404)
    return session


def heartbeat(db: Session, user: User, session_id: int) -> dict:
    session = _own_session(db, user, session_id)
    now = datetime.now()
    session.last_heartbeat_at = now
    db.commit()

    elapsed = int((now - session.started_at).total_seconds())
    planned = session.planned_minutes * 60
    return {
        "session_id": session.id,
        "status": session.status,
        "server_now": _fmt(now),
        "elapsed_seconds": elapsed,
        "remaining_seconds": max(0, planned - elapsed),
        "leave_count": session.leave_count,
    }


def leave(db: Session, user: User, session_id: int, away_seconds: int) -> dict:
    session = _own_session(db, user, session_id)
    if session.status != STATUS_RUNNING:
        raise AppError("FOCUS_FINISHED", "该专注已结束，不能再记录离开", 409)

    capped = min(max(int(away_seconds), 0), FOCUS_MAX_AWAY_SECONDS_PER_LEAVE)
    session.leave_count = (session.leave_count or 0) + 1
    session.away_seconds = (session.away_seconds or 0) + capped
    db.commit()
    return {
        "session_id": session.id,
        "leave_count": session.leave_count,
        "away_seconds": session.away_seconds,
    }


# ---------- 结算 ----------
def _summary(effective_seconds: int, leave_count: int, earned: int, counted: bool, reason: str | None,
             exp: int) -> str:
    minutes = effective_seconds // 60
    if not counted:
        if reason == "TOO_SHORT":
            return f"本次有效专注 {effective_seconds} 秒，不足 60 秒不计分。下次先专注 1 分钟试试。"
        if reason == "SESSION_LIMIT":
            return f"今日已完成 {FOCUS_DAILY_MAX_SESSIONS} 次专注，本次不计分，休息一下明天继续。"
        if reason == "ALREADY_FINISHED":
            return "本次专注此前已结算，未重复发放成长值。"
    stage_name = STAGE_NAMES.get(_stage_of(exp), _stage_of(exp))
    return (f"今天你专注了 {minutes} 分钟，离开 {leave_count} 次，获得 {earned} 成长值。"
            f"萌宠已到「{stage_name}」阶段，累计 {exp} 点。")


def finish(db: Session, user: User, session_id: int) -> dict:
    session = _own_session(db, user, session_id)
    student_id = session.student_id
    pet = _get_pet(db, student_id)
    daily = _get_daily(db, student_id, _today())

    # 幂等：已结束的会话只回放既有结果
    if session.status != STATUS_RUNNING:
        return {
            "session_id": session.id,
            "status": session.status,
            "planned_seconds": session.planned_minutes * 60,
            "elapsed_seconds": session.effective_seconds,
            "away_seconds": session.away_seconds,
            "leave_count": session.leave_count,
            "penalty_ratio": _ratio(session.leave_count),
            "effective_seconds": session.effective_seconds,
            "earned_points": session.earned_points,
            "capped": bool(daily.cap_applied) if daily else False,
            "counted": False,
            "reason": "ALREADY_FINISHED",
            "streak_days": daily.streak_days if daily else 0,
            "checked_in": bool(daily.is_checked_in) if daily else False,
            "pet": pet_state(pet),
            "summary": session.summary_text or _summary(
                session.effective_seconds, session.leave_count, session.earned_points,
                False, "ALREADY_FINISHED", pet.exp,
            ),
        }

    now = datetime.now()
    planned_seconds = session.planned_minutes * 60
    elapsed = int((now - session.started_at).total_seconds())
    # 到点后拖延不额外计入：上限为设定时长
    base = max(0, min(elapsed, planned_seconds))
    ratio = _ratio(session.leave_count or 0)
    effective = max(0, int(round(base * ratio)) - (session.away_seconds or 0))

    counted = False
    reason: str | None = None
    capped = False
    earned = 0
    streak = daily.streak_days if daily else 0

    if effective < FOCUS_MIN_EFFECTIVE_SECONDS:
        reason = "TOO_SHORT"
    elif daily is not None and daily.session_count >= FOCUS_DAILY_MAX_SESSIONS:
        reason = "SESSION_LIMIT"
    else:
        remaining_cap = max(0, DAILY_CAP_SECONDS - (daily.effective_seconds if daily else 0))
        effective_scored = min(effective, remaining_cap)
        capped = effective_scored < effective
        earned = effective_scored // 60
        counted = True

        if daily is None:
            daily = _get_daily(db, student_id, _today())
        daily.effective_seconds += effective_scored
        daily.session_count += 1
        daily.points_earned += earned
        daily.cap_applied = bool(daily.cap_applied) or capped
        daily.is_checked_in = True
        daily.streak_days = _compute_streak(db, student_id, _today())
        streak = daily.streak_days
        effective = effective_scored

        pet.exp += earned
        pet.stage = _stage_of(pet.exp)
        pet.last_grow_at = now

    session.finished_at = now
    session.effective_seconds = effective
    session.earned_points = earned
    session.status = STATUS_FINISHED
    session.summary_text = _summary(effective, session.leave_count, earned, counted, reason, pet.exp)
    db.commit()
    db.refresh(pet)

    return {
        "session_id": session.id,
        "status": session.status,
        "planned_seconds": planned_seconds,
        "elapsed_seconds": elapsed,
        "away_seconds": session.away_seconds,
        "leave_count": session.leave_count,
        "penalty_ratio": ratio,
        "effective_seconds": effective,
        "earned_points": earned,
        "capped": capped,
        "counted": counted,
        "reason": reason,
        "streak_days": streak,
        "checked_in": counted,
        "pet": pet_state(pet),
        "summary": session.summary_text,
    }


def _compute_streak(db: Session, student_id: int, day: date) -> int:
    """连续打卡：昨日有打卡则 +1，否则从 1 开始。"""
    yesterday = day - timedelta(days=1)
    prev = db.execute(
        select(FocusDailyStat).where(
            FocusDailyStat.student_id == student_id, FocusDailyStat.stat_date == yesterday
        )
    ).scalar_one_or_none()
    if prev is not None and prev.is_checked_in:
        return int(prev.streak_days) + 1
    return 1


# ---------- 查询 ----------
def status(db: Session, user: User) -> dict:
    student_id = _student_id(db, user)
    daily = _get_daily(db, student_id, _today(), create=False)
    pet = _get_pet(db, student_id)
    running = _running_session(db, student_id)

    today = {
        "stat_date": _today().strftime("%Y-%m-%d"),
        "effective_seconds": daily.effective_seconds if daily else 0,
        "session_count": daily.session_count if daily else 0,
        "points_earned": daily.points_earned if daily else 0,
        "cap_applied": bool(daily.cap_applied) if daily else False,
        "is_checked_in": bool(daily.is_checked_in) if daily else False,
        "streak_days": daily.streak_days if daily else 0,
        "daily_cap_seconds": DAILY_CAP_SECONDS,
    }

    running_payload = None
    if running is not None:
        now = datetime.now()
        running_payload = {
            "session_id": running.id,
            "planned_minutes": running.planned_minutes,
            "started_at": _fmt(running.started_at),
            "server_now": _fmt(now),
            "ends_at": _fmt(running.started_at + timedelta(minutes=running.planned_minutes)),
            "today_effective_seconds": today["effective_seconds"],
            "daily_cap_seconds": DAILY_CAP_SECONDS,
            "remaining_cap_seconds": max(0, DAILY_CAP_SECONDS - today["effective_seconds"]),
        }

    return {"today": today, "pet": pet_state(pet), "running": running_payload}


def my_pet(db: Session, user: User) -> dict:
    student_id = _student_id(db, user)
    pet = _get_pet(db, student_id)
    return pet_state(pet)


# ---------- 萌宠个性化：选种类 / 换衣服 ----------
def set_species(db: Session, user: User, species: str) -> dict:
    """更换萌宠种类：只改展示，不动成长值。"""
    if species not in SPECIES_NAMES:
        raise AppError("INVALID_SPECIES", "只能选择小狗、小猫或绵羊", 400,
                       detail={"allowed": list(SPECIES_NAMES.keys())})
    pet = _get_pet(db, _student_id(db, user))
    pet.species = species
    db.commit()
    db.refresh(pet)
    return pet_state(pet)


def wear_outfit(db: Session, user: User, outfit_id: str) -> dict:
    """穿/脱衣服：累计成长值达到门槛即解锁；穿戴不扣成长值；none 为脱下。"""
    if outfit_id not in OUTFIT_NAMES:
        raise AppError("INVALID_OUTFIT", "没有这件衣服", 400)
    pet = _get_pet(db, _student_id(db, user))
    required = OUTFIT_REQUIRED[outfit_id]
    if (pet.exp or 0) < required:
        raise AppError(
            "OUTFIT_LOCKED",
            f"累计成长值达到 {required} 才解锁「{OUTFIT_NAMES[outfit_id]}」，继续专注即可获得",
            409,
            detail={"exp": pet.exp or 0, "exp_required": required},
        )
    pet.outfit = None if outfit_id == "none" else outfit_id
    db.commit()
    db.refresh(pet)
    return pet_state(pet)


def wear_accessory(db: Session, user: User, slot: str, item: str) -> dict:
    """戴/摘配饰：四个槽位各占一件，累计成长值达标解锁；item=none 摘下该槽。"""
    if slot not in ACC_SLOT_NAMES:
        raise AppError("INVALID_SLOT", "没有这个配饰槽位", 400, detail={"allowed": list(ACC_SLOT_NAMES)})
    if (slot, item) not in ACC_NAMES:
        raise AppError("INVALID_ACCESSORY", "这个槽位没有该配饰", 400, detail={"slot": slot})
    pet = _get_pet(db, _student_id(db, user))
    required = ACC_REQUIRED[(slot, item)]
    if (pet.exp or 0) < required:
        raise AppError(
            "ACCESSORY_LOCKED",
            f"累计成长值达到 {required} 才解锁「{ACC_NAMES[(slot, item)]}」，继续专注即可获得",
            409,
            detail={"exp": pet.exp or 0, "exp_required": required},
        )
    data = _parse_accessories(pet.accessories)
    if item == "none":
        data.pop(slot, None)
    else:
        data[slot] = item
    pet.accessories = _dump_accessories(data)
    db.commit()
    db.refresh(pet)
    return pet_state(pet)