# AuditFlow（BTIS2033 小组项目 prototype）

这是一个给小型审计和税务公司使用的内部 single-source 系统。客户资料只输入一次，engagement、税务期限、人员规划和 timesheet 都重复使用同一份资料。

**开工前先读 [PLAN.md](PLAN.md)**，它是全组唯一的标准，AI 助手也要先读它。

## 第一次运行

> Windows 用户：请把 repo 放在**短路径**下，例如 `C:\dev\auditflow`。
> 路径太长时，SQLAlchemy 会报 "The filename or extension is too long" 而无法 import。

```
python -m venv .venv
# Windows: .venv\Scripts\activate     Mac: source .venv/bin/activate
pip install -r requirements.txt
python seed.py                 # 重建 instance/auditflow.db，并写入合成的 seed data
flask --app run run --debug    # 打开 http://127.0.0.1:5000
pytest                         # 运行测试
```

打开网页后先选一个身份。Prototype 不存密码，只是选择"以谁的身份操作"。

想固定"今天"的日期（彩排或测试时用）：
- Windows PowerShell：`$env:AUDITFLOW_DEMO_TODAY="2026-12-18"`
- Mac：`export AUDITFLOW_DEMO_TODAY=2026-12-18`

## 目前的状态（A 的骨架，v1.0）

| 部分 | 负责人 | 状态 |
|---|---|---|
| 数据模型、常量、`common.py`、切换身份、`base.html` | A | ✅ 完成 |
| Client & lead 模块（CL-01 到 CL-05） | A | ✅ 完成，有测试 |
| Seed data（PLAN 第 12 节） | A | ✅ 完成，有测试 |
| Engagement 页面和 `services/engagements.py` | B | ⏳ 占位页面和 stub |
| Tax 页面和 `services/tax.py` | C | ⏳ 占位页面和 stub |
| Planner、Timesheet 页面和 `services/planner.py`、`services/timesheets.py` | D | ⏳ 占位页面和 stub |
| Dashboard 页面 | E | ⏳ 占位页面；`services/dashboard.py` 已经接好 stub |

**怎么接手自己的模块**：
1. 把 `app/<你的模块>/routes.py` 里的占位页面换成真正的页面，**blueprint 名称和 endpoint 名称不能改**。
2. 在 `app/services/<你的模块>.py` 里实现函数内容，**函数名称和参数不能改**。
3. 模板放在 `app/templates/<你的模块>/`，全部 `{% extends "base.html" %}`。
4. 测试写在 `tests/test_<你的模块>.py`，可以直接使用 `tests/conftest.py` 里的 `app`、`client` 和 `as_nurul` fixture，以及 `login(client, "名字")`。

## 规则摘要（完整版见 PLAN.md）
- 不要改 `models.py`、`__init__.py`、`common.py`、`base.html`、`seed.py`、`requirements.txt`。需要改的话，请在群里找 A。
- 客户一律用下拉框选择 `client_id`，不要另外做输入客户资料的格子。
- 取日期一律用 `common.today()`。
- 所有权限都在服务器端检查。
- 只用合成数据，绝对不要提交 `instance/` 或 `*.db`。
