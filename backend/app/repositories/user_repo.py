"""用户数据访问：只做查询/写入，不含业务判断。"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Student, Teacher, User


def get_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def get_student_profile_id(db: Session, user_id: int) -> int | None:
    return db.scalar(select(Student.id).where(Student.user_id == user_id))


def get_teacher_profile_id(db: Session, user_id: int) -> int | None:
    return db.scalar(select(Teacher.id).where(Teacher.user_id == user_id))