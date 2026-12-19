# 性能测试（Locust 低并发冒烟）

本目录是 `reqres-api-tests` 的性能测试扩展，**不改变原有 12 个 API 功能用例**。

## 1. 目标与边界

- **目标**：用一个可重复的 Locust 脚本，对 ReqRes 风格接口做“低并发、短时”的性能冒烟，
  记录 p50 / p95、错误率、RPS 和请求分布。
- **不做**：高并发压测、长时间稳定性、容量规划、写接口压测、生产性能承诺。
- **只读安全**：Locust 只发 GET 和登录 POST；不创建/修改/删除 ReqRes 数据。
- **低负载**：默认 5 个用户、每秒拉起 1 个、运行 20 秒；不要随意放大参数。

## 2. 真实运行结果（2026-12-18）

### 2.1 公网 ReqRes 运行：触发 429，不能作为性能结论

命令：

```bash
python -m locust -f perf/locustfile.py --headless -u 5 -r 1 -t 20s \
  --only-summary --exit-code-on-error 1 \
  --csv=perf/results/reqres-perf-20261218 \
  --html=perf/results/reqres-perf-20261218.html
```

结果（原始文件见 `perf/results/public-demo-429-20261218/`）：

| 指标 | 数值 |
|---|---|
| 并发 / 时长 | 5 用户 / 20 秒 |
| 总请求 | 43 |
| 失败 | 41 |
| 错误率 | **95.35%**（全部为 `429 Too Many Requests`） |
| p50 / p95 | 430 ms / 1,400 ms（**429 响应主导，不代表 ReqRes 正常性能**） |
| 现象 | 第 1 次/第 2 次成功之后很快开始 429；预期 404 请求也收到了 429 |

**结论**：ReqRes 公共共享 demo 在本次 5 用户负载下触发了限流，**不适合做性能基线**。
上面的 p50/p95 只能说明“被限流时响应多快”，不能写成 ReqRes 服务性能结论。
为了避免继续消耗共享额度，本次没有反复重试公网压测。

### 2.2 本地 ReqRes 兼容 stub：可重复的性能基线

公网 demo 不稳定，因此提供了 `perf/mock_server.py`：一个只用于性能测试的最小
ReqRes 兼容 stub（`/api/users?page=2`、`/api/users/2`、`/api/users/23`、`/api/login`）。
它**不是** ReqRes 的替代品；结果衡量的是“Locust 测试装置 + 最小接口处理”的基线，
用来说明测试脚本可重复运行，而不是公网 API 容量。

实际运行命令：

```bash
python perf/run_perf.py --target local --users 5 --spawn-rate 1 \
  --run-time 20s --output-prefix perf/results/local-5u20s-20261218
```

结果（原始文件见 `perf/results/local-5u20s-20261218/`）：

| 指标 | 数值 |
|---|---|
| 目标 | 本地 stub `http://127.0.0.1:<随机端口>/api` |
| Locust / Python | Locust 2.48.0 / Python 3.12.3 |
| 并发 / 时长 | 5 用户 / 20 秒；每秒拉起 1 个 |
| 总请求 | 61 |
| 失败 | 0 |
| 错误率 | **0.00%** |
| p50 / p95 / avg | **1 ms / 2 ms / 1 ms** |
| 吞吐 | **3.18 req/s** |
| 请求分布 | GET /users?page=2：25；GET /users/2：17；GET /users/23（预期 404）：10；POST /login：9 |

请求分布和错误率来自 `_stats.csv` / `_failures.csv`；404 在脚本中按预期结果标记为成功，
不计入错误率。

## 3. 文件与命令

```text
perf/
├── locustfile.py          # Locust 用户与任务：列表/详情/404/登录
├── mock_server.py         # 本地 ReqRes 兼容 stub（仅用于可重复性能基线）
├── run_perf.py            # 启动 stub、执行 Locust、写 summary/CSV
├── README.md
└── results/
    ├── public-demo-429-20261218/   # 公网 429 真实运行证据
    └── local-5u20s-20261218/       # 本地 stub 可重复基线
```

安装与运行：

```bash
python -m pip install -r requirements-perf.txt

# 推荐：本地 stub，稳定、不消耗 ReqRes 共享额度
python perf/run_perf.py --target local --users 5 --spawn-rate 1 \
  --run-time 20s --output-prefix perf/results/local-5u20s

# 可选：公网 ReqRes；只有确认额度/API Key 时才运行，保持 users <= 5
# export REQRES_API_KEY=your-free-key
python perf/run_perf.py --target public --users 5 --spawn-rate 1 \
  --run-time 20s --output-prefix perf/results/public-5u20s
```

公网失败时的原始证据（保留）：`perf/results/public-demo-429-20261218/reqres-perf-20261218_console.txt`
以及 `_stats.csv`、`_failures.csv`。

## 4. CI 影响

- 原有 `.github/workflows/api-tests.yml` **未修改**：仍运行原 12 个 API 用例，语义不变。
- 新增 `.github/workflows/perf-tests.yml`：`perf/**` 等路径变动时自动跑（也保留 `workflow_dispatch` 手动触发），默认跑
  **本地 stub**，不消耗 ReqRes 共享额度；上传 `perf/results/` 产物。GitHub Actions run `50448487104` **success**；
  首次 run `50448405008` 因 push 触发时 `inputs` 为空失败，已在 `c469f0d` 给默认值修复。
- 未把公网性能跑测放进 push CI，避免 429 让构建不稳定、也避免反复消耗公共额度。

## 5. 风险与限制

1. ReqRes 公共 demo 有限流；5 用户短时就能触发 429，因此不能把公网 429 结果当性能结论。
2. 本地 stub 不是 ReqRes：它只用于验证 Locust harness 和本地基线；p95 2ms 不代表 ReqRes 延迟。
3. Locust 的 p50/p95 是“近似分位数”，基于 20 秒短时样本，统计意义有限，仅作冒烟。
4. UI 冒烟已另行补充（`ui/`，SauceDemo 6 条；Playwright + Edge/Chromium；见 README 与测试计划）；当前 12 个 API 用例保持不变。
5. 公网可用时，建议先申请免费 ReqRes API Key，并保持低并发、短时；不要对公开 demo 做持续压测。
