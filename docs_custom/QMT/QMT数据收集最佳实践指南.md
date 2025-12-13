# QMT数据收集最佳实践指南

**指南建立时间**: 2025-12-11 00:12
**适用版本**: QMT xtquant 250516.1.1+
**指南状态**: ✅ 实践验证

## 📋 指南概述

本文档基于QMT数据收集的实践经验，提供从API使用到性能优化的完整最佳实践指南。

## 🚀 快速开始

### 基础环境配置

```python
# 1. 环境准备
pip install xtquant pandas numpy loguru

# 2. 基础连接
import xtquant.xtdata as xtdata

# 连接QMT（如果成功返回API客户端对象）
result = xtdata.connect()
if result is None:
    raise ConnectionError("QMT连接失败")
```

### 基础数据获取示例

```python
# 1. 日线数据获取
daily_data = xtdata.get_market_data_ex(
    stock_list=['000001.SZ', '600036.SH'],
    period='1d',
    count=10
)

# 2. 分钟数据获取
minute_data = xtdata.get_market_data_ex(
    stock_list=['000001.SZ'],
    period='1m',
    count=100
)

# 3. Tick数据获取（盘口快照）
tick_data = xtdata.get_full_tick(
    code_list=['000001.SZ', '600036.SH']
)
```

## 📊 数据类型和频率支持

### 支持的数据频率

| 频率 | 说明 | 适用场景 | 数据特点 |
|------|------|----------|----------|
| tick | 盘口快照 | 实时交易、高频策略 | 5档买卖盘数据 |
| 1m | 1分钟K线 | 短线交易、技术分析 | 成交量、价格序列 |
| 5m | 5分钟K线 | 中短线交易 | 降低噪声 |
| 15m | 15分钟K线 | 日内交易 | 平衡细节和趋势 |
| 30m | 30分钟K线 | 日内交易 | 减少交易次数 |
| 1h | 1小时K线 | 日内到日线过渡 | 长期趋势分析 |
| 1d | 日线数据 | 长期投资、基本面 | 完整价格走势 |

### Tick数据字段说明

```python
tick_data = {
    'time': 1765350000000,                    # 时间戳
    'timetag': '20251210 15:00:00',          # 可读时间
    'lastPrice': 11.33,                      # 最新价
    'open': 11.44,                             # 开盘价
    'high': 11.46,                             # 最高价
    'low': 11.29,                              # 最低价
    'lastClose': 11.43,                        # 前收盘价
    'amount': 1184087700,                      # 成交金额
    'volume': 1044065,                         # 成交量
    'askPrice': [11.33, 11.34, 11.35, 11.36, 11.37],  # 卖1-5价
    'bidPrice': [11.32, 11.31, 11.30, 11.29, 11.28],  # 买1-5价
    'askVol': [2775, 3628, 10114, 5319, 4957],        # 卖1-5量
    'bidVol': [4339, 8412, 17534, 14024, 15407]        # 买1-5量
}
```

## 🛠️ 数据收集实现

### 使用QMT收集器（推荐）

```python
from qmt.collector import QMTCollector

# 1. 创建收集器
collector = QMTCollector(
    save_dir="E:/Database/.qlib/qlib_data/cn_data",
    interval="1m",
    max_workers=4,
    delay=0.2
)

# 2. 获取单只股票数据
df = collector.get_data(
    symbol="000001",
    interval="1m",
    start_datetime=pd.Timestamp("2024-01-01"),
    end_datetime=pd.Timestamp("2024-01-02")
)

# 3. 批量获取数据
symbols = ["000001.SZ", "600036.SH", "300001.SZ"]
for symbol in symbols:
    df = collector.get_data(symbol, "1m", start_dt, end_dt)
    print(f"{symbol}: {len(df)} 条记录")
```

### 自定义数据收集实现

```python
import xtquant.xtdata as xtdata
import pandas as pd
from datetime import datetime, timedelta

class CustomQMTCollector:
    def __init__(self, delay=0.1):
        self.delay = delay
        xtdata.connect()

    def get_daily_data(self, symbols, days=30):
        """获取日线数据"""
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)

        data = xtdata.get_market_data_ex(
            stock_list=symbols,
            period='1d',
            start_time=start_time.strftime('%Y%m%d %H:%M:%S'),
            end_time=end_time.strftime('%Y%m%d %H:%M:%S'),
            count=days
        )

        return self._normalize_data(data)

    def get_tick_data(self, symbols):
        """获取tick数据"""
        data = xtdata.get_full_tick(code_list=symbols)
        return self._normalize_tick_data(data)

    def _normalize_data(self, raw_data):
        """标准化K线数据"""
        result = {}
        for symbol, df in raw_data.items():
            if df is not None and not df.empty:
                df['symbol'] = symbol
                df['datetime'] = pd.to_datetime(df.index)
                result[symbol] = df
        return result

    def _normalize_tick_data(self, raw_data):
        """标准化tick数据"""
        result = {}
        for symbol, tick_dict in raw_data.items():
            if tick_dict:
                # 转换为DataFrame
                df = pd.DataFrame([tick_dict])
                df['symbol'] = symbol
                df['datetime'] = pd.to_datetime(tick_dict['time'], unit='ms')
                result[symbol] = df
        return result

# 使用示例
collector = CustomQMTCollector(delay=0.1)

# 获取日线数据
daily_data = collector.get_daily_data(['000001.SZ'], days=10)

# 获取tick数据
tick_data = collector.get_tick_data(['000001.SZ', '600036.SH'])
```

## 🔍 数据质量验证

### 数据完整性检查

```python
def validate_data_quality(df, frequency):
    """验证数据质量"""
    print(f"验证{frequency}数据质量...")

    # 1. 基础检查
    assert not df.empty, "数据不应为空"
    required_columns = ['open', 'high', 'low', 'close', 'volume']
    missing_cols = [col for col in required_columns if col not in df.columns]
    assert not missing_cols, f"缺少必需列: {missing_cols}"

    # 2. 价格逻辑检查
    price_issues = []
    for idx, row in df.iterrows():
        if not (row['low'] <= row['open'] <= row['high']):
            price_issues.append(f"行{idx}: OHLC价格逻辑错误")
        if not (row['low'] <= row['close'] <= row['high']):
            price_issues.append(f"行{idx}: 收盘价超出高低价范围")

    if price_issues:
        print(f"⚠️ 价格逻辑警告: {len(price_issues)}个问题")
        for issue in price_issues[:5]:  # 只显示前5个
            print(f"   {issue}")

    # 3. 成交量检查
    if (df['volume'] < 0).any():
        print("⚠️ 警告: 存在负成交量")

    # 4. 时间序列检查
    if 'datetime' in df.columns:
        time_gaps = df['datetime'].diff().dt.total_seconds()
        max_gap = time_gaps.max()
        if max_gap > 3600:  # 超过1小时的间隙
            print(f"⚠️ 警告: 存在{max_gap/3600:.1f}小时的时间间隙")

    # 5. Tick数据特有检查
    if frequency == 'tick':
        validate_tick_data_specific(df)

    print(f"✅ {frequency}数据质量验证完成")
    return True

def validate_tick_data_specific(df):
    """Tick数据特有验证"""
    if 'askPrice' in df.columns and 'bidPrice' in df.columns:
        # 检查买卖价逻辑
        for idx, row in df.iterrows():
            try:
                ask_prices = eval(row['askPrice'])
                bid_prices = eval(row['bidPrice'])

                # 买价应该小于等于卖价
                if len(bid_prices) > 0 and len(ask_prices) > 0:
                    if bid_prices[0] > ask_prices[0]:
                        print(f"⚠️ 行{idx}: 买价大于卖价")
            except:
                print(f"⚠️ 行{idx}: 买卖盘数据格式错误")
```

### 数据质量报告

```python
def generate_quality_report(data_dict, frequency):
    """生成数据质量报告"""
    report = {
        'summary': {},
        'details': {},
        'recommendations': []
    }

    for symbol, df in data_dict.items():
        if df is not None and not df.empty:
            # 统计信息
            report['summary'][symbol] = {
                'total_records': len(df),
                'date_range': f"{df.index.min()} to {df.index.max()}",
                'missing_rate': df.isnull().mean().mean(),
                'price_range': f"{df['close'].min():.2f}-{df['close'].max():.2f}",
                'avg_volume': f"{df['volume'].mean():,.0f}"
            }

            # 详细问题
            issues = []
            if (df['volume'] == 0).sum() > len(df) * 0.1:
                issues.append(f"{(df['volume'] == 0).sum()}条记录成交量为0")

            if df['close'].isnull().sum() > 0:
                issues.append(f"{df['close'].isnull().sum()}条记录收盘价为空")

            report['details'][symbol] = issues

    # 建议
    if any(len(issues) > 0 for issues in report['details'].values()):
        report['recommendations'].extend([
            "检查数据源质量",
            "考虑数据清洗和插值",
            "建立数据质量监控"
        ])

    return report
```

## ⚡ 性能优化

### 批量获取优化

```python
def optimized_batch_download(symbols, frequency='1m', batch_size=20, delay=0.1):
    """优化的批量下载"""
    import time
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def download_batch(symbol_batch):
        """下载单批数据"""
        try:
            time.sleep(delay)  # 控制请求频率
            data = xtdata.get_market_data_ex(
                stock_list=symbol_batch,
                period=frequency,
                count=100
            )
            return {symbol: data for symbol in symbol_batch if symbol in data and data is not None}
        except Exception as e:
            print(f"批次下载失败 {symbol_batch}: {e}")
            return {}

    # 分批处理
    all_data = {}
    batches = [symbols[i:i+batch_size] for i in range(0, len(symbols), batch_size)]

    with ThreadPoolExecutor(max_workers=4) as executor:
        future_to_batch = {
            executor.submit(download_batch, batch): batch
            for batch in batches
        }

        for future in as_completed(future_to_batch):
            batch_data = future.result()
            all_data.update(batch_data)

    return all_data
```

### 缓存机制

```python
import pickle
from pathlib import Path

class CachedQMTCollector:
    def __init__(self, cache_dir="cache", cache_duration=3600):
        self.cache_dir = Path(cache_dir)
        self.cache_duration = cache_duration
        self.cache_dir.mkdir(exist_ok=True)
        xtdata.connect()

    def _get_cache_path(self, symbol, frequency, start_time, end_time):
        """生成缓存路径"""
        cache_key = f"{symbol}_{frequency}_{start_time}_{end_time}"
        return self.cache_dir / f"{cache_key}.pkl"

    def _is_cache_valid(self, cache_path):
        """检查缓存是否有效"""
        if not cache_path.exists():
            return False
        age = time.time() - cache_path.stat().st_mtime
        return age < self.cache_duration

    def get_data_with_cache(self, symbol, frequency, start_time, end_time):
        """带缓存的数据获取"""
        cache_path = self._get_cache_path(symbol, frequency, start_time, end_time)

        # 尝试从缓存读取
        if self._is_cache_valid(cache_path):
            try:
                with open(cache_path, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                print(f"缓存读取失败: {e}")

        # 从API获取
        data = xtdata.get_market_data_ex(
            stock_list=[symbol],
            period=frequency,
            start_time=start_time,
            end_time=end_time,
            count=1000
        )

        # 保存到缓存
        try:
            with open(cache_path, 'wb') as f:
                pickle.dump(data, f)
        except Exception as e:
            print(f"缓存保存失败: {e}")

        return data
```

## 🔧 错误处理和重试机制

### 健壮的数据获取

```python
import time
from functools import wraps
from typing import Callable, Any

def retry_on_failure(max_retries=3, delay=1.0, backoff=2.0):
    """重试装饰器"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        sleep_time = delay * (backoff ** attempt)
                        print(f"重试 {attempt + 1}/{max_retries}: {e} (等待{sleep_time}秒)")
                        time.sleep(sleep_time)
                    else:
                        print(f"所有重试失败: {e}")
            raise last_exception
        return wrapper
    return decorator

class RobustQMTCollector:
    def __init__(self):
        self._ensure_connection()

    def _ensure_connection(self):
        """确保QMT连接"""
        try:
            result = xtdata.connect()
            if result is None:
                raise ConnectionError("QMT连接失败")
        except Exception as e:
            print(f"QMT连接异常: {e}")
            raise

    @retry_on_failure(max_retries=3, delay=0.5)
    def get_data_robust(self, symbols, frequency, count=100):
        """健壮的数据获取"""
        try:
            data = xtdata.get_market_data_ex(
                stock_list=symbols,
                period=frequency,
                count=count
            )

            # 验证返回数据
            if not data:
                print("警告: 返回空数据")
                return {}

            return data

        except Exception as e:
            print(f"数据获取失败: {e}")
            return {}

    def get_data_with_fallback(self, symbols, frequency):
        """带降级策略的数据获取"""
        # 主要方法
        data = self.get_data_robust(symbols, frequency, count=100)
        if data:
            return data

        # 降级方法1: 减少请求量
        print("尝试降级方法: 减少请求量")
        data = self.get_data_robust(symbols, frequency, count=50)
        if data:
            return data

        # 降级方法2: 分批请求
        print("尝试降级方法: 分批请求")
        return self._batch_request(symbols, frequency)

    def _batch_request(self, symbols, frequency, batch_size=5):
        """分批请求"""
        all_data = {}
        for i in range(0, len(symbols), batch_size):
            batch = symbols[i:i+batch_size]
            batch_data = self.get_data_robust(batch, frequency, count=20)
            all_data.update(batch_data)
            time.sleep(0.5)  # 批次间延迟
        return all_data
```

## 📊 监控和日志

### 数据收集监控

```python
import logging
from datetime import datetime
from typing import Dict, Any

class QMTDataCollectorMonitor:
    def __init__(self):
        self.logger = self._setup_logger()
        self.stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'start_time': datetime.now()
        }

    def _setup_logger(self):
        """设置日志"""
        logger = logging.getLogger('QMT_Collector')
        logger.setLevel(logging.INFO)

        # 文件处理器
        file_handler = logging.FileHandler('qmt_collector.log')
        file_handler.setLevel(logging.INFO)

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        return logger

    def log_request(self, symbols, frequency, success=True, error=None):
        """记录请求日志"""
        self.stats['total_requests'] += 1

        if success:
            self.stats['successful_requests'] += 1
            self.logger.info(f"✅ 成功获取 {len(symbols)}只股票{frequency}数据")
        else:
            self.stats['failed_requests'] += 1
            self.logger.error(f"❌ 获取失败 {len(symbols)}只股票{frequency}数据: {error}")

    def log_data_quality(self, symbol, df, frequency):
        """记录数据质量"""
        try:
            missing_rate = df.isnull().mean().mean()
            record_count = len(df)

            if missing_rate > 0.1:
                self.logger.warning(f"⚠️ {symbol} {frequency}数据缺失率: {missing_rate:.2%}")

            if frequency == 'tick' and record_count == 0:
                self.logger.warning(f"⚠️ {symbol} tick数据为空")

            self.logger.info(f"📊 {symbol} {frequency}: {record_count}条记录, 缺失率{missing_rate:.2%}")

        except Exception as e:
            self.logger.error(f"数据质量检查失败 {symbol}: {e}")

    def get_statistics(self):
        """获取统计信息"""
        runtime = datetime.now() - self.stats['start_time']
        success_rate = (self.stats['successful_requests'] /
                       max(self.stats['total_requests'], 1))

        stats = {
            'runtime_seconds': runtime.total_seconds(),
            'total_requests': self.stats['total_requests'],
            'successful_requests': self.stats['successful_requests'],
            'failed_requests': self.stats['failed_requests'],
            'success_rate': f"{success_rate:.2%}",
            'requests_per_minute': self.stats['total_requests'] / max(runtime.total_seconds() / 60, 1)
        }

        self.logger.info(f"📈 收集统计: {stats}")
        return stats
```

## 🎯 最佳实践总结

### 核心原则

1. **连接管理**: 始终确保QMT连接稳定
2. **错误处理**: 实现完整的错误处理和重试机制
3. **数据验证**: 验证获取数据的完整性和质量
4. **性能优化**: 合理使用缓存和批量处理
5. **监控日志**: 完整的日志记录和监控机制

### 代码规范

1. **类型提示**: 使用类型提示提高代码可读性
2. **文档字符串**: 为所有函数和类添加文档
3. **错误处理**: 明确的异常类型和错误信息
4. **测试覆盖**: 为核心功能编写单元测试

### 运维建议

1. **定期检查**: 定期检查数据质量和收集状态
2. **缓存管理**: 合理设置缓存策略和清理机制
3. **性能监控**: 监控API调用频率和响应时间
4. **日志分析**: 定期分析日志发现潜在问题

通过遵循这些最佳实践，可以建立稳定、高效的QMT数据收集系统！ 🚀

---
**指南版本**: v1.0
**更新时间**: 2025-12-11 00:12
**适用状态**: ✅ 实践验证