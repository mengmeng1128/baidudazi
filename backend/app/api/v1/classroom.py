"""班级空间路由：签到 / 点名 / 提问 / 讨论（批次2-1）。

空间以课程为单位；教师端按自己任课课程操作，学生端限已选课成员。
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.classroom import (
    AnswerCreate,
    CheckinCreate,
    CheckinOut,
    CheckinRequest,
    CheckinResult,
    DiscussionCreate,
    DiscussionOut,
    QuestionCreate,
    QuestionOut,
    RollcallCandidate,
    RollcallCreate,
    RollcallOut,
)
from app.services import classroom_service

router = APIRouter(tags=["班级空间"])


# ---------- 签到 ----------
@router.post(
    "/courses/{course_id}/checkins",
    response_model=CheckinOut,
    status_code=status.HTTP_201_CREATED,
    summary="教师发起签到（生成 4 位码）",
)
def create_checkin(
    course_id: int,
    payload: CheckinCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    return classroom_service.create_checkin(db, user, course_id, payload)


@router.get(
    "/courses/{course_id}/checkins",
    response_model=list[CheckinOut],
    summary="课程的签到记录（教师看全部 / 学生看本课签到）",
)
def list_checkins(
    course_id: int,
    user: User = Depends(require_roles("student", "teacher")),
    db: Session = Depends(get_db),
) -> list[dict]:
    """学生端靠这里发现「正在进行的签到」，未选课 403 NOT_ENROLLED。"""
    return classroom_service.list_checkins(db, user, course_id)


@router.get("/checkins/{checkin_id}", response_model=CheckinOut, summary="签到详情（教师看名单 / 学生看自己）")
def checkin_detail(
    checkin_id: int,
    user: User = Depends(require_roles("student", "teacher")),
    db: Session = Depends(get_db),
) -> dict:
    return classroom_service.checkin_detail(db, user, checkin_id)


@router.post("/checkins/{checkin_id}/checkin", response_model=CheckinResult, summary="学生签到（凭 4 位码）")
def do_checkin(
    checkin_id: int,
    payload: CheckinRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """码错 400 WRONG_CODE、已结束 409 CHECKIN_CLOSED、重复签到幂等返回首次时间。"""
    return classroom_service.do_checkin(db, user, checkin_id, payload.code)


# ---------- 点名 ----------
@router.post(
    "/courses/{course_id}/rollcalls/random",
    response_model=RollcallCandidate,
    summary="随机点名（教师）",
)
def random_rollcall(
    course_id: int,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    return classroom_service.random_rollcall(db, user, course_id)


@router.post(
    "/courses/{course_id}/rollcalls",
    response_model=RollcallOut,
    status_code=status.HTTP_201_CREATED,
    summary="记录点名结果（教师）",
)
def record_rollcall(
    course_id: int,
    payload: RollcallCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """result 只接受 present / absent / late；不在名单的学生 400 NOT_IN_COURSE。"""
    return classroom_service.record_rollcall(db, user, course_id, payload)


@router.get("/courses/{course_id}/rollcalls", response_model=list[RollcallOut], summary="点名记录（教师）")
def list_rollcalls(
    course_id: int,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return classroom_service.list_rollcalls(db, user, course_id)


# ---------- 提问 ----------
@router.get("/courses/{course_id}/questions", response_model=list[QuestionOut], summary="课堂提问列表")
def list_questions(
    course_id: int,
    user: User = Depends(require_roles("student", "teacher")),
    db: Session = Depends(get_db),
) -> list[dict]:
    """学生限已选课；教师限自己的课。学生能看到全班的提问（讨论氛围）。"""
    return classroom_service.list_questions(db, user, course_id)


@router.post(
    "/courses/{course_id}/questions",
    response_model=QuestionOut,
    status_code=status.HTTP_201_CREATED,
    summary="学生提问",
)
def create_question(
    course_id: int,
    payload: QuestionCreate,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    return classroom_service.create_question(db, user, course_id, payload)


@router.post("/questions/{question_id}/answer", response_model=QuestionOut, summary="教师回答提问")
def answer_question(
    question_id: int,
    payload: AnswerCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    return classroom_service.answer_question(db, user, question_id, payload)


# ---------- 讨论 ----------
@router.get("/courses/{course_id}/discussions", response_model=list[DiscussionOut], summary="班级讨论列表")
def list_discussions(
    course_id: int,
    user: User = Depends(require_roles("student", "teacher")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return classroom_service.list_discussions(db, user, course_id)


@router.post(
    "/courses/{course_id}/discussions",
    response_model=DiscussionOut,
    status_code=status.HTTP_201_CREATED,
    summary="发一条讨论",
)
def create_discussion(
    course_id: int,
    payload: DiscussionCreate,
    user: User = Depends(require_roles("student", "teacher")),
    db: Session = Depends(get_db),
) -> dict:
    return classroom_service.create_discussion(db, user, course_id, payload)