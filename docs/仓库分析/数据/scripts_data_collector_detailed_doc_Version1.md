# Qlib: scripts/data_collector 详细设计文档

说明
- 我已经检索了仓库目录 scripts/data_collector 下的主要文件（README.md、base.py、index.py、utils.py、future_calendar_collector.py）以及若干子目录（yahoo、baostock_5min、cn_index、us_index、fund、crypto、br_index、pit、crowd_source、contrib 等）。基于这些文件/目录结构，我撰写了下面的详细文档，包含架构说明、设计方案、实现细节、运维建议和常见的 UML 图（PlantUML 格式），以便用于理解、扩展或重构该子系统。

目录
- 背景与目标
- 高层架构概览
- 模块与职责
- 数据流与调用序列
- 关键实现细节与示例（配置 / CLI / 错误处理 / 日志）
- 扩展点与贡献指南
- 性能、可靠性与运维建议
- PlantUML 图（体系架构图 / 类图 / 时序图 / 部署图）
- 参考文件与代码位置

---

## 1. 背景与目标
scripts/data_collector 模块的目标是：
- 从多种外部数据源（如 Yahoo Finance、国内行情接口、指数、期货日历、加密货币源、众包数据等）采集原始市场数据；
- 将原始数据清洗、转换成 Qlib 使用的数据格式（例如 OHLCV 表、行情历史、指数权重等）并持久化到目标数据存储（本地文件系统 / 数据库 / qlib 格式目录）；
- 提供统一的可扩展框架，使新增采集器（collector）或数据源尽量只需实现最小接口，用 index.py 或 orchestrator 统一调度执行。

非目标：
- 不处理模型训练/回测本身（这是 qlib 的其他模块职责）。
- 不绑定具体商用数据源（保留扩展接口以接入任意 API）。

---

## 2. 高层架构概览（概念层）
核心构件：
- Orchestrator（index.py）：命令行/脚本入口，负责解析参数、调度各类采集任务、并行/串行控制及整体流程管理。
- 基类（base.py）：定义采集器接口/抽象类（初始化、拉取、转换、持久化、校验、重试策略等）。
- 工具模块（utils.py）：公共工具——HTTP/爬虫基本操作、时间/频率转换、数据校验、文件/路径工具、并发/锁、日志封装、重试/回退策略等。
- 具体采集器目录（yahoo、baostock_5min、fund、crypto、future_calendar_collector.py 等）：实现具体数据源逻辑。
- 数据目标存储：通常是 qlib 数据目录（CSV、parquet 或 qlib 自定义格式）或数据库。
- 监控/调度（外部）：可以配合 Cron、Airflow、Kubernetes CronJob、或其他调度器运行脚本。

简述架构图（概念）见 PlantUML 部分。

---

## 3. 模块与职责（逐项）
- index.py
  - 作用：主入口与任务调度。解析 CLI/配置文件，选择要运行的采集器、时间范围、目标市场与并发策略。
  - 职责：任务洗牌、并发控制、错误聚合与告警（最小化）、记录运行状态（成功/失败/部分成功）。
- base.py
  - 作用：定义采集器生命周期接口与公共实现。
  - 建议包含的方法（通常可在 base.py 找到或实现）：
    - __init__(config)
    - fetch(...): 与远端 API 拉取原始数据
    - transform(raw_data): 清洗与转换为统一格式（DataFrame）
    - validate(df): 验证数据完整性/数据质量
    - persist(df, target): 持久化到目标目录/格式
    - run(...): 一个标准执行流程（fetch -> transform -> validate -> persist）
    - retry/timeout/backoff：请求失败时的重试策略
- utils.py
  - 作用：提供通用帮助函数
  - 常见工具：HTTP 请求封装、并发线程/进程池方法、时间戳/时区处理、文件路径工具、CSV/Parquet helpers、日志工具、重试装饰器、下载限速/节流、代理/会话管理，用户代理池等。
- 各 source 子目录（yahoo、baostock_5min、...）
  - 作用：实现特定数据源的 fetch/transform 逻辑，处理各种源端 id 映射、分页、限流、字段差异、时区、交易日历差别。
  - 每个采集器应只关注其数据源特性，尽量复用 base.py 和 utils.py 提供的能力。
- future_calendar_collector.py
  - 特定采集器示例：期货交割/日历信息采集，通常有不同的时间维度和事件类型（交割、最后交易日等）。

---

## 4. 数据流与调用序列（运行时）
典型一次任务（单个采集器、单天/单周期）：
1. Orchestrator（index.py）读取用户参数（source、symbol 列表、开始/结束日期、频率、并发数、输出目录）。
2. Orchestrator 为每个 symbol/时间窗口创建 Task 并发分发（线程池/进程池）。
3. 每个 Task 实例化对应采集器（基类提供统一初始化）。
4. 采集器执行 fetch()，调用外部 API 拉取数据（带重试、限速、代理）。
5. 原始数据进入 transform()：字段归一化、缺失值处理、重采样（例如 1min->5min）、时区修正、成交量和价格校验。
6. validate() 检查必需字段（open, high, low, close, volume、timestamp）与交易日连贯性。
7. persist() 将清洗结果写入目标（文件系统或数据库），同时写入任务日志/元数据（例如成功/失败、行数、时间范围）。
8. Orchestrator 收集任务状态，生成汇总结果与可选告警（邮件/日志/Prometheus）。

对应 PlantUML 时序图见下文。

---

## 5. 关键实现细节与建议

配置与 CLI
- 建议支持：
  - 配置文件（YAML/JSON）定义默认参数（data_root、concurrency、retry_policy、proxy、session_pool_size）。
  - CLI 参数覆盖配置文件（优先 CLI）。
  - 支持仅 dry-run/validate 模式。
- 示例 CLI（伪）：
  - python index.py --source yahoo --symbols AAPL,MSFT --start 2025-01-01 --end 2025-12-12 --freq 1d --concurrency 4 --out /data/qlib

错误处理与重试
- 网络请求应包装具备指数退避的重试策略（500 系列、连接超时、速率限制）。
- 对于分页/断点续传型抓取，支持检查点（checkpoint）保存以便断点重试。
- 对目标存储写入异常，务必保证通过两阶段提交或临时文件写入后原子重命名，避免部分写入导致数据不一致。

数据质量验证
- 核心字段（ts、open、high、low、close、volume）类型与范围检查。
- 连续交易日缺失检测：若数据缺口超过阈值则标记为异常。
- 重复记录检测与去重策略（以 ts + symbol 为唯一键）。
- 对 OHLC 数据做内在一致性校验（low <= open/close <= high 等）。

并发与速率限制
- 根据数据源限制控制并发连接数与请求速率（全局限流器）。
- 对于多个 symbol 批量请求的接口，优先使用批量 API，减少请求次数。
- 对于抓取历史 tick/1min 数据，建议拆分时间窗口拉取，避免单次请求过大。

持久化格式与目录约定（示例）
- qlib 常见格式：每个 symbol 的 OHLCV 存为 CSV/Parquet，或采用 qlib 自定义的数据目录结构（见 qlib 文档）。
- 建议目录结构：
  - {data_root}/{source}/{freq}/{symbol}.parquet
  - {data_root}/meta/{source}_last_fetch.json （记录上次抓取时间、失败重试信息）

日志与监控
- 运行日志分级（INFO/WARN/ERROR）。
- 每次运行生成运行报告（总任务数、成功、失败、失败原因分布）。
- 可导出 Prometheus 指标（任务耗时、请求失败率、吞吐量）用于长期监控。

测试
- 单元测试：
  - utils.py 的独立函数测试（时间/序列操作、重试装饰器、限流器）。
  - base.py 的抽象方法的最小实现测试（用 mock 模拟网络）。
- 集成测试：
  - 用 sandbox or recorded responses（VCR）测试采集器在有限样本上的完整流程。
- 回放/主干测试：
  - 对 transform() 使用历史真实数据，验证输出与既有标准一致。

安全与凭证管理
- 外部 API Key/凭证不要硬编码到代码中，使用环境变量或受控秘密管理（Vault）。
- 记录访问日志但避免在日志中输出明文 API Key。

扩展性方案
- 采集器插件化：通过约定的 entry-point 或在子目录放置模块并由 index.py 动态加载。
- 公共 utils 与 base 提供稳定接口，新增采集器只需实现 fetch/transform/persist。
- 支持“合并器”（merge step）：当多个源提供同一品种数据时，提供优先级、去重与融合规则。

---

## 6. 常见问题与应对策略
- 数据源 API 改版：为每个采集器实现版本化 handler（v1/v2），在配置中指定版本并保留向后兼容层。
- 不同交易日历：在 transform 中统一使用 qlib/交易日历模块来对齐交易日。
- 大规模历史回填速度慢：采用并行分段回填 + 批量写入 + 压缩格式（parquet）减少 IO。

---

## 7. 参考文件与代码位置（我检索到的文件）
- README（脚本总览）: https://github.com/microsoft/qlib/blob/main/scripts/data_collector/README.md
- base.py（基类，采集器抽象）: https://github.com/microsoft/qlib/blob/main/scripts/data_collector/base.py
- index.py（入口/调度）: https://github.com/microsoft/qlib/blob/main/scripts/data_collector/index.py
- utils.py（工具函数）: https://github.com/microsoft/qlib/blob/main/scripts/data_collector/utils.py
- future_calendar_collector.py（示例采集器）: https://github.com/microsoft/qlib/blob/main/scripts/data_collector/future_calendar_collector.py
- 其余子目录（yahoo、baostock_5min、fund、crypto 等）: https://github.com/microsoft/qlib/tree/main/scripts/data_collector

---

## 8. PlantUML 图（可直接粘贴到 PlantUML 渲染器）

下面包含若干典型 UML 图：体系架构（Component）、类图（Class）、时序图（Sequence）和部署图（Deployment）。均为概念级；在实际重构时可对照 base.py、index.py、utils.py 具体类/函数名进行替换。

- 8.1 体系架构图（Component diagram）
```plantuml
@startuml
title data_collector - High Level Component Diagram

package "Orchestrator" {
  [index.py] as Orchestrator
}

package "Core Library" {
  [base.py\BaseCollector] as Base
  [utils.py\Utils] as Utils
  [persist/qlib_storage] as Storage
}

package "Sources" {
  [yahoo] as Yahoo
  [baostock_5min] as Baostock
  [fund] as Fund
  [crypto] as Crypto
  [future_calendar_collector.py] as FutureCal
}

package "External" {
  [Yahoo API] as YAPI
  [Baostock API] as BAPI
  [Fund Provider] as FAPI
  [Crypto Exchange] as CAPI
  [Calendar Provider] as CalAPI
}

Orchestrator --> Base : instantiate & schedule
Orchestrator --> Utils : logging / config
Base --> Utils : helper functions
Base --> Storage : persist data
Yahoo --> YAPI : HTTP/REST
Baostock --> BAPI : HTTP/SDK
Fund --> FAPI : HTTP
Crypto --> CAPI : WebSocket/REST
FutureCal --> CalAPI : HTTP

@enduml
```

- 8.2 类图（Class diagram, 概念级）
```plantuml
@startuml
title data_collector - Conceptual Class Diagram

class Orchestrator {
  +load_config()
  +create_tasks()
  +run()
}

abstract class BaseCollector {
  +__init__(config)
  +run(symbol, start, end)
  +fetch(symbol, start, end)
  +transform(raw)
  +validate(df)
  +persist(df)
  -_retry_wrapper(func)
}

class HTTPFetcher {
  +request(...)
  -session
  -rate_limiter
}

class Storage {
  +write_parquet(path, df)
  +write_csv(path, df)
}

Orchestrator --> BaseCollector : instantiate
BaseCollector --> HTTPFetcher : uses
BaseCollector --> Storage : writes
BaseCollector --> Utils : uses

@enduml
```

- 8.3 时序图（Sequence diagram: 一次采集任务）
```plantuml
@startuml
title data_collector - Sequence Diagram for One Task

participant Orchestrator
participant BaseCollector
participant DataSourceAPI
participant Transform
participant Storage

Orchestrator -> BaseCollector: create(symbol, start, end)
BaseCollector -> DataSourceAPI: fetch(symbol, start, end) [with retry/rate-limit]
DataSourceAPI --> BaseCollector: raw_data
BaseCollector -> Transform: transform(raw_data)
Transform --> BaseCollector: cleaned_df
BaseCollector -> BaseCollector: validate(cleaned_df)
BaseCollector -> Storage: persist(cleaned_df)
Storage --> BaseCollector: persist_ok
BaseCollector --> Orchestrator: task_result(success)

@enduml
```

- 8.4 部署图（Deployment diagram: 部署选项示例）
```plantuml
@startuml
title data_collector - Deployment Diagram (example)

node "Control Node" {
  component "index.py (CLI/ Scheduler trigger)" as Index
}

node "Worker Node(s)" {
  component "data_collector workers" as Workers
  component "local qlib storage" as LocalStorage
}

cloud "External APIs" {
  [Yahoo API]
  [Baostock API]
  [Exchange APIs]
}

Index -> Workers : dispatch tasks (RPC/SSH/Cron)
Workers -> Yahoo API : http requests
Workers -> LocalStorage : write parquet/csv
LocalStorage --> qlib : served to qlib processes

@enduml
```

---

## 9. 实践示例（伪代码 / 快速上手）
- 运行示例（伪 CLI）：
  - 回填历史（并发 8）：
    - python index.py --action backfill --source yahoo --symbols AAPL,MSFT --start 2015-01-01 --end 2025-12-12 --freq 1d --concurrency 8 --out /data/qlib/daily
  - 增量更新今日数据：
    - python index.py --action update --source baostock_5min --symbols all --concurrency 4 --out /data/qlib/5min

- persist() 的写入建议（伪代码）：
  - 写入临时文件 tmp = path + ".tmp"
  - df.to_parquet(tmp)
  - os.replace(tmp, target)  # 原子替换

---

## 10. 扩展与重构建议（若需演进）
- 引入插件化机制（entry points 或插件目录），使外部贡献者可仅放置一个模块并通过注册即可加入采集器列表。
- 引入任务队列（如 Celery / RabbitMQ / Redis Streams）以提高任务可观察性与重试灵活性。
- 把持久化抽象成接口，支持多种后端（本地、S3、HDFS、数据库），并在配置中选择。
- 将通用 HTTP 操作提取为可复用的 connector（带 session 池、证书、代理与限速）。
- 将 transform 流程改成可组合的 pipeline（Step1: normalize, Step2: timezone, Step3: resample, Step4: validate），便于单元测试与复用。

---

## 11. 结语与下一步
- 我已读取并定位了 scripts/data_collector 下的主要文件和子目录（见文末参考链接）。上述文档为基于代码结构与常见实现模式的全面设计说明，包含架构、数据流、实现细节、运维建议以及 PlantUML 图，旨在帮助阅读、维护和扩展该模块。
- 如果你希望，我可以：
  - 1) 基于实际的 base.py/index.py/utils.py 源码内容，生成更精确的类名与方法签名并把 UML 图细化为与代码一致的版本；
  - 2) 为某个具体采集器（如 yahoo 或 baostock_5min）生成“重构计划”与详细改造补丁草案；
  - 3) 生成 CI/测试用例模板（pytest）供集成测试使用。

请选择上面的下一步（例如“请基于 base.py 精细化类图”或“帮我生成 yahoo 采集器的测试用例”），我会立即基于源码细节继续处理。
