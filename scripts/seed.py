"""种子数据脚本（全虚构）。

用法（在仓库根目录执行）：
    python scripts/seed.py            # 首次灌入；检测到已有数据则拒绝覆盖
    python scripts/seed.py --reset    # 清空所有业务表后重灌（演示前复位）

内容：2 院系 / 3 专业 / 12 账号（1 管理员 + 3 教师 + 8 学生）/ 5 门课程 / 选课样本。
密码统一为中国大陆课程设计演示口令，bcrypt 哈希后入库，库中不存在明文。

知识库切片与专注历史属于 D2 范围，本脚本暂不写入（见 3 天落地方案 D2）。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# 允许从仓库根目录直接运行：把 backend/ 加入 sys.path
BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import text  # noqa: E402

from app.core.constants import DEMO_PASSWORD, SEMESTERS  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402

DEPTS = [
    ("CS", "计算机学院"),
    ("FL", "外国语学院"),
]

MAJORS = [
    ("CS01", "计算机科学与技术", "CS"),
    ("CS02", "软件工程", "CS"),
    ("FL01", "英语", "FL"),
]

# (username, real_name, role, email)
USERS = [
    ("admin", "李教务", "admin", "admin@demo.edu"),
    ("T2001", "王立群", "teacher", "t2001@demo.edu"),
    ("T2002", "周敏", "teacher", "t2002@demo.edu"),
    ("T2003", "陈可欣", "teacher", "t2003@demo.edu"),
    ("2024001", "陈嘉禾", "student", "s2024001@demo.edu"),
    ("2024002", "林一诺", "student", "s2024002@demo.edu"),
    ("2024003", "赵子涵", "student", "s2024003@demo.edu"),
    ("2024004", "吴雨桐", "student", "s2024004@demo.edu"),
    ("2024005", "郑思远", "student", "s2024005@demo.edu"),
    ("2024006", "孙皓宇", "student", "s2024006@demo.edu"),
    ("2024007", "黄梦琪", "student", "s2024007@demo.edu"),
    ("2024008", "徐文博", "student", "s2024008@demo.edu"),
]

# (username, real_name, teacher_no, dept_code, title)
TEACHERS = [
    ("T2001", "王立群", "T2001", "CS", "教授"),
    ("T2002", "周敏", "T2002", "CS", "副教授"),
    ("T2003", "陈可欣", "T2003", "FL", "讲师"),
]

# (username, real_name, student_no, major_code, grade_year, class_name)
STUDENTS = [
    ("2024001", "陈嘉禾", "2024001", "CS01", 2024, "计科2401"),
    ("2024002", "林一诺", "2024002", "CS01", 2024, "计科2401"),
    ("2024003", "赵子涵", "2024003", "CS01", 2024, "计科2401"),
    ("2024004", "吴雨桐", "2024004", "CS01", 2024, "计科2402"),
    ("2024005", "郑思远", "2024005", "CS02", 2024, "软工2401"),
    ("2024006", "孙皓宇", "2024006", "CS02", 2024, "软工2401"),
    ("2024007", "黄梦琪", "2024007", "CS02", 2024, "软工2402"),
    ("2024008", "徐文博", "2024008", "FL01", 2024, "英语2401"),
]

# (code, name, dept_code, teacher_no, credit, hours, capacity, status, reject_reason, description)
COURSES = [
    ("CS101", "数据结构", "CS", "T2001", 4.0, 64, 40, "approved", None,
     "线性表、树、图与基础算法实现，配套 5 次编程作业。先修：程序设计基础。"),
    ("CS201", "Web 应用开发", "CS", "T2002", 3.0, 48, 35, "approved", None,
     "HTML/CSS/JavaScript 到 Vue 组件化开发，含一次小组项目。"),
    ("EN101", "大学英语（三）", "FL", "T2003", 2.0, 32, 60, "approved", None,
     "学术阅读与写作训练，含两次写作作业。"),
    ("CS301", "算法设计与分析", "CS", "T2001", 3.0, 48, 30, "pending", None,
     "分治、动态规划、贪心与复杂度分析。（待审核演示用）"),
    ("CS401", "数据库原理", "CS", "T2002", 3.0, 48, 35, "rejected",
     "课程简介缺少先修要求说明，请补充后重新提交。",
     "关系模型、SQL、事务与索引。（驳回演示用）"),
]

# (student_no, course_code)
ENROLLMENTS = [
    ("2024001", "CS101"), ("2024002", "CS101"), ("2024003", "CS101"),
    ("2024004", "CS101"), ("2024005", "CS101"), ("2024006", "CS101"),
    ("2024001", "CS201"), ("2024002", "CS201"), ("2024005", "CS201"),
    ("2024001", "EN101"), ("2024003", "EN101"), ("2024008", "EN101"),
]

ALL_TABLES = [
    "token_blacklist",
    "ai_call_log", "chat_message", "chat_session", "kb_chunk", "kb_doc",
    "focus_session", "focus_daily_stat", "pet",
    "prestudy_read", "prestudy",
    "submission_review", "submission", "assignment",
    "grade", "enrollment", "course_audit", "course",
    "notice", "teacher", "student", "major", "dept", "user",
]


def _reset(db) -> None:
    """清空所有业务表，并把自增重置为 1。

    只 DELETE 不重置自增会让每次 reset 后 id 持续漂移（第二次 reset 后 dept.id 从 3 开始），
    导致演示脚本/测试里引用 id=1 的地方失效；这里一并 ALTER AUTO_INCREMENT。
    """
    db.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
    for table in ALL_TABLES:
        db.execute(text(f"DELETE FROM `{table}`"))
        db.execute(text(f"ALTER TABLE `{table}` AUTO_INCREMENT = 1"))
    db.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    db.commit()


def _already_seeded(db) -> bool:
    count = db.scalar(text("SELECT COUNT(*) FROM `user`")) or 0
    return count > 0


def seed(reset: bool = False) -> None:
    db = SessionLocal()
    try:
        if reset:
            print("[seed] --reset：清空所有业务表 ...")
            _reset(db)
        elif _already_seeded(db):
            print("[seed] 检测到已有数据，跳过。需要重灌请加 --reset")
            return

        # 12 个账号共用同一口令，哈希只算一次（bcrypt Cost=12 较慢）
        password_hash = hash_password(DEMO_PASSWORD)

        # 1) 院系
        dept_ids: dict[str, int] = {}
        for code, name in DEPTS:
            db.execute(text("INSERT INTO dept (code, name) VALUES (:code, :name)"),
                       {"code": code, "name": name})
            dept_ids[code] = db.scalar(text("SELECT id FROM dept WHERE code = :code"), {"code": code})

        # 2) 专业
        major_ids: dict[str, int] = {}
        for code, name, dept_code in MAJORS:
            db.execute(
                text("INSERT INTO major (dept_id, code, name) VALUES (:dept_id, :code, :name)"),
                {"dept_id": dept_ids[dept_code], "code": code, "name": name},
            )
            major_ids[code] = db.scalar(text("SELECT id FROM major WHERE code = :code"), {"code": code})

        # 3) 账号
        user_ids: dict[str, int] = {}
        for username, real_name, role, email in USERS:
            db.execute(
                text("""INSERT INTO `user` (username, password_hash, real_name, role, email, is_active)
                        VALUES (:username, :pwd, :real_name, :role, :email, 1)"""),
                {"username": username, "pwd": password_hash, "real_name": real_name,
                 "role": role, "email": email},
            )
            user_ids[username] = db.scalar(
                text("SELECT id FROM `user` WHERE username = :u"), {"u": username}
            )

        # 4) 教师档案
        teacher_ids: dict[str, int] = {}
        for username, real_name, teacher_no, dept_code, title in TEACHERS:
            db.execute(
                text("""INSERT INTO teacher (user_id, teacher_no, dept_id, title)
                        VALUES (:user_id, :no, :dept_id, :title)"""),
                {"user_id": user_ids[username], "no": teacher_no,
                 "dept_id": dept_ids[dept_code], "title": title},
            )
            teacher_ids[teacher_no] = db.scalar(
                text("SELECT id FROM teacher WHERE teacher_no = :no"), {"no": teacher_no}
            )

        # 5) 学生档案
        student_ids: dict[str, int] = {}
        for username, real_name, student_no, major_code, grade_year, class_name in STUDENTS:
            db.execute(
                text("""INSERT INTO student (user_id, student_no, major_id, grade_year, class_name)
                        VALUES (:user_id, :no, :major_id, :year, :class_name)"""),
                {"user_id": user_ids[username], "no": student_no,
                 "major_id": major_ids[major_code], "year": grade_year, "class_name": class_name},
            )
            student_ids[student_no] = db.scalar(
                text("SELECT id FROM student WHERE student_no = :no"), {"no": student_no}
            )

        # 6) 课程（含 1 门待审、1 门驳回，用于审核演示）
        semester = SEMESTERS[0]
        course_ids: dict[str, int] = {}
        for code, name, dept_code, teacher_no, credit, hours, capacity, status, reject_reason, desc in COURSES:
            db.execute(
                text("""INSERT INTO course
                        (code, name, dept_id, teacher_id, semester, credit, hours, capacity,
                         description, status, reject_reason)
                        VALUES
                        (:code, :name, :dept_id, :teacher_id, :semester, :credit, :hours,
                         :capacity, :desc, :status, :reject)"""),
                {"code": code, "name": name, "dept_id": dept_ids[dept_code],
                 "teacher_id": teacher_ids[teacher_no], "semester": semester,
                 "credit": credit, "hours": hours, "capacity": capacity,
                 "desc": desc, "status": status, "reject": reject_reason},
            )
            course_ids[code] = db.scalar(
                text("SELECT id FROM course WHERE code = :code AND semester = :s"),
                {"code": code, "s": semester},
            )

        # 7) 选课
        for student_no, course_code in ENROLLMENTS:
            db.execute(
                text("""INSERT INTO enrollment (course_id, student_id, status)
                        VALUES (:course_id, :student_id, 'selected')"""),
                {"course_id": course_ids[course_code], "student_id": student_ids[student_no]},
            )

        # 8)~12) D1 下午样本：作业/提交/批阅、成绩（含 2 名 <58 预警）、知识库、公告、专注与萌宠
        stats = _seed_practice(db, user_ids, teacher_ids, student_ids, course_ids)

        db.commit()

        print("[seed] 完成：")
        print(f"  院系 {len(DEPTS)} / 专业 {len(MAJORS)} / 账号 {len(USERS)} "
              f"（teacher {len(TEACHERS)} + student {len(STUDENTS)} + admin 1）")
        print(f"  课程 {len(COURSES)}（approved 3 / pending 1 / rejected 1）/ 选课 {len(ENROLLMENTS)} 条")
        print(
            f"  作业 {stats['assignments']} / 提交 {stats['submissions']}（含 1 条迟交）/ 成绩 {stats['grades']}"
            f"（2 名总评<58 用于预警）/ 知识 {stats['kb_docs']} 篇 {stats['kb_chunks']} 切片"
        )
        print(f"  公告 {stats['notices']} / 专注历史 {stats['focus']} 天（连续打卡 3 天）/ 萌宠 1 只")
        print(f"  课前预习 {stats['prestudies']} 条（含 1 条已读记录，演示已读/未读两种状态）")
        print(f"  演示口令：{DEMO_PASSWORD}（库中仅存 bcrypt 哈希）")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _seed_practice(db, user_ids, teacher_ids, student_ids, course_ids) -> dict:
    """D1 下午样本：让 D2 的作业/成绩/助教/专注页面一打开就有内容。

    约定：
    - 作业截止时间取未来（便于演示"未截止可提交"），其中 1 条提交标记迟交；
    - 成绩用运行时生成列 final_score=0.4*平时+0.6*期末，其中 2 名总评 <58（预警演示）；
    - 知识库切片是 D2 助教检索的数据源，文本自包含、可直接回答；
    - 专注与萌宠给 2024001 一条连续 3 天打卡的成长线。
    """
    teacher_by_course = {row[0]: row[3] for row in COURSES}

    # 8) 作业
    assignments = [
        ("CS101", "第 1 章 线性表练习",
         "实现顺序表与单链表，完成 3 道基础题。提交文字说明 + 关键代码片段；助教只给思路提示，不直接给答案。",
         "2026-12-20 23:59:59", "T2001"),
        ("CS101", "第 2 章 栈与队列",
         "用栈实现括号匹配，用队列模拟打印任务，并说明时间复杂度。", "2026-12-25 23:59:59", "T2001"),
        ("CS201", "组件化改造作业",
         "把给定静态页面改造成 2 个以上 Vue 组件，说明父子通信方式。", "2026-12-22 23:59:59", "T2002"),
    ]
    assignment_ids: dict[str, int] = {}
    for course_code, title, content, deadline, teacher_no in assignments:
        db.execute(
            text("""INSERT INTO assignment (course_id, title, content, deadline, created_by)
                    VALUES (:c, :t, :ct, :d, :u)"""),
            {"c": course_ids[course_code], "t": title, "ct": content, "d": deadline,
             "u": user_ids[teacher_no]},
        )
        assignment_ids[title] = db.scalar(
            text("SELECT id FROM assignment WHERE title = :t"), {"t": title}
        )

    # 8.5) 课前预习（教师发布；含 1 条已读记录用于演示两种状态）
    prestudies = [
        ("CS101", "第 1 章 线性表 · 课前预习",
         "先读教材 1.2 节，弄清顺序表与链表在插入、删除上的差异；试着写出插入节点的伪代码，课上对比讲解。",
         "", "2026-12-19 22:00:00", "T2001"),
        ("CS101", "第 2 章 栈与队列 · 课前预习",
         "预习栈的 LIFO 与队列的 FIFO 特性，各想一个生活中的例子（撤销操作、打印队列），上课分享。",
         "https://example.com/cs101/ch2", "2026-12-24 22:00:00", "T2001"),
        ("CS201", "Vue 组件化 · 课前预习",
         "回顾 props / emit 的用法，把一个页面拆成三个组件的拆法先写下来，课上讨论边界怎么划。",
         "", "2026-12-21 22:00:00", "T2002"),
    ]
    prestudy_ids: dict[str, int] = {}
    for course_code, title, content, url, deadline, teacher_no in prestudies:
        db.execute(
            text("""INSERT INTO prestudy (course_id, created_by, title, content, resource_url, deadline)
                    VALUES (:c, :u, :t, :ct, :url, :d)"""),
            {"c": course_ids[course_code], "u": user_ids[teacher_no], "t": title,
             "ct": content, "url": url or None, "d": deadline},
        )
        prestudy_ids[title] = db.scalar(text("SELECT id FROM prestudy WHERE title = :t"), {"t": title})

    db.execute(
        text("""INSERT INTO prestudy_read (prestudy_id, student_id) VALUES (:p, :s)"""),
        {"p": prestudy_ids["第 1 章 线性表 · 课前预习"], "s": student_ids["2024001"]},
    )

    # 9) 作业提交（含 1 条迟交）
    submissions = [
        ("第 1 章 线性表练习", "2024001", "顺序表用连续存储实现；链表用节点 + next，插入删除为 O(1)。", 0),
        ("第 1 章 线性表练习", "2024002", "按课上模板完成，附了测试用例运行结果。", 0),
        ("第 1 章 线性表练习", "2024003", "补交说明：链表反转先用递归，栈深 1000 溢出，改迭代后正常。", 1),
        ("第 2 章 栈与队列", "2024004", "括号匹配：遇左括号入栈，遇右括号弹栈比对，结束时栈空即合法。", 0),
        ("组件化改造作业", "2024005", "拆成 Header / Sidebar / Content 三个组件，props 下行、emit 上行。", 0),
        ("组件化改造作业", "2024006", "拆成两个组件，状态统一放父组件管理。", 0),
    ]
    for title, student_no, content_text, is_late in submissions:
        db.execute(
            text("""INSERT INTO submission (assignment_id, student_id, content_text, is_late, status)
                    VALUES (:a, :s, :ct, :late, 'submitted')"""),
            {"a": assignment_ids[title], "s": student_ids[student_no], "ct": content_text, "late": is_late},
        )

    # 10) 一条已批阅（教师评语 + AI 鼓励反馈）
    reviewed_id = db.scalar(
        text("""SELECT s.id FROM submission s
                JOIN student st ON st.id = s.student_id
                WHERE st.student_no = '2024001' ORDER BY s.id LIMIT 1""")
    )
    if reviewed_id:
        db.execute(text("UPDATE submission SET status = 'reviewed' WHERE id = :id"), {"id": reviewed_id})
        db.execute(
            text("""INSERT INTO submission_review
                    (submission_id, reviewer_id, score, teacher_comment, ai_comment, ai_status)
                    VALUES (:s, :r, 88, :tc, :ac, 'done')"""),
            {"s": reviewed_id, "r": user_ids["T2001"],
             "tc": "思路清楚。链表部分建议画出指针变化图，答辩时更容易讲明白。",
             "ac": "你把顺序表和链表都动手实现了，还注意到插入删除的复杂度差异，这个对比很有价值。"
                   "下次可以在提交里补一句边界情况的处理，会更完整。"},
        )

    # 11) 成绩：2024003（53.0）与 2024006（55.6）低于 58，用于学情预警演示
    grades = [
        ("2024001", "CS101", 88, 90), ("2024002", "CS101", 76, 82), ("2024003", "CS101", 50, 55),
        ("2024004", "CS101", 68, 72), ("2024005", "CS101", 92, 85), ("2024006", "CS101", 55, 56),
        ("2024001", "CS201", 85, 88), ("2024002", "CS201", 70, 74), ("2024005", "CS201", 90, 92),
        ("2024001", "EN101", 82, 86), ("2024003", "EN101", 60, 62), ("2024008", "EN101", 95, 93),
    ]
    for student_no, course_code, usual, exam in grades:
        db.execute(
            text("""INSERT INTO grade (course_id, student_id, usual_score, exam_score, updated_by)
                    VALUES (:c, :s, :u, :e, :by)"""),
            {"c": course_ids[course_code], "s": student_ids[student_no], "u": usual, "e": exam,
             "by": user_ids[teacher_by_course[course_code]]},
        )

    # 12) 知识库（助教检索源；切片文本自包含，便于直接回答）
    kb_docs = [
        {
            "title": "数据结构常见问题（CS101）",
            "doc_type": "course_faq",
            "course_code": "CS101",
            "chunks": [
                ("链表反转怎么写？", "链表 反转 指针 迭代 递归",
                 "链表反转推荐三指针迭代：prev 置空、cur 指向头，循环中先保存 next，再让 cur.next 指向 prev，"
                 "最后 prev 与 cur 后移。递归写法更短，但栈深随链表长度线性增长，长链表容易溢出，作业里建议先写迭代版。"),
                ("时间复杂度怎么估？", "复杂度 大O 时间复杂度 循环",
                 "数清最内层语句相对 n 的执行次数：单层循环是 O(n)，两层嵌套且都与 n 相关是 O(n²)，"
                 "每次规模折半（如二分）是 O(log n)。写作业时说明“最坏情况”下的量级即可，不必推导常数项。"),
                ("递归为什么会栈溢出？", "递归 栈溢出 深度",
                 "每次递归调用都会压入一个栈帧，深度超过系统栈上限（常见几千层）就会溢出。"
                 "处理长链表的递归、未加收敛条件的递归最容易触发；改成迭代或显式用栈模拟即可。"),
            ],
        },
        {
            "title": "选课与退课操作指南",
            "doc_type": "operation_guide",
            "course_code": None,
            "chunks": [
                ("怎么选课？", "选课 操作 入口 步骤",
                 "进入“选课中心”（学生端底部第二个入口），选择学期后点课程卡片上的“选课”。"
                 "卡片会显示余量，例如 32/40 表示还能选 8 人；选课成功后顶部会提示剩余名额。"
                 "卡片会显示余量，例如 32/40 表示还能选 8 人；选课成功后顶部会提示剩余名额。"),
                ("选错了怎么退？", "退课 取消 已选",
                 "在“选课中心”找到已选课程，卡片上按钮变成“退课”，点击并确认即可。"
                 "退课后记录会保留，之后仍可重新选回，前提是名额没被占满。"),
                ("名额满了怎么办？", "名额 已满 容量",
                 "课程卡片显示“名额已满”时无法选课。可以过几天再看（有人退课会释放名额），"
                 "或联系任课教师与教务管理员确认是否扩容量。"),
            ],
        },
        {
            "title": "作业提交与批阅说明",
            "doc_type": "operation_guide",
            "course_code": None,
            "chunks": [
                ("截止后还能提交吗？", "截止 迟交 提交",
                 "可以提交，但会被标记为“迟交”，教师批阅页能看到这个标记。截止前重复提交是覆盖更新，不会产生多条记录。"),
                ("怎么看评语和分数？", "评语 分数 批阅 反馈",
                 "在“作业”列表里，已批阅的作业会显示分数、教师评语，以及一段 AI 生成的鼓励性反馈（教师可改写后保存）。"),
            ],
        },
    ]
    kb_chunk_count = 0
    for doc in kb_docs:
        db.execute(
            text("""INSERT INTO kb_doc (title, doc_type, course_id, created_by, is_active)
                    VALUES (:t, :dt, :c, :u, 1)"""),
            {"t": doc["title"], "dt": doc["doc_type"],
             "c": course_ids.get(doc["course_code"]) if doc["course_code"] else None,
             "u": user_ids["admin"]},
        )
        doc_id = db.scalar(text("SELECT id FROM kb_doc WHERE title = :t"), {"t": doc["title"]})
        for seq, (content, keywords, _answer) in enumerate(doc["chunks"], start=1):
            db.execute(
                text("""INSERT INTO kb_chunk (doc_id, seq, content, keywords)
                        VALUES (:d, :s, :c, :k)"""),
                # content 里带问题 + 答案，检索与引用都更自然
                {"d": doc_id, "s": seq, "c": f"{content}{_answer}", "k": keywords},
            )
            kb_chunk_count += 1

    # 13) 公告
    db.execute(
        text("""INSERT INTO notice (title, content, publisher_id, target_role, is_pinned)
                VALUES (:t, :c, :p, 'student', 1)"""),
        {"t": "选课截止提醒（12 月 20 日 18:00）",
         "c": "请在截止前完成选课与退课。选课结果以“我的选课”为准，名额以课程卡片上的实时余量为准。",
         "p": user_ids["admin"]},
    )

    # 14) 专注历史 + 萌宠（2024001：连续 3 天，幼崽阶段）
    db.execute(
        text("""INSERT INTO pet (student_id, nickname, exp, stage, last_grow_at)
                VALUES (:s, '小专注', 120, 'baby', NOW())"""),
        {"s": student_ids["2024001"]},
    )
    focus_days = [
        ("2026-12-14", 45, 2, 40),
        ("2026-12-15", 45, 0, 42),
        ("2026-12-16", 45, 1, 44),
    ]
    for streak, (day, minutes, leaves, points) in enumerate(focus_days, start=1):
        db.execute(
            text("""INSERT INTO focus_session
                    (student_id, planned_minutes, started_at, finished_at, leave_count,
                     away_seconds, effective_seconds, earned_points, status, summary_text)
                    VALUES (:s, :p, :start, :end, :lv, :away, :eff, :pt, 'finished', :sum)"""),
            {"s": student_ids["2024001"], "p": minutes,
             "start": f"{day} 21:00:00", "end": f"{day} 21:45:00",
             "lv": leaves, "away": leaves * 60, "eff": minutes * 60, "pt": points,
             "sum": f"今天你专注了 {minutes} 分钟，离开 {leaves} 次，获得 {points} 成长值。"},
        )
        db.execute(
            text("""INSERT INTO focus_daily_stat
                    (student_id, stat_date, effective_seconds, session_count, points_earned,
                     cap_applied, is_checked_in, streak_days)
                    VALUES (:s, :d, :eff, 1, :pt, 0, 1, :streak)"""),
            {"s": student_ids["2024001"], "d": day, "eff": minutes * 60, "pt": points, "streak": streak},
        )

    return {
        "assignments": len(assignments),
        "submissions": len(submissions),
        "grades": len(grades),
        "kb_docs": len(kb_docs),
        "kb_chunks": kb_chunk_count,
        "notices": 1,
        "focus": len(focus_days),
        "prestudies": len(prestudies),
        "prestudy_reads": 1,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="灌入虚构种子数据")
    parser.add_argument("--reset", action="store_true", help="清空所有业务表后重灌")
    args = parser.parse_args()
    seed(reset=args.reset)