# WayPlanner · 晴空文旅

基于 Django REST Framework、Vue3 和 MySQL 的旅游攻略解析与多人协同路书课程项目。原型文件留在上级目录；实现全部位于本文件夹。

## 本机已配置

- `.venv/`：独立 Python 虚拟环境，使用本机 Python 3.12 创建。
- `frontend/node_modules/`：前端本地依赖，版本锁定于 package-lock.json。
- `database/mysql-data/`：项目独立 MySQL 8 数据目录，端口 **3307**，仅监听 127.0.0.1。
- `.env`：项目随机密钥、数据库账号和演示密码。已加入 .gitignore，不要上传或截图展示。
- `backend/core/migrations/`：模型迁移。

## 在 VS Code 中启动：前后端各一个终端

用 VS Code 打开 `WayPlanner` 文件夹，或打开本目录的 `WayPlanner.code-workspace`。在“终端 → 新建终端”中创建两个 PowerShell 终端。

**终端 1：后端**（从 WayPlanner 目录执行）

```powershell
cd backend
..\.venv\Scripts\python.exe run.py
```

`run.py` 使用项目虚拟环境启动 Django。它先检查 `.env` 中的 MySQL：已经运行则直接复用；本机 3307 的项目实例未运行则在后台启动。数据库日志写入 `database/mysql.log`，不需要第三个终端。看到 `Starting development server at http://127.0.0.1:8000/` 即后端就绪。

**终端 2：前端**（新终端从 WayPlanner 目录执行）

```powershell
cd frontend
npm run dev
```

看到 Vite 的 `Local: http://127.0.0.1:5173/` 后，在浏览器打开该地址。修改 Vue 和 Python 文件后均支持开发自动重载。终端直接指定虚拟环境解释器，不要求手动激活，也不需要修改 PowerShell 的执行策略。

停止时，在两个终端分别按 **Ctrl+C**。后端会正常关闭由本次入口启动的项目数据库；如果数据库在启动后端前已经运行，入口只复用，不会关闭它。

### 可选：VS Code 任务与断点

- 推荐扩展：Python、Python Debugger、Vue - Official。解释器选择 `.venv/Scripts/python.exe`。
- Ctrl+Shift+B 的“启动全部”也只使用后端、前端两个任务终端；后端入口自动管理数据库。
- 需要后端断点时，先停止普通运行的后端，再在“运行和调试”中选择“WayPlanner：Django 断点调试（自动启动数据库与前端）”，按 F5。调试模式关闭 Python 自动重载，修改代码后重新启动调试；Shift+F5 停止后端，前端任务另行终止。
- 前端断点：运行前后端后选择“WayPlanner：前端浏览器调试（先启动全部）”。
- 保留独立“数据库”任务和 `scripts/start-database.ps1`，仅供需要单独维护数据库时使用。
- 命令面板“任务: 运行任务”还提供数据库迁移和后端测试；执行前确认数据库已启动。

浏览器访问 `http://127.0.0.1:5173`。后端为 `http://127.0.0.1:8000/api/`，OpenAPI 为 `/api/schema/`，Swagger 页面为 `/api/docs/`。前端代理 /api 和 /media。Swagger UI 默认可能使用 CDN，不属于离线演示核心页面；离线可直接阅读 docs/implementation.md 和导出的 schema。

首次初始化（数据库已启动）：

```powershell
.\.venv\Scripts\python.exe .\backend\manage.py migrate
.\.venv\Scripts\python.exe .\backend\manage.py loaddata verified_spots
.\.venv\Scripts\python.exe .\backend\manage.py seed_demo
```

`verified_spots` fixture包含当前核验通过的 29 个景点、坐标和封面图片地址；图片地址已存入 fixture，不需要其他人拿到你的高德 Web 服务 Key。地图底图另需在自己的 `.env` 配置 `VITE_AMAP_JS_API_KEY` 和 `VITE_AMAP_SECURITY_CODE`，然后重启前端。新建/导入的景点默认不会公开显示，需先确认图片正确并设置 `image_verified=True`。

seed_demo 可重复执行，不重复创建演示业务记录，不重设已有账号密码。演示账号：`admin`（管理员）、`xiaoqing`、`chenyu`（普通用户）；初始密码在本机 `.env` 的 `DEMO_PASSWORD` 中，密保答案为“杭州”。请自行在编辑器查看该字段，不要将整个 .env 发给他人。修改账号密码后该字段不会同步更新。

## 虚拟环境

运行脚本已直接引用虚拟环境解释器。如需手动激活，仅在当前终端执行：

```powershell
.\.venv\Scripts\Activate.ps1
python --version
```

若当前系统阻止激活脚本，可以一直直接使用 `.\.venv\Scripts\python.exe`；这与激活后执行 Python 使用的是同一环境。VS Code 配置也已指向该解释器。

## 在另一台机器配置

安装 Python 3.12、Node.js 22.12+ 或 24、MySQL 8，并将 mysql/mysqld 放入 PATH。虚拟环境和 node_modules 不应直接复制到另一台机器。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple -r .\backend\requirements-lock.txt
cd frontend
npm ci
cd ..
```

选择以下数据库方式之一：

1. 项目独立实例：先运行 start-database.ps1，在新实例尚未设置密码且还没有 .env 时执行 `.\.venv\Scripts\python.exe .\scripts\configure_local.py`。该脚本只配置 127.0.0.1:3307，立即设置随机 root 密码和项目账号。
2. 自有 MySQL：自行创建 utf8mb4 数据库和项目用户，复制 `.env.example` 为 `.env` 并填入配置。测试还需允许创建/删除 `test_wayplanner` 数据库。不要对已有数据库运行 configure_local.py。

然后执行 migrate、seed_demo 并按上述双终端方式启动后端和前端。外部 AI 配置留空即可使用本地解析。

## 验证与构建

数据库必须启动。测试运行于独立的 `test_wayplanner` 库，由 Django 自动创建和清理。

```powershell
.\.venv\Scripts\python.exe .\backend\manage.py check
.\.venv\Scripts\python.exe .\backend\manage.py test core --noinput
cd frontend
npm run build
cd ..
```

建表 SQL：`database/schema.sql`，由真实迁移后的 MySQL 导出，包含 Django 迁移记录但不含业务种子数据。应先选择一个空的 utf8mb4 数据库再导入。推荐正常开发使用 migrate，SQL 用于课程审查或空库恢复，不要与已有表重复导入。

原始数据导入示例：

```powershell
.\.venv\Scripts\python.exe .\backend\manage.py import_spots .\database\demo_spots.csv
```

## 项目结构

```text
WayPlanner/
  .venv/                  Python 独立环境（忽略）
  .env                    本机凭证（忽略）
  backend/config/         Django 配置、路由
  backend/core/           模型、序列化、API、解析器、测试、管理命令
  frontend/src/           Vue 页面、组件、状态、路由和请求封装
  frontend/public/        本地默认山水插画
  database/               建表 SQL 与演示 CSV
  scripts/                启动、配置和数据库导出验证工具
  docs/                   数据模型、接口约定、OpenAPI 和数据来源说明
```

实现约定和 API 见 docs/implementation.md；数据来源说明见 docs/data-sources.md；静态 OpenAPI 文档见 docs/openapi.yaml。项目目录只保留开发、运行及测试相关文件。

## 浏览器端到端测试

启动前后端和数据库，确保本机安装了 Microsoft Edge：

```powershell
cd frontend
npx --no-install playwright test
cd ..
```

测试覆盖搜索、两个真实账号的路书协作、预算、Excel 下载、攻略解析创建、Markdown 保存、移动端与管理页；测试截图输出到被 Git 忽略的 tmp/screenshots。测试创建的业务数据会在正常结束时清理。

需要重置三个演示账号为新的随机密码时，执行 `.\.venv\Scripts\python.exe .\scripts\reset_demo_password.py`。它只操作 admin/xiaoqing/chenyu 并更新 .env 的 DEMO_PASSWORD，不打印密码。

## 常见问题

新建路书只需填写标题，不必先确定旅行天数。系统先保留第 1 天作为规划起点；进入详情页后，创建者和协作者可以点击“添加新的一天”，也可移除末尾空白日。天数代表当前安排，可随计划扩展，单份路书目前最多 30 天。已有行程的日期不会被自动删除，缩减天数前需先移动或删除超出范围的事项。

景区卡片提供“景区详情 · 小红书网页版”入口；站内景区详情页提供关键词输入与主题切换。默认搜索词为“城市＋景区名称＋旅游攻略”，可切换景点介绍、门票预约、交通路线和避坑指南。链接在新标签页打开小红书，使用目标浏览器已有的小红书登录态，未登录时在小红书页面登录。本站不接收小红书账号或抓取登录内容。入口专项检查：在 frontend 目录运行 `npx --no-install playwright test --config playwright.xhs.config.js`。

- 数据库启动失败：使用项目脚本的相对数据目录，避免 MySQL Windows 处理中文绝对路径的问题；确认 3307 没有被其他实例使用。
- 浏览器显示网络错误：确认后端 8000 和数据库 3307 都已启动。
- 401：登录凭证过期后重新登录；前端不自动刷新。
- 权限 403：用路书成员或正确作者账号访问，管理员不自动拥有所有私密资源读取权。
- 攻略金额为 0：含人均、多个金额或无法识别时有意标为待确认，请换算成团队总支出。
- 图片或外链不可用：默认图片本地可用；外部搜索需要互联网，不是站内抓取服务。
- 配置的 pip 镜像无版本：显式使用官方 PyPI，或使用自己可达且可信的镜像。

这是本地课程开发配置。部署到公网前需关闭 DEBUG、使用正式应用服务器、HTTPS、独立凭证与备份，并配置静态/媒体服务。
