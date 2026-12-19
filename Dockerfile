# 单镜像同时提供前端页面与后端接口（云部署用：一个免费实例 + 一个永久域名）
# 本地答辩不受影响：MySQL 版仍用 .dumate/run/start-backend.bat + start-frontend.bat

# ---------- 阶段1：构建前端静态产物 ----------
FROM node:20-alpine AS web
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi
COPY frontend/ ./
RUN npm run build

# ---------- 阶段2：Python 运行时（SQLite，免数据库账号） ----------
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_ENV=prod \
    DB_URL=sqlite:///./data/app.db

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install -r backend/requirements.txt

COPY backend/ ./backend/
COPY scripts/ ./scripts/
COPY --from=web /app/frontend/dist ./frontend/dist

# 首次启动自动建表 + 灌虚构种子（幂等：已有数据会跳过）
# seed_cs302 直连数据库补齐演示课程 CS302：免费实例重启回种子后自动恢复选课与资料，无需人工重跑
CMD ["sh", "-c", "python scripts/init_sqlite.py && python scripts/seed_cs302.py && cd backend && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]