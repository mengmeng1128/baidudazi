"""v1 路由汇总：新增模块在此挂载，main.py 不需要改动。"""
from fastapi import APIRouter

from app.api.v1 import (
    admin,
    admin_reviews,
    assignments,
    assistant,
    auth,
    classroom,
    class_groups,
    courses,
    drawings,
    enrollments,
    focus,
    grades,
    meta,
    mood,
    prestudies,
    profiles,
    resources,
    uploads,
    videos,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(meta.router)
api_router.include_router(courses.router)
api_router.include_router(enrollments.router)
api_router.include_router(admin.router)
api_router.include_router(admin_reviews.router)
api_router.include_router(assignments.router)
api_router.include_router(grades.router)
api_router.include_router(assistant.router)
api_router.include_router(focus.router)
api_router.include_router(uploads.router)
api_router.include_router(prestudies.router)
api_router.include_router(classroom.router)
api_router.include_router(drawings.router)
api_router.include_router(videos.router)
api_router.include_router(mood.router)
api_router.include_router(profiles.router)
api_router.include_router(class_groups.router)
api_router.include_router(resources.router)