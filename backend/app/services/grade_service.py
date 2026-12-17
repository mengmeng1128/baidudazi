"""成绩业务逻辑：我的成绩、课程成绩、批量录入、低于阈值预警。

口径：
- 总评由数据库生成列计算（0.4*平时 + 0.6*期末），本模块只读不写；
- 预警阈值来自 constants.GRADE_WARNING_THRESHOLD（当前 60）；
- 批量录入只接受已选该课程的学生，逐条 upsert，失败原因回传给前端。
"""
from sqlalchemy.orm import Session

from app.core.constants import GRADE_WARNING_THRESHOLD
from app.core.errors import AppError
from app.models.entities import User
from app.models.teaching import Grade
from app.repositories import course_repo, teaching_repo, user_repo
from app.schemas.teaching import GradeBatchRequest
from app.services import course_service

THRESHOLD = GRADE_WARNING_THRESHOLD


def _student_id(db: Session, user: User) -> int:
    sid = user_repo.get_student_profile_id(db, user.id)
    if sid is None:
        raise AppError("FORBIDDEN", "当前账号没有学生档案", 403)
    return sid


def _teacher_id(db: Session, user: User) -> int:
    tid = user_repo.get_teacher_profile_id(db, user.id)
    if tid is None:
        raise AppError("FORBIDDEN", "当前账号没有教师档案", 403)
    return tid


def my_grades(db: Session, user: User) -> dict:
    sid = _student_id(db, user)
    items = []
    finals: list[float] = []
    total_credit = 0.0
    warning = 0

    for grade, code, name, credit, teacher_name in teaching_repo.list_my_grades(db, sid):
        final = float(grade.final_score) if grade.final_score is not None else None
        is_warning = final is not None and final < THRESHOLD
        if final is not None:
            finals.append(final)
            warning += 1 if is_warning else 0
            total_credit += float(credit)
        items.append({
            "course_id": grade.course_id,
            "code": code,
            "name": name,
            "credit": float(credit),
            "teacher_name": teacher_name,
            "usual": float(grade.usual_score) if grade.usual_score is not None else None,
            "exam": float(grade.exam_score) if grade.exam_score is not None else None,
            "final": final,
            "is_warning": is_warning,
        })

    avg = round(sum(finals) / len(finals), 2) if finals else None
    return {
        "items": items,
        "avg_score": avg,
        "total_credit": round(total_credit, 1),
        "warning_count": warning,
    }


def course_grades(db: Session, user: User, course_id: int) -> list[dict]:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    course_service.assert_owner(db, user, course)

    return [
        {
            "student_id": row[0],
            "student_no": row[1],
            "name": row[2],
            "class_name": row[3],
            "usual": float(row[4]) if row[4] is not None else None,
            "exam": float(row[5]) if row[5] is not None else None,
            "final": float(row[6]) if row[6] is not None else None,
            "is_warning": row[6] is not None and float(row[6]) < THRESHOLD,
        }
        for row in teaching_repo.list_course_grades(db, course_id)
    ]


def batch_upsert(db: Session, user: User, course_id: int, payload: GradeBatchRequest) -> dict:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    course_service.assert_owner(db, user, course)

    updated = 0
    failed: list[dict] = []
    for item in payload.items:
        if not teaching_repo.is_enrolled(db, course_id, item.student_id):
            failed.append({"student_id": item.student_id, "reason": "该学生未选这门课"})
            continue

        grade = teaching_repo.get_grade(db, course_id, item.student_id)
        if grade is None:
            grade = Grade(course_id=course_id, student_id=item.student_id, updated_by=user.id)
            teaching_repo.add_grade(db, grade)
        grade.usual_score = item.usual
        grade.exam_score = item.exam
        grade.updated_by = user.id
        updated += 1

    db.commit()
    return {"updated": updated, "failed": failed}


def alerts(db: Session, user: User, course_id: int | None = None) -> dict:
    items: list[dict] = []

    if user.role == "student":
        sid = _student_id(db, user)
        for grade, course_name, _cid in teaching_repo.alerts_by_student(db, sid, THRESHOLD):
            items.append({
                "course_id": grade.course_id,
                "course_name": course_name,
                "final": float(grade.final_score),
                "threshold": THRESHOLD,
            })
    elif user.role == "teacher":
        if course_id is not None:
            course = course_repo.get_course(db, course_id)
            if course is None:
                raise AppError("NOT_FOUND", "课程不存在", 404)
            course_service.assert_owner(db, user, course)
            for grade, course_name, sid, student_no, name in teaching_repo.alerts_by_course(db, course_id, THRESHOLD):
                items.append({
                    "course_id": grade.course_id,
                    "course_name": course_name,
                    "student_id": sid,
                    "student_no": student_no,
                    "name": name,
                    "final": float(grade.final_score),
                    "threshold": THRESHOLD,
                })
        else:
            tid = _teacher_id(db, user)
            for grade, course_name, sid, student_no, name, _tid in teaching_repo.alerts_all(db, tid, THRESHOLD):
                items.append({
                    "course_id": grade.course_id,
                    "course_name": course_name,
                    "student_id": sid,
                    "student_no": student_no,
                    "name": name,
                    "final": float(grade.final_score),
                    "threshold": THRESHOLD,
                })
    else:
        for grade, course_name, sid, student_no, name, _tid in teaching_repo.alerts_all(db, None, THRESHOLD):
            items.append({
                "course_id": grade.course_id,
                "course_name": course_name,
                "student_id": sid,
                "student_no": student_no,
                "name": name,
                "final": float(grade.final_score),
                "threshold": THRESHOLD,
            })

    return {"items": items, "threshold": THRESHOLD, "count": len(items)}