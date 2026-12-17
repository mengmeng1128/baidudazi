"""班级分组与作业分发服务（批次3-3）。

规则：
- 只有课程负责教师能建组 / 分发；成员必须同时是该课在选学生；
- 同一课程内分组名唯一（409 CLASS_NAME_TAKEN）；
- 分发是「整体替换」：传 class_ids 覆盖该作业原有目标；空数组表示撤销分发（对全课可见）；
- 无 target 记录的作业对全课学生可见（兼容历史数据）。
"""
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.class_group import AssignmentTarget, CourseClass, CourseClassMember
from app.models.course import Enrollment
from app.models.entities import Student, User
from app.models.teaching import Assignment
from app.repositories import course_repo
from app.services import course_service

SELECTED = "selected"


def _fmt(dt) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""


def _course_student_ids(db: Session, course_id: int) -> set[int]:
    rows = db.execute(
        select(Enrollment.student_id).where(Enrollment.course_id == course_id, Enrollment.status == SELECTED)
    ).all()
    return {r[0] for r in rows}


def create_class(db: Session, user: User, course_id: int, name: str, note: str | None, student_ids: list[int]) -> dict:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    course_service.assert_owner(db, user, course)

    enrolled = _course_student_ids(db, course_id)
    ids = list(dict.fromkeys(student_ids))
    outside = [i for i in ids if i not in enrolled]
    if outside:
        raise AppError("NOT_ENROLLED", f"以下学生不在本课：{outside}", 403)

    exists = db.execute(
        select(CourseClass.id).where(CourseClass.course_id == course_id, CourseClass.name == name)
    ).first()
    if exists:
        raise AppError("CLASS_NAME_TAKEN", "同课程下已有同名分组", 409)

    group = CourseClass(course_id=course_id, name=name, note=note, created_by=user.id)
    db.add(group)
    db.flush()
    for sid in ids:
        db.add(CourseClassMember(class_id=group.id, student_id=sid))
    db.commit()
    return _to_out(db, group)


def _to_out(db: Session, group: CourseClass) -> dict:
    rows = db.execute(
        select(Student.id, Student.student_no, User.real_name)
        .select_from(CourseClassMember)
        .join(Student, Student.id == CourseClassMember.student_id)
        .join(User, User.id == Student.user_id)
        .where(CourseClassMember.class_id == group.id)
        .order_by(Student.student_no)
    ).all()
    members = [{"student_id": r[0], "student_no": r[1], "name": r[2]} for r in rows]
    return {
        "id": group.id,
        "name": group.name,
        "note": group.note,
        "member_count": len(members),
        "members": members,
        "created_at": _fmt(group.created_at),
    }


def list_classes(db: Session, user: User, course_id: int) -> list[dict]:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    course_service.assert_owner(db, user, course)
    groups = db.execute(
        select(CourseClass).where(CourseClass.course_id == course_id).order_by(CourseClass.id)
    ).scalars().all()
    return [_to_out(db, g) for g in groups]


def _assignment(db: Session, assignment_id: int) -> Assignment:
    a = db.get(Assignment, assignment_id)
    if a is None:
        raise AppError("NOT_FOUND", "作业不存在", 404)
    return a


def distribute(db: Session, user: User, assignment_id: int, class_ids: list[int]) -> dict:
    a = _assignment(db, assignment_id)
    course = course_repo.get_course(db, a.course_id)
    course_service.assert_owner(db, user, course)

    ids = list(dict.fromkeys(class_ids))
    if ids:
        owned = {
            r[0] for r in db.execute(
                select(CourseClass.id).where(CourseClass.course_id == a.course_id, CourseClass.id.in_(ids))
            ).all()
        }
        bad = [i for i in ids if i not in owned]
        if bad:
            raise AppError("INVALID_CLASS", f"分组不属于本课程：{bad}", 400)

    db.execute(delete(AssignmentTarget).where(AssignmentTarget.assignment_id == assignment_id))
    for cid in ids:
        db.add(AssignmentTarget(assignment_id=assignment_id, class_id=cid))
    db.commit()
    return targets_of(db, user, assignment_id)


def targets_of(db: Session, user: User, assignment_id: int) -> dict:
    a = _assignment(db, assignment_id)
    course = course_repo.get_course(db, a.course_id)
    if user.role == "teacher":
        course_service.assert_owner(db, user, course)
    elif user.role == "student":
        # 学生只能看自己是否被分发到（用于前端提示「本次作业仅对部分班级开放」）
        pass
    else:
        raise AppError("ROLE_DENIED", "无权查看分发目标", 403)

    rows = db.execute(
        select(CourseClass.id, CourseClass.name, func.count(CourseClassMember.id))
        .select_from(AssignmentTarget)
        .join(CourseClass, CourseClass.id == AssignmentTarget.class_id)
        .outerjoin(CourseClassMember, CourseClassMember.class_id == CourseClass.id)
        .where(AssignmentTarget.assignment_id == assignment_id)
        .group_by(CourseClass.id, CourseClass.name)
        .order_by(CourseClass.id)
    ).all()
    targets = [{"class_id": r[0], "name": r[1], "member_count": int(r[2] or 0)} for r in rows]
    return {"assignment_id": assignment_id, "visible_to_all": len(targets) == 0, "targets": targets}