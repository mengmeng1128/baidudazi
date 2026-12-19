"""FastAPI 应用入口。

启动顺序：中间件 → 统一异常处理 → 路由挂载。
接口文档：/docs（本地演示开启，生产环境请关闭）。
"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1 import api_router
from app.core.config import BACKEND_DIR, settings
from app.core.errors import register_exception_handlers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

APP_VERSION = "0.1.0-d1"


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI 赋能高校教育系统",
        description="课程设计演示系统：三角色教育主线 + AI 数字人助教 + 专注萌宠",
        version=APP_VERSION,
        docs_url="/docs",
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # 前端 JS/CSS 单文件近 1MB，之前未压缩，弱网手机要等很久才首屏；gzip 后约 1/3
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")

    # 上传文件静态托管：/uploads/xxx.png（演示存本地磁盘，生产换对象存储）
    upload_dir = BACKEND_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")

    # 云部署单服务：同一域名下托管前端构建产物（frontend/dist）；本地没构建过就自动跳过
    dist_dir = BACKEND_DIR.parent / "frontend" / "dist"
    if dist_dir.is_dir():
        app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="spa")
    return app


app = create_app()