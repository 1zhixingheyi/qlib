# AKShare数据收集器

## 📖 概述

AKShare数据收集器是Qlib项目的重要组成部分，基于[AKShare](https://akshare.akfamily.xyz/)开源金融数据接口库开发，提供免费、丰富的金融数据收集功能。

### ✨ 特性

- **📊 数据丰富**: 支持A股、港股、美股、期货、基金、宏观经济等多种数据
- **🆓 完全免费**: 开源免费使用，无调用限制
- **🌏 中文友好**: 完整的中文文档和接口支持
- **🚀 高效稳定**: 智能重试、限流、缓存机制
- **🔧 易于扩展**: 模块化设计，支持自定义数据类型

## 📁 目录结构

```
akshare/
├── collector.py           # 主收集器实现
├── normalize.py          # 数据标准化处理
├── extended_collector.py # 扩展数据收集器
├── run.py               # 运行脚本
├── config.yaml          # 配置文件
├── examples/             # 使用示例
│   ├── basic_usage.py   # 基础使用示例
│   ├── advanced_usage.py # 高级使用示例
│   └── custom_collector.py # 自定义收集器示例
└── README.md            # 说明文档
```

## 🚀 快速开始

### 1. 安装依赖

```bash
# 安装AKShare
pip install akshare

# 安装其他依赖（如果尚未安装）
pip install pandas numpy loguru fire python-dateutil
```

### 2. 基础使用

#### 下载A股日线数据

```bash
# 进入AKShare收集器目录
cd scripts/data_collector/akshare

# 下载A股日线数据
python run.py download_data --region CN --interval 1d --start 2023-01-01 --end 2023-12-31 --delay 1.0
```

#### 下载美股日线数据

```bash
# 下载美股日线数据
python run.py download_data --region US --interval 1d --start 2023-01-01 --end 2023-12-31 --delay 1.0
```

#### 下载分钟级数据（注意数据量较大）

```bash
# 下载A股分钟数据（样本股票）
python run.py download_data --region CN --interval 1min --start 2023-12-01 --end 2023-12-31 --delay 2.0 --limit_nums 10
```

#### 标准化数据

```bash
# 标准化A股日线数据
python run.py normalize_data --region CN --interval 1d

# 标准化分钟级数据（需要1d数据目录）
python run.py normalize_data --region CN --interval 1min --qlib_data_1d_dir /path/to/1d/data
```

### 3. Python代码使用

```python
import sys
from pathlib import Path

# 添加项目路径
sys.path.append(str(Path(__file__).parent.parent.parent))

from data_collector.akshare.collector import AKShareCollectorCN1d
from data_collector.akshare.run import Run

# 方法1: 直接使用收集器类
collector = AKShareCollectorCN1d(
    save_dir="./akshare_data/source",
    start="2023-01-01",
    end="2023-12-31",
    delay=1.0
)

# 下载数据
collector.collector_data()

# 方法2: 使用运行器（推荐）
runner = Run(
    source_dir="./akshare_data/source",
    normalize_dir="./akshare_data/normalize",
    region="CN",
    interval="1d"
)

# 下载数据
runner.download_data(
    start="2023-01-01",
    end="2023-12-31",
    delay=1.0
)

# 标准化数据
runner.normalize_data()
```

## 📊 支持的数据类型

### 股票数据

| 数据类型 | 区域 | 频率 | AKShare接口 | 说明 |
|---------|------|------|-------------|------|
| A股历史行情 | CN | 日线/分钟 | `stock_zh_a_hist` | 前复权数据 |
| 美股历史行情 | US | 日线 | `stock_us_hist` | 包含主要指数 |
| 港股历史行情 | HK | 日线 | `stock_hk_hist` | 港股数据 |

### 扩展数据类型

| 数据类型 | 说明 | AKShare接口 |
|---------|------|-------------|
| 财务报表 | 利润表、资产负债表、现金流量表 | `stock_financial_analysis_by_report_em` |
| 财务指标 | ROE、ROA、市盈率等 | `stock_financial_analysis_indicator` |
| 宏观数据 | GDP、CPI、PMI等 | `macro_china_*` |
| 资金流向 | 沪深港通、个股资金流向 | `stock_hsgt_fund_flow_stock_em` |
| 期货数据 | 商品期货、金融期货 | `futures_zh_*` |
| 基金数据 | ETF基金净值走势 | `fund_etf_hist_em` |
| 研报数据 | 券商研究报告 | `stock_report_research_em` |

## ⚙️ 配置说明

### 基础配置

```yaml
basic:
  save_dir: "E:/Database/.qlib/akshare_data/source"  # 原始数据保存路径
  normalize_dir: "E:/Database/.qlib/akshare_data/normalize"  # 标准化数据保存路径
  max_workers: 1          # 并发工作线程数（AKShare建议低并发）
  delay: 1.0             # 请求延迟（秒），避免被限制
```

### 数据质量控制

```yaml
quality_control:
  anomaly_detection:
    enabled: true
    price_change_threshold: 0.5  # 检测50%以上的价格异常
  completeness_check:
    enabled: true
    required_fields: ["date", "symbol", "close"]
```

### 缓存配置

```yaml
cache:
  enabled: true
  cache_dir: "E:/Database/.qlib/akshare_data/cache"
  strategy:
    stock_basic: 86400    # 股票基本信息缓存24小时
    daily_data: 1800      # 日线数据缓存30分钟
```

## 🔧 高级功能

### 1. 扩展数据收集

```python
from data_collector.akshare.extended_collector import AKShareExtendedCollector

# 创建扩展收集器
extended_collector = AKShareExtendedCollector(
    save_dir="./extended_data",
    region="CN"
)

# 下载基本面数据
extended_collector.download_extended_data(
    data_types=['fundamental', 'macro', 'money_flow'],
    symbols=['000001.SZ', '600519.SH'],
    save_dir="./extended_data"
)
```

### 2. 自定义数据收集

```python
from data_collector.akshare.collector import AKShareCollectorCN1d

class CustomCollector(AKShareCollectorCN1d):
    def get_instrument_list(self):
        # 自定义股票列表
        return ['000001.SZ', '600519.SH', '000858.SZ']

    def get_data(self, symbol, interval, start_datetime, end_datetime):
        # 自定义数据获取逻辑
        df = super().get_data(symbol, interval, start_datetime, end_datetime)

        # 添加自定义处理
        if not df.empty:
            # 计算技术指标
            df['ma5'] = df['close'].rolling(5).mean()
            df['ma20'] = df['close'].rolling(20).mean()

        return df
```

### 3. 增量更新

```python
# 更新最近7天的数据
runner = Run(region="CN", interval="1d")
runner.update_data(days_back=7)
```

### 4. 多数据类型下载

```python
# 下载股票、指数、基金数据
runner = Run(region="CN", interval="1d")
runner.download_data(
    start="2023-01-01",
    end="2023-12-31",
    data_types=['stock', 'index', 'fund']
)
```

## 📈 性能优化建议

### 1. 请求优化

- **控制并发数**: AKShare建议使用`max_workers=1`
- **适当延迟**: 设置`delay>=1.0`秒避免被限制
- **分块请求**: 分钟级数据使用`chunk_days=7`分块下载

### 2. 存储优化

- **增量下载**: 使用`update_data()`进行增量更新
- **数据缓存**: 启用缓存减少重复请求
- **压缩存储**: 对大量数据使用压缩存储

### 3. 内存优化

- **流式处理**: 处理大数据集时使用流式处理
- **及时释放**: 处理完数据后及时释放内存
- **分批处理**: 将大量股票分批处理

## 🐛 常见问题

### 1. 网络连接问题

**问题**: 频繁出现连接超时或请求失败

**解决方案**:
```yaml
retry:
  enabled: true
  max_retries: 5
  retry_delay: 3.0
  exponential_backoff: true

# 或者代码中设置
collector = AKShareCollectorCN1d(
    save_dir="./data",
    delay=2.0,  # 增加延迟
)
collector.retry = 5  # 增加重试次数
```

### 2. 数据格式问题

**问题**: AKShare返回的数据格式发生变化

**解决方案**:
```python
# 在收集器中重写数据标准化方法
class CustomNormalize(AKShareNormalizeCN1d):
    def normalize_akshare_data(self, df, *args, **kwargs):
        # 添加自定义字段映射
        custom_mapping = {
            '新字段名': 'date'
        }
        df = df.rename(columns=custom_mapping)
        return super().normalize_akshare_data(df, *args, **kwargs)
```

### 3. 内存溢出

**问题**: 处理大量数据时内存不足

**解决方案**:
```python
# 使用限制数量和分批处理
runner.download_data(
    start="2023-01-01",
    end="2023-12-31",
    limit_nums=100,  # 限制股票数量
    max_workers=1    # 降低并发数
)

# 或者分批下载
symbol_chunks = [all_symbols[i:i+50] for i in range(0, len(all_symbols), 50)]
for chunk in symbol_chunks:
    # 下载这批数据
    pass
```

## 📚 API参考

### AKShareCollector

主要参数：
- `save_dir`: 数据保存目录
- `start`: 开始日期
- `end`: 结束日期
- `interval`: 数据频率（1d/1min）
- `max_workers`: 并发工作线程数
- `delay`: 请求延迟

主要方法：
- `get_instrument_list()`: 获取股票代码列表
- `get_data()`: 获取股票数据
- `collector_data()`: 收集所有数据

### Run

主要参数：
- `source_dir`: 原始数据目录
- `normalize_dir`: 标准化数据目录
- `region`: 数据区域（CN/US）
- `interval`: 数据频率

主要方法：
- `download_data()`: 下载数据
- `normalize_data()`: 标准化数据
- `update_data()`: 增量更新数据

## 🤝 贡献指南

欢迎提交Issue和Pull Request来改进AKShare收集器！

### 开发环境设置

```bash
# 克隆项目
git clone https://github.com/microsoft/qlib.git

# 安装依赖
cd qlib
pip install -e .[dev]

# 进入AKShare收集器目录
cd scripts/data_collector/akshare

# 运行测试
python -m pytest tests/
```

### 代码规范

- 遵循项目PEP 8代码规范
- 添加完整的文档字符串
- 包含错误处理和日志记录
- 编写单元测试

## 📄 许可证

本项目遵循MIT许可证。详见[LICENSE](../../../LICENSE)文件。

## 🔗 相关链接

- [AKShare官方文档](https://akshare.akfamily.xyz/)
- [Qlib项目主页](https://github.com/microsoft/qlib)
- [Qlib数据收集器文档](../../README.md)
- [AKShare GitHub](https://github.com/akfamily/akshare)

## 📞 支持

如有问题或建议，请：

1. 查看[FAQ](#常见问题)部分
2. 搜索[GitHub Issues](https://github.com/microsoft/qlib/issues)
3. 提交新的Issue
4. 联系开发团队

---

**注意**: 本收集器基于AKShare开源项目开发，数据来源为公开网络信息，仅供学习和研究使用。在实际投资决策中，请结合多个数据源进行验证。