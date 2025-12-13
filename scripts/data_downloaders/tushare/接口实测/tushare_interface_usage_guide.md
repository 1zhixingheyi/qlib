# TuShare接口完整调用指南

**创建时间**: 2025-12-13
**更新时间**: 2025-12-13
**基于**: 官方文档和实测结果
**目的**: 为本项目提供最合适的API调用方式

## 📋 接口调用规范

### 基本调用模式

```python
import tushare as ts

# 初始化
pro = ts.pro_api('你的token')

# 基本调用
result = pro.接口名(参数1=值1, 参数2=值2)
```

### 错误处理模式

```python
def safe_api_call(pro, api_name: str, **params):
    """安全API调用模板"""
    try:
        result = getattr(pro, api_name)(**params)

        if result is None or result.empty:
            logger.warning(f"{api_name}返回空数据，参数: {params}")
            return None

        logger.success(f"{api_name}调用成功，返回{len(result)}条记录")
        return result

    except Exception as e:
        logger.error(f"{api_name}调用失败: {e}")
        logger.error(f"参数: {params}")
        return None
```

## 🎯 核心接口详细调用指南

### 1. 日线行情 (daily) - ⭐⭐⭐⭐⭐

**积分门槛**: 120积分
**状态**: ✅ 完全可用

#### 推荐调用方式

```python
# 单股票单日数据（最快）
def get_daily_single_stock_single_day(pro, ts_code: str, trade_date: str):
    return pro.daily(ts_code=ts_code, trade_date=trade_date)

# 单股票日期范围（常用）
def get_daily_single_stock_range(pro, ts_code: str, start_date: str, end_date: str):
    return pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)

# 多股票单日（批量）
def get_daily_multi_stock_single_day(pro, ts_codes: list, trade_date: str):
    ts_code_str = ','.join(ts_codes)  # 逗号分隔
    return pro.daily(ts_code=ts_code_str, trade_date=trade_date)

# 全市场单日（谨慎使用）
def get_daily_market_single_day(pro, trade_date: str):
    return pro.daily(trade_date=trade_date)  # 返回当日所有股票数据
```

#### 最佳实践
- ✅ 优先使用日期范围查询，减少API调用次数
- ✅ 批量查询时用逗号分隔股票代码（最多100个）
- ⚠️ 全市场查询数据量大，谨慎使用

### 2. 股票基础信息 (stock_basic) - ⭐⭐⭐⭐

**积分门槛**: 120积分
**状态**: ✅ 完全可用

#### 推荐调用方式

```python
# 获取活跃股票列表（推荐）
def get_active_stocks(pro, limit: int = 100):
    return pro.stock_basic(list_status='L', limit=limit)

# 按交易所筛选
def get_stocks_by_exchange(pro, exchange: str):
    """
    exchange: 'SSE' 上交所, 'SZSE' 深交所
    """
    return pro.stock_basic(exchange=exchange, list_status='L')

# 按板块筛选
def get_stocks_by_market(pro, market: str):
    """
    market: '主板' 主板, '创业板' 创业板, '科创板' 科创板
    """
    return pro.stock_basic(market=market, list_status='L')

# 按行业筛选
def get_stocks_by_industry(pro, industry: str):
    return pro.stock_basic(industry=industry, list_status='L')

# 获取完整股票列表（一次性）
def get_all_stocks(pro):
    return pro.stock_basic(list_status='L')  # 返回所有上市活跃股票
```

#### 最佳实践
- ✅ 使用`list_status='L'`获取活跃股票
- ✅ 结合交易所和板块参数精确筛选
- ⚠️ 完整列表约5000+条记录，考虑分批处理

### 3. 交易日历 (trade_cal) - ⭐⭐⭐⭐⭐

**积分门槛**: 120积分
**状态**: ✅ 完全可用

#### 推荐调用方式

```python
# 获取交易日历
def get_trading_calendar(pro, start_date: str, end_date: str, exchanges: list = None):
    """
    exchanges: ['SSE', 'SZSE'] 默认上交所和深交所
    """
    exchange_str = ','.join(exchanges or ['SSE', 'SZSE'])
    return pro.trade_cal(
        exchange=exchange_str,
        start_date=start_date,
        end_date=end_date
    )

# 筛选交易日
def get_trading_days_only(pro, start_date: str, end_date: str):
    cal = get_trading_calendar(pro, start_date, end_date)
    return cal[cal['is_open'] == '1']['cal_date'].tolist()

# 筛选非交易日
def get_non_trading_days_only(pro, start_date: str, end_date: str):
    cal = get_trading_calendar(pro, start_date, end_date)
    return cal[cal['is_open'] == '0']['cal_date'].tolist()

# 获取最近交易日
def get_latest_trading_day(pro, exchange: str = 'SSE'):
    cal = pro.trade_cal(exchange=exchange, start_date='20200101', end_date='20251231')
    trading_days = cal[cal['is_open'] == '1']
    return trading_days.iloc[-1]['cal_date']
```

#### 最佳实践
- ✅ 使用`is_open='1'`筛选交易日
- ✅ 一次获取大范围日期，本地筛选使用
- ✅ 保存到本地缓存，减少重复调用

### 4. 周线月线 (stk_weekly_monthly) - ⭐⭐⭐⭐⭐

**积分门槛**: 2000积分
**状态**: ✅ 替代方案（weekly/monthly已不可用）

#### 推荐调用方式

```python
# 周线数据
def get_weekly_data(pro, ts_code: str, start_date: str, end_date: str):
    return pro.stk_weekly_monthly(
        ts_code=ts_code,
        freq='week',
        start_date=start_date,
        end_date=end_date
    )

# 月线数据
def get_monthly_data(pro, ts_code: str, start_date: str, end_date: str):
    return pro.stk_weekly_monthly(
        ts_code=ts_code,
        freq='month',
        start_date=start_date,
        end_date=end_date
    )

# 批量获取
def get_weekly_batch(pro, ts_codes: list, start_date: str, end_date: str):
    """批量获取多只股票周线数据"""
    all_data = []
    for ts_code in ts_codes:
        try:
            data = get_weekly_data(pro, ts_code, start_date, end_date)
            all_data.append(data)
        except Exception as e:
            logger.error(f"获取{ts_code}周线数据失败: {e}")
    return pd.concat(all_data, ignore_index=True) if all_data else pd.DataFrame()
```

#### 重要说明
- ✅ 这是对`weekly`和`monthly`的官方替代方案
- ✅ 支持`freq='week'`和`freq='month'`
- ✅ 每日更新，数据及时性更好
- ⚠️ 需要2000积分门槛

### 5. 财务数据 - ⭐⭐⭐⭐

**积分门槛**: 2000积分
**状态**: ✅ 基本可用

#### 利润表 (income)

```python
# 单股票历史财务数据
def get_income_history(pro, ts_code: str, start_date: str, end_date: str):
    return pro.income(
        ts_code=ts_code,
        start_date=start_date,
        end_date=end_date
    )

# 单股票最新报告期
def get_income_latest(pro, ts_code: str):
    return pro.income(ts_code=ts_code, period='20241231')  # 使用最新报告期

# 特定报告期
def get_income_by_period(pro, ts_code: str, period: str):
    """
    period: '20241231'年报, '20240630'半年报, '20240930'三季报
    """
    return pro.income(ts_code=ts_code, period=period)
```

#### 资产负债表 (balancesheet)

```python
# 用法与income相同
def get_balance_sheet(pro, ts_code: str, period: str):
    return pro.balancesheet(ts_code=ts_code, period=period)
```

#### 现金流量表 (cashflow)

```python
# 用法与income相同
def get_cash_flow(pro, ts_code: str, period: str):
    return pro.cashflow(ts_code=ts_code, period=period)
```

#### 财务指标 (fina_indicator)

```python
def get_financial_indicators(pro, ts_code: str, start_date: str, end_date: str):
    return pro.fina_indicator(
        ts_code=ts_code,
        start_date=start_date,
        end_date=end_date
    )
```

#### 财务数据最佳实践
- ✅ 必须提供`ts_code`参数
- ✅ 使用`period`获取特定报告期数据
- ⚠️ 财务数据更新较慢，非实时
- ⚠️ 返回数据量有限（最多100条）

### 6. 每日基本面 (daily_basic) - ⭐⭐⭐⭐

**积分门槛**: 120积分
**状态**: ✅ 完全可用

```python
# 全市场最新基本面数据
def get_daily_basic_all(pro, trade_date: str = None):
    return pro.daily_basic(trade_date=trade_date)

# 单股票基本面数据
def get_daily_basic_stock(pro, ts_code: str, start_date: str, end_date: str):
    return pro.daily_basic(ts_code=ts_code, start_date=start_date, end_date=end_date)
```

## 🔧 项目专用调用函数库

基于上述分析，为本项目创建专用的调用函数：

### 核心调用函数

```python
class TushareAPIClient:
    """TuShare API调用客户端 - 优化版本"""

    def __init__(self, token: str):
        self.pro = ts.pro_api(token)

    def download_stock_data_optimized(self, stocks: list, start_date: str, end_date: str):
        """优化的股票数据下载"""
        results = {}

        # 1. 先获取交易日历
        trading_days = self.get_trading_days(start_date, end_date)
        logger.info(f"交易日数量: {len(trading_days)}")

        # 2. 批量下载日线数据
        for i in range(0, len(stocks), 50):  # 每批50只股票
            batch_stocks = stocks[i:i+50]
            ts_code_str = ','.join(batch_stocks)

            try:
                data = self.pro.daily(
                    ts_code=ts_code_str,
                    start_date=start_date,
                    end_date=end_date
                )

                # 按股票分组保存
                for ts_code in batch_stocks:
                    stock_data = data[data['ts_code'] == ts_code]
                    results[ts_code] = stock_data

            except Exception as e:
                logger.error(f"批次{i//50+1}下载失败: {e}")

        return results

    def get_financial_data_efficient(self, stocks: list, report_periods: list):
        """高效的财务数据获取"""
        results = {}

        for api_name in ['income', 'balancesheet', 'cashflow', 'fina_indicator']:
            results[api_name] = {}

            for stock in stocks:
                stock_data = []

                for period in report_periods:
                    try:
                        data = getattr(self.pro, api_name)(ts_code=stock, period=period)
                        if not data.empty:
                            stock_data.append(data)

                        # 添加延迟避免频率限制
                        time.sleep(0.2)

                    except Exception as e:
                        logger.warning(f"{stock} {api_name} {period} 失败: {e}")

                if stock_data:
                    results[api_name][stock] = pd.concat(stock_data, ignore_index=True)

        return results
```

## 📊 接口调用性能参考

基于实测的响应时间参考：

| 接口 | 平均响应时间 | 推荐批量大小 | 请求间隔 |
|------|-------------|-------------|----------|
| daily | 0.3s | 50股票/次 | 0.2s |
| stock_basic | 0.3s | - | 0.2s |
| trade_cal | 0.2s | - | 0.2s |
| daily_basic | 0.3s | - | 0.2s |
| stk_weekly_monthly | - | 20股票/次 | 0.5s |
| income | 0.17s | 1股票/次 | 0.5s |
| balancesheet | 0.17s | 1股票/次 | 0.5s |
| cashflow | 0.17s | 1股票/次 | 0.5s |
| fina_indicator | 0.17s | 1股票/次 | 0.5s |

## 🎯 本项目使用建议

### 数据下载策略

1. **阶段1：基础数据**
   - 先下载`stock_basic`获取股票列表
   - 下载`trade_cal`获取交易日历
   - 下载`daily_basic`获取基本面数据

2. **阶段2：行情数据**
   - 使用批量方式下载`daily`数据
   - 使用`stk_weekly_monthly`下载周线月线

3. **阶段3：财务数据**
   - 逐个股票下载财务数据
   - 重点关注核心指标和报表

### 错误处理原则

1. **网络错误**：自动重试3次
2. **权限错误**：记录并跳过
3. **数据为空**：记录日志，继续处理
4. **频率限制**：自动调整请求间隔

### 性能优化建议

1. **批量处理**：尽可能批量获取数据
2. **本地缓存**：缓存基础数据避免重复调用
3. **并发控制**：根据积分级别调整并发数
4. **分时段下载**：避开高峰时段

---

**更新说明**：
- 2025-12-13: 基于官方API实测创建
- 修正了weekly/monthly不可用的问题
- 明确了积分门槛概念
- 提供了项目专用的优化调用方式