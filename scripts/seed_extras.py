"""演示扩展数据（幂等）：班级提问 / 讨论、课程分组、身份申请。

批次2-1（班级空间）、3-1（树洞）、3-3（分组分发）、3-4（评论/身份审核）的界面演示
需要这些数据，但 scripts/seed.py 没写，这里单独补一份。
MySQL 与 SQLite 通用：只做 SELECT 判重 + INSERT，不写数据库方言。
"""
from __future__ import annotations

from sqlalchemy import text


def _one(db, sql: str, **params):
    row = db.execute(text(sql), params).first()
    return row[0] if row else None


def run_extras(db) -> dict:
    course_id = _one(db, "SELECT id FROM course WHERE code = 'CS101'")
    if not course_id:
        print("[extras] 找不到 CS101，跳过")
        return {}

    student_ids = [
        r[0] for r in db.execute(text("SELECT id FROM student ORDER BY student_no")).all()
    ]
    if len(student_ids) < 4:
        print("[extras] 学生不足，跳过")
        return {}

    teacher_uid = _one(db, "SELECT id FROM user WHERE username = 'T2001'")
    student_uid = _one(db, "SELECT id FROM user WHERE username = '2024001'")

    added = {"questions": 0, "discussions": 0, "classes": 0, "identities": 0}

    # ---------- 班级提问（含 1 条已隐藏，用于演示"恢复"） ----------
    if not _one(db, "SELECT COUNT(*) FROM class_question WHERE course_id = :c", c=course_id):
        rows = [
            (student_ids[0], "红黑树删除时，如果被删结点有两个孩子，为什么要找后继而不是前驱？", "answered",
             "两者都可以，课本习惯用后继；关键是保持中序有序，你可以试着用前驱推一遍对称过程。", 0),
            (student_ids[2] if len(student_ids) > 2 else student_ids[0],
             "KMP 的 next 数组我总是手工算错，有没有校验办法？", "open", None, 0),
            (student_ids[3] if len(student_ids) > 3 else student_ids[0],
             "哈希冲突用链地址法时，链表太长要不要转红黑树？Java 里好像是 8 就转。", "open", None, 0),
            (student_ids[1], "作业里第三题的输入规模是 10^5，O(n log n) 够吗？", "open", None, 1),
        ]
        for sid, content, status, answer, hidden in rows:
            db.execute(
                text(
                    """INSERT INTO class_question
                       (course_id, student_id, content, status, answer, answered_by, is_hidden)
                       VALUES (:c, :s, :t, :st, :a, :ab, :h)"""
                ),
                {"c": course_id, "s": sid, "t": content, "st": status, "a": answer,
                 "ab": teacher_uid if answer else None, "h": hidden},
            )
            added["questions"] += 1

    # ---------- 班级讨论 ----------
    if not _one(db, "SELECT COUNT(*) FROM class_discussion WHERE course_id = :c", c=course_id):
        rows = [
            (student_uid, "第 2 章的栈和队列，我用两个栈模拟队列，push 的时候总把顺序搞反，有人有口诀吗？"),
            (teacher_uid, "提醒一下：下周三随堂小测，范围是第 1–2 章，重点在线性表与栈队列的应用题。"),
            (student_ids[4] if len(student_ids) > 4 else student_ids[0],
             "图书馆四楼有《算法导论》中译本，需要的话可以去借，我放了三天。"),
            (student_ids[5] if len(student_ids) > 5 else student_ids[1],
             "老师，树那一章的递归写法能不能也给一版非递归模板？迭代写中序总是不熟。"),
        ]
        for uid, content in rows:
            db.execute(
                text("INSERT INTO class_discussion (course_id, user_id, content, is_hidden) VALUES (:c, :u, :t, 0)"),
                {"c": course_id, "u": uid, "t": content},
            )
            added["discussions"] += 1

    # ---------- 课程分组（1 班 / 2 班，各 2 人） ----------
    if not _one(db, "SELECT COUNT(*) FROM course_class WHERE course_id = :c", c=course_id):
        for name, members in (("1 班", student_ids[:2]), ("2 班", student_ids[2:4])):
            db.execute(
                text("INSERT INTO course_class (course_id, name, note, created_by) VALUES (:c, :n, :note, :u)"),
                {"c": course_id, "n": name, "note": "演示分组", "u": teacher_uid},
            )
            class_id = _one(db, "SELECT id FROM course_class WHERE course_id = :c AND name = :n", c=course_id, n=name)
            for sid in members:
                db.execute(
                    text("INSERT INTO course_class_member (class_id, student_id) VALUES (:cid, :s)"),
                    {"cid": class_id, "s": sid},
                )
            added["classes"] += 1

    # ---------- 身份申请（3 条待审 + 1 条已通过） ----------
    if not _one(db, "SELECT COUNT(*) FROM identity_request"):
        rows = [
            ("2024011", "周明", "student", "转专业补录，需重新认定学籍与班级", "pending"),
            ("T2010", "孙越", "teacher", "新入职教师，申请开通任课与成绩录入权限", "pending"),
            ("2024012", "林嘉怡", "student", "休学复学，身份需重新核验", "pending"),
            ("T2008", "陈立", "teacher", "在职教师续期认证", "approved"),
        ]
        for username, real_name, role, reason, status in rows:
            db.execute(
                text(
                    """INSERT INTO identity_request (username, real_name, role, reason, status)
                       VALUES (:u, :r, :role, :reason, :st)"""
                ),
                {"u": username, "r": real_name, "role": role, "reason": reason, "st": status},
            )
            added["identities"] += 1

    db.commit()
    print(
        f"[extras] 提问 {added['questions']} / 讨论 {added['discussions']} / "
        f"分组 {added['classes']} / 身份申请 {added['identities']}"
    )
    return added