# 数据模型、权限与接口约定

主站采用晴空蓝、胶囊导航与白色卡片，后台采用浅色左菜单布局。前端通过真实 REST API 读写 MySQL 数据。本文维护开发所需的数据关系、对象权限、接口契约和运行约定。

## 数据关系

```mermaid
erDiagram
  User ||--o{ TripPlan : owns
  User }o--o{ TripPlan : collaborates
  TripPlan ||--o{ TripItem : contains
  ScenicSpot o|--o{ TripItem : references
  User ||--o{ TravelNote : writes
  ScenicSpot o|--o{ TravelNote : relates
  TripPlan o|--o{ TravelNote : relates
  User ||--o{ Comment : writes
  TravelNote o|--o{ Comment : receives
  ScenicSpot o|--o{ Comment : receives
  TripPlan o|--o{ Comment : receives
  Comment o|--o{ Comment : replies
  User ||--o{ Notification : receives
```

## 权限矩阵

| 操作 | 游客 | 普通用户 | 创建者/成员/作者 | 管理员 |
| --- | --- | --- | --- | --- |
| 景区、公开游记读取 | 可 | 可 | 可 | 可 |
| 景区写入/导入 | 禁止 | 禁止 | 禁止 | 可 |
| 创建路书/游记 | 禁止 | 可 | 可 | 可 |
| 读取私密路书 | 禁止 | 禁止 | 创建者、协作者可 | 无额外读取特权 |
| 路书编辑/行程/邀请/讨论 | 禁止 | 禁止 | 创建者、协作者可 | 仅管理员角色不能自动获得编辑权限 |
| 路书删除 | 禁止 | 禁止 | 创建者可 | 可 |
| 路书导出 | 禁止 | 公开路书可 | 可读即允许 | 遵守读取权限 |
| 私密游记读取 | 禁止 | 禁止 | 作者可 | 无额外读取特权 |
| 游记更新/删除 | 禁止 | 禁止 | 作者可 | 可执行内容管理 |
| 评论删除 | 禁止 | 本人评论 | 所属游记作者/路书创建者也可 | 可 |
| 通知读取和已读 | 禁止 | 仅自己的 | 仅自己的 | 仅自己的 |

## 已确认的取舍

- 模型字段沿用开发规格。未增加“完成状态”，统计替换为参与数量和预算。
- 景区删除采用 SET_NULL，保留路书的 custom_title；创建时自动快照景区名称。
- 预算是团队总金额，Decimal 两位小数，人均采用 ROUND_HALF_UP。含人均或多金额的本地解析项填 0 并提示确认，不猜测人数。
- 私密资源不可通过评论、通知 ID、导出等关联接口绕过权限。管理员可以管理删除私密游记，但管理列表不展示正文。
- 邀请是立即加入成员白名单，并非邀请审批工作流。
- 讨论仅是约五秒轮询；不宣称实时推送或在线协同冲突合并。编辑是最后写入生效，关键天数/行程操作使用数据库事务和行锁。
- 页面保护的 /admin 属于 Vue 管理页面，不启用 Django 自带后台。
- 业务删除返回 200 和 deleted=true；普通业务 JSON 统一封装，下载和 OpenAPI 文档除外。
- access 有效期 15 分钟、refresh 一天。退出拉黑 refresh，现存 access 可能存活到过期；修改/重置密码通过密码哈希检查使旧 access 失效。前端失效即清除状态并跳登录，不自动刷新。
- 默认数据是 16 个真实地点名称搭配手工演示字段；评分、价格、描述、等级不应当作经核验的旅游资料。未伪装成 500 条真实官方数据。

## API 契约

路书天数表示当前已安排的天数，而非必须在创建时确定的旅行长度。创建请求可不传 days，默认从第 1 天开始。`POST /api/trips/{id}/days/` 增加一天，`DELETE /api/trips/{id}/days/` 仅移除末尾空白日，至少保留一天。创建者与协作者可操作；事务内通过行锁递增，最多 30 天。减少天数不能隐式删除已有明细。

前缀 `/api/`；详细 schema 可见 `/api/schema/`。普通成功为 `{"code":200或201,"message":"success","data":...}`，失败为对应 HTTP 状态码和 `data:null`。分页 data 包含 count/results，page_size 默认 12、最大 100。

| 路径 | 方法 | 用途 |
| --- | --- | --- |
| auth/register/、auth/login/ | POST | 注册、登录 |
| auth/recover/ | POST | username 获取问题；加 security_answer/new_password 重置 |
| auth/logout/、auth/refresh/ | POST | refresh 注销或刷新 |
| me/、me/password/ | GET/PATCH、POST | 个人资料与改密 |
| spots/、spots/{id}/ | GET/POST、GET/PUT/PATCH/DELETE | 景区 CRUD |
| spots/{id}/favorite/、spots/import/ | POST | 收藏开关、CSV 导入 |
| trips/、trips/{id}/ | GET/POST、GET/PUT/PATCH/DELETE | 路书 CRUD |
| trips/{id}/invite/、items/ | POST | username 邀请、增加明细 |
| items/{id}/ | PATCH/DELETE | 更新/删除明细，sort_order 调序 |
| trips/parse/、trips/create-parsed/ | POST | text 预览；title/days/is_public/items 事务创建 |
| trips/{id}/export/ | GET | Excel 文件流 |
| notes/、notes/{id}/ | GET/POST、GET/PUT/PATCH/DELETE | 游记 CRUD |
| notes/{id}/like/、favorite/ | POST | 点赞/收藏开关 |
| comments/、comments/{id}/ | GET/POST、DELETE | 单目标评论/二级回复/删除 |
| notifications/ | GET | 个人消息分页 |
| notifications/unread-count/、{id}/read/、read-all/ | GET、POST、POST | 未读计数与已读 |
| upload/image/ | POST multipart | file 上传；返回 url/path |
| stats/ | GET | 景区分布和当前用户统计 |
| admin/users/、admin/users/{id}/ | GET、GET/PATCH | 管理用户 |
| admin/content/ | GET/DELETE | 内容清理；DELETE 请求体 type/id |

### 常用筛选

景区：search、province、level、tags、price_min、price_max、ordering、favorites=1。
路书：默认我参与的；scope=public 为公开；支持 search。
游记：search、mine=1、favorites=1。
评论：note/spot/trip 三选一。parent 必须是相同目标的主评论。

### 外部 AI 配置

AI_BASE_URL 是由管理员配置的 OpenAI 兼容服务的 v1 根路径，配合 AI_API_KEY/AI_MODEL 使用；请求仅从后端发出。8 秒超时，结构、金额、天数、景区 ID 等验证失败即本地降级。结果只用于预览，确认时仍执行 DRF 校验和原子事务。
