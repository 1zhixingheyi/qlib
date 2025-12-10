# QMT数据收集器API接口完整文档

**版本**: 1.0
**更新时间**: 2025-12-10
**基于**:迅投MiniQMT官方API

## 📋 概述

QMT数据收集器基于迅投MiniQMT官方API构建，提供全面的A股市场数据下载服务。支持从tick级到日线的全频段数据覆盖，包含完整的OHLCV数据和实时盘口信息。

`✶ Insight ─────────────────────────────────────`
**数据架构优势**: QMT采用分层频率设计，确保数据一致性。tick数据包含5档买卖盘口，K线数据支持多种复权方式，这种设计既满足高频交易需求，也适合长期量化分析。
`─────────────────────────────────────────────────`

## 🔧 核心API接口

### 1. 主要类结构

```python
# 基础收集器类
class QMTCollector(BaseCollector)

# 专用频率收集器类
class QMTCollectorTick(QMTCollector)      # Tick数据收集器
class QMTCollector1m(QMTCollector)        # 1分钟K线收集器
class QMTCollector5m(QMTCollector)        # 5分钟K线收集器
class QMTCollector15m(QMTCollector)       # 15分钟K线收集器
```

### 2. 核心API方法

#### 2.1 连接管理
```python
def _init_qmt_connection(self):
    """初始化QMT连接"""
    # 使用官方推荐方式: xtdata.connect()
    # 返回0表示连接成功
```

#### 2.2 股票列表获取
```python
def get_stock_list(self) -> List[str]:
    """获取完整A股股票列表"""
    # 支持板块:
    # - 深证主板A股
    # - 上证主板A股
    # - 创业板
    # - 科创板
    # 返回格式: ['000001.SZ', '600000.SH', ...]
```

#### 2.3 数据获取接口
```python
def get_data(self, symbol: str, interval: str,
             start_datetime: pd.Timestamp, end_datetime: pd.Timestamp) -> pd.DataFrame:
    """通用数据获取接口"""
    # 自动路由到tick或K线数据获取
```

#### 2.4 专用数据获取方法
```python
def _get_tick_data(self, symbol: str, start_datetime: pd.Timestamp,
                   end_datetime: pd.Timestamp) -> pd.DataFrame:
    """获取tick级高频数据"""

def _get_kline_data(self, symbol: str, interval: str, start_datetime: pd.Timestamp,
                    end_datetime: pd.Timestamp) -> pd.DataFrame:
    """获取K线数据"""
```

## 📊 支持的数据频率

### 频率映射表
```python
FREQUENCY_MAP = {
    'tick': 'tick',     # Tick级数据 (毫秒级)
    '1m': '1m',        # 1分钟K线
    '5m': '5m',        # 5分钟K线
    '15m': '15m',      # 15分钟K线
    '30m': '30m',      # 30分钟K线
    '1h': '1h',        # 1小时K线
    '1d': '1d'         # 日K线
}
```

### 复权类型
```python
DIVIDEND_MAP = {
    'front': 'front',    # 前复权 (推荐用于回测)
    'back': 'back',      # 后复权
    'none': 'none'       # 不复权 (原始价格)
}
```

## 📈 Tick数据字段详解

### 核心交易数据
| 字段名 | 数据类型 | 说明 | 示例 |
|--------|----------|------|------|
| datetime | pd.Timestamp | 时间戳(毫秒级) | 2024-01-01 09:30:00.123 |
| price | float | 最新成交价 | 10.50 |
| volume | int | 成交量(累计) | 1500 |
| amount | float | 成交额(累计) | 15750.00 |

### 五档买卖盘口数据
| 字段名 | 数据类型 | 说明 | 示例 |
|--------|----------|------|------|
| ask_price_1 | float | 卖一价 | 10.51 |
| ask_volume_1 | int | 卖一量 | 500 |
| bid_price_1 | float | 买一价 | 10.50 |
| bid_volume_1 | int | 买一量 | 300 |
| ask_price_2 | float | 卖二价 | 10.52 |
| ask_volume_2 | int | 卖二量 | 800 |
| bid_price_2 | float | 买二价 | 10.49 |
| bid_volume_2 | int | 买二量 | 600 |
| ... | ... | 三档到五档 | ... |

### Tick数据示例
```python
{
    'datetime': '2024-01-01 09:30:00.123',
    'symbol': '000001',
    'price': 10.50,
    'volume': 1500,
    'amount': 15750.00,
    'ask_price_1': 10.51,    # 卖一价
    'ask_volume_1': 500,     # 卖一量
    'bid_price_1': 10.50,    # 买一价
    'bid_volume_1': 300,     # 买一量
    # ... 五档完整数据
}
```

## 📊 K线数据字段详解

### 标准OHLCV数据
| 字段名 | 数据类型 | 说明 | 示例 |
|--------|----------|------|------|
| datetime | pd.Timestamp | K线时间 | 2024-01-01 09:30:00 |
| open | float | 开盘价 | 10.00 |
| high | float | 最高价 | 10.80 |
| low | float | 最低价 | 9.90 |
| close | float | 收盘价 | 10.50 |
| volume | int | 成交量 | 1000000 |
| amount | float | 成交额 | 10500000.00 |

### 扩展字段
| 字段名 | 数据类型 | 说明 | 示例 |
|--------|----------|------|------|
| pre_close | float | 昨收价 | 9.80 |
| change | float | 涨跌额 | +0.70 |
| pct_change | float | 涨跌幅(%) | +7.14 |
| symbol | str | 股票代码 | '000001' |

### K线数据示例
```python
{
    'datetime': '2024-01-01 09:30:00',
    'symbol': '000001',
    'open': 10.00,
    'high': 10.80,
    'low': 9.90,
    'close': 10.50,
    'volume': 1000000,
    'amount': 10500000.00,
    'pre_close': 9.80,
    'change': +0.70,
    'pct_change': +7.14
}
```

## 🎯 实际使用示例

### 1. 获取Tick数据
```python
from qmt.collector import QMTCollectorTick

# 初始化Tick收集器
collector = QMTCollectorTick(
    save_dir="./data/tick",
    start='2024-01-01',
    end='2024-01-02'
)

# 获取平安银行tick数据
df = collector.get_data('000001.SZ', 'tick',
                       pd.Timestamp('2024-01-01 09:30:00'),
                       pd.Timestamp('2024-01-01 15:00:00'))

print(f"获取到 {len(df)} 条tick数据")
print(df.head())
```

### 2. 获取1分钟K线数据
```python
from qmt.collector import QMTCollector1m

# 初始化1分钟收集器
collector = QMTCollector1m(
    save_dir="./data/1m",
    start='2024-01-01',
    end='2024-01-05'
)

# 获取多只股票1分钟数据
symbols = ['000001.SZ', '600000.SH', '300001.SZ']
for symbol in symbols:
    df = collector.get_data(symbol, '1m',
                           pd.Timestamp('2024-01-01'),
                           pd.Timestamp('2024-01-05'))
    print(f"{symbol}: {len(df)} 条1分钟数据")
```

### 3. 获取完整股票列表
```python
from qmt.collector import QMTCollector

collector = QMTCollector()
all_stocks = collector.get_stock_list()

print(f"共获取到 {len(all_stocks)} 只A股")
print("股票分布:")
print(f"  深证主板: {len([s for s in all_stocks if s.endswith('.SZ') and s.split('.')[1].startswith('0')])} 只")
print(f"  上证主板: {len([s for s in all_stocks if s.endswith('.SH') and s.split('.')[1].startswith('6')])} 只")
print(f"  创业板: {len([s for s in all_stocks if s.endswith('.SZ') and s.split('.')[1].startswith('3')])} 只")
print(f"  科创板: {len([s for s in all_stocks if s.endswith('.SH') and s.split('.')[1].startswith('688')])} 只")
```

### 4. 批量数据下载
```python
from qmt.collector import QMTCollector5m

# 配置下载参数
collector = QMTCollector5m(
    save_dir="./data/5m",
    start='2024-01-01',
    end='2024-01-31',         # 一个月数据
    max_workers=8,            # 8个并发线程
    delay=0.1,                # 请求间隔0.1秒
    limit_nums=100            # 限制下载前100只股票
)

# 获取股票列表
symbols = collector.get_instrument_list()

# 并发下载数据
collector.download_data(symbols)

print("数据下载完成!")
```

## 📊 数据质量和特点

### 数据覆盖范围
- **交易时间**: 全天交易时段，包含集合竞价时间
- **市场范围**: 沪深两市全部A股
- **历史深度**: 根据QMT数据权限，通常支持多年历史数据
- **实时性**: Tick数据支持毫秒级实时更新

### 数据可靠性保证
- **官方数据源**: 直接来自迅投MiniQMT官方API
- **完整校验**: 包含数据完整性和异常值检测
- **容错机制**: 多种获取方式的fallback策略
- **格式标准化**: 统一的列名和数据格式

### 性能优化特性
- **并发下载**: 支持多线程并发获取数据
- **内存优化**: 大数据集的内存使用优化
- **缓存机制**: 避免重复下载相同数据
- **断点续传**: 支持下载中断后的续传

## 🚀 高级功能

### 1. 自定义时间范围
```python
# 支持灵活的时间范围设置
start_time = pd.Timestamp('2024-01-01 09:30:00')
end_time = pd.Timestamp('2024-01-01 15:00:00')
df = collector.get_data('000001.SZ', 'tick', start_time, end_time)
```

### 2. 数据过滤和验证
```python
# 内置数据质量检查
def validate_data_quality(df):
    """数据质量验证"""
    # 检查缺失值
    assert df.isnull().sum().sum() == 0, "存在缺失数据"

    # 检查价格合理性
    assert df['price'].between(0, 1000).all(), "价格超出合理范围"

    # 检查时间序列连续性
    time_diffs = df['datetime'].diff()
    assert (time_diffs > pd.Timedelta(0)).all(), "时间序列不连续"
```

### 3. 多频率数据处理
```python
# 支持多频率数据的统一处理
frequencies = ['tick', '1m', '5m', '15m', '30m', '1h', '1d']
all_data = {}

for freq in frequencies:
    if freq == 'tick':
        collector = QMTCollectorTick()
    elif freq == '1m':
        collector = QMTCollector1m()
    # ... 其他频率

    df = collector.get_data('000001.SZ', freq, start, end)
    all_data[freq] = df
```

## 📝 最佳实践建议

### 1. 数据下载策略
- **分散下载**: 避免在交易时间进行大量历史数据下载
- **频率选择**: 根据策略需求选择合适的数据频率
- **存储优化**: 使用压缩格式存储大量历史数据
- **版本管理**: 建立数据版本管理和更新机制

### 2. 性能优化建议
- **并发控制**: 根据网络和服务器性能调整并发数
- **请求频率**: 设置合理的请求间隔，避免被限流
- **内存管理**: 处理大量数据时注意内存使用
- **错误重试**: 实现适当的错误重试机制

### 3. 数据使用注意事项
- **复权选择**: 回测建议使用前复权数据
- **时间对齐**: 注意不同频率数据的时间对齐问题
- **数据清洗**: 使用前进行必要的数据清洗
- **权限确认**: 确认QMT账户的数据权限范围

---

**文档维护**: 本文档基于QMT collector.py源码分析生成，确保与实际API接口完全一致。

**更新说明**: 随着QMT官方API更新，本文档会及时同步更新。

**技术支持**: 如遇到数据获取问题，请检查QMT连接状态和数据权限配置。