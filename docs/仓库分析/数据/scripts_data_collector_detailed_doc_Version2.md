# Qlib: scripts/data_collector - 数据源扩展指南（补充：qmt / tushare / akshare 等）

本节为补充内容，面向开发人员与贡献者，介绍如何将新的市场数据源（以 qmt、tushare、akshare 为例）作为采集器插件接入 scripts/data_collector 框架，包括认证、限流、分页、符号映射、数据转换、持久化与测试等要点，并给出示例骨架代码与 PlantUML 图以便快速实现与验证。

重要片段（需始终展示）
```markdown
  - 1) 基于实际的 base.py/index.py/utils.py 源码内容，生成更精确的类名与方法签名并把 UML 图细化为与代码一致的版本；
  - 2) 为某个具体采集器（如 yahoo 或 baostock_5min）生成“重构计划”与详细改造补丁草案；
```

目录
- 概览与设计约定
- 接入通用步骤（Connector/Collector 模板）
- 认证与凭证管理
- 限流、重试与断点续传
- 符号与市场映射（symbol mapping）
- 数据一致性与转换规则（常见字段映射）
- 示例实现骨架（qmt / tushare / akshare）
- 测试、录制与 CI 建议
- PlantUML（类图 / 时序图 / 组件图）
- 常见问题与调优建议

---

## 概览与设计约定
扩展一个数据源的目标：
- 最小改动下快速将外部源的数据纳入 qlib 数据目录。
- 遵循现有 base.py 的接口（fetch -> transform -> validate -> persist）。
- 将与外部 API 交互的逻辑封装到 Connector/Client 层；将业务级数据清洗放在 Collector 层。
- 所有敏感凭证通过环境变量或密钥管理系统注入，不写入仓库。

约定（示例）
- 新采集器应位于 scripts/data_collector/<source_name>/ 下，模块名如 collector.py。
- 主类命名如 <SourceName>Collector，继承 BaseCollector。
- 若需要第三方 SDK（tushare/akshare/qmt），在 contrib/requirements 或 CI 中声明可选依赖。

---

## 接入通用步骤（Connector/Collector 模板）
1. 准备环境：安装第三方库（见下方示例）。
2. 在子目录中创建 collector.py，实现类：
   - class SourceCollector(BaseCollector):
       - fetch(symbol, start, end, freq)
       - transform(raw)
       - validate(df)
       - persist(df, target_path)
3. 在 index.py 的采集器注册点或动态插件加载目录中添加该采集器，保证 CLI 能识别 source 名称。
4. 编写单元测试（mock 网络），并在 CI 中添加可选运行项（例如带网络访问的“integration”标签）。
5. 提交 PR 并在 README 中记录配置与依赖。

示例最小骨架（伪代码）
```python
# scripts/data_collector/<source>/collector.py
from scripts.data_collector.base import BaseCollector

class SourceCollector(BaseCollector):
    def fetch(self, symbol, start, end, freq):
        # 调用 Connector/SDK 拉取数据
        pass

    def transform(self, raw):
        # 转换为统一 DataFrame：ts, open, high, low, close, volume
        pass

    def validate(self, df):
        # 检查字段、缺失、重复
        pass

    def persist(self, df, target):
        # 写入 parquet/csv，注意临时文件与原子替换
        pass
```

---

## 认证与凭证管理
- Tushare：需要 TUSHARE_TOKEN（请使用环境变量 TUSHARE_TOKEN）。
- Akshare：绝大多数接口无需认证，但部分私有数据或高频 API 可能需要代理或 token。
- QMT（如果为私有 SDK）需参考 QMT 的文档，通常为用户名/密码或 token，建议放在环境变量或 secret manager 中。

常见做法：
- 不要在代码或日志中打印凭证。
- 在 Collector 初始化阶段读取凭证，并用最小权限原则配置：若接口支持使用只读 key，请优先使用只读 key。
- 在 CI 测试中使用 mock 或使用受限的测试账号，不在公开 CI 日志中泄露密钥。

环境变量示例
- export TUSHARE_TOKEN="xxxx"
- export QMT_API_KEY="xxxx"
- export AKSHARE_PROXY="http://proxy:port"  # 如果需要

---

## 限流、重试与断点续传
- 全局限流：在 utils.py 提供的限流器上注册各采集器的并发配额，避免单源被封禁。
- 重试策略：使用指数退避 + 最大重试次数。对于 429（速率限制）或 5xx 错误，触发 backoff；对于 4xx（除 429）通常视为不可重试错误。
- 分段拉取：历史数据按时间窗口拆分（例如按月或按周），抓取每个窗口并在每个窗口结束后持久化并记录 checkpoint。
- Checkpoint：维护 {data_root}/meta/{source}/{symbol}_checkpoint.json，记录已完成的时间段，方便断点续传。

示例重试（基于 tenacity 的伪代码）
```python
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

@retry(wait=wait_exponential(multiplier=1, min=2, max=60), stop=stop_after_attempt(5),
       retry=retry_if_exception_type((TransientNetworkError, RateLimitError)))
def _api_call(...):
    ...
```

---

## 符号与市场映射（symbol mapping）
- 统一内部 symbol 格式（例如 qlib 中常见的 "SHA:600519" / "NASDAQ:AAPL"），在 Collector 层负责从源端 symbol 到 qlib symbol 的映射。
- 建议提供一个映射表文件（CSV/JSON）放置于 meta/ 目录，包含：
  - source_symbol, qlib_symbol, exchange, market, notes
- 当数据源返回不同的 symbol 表示（如仅代码、或带后缀）时，提供 normalize_symbol(utils) 函数。
- 对于缺失映射的 symbol，日志记录并跳过或按规则尝试推断（例如根据代码长度推断交易所）。

示例映射条目（CSV）
symbol_source, symbol_qlib, exchange
000001, SHA:000001, SHA
AAPL, NASDAQ:AAPL, NASDAQ

---

## 数据一致性与转换规则（常见字段映射）
目标格式（必须）：
- timestamp（ts）: UTC 或 使用 qlib 约定的时区（通常交易日历本地时区）
- open, high, low, close, volume（数值类型）
- optional: amount, turnover, open_interest（期货）

转换要点：
- 时间对齐：API 返回本地时区时转换为 qlib 所需时区或直接存储为 UTC（并记录 tz）。
- 重采样：若源为 1m 但目标需 5m，建议在 transform 中以 OHLCV 聚合并保留 volume 合计。
- 缺失值策略：对 non-trading period、晚间盘等使用 NA，不随意填充价格；但对连续缺失天数多于阈值标为异常。
- 分红/拆股：若需要后复权，请在 transform 中以明确函数处理，或作为另一个独立步骤（adjust）。

---

## 示例实现骨架（qmt / tushare / akshare）

下面给出每个数据源的实现要点与最小示例代码（骨架），示例展示如何调用外部 SDK，返回统一 DataFrame 并调用 persist。

注意：示例为简化骨架，实际需参照 base.py 的接口签名与 utils 中的工具函数改写。

1) TushareCollector（适合中国 A 股、指数、期货等）
- 依赖：tushare
- 特点：API 限速（token），历史/日线/分钟数据均支持
- API Key：通过 tushare.set_token(TOKEN)，并用 pro = tushare.pro_api()

伪代码：
```python
# scripts/data_collector/tushare/collector.py
import os
import pandas as pd
import tushare as ts
from scripts.data_collector.base import BaseCollector
from scripts.data_collector.utils import atomic_write_parquet

class TushareCollector(BaseCollector):
    def __init__(self, config):
        super().__init__(config)
        token = os.environ.get("TUSHARE_TOKEN")
        ts.set_token(token)
        self.pro = ts.pro_api()
        self.rate_limiter = self.utils.get_rate_limiter("tushare")

    def fetch(self, symbol, start, end, freq="D"):
        # 例: daily
        with self.rate_limiter:
            df = self.pro.daily(ts_code=symbol, start_date=start, end_date=end)
        return df

    def transform(self, raw):
        # map tushare fields to [ts, open, high, low, close, volume]
        df = raw.rename(columns={
            "trade_time": "ts", "open": "open", "high": "high",
            "low": "low", "close": "close", "vol": "volume"
        })
        # parse ts and sort
        df["ts"] = pd.to_datetime(df["trade_time"])
        df = df[["ts", "open", "high", "low", "close", "volume"]]
        return df

    def persist(self, df, target_path):
        atomic_write_parquet(df, target_path)
```

注意事项：
- tushare 的字段名会按接口不同而不同（例如 daily、adj_factor、vwap），请在 transform 中处理差异。
- tushare 有调用频率限制，建议在 utils 中提供 per-token 限流器。

2) AkshareCollector（适合多样化中国/海外数据）
- 依赖：akshare
- 特点：很多接口无需 token、易于抓取宏观/板块/交易数据，API 经常变动（注意兼容）。
- 方案：尽量使用 akshare 的稳定接口，写兼容层处理字段变动。

伪代码：
```python
# scripts/data_collector/akshare/collector.py
import akshare as ak
from scripts.data_collector.base import BaseCollector

class AkshareCollector(BaseCollector):
    def fetch(self, symbol, start, end, freq="D"):
        # 例如：ak.stock_zh_a_hist
        raw = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start, end_date=end)
        return raw

    def transform(self, raw):
        # akshare 返回 DataFrame 的列可能是 ['日期','开盘','收盘',...]
        df = raw.rename(columns={'日期': 'ts', '开盘': 'open', '最高': 'high', '最低': 'low', '收盘': 'close', '成交量': 'volume'})
        df['ts'] = pd.to_datetime(df['ts'])
        return df[['ts', 'open', 'high', 'low', 'close', 'volume']]

    def persist(self, df, target):
        df.to_parquet(target)
```

注意：
- akshare 的函数命名多样，需跟进库的版本与文档。
- 对于分钟级数据，akshare 有些接口不太稳定或量大，必要时使用官方/付费接口。

3) QMTCollector（示例私有/第三方 SDK）
- 依赖：qmt SDK（示意）
- 特点：通常更低延迟但受商业限制；可能提供 websocket 数据流。
- 方案：对实时流式数据使用专门 worker（WebSocket 客户端 + 缓冲批量写入）。

伪代码（REST/Batch 拉取示例）：
```python
# scripts/data_collector/qmt/collector.py
from qmt_sdk import QMTClient
from scripts.data_collector.base import BaseCollector

class QMTCollector(BaseCollector):
    def __init__(self, config):
        super().__init__(config)
        api_key = os.environ.get("QMT_API_KEY")
        self.client = QMTClient(api_key=api_key)

    def fetch(self, symbol, start, end, freq="1m"):
        # QMT SDK 返回 JSON/DF
        data = self.client.get_history(symbol, start=start, end=end, freq=freq)
        return data

    def transform(self, raw):
        # map fields accordingly
        pass

    def persist(self, df, target):
        # 如果是高频数据，考虑批量写入并压缩
        pass
```

---

## 测试、录制与 CI 建议
- 单元测试：mock API 响应（use responses 或 requests-mock），验证 transform 的边界行为（日期解析、缺失值、重复记录）。
- 集成测试：使用 VCR.py 或类似工具录制真实 API 响应并在 CI 的“integration”阶段重放；对带密钥的测试使用专用测试密钥并在 CI secrets 中注入。
- 性能测试：对历史回填进行小规模并发跑批，测量 IO、请求耗时与内存占用；在 CI 中触发基线回归检测。
- 本地回放：为生产回放提供“recordings/”目录，方便离线调试。

---

## PlantUML（扩展：Connector 与 Token 管理类图与时序图）

- Connector / Collector 类图
```plantuml
@startuml
title Connector-Collector Conceptual Class Diagram

abstract class BaseCollector {
  +run(symbol, start, end)
  +fetch(symbol, start, end)
  +transform(raw)
  +validate(df)
  +persist(df, target)
}

class Connector {
  +__init__(credentials)
  +get_history(symbol, start, end, freq)
  +stream(symbol)
}

class RateLimiter {
  +acquire()
  +release()
}

class CredentialManager {
  +get_token(source)
  +rotate_token(source)
}

BaseCollector --> Connector : uses
Connector --> RateLimiter : uses
Connector --> CredentialManager : fetch token

class TushareConnector
class AkshareConnector
class QMTConnector

Connector <|-- TushareConnector
Connector <|-- AkshareConnector
Connector <|-- QMTConnector

@enduml
```

- 时序图（包含限流与重试）
```plantuml
@startuml
title Fetch Sequence with RateLimit & Retry

participant Orchestrator
participant Collector
participant Connector
participant RateLimiter
participant ExternalAPI

Orchestrator -> Collector: start task(symbol, start, end)
Collector -> RateLimiter: acquire()
RateLimiter --> Collector: allowed
Collector -> Connector: get_history(symbol, start, end)
Connector -> ExternalAPI: http request
ExternalAPI --> Connector: response OR error(429/5xx)
alt success
  Connector --> Collector: raw_data
else transient error
  Connector -> Connector: retry with backoff
  Connector -> ExternalAPI: retried request
  ExternalAPI --> Connector: response
  Connector --> Collector: raw_data
end
Collector -> Collector: transform() -> df
Collector -> Collector: validate(df)
Collector -> Collector: persist(df)
Collector -> RateLimiter: release()
Collector --> Orchestrator: task_result

@enduml
```

---

## 常见问题与调优建议
- Q: 如何应对 API 突发改版？
  - A: 抽象出 connector 层，版本化实现（e.g., TushareConnectorV1/TushareConnectorV2），并在配置中指定使用的版本。
- Q: 大量历史回填对磁盘/IO 压力大？
  - A: 使用 parquet + 压缩（snappy），按 symbol 批量写入并避免频繁的小文件；考虑直接写入对象存储（S3）并在本地做缓存。
- Q: 多源数据冲突（价格不同）如何处理？
  - A: 增加数据优先级，或做融合逻辑（取最新/加权/按可靠性评估），并在 meta 中记录来源。

---

## 总结与下一步
- 本文档补充了如何将常见公共数据源（tushare、akshare、qmt）作为采集器接入 scripts/data_collector 的详细指南，涵盖认证、限流、错误处理、符号映射、示例骨架、测试以及 UML 支撑图。
- 如果你希望更进一步，我可以：
  - 根据仓库中真实的 base.py/index.py/utils.py 的类和函数签名，替换示例骨架中的方法名并生成与代码一致的实现草案；
  - 为特定数据源（例如 tushare）生成完整的 collector 实现并提交 PR 草案（若你允许我构建 patch）；
  - 基于现有 utils 中的限流/重试实现，编写具体的 connector 实现与测试套件。

请选择要做的下一步（例如“请为 Tushare 生成完整 collector 并包含测试”），我会继续基于代码细节生成更精确的实现。