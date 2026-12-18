-- ============================================================
-- AI 赋能高校教务管理系统 建表脚本
-- MySQL 8.0+ / InnoDB / utf8mb4
-- 执行顺序：字典 → 账号 → 教务 → AI → 专注
-- ============================================================

CREATE DATABASE IF NOT EXISTS ai_edu_jw
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE ai_edu_jw;
SET time_zone = '+08:00';

-- ---------- 1. dept 院系 ----------
CREATE TABLE dept (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  code        VARCHAR(16)  NOT NULL COMMENT '院系代码，如 CS',
  name        VARCHAR(64)  NOT NULL COMMENT '院系名称',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_dept_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='院系字典';

-- ---------- 2. major 专业 ----------
CREATE TABLE major (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  dept_id     BIGINT UNSIGNED NOT NULL,
  code        VARCHAR(16)  NOT NULL COMMENT '专业代码',
  name        VARCHAR(64)  NOT NULL,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_major_code (code),
  KEY idx_major_dept (dept_id),
  CONSTRAINT fk_major_dept FOREIGN KEY (dept_id) REFERENCES dept (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='专业字典';

-- ---------- 3. user 账号（三角色共用） ----------
CREATE TABLE user (
  id             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  username       VARCHAR(32)  NOT NULL COMMENT '登录名：学号/工号/管理员名',
  password_hash  VARCHAR(60)  NOT NULL COMMENT 'bcrypt 哈希，Cost=12，禁止明文',
  real_name      VARCHAR(32)  NOT NULL,
  role           ENUM('student','teacher','admin') NOT NULL,
  email          VARCHAR(64)  NULL COMMENT '演示数据为虚构邮箱',
  is_active      TINYINT(1)   NOT NULL DEFAULT 1 COMMENT '0=停用，登录返回 403',
  last_login_at  DATETIME     NULL,
  created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_user_username (username),
  KEY idx_user_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='登录账号主体';

-- ---------- 4. student 学生档案 ----------
CREATE TABLE student (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id     BIGINT UNSIGNED NOT NULL,
  student_no  VARCHAR(16)  NOT NULL COMMENT '学号',
  major_id    BIGINT UNSIGNED NOT NULL,
  grade_year  SMALLINT     NOT NULL COMMENT '入学年份，如 2024',
  class_name  VARCHAR(32)  NOT NULL COMMENT '班级，如 计科2401',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_student_user (user_id),
  UNIQUE KEY uk_student_no (student_no),
  KEY idx_student_major (major_id),
  CONSTRAINT fk_student_user  FOREIGN KEY (user_id)  REFERENCES user (id)  ON DELETE CASCADE,
  CONSTRAINT fk_student_major FOREIGN KEY (major_id) REFERENCES major (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学生档案（与 user 一对一）';

-- ---------- 5. teacher 教师档案 ----------
CREATE TABLE teacher (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id     BIGINT UNSIGNED NOT NULL,
  teacher_no  VARCHAR(16)  NOT NULL COMMENT '工号',
  dept_id     BIGINT UNSIGNED NOT NULL,
  title       VARCHAR(16)  NOT NULL DEFAULT '讲师' COMMENT '职称',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_teacher_user (user_id),
  UNIQUE KEY uk_teacher_no (teacher_no),
  KEY idx_teacher_dept (dept_id),
  CONSTRAINT fk_teacher_user FOREIGN KEY (user_id) REFERENCES user (id) ON DELETE CASCADE,
  CONSTRAINT fk_teacher_dept FOREIGN KEY (dept_id) REFERENCES dept (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='教师档案（与 user 一对一）';

-- ---------- 6. course 课程（教学班粒度） ----------
CREATE TABLE course (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  code          VARCHAR(32)  NOT NULL COMMENT '课程号',
  name          VARCHAR(64)  NOT NULL,
  dept_id       BIGINT UNSIGNED NOT NULL COMMENT '开课院系',
  teacher_id    BIGINT UNSIGNED NOT NULL COMMENT '任课教师',
  semester      VARCHAR(16)  NOT NULL COMMENT '学期，如 2026-2027-1',
  credit        DECIMAL(3,1) NOT NULL COMMENT '学分，如 3.0',
  hours         SMALLINT     NOT NULL COMMENT '学时',
  capacity      SMALLINT     NOT NULL DEFAULT 40 COMMENT '容量上限',
  description   TEXT         NULL COMMENT '课程简介，供选课卡片与助教上下文',
  status        ENUM('draft','pending','approved','rejected','archived')
                NOT NULL DEFAULT 'draft' COMMENT 'draft 草稿/pending 待审/approved 通过/rejected 驳回/archived 归档',
  reject_reason VARCHAR(255) NULL COMMENT '驳回意见，必填于驳回动作',
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_course_code_semester (code, semester),
  KEY idx_course_teacher (teacher_id),
  KEY idx_course_status (status),
  CONSTRAINT fk_course_dept    FOREIGN KEY (dept_id)    REFERENCES dept (id)    ON DELETE RESTRICT,
  CONSTRAINT fk_course_teacher FOREIGN KEY (teacher_id) REFERENCES teacher (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程/教学班，含审核状态';

-- ---------- 7. course_audit 建课审核流水 ----------
CREATE TABLE course_audit (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id   BIGINT UNSIGNED NOT NULL,
  auditor_id  BIGINT UNSIGNED NOT NULL COMMENT '审核人 user.id（admin）',
  action      ENUM('approve','reject') NOT NULL,
  remark      VARCHAR(255) NULL COMMENT 'reject 时必填',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_audit_course (course_id),
  CONSTRAINT fk_audit_course  FOREIGN KEY (course_id)  REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_audit_user    FOREIGN KEY (auditor_id) REFERENCES user (id)   ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程审核记录，支持多次审核';

-- ---------- 8. enrollment 选课 ----------
CREATE TABLE enrollment (
  id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id    BIGINT UNSIGNED NOT NULL,
  student_id   BIGINT UNSIGNED NOT NULL,
  status       ENUM('selected','dropped') NOT NULL DEFAULT 'selected',
  selected_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  dropped_at   DATETIME     NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_enroll_course_student (course_id, student_id),
  KEY idx_enroll_student (student_id, status),
  CONSTRAINT fk_enroll_course  FOREIGN KEY (course_id)  REFERENCES course (id)  ON DELETE RESTRICT,
  CONSTRAINT fk_enroll_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='选课记录；退课置 dropped 并留痕';

-- ---------- 9. grade 课程成绩 ----------
CREATE TABLE grade (
  id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id    BIGINT UNSIGNED NOT NULL,
  student_id   BIGINT UNSIGNED NOT NULL,
  usual_score  DECIMAL(5,2) NULL COMMENT '平时分 0-100',
  exam_score   DECIMAL(5,2) NULL COMMENT '期末分 0-100',
  final_score  DECIMAL(5,2) GENERATED ALWAYS AS
                 (CASE WHEN usual_score IS NULL OR exam_score IS NULL THEN NULL
                       ELSE ROUND(usual_score * 0.4 + exam_score * 0.6, 2) END) STORED
                 COMMENT '总评：平时40%+期末60%，唯一计算口径',
  updated_by   BIGINT UNSIGNED NOT NULL COMMENT '最后修改人 user.id',
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_grade_course_student (course_id, student_id),
  KEY idx_grade_student (student_id),
  CONSTRAINT fk_grade_course  FOREIGN KEY (course_id)  REFERENCES course (id)  ON DELETE CASCADE,
  CONSTRAINT fk_grade_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE,
  CONSTRAINT fk_grade_user    FOREIGN KEY (updated_by) REFERENCES user (id)    ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程成绩，总评为生成列';

-- ---------- 10. assignment 作业 ----------
CREATE TABLE assignment (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id   BIGINT UNSIGNED NOT NULL,
  title       VARCHAR(128) NOT NULL,
  content     TEXT         NOT NULL COMMENT '作业要求（助教仅据此前置提示，不直接给答案）',
  deadline    DATETIME     NOT NULL,
  created_by  BIGINT UNSIGNED NOT NULL COMMENT '发布教师 user.id',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_assign_course (course_id, deadline),
  CONSTRAINT fk_assign_course FOREIGN KEY (course_id)  REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_assign_user   FOREIGN KEY (created_by) REFERENCES user (id)   ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='作业布置';

-- ---------- 11. submission 作业提交 ----------
CREATE TABLE submission (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  assignment_id BIGINT UNSIGNED NOT NULL,
  student_id    BIGINT UNSIGNED NOT NULL,
  content_text  MEDIUMTEXT   NOT NULL COMMENT '文本作答（演示不采集真实隐私文件）',
  is_late       TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '1=晚于 deadline 提交',
  status        ENUM('submitted','reviewed') NOT NULL DEFAULT 'submitted',
  submitted_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_sub_assign_student (assignment_id, student_id),
  KEY idx_sub_student (student_id),
  CONSTRAINT fk_sub_assign  FOREIGN KEY (assignment_id) REFERENCES assignment (id) ON DELETE CASCADE,
  CONSTRAINT fk_sub_student FOREIGN KEY (student_id)    REFERENCES student (id)    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='作业提交；截止前重复提交为覆盖更新';

-- ---------- 12. submission_review 批阅 ----------
CREATE TABLE submission_review (
  id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  submission_id   BIGINT UNSIGNED NOT NULL,
  reviewer_id     BIGINT UNSIGNED NOT NULL COMMENT '批阅教师 user.id',
  score           DECIMAL(5,2) NULL COMMENT '作业分 0-100',
  teacher_comment TEXT         NULL COMMENT '教师文字评语',
  ai_comment      TEXT         NULL COMMENT 'AI 生成鼓励性反馈草稿，教师可改写',
  ai_status       ENUM('none','pending','done','failed') NOT NULL DEFAULT 'none',
  created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_review_submission (submission_id),
  CONSTRAINT fk_review_sub   FOREIGN KEY (submission_id) REFERENCES submission (id) ON DELETE CASCADE,
  CONSTRAINT fk_review_user  FOREIGN KEY (reviewer_id)   REFERENCES user (id)       ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='批阅结果：分数+评语+AI反馈状态';

-- ---------- 12b. submission_image 作业配图 ----------
CREATE TABLE submission_image (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  submission_id BIGINT UNSIGNED NOT NULL,
  url           VARCHAR(255) NOT NULL COMMENT '相对地址 /uploads/xxx.png',
  seq           SMALLINT NOT NULL DEFAULT 0,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_img_sub (submission_id),
  CONSTRAINT fk_img_sub FOREIGN KEY (submission_id) REFERENCES submission (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='作业提交配图（演示仅存本地文件，不采集真实隐私）';

-- ---------- 13. notice 公告 ----------
CREATE TABLE notice (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  title       VARCHAR(128) NOT NULL,
  content     TEXT         NOT NULL,
  publisher_id BIGINT UNSIGNED NOT NULL COMMENT '发布人 user.id（admin）',
  target_role ENUM('all','student','teacher') NOT NULL DEFAULT 'all',
  is_pinned   TINYINT(1)   NOT NULL DEFAULT 0,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_notice_target (target_role, created_at),
  CONSTRAINT fk_notice_user FOREIGN KEY (publisher_id) REFERENCES user (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='公告';

-- ---------- 14. kb_doc 知识文档 ----------
CREATE TABLE kb_doc (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  title       VARCHAR(128) NOT NULL,
  doc_type    ENUM('course_faq','operation_guide','policy') NOT NULL
              COMMENT 'course_faq 课程FAQ / operation_guide 操作指南 / policy 制度说明',
  course_id   BIGINT UNSIGNED NULL COMMENT '课程级 FAQ 绑定课程；通用指南为 NULL',
  created_by  BIGINT UNSIGNED NOT NULL,
  is_active   TINYINT(1) NOT NULL DEFAULT 1,
  created_at  DATETIME   NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_kbdoc_type (doc_type, is_active),
  KEY idx_kbdoc_course (course_id),
  CONSTRAINT fk_kbdoc_course FOREIGN KEY (course_id)  REFERENCES course (id) ON DELETE SET NULL,
  CONSTRAINT fk_kbdoc_user   FOREIGN KEY (created_by) REFERENCES user (id)   ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识文档（助教检索源）';

-- ---------- 15. kb_chunk 知识切片 ----------
CREATE TABLE kb_chunk (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  doc_id      BIGINT UNSIGNED NOT NULL,
  seq         SMALLINT     NOT NULL COMMENT '文档内切片序号，从 1 开始',
  content     VARCHAR(1000) NOT NULL COMMENT '切片正文，保留自包含语义',
  keywords    VARCHAR(255) NOT NULL DEFAULT '' COMMENT '空格分隔关键词，人工/规则抽取',
  hit_count   INT          NOT NULL DEFAULT 0 COMMENT '被检索命中次数，用于排序微调与演示',
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_chunk_doc_seq (doc_id, seq),
  FULLTEXT KEY ft_chunk (content, keywords) WITH PARSER ngram
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识切片，中文全文索引';

-- ---------- 16. chat_session 助教会话 ----------
CREATE TABLE chat_session (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id     BIGINT UNSIGNED NOT NULL,
  scene       ENUM('student','teacher','admin') NOT NULL COMMENT '口径场景',
  title       VARCHAR(64)  NOT NULL DEFAULT '新对话',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_chat_session_user (user_id, updated_at),
  CONSTRAINT fk_chat_session_user FOREIGN KEY (user_id) REFERENCES user (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='助教会话';

-- ---------- 17. chat_message 对话消息 ----------
CREATE TABLE chat_message (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  session_id  BIGINT UNSIGNED NOT NULL,
  role        ENUM('user','assistant') NOT NULL,
  content     TEXT         NOT NULL,
  sources     JSON         NULL COMMENT '[{"doc_id":1,"title":"...","chunk_id":3}] 引用来源',
  degraded    TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '1=AI 不可用，返回检索原文兜底',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_chat_msg_session (session_id, id),
  CONSTRAINT fk_chat_msg_session FOREIGN KEY (session_id) REFERENCES chat_session (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='助教对话消息';

-- ---------- 18. focus_session 专注会话 ----------
CREATE TABLE focus_session (
  id                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  student_id        BIGINT UNSIGNED NOT NULL,
  planned_minutes   SMALLINT     NOT NULL COMMENT '用户设定时长 10-120',
  started_at        DATETIME     NOT NULL COMMENT '服务端写入，唯一计时基准',
  last_heartbeat_at DATETIME     NULL,
  finished_at       DATETIME     NULL,
  leave_count       SMALLINT     NOT NULL DEFAULT 0 COMMENT '离开次数（visibilitychange/blur 上报）',
  away_seconds      INT          NOT NULL DEFAULT 0 COMMENT '累计离开秒数，服务端截断后累加',
  effective_seconds INT          NOT NULL DEFAULT 0 COMMENT '结算写入的有效专注秒数',
  earned_points     INT          NOT NULL DEFAULT 0 COMMENT '本次成长值',
  status            ENUM('running','finished','aborted') NOT NULL DEFAULT 'running'
                    COMMENT 'aborted=超时未结算被服务端判废',
  summary_text      VARCHAR(500) NULL COMMENT '结算生成的学习小结',
  created_at        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_focus_student (student_id, started_at),
  KEY idx_focus_status (status),
  CONSTRAINT fk_focus_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='单次专注会话';

-- ---------- 19. focus_daily_stat 每日专注汇总 ----------
CREATE TABLE focus_daily_stat (
  id               BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  student_id       BIGINT UNSIGNED NOT NULL,
  stat_date        DATE         NOT NULL COMMENT '按 UTC+8 自然日',
  effective_seconds INT         NOT NULL DEFAULT 0 COMMENT '当日累计有效秒数',
  session_count    TINYINT      NOT NULL DEFAULT 0 COMMENT '当日计分会话数',
  points_earned    INT          NOT NULL DEFAULT 0 COMMENT '当日实际发放成长值（含封顶）',
  cap_applied      TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '1=当日触发封顶',
  is_checked_in    TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '当日有计分即打卡',
  streak_days      SMALLINT     NOT NULL DEFAULT 0 COMMENT '截至当日的连续打卡天数',
  updated_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_daily_student_date (student_id, stat_date),
  CONSTRAINT fk_daily_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='每日专注汇总与打卡';

-- ---------- 20. pet 萌宠 ----------
CREATE TABLE pet (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  student_id  BIGINT UNSIGNED NOT NULL,
  nickname    VARCHAR(32)  NOT NULL DEFAULT '小专注',
  exp         INT          NOT NULL DEFAULT 0 COMMENT '累计成长值',
  stage       ENUM('egg','baby','teen','adult') NOT NULL DEFAULT 'egg'
              COMMENT '蛋→幼崽→少年→成年，由 exp 派生并持久化',
  species     VARCHAR(16)  NOT NULL DEFAULT 'dog'
              COMMENT '萌宠种类：dog/cat/sheep，学生可自由更换',
outfit      VARCHAR(16)  NULL COMMENT '穿戴的衣服 code，未穿为 NULL',
  accessories VARCHAR(128) NULL COMMENT '配饰，逗号分隔 slot:item，如 hat:beanie,eye:round',
  last_grow_at DATETIME    NULL COMMENT '最近一次成长时间',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_pet_student (student_id),
  CONSTRAINT fk_pet_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='专注萌宠状态';

-- ---------- 21. ai_call_log AI 调用日志 ----------
CREATE TABLE ai_call_log (
  id                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id           BIGINT UNSIGNED NOT NULL,
  scene             VARCHAR(32)  NOT NULL COMMENT 'student_qa / teacher_qa / ai_feedback',
  provider          VARCHAR(32)  NOT NULL DEFAULT 'deepseek',
  model             VARCHAR(32)  NULL,
  prompt_tokens     INT          NULL,
  completion_tokens INT          NULL,
  latency_ms        INT          NOT NULL DEFAULT 0,
  status            ENUM('ok','degraded','error') NOT NULL,
  error_code        VARCHAR(64)  NULL COMMENT '如 TIMEOUT / HTTP_402 / NO_KEY',
  created_at        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_ai_log_user (user_id, created_at),
  KEY idx_ai_log_status (status, created_at),
  CONSTRAINT fk_ai_log_user FOREIGN KEY (user_id) REFERENCES user (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AI 调用日志，支撑降级观测';

-- ============================================================
-- D1 下午增量：登出黑名单（jti 记录，过期由 revoke 时清理）
-- 旧库直接重跑 setup_db.py 即可补建该表（已存在会被跳过）
-- ============================================================
CREATE TABLE token_blacklist (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  jti         CHAR(32)    NOT NULL COMMENT 'JWT 的 jti',
  user_id     BIGINT UNSIGNED NOT NULL,
  expires_at  DATETIME    NOT NULL COMMENT '与 token exp 一致，过期即可清理',
  created_at  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_token_jti (jti),
  KEY idx_token_expires (expires_at),
  CONSTRAINT fk_token_user FOREIGN KEY (user_id) REFERENCES user (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='登出后的 JWT 黑名单';

-- ============================================================
-- 批次1-4 增量：课前预习 + 阅读记录
-- 旧库直接重跑 setup_db.py 即可补建（已存在会被跳过）
-- ============================================================
CREATE TABLE prestudy (
  id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id    BIGINT UNSIGNED NOT NULL,
  created_by   BIGINT UNSIGNED NOT NULL COMMENT '发布教师的 user.id',
  title        VARCHAR(128) NOT NULL,
  content      TEXT         NOT NULL COMMENT '预习要点/任务说明',
  resource_url VARCHAR(255) NULL     COMMENT '参考资料或视频地址',
  deadline     DATETIME     NULL     COMMENT '建议完成时间',
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_prestudy_course (course_id),
  CONSTRAINT fk_prestudy_course FOREIGN KEY (course_id) REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_prestudy_user FOREIGN KEY (created_by) REFERENCES user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课前预习任务';

CREATE TABLE prestudy_read (
  id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  prestudy_id  BIGINT UNSIGNED NOT NULL,
  student_id   BIGINT UNSIGNED NOT NULL,
  read_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_prestudy_read (prestudy_id, student_id),
  CONSTRAINT fk_pread_prestudy FOREIGN KEY (prestudy_id) REFERENCES prestudy (id) ON DELETE CASCADE,
  CONSTRAINT fk_pread_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='预习已读记录（教师端看完成率）';

-- ============================================================
-- 批次2-1 增量：班级空间（签到 / 点名 / 提问 / 讨论）
-- 空间以课程为单位，成员 = 该课在选学生
-- ============================================================
CREATE TABLE class_checkin (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id  BIGINT UNSIGNED NOT NULL,
  title      VARCHAR(64)  NOT NULL DEFAULT '课堂签到',
  code       VARCHAR(8)   NOT NULL COMMENT '4 位签到码',
  created_by BIGINT UNSIGNED NOT NULL,
  opened_at  DATETIME     NOT NULL,
  closes_at  DATETIME     NOT NULL,
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_checkin_course (course_id),
  CONSTRAINT fk_checkin_course FOREIGN KEY (course_id) REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_checkin_user FOREIGN KEY (created_by) REFERENCES user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课堂签到（限时有效）';

CREATE TABLE class_checkin_record (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  checkin_id BIGINT UNSIGNED NOT NULL,
  student_id BIGINT UNSIGNED NOT NULL,
  checked_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_checkin_student (checkin_id, student_id),
  CONSTRAINT fk_chkrec_checkin FOREIGN KEY (checkin_id) REFERENCES class_checkin (id) ON DELETE CASCADE,
  CONSTRAINT fk_chkrec_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='签到记录';

CREATE TABLE class_rollcall (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id  BIGINT UNSIGNED NOT NULL,
  student_id BIGINT UNSIGNED NOT NULL,
  result     VARCHAR(16)  NOT NULL COMMENT 'present / absent / late',
  created_by BIGINT UNSIGNED NOT NULL,
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_rollcall_course (course_id),
  CONSTRAINT fk_rollcall_course FOREIGN KEY (course_id) REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_rollcall_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE,
  CONSTRAINT fk_rollcall_user FOREIGN KEY (created_by) REFERENCES user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='点名记录';

CREATE TABLE class_question (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id   BIGINT UNSIGNED NOT NULL,
  student_id  BIGINT UNSIGNED NOT NULL,
  content     TEXT         NOT NULL,
  status      VARCHAR(16)  NOT NULL DEFAULT 'open' COMMENT 'open / answered',
  answer      TEXT         NULL,
  answered_by BIGINT UNSIGNED NULL,
  answered_at DATETIME     NULL,
  is_hidden   TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '管理员审核：1=隐藏',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_question_course (course_id),
  CONSTRAINT fk_question_course FOREIGN KEY (course_id) REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_question_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE,
  CONSTRAINT fk_question_user FOREIGN KEY (answered_by) REFERENCES user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课堂提问与教师回答';

CREATE TABLE class_discussion (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id  BIGINT UNSIGNED NOT NULL,
  user_id    BIGINT UNSIGNED NOT NULL,
  content    TEXT         NOT NULL,
  is_hidden   TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '管理员审核：1=隐藏',
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_disc_course (course_id),
  CONSTRAINT fk_disc_course FOREIGN KEY (course_id) REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_disc_user FOREIGN KEY (user_id) REFERENCES user (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='班级讨论留言';

-- ============================================================
-- 批次2-2 增量：在线画图作品（学生画，教师评）
-- ============================================================
CREATE TABLE draw_work (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id   BIGINT UNSIGNED NOT NULL,
  student_id  BIGINT UNSIGNED NOT NULL,
  title       VARCHAR(64)  NOT NULL,
  strokes     MEDIUMTEXT   NOT NULL COMMENT '笔画 JSON：[{c,w,p:[[x,y],...]}]',
  review      TEXT         NULL     COMMENT '教师评语',
  reviewed_by BIGINT UNSIGNED NULL,
  reviewed_at DATETIME     NULL,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_draw_course (course_id),
  CONSTRAINT fk_draw_course FOREIGN KEY (course_id) REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_draw_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE,
  CONSTRAINT fk_draw_user FOREIGN KEY (reviewed_by) REFERENCES user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='在线画图作品与教师评语';

-- ============================================================
-- 批次2-3 增量：课程视频（教师登记，学生按已选课观看）
-- 文件存 backend/uploads，表里只存相对地址与元信息
-- ============================================================
CREATE TABLE course_video (
  id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id    BIGINT UNSIGNED NOT NULL,
  created_by   BIGINT UNSIGNED NOT NULL,
  title        VARCHAR(128) NOT NULL,
  url          VARCHAR(255) NOT NULL COMMENT '形如 /uploads/xxx.mp4',
  size_bytes   BIGINT       NOT NULL DEFAULT 0,
  content_type VARCHAR(64)  NOT NULL DEFAULT 'video/mp4',
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_video_course (course_id),
  CONSTRAINT fk_video_course FOREIGN KEY (course_id) REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_video_user FOREIGN KEY (created_by) REFERENCES user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程视频（观看入口给学生端）';

-- ============================================================
-- 批次3-1 增量：AI 情绪树洞
-- 学生按 树干/树枝/叶尖 埋心事；AI 先回应；管理员审核通过后本课教师可见并可介入
-- ============================================================
CREATE TABLE mood_whisper (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id     BIGINT UNSIGNED NOT NULL,
  student_id    BIGINT UNSIGNED NOT NULL,
  branch        VARCHAR(16)  NOT NULL DEFAULT 'leaf' COMMENT 'trunk / branch / leaf',
  slot          SMALLINT     NOT NULL DEFAULT 0 COMMENT '树上位置 0-7',
  mood          VARCHAR(16)  NOT NULL DEFAULT 'calm' COMMENT 'calm/joy/anxious/sad/angry',
  content       TEXT         NOT NULL,
  status        VARCHAR(16)  NOT NULL DEFAULT 'pending' COMMENT 'pending / approved / rejected',
  reject_reason VARCHAR(128) NULL,
  ai_reply      TEXT         NULL COMMENT 'AI 首轮回应',
  teacher_reply TEXT         NULL COMMENT '教师介入回复',
  teacher_id    BIGINT UNSIGNED NULL,
reviewed_by   BIGINT UNSIGNED NULL,
  reviewed_at   DATETIME     NULL,
  is_resolved   TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '已放下：树上消失、天上成星',
  star_color    VARCHAR(16)  NULL COMMENT '星星颜色 #RRGGBB',
  star_pos      VARCHAR(32)  NULL COMMENT '星星位置 az:alt（0-100 百分比）',
  resolved_at   DATETIME     NULL COMMENT '放下时间',
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_whisper_course (course_id, status),
  KEY idx_whisper_student (student_id),
  CONSTRAINT fk_whisper_course FOREIGN KEY (course_id) REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_whisper_student FOREIGN KEY (student_id) REFERENCES student (id) ON DELETE CASCADE,
  CONSTRAINT fk_whisper_teacher FOREIGN KEY (teacher_id) REFERENCES user (id),
  CONSTRAINT fk_whisper_reviewer FOREIGN KEY (reviewed_by) REFERENCES user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AI 情绪树洞（含审核与教师介入）';

-- ---------- 批次3-3 班级分组与作业分发 ----------
CREATE TABLE IF NOT EXISTS course_class (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id   BIGINT UNSIGNED NOT NULL,
  name        VARCHAR(32) NOT NULL COMMENT '分组名，如 1 班 / 实验班',
  note        VARCHAR(200) NULL,
  created_by  BIGINT UNSIGNED NOT NULL,
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_course_class_name (course_id, name),
  CONSTRAINT fk_course_class_course FOREIGN KEY (course_id) REFERENCES course (id),
  CONSTRAINT fk_course_class_user FOREIGN KEY (created_by) REFERENCES user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程班级分组';

CREATE TABLE IF NOT EXISTS course_class_member (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  class_id    BIGINT UNSIGNED NOT NULL,
  student_id  BIGINT UNSIGNED NOT NULL,
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_class_student (class_id, student_id),
  CONSTRAINT fk_ccm_class FOREIGN KEY (class_id) REFERENCES course_class (id) ON DELETE CASCADE,
  CONSTRAINT fk_ccm_student FOREIGN KEY (student_id) REFERENCES student (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='班级分组成员';

CREATE TABLE IF NOT EXISTS assignment_target (
  id             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  assignment_id  BIGINT UNSIGNED NOT NULL,
  class_id       BIGINT UNSIGNED NOT NULL,
  created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_assignment_class (assignment_id, class_id),
  CONSTRAINT fk_at_assignment FOREIGN KEY (assignment_id) REFERENCES assignment (id) ON DELETE CASCADE,
  CONSTRAINT fk_at_class FOREIGN KEY (class_id) REFERENCES course_class (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='作业分发目标班级（无记录=全课可见）';
CREATE TABLE identity_request (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  username      VARCHAR(32) NOT NULL COMMENT '申请账号（演示数据）',
  real_name     VARCHAR(32) NOT NULL,
  role          VARCHAR(16) NOT NULL COMMENT 'student / teacher',
  reason        VARCHAR(200) NULL,
  status        VARCHAR(16) NOT NULL DEFAULT 'pending' COMMENT 'pending / approved / rejected',
  reject_reason VARCHAR(200) NULL,
  reviewed_by   BIGINT UNSIGNED NULL,
  reviewed_at   DATETIME NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='身份认定申请';

-- ============================================================
-- 增量：课程资料（教师登记网盘外链，学生按已选课查看）
-- ============================================================
CREATE TABLE course_resource (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id   BIGINT UNSIGNED NOT NULL,
  created_by  BIGINT UNSIGNED NOT NULL,
  title       VARCHAR(128) NOT NULL,
  kind        VARCHAR(16)  NOT NULL DEFAULT 'link' COMMENT 'ppt/pdf/doc/video/link/other',
  url         VARCHAR(512) NOT NULL COMMENT '网盘或外链地址，http(s)',
  description VARCHAR(255) NULL,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_resource_course (course_id),
  CONSTRAINT fk_resource_course FOREIGN KEY (course_id) REFERENCES course (id) ON DELETE CASCADE,
  CONSTRAINT fk_resource_user FOREIGN KEY (created_by) REFERENCES user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程资料（外链，不搬文件）';
