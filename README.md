# ReqRes API 自动化测试（独立测试作品）

GitHub：[Xaioyu-TnT/reqres-api-tests](https://github.com/Xaioyu-TnT/reqres-api-tests)

一个**独立于主项目**的接口自动化测试作品：以公开的 ReqRes 演示 API 为被测系统，使用
pytest + httpx + JSON Schema 搭建一套可重复执行的 API 测试框架，覆盖功能、负向、鉴权、
分页和响应契约；另用 Playwright 做 SauceDemo UI 冒烟、用 Locust 做低并发性能冒烟。

- 被测系统：`https://reqres.in/api`（公开测试 API，不持久化数据）
- 测试框架：Python 3.12 / pytest / httpx / jsonschema / pytest-html / Playwright 1.66 / Locust 2.48
- API 结果：**12 passed**；HTML 报告见 [report.html](report.html)
- UI 冒烟：**6 passed**（SauceDemo；本地用 Edge channel，报告见 [ui/report.html](ui/report.html)，截图见 [ui/results/ui-smoke-20261218/inventory.png](ui/results/ui-smoke-20261218/inventory.png)）
- 性能测试：[perf/README.md](perf/README.md)（本地 stub 基线 61 请求 / 0 错误 / p50 1ms / p95 2ms；公网 5 用户触发 429 的真实记录）
- 测试计划：[docs/test_plan.md](docs/test_plan.md)
- 与主项目关系：**不依赖** `spark-retail-dw` 的代码、数据库或 AI 服务，是独立的一套测试资产

## 为什么做这个

主项目里已经有“给自己服务写测试”的 52 个用例；这个作品补的是另一面：

1. **对一个外部系统做接口测试**：不在被测代码里，按文档和实际响应设计用例。
2. **可复用的框架**：客户端封装、环境配置、fixtures、JSON Schema 契约、pytest 标记和报告。
3. **不只测“能通”**：正常路径、404、缺少密码、创建/更新/删除和响应字段类型都覆盖。
4. **可重复执行**：一条 `pytest` 命令即可跑；支持 CI Artifact 和自定义测试环境。
5. **性能有边界**：用 Locust 做低并发冒烟，并如实记录公共 demo 限流（429）导致无法作为性能基线。

## 被测系统与范围

ReqRes 是一个公开的 REST API 演示服务，提供用户、登录、注册、分页等端点。它的数据是
模拟数据，CRUD 调用不会真正持久化——因此本作品关注的是**接口行为与响应契约**，不是数据库落库。
参考：[ReqRes API 文档](https://reqres.in/docs)；[免费/共享额度说明](https://reqres.in/free-json-api)。

测试范围：

| 范围 | 内容 |
|---|---|
| 冒烟 | 用户列表、单个用户、登录成功 |
| 功能 | 创建用户、PUT 更新、PATCH 更新、删除 |
| 鉴权/校验 | 登录缺密码、注册成功、注册缺密码 |
| 负向 | 用户不存在 404、资源不存在 404 |
| 契约 | 列表、详情、创建、更新、登录、注册响应 JSON Schema |
| 性能冒烟 | Locust：5 用户 / 20 秒；只读 GET + 登录 POST；本地 stub 可重复基线 + 公网 429 实测记录 |
| UI 冒烟 | Playwright + SauceDemo（公开演示站）：登录成功/锁定用户/错误密码/加购/价格排序/退出，共 6 条 |

不包含：高并发压力、长时间稳定性、真实数据库持久化、复杂权限模型；UI 冒烟只覆盖 SauceDemo 登录/商品/购物车主路径，不做视觉回归、多浏览器矩阵和跨端适配。

## 测试用例

| # | 用例 | 方法 / 路径 | 级别 | 核心断言 |
|---|---|---|---|---|
| 1 | 用户列表分页 | GET `/users?page=2` | smoke | 200、分页字段、Schema、id 不重复 |
| 2 | 单个用户 | GET `/users/2` | smoke | 200、id=2、Schema |
| 3 | 登录成功 | POST `/login` | smoke | 200、token 非空、Schema |
| 4 | 创建用户 | POST `/users` | functional | 201、name/job 回显、id、createdAt、Schema |
| 5 | PUT 更新 | PUT `/users/2` | functional | 200、name/job 回显、updatedAt、Schema |
| 6 | PATCH 更新 | PATCH `/users/2` | functional | 200、job 回显、updatedAt、Schema |
| 7 | 删除用户 | DELETE `/users/2` | functional | 204、响应体为空 |
| 8 | 登录缺密码 | POST `/login` | negative | 400、error=Missing password |
| 9 | 注册成功 | POST `/register` | functional | 200、id>0、token 非空、Schema |
| 10 | 注册缺密码 | POST `/register` | negative | 400、error=Missing password |
| 11 | 用户不存在 | GET `/users/23` | negative | 404、JSON 响应 |
| 12 | 资源不存在 | GET `/unknown/23` | negative | 404、JSON 响应 |

## UI 冒烟（Playwright + SauceDemo）

用 Playwright 驱动真实浏览器，对公开演示站 SauceDemo 做主路径冒烟；只做登录、商品列表、购物车、排序、退出，不创建账号、不写业务数据。

| # | 用例 | 关键断言 |
|---|---|---|
| UI-1 | 标准用户登录 | 跳转 `/inventory.html`、标题 Products、6 个商品 |
| UI-2 | 锁定用户登录 | 错误提示包含 `locked out` |
| UI-3 | 错误密码 | 错误提示包含 `Username and password do not match` |
| UI-4 | 加购 → 购物车 | 徽标 = 1、购物车 1 件且商品名一致 |
| UI-5 | 价格从低到高排序 | 6 个价格升序 |
| UI-6 | 退出登录 | 回到登录页、登录按钮可见 |

本地实测（2026-12-18，Playwright 1.66 + 本机 Edge 159 headless）：**6 passed**，报告 [ui/report.html](ui/report.html)；SauceDemo 公网偶发 `ERR_CONNECTION_RESET`，fixture 做了导航最多 3 次重试，并把外部抖动与用例失败分开看。GitHub Actions `ui-tests.yml` 在 `ui/**` 变动时自动跑（也保留手动触发），**run `50448405051` success**（Chromium）。

```bash
python -m pip install -r requirements-ui.txt
# 本地：复用已安装的 Edge（不需要 playwright install）；CI/无 Edge 时设 UI_CHANNEL=chromium
# PowerShell: $env:UI_CHANNEL="msedge"
# Linux/CI:   export UI_CHANNEL=chromium && python -m playwright install chromium
python -m pytest ui -q --html=ui/report.html --self-contained-html
```

## 运行

```bash
python -m venv .venv
# Linux / macOS / Git Bash:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

# 全量
python -m pytest

# 冒烟
python -m pytest -m smoke -q

# 生成 HTML 报告
python -m pytest --html=report.html --self-contained-html

# 需要提高额度时，提供 ReqRes 免费 API Key（可选）
export REQRES_API_KEY=your-free-key
```

可选环境变量（示例见 [.env.example](.env.example)）：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `REQRES_BASE_URL` | `https://reqres.in/api` | 被测服务地址 |
| `REQRES_API_KEY` | 空 | 请求头 `x-api-key`；不填也能跑共享 demo，但额度较低 |
| `REQRES_TIMEOUT` | `20` | 单请求超时（秒） |

## 性能冒烟（Locust）

性能测试只做**低并发、短时**冒烟，不对公共 demo 做压力测试。详细说明、原始 CSV 和运行记录见
[`perf/README.md`](perf/README.md)。

```bash
python -m pip install -r requirements-perf.txt

# 推荐：本地 ReqRes 兼容 stub，稳定、可重复、不消耗 ReqRes 额度
python perf/run_perf.py --target local --users 5 --spawn-rate 1 \
  --run-time 20s --output-prefix perf/results/local-5u20s

# 可选：公网 ReqRes（仅在有额度/API Key 时低负载运行）
# export REQRES_API_KEY=your-free-key
python perf/run_perf.py --target public --users 5 --spawn-rate 1 \
  --run-time 20s --output-prefix perf/results/public-5u20s
```

实测结果（2026-12-18）：

| 场景 | 请求 / 失败 | 错误率 | p50 / p95 | 结论 |
|---|---|---|---|---|
| 公网 ReqRes，5 用户 / 20s | 43 / 41 | 95.35%（全部 429） | 430ms / 1,400ms（429 主导） | 共享 demo 限流，**不能作为性能结论** |
| 本地 ReqRes 兼容 stub，5 用户 / 20s | 61 / 0 | 0.00% | 1ms / 2ms | 可重复的 harness 基线，**不代表公网延迟** |

- 公网原始结果在 `perf/results/public-demo-429-20261218/`；本地基线在
  `perf/results/local-5u20s-20261218/`（含 `_stats.csv`、`_summary.txt`、`_console.txt`）。
- Locust 只发 GET 和登录 POST，不创建/修改/删除数据；5 用户短时即可触发 429，因此没有重试压测。
- 公网 429 是**被测公共 demo 的限流行为**，不是 ReqRes 服务性能或本测试框架的失败；报告里分开陈述。
- 原有 12 个 API 用例和 `.github/workflows/api-tests.yml` 未改动；性能用单独的工作流（`perf/**` 路径触发+手动）
  `.github/workflows/perf-tests.yml`（默认本地 stub）运行。

## 项目结构

```text
reqres-api-tests/
├── api/
│   ├── client.py        # httpx 客户端封装、base URL / API Key / 超时
│   └── schemas.py       # 响应 JSON Schema
├── tests/
│   ├── conftest.py      # 会话级 api fixture
│   ├── helpers.py       # JSON 内容类型与 Schema 断言
│   ├── test_smoke.py    # 3 个冒烟用例
│   ├── test_users.py    # 4 个 CRUD 用例
│   ├── test_auth.py     # 3 个登录/注册用例
│   └── test_negative.py # 2 个 404 负向用例
├── perf/
│   ├── locustfile.py    # Locust 低并发任务（列表/详情/404/登录）
│   ├── mock_server.py   # 本地 ReqRes 兼容 stub（性能基线）
│   ├── run_perf.py      # 启动 stub、跑 Locust、写摘要
│   ├── README.md        # 性能结果、命令与 429 限制说明
│   └── results/         # 公网 429 与本地基线的原始 CSV / 日志
├── ui/
│   ├── conftest.py      # Playwright + Edge/Chromium fixture（导航重试）
│   ├── test_saucedemo.py# 6 条 UI 冒烟
│   ├── report.html      # UI 冒烟报告
│   └── results/         # UI 截图
├── docs/
│   └── test_plan.md     # 测试计划
├── .github/workflows/
│   ├── api-tests.yml    # 原有 12 个 API 用例（未改动）
│   ├── perf-tests.yml   # 手动性能冒烟（默认本地 stub）
│   └── ui-tests.yml     # 手动 UI 冒烟（SauceDemo + Chromium）
├── pytest.ini           # 标记与默认参数
├── requirements.txt
├── requirements-perf.txt
├── requirements-ui.txt
├── Makefile
└── report.html          # 最近一次 pytest-html 报告
```

## 设计要点

- **会话复用**：`ReqResClient` 在 pytest 会话级创建并复用 `httpx.Client`，避免每个用例重新建连接。
- **环境隔离**：base URL、API Key、超时全部从环境变量读取，不把目标写死在测试代码里。
- **契约优先**：schema 校验放在真实请求的响应上，不额外发请求，避免重复消耗公共 API 额度。
- **标记**：smoke 用于快速验证，negative 用于区分异常路径；`pytest -m smoke` 可用于冒烟。
- **报告**：pytest-html 输出单文件报告，CI 上传 Artifact。
- **性能边界**：Locust 只发只读请求 + 登录；先用公网 5 用户/20 秒实测，发现 429 后不继续压测，
  改用本地 ReqRes 兼容 stub 做可重复基线；结果分别记录。
- **不依赖主项目**：没有 import `spark-retail-dw` 的任何模块；任何一台能访问 ReqRes 的机器都能运行。

## 已知限制

- ReqRes 是模拟 API，POST/PUT/PATCH/DELETE 不真正持久化，因此不测试“修改后再查询”的数据库状态。
- 公共共享 demo 有每日请求额度；正式重复跑时建议申请免费 API Key 放到 `REQRES_API_KEY`。
  本次 5 用户/20 秒公网冒烟已触发 429，因此**不能把公网 429 结果当性能基线**。
- 性能测试只做低并发短时冒烟；本地 stub 只衡量 Locust harness / 本地基线，不代表公网 API 容量。
- UI 冒烟已补（6 条，SauceDemo）；本地用本机 Edge channel 6/6，GitHub Actions `ui-tests.yml` run `50448405051` success（Chromium）；外部站点偶发连接重置，导航重试 3 次，仍可能受 SauceDemo 可用性影响。
- 依赖公网可达性；离线环境无法跑 API 用例（可将 base URL 指向本地 mock 服务）。
- 未覆盖高并发/持续压测、真实数据库持久化、复杂权限、鉴权失败（401）路径。
- 仓库地址：[Xaioyu-TnT/reqres-api-tests](https://github.com/Xaioyu-TnT/reqres-api-tests)。

## 面试时怎么讲

- 为什么选外部 API：验证自己能否脱离“被测代码”做黑盒接口测试，而不是只会在自己的项目里自测。
- 测了什么：正常 CRUD、分页、登录/注册校验、404 负向、JSON Schema 契约、冒烟/异常标记。
- 测试设计怎么落地：测试计划、用例表、fixture、客户端封装、报告、CI 一次闭环。
- 性能怎么讲：先验证公共 demo 是否适合压测（5 用户即 429），如实记录并改用本地 stub 做可重复基线；
  不把 429 当性能结论，也不做高并发压测。
- UI 怎么讲：Playwright + SauceDemo 6 条冒烟（登录成功/锁定/错误密码/加购/排序/退出），本地用 Edge channel 跑通；
  CI 用手动工作流 + Chromium；SauceDemo 是外部站，偶发连接重置用导航重试处理，不把外部抖动当业务断言失败。
- 诚实边界：ReqRes 是模拟 API，不验证持久化；公共 demo 有额度限制；性能仅低并发冒烟；UI 仅 SauceDemo 主路径冒烟，不做视觉回归/多浏览器矩阵；GitHub Actions 的 UI/性能/API 均已实际跑通（UI run `50448405051`、性能 run `50448487104`、API run `50448487041`，commit `c469f0d`）；首次性能 run `50448405008` 因 push 触发缺 inputs 默认值失败，已修复。
