# AuditFlow：BTIS2033 小组项目开发计划（PLAN.md）

> **版本 v1.0（2026-12-10）**
> 这份文件是全组**唯一的标准**。代码、数据库、文档、demo 都以它为准。
> 只有 **A** 可以修改这份文件。改动要升版本号，记入第 20 节，并在群里通知。
> 这份文件放在 repo 根目录，所有人以 repo 里的最新版为准。

**成员对照**（A 请填好）：
- A = ________
- B = ________
- C = ________
- D = ________
- E = ________

---

## 0. 给 AI 助手的指令（AI 请先读完整份文件再动手）

你在帮这个小组里的**一位成员**写代码或文档。五个人用同一个 codebase 和同一个 database，你写的东西必须能和其他人的直接接上。请遵守以下规则：

1. **先问清楚**你的使用者是 A、B、C、D、E 中的哪一位，只改第 5 节里属于他的文件。
2. **不要改 `app/models.py`、`app/__init__.py`、`app/services/common.py`、`templates/base.html`、`seed.py`、`requirements.txt`**，除非你的使用者是 A。需要新字段、新表或新依赖时，请使用者在群里向 A 提出，不要自己加。
3. **表名、字段名、状态字符串、函数名、路由 endpoint 名**都要和这份文件**完全一致**，不要改名，不要换大小写，也不要自创同义词。
4. 需要别人模块的数据时，**调用第 8 节列出的 service 函数**，不要自己写 SQL 或查询重新算一遍。如果那个函数还没写好，先用一个返回假数据的临时版本（stub），并加上 `# TODO: 等 X 完成后删除` 的注释。
5. **Single-source 原则**：除了 A 的 client 模块，任何页面都**不准出现输入客户名称或联系方式的文字框**。客户一律用下拉框选 `client_id`，客户资料通过 relationship 读出来显示。
6. 取今天的日期一律用 `common.today()`，**不要用 `date.today()`**，否则测试和 demo 的日期会不一致。
7. 前端只用服务器渲染的 Jinja2 模板 + Bootstrap 5（CDN）。**不要**引入 React、Vue、npm 或其他框架，也不要新增 Python 依赖。
8. 所有权限检查都**必须在服务器端做**，只在页面上隐藏按钮不算数。
9. 只能使用合成的假数据。代码和截图里不能有真实的密码、API key、公司名称或域名。邮箱一律用 `@auditflow.example` 或 `@<公司>.example`。
10. 遇到这份文件没写到的地方，选**最简单**的做法，并在代码注释里写 `# ASSUMPTION: ...`，提醒使用者在群里确认。

---

## 1. 项目背景（摘要）

一家小型审计和税务公司需要一个内部的 single-source 系统，客户资料只输入一次，之后在 engagement、税务期限、人员规划和工时记录中重复使用。

- 交付：prototype，加上文档（建议约 10 页，不含截图和附录），加上 2 分钟 demo。
- Demo 用的合成客户：**Meranti Components Sdn. Bhd.**
- 截止时间：**18 Dec 2026 下午 4 点**（见第 19 节，有待讲师确认）。
- 评分：
  - (1) Charter、requirements 和 scope：4 分
  - (2) WBS 和 schedule：4 分
  - (3) 架构：3 分
  - (4) 风险、安全和备份：3 分
  - **(5) Prototype：6 分**
  - (6) 测试和 traceability：3 分
  - (7) Demo 和个人贡献：2 分

---

## 2. 成员与分工总览

| 角色 | Prototype | 文档 | 对应评分 |
|---|---|---|---|
| **A** 数据核心与整合 | 骨架、data model、切换身份、**Client & lead 模块**、seed data、每日合并代码、demo 时操作屏幕 | 数据模型说明、prototype 截图附录 | 5 |
| **B** Engagement 与项目管理 | **Engagement 模块** | Requirement 清单（**11 Dec 交**）、Charter（1 页）、Requirements & scope（2 页）、WBS + 三周 schedule | 1、2 |
| **C** 税务期限、架构、最终文档 | **Tax-deadline register** | Architecture diagram、技术方案和替代方案比较、**合并最终 PDF 并提交** | 3 |
| **D** 工时与风险 | **Staff planner** + **Timesheet** | Risk register（至少 8 条）、Security、backup 和 recovery 计划 | 4 |
| **E** Dashboard、测试、Demo | **Dashboard** | Traceability + test table（至少 10 条）、demo 脚本、收齐 contribution record | 6、7 |

**B 是 A 的后备**：B 要熟悉 repo 和合并流程，A 卡住时由 B 接手合并代码。

---

## 3. 不可违反的规则

- 全组只有**一个 GitHub repo、一个 codebase、一个 database**。
- 只用合成数据。**不碰**公司的 Mac mini、n8n、LiteLLM、DNS 和真实域名。
- Prototype 只在自己电脑上运行，绑定 `127.0.0.1`，不对外开放 database。
- 截图和报告里不能出现密码或 API key。
- 文档用英文写，代码注释可以用中文或英文。

---

## 4. 技术栈（以此为准）

| 项目 | 选择 |
|---|---|
| 语言 | Python 3.11 或以上 |
| Web 框架 | Flask 3（每个模块一个 Blueprint） |
| ORM | Flask-SQLAlchemy 3 |
| Database | SQLite，文件位于 `instance/auditflow.db`，**不提交到 git** |
| 模板 | Jinja2，全部 `{% extends "base.html" %}` |
| UI | Bootstrap 5（CDN） |
| Schema 变更 | 不用 migration。A 改 `models.py` 后，大家执行 `python seed.py` 重建数据库 |
| 测试（可选） | pytest |

`requirements.txt`：
```
Flask>=3.0,<4
Flask-SQLAlchemy>=3.1,<4
pytest>=8
```

如果 11 Dec 开会决定改用别的技术栈，由 A 更新这一节并升版本号。在那之前，一律以这里为准。

**运行方式**：
```
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac: source .venv/bin/activate
pip install -r requirements.txt
python seed.py                      # 删除并重建 instance/auditflow.db，写入 seed data
# Windows：repo 要放在短路径下（例如 C:\dev\auditflow），路径太长会导致 import 失败
flask --app run run --debug         # 打开 http://127.0.0.1:5000
```

---

## 5. 目录结构与文件归属

```
auditflow/
├── PLAN.md                         A
├── README.md                       A
├── requirements.txt                A
├── config.py                       A   （UPCOMING_DAYS、DEMO_TODAY 等设置）
├── run.py                          A   （from app import create_app; app = create_app()）
├── seed.py                         A   （其他人把需要的 seed 数据写给 A，由 A 加入）
├── .gitignore                      A   （instance/、*.db、.venv/、__pycache__/、.env）
├── app/
│   ├── __init__.py                 A   （create_app，注册所有 blueprint）
│   ├── models.py                   A   （只有 A 能改）
│   ├── constants.py                A   （第 7 节的所有状态值）
│   ├── services/
│   │   ├── common.py               A
│   │   ├── clients.py              A
│   │   ├── engagements.py          B
│   │   ├── tax.py                  C
│   │   ├── planner.py              D
│   │   ├── timesheets.py           D
│   │   └── dashboard.py            E
│   ├── auth/routes.py              A   blueprint "auth"
│   ├── clients/routes.py           A   blueprint "clients"
│   ├── engagements/routes.py       B   blueprint "engagements"
│   ├── tax/routes.py               C   blueprint "tax"
│   ├── planner/routes.py           D   blueprint "planner"
│   ├── timesheets/routes.py        D   blueprint "timesheets"
│   ├── dashboard/routes.py         E   blueprint "dashboard"
│   └── templates/
│       ├── base.html               A
│       ├── auth/  clients/         A
│       ├── engagements/            B
│       ├── tax/                    C
│       ├── planner/  timesheets/   D
│       └── dashboard/              E
└── tests/
    └── test_<模块>.py              各模块的负责人
```

A 在 **12 Dec** 交出骨架时，要先为每个 blueprint 建好一个能打开的 `index` 页面（内容可以只写 "Coming soon"），并在 `base.html` 的导航栏放好全部链接。这样每个人一开始就有自己的位置可以填。

---

## 6. 数据模型（只有 A 能改，其他人照着用）

约定：
- 主键一律是 `id INTEGER`。
- 日期用 `Date`，时间戳用 `DateTime`。
- 工时用 `Float`，以 0.5 小时为单位。
- 金额用 `Float`（RM），显示到小数点后 2 位。
- 所有外键都要加 `ondelete` 限制，prototype 不做硬删除。

### 6.1 `users`（员工，也是登录身份）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| name | str(100), not null | |
| email | str(120), unique | 一律用 `@auditflow.example` |
| role | str(20), not null | `partner` / `manager` / `staff` |
| weekly_capacity_hours | float, default 40 | 默认每周可用工时 |
| cost_rate | float, default 0 | 每小时成本（RM），用来计算 time costing |
| is_active | bool, default True | |

Prototype **不存密码**。用户在 `/switch-user` 选择身份后，`session["user_id"]` 记录当前用户。文档里要说明正式版会改用真正的认证。

### 6.2 `clients`（lead 和 client **共用同一张表**，这就是 single-source）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| stage | str(10), not null, default `lead` | `lead` / `client` |
| lead_status | str(20), not null, default `new` | `new` / `contacted` / `qualified` / `converted` / `lost` |
| client_code | str(10), unique, nullable | 转成 client 时才生成，格式 `C0001` |
| company_name | str(200), not null | |
| registration_no | str(30), nullable | SSM 编号（合成） |
| tax_file_no | str(30), nullable | 税号（合成） |
| industry | str(100), nullable | |
| contact_name | str(100) | |
| contact_email | str(120) | |
| contact_phone | str(30) | |
| address | text | |
| commencement_date | date, nullable | 开始营业日期，税务规则会用到 |
| fye_month | int, nullable | 财政年度结束的月份（1–12），税务规则会用到 |
| lead_source | str(50), nullable | 例如 `referral` / `website` / `walk-in` |
| notes | text | |
| created_by_id | FK users.id | |
| created_at / updated_at | datetime | |
| converted_at | datetime, nullable | |
| converted_by_id | FK users.id, nullable | |

Lead 转成 client 时**不复制资料**，只是把同一行的 `stage` 改成 `client`、`lead_status` 改成 `converted`，并生成 `client_code`。之后所有模块都只用 `client_id` 引用这一行。

### 6.3 `engagements`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| code | str(10), unique | 格式 `E0001` |
| client_id | FK clients.id, not null | 只能选 `stage='client'` 的记录 |
| type | str(10), not null | `audit` / `tax` |
| title | str(200) | 例如 "Statutory audit FY2026" |
| financial_year | int | 例如 2026 |
| manager_id | FK users.id, not null | 必须是 `manager` 或 `partner` |
| start_date | date, not null | |
| deadline | date, not null | 必须晚于或等于 start_date |
| budgeted_hours | float, not null, > 0 | |
| status | str(20), not null, default `planned` | `planned` / `in_progress` / `under_review` / `completed` |
| created_at | datetime | |

`overdue` 和 `over_budget` **不存进数据库**，一律由第 8 节的函数计算。

### 6.4 `engagement_staff`（谁被指派到哪个 engagement）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| engagement_id | FK, not null | |
| user_id | FK, not null | |
| assigned_at | datetime | |

需要 Unique(engagement_id, user_id)。Manager 已经记在 `engagements.manager_id`，**不再**放进这张表。

### 6.5 `availability`（某位员工某一周的可用工时，用来覆盖默认值，例如请假）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| user_id | FK, not null | |
| week_start | date, not null | 那一周的**星期一** |
| available_hours | float, not null | |
| note | str(200) | 例如 "Annual leave 2 days" |

需要 Unique(user_id, week_start)。没有记录时，使用 `users.weekly_capacity_hours`。

### 6.6 `allocations`（工时分配）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| user_id | FK, not null | |
| engagement_id | FK, not null | |
| week_start | date, not null | 星期一 |
| hours | float, not null, > 0 | |
| created_by_id | FK users.id | |

需要 Unique(user_id, engagement_id, week_start)。同一组再次保存时更新 hours，不新增一行。

### 6.7 `timesheets`（每人每周一张）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| user_id | FK, not null | 填写者 |
| week_start | date, not null | 星期一 |
| status | str(20), not null, default `draft` | `draft` / `submitted` / `approved` / `rejected` |
| submitted_at | datetime, nullable | |
| reviewed_by_id | FK users.id, nullable | 批准或退回的人 |
| reviewed_at | datetime, nullable | |
| review_comment | str(300), nullable | |

需要 Unique(user_id, week_start)。

### 6.8 `timesheet_entries`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| timesheet_id | FK, not null | |
| engagement_id | FK, not null | |
| work_date | date, not null | 必须落在该 timesheet 的那一周 |
| hours | float, not null | 必须大于 0 且不超过 24 |
| description | str(300) | |

### 6.9 `tax_rules`（可配置的税务规则，全部标为未核实）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| code | str(30), unique | 例如 `CP204_ANNUAL` |
| name | str(150) | |
| base_date_type | str(30) | `commencement_date` / `basis_period_start` |
| offset_months | int, default 0 | 可以是负数 |
| offset_days | int, default 0 | 可以是负数 |
| description | text | |
| is_active | bool, default True | |

所有规则页面和 deadline 页面都要显示 `constants.UNVERIFIED_LABEL`。

### 6.10 `tax_deadlines`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| client_id | FK, not null | 只能选 `stage='client'` |
| engagement_id | FK, nullable | 可以关联一个 tax engagement |
| rule_id | FK tax_rules.id, nullable | 手动新增的 deadline 可以没有规则 |
| title | str(200), not null | |
| due_date | date, not null | |
| responsible_user_id | FK users.id, not null | |
| status | str(20), default `pending` | `pending` / `completed` |
| completed_at | datetime, nullable | |
| completed_by_id | FK users.id, nullable | |
| evidence_note | text, nullable | 标记完成时**必填**，例如提交参考号 |
| created_at | datetime | |

### 6.11 Relationships（A 在 models.py 里定义，其他人直接用）
- `Client.engagements`、`Client.tax_deadlines`
- `Engagement.client`、`Engagement.manager`、`Engagement.staff`（通过 engagement_staff 关联到 User）、`Engagement.allocations`、`Engagement.timesheet_entries`
- `Timesheet.user`、`Timesheet.entries`、`Timesheet.reviewed_by`
- `TaxDeadline.client`、`TaxDeadline.rule`、`TaxDeadline.responsible`

---

## 7. 共用常量（`app/constants.py`，由 A 建立）

```python
ROLES = ["partner", "manager", "staff"]
APPROVER_ROLES = ["partner", "manager"]

CLIENT_STAGES = ["lead", "client"]
LEAD_STATUSES = ["new", "contacted", "qualified", "converted", "lost"]

ENGAGEMENT_TYPES = ["audit", "tax"]
ENGAGEMENT_STATUSES = ["planned", "in_progress", "under_review", "completed"]

TIMESHEET_STATUSES = ["draft", "submitted", "approved", "rejected"]

TAX_BASE_DATE_TYPES = ["commencement_date", "basis_period_start"]
TAX_DEADLINE_STATUSES = ["pending", "completed"]

UPCOMING_DAYS = 30          # 30 天内到期的算 "upcoming"
UNVERIFIED_LABEL = "Unverified prototype rule – not verified against LHDN requirements"
```

Flash 消息的类别只用以下四种，对应 Bootstrap 的 alert 样式：`success`、`info`、`warning`、`danger`。

---

## 8. 共用函数（接口契约）

**函数名、参数和返回值不能改。** 别人要用这些数据时就调用这些函数，不要自己重写。

### 8.1 `services/common.py`（A）
```python
today() -> date                       # 如果设置了 config DEMO_TODAY 就用它，否则用 date.today()
week_start(d: date) -> date           # 返回 d 所在那一周的星期一
current_user() -> User | None         # 从 session["user_id"] 取当前用户
login_required(view)                  # decorator：没有选身份就跳转到 /switch-user
role_required(*roles)                 # decorator：角色不符时 flash danger 并重定向，或返回 403
```

### 8.2 `services/clients.py`（A）
```python
normalize_company_name(name: str) -> str
    # 转小写，去掉标点和多余空格，去掉 "sdn bhd" / "sdn. bhd." / "bhd" / "berhad" / "plt" / "enterprise"
find_possible_duplicates(company_name, registration_no=None, contact_email=None,
                         exclude_id=None) -> list[Client]
    # 符合任一条件就算 "possible duplicate"：
    # (a) 规范化后的名称相同；(b) difflib 相似度 >= 0.85；
    # (c) registration_no 相同且不为空；(d) contact_email 相同且不为空（不分大小写）
    # 检查范围包括 lead 和 client
convert_lead_to_client(client_id, user_id) -> Client
    # 只有 stage='lead' 而且 lead_status 不是 'lost' 的记录才能转换。
    # 转换后 stage='client'、lead_status='converted'，生成下一个 client_code，
    # 并记录 converted_at 和 converted_by_id。不合规定时 raise ValueError。
list_clients(stage=None) -> list[Client]     # 其他模块的下拉框用 list_clients(stage="client")
```

### 8.3 `services/engagements.py`（B）
```python
assign_staff(engagement_id, user_id) -> None      # 已经指派过就什么都不做（idempotent）。D 的 planner 也会调用它
unassign_staff(engagement_id, user_id) -> None
is_overdue(e: Engagement) -> bool                 # e.deadline < today() 且 e.status != "completed"
is_over_budget(e: Engagement) -> bool             # timesheets.actual_hours(e.id) > e.budgeted_hours
list_overdue() -> list[Engagement]
list_over_budget() -> list[Engagement]
count_by_status() -> dict[str, int]               # 四个状态都要有 key，没有记录的填 0
list_awaiting_review() -> list[Engagement]        # status == "under_review"
```

### 8.4 `services/timesheets.py`（D）
```python
actual_hours(engagement_id) -> float      # 只计算 status='approved' 的 timesheet 里的 entries
actual_cost(engagement_id) -> float       # 每条 entry 的 hours × 该员工的 cost_rate，再加总
variance_hours(engagement_id) -> float    # actual - budgeted；正数表示超出预算
can_approve(approver: User, ts: Timesheet) -> tuple[bool, str]
    # 以下情况都返回 False 和原因：
    # approver 不是 manager 或 partner
    # approver.id == ts.user_id → "You cannot approve your own timesheet."
    # ts.status 不是 'submitted'
list_awaiting_review() -> list[Timesheet]  # status == "submitted"
```

### 8.5 `services/planner.py`（D）
```python
available_hours(user_id, week_start) -> float   # 有 availability 记录就用它，否则用 weekly_capacity_hours
allocated_hours(user_id, week_start) -> float   # 该周所有 allocations.hours 的总和
is_over_allocated(user_id, week_start) -> bool  # allocated > available
list_over_allocations(week_start=None) -> list[dict]
    # 不传 week_start 时，检查本周和未来 4 周
    # 每项格式：{"user": User, "week_start": date, "allocated": float, "available": float}
```

### 8.6 `services/tax.py`（C）
```python
basis_period_start(client: Client, year: int) -> date
    # fye_month == 12 时返回 date(year, 1, 1)
    # 否则返回 date(year - 1, fye_month + 1, 1)
calculate_due_date(rule: TaxRule, client: Client, year: int) -> date | None
    # 基准日期 + offset_months + offset_days。缺少基准日期时返回 None
list_upcoming(days=UPCOMING_DAYS) -> list[TaxDeadline]
    # status 为 pending，且 today() <= due_date <= today() + days
list_overdue() -> list[TaxDeadline]               # status 为 pending，且 due_date < today()
mark_completed(deadline_id, user_id, evidence_note) -> None
    # evidence_note 为空时 raise ValueError
```

### 8.7 `services/dashboard.py`（E）
只负责组合上面的函数，**不写自己的业务逻辑**：
```python
get_dashboard_data() -> dict
    # {
    #   "engagements_by_status": engagements.count_by_status(),
    #   "upcoming_deadlines": tax.list_upcoming(),
    #   "overdue_deadlines": tax.list_overdue(),
    #   "over_budget": engagements.list_over_budget(),
    #   "overdue_engagements": engagements.list_overdue(),
    #   "over_allocations": planner.list_over_allocations(),
    #   "timesheets_awaiting_review": timesheets.list_awaiting_review(),
    #   "engagements_awaiting_review": engagements.list_awaiting_review(),
    # }
```

### 8.8 权限规则（全部在服务器端检查）
| 动作 | 允许谁 |
|---|---|
| 建 lead、改 lead status、转成 client | 任何已选身份的用户 |
| 建或编辑 engagement、指派人员 | manager、partner |
| 分配工时、修改 availability | manager、partner |
| 填写和提交自己的 timesheet | 任何人，但只能处理自己的 |
| 批准或退回 timesheet | manager、partner，**且不能是填写者本人** |
| 新增 tax deadline、编辑 tax rules | manager、partner |
| 把 tax deadline 标为完成 | 负责人本人，或 manager、partner |

---

## 9. 页面与路由（endpoint 名称不能改，其他人会用 `url_for` 链接过来）

| Endpoint | 方法与路径 | 负责人 |
|---|---|---|
| `auth.switch_user` | GET/POST `/switch-user` | A |
| `dashboard.index` | GET `/` | E |
| `clients.index` | GET `/clients/?stage=lead\|client` | A |
| `clients.new_lead` | GET/POST `/clients/leads/new` | A |
| `clients.detail` | GET `/clients/<int:client_id>` | A |
| `clients.edit` | GET/POST `/clients/<int:client_id>/edit` | A |
| `clients.update_status` | POST `/clients/<int:client_id>/status` | A |
| `clients.convert` | POST `/clients/<int:client_id>/convert` | A |
| `engagements.index` | GET `/engagements/?status=&flag=overdue\|over_budget` | B |
| `engagements.new` | GET/POST `/engagements/new?client_id=` | B |
| `engagements.detail` | GET `/engagements/<int:engagement_id>` | B |
| `engagements.edit` | GET/POST `/engagements/<int:engagement_id>/edit` | B |
| `engagements.assign` | POST `/engagements/<int:engagement_id>/staff` | B |
| `engagements.unassign` | POST `/engagements/<int:engagement_id>/staff/<int:user_id>/remove` | B |
| `tax.index` | GET `/tax/?filter=upcoming\|overdue\|completed` | C |
| `tax.new` | GET/POST `/tax/new?client_id=` | C |
| `tax.detail` | GET `/tax/<int:deadline_id>` | C |
| `tax.complete` | POST `/tax/<int:deadline_id>/complete` | C |
| `tax.rules` | GET `/tax/rules` | C |
| `tax.edit_rule` | GET/POST `/tax/rules/<int:rule_id>/edit` | C |
| `planner.index` | GET `/planner/?week=YYYY-MM-DD` | D |
| `planner.allocate` | POST `/planner/allocate` | D |
| `planner.set_availability` | POST `/planner/availability` | D |
| `timesheets.index` | GET `/timesheets/`（我的 timesheet） | D |
| `timesheets.edit_week` | GET/POST `/timesheets/week?week=YYYY-MM-DD` | D |
| `timesheets.submit` | POST `/timesheets/<int:ts_id>/submit` | D |
| `timesheets.review` | GET `/timesheets/review` | D |
| `timesheets.approve` | POST `/timesheets/<int:ts_id>/approve` | D |
| `timesheets.reject` | POST `/timesheets/<int:ts_id>/reject` | D |

**跨模块链接**（展示 data reuse，demo 时会用到）：
- `clients.detail` 页面显示这位客户的 engagements 和 tax deadlines（通过 relationship 读取），并提供 "New engagement" 按钮（链接到 `engagements.new?client_id=`）和 "Add tax deadline" 按钮（链接到 `tax.new?client_id=`）。
- `engagements.detail` 显示 budget、actual hours、variance、actual cost（调用 D 的函数）、指派的人员，以及相关的 tax deadlines。
- 带 `client_id` 打开新增页面时，客户下拉框要预先选好，并以只读方式显示客户资料。

`base.html` 的导航栏（由 A 负责）依次是：Dashboard、Clients & Leads、Engagements、Tax Deadlines、Staff Planner、Timesheets、Review。最右边显示当前身份和 "Switch user" 链接。

---

## 10. 各模块的规格与验收标准

### A：Client & lead
- 新增 lead 时立刻检查重复。发现可能重复时显示 **warning**，列出相似的记录并附上链接；用户勾选 "I confirm this is not a duplicate" 后才能保存。
- Lead 列表可以按 stage 和 lead_status 筛选，并可以修改 lead status。
- 点 "Convert to client" 前再检查一次重复。转换成功后跳转到 `clients.detail`，flash 显示 `success`。
- Client 详情页提供到 engagement 和 tax deadline 的入口（见第 9 节）。
- 实现 `/switch-user` 页面：一个下拉框选择 seed 里的用户，旁边显示他的角色。
- **验收**：建立 Meranti lead → 转成 client → 在 engagement 和 tax 的下拉框里都能选到它，而且不需要重新输入任何客户资料。

### B：Engagement
- 新增和编辑表单包括：client（下拉框，只列出 client）、type、title、financial_year、manager（下拉框，只列出 manager 和 partner）、start_date、deadline、budgeted_hours、status。
- 验证规则：deadline 不能早于 start_date；budgeted_hours 必须大于 0。
- 详情页可以指派和移除 staff（下拉框只列出 active 的 staff 和 manager）。
- 列表显示 badge：**Overdue**（红色）、**Over budget**（橙色），并显示 budget 对比 actual。
- **验收**：Meranti 的 engagement 预算 5 小时，批准了 8 小时的 timesheet 后，列表和详情页都显示 Over budget，variance 为 +3.0h。

### C：Tax-deadline register
- `tax.new` 页面：选择 client，可选择 rule（选了以后由 `calculate_due_date` 预先填入日期，用户仍可修改）、title、due_date、responsible、关联的 engagement（选填）。
- 列表分成 Upcoming、Overdue、Completed 三类，到期日期用颜色标示。
- 标记完成时必须填写 evidence_note。
- `tax.rules` 页面可以编辑 offset 和启用状态，页面顶部要**醒目显示** `UNVERIFIED_LABEL`。
- **验收**：为 Meranti 新增一条 CP204 deadline，它会出现在 Upcoming 或 Overdue 中。不填 evidence 就标记完成会被拒绝。

### D：Staff planner + Timesheet
- Planner：一个"员工 × 周"的表格，显示 available 和 allocated，超额的那一行标红。分配表单选择 staff、engagement 和周数；如果该员工还没被指派到这个 engagement，就自动调用 `engagements.assign_staff`。
- 超额时**仍然保存**，但要 flash `warning`，例如："Lee Mei Ling: 46.0h allocated / 40.0h available (week of 2026-12-14)"。
- Timesheet：每周一张表，entry 只能选择自己被指派的 engagement，或自己担任 manager 的 engagement。只有 `draft` 和 `rejected` 状态可以编辑，提交时至少要有一条 entry。
- Review 页面列出所有 `submitted` 的 timesheet。批准前必须调用 `can_approve`，**自己批自己时 flash danger 并拒绝**，即使有人直接 POST 也一样拦下来。
- **验收**：Lee 本周已分配 36h，再分配 10h 会出现警告。Nurul 提交自己的 timesheet 后试图批准，会被拦下。Nurul 批准 Lee 的 timesheet 后，engagement 的 actual hours 会更新。

### E：Dashboard
- 显示几个 KPI 数字卡（各状态的 engagement 数），以及几张列表：upcoming 和 overdue 的 deadline、over-budget 的 engagement、over-allocation、等待 review 的 timesheet 和 engagement。
- 每一项都要能点进对应的详情页（用第 9 节的 endpoint）。
- 13–14 Dec 时其他函数可能还没写好，先用 stub 代替，并标注 TODO。
- **验收**：seed data 加上 demo 的操作完成后，每个区块都至少有一条数据。

---

## 11. Requirement 编号（B 会在文档里写得更详细，但**编号和意思不能改**）

| ID | Requirement | 模块 |
|---|---|---|
| CL-01 | Create a lead | A |
| CL-02 | Update lead status | A |
| CL-03 | Convert a lead into a client | A |
| CL-04 | Reuse client data across modules without re-entry | A（全组） |
| CL-05 | Detect possible duplicate clients | A |
| EN-01 | Create audit or tax engagements | B |
| EN-02 | Assign a manager and staff | B |
| EN-03 | Record start date, deadline, budgeted hours and status | B |
| EN-04 | Display overdue engagements | B |
| EN-05 | Display over-budget engagements | B |
| TX-01 | Record commencement and CP204-related milestones | C |
| TX-02 | Assign a responsible employee | C |
| TX-03 | Show upcoming and overdue deadlines | C |
| TX-04 | Record completion evidence | C |
| TX-05 | Tax date rules are configurable and labelled unverified | C |
| SP-01 | Record available hours | D |
| SP-02 | Record allocated hours and assign staff to engagements | D |
| SP-03 | Alert when allocation exceeds available hours | D |
| TS-01 | Record engagement hours | D |
| TS-02 | Submit timesheets | D |
| TS-03 | Approve timesheets | D |
| TS-04 | Prevent self-approval | D |
| TS-05 | Calculate actual hours, cost and budget variance | D |
| DB-01 | Dashboard: engagements by status | E |
| DB-02 | Dashboard: upcoming and overdue deadlines | E |
| DB-03 | Dashboard: over-budget engagements | E |
| DB-04 | Dashboard: staff over-allocation | E |
| DB-05 | Dashboard: work awaiting manager review | E |
| NF-01 | Synthetic data only | 全组 |
| NF-02 | Role-based permissions (only manager or partner approve) | A、D |
| NF-03 | App bound to localhost; database not exposed | A |
| NF-04 | Encrypted backup stored separately from Mac mini B | D（文档） |

---

## 12. Seed data（`seed.py`，由 A 写；其他人把需要的数据告诉 A）

所有日期都**相对于 `today()`** 计算，所以不管哪天跑 demo，结果都一样。以下 W0 表示 `week_start(today())`，即本周一。

**Users**
| id | name | role | capacity | cost_rate |
|---|---|---|---|---|
| 1 | Tan Boon Keat | partner | 40 | 300 |
| 2 | Nurul Aisyah binti Rahman | manager | 40 | 150 |
| 3 | Rajesh a/l Kumar | manager | 40 | 150 |
| 4 | Lee Mei Ling | staff | 40 | 60 |
| 5 | Ahmad Faiz bin Ismail | staff | 40 | 60 |
| 6 | Wong Jia Hui | staff | 40 | 60 |

邮箱格式统一为 `firstname@auditflow.example`。

**Clients 和 leads**（**不要**预先建立 Meranti，它要在 demo 时现场建立）
| code | company_name | stage | lead_status | fye_month | commencement_date |
|---|---|---|---|---|---|
| C0001 | Sinar Harapan Trading Sdn. Bhd. | client | converted | 12 | 2019-03-01 |
| C0002 | Kenanga Logistics Sdn. Bhd. | client | converted | 6 | 2015-07-01 |
| – | Pelangi Foods Sdn. Bhd. | lead | contacted | – | – |
| – | Bukit Jalil Engineering Sdn. Bhd. | lead | new | – | – |

**Engagements**
| code | client | type | manager | staff | start | deadline | budget | status | 已批准的实际工时 |
|---|---|---|---|---|---|---|---|---|---|
| E0001 | C0001 | audit | Nurul | Lee、Ahmad | today−60 | today+20 | 100 | in_progress | **112**（超预算） |
| E0002 | C0002 | tax | Rajesh | Wong | today−90 | **today−5** | 40 | in_progress | 20（已过期） |
| E0003 | C0001 | tax | Rajesh | Ahmad | today+7 | today+90 | 30 | planned | 0 |
| E0004 | C0002 | audit | Nurul | Wong | today−45 | today+10 | 80 | under_review | 70 |

已批准的工时，放在前几周（W0−1 到 W0−4）的 `approved` timesheet 里。

**本周（W0）的 allocations**
- Lee：E0001 36h。demo 时再分配 10h 就会超额。
- Ahmad：E0001 20h、E0003 10h。
- Wong：E0002 25h。

**等待 review 的 timesheet**
- Ahmad，W0−1，`submitted`，E0001 6h（Ahmad 有被指派到 E0001）。
- **Nurul**，W0−1，`submitted`，E0004 4h。用来测试自己批自己。

**Tax rules**（全部标为 unverified）
| code | name | base_date_type | offset_months | offset_days |
|---|---|---|---|---|
| COMMENCEMENT_NOTICE | Notify commencement of operations | commencement_date | 3 | 0 |
| CP204_NEW_COMPANY | First CP204 estimate (new company) | commencement_date | 3 | 0 |
| CP204_ANNUAL | CP204 annual tax estimate | basis_period_start | 0 | −30 |
| CP204A_REVISION_6 | CP204A revision (6th month) | basis_period_start | 6 | −1 |

**Tax deadlines**
- C0001，CP204_ANNUAL，due today−10，pending，负责人 Ahmad（已过期）。
- C0002，CP204A_REVISION_6，due today+14，pending，负责人 Wong（即将到期）。
- C0001，COMMENCEMENT_NOTICE，completed，evidence 为 "Acknowledgement ref SIM-0001 (synthetic)"。

---

## 13. Demo 剧本（2 分钟。A 操作屏幕，各人负责讲解）

**Meranti 的数据（全组统一照这个输入）**：
- Company：Meranti Components Sdn. Bhd.
- Reg no：202601012345
- Contact：Siti Rahmah，siti@meranti-components.example，012-345 6789
- Industry：Manufacturing
- Commencement date：2026-10-01
- FYE month：12
- Lead source：referral

| # | 秒数 | 操作 | 讲解 |
|---|---|---|---|
| 1 | 0–15 | 以 Nurul 的身份新增 Meranti lead | A |
| 2 | 15–25 | Convert to client，详情页出现 C0003 | A |
| 3–4 | 25–45 | 在 client 页点 New engagement：audit FY2026，manager Nurul，staff Lee，**budget 5h**，deadline today+60 | B |
| 5 | 45–55 | 在 client 页点 Add tax deadline：选 CP204_NEW_COMPANY，自动算出日期，负责人 Lee | C |
| 6–7 | 55–70 | Planner：给 Lee 本周分配 Meranti engagement 10h，出现超额警告（46/40） | D |
| 8 | 70–85 | 切换成 Lee，填写 8h 并提交；切换成 Nurul，批准 | D |
| 9 | 85–95 | Engagement 列表显示 Meranti 超预算（8/5h，+3.0h） | B |
| 10 | 95–105 | Dashboard 显示各区块 | E |
| 11 | 105–113 | 架构图：Mac mini A 保持现有服务，Mac mini B 跑 app 和 DB | C |
| 12 | 113–120 | Mac mini B 坏掉时：从加密备份恢复，RPO 和 RTO 见第 16 节 | D |

Demo 前先执行 `python seed.py` 重置数据，并准备好架构图的投影片或图片。

---

## 14. Git 工作流程

- Repo 名称 `auditflow`（private），A 建立后把其他人加为 collaborator。
- 每人在自己的分支上开发：`feat/clients`（A）、`feat/engagements`（B）、`feat/tax`（C）、`feat/planner-timesheets`（D）、`feat/dashboard`（E）。
- **每天**开工前先 `git pull origin main`，再 merge 到自己的分支。
- **每天晚上 11 点前**开 PR 到 `main`，A 第二天早上合并。合并前至少要确认 `python seed.py` 和 `flask run` 都能跑。
- Commit message 格式为 `[模块] 做了什么`，例如 `[tax] add rule editor`。
- 绝对不要提交 `instance/`、`*.db`、`.env` 和 `.venv/`。
- 修改别人负责的文件之前，先在群里问负责人。
- A 改了 `models.py` 之后会在群里通知，大家 pull 下来后执行 `python seed.py`。

**每日进度**：每晚 9 点在群里简单回报：今天做了什么、明天做什么、有没有卡住。

---

## 15. 文档分工与格式

- 格式：英文、Times New Roman 12、1.5 行距、APA 7th 引用、PDF。
- 文件名：`BTIS2033_2026C_project_<studentID>_<studentID>...`（以讲师确认的为准）。
- 正文总长度控制在约 10 页，截图、test table 和 contribution record 放进附录。
- 每人在共用的 Word 或 Google Doc 里写自己负责的章节，**15 Dec 晚上**交初稿给 C。

| 章节 | 页数上限 | 负责人 |
|---|---|---|
| 1. Project charter | 1 | B |
| 2. Requirements & scope（用第 11 节的编号） | 2 | B |
| 3. WBS、三周 schedule、roles 和 RACI | 1.5 | B |
| 4. Architecture diagram 与技术方案（含替代方案比较） | 1.5 | C |
| 5. Risk register（至少 8 条） | 1.5 | D |
| 6. Security、backup 和 recovery | 1 | D |
| 7. Prototype 概述与数据模型（ER 图） | 1 | A |
| 8. Testing 与 traceability 概述 | 0.5 | E |
| References（APA 7） | – | C 汇总 |
| 附录 A：Prototype 截图 | – | A 收集 |
| 附录 B：完整的 test table | – | E |
| 附录 C：Individual contribution records | – | E 收集 |

**WBS 和 schedule**（B）：项目的三周包括 initiation、requirements、design、build、test、deploy-plan 和 closure，要标出 milestone（M1 至 M5）、dependency 和负责人。可以把第 18 节的时间线和第 2 节的分工改写成正式的 RACI 表和甘特图。

**Contribution record 模板**（每人填自己的）：
姓名 / 学号 / 角色 / 负责的模块和文件 / 负责的文档章节 / 大约花了几小时 / 证据（commit 或 PR 链接）/ 遇到的问题和解决方法。

---

## 16. 共同假设（C 和 D 的文档必须一致，不要各写各的数字）

- **Mac mini A**：保持现有的 n8n、LiteLLM 和其他服务**不变**。只提议（不实现）一个经批准的 n8n workflow，读取 AuditFlow 的 deadline 并发送提醒邮件，这部分属于 prototype extension。
- **Mac mini B**：运行 AuditFlow 应用和数据库，只开放给办公室网络。远程访问要通过 VPN（例如 WireGuard 或 Tailscale）。不做 port forwarding，database 只在本机监听。
- **域名**：可以选用一个内部子域名，只在 VPN 或内网解析。Prototype 不使用公司的真实域名。
- **备份**：每天凌晨 1 点自动备份 database 和上传的文件，**加密后**存到不在 Mac mini B 上的独立储存，例如外置 SSD 或 NAS；每周再加密上传一份到异地或云端。保留 14 份每日备份和 8 份每周备份。每月做一次还原测试。
- **RPO = 24 小时，RTO = 4 个工作小时。**
- **Mac mini B 坏掉时**：在备用机器（替换的 Mac 或其他电脑）上安装 app，从最新的加密备份还原，测试后切换访问地址。不建议把服务临时迁到 Mac mini A，因为会影响生产服务；必要时只能在管理层批准、并限制资源的前提下作为最后手段。
- **成本**：两台 Mac mini 都已经买了，所以硬件成本为 0，软件全部是开源的。额外支出只有外置备份盘，以及可选的云端备份费用。金额由 C 查证后填入，要注明是估算值。
- **替代方案**（C 至少比较一个）：(1) 云端 VPS 或托管服务；(2) 和生产服务一起部署在 Mac mini A；(3) 购买现成的 practice-management SaaS。比较的维度是成本、保密性、对生产服务的风险和维护工作量。

---

## 17. 测试（E 负责，各模块负责人协助）

Test table 的栏位：Test ID / Requirement ID / 前置条件 / 步骤 / Expected / Actual / Pass 或 Fail / Defect ID / 修正内容 / Retest 结果 / 测试日期 / 测试者。

至少包括以下测试（共 14 条，超过 10 条的要求，并且包含 exception test）：

| Test | Req | 内容 |
|---|---|---|
| T01 | CL-01 | 建 lead，所有字段都正确保存 |
| T02 | CL-05 | 输入 "Sinar Harapan Trading Sdn Bhd"（少了句点），出现重复警告 |
| T03 | CL-03 | 把 lead 转成 client，生成 client_code，stage 变为 client |
| T04 | CL-04 | 新增 engagement 时，客户只能从下拉框选，没有文字输入框 |
| T05 | EN-03 | deadline 早于 start_date 时，保存被拒绝 |
| T06 | EN-04 | E0002 显示 Overdue |
| T07 | EN-05、TS-05 | 批准 timesheet 后，actual hours 和 variance 正确更新 |
| T08 | TX-03 | 过期和即将到期的 deadline 显示在正确的分类里 |
| T09 | TX-04 | 不填 evidence 就标记完成，被拒绝 |
| T10 | TX-05 | 修改规则的 offset 后，新的 due date 随之改变，页面显示 unverified 标签 |
| T11 | SP-03 | 分配超过可用工时时出现警告 |
| T12 | TS-04 | Nurul 批准自己的 timesheet 被拒绝，**直接 POST 也会被拒绝** |
| T13 | NF-02 | staff 身份批准 timesheet 被拒绝 |
| T14 | DB-01 至 DB-05 | Dashboard 的每个区块都和数据库里的数据一致 |

真的发现 defect 要老实记录下来，写明怎么修正、retest 的结果是什么，这正是评分第 6 项要看的内容。

---

## 18. 时间线（截止 18 Dec 下午 4 点，有待讲师确认）

| 日期 | 要完成的事 | Milestone |
|---|---|---|
| 11 Dec（五） | 开 1 小时会议，确认技术栈和这份 PLAN。B、C、D 确认第 6 节的字段够用。A 问讲师第 19 节的问题。**B 交 requirement 清单** | M1 计划定案 |
| 12 Dec（六） | **A 交出 repo、骨架、models、切换身份和 seed**，全组 pull 下来，确认能跑起来 | M2 骨架完成 |
| 12–13 Dec | 写文档初稿（不依赖代码）；开始开发各自的模块；E 写 test case | |
| 14 Dec（一） | Lead → client → engagement 能在 main 分支上走通；E 开始测试已完成的部分 | M3 第一次整合 |
| 15 Dec（二） | **Feature freeze**，之后只修 bug。文档初稿交给 C | M4 功能冻结 |
| 16 Dec（三） | E 跑完全部测试，大家修 defect，再 retest；C 合并 PDF | |
| 17 Dec（四） | 文档定稿，检查 PDF 格式；**demo 计时彩排两次** | M5 准备提交 |
| 18 Dec（五） | **中午前**提交，不要拖到 4 点 | |

---

## 19. 待讲师确认（A 负责问，问到后更新这里）

1. Brief 写的截止日期是 "18 Dec 2026 **Wed**"，但 18 Dec 是星期五。实际截止日期是哪天？
2. 文件名格式要用 `project_<ID>_<ID>`，还是例子里的 `assign_<ID>-<ID>`？
3. Brief 的 "Submission Requirements" 写着 "Individual Assignment"，确认是小组提交一份就可以。
4. Brief 说 "Scan your completed solution with Microsoft 365 app"，确认直接从 Word 导出 PDF 是否可以。

---

## 20. 变更记录

| 版本 | 日期 | 修改人 | 修改内容 |
|---|---|---|---|
| v1.0 | 2026-12-10 | A | 初版 |
