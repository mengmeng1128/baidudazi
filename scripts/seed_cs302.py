"""容器启动时自动补齐演示课程「CS302 计算机网络」（幂等，直连数据库）。

免费实例重启后数据库回到种子状态，CS302 与其 5 条资料会消失。这个脚本在
`scripts/init_sqlite.py` 之后执行，直接读写数据库（不走 HTTP，因为此时服务还没起），
缺失则补齐，已存在则跳过；重复执行不会产生重复数据。

用法（Dockerfile CMD 已接好，本地也可手动跑）：
    DB_URL=sqlite:///./data/app.db python scripts/seed_cs302.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select  # noqa: E402

import app.models.course as _course_models  # noqa: E402,F401
import app.models.entities as _entity_models  # noqa: E402,F401
import app.models.resource as _resource_models  # noqa: E402,F401
from app.db.session import SessionLocal  # noqa: E402
from app.models.course import Course, Enrollment  # noqa: E402
from app.models.entities import Student, Teacher  # noqa: E402
from app.models.resource import CourseResource  # noqa: E402

COURSE_FIELDS = {
    "code": "CS302",
    "name": "计算机网络",
    "dept_id": 1,
    "semester": "2026-2027-1",
    "credit": 4.0,
    "hours": 64,
    "capacity": 60,
    "description": "课程设计演示用真实课件：教材、PPT、教案、60 套试卷与考勤表。",
    "schedule_text": "周二 3-4 节 · 教三201",
    "status": "approved",
}

REL = "https://github.com/mengmeng1128/baidudazi/releases/download/"
RESOURCES = [
    ("第5章 传输层（课件 PPT）", "ppt", REL + "samples-v1/courseware-ch5.pptx", "2.4MB 小样，可本站中转下载"),
    ("第2.2节 教学教案（Word）", "doc", REL + "samples-v1/lesson-plan-2-2.doc", "101KB 小样，可本站中转下载"),
    ("第05次 考勤表（Excel）", "other", REL + "samples-v1/attendance-05.xls", "98KB 小样，可本站中转下载"),
    ("教材《计算机网络》（PDF 全本 288MB）", "pdf", REL + "course-resources-v1/03-.PDF.zip", "完整包仅本地演示（启动本地资料服务.bat，127.0.0.1:8911）"),
    ("期末试卷 60 套（15MB 合集）", "pdf", REL + "course-resources-v1/04-.60.zip", "完整包仅本地演示（启动本地资料服务.bat，127.0.0.1:8911）"),
]


def main() -> int:
    db = SessionLocal()
    try:
        teacher = db.scalar(select(Teacher).where(Teacher.teacher_no == "T2001"))
        student = db.scalar(select(Student).where(Student.student_no == "2024001"))
        if teacher is None or student is None:
            print("[seed-cs302] 跳过：种子账号 T2001 / 2024001 不存在，先执行 scripts/init_sqlite.py")
            return 0

        course = db.scalar(select(Course).where(Course.code == COURSE_FIELDS["code"]))
        if course is None:
            course = Course(teacher_id=teacher.id, **COURSE_FIELDS)
            db.add(course)
            db.flush()
            print(f"[seed-cs302] 新建课程 CS302（id={course.id}）")
        elif course.status != "approved":
            course.status = "approved"
            print(f"[seed-cs302] 课程已存在（id={course.id}），已置为 approved")
        else:
            print(f"[seed-cs302] 课程已存在（id={course.id}，approved），跳过建课")

        enrollment = db.scalar(
            select(Enrollment).where(
                Enrollment.course_id == course.id,
                Enrollment.student_id == student.id,
            )
        )
        if enrollment is None:
            db.add(Enrollment(course_id=course.id, student_id=student.id, status="selected"))
            print("[seed-cs302] 学生 2024001 选课")
        elif enrollment.status != "selected":
            enrollment.status = "selected"
            enrollment.dropped_at = None
            print("[seed-cs302] 已存在的选课记录恢复为 selected")
        else:
            print("[seed-cs302] 学生已选该课，跳过")

        existing_titles = {
            row.title
            for row in db.scalars(select(CourseResource).where(CourseResource.course_id == course.id))
        }
        missing = [item for item in RESOURCES if item[0] not in existing_titles]
        for title, kind, url, description in missing:
            db.add(
                CourseResource(
                    course_id=course.id,
                    created_by=teacher.user_id,
                    title=title,
                    kind=kind,
                    url=url,
                    description=description,
                )
            )
        if missing:
            print(f"[seed-cs302] 补充资料 {len(missing)} 条")
        else:
            print("[seed-cs302] 资料已齐全，跳过")

        db.commit()
        total = len(existing_titles) + len(missing)
        print(f"[seed-cs302] 就绪：course_id={course.id}，学生已选，资料 {total} 条")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())