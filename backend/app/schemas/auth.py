"""认证相关请求/响应模型。字段名与 docs/api.md 一致，改名先改文档。"""
from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=32, description="学号 / 工号 / 管理员账号")
    password: str = Field(min_length=1, max_length=64)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    real_name: str
    role: str
    profile_id: int | None = Field(
        default=None, description="学生为 student.id，教师为 teacher.id，管理员为空"
    )


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class RegisterRequest(BaseModel):
    """自助注册：只开放学生与教师；管理员账号由教务统一发放，不接受自助注册。"""

    role: str = Field(description="student 或 teacher")
    username: str = Field(min_length=3, max_length=32, description="学号 / 工号，注册后即用于登录")
    real_name: str = Field(min_length=1, max_length=32, description="真实姓名")
    password: str = Field(min_length=8, max_length=64, description="至少 8 位")
    email: str | None = Field(default=None, max_length=64)
    # 学生档案字段
    major_id: int | None = Field(default=None, description="学生必填：专业 id（取自 /meta/public-dicts）")
    grade_year: int | None = Field(default=None, ge=2000, le=2100, description="学生必填：入学年份")
    class_name: str | None = Field(default=None, max_length=32, description="学生必填：班级名，如 计科2401")
    # 教师档案字段
    dept_id: int | None = Field(default=None, description="教师必填：院系 id")
    title: str = Field(default="讲师", max_length=16, description="教师职称")


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=1, max_length=64)
    new_password: str = Field(min_length=8, max_length=64, description="至少 8 位")