# 手动分批上传到 GitHub（不用安装任何软件）

> 适用：工程已在桌面 `C:\Users\sun06\Desktop\ai-edu-jw`，共 **188 个文件**，已剔除 `node_modules`、`.venv`、`dist`、数据库等。
> 为什么要分批：GitHub 网页一次最多上传 **100 个文件**，所以要拆 4 批，每批拖一次。

---

## 一、开始前 30 秒准备

1. **打开隐藏文件**（否则 `.gitignore`、`.dockerignore`、`.env.example` 三个点文件看不到、传不上去）：
   Windows 11：打开"此电脑" → 顶部 **查看** → **显示** → 勾选 **隐藏的项目**
   Windows 10：**查看** 选项卡 → 勾选 **隐藏的项目**
2. 打开桌面上的 `ai-edu-jw` 文件夹，确认里面能看到：
   `backend`、`frontend`、`scripts`、`docs` 四个文件夹 + 6 个文件（见下方批次 1）
3. 确认没有 `node_modules`、`.venv`、`dist` 这几个大目录（桌面这份已经删掉了，看到就说明拿错目录了）

---

## 二、第 1 步：在 GitHub 建空仓库

1. 浏览器打开 https://github.com ，登录
2. 右上角 **+** → **New repository**
3. 填写：
   - Repository name：`ai-edu-jw`
   - 选 **Public**
   - 下面三个勾选（Add a README / .gitignore / license）**全部不勾**（不然会和本地文件冲突）
4. 点 **Create repository**
5. 建好后页面会显示 "Quick setup"，找 **uploading an existing file** 链接点进去

---

## 三、第 2 步：分 4 批上传

每一批的流程都一样：**Add file → Upload files → 拖入本批内容 → 填一行说明 → Commit changes**。
拖的时候在页面中间那个虚线大框里拖。

| 批次 | 拖什么（从 `ai-edu-jw` 文件夹里选） | 文件数 | Commit 说明（随便写，建议如下） |
|---|---|---|---|
| 1 | 根目录 6 个文件：`.dockerignore`、`.env.example`、`.gitignore`、`Dockerfile`、`README.md`、`render.yaml` | 6 | `批次1: 部署配置与说明` |
| 2 | 两个文件夹：`scripts`、`docs` | 38 | `批次2: 脚本与文档` |
| 3 | 一个文件夹：`backend` | 79 | `批次3: 后端 FastAPI` |
| 4 | 一个文件夹：`frontend` | 65 | `批次4: 前端 Vue3` |

**合计 188 个文件**，四批传完就齐了。

### 每一批的具体操作（以批次 1 为例）

1. 在仓库页点 **Add file** → **Upload files**
2. 在虚线框里，从桌面 `ai-edu-jw` 里**只选中这 6 个文件**，拖进去
   - 小技巧：按住 `Ctrl` 一个个点选，再一起拖
3. 等待页面下方列出 6 个文件（"6 files"）
4. 页面底部 **Commit changes** 上面有个输入框，填 `批次1: 部署配置与说明`
5. 点绿色按钮 **Commit changes**
6. 回到仓库首页，确认能看到这 6 个文件

### 批次 2 / 3 / 4

重复上面 6 步，只改"拖什么"和说明文字：

- 批次 2：拖 `scripts` 文件夹和 `docs` 文件夹（整文件夹拖，会自动带上里面的 36 + 2 个文件）
- 批次 3：拖 `backend` 文件夹（79 个文件，拖进去后显示 "79 files"）
- 批次 4：拖 `frontend` 文件夹（65 个文件）

> 每批拖完，页面会显示 "N files"，对照上表的数字确认没漏。数字不对就取消重拖，别硬提交。

---

## 四、传完后的自检（1 分钟）

打开仓库首页 `https://github.com/你的用户名/ai-edu-jw`，应该看到：

- [ ] 根目录 6 个文件：`Dockerfile`、`render.yaml`、`.dockerignore`、`.gitignore`、`.env.example`、`README.md`
- [ ] 4 个文件夹：`backend`、`frontend`、`scripts`、`docs`
- [ ] 仓库页面右侧没有 `node_modules` 目录
- [ ] 点进 `backend` → 能看到 `app`、`requirements.txt`；点进 `frontend` → 能看到 `src`、`package.json`、`vite.config.ts`

**`Dockerfile` 和 `render.yaml` 必须在根目录**，Render 就靠这两个文件自动识别并发部署。

---

## 五、传完就能部署了

回到 https://render.com（用 GitHub 登录）→ **New +** → **Web Service** → 选 `ai-edu-jw` → Runtime 自动识别 **Docker** → Instance Type **Free** → Region **Singapore** → **Create Web Service**。

构建 5–10 分钟后给你 `https://ai-edu-jw.onrender.com`，这个地址永久有效、任何人可访问。

---

## 六、常见问题

| 现象 | 原因 | 解决 |
|---|---|---|
| 找不到 `.gitignore` 等文件 | Windows 默认隐藏点文件 | 查看 → 显示 → 勾"隐藏的项目" |
| 提示 "Yowza, that's a lot of files" 或卡住 | 一次拖超过 100 个 | 少拖一点，严格按上面 4 批 |
| 显示的文件数和表格对不上 | 拖的时候多选/漏选 | 取消（页面左上返回）后重拖 |
| 不小心传了 `node_modules` | 拖了整个上级目录 | 仓库里点进 `node_modules` → 右上 **...** → **Delete directory** → 提交 |
| 传完 Render 识别不到 Docker | `Dockerfile` 不在根目录（可能在子目录） | 把 Dockerfile/render.yaml 移到仓库根目录（网页可 **Add file → Create new file** 重新上传） |
| 上传进度条很慢 | 文件多 + 网络 | 正常，backend/frontend 两批各要 1–2 分钟 |

---

## 七、想省事的话（可选）

如果你电脑能连 GitHub（浏览器能打开说明可以），装 **GitHub Desktop** 后只需 3 步就能把整个 188 个文件一次推上去：Add local repository → 选桌面 `ai-edu-jw` → Publish repository。比手动拖 4 次快，但要下载安装一次。

两种方式结果完全一样，选你不别扭的那种。