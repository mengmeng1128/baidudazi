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


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=1, max_length=64)
    new_password: str = Field(min_length=8, max_length=64, description="至少 8 位")