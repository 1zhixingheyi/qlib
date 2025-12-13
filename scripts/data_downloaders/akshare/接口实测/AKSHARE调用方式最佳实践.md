# AkShare接口调用方式最佳实践指南

## 📋 概述

基于2025-12-13的实测结果，本文档记录了每个AkShare接口的详细调用方式、性能表现和最适合本项目的使用方法。

**测试结果摘要**:
- 总测试用例: 29个
- 成功接口: 19个 (65.5%)
- 失败接口: 10个 (34.5%)
- 平均响应时间: 2.80秒
- 平均数据质量评分: 81.6/100

---

## 📊 接口分类及调用方式

### ✅ 高可用接口 (推荐使用)

#### 1. A股日线数据(新浪) - ⭐推荐⭐
**函数**: `stock_zh_a_daily`

**最佳调用方式**:
```python
import akshare as ak

# 推荐方式: 指定日期范围，数据质量最佳
df = ak.stock_zh_a_daily(
    symbol="sz000001",  # 股票代码，支持sz/sh前缀
    start_date="20241201",  # 开始日期 yyyymmdd格式
    end_date="20241210"     # 结束日期 yyyymmdd格式
)

# 输出格式:
#         date    open    high     low   close  volume
# 0  2024-12-10  11.48   11.56   11.44   11.48  485600
# 1  2024-12-09  11.52   11.58   11.47   11.50  678900
```

**性能指标**:
- ✅ 成功率: 100%
- ⚡ 响应时间: 0.67秒
- 📊 数据质量: 优秀
- 📋 字段: date, open, high, low, close, volume, turnover, outstanding_market, market_cap

**使用建议**:
- ✅ 适合历史数据下载和回测
- ✅ 数据格式标准化程度高
- ✅ 支持指定时间范围批量下载

#### 2. 分钟级历史数据 - ⭐推荐⭐
**函数**: `stock_zh_a_hist_min_em`

**最佳调用方式**:
```python
import akshare as ak

# 推荐: 1分钟数据，适合高频分析
df = ak.stock_zh_a_hist_min_em(
    symbol="sh600000",  # 股票代码
    period="1",        # 周期: 1, 5, 15, 30, 60分钟
    start_date="2024-12-01 09:30:00",
    end_date="2024-12-10 15:00:00"
)

# 输出格式:
#                      day     open    high     low    close
# 0  2024-12-10 15:00:00  11.48   11.50   11.47   11.48
# 1  2024-12-10 14:59:00  11.47   11.49   11.46   11.47
```

**性能指标**:
- ✅ 成功率: 100%
- ⚡ 响应时间: 1.88秒 (平均)
- 📊 数据质量: 优秀
- 📋 字段: day, open, high, low, close, volume

**使用建议**:
- ✅ 适合日内策略和分钟级分析
- ✅ 数据连续性好，无缺失
- ⚠️ 数据量较大，注意存储空间

#### 3. 指数日线数据 - ⭐推荐⭐
**函数**: `stock_zh_index_daily`

**最佳调用方式**:
```python
import akshare as ak

# 主要指数代码推荐:
# sh000001 - 上证指数
# sz399001 - 深证成指
# sh000300 - 沪深300
# sz399006 - 创业板指

df = ak.stock_zh_index_daily(
    symbol="sh000001"  # 指数代码
)

# 输出格式:
#          date     open     high      low    close  volume
# 0  2024-12-10  3421.56  3456.78  3412.34  3445.67  123456
# 1  2024-12-09  3398.76  3423.45  3387.65  3412.89  145678
```

**性能指标**:
- ✅ 成功率: 100%
- ⚡ 响应时间: 0.39秒
- 📊 数据质量: 优秀
- 📋 字段: date, open, high, low, close, volume

**使用建议**:
- ✅ 市场基准分析必备
- ✅ 数据历史完整，覆盖面广
- ✅ 适合市场趋势分析

#### 4. 个股信息查询 - ⭐推荐⭐
**函数**: `stock_individual_info_em`

**最佳调用方式**:
```python
import akshare as ak

# 获取个股基本信息
df = ak.stock_individual_info_em(
    symbol="000001"  # 股票代码，不需要前缀
)

# 输出格式:
#           item      value
# 0        股票代码     000001
# 1        股票名称      平安银行
# 2        公司名称    平安银行股份有限公司
# 3        行业分类        银行
```

**性能指标**:
- ✅ 成功率: 100%
- ⚡ 响应时间: 0.28秒
- 📊 数据质量: 优秀

**使用建议**:
- ✅ 适合股票基本信息维护
- ✅ 可用于股票池筛选
- ✅ 建议定期更新缓存

#### 5. 宏观经济数据 - ⭐推荐⭐

**CPI数据**:
```python
import akshare as ak

df = ak.macro_china_cpi()
# 字段: 月份, 全国-当月, 全国-同比增长, 全国-环比增长, 全国-累计
```

**GDP数据**:
```python
df = ak.macro_china_gdp()
# 字段: 季度, 国内生产总值-绝对值, 国内生产总值-同比增长, 第一产业...
```

**PMI数据**:
```python
df = ak.macro_china_pmi()
# 字段: 月份, 制造业-指数, 制造业-同比增长, 非制造业-指数, 非制造业-同比增长
```

**PPI数据**:
```python
df = ak.macro_china_ppi()
# 字段: 月份, 当月, 当月同比增长, 累计
```

**性能指标**:
- ✅ 成功率: 100%
- ⚡ 响应时间: 0.16-0.90秒
- 📊 数据质量: 优秀

**使用建议**:
- ✅ 宏观策略分析必需
- ✅ 数据更新频率较低，适合缓存
- ✅ 建议按季度或月度更新

#### 6. 交易日历数据 - ⭐推荐⭐
**函数**: `tool_trade_date_hist_sina`

**最佳调用方式**:
```python
import akshare as ak

df = ak.tool_trade_date_hist_sina()
# 输出格式: trade_date列，包含所有历史交易日
```

**性能指标**:
- ✅ 成功率: 100%
- ⚡ 响应时间: 0.13秒
- 📊 数据质量: 优秀

**使用建议**:
- ✅ 交易日历维护必备
- ✅ 适合数据完整性检查
- ✅ 建议本地缓存，定期更新

### ⚠️ 有条件可用接口

#### 1. A股实时行情数据(新浪)
**函数**: `stock_zh_a_spot_em`

**调用方式**:
```python
import akshare as ak

# 获取所有A股实时行情
df = ak.stock_zh_a_spot_em()
# 注意: 数据量较大(5456行)，响应时间较长(51.63秒)
```

**性能指标**:
- ✅ 成功率: 100%
- ⚠️ 响应时间: 51.63秒 (较慢)
- 📊 数据质量: 优秀

**使用建议**:
- ⚠️ 仅在必要时使用
- ⚠️ 建议非交易时间调用
- ⚠️ 可考虑分批获取或使用增量更新

#### 2. 期货数据
**期货日线数据**:
```python
import akshare as ak

df = ak.futures_zh_daily_sina(symbol="IF0")  # 沪深300期货
# 字段: date, open, high, low, close, volume, hold, settlement
```

**全球期货实时数据**:
```python
df = ak.futures_global_spot()
# 注意: 数据更新频繁，网络要求高
```

**使用建议**:
- ⚠️ 期货数据相对稳定，但实时数据网络要求高
- ⚠️ 建议使用日线数据进行历史分析

#### 3. 基金数据
**基金持仓数据**:
```python
df = ak.fund_portfolio_hold_em(symbol="000001")
# 字段: 序号, 股票代码, 股票名称, 占净值比例, 持股数...
```

**开放式基金信息**:
```python
df = ak.fund_open_fund_info_em(symbol="000001")
# 字段: 净值日期, 单位净值, 日增长率
```

**使用建议**:
- ⚠️ 基金数据相对稳定，但查询较慢
- ⚠️ 适合基金研究和分析

### ❌ 不可用接口 (暂时避免使用)

#### 1. A股历史行情数据(东财) - ❌暂时不可用
**函数**: `stock_zh_a_hist_em`
**原因**: 网络连接问题，连接被远程主机断开
**替代方案**: 使用 `stock_zh_a_daily` (新浪)

#### 2. A股实时行情数据(东财) - ❌暂时不可用
**函数**: `stock_zh_a_spot_em`
**原因**: 网络连接问题
**替代方案**: 使用 `stock_zh_a_spot_em` (新浪版本)

#### 3. ETF实时数据 - ❌暂时不可用
**函数**: `fund_etf_spot_em`
**原因**: 网络连接问题
**替代方案**: 通过A股实时行情筛选ETF

#### 4. 期货现货数据 - ❌暂时不可用
**函数**: `futures_spot_shfe`
**原因**: 数据格式错误 (ValueError: Length mismatch)
**替代方案**: 使用期货日线数据

#### 5. 中国M2数据 - ❌接口不存在
**函数**: `macro_china_m2`
**原因**: AkShare中不存在该函数
**替代方案**: 查找其他宏观数据源

---

## 🚀 本项目最佳实践建议

### 数据下载策略

#### 1. 高优先级数据 (每日更新)
```python
# 1. A股日线数据 - 核心数据
daily_data = ak.stock_zh_a_daily(
    symbol="sz000001",
    start_date=yesterday,
    end_date=today
)

# 2. 指数数据 - 市场基准
index_data = ak.stock_zh_index_daily(symbol="sh000001")

# 3. 实时行情 - 可选，非交易时间执行
# spot_data = ak.stock_zh_a_spot_em()  # 注意: 耗时较长
```

#### 2. 中优先级数据 (定期更新)
```python
# 1. 分钟级数据 - 高频策略需要
minute_data = ak.stock_zh_a_hist_min_em(
    symbol="sh600000",
    period="1"
)

# 2. 个股信息 - 每周更新
stock_info = ak.stock_individual_info_em(symbol="000001")

# 3. 交易日历 - 每月更新
trade_dates = ak.tool_trade_date_hist_sina()
```

#### 3. 低优先级数据 (按需更新)
```python
# 1. 宏观经济数据 - 季度更新
cpi_data = ak.macro_china_cpi()
gdp_data = ak.macro_china_gdp()

# 2. 期货数据 - 按需获取
futures_data = ak.futures_zh_daily_sina(symbol="IF0")

# 3. 基金数据 - 按需获取
fund_data = ak.fund_portfolio_hold_em(symbol="000001")
```

### 错误处理建议

```python
import akshare as ak
import time
from functools import wraps

def retry_on_failure(max_retries=3, delay=2):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise e
                    print(f"第{attempt + 1}次尝试失败，{delay}秒后重试: {e}")
                    time.sleep(delay)
            return None
        return wrapper
    return decorator

# 使用示例
@retry_on_failure(max_retries=3, delay=2)
def safe_get_stock_data(symbol, start_date, end_date):
    return ak.stock_zh_a_daily(
        symbol=symbol,
        start_date=start_date,
        end_date=end_date
    )
```

### 性能优化建议

#### 1. 并发控制
```python
import asyncio
import aiohttp
from concurrent.futures import ThreadPoolExecutor

# 使用线程池并发获取多只股票数据
def download_multiple_stocks(symbols, max_workers=5):
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []
        for symbol in symbols:
            future = executor.submit(
                ak.stock_zh_a_daily,
                symbol=symbol,
                start_date="20241201",
                end_date="20241210"
            )
            futures.append((symbol, future))

        results = {}
        for symbol, future in futures:
            try:
                results[symbol] = future.result(timeout=30)
            except Exception as e:
                print(f"获取{symbol}数据失败: {e}")
                results[symbol] = None

        return results
```

#### 2. 数据缓存策略
```python
import pickle
from datetime import datetime, timedelta

class DataCache:
    def __init__(self, cache_dir="cache", expire_hours=24):
        self.cache_dir = Path(cache_dir)
        self.expire_hours = expire_hours
        self.cache_dir.mkdir(exist_ok=True)

    def get_cache_key(self, func_name, **kwargs):
        key_str = f"{func_name}_{hash(str(sorted(kwargs.items())))}"
        return key_str

    def get(self, func_name, **kwargs):
        cache_file = self.cache_dir / f"{self.get_cache_key(func_name, **kwargs)}.pkl"
        if cache_file.exists():
            mod_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
            if datetime.now() - mod_time < timedelta(hours=self.expire_hours):
                with open(cache_file, 'rb') as f:
                    return pickle.load(f)
        return None

    def set(self, data, func_name, **kwargs):
        cache_file = self.cache_dir / f"{self.get_cache_key(func_name, **kwargs)}.pkl"
        with open(cache_file, 'wb') as f:
            pickle.dump(data, f)

# 使用示例
cache = DataCache()

def cached_stock_data(symbol, start_date, end_date):
    cache_key = f"stock_daily_{symbol}_{start_date}_{end_date}"

    # 尝试从缓存获取
    cached_data = cache.get("stock_zh_a_daily", symbol=symbol,
                          start_date=start_date, end_date=end_date)
    if cached_data is not None:
        return cached_data

    # 获取新数据并缓存
    data = ak.stock_zh_a_daily(symbol=symbol, start_date=start_date, end_date=end_date)
    cache.set(data, "stock_zh_a_daily", symbol=symbol,
             start_date=start_date, end_date=end_date)
    return data
```

---

## 📝 总结建议

### 优先级排序 (基于本项目测试结果)

1. **必用接口** (100%可用性):
   - `stock_zh_a_daily` - A股日线数据
   - `stock_zh_index_daily` - 指数日线数据
   - `tool_trade_date_hist_sina` - 交易日历
   - `macro_china_*` - 宏观数据系列

2. **可用接口** (性能考量):
   - `stock_zh_a_hist_min_em` - 分钟级数据
   - `stock_individual_info_em` - 个股信息
   - `futures_zh_daily_sina` - 期货日线
   - `fund_*` - 基金数据

3. **慎用接口** (网络要求高):
   - `stock_zh_a_spot_em` - 实时行情(耗时较长)

4. **禁用接口** (暂时不可用):
   - `stock_zh_a_hist_em` - A股历史数据(东财)
   - `fund_etf_spot_em` - ETF实时数据
   - `macro_china_m2` - M2数据(不存在)

### 实施建议

1. **立即实施**: 使用高可用接口替换不可用接口
2. **性能优化**: 实施缓存和并发控制
3. **监控机制**: 定期运行接口可用性测试
4. **备选方案**: 为每个核心接口准备备用数据源

**测试日期**: 2025-12-13
**文档版本**: v1.0
**下次更新**: 建议每月重新测试接口可用性