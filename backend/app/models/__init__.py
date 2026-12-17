"""模型包统一出口：`from app.models import User` 即可。"""
from app.models.entities import Dept, Major, Student, Teacher, User

__all__ = ["Dept", "Major", "Student", "Teacher", "User"]