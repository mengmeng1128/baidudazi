# 云部署手册：拿到一个「永久、任何人可访问」的地址

> 用途：比赛演示 / 发给老师同学。目标是像秒哒那样——一个固定域名，谁都能打开，不用连同一 WiFi。
> 本文档对应的工程已支持**单服务部署**：一个 FastAPI 进程同时提供页面与接口，数据库用 SQLite（免账号）。
> 本地答辩版不受影响：继续用 MySQL + 双击 bat 启动。

---

## 一、为什么之前做不到，现在可以

| | 之前（本机跑） | 现在（云部署） |
|---|---|---|
| 地址 | pinggy 临时隧道：60 分钟到期、地址每次变、窗口不能关 | `https://你的应用名.onrender.com` 固定不变 |
| 谁能打开 | 关掉电脑/窗口就断 | 任何人、任何网络，手机电脑都行 |
| 数据 | MySQL（本机） | SQLite（云端，自动建表灌种子） |
| 成本 | 0 | 0（Render 免费层） |

差异根源：秒哒是**托管平台**，部署后自动给域名；我们这套是**自建代码**，必须找地方托管。下面就是托管步骤。

---

## 二、两件准备（各 2 分钟）

1. **GitHub 账号**（免费）：https://github.com/signup
2. **Render 账号**（免费，可用 GitHub 一键登录）：https://render.com

---

## 三、把代码传到 GitHub（网页操作，不需要命令行）

1. 登录 GitHub → 右上角 `+` → **New repository**
2. 名称填 `ai-edu-jw`，选 **Public**（Render 免费层读公开仓库最省事），不要勾 README → **Create repository**
3. 在新仓库页面点 **uploading an existing file**（或 `Add file → Upload files`）
4. 把工程目录 **`ai-edu-jw` 里面的内容**（不是外层文件夹）整体拖进去：包括 `Dockerfile`、`render.yaml`、`.dockerignore`、`backend/`、`frontend/`、`scripts/`
   - 不要上传 `node_modules`、`.venv`、`frontend/dist`、`backend/data`、`artifacts`、`.dumate`（`render.yaml` 与 `.dockerignore` 已排除，但网页上传是手动挑选，注意别带）
5. 底部 **Commit changes**

> 提示：如果嫌手动挑选麻烦，可以先删掉 `node_modules`、`.venv` 等目录再上传；工程里这些都能重新生成。

---

## 四、在 Render 部署（5 分钟）

1. 登录 Render → **New +** → **Web Service**
2. 选择 **Build and deploy from a Git repository** → 连 GitHub → 选中 `ai-edu-jw`
3. Render 会自动识别仓库根目录的 `Dockerfile` 和 `render.yaml`：
   - **Runtime**：Docker
   - **Region**：Singapore（离国内近）
   - **Instance Type**：Free
4. 如果走 Blueprint（推荐）：Render 会直接读 `render.yaml`，把 `APP_SECRET_KEY` 自动生成为随机值，你什么都不用填
5. 点 **Create Web Service** / **Apply**，等构建（首次约 5–10 分钟：装 Node 依赖 + 构建前端 + 装 Python 依赖）
6. 部署成功后页面顶部会出现地址：**`https://ai-edu-jw.onrender.com`**（名字可改，地址随之变）

---

## 五、交付给老师/评委

打开地址应先看到登录页，然后：

| 角色 | 账号 | 口令 |
|---|---|---|
| 教务管理员 | `admin` | `Demo@123` |
| 教师 | `T2001` / `T2002` | `Demo@123` |
| 学生 | `2024001` ~ `2024008` | `Demo@123` |

发给老师时附一句：

> AI 赋能高校教务管理系统（课程设计演示）
> 地址：https://ai-edu-jw.onrender.com
> 账号：admin / T2001 / 2024001，密码统一 Demo@123

---

## 六、必须知道的三个限制（提前准备就不会翻车）

1. **免费实例会休眠**：15 分钟没人访问会自动睡，下一次打开要等 **30–60 秒**唤醒（转圈是正常现象，不是坏了）。
   - 比赛策略：**轮到你前 5 分钟自己打开一次预热**，评委点开就是秒开。
2. **重启后数据回种子**：免费层没有持久磁盘，重新部署/实例重启会把 SQLite 重置为初始演示数据（12 账号、5 课程、作业/成绩/树洞/分组等）。
   - 对演示是好事（每次都是干净数据）；但期间上传的图片/视频、提交的作业会丢，演示时别依赖"提前一天上传的东西"。
3. **AI 助教走降级**：没配 `DEEPSEEK_API_KEY` 时用模板兜底（功能可用，回答是预设话术）。要接真实模型：Render → 环境变量 → 填 `DEEPSEEK_API_KEY` → 重启。

---

## 七、部署后自检（1 分钟）

- [ ] 打开首页能出登录页（不是 502/白屏）
- [ ] `admin` 登录 → 概览有数据、课程审核里有 1 条待审
- [ ] `T2001` 登录 → 课程详情、班级空间、学生画像能打开
- [ ] `2024001` 登录 → 首页三张卡有数据、成绩里能看到预警
- [ ] 手机浏览器打开同一地址，底部 Tab 正常

任一项不过，看 Render 的 **Logs**：常见是构建失败（`npm ci` 找不到 lock → 改用 `npm install`）或端口没绑 `$PORT`（本项目已处理）。

---

## 八、备选方案（不想上云时）

| 场景 | 方案 | 代价 |
|---|---|---|
| 评委/同学就在现场 | 局域网 `http://你的IP:5173`（双击两个 bat） | 需同一 WiFi |
| 远程临时看一眼 | `start-public-tunnel-pinggy.bat` | 60 分钟、地址会变 |
| 网络不稳时保底 | 提前录屏六幕演示 | 无交互，但不会翻车 |

---

## 九、不想用 Render？

同一套 `Dockerfile` 可直接部署到任何支持 Docker 的平台：Zeabur（国内访问相对快）、Railway、Fly.io、Koyeb、阿里云函数计算/ECS。步骤都是「连仓库 → 识别 Dockerfile → 给个域名」，只需注意：

- 免费实例普遍无持久磁盘 → 数据每次回种子（本项目已适配）
- 国内平台需备案域名（用平台自带的临时域名可免备案）

---

## 十、本地答辩版怎么启动（保持不变）

1. 管理员启动 MySQL：`net start MySQL80`
2. 双击 `.dumate/run/start-backend.bat`（8000）与 `start-frontend.bat`（5173）
3. 浏览器打开 `http://127.0.0.1:5173`

MySQL 与 SQLite 两套数据完全独立：云端改动不影响本地，本地答辩照旧。