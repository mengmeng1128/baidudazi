"""学生画像（批次3-2）：按课程聚合每个学生的成绩、作业、专注、签到与树洞。

口径（简单规则，不引入 ML）：
- 成绩：该课总评（生成列 final_score），无成绩为 None；
- 作业：该课作业总数 / 已提交数 / 迟交数；
- 专注：本月有效专注分钟（focus_daily_stat 汇总）；
- 签到：该课签到总数 / 本人签到次数；
- 树洞：该课已审核心事条数（只给数量，不给内容，保护隐私）。
教师只能看自己课程（复用 course_service.assert_owner）。
"""
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.classroom import ClassCheckin, ClassCheckinRecord
from app.models.course import Course, Enrollment
from app.models.entities import Student, User
from app.models.mood import MoodWhisper
from app.models.teaching import Assignment, Grade, Submission
from app.repositories import course_repo
from app.services import course_service

ACTIVE_ENROLLMENT = "selected"


def _course(db: Session, course_id: int) -> Course:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    return course


def build_profiles(db: Session, user: User, course_id: int) -> list[dict]:
    course = _course(db, course_id)
    course_service.assert_owner(db, user, course)

    members = db.execute(
        select(Student.id, Student.student_no, User.real_name, Student.class_name)
        .select_from(Student)
        .join(User, User.id == Student.user_id)
        .join(Enrollment, Enrollment.student_id == Student.id)
        .where(Enrollment.course_id == course_id, Enrollment.status == ACTIVE_ENROLLMENT)
        .order_by(Student.student_no)
    ).all()
    if not members:
        return []

    student_ids = [m[0] for m in members]

    assignment_ids = [
        row[0] for row in db.execute(select(Assignment.id).where(Assignment.course_id == course_id)).all()
    ]
    assignment_total = len(assignment_ids)

    checkin_ids = [
        row[0] for row in db.execute(select(ClassCheckin.id).where(ClassCheckin.course_id == course_id)).all()
    ]
    checkin_total = len(checkin_ids)

    month_start = date.today().replace(day=1)
    grade_rows = dict(
        db.execute(
            select(Grade.student_id, Grade.final_score).where(
                Grade.course_id == course_id, Grade.final_score.is_not(None)
            )
        ).all()
    )

    submitted_map: dict[int, int] = {}
    late_map: dict[int, int] = {}
    if assignment_ids:
        rows = db.execute(
            select(Submission.student_id, func.count(), func.sum(Submission.is_late))
            .where(Submission.assignment_id.in_(assignment_ids), Submission.student_id.in_(student_ids))
            .group_by(Submission.student_id)
        ).all()
        for sid, cnt, late in rows:
            submitted_map[sid] = int(cnt or 0)
            late_map[sid] = int(late or 0)

    # 专注：本月有效秒数（focus_daily_stat）
    from app.models.ai_focus import FocusDailyStat

    focus_map = dict(
        db.execute(
            select(FocusDailyStat.student_id, func.sum(FocusDailyStat.effective_seconds))
            .where(
                FocusDailyStat.student_id.in_(student_ids),
                FocusDailyStat.stat_date >= month_start,
            )
            .group_by(FocusDailyStat.student_id)
        ).all()
    )

    checkin_map: dict[int, int] = {}
    if checkin_ids:
        rows = db.execute(
            select(ClassCheckinRecord.student_id, func.count())
            .where(
                ClassCheckinRecord.checkin_id.in_(checkin_ids),
                ClassCheckinRecord.student_id.in_(student_ids),
            )
            .group_by(ClassCheckinRecord.student_id)
        ).all()
        checkin_map = {sid: int(cnt or 0) for sid, cnt in rows}

    whisper_map = dict(
        db.execute(
            select(MoodWhisper.student_id, func.count())
            .where(
                MoodWhisper.course_id == course_id,
                MoodWhisper.student_id.in_(student_ids),
                MoodWhisper.status == "approved",
            )
            .group_by(MoodWhisper.student_id)
        ).all()
    )

    profiles = []
    for sid, no, name, class_name in members:
        final_score = grade_rows.get(sid)
        submitted = submitted_map.get(sid, 0)
        profiles.append(
            {
                "student_id": sid,
                "student_no": no,
                "name": name,
                "class_name": class_name,
                "final_score": round(float(final_score), 1) if final_score is not None else None,
                "assignment_total": assignment_total,
                "submitted": submitted,
                "missing": max(0, assignment_total - submitted),
                "late": late_map.get(sid, 0),
                "focus_minutes": int((focus_map.get(sid) or 0) // 60),
                "checkin_total": checkin_total,
                "checkin_done": checkin_map.get(sid, 0),
                "whispers": int(whisper_map.get(sid) or 0),
                "is_warning": final_score is not None and float(final_score) < 60,
            }
        )
    return profiles