# ReqRes API 测试计划

- 版本：v1.2（2026-12-18，增加 Playwright + SauceDemo UI 冒烟）
- 被测系统：ReqRes 公共演示 API（`https://reqres.in/api`）；UI 冒烟被测站为 SauceDemo（`https://www.saucedemo.com`）
- 测试类型：API 自动化测试 + UI 冒烟 + 低并发性能冒烟
- 测试框架：pytest + httpx + jsonschema；Playwright 1.66（UI）；Locust 2.48（性能）
- 测试资产：`reqres-api-tests/`

## 1. 测试目标

1. 验证 ReqRes 用户资源的基础功能（列表、详情、创建、更新、删除）符合接口约定。
2. 验证登录、注册接口的正常路径与缺少密码的异常路径。
3. 验证未知资源返回 404，且响应为 JSON。
4. 用 JSON Schema 校验核心响应结构，防止字段类型或必填字段回归。
5. 形成可重复执行、可报告、可在 CI 中运行的独立接口测试框架。
6. 增加低并发、短时的性能冒烟；公网不稳定时保留真实 429 记录，并提供本地 stub 可重复基线。

## 2. 范围

### 包含

- `GET /users?page=2`：用户列表、分页结构、用户字段。
- `GET /users/2`：单个用户详情。
- `POST /users`：创建用户（模拟）。
- `PUT /users/2`：整体更新（模拟）。
- `PATCH /users/2`：部分更新（模拟）。
- `DELETE /users/2`：删除（模拟，返回 204）。
- `POST /login`：登录成功、缺少密码。
- `POST /register`：注册成功、缺少密码。
- `GET /users/23`、`GET /unknown/23`：404 负向。
- UI 冒烟（附加，不计入 12 个 API 用例）：Playwright 对 SauceDemo 做 6 条主路径冒烟（登录成功 / 锁定用户 / 错误密码 / 加购 / 价格排序 / 退出）；
- 性能冒烟（附加，不计入 12 个 API 用例）：Locust 对列表、详情、预期 404、登录做 5 用户/20 秒只读+登录冒烟；GitHub Actions `perf-tests.yml` 在 `perf/**` 路径触发（也可手动），run `50448487104` **success**；
  公网实测触发 429 并保留记录；本地 ReqRes 兼容 stub 做可重复基线。

### 不包含

- 视觉回归、多浏览器矩阵、移动端适配；UI 只做 SauceDemo 主路径冒烟。
- 高并发压力、长时间稳定性、容量规划（只做低并发性能冒烟）。
- 真实数据库持久化与事务。
- 完整权限体系、Token 刷新、越权访问（ReqRes 共享 demo 的行为有限）。
- 其他非 `/users`、`/login`、`/register` 的 ReqRes 端点。

## 3. 测试环境

| 项 | 值 |
|---|---|
| 被测地址 | `https://reqres.in/api`（可通过 `REQRES_BASE_URL` 覆盖） |
| 运行环境 | Python 3.12；pytest 8+；httpx；jsonschema |
| 测试数据 | 静态演示数据 + 每次创建时随机生成的用户名 |
| 认证 | 登录/注册使用 ReqRes 文档中的演示账号；如需高额度可配置 `REQRES_API_KEY` |
| 超时 | 默认 20 秒（可通过 `REQRES_TIMEOUT` 覆盖） |
| 性能环境 | Python 3.12 + Locust 2.48.0；本地 ReqRes 兼容 stub（`perf/mock_server.py`）；公网 ReqRes 只做低负载探测 |

## 4. 测试策略

| 测试类型 | 目的 | 用例 |
|---|---|---|
| 冒烟 | 确认核心接口可达、响应结构基本正确 | 列表、详情、登录成功 |
| 功能 | 验证 CRUD 状态码与响应字段回显 | 创建、PUT、PATCH、删除、注册 |
| 负向 | 验证异常输入/未知资源 | 登录缺密码、注册缺密码、404 |
| 契约 | 校验核心响应 JSON Schema | 覆盖列表、详情、创建、更新、登录、注册 |
| 性能冒烟（附加） | 低并发/短时下测量响应时间与错误率 | 5 用户/20 秒；本地 stub 基线 61 请求、0 错误、p50 1ms、p95 2ms；公网 5 用户触发 429 |
| UI 冒烟（附加） | 用真实浏览器验证 SauceDemo 主路径 | 6 条：登录成功/锁定用户/错误密码/加购/价格升序/退出；Playwright + 本机 Edge，6 passed |

### 测试数据

- 创建用户时用 `qa-user-<8位随机>` 作为 name，避免固定值；
- 更新/删除使用 ReqRes 文档中的示例用户 `2`；
- ReqRes 是模拟服务，不持久化，所以不依赖测试执行顺序，也无需清理。

### 断言原则

- 先断言 HTTP 状态码和 `Content-Type`；
- 再断言响应 JSON 字段和业务回显值；
- 用 JSON Schema 检查字段类型/必填；
- 负向用例只断言稳定契约（状态码、错误信息、JSON 类型），不绑定无关元数据。

## 5. 用例清单

| 用例 ID | 模块 | 场景 | 预期 |
|---|---|---|---|
| SMK-01 | 冒烟 | 用户列表第 2 页 | 200；分页字段合法；用户 id 不重复 |
| SMK-02 | 冒烟 | 查询用户 2 | 200；id=2；用户 Schema |
| SMK-03 | 冒烟 | 登录成功 | 200；token 非空 |
| USR-01 | 用户 | 创建用户 | 201；name/job 回显；返回 id 和 createdAt |
| USR-02 | 用户 | PUT 更新用户 2 | 200；name/job 回显；返回 updatedAt |
| USR-03 | 用户 | PATCH 更新用户 2 的 job | 200；job 回显；返回 updatedAt |
| USR-04 | 用户 | 删除用户 2 | 204；响应体为空 |
| AUT-01 | 鉴权 | 登录缺密码 | 400；error=Missing password |
| AUT-02 | 鉴权 | 注册成功 | 200；id>0；token 非空 |
| AUT-03 | 鉴权 | 注册缺密码 | 400；error=Missing password |
| NEG-01 | 负向 | 用户 23 不存在 | 404；JSON 响应 |
| NEG-02 | 负向 | 资源 23 不存在 | 404；JSON 响应 |

### 5.1 UI 冒烟（附加，不计入 12 个 API 用例）

- 工具：Playwright 1.66；本地用本机 Edge channel（`UI_CHANNEL=msedge`），GitHub Actions `ui-tests.yml`（`ui/**` 路径触发+手动）用 Chromium。
- 被测站：SauceDemo（`https://www.saucedemo.com`，公开演示站）。
- 用例：登录成功、锁定用户、错误密码、加购 → 购物车、价格升序、退出，共 6 条；只读 + 本地购物车操作。
- 结果：本地 **6/6 passed**；GitHub Actions `ui-tests.yml` run `50448405051` **success**（Chromium）；报告 `ui/report.html`、截图 `ui/results/ui-smoke-20261218/inventory.png`。
- 边界：只覆盖 SauceDemo 主路径，不做视觉回归/多浏览器矩阵；站点偶发 `ERR_CONNECTION_RESET`，fixture 导航重试最多 3 次，仍可能受外部可用性影响。

### 5.2 性能冒烟（附加，不计入 12 个 API 用例）

- 工具：Locust 2.48.0；任务见 `perf/locustfile.py`，本地 stub 见 `perf/mock_server.py`。
- 负载：5 用户、每秒拉起 1 个、运行 20 秒；只发 GET + 登录 POST，不写数据。
- 任务：`GET /users?page=2`（权重 5）、`GET /users/2`（3）、`GET /users/23` 预期 404（2）、`POST /login`（2）。
- 结果记录：`perf/README.md`、`perf/results/` 下 CSV/summary/console。
- **公网实测**：5 用户/20 秒，43 请求中 41 个失败（全部 429，错误率 95.35%），p50 430ms / p95 1,400ms；
  429 主导，**不可当 ReqRes 性能结论**；未继续重试压测。
- **本地基线**：同参数对本地 ReqRes 兼容 stub，61 请求、0 失败、错误率 0.00%、p50 1ms / p95 2ms、3.18 req/s；
  只衡量 Locust harness / 本地接口基线，不代表公网容量。
- 运行命令：
  ```bash
  python -m pip install -r requirements-perf.txt
  python perf/run_perf.py --target local --users 5 --spawn-rate 1 --run-time 20s \
    --output-prefix perf/results/local-5u20s
  ```

## 6. 准入 / 准出

**准入**：可访问 ReqRes、依赖安装完成、`pytest.ini` 标记可识别。

**准出**：

- 12 个 API 用例全部通过；
- 6 个 UI 冒烟用例通过（SauceDemo；外部站偶发连接重置时记录为环境问题，导航重试 3 次）；
- HTML 报告生成；
- 无未处理异常；
- 对公共 demo 额度/网络波动、SauceDemo 外部可用性有明确记录（失败时能区分业务断言失败与目标不可用）。

## 7. 风险与应对

| 风险 | 影响 | 应对 |
|---|---|---|
| 公共共享 demo 有每日额度 | 大量运行后可能返回 429 | 推荐配置免费 `REQRES_API_KEY`；本作品只发送 12 个请求/轮 |
| ReqRes 是外部服务 | 网络不可达、延迟高 | 超时 20s；可在 CI/本地设置环境变量；不作为主项目的依赖 |
| ReqRes 模拟数据会变 | 用例断言过死可能误报 | 对分页/用户字段做结构与一致性断言，不依赖固定总数 |
| 模拟 API 不持久化 | 无法验证真正写入数据库 | 明确测试范围；不以持久化行为作为断言 |
| 公开 API 认证策略变化 | 共享 demo 可能要求 API Key | 客户端已支持 `x-api-key`，配置环境变量即可 |
| 公网 demo 限流 | 5 用户/20 秒即触发 429；性能数字失真、可能消耗额度 | 停止重试；记录 429 证据；默认用本地 stub；公网只做有额度时的低负载探测 |
| 本地 stub 与公网差异 | 本地 p95 极低，不代表 ReqRes 性能 | 报告分开写“本地 harness 基线”和“公网 429 观察”，不混为同一结论 |
| SauceDemo 外部站波动/改版 | 偶发 ERR_CONNECTION_RESET 或选择器失效导致 UI 冒烟失败 | 导航重试 3 次；只断言稳定业务文案；失败时区分外部不可用与真实回归 |
| UI 覆盖面有限 | 只测 SauceDemo 主路径，不能当全站 UI 质量 | 明确边界：不做视觉回归、多浏览器矩阵、移动端 |

## 8. 交付物

- `tests/`：12 个自动化用例；
- `api/`：客户端封装与 JSON Schema；
- `perf/`：Locust 脚本、本地 stub、运行器、性能 README 与结果 CSV；
- `ui/`：Playwright + SauceDemo 的 6 条 UI 冒烟、`ui/report.html`、截图；
- `requirements-perf.txt` / `requirements-ui.txt`：独立性能 / UI 依赖；
- `pytest.ini`：标记与默认参数；
- `report.html` / `ui/report.html`：API / UI 执行报告；
- `.github/workflows/api-tests.yml`：原有 API CI（未改动）；
- `.github/workflows/perf-tests.yml`：手动性能冒烟（默认本地 stub）；
- `.github/workflows/ui-tests.yml`：UI 冒烟（SauceDemo + Chromium，`ui/**` 路径触发+手动，run `50448405051` success）；
- `README.md`：运行方式、结构、性能/UI 结果、限制和面试讲法。
