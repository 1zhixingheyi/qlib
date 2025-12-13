# QMT全能数据下载器使用指南

**版本**: 1.0.0
**最后更新**: 2025-12-11
**支持状态**: ✅ 全功能版本

## 📋 概述

QMT全能数据下载器是一个覆盖所有QMT接口常用场景的综合数据收集工具。支持股票、期货、期权、财务数据、实时行情、交易功能等全面的量化投资数据需求。

### 🎯 核心特性

1. **全面覆盖**: 支持股票、期货、期权、指数、基金、债券、宏观数据
2. **多种数据类型**: K线、Tick、实时行情、财务报告、基础信息
3. **灵活配置**: 支持命令行参数和配置文件
4. **演示模式**: 无需真实QMT环境也可体验功能
5. **高质量输出**: 支持CSV、Excel、JSON、Pickle多种格式
6. **完整风控**: 内置风险管理和数据质量验证

## 🚀 快速开始

### 环境准备

```bash
# 1. 安装QMT Python库
pip install xtquant

# 2. 安装依赖库
pip install pandas numpy openpyxl

# 3. 确保QMT客户端正在运行
# 迅投MiniQMT客户端需要启动并登录
```

### 基础使用

#### 1. 股票K线数据下载

```bash
# 下载日线数据（默认30天）
python qmt_comprehensive_downloader.py kline --symbols 000001.SZ 600036.SH

# 下载指定时间范围数据
python qmt_comprehensive_downloader.py kline \
    --symbols 000001.SZ 600036.SH \
    --frequency 1d \
    --start-date 2024-01-01 \
    --end-date 2024-12-31

# 下载分钟级数据
python qmt_comprehensive_downloader.py kline \
    --symbols 000001.SZ \
    --frequency 5m \
    --days 7
```

#### 2. 股票基础信息查询

```bash
# 获取股票基础信息
python qmt_comprehensive_downloader.py stock-info --symbols 000001.SZ 600036.SH

# 输出为JSON格式
python qmt_comprehensive_downloader.py stock-info \
    --symbols 000001.SZ \
    --output-dir json_output
```

#### 3. 实时行情监控

```bash
# 监控实时行情60秒
python qmt_comprehensive_downloader.py realtime \
    --symbols 000001.SZ 600036.SH \
    --monitor 60

# 更新间隔设置为1秒
python qmt_comprehensive_downloader.py realtime \
    --symbols 000001.SZ \
    --monitor 120 \
    --interval 1
```

#### 4. 财务数据下载

```bash
# 下载年度财务报告
python qmt_comprehensive_downloader.py financial \
    --symbols 000001.SZ 600036.SH \
    --report-type annual \
    --start-year 2020 \
    --end-year 2024

# 下载季度财务数据
python qmt_comprehensive_downloader.py financial \
    --symbols 000001.SZ \
    --report-type quarter
```

#### 5. 自动模式（全功能）

```bash
# 运行所有常用场景
python qmt_comprehensive_downloader.py auto --symbols 000001.SZ 600036.SH

# 自定义输出目录
python qmt_comprehensive_downloader.py auto \
    --symbols 000001.SZ \
    --output-dir my_data
```

#### 6. 演示模式

```bash
# 无QMT环境时使用演示模式
python qmt_comprehensive_downloader.py kline \
    --symbols 000001.SZ \
    --demo

# 自动模式演示
python qmt_comprehensive_downloader.py auto \
    --symbols 000001.SZ \
    --demo
```

## 📊 功能模块详解

### 1. 股票数据模块

#### K线数据

```python
# 支持的频率
frequencies = [
    'tick',    # 分笔数据
    '1m',      # 1分钟
    '5m',      # 5分钟
    '15m',     # 15分钟
    '30m',     # 30分钟
    '1h',      # 1小时
    '1d',      # 日线
    '1w',      # 周线
    '1M'       # 月线
]

# 复权类型
dividend_types = [
    'front',   # 前复权
    'back',    # 后复权
    'none'     # 不复权
]
```

#### 股票基础信息

```python
# 支持的信息字段
info_fields = [
    'name',           # 股票名称
    'industry',       # 行业
    'market',         # 市场
    'list_date',      # 上市日期
    'total_shares',   # 总股本
    'float_shares',   # 流通股本
    'market_cap',     # 市值
    'pe_ttm',        # 市盈率TTM
    'pb',            # 市净率
    'dividend_yield' # 股息率
]
```

### 2. 期货数据模块

#### 支持的交易所

```python
exchanges = {
    'SHFE': '上海期货交易所',
    'DCE':  '大连商品交易所',
    'CZCE': '郑州商品交易所',
    'INE':  '上海国际能源交易中心'
}
```

#### 期货数据示例

```python
from qmt_extended_interfaces import FuturesInterface, FuturesTask

# 创建期货数据任务
task = FuturesTask(
    symbols=['cu2401', 'au2401'],  # 铜、黄金主力合约
    exchange='SHFE',
    frequency='5m',
    days=7
)

# 获取期货数据
futures_interface = FuturesInterface(logger)
results = futures_interface.get_futures_kline(task)
```

### 3. 期权数据模块

#### 期权链数据

```python
from qmt_extended_interfaces import OptionsInterface, OptionsTask

# 创建期权任务
task = OptionsTask(
    underlying_symbol='000300.SH',  # 沪深300指数
    option_type='call',            # 看涨期权
    expiry_dates=['202412', '202503'],  # 到期月份
    strike_range=(0.9, 1.1),       # 行权价范围
    data_type='quote'
)

# 获取期权链
options_interface = OptionsInterface(logger)
results = options_interface.get_options_chain(task)
```

### 4. 板块行业数据

```python
from qmt_extended_interfaces import SectorInterface

sector_interface = SectorInterface(logger)

# 获取板块成分股
sector_stocks = sector_interface.get_sector_stocks('银行')

# 获取板块表现
sector_performance = sector_interface.get_sector_performance('1d')

# 获取行业分类
industry_classification = sector_interface.get_industry_classification()
```

### 5. 交易功能模块

#### 账户管理

```python
from qmt_trading_interface import TradingInterface, TradingAccount

# 创建交易账户
account = TradingAccount(
    account_id='123456789',
    account_type='STOCK',
    account_name='主账户'
)

# 初始化交易接口
trading = TradingInterface(trader, logger)

# 添加账户
trading.account_manager.add_account(account)

# 查询账户资产
assets = trading.account_manager.get_account_assets('123456789')
```

#### 下单功能

```python
from qmt_trading_interface import OrderRequest, OrderType, OrderSide

# 创建订单请求
order_req = OrderRequest(
    symbol='000001.SZ',
    side=OrderSide.BUY,
    order_type=OrderType.LIMIT,
    quantity=1000,
    price=10.50
)

# 下单
result = trading.order_manager.place_order(order_req)

# 查询订单
orders = trading.order_manager.query_orders()
```

## ⚙️ 配置文件使用

### 配置文件结构

配置文件 `qmt_cli_config.json` 包含以下主要部分：

```json
{
  "global_settings": {
    "default_output_dir": "qmt_downloads",
    "max_workers": 4,
    "request_delay": 0.2,
    "save_format": "csv",
    "enable_validation": true,
    "log_level": "INFO"
  },

  "task_templates": {
    "stock_basic_info": { ... },
    "kline_daily": { ... },
    "comprehensive_auto": { ... }
  },

  "futures_config": { ... },
  "options_config": { ... },
  "trading_accounts": [ ... ],
  "risk_control": { ... }
}
```

### 使用配置文件

```python
import json

# 加载配置文件
with open('qmt_cli_config.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

# 使用任务模板
daily_task = config['task_templates']['kline_daily']
symbols = daily_task['symbols']
frequency = daily_task['frequency']

# 应用全局设置
output_dir = config['global_settings']['default_output_dir']
max_workers = config['global_settings']['max_workers']
```

## 🔧 高级功能

### 1. 批量数据下载

```python
from qmt_comprehensive_downloader import QMTComprehensiveDownloader

downloader = QMTComprehensiveDownloader()

# 创建多个下载任务
tasks = [
    KlineTask(symbols=['000001.SZ'], frequency='1d', days=30),
    KlineTask(symbols=['600036.SH'], frequency='5m', days=7),
    RealtimeTask(symbols=['000001.SZ'], monitor_duration=300)
]

# 并行执行
for task in tasks:
    if isinstance(task, KlineTask):
        result = downloader.download_kline_data(task)
    elif isinstance(task, RealtimeTask):
        result = downloader.download_realtime_data(task)
```

### 2. 数据质量验证

```python
# 启用数据质量检查
task = KlineTask(
    symbols=['000001.SZ'],
    frequency='1d',
    days=30,
    validate_data=True  # 启用验证
)

# 验证内容包括：
# - 价格逻辑检查（开高低收关系）
# - 成交量异常检查
# - 时间序列连续性检查
# - 数据缺失检查
```

### 3. 风险管理

```python
from qmt_trading_interface import RiskControl, RiskManager

# 设置风控参数
risk_control = RiskControl(
    max_order_value=1000000,      # 单笔订单最大金额
    max_daily_loss=50000,         # 日最大亏损
    max_position_ratio=0.3,       # 单股最大仓位比例
    min_order_interval=1.0        # 订单间隔
)

# 应用风控
risk_manager = RiskManager(logger)
risk_manager.set_risk_control(risk_control)

# 检查持仓风险
positions = position_manager.query_positions()
risk_analysis = risk_manager.check_position_risk(positions)
```

### 4. 数据导出和处理

```python
# 多格式数据保存
task = KlineTask(
    symbols=['000001.SZ'],
    save_format='csv'  # 支持 csv, excel, json, pickle
)

# 数据处理示例
result = downloader.download_kline_data(task)
df = result['data_frames']['000001.SZ']

# 数据分析
print(f"数据统计:")
print(f"- 总记录数: {len(df)}")
print(f"- 价格范围: {df['close'].min():.2f} - {df['close'].max():.2f}")
print(f"- 平均成交量: {df['volume'].mean():,.0f}")
print(f"- 涨跌幅统计: {((df['close'].pct_change() > 0).sum() / len(df)):.2%}")
```

## 📈 性能优化

### 1. 并行下载

```python
# 设置并发参数
downloader = QMTComprehensiveDownloader()

# 全局并发设置
config = {
    "max_workers": 8,        # 最大并发数
    "request_delay": 0.1,    # 请求间隔
    "batch_size": 50         # 批处理大小
}
```

### 2. 缓存机制

```python
# 启用缓存（需自行实现）
class CachedDownloader(QMTComprehensiveDownloader):
    def __init__(self, cache_dir="cache"):
        super().__init__()
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)

    def _get_cache_key(self, symbol, frequency, start_date, end_date):
        return f"{symbol}_{frequency}_{start_date}_{end_date}.pkl"
```

### 3. 内存管理

```python
# 处理大量数据时的内存优化
def download_large_dataset(symbols, frequency, days):
    for i in range(0, len(symbols), 10):  # 分批处理
        batch = symbols[i:i+10]

        task = KlineTask(
            symbols=batch,
            frequency=frequency,
            days=days
        )

        result = downloader.download_kline_data(task)

        # 及时清理内存
        del result
        gc.collect()
```

## 🔍 故障排除

### 常见问题

#### 1. QMT连接失败

```bash
❌ QMT连接失败

解决方案:
1. 确保QMT客户端正在运行
2. 检查QMT客户端是否已登录
3. 确认xtquant库版本兼容
4. 检查防火墙设置
```

#### 2. 数据为空

```bash
❌ 获取的数据为空

解决方案:
1. 检查股票代码格式（需要包含交易所后缀）
2. 确认查询的时间范围
3. 检查股票是否停牌
4. 验证网络连接
```

#### 3. 演示模式

```bash
⚠️  未安装xtquant库，使用演示模式

演示模式特点:
- 生成模拟数据用于测试
- 功能完整但数据为模拟
- 可以验证程序逻辑
- 无需QMT环境
```

### 日志调试

```bash
# 启用详细日志
python qmt_comprehensive_downloader.py kline \
    --symbols 000001.SZ \
    --verbose

# 日志文件位置
logs/qmt_downloader_YYYYMMDD_HHMMSS.log
```

## 📚 API参考

### 命令行参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `--demo` | 演示模式 | `--demo` |
| `--verbose` | 详细日志 | `--verbose` |
| `--output-dir` | 输出目录 | `--output-dir my_data` |
| `--symbols` | 股票代码列表 | `--symbols 000001.SZ 600036.SH` |
| `--frequency` | 数据频率 | `--frequency 5m` |
| `--days` | 数据天数 | `--days 30` |
| `--monitor` | 监控时长 | `--monitor 60` |

### 主要类和方法

```python
# 主要下载器类
class QMTComprehensiveDownloader:
    def download_kline_data(task: KlineTask) -> Dict[str, Any]
    def download_realtime_data(task: RealtimeTask) -> Dict[str, Any]
    def download_financial_data(task: FinancialTask) -> Dict[str, Any]
    def get_stock_info(task: StockInfoTask) -> Dict[str, Any]
    def run_auto_mode(symbols: List[str]) -> Dict[str, Any]

# 期货接口
class FuturesInterface:
    def get_futures_kline(task: FuturesTask) -> Dict[str, Any]
    def get_futures_instruments(exchange: str) -> pd.DataFrame

# 期权接口
class OptionsInterface:
    def get_options_chain(task: OptionsTask) -> Dict[str, Any]
    def get_options_greeks(underlying_symbol: str) -> pd.DataFrame

# 交易接口
class TradingInterface:
    def get_trading_summary(account_id: str) -> Dict[str, Any]
    def export_trading_data(output_dir: str) -> Dict[str, str]
```

## 🤝 支持与贡献

### 问题反馈

如果您遇到问题或有改进建议，请：

1. 检查本文档的故障排除部分
2. 查看日志文件获取详细错误信息
3. 确认使用的是最新版本
4. 提供具体的错误信息和复现步骤

### 贡献代码

欢迎贡献代码和改进建议：

1. Fork 项目
2. 创建功能分支
3. 提交代码变更
4. 创建 Pull Request

## 📄 许可证

本项目基于 MIT 许可证开源。

## 🔗 相关链接

- [QMT官方文档](https://qmt.hxquant.com/)
- [迅投量化社区](https://qmt.ptradeapi.com/)
- [QMT Python API文档](https://docs.thinktrader.net/pages/040ff7/)

---

**🎉 感谢使用QMT全能数据下载器！**

本工具旨在为量化投资提供全面、可靠的数据支持。如有任何问题或建议，欢迎反馈。