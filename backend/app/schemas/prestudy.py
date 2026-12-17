"""课前预习的请求/响应契约。"""
from pydantic import BaseModel, Field


class PrestudyCreate(BaseModel):
    title: str = Field(min_length=1, max_length=128, description="预习主题")
    content: str = Field(min_length=1, max_length=5000, description="预习要点或任务说明")
    resource_url: str | None = Field(default=None, max_length=255, description="参考资料/视频地址，可空")
    deadline: str | None = Field(default=None, description="建议完成时间 YYYY-MM-DD HH:MM:SS，可空")


class PrestudyUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=128)
    content: str | None = Field(default=None, min_length=1, max_length=5000)
    resource_url: str | None = Field(default=None, max_length=255)
    deadline: str | None = Field(default=None, description="传空字符串表示清除时间")


class PrestudyOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    title: str
    content: str
    resource_url: str = ""
    deadline: str = ""
    created_at: str
    # 学生视角
    is_read: bool = False
    read_at: str = ""
    # 教师视角
    read_count: int = 0
    class_size: int = 0


class ReadResult(BaseModel):
    prestudy_id: int
    is_read: bool
    read_at: str