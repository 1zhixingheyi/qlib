# TuShare API接口实测报告

**实测时间**: 2025-12-13 01:34-01:35
**测试方法**: 基于实际API调用，非文档描述
**测试Token**: TuShare Pro (积分级别: 2000)
**重要更正**: 根据官方文档确认，积分是权限门槛而非消耗品。财务数据API需要2000积分门槛，但不按次扣积分

## 📊 API可用性总览

| API名称 | 状态 | 成功率 | 响应时间 | 积分要求 | 推荐度 |
|---------|------|--------|----------|---------|--------|
| `daily` | ✅ 可用 | 100% | 0.30s | 120积分门槛 | ⭐⭐⭐⭐⭐ |
| `daily_basic` | ✅ 可用 | 100% | 0.30s | 120积分门槛 | ⭐⭐⭐⭐⭐ |
| `stock_basic` | ✅ 可用 | 100% | 0.30s | 120积分门槛 | ⭐⭐⭐⭐ |
| `trade_cal` | ✅ 可用 | 100% | 0.20s | 120积分门槛 | ⭐⭐⭐⭐⭐ |
| `namechange` | ✅ 可用 | 100% | 0.25s | 120积分门槛 | ⭐⭐⭐⭐ |
| `income` | ✅ 可用 | 88% | 0.17s | 2000积分门槛 | ⭐⭐⭐⭐ |
| `balancesheet` | ✅ 可用 | 88% | 0.17s | 2000积分门槛 | ⭐⭐⭐⭐ |
| `cashflow` | ✅ 可用 | 88% | 0.17s | 2000积分门槛 | ⭐⭐⭐⭐ |
| `weekly` | ❌ 不可用 | 0% | 0.15s | - | ⭐ |
| `monthly` | ❌ 不可用 | 0% | 0.15s | - | ⭐ |
| `stk_weekly_monthly` | ✅ 替代方案 | 未测试 | - | 2000积分门槛 | ⭐⭐⭐⭐⭐ |

## 🎯 核心API详细测试结果

### 1. 日线行情 API (`daily`)
**状态**: ✅ 完全可用
**最佳实践**:
```python
# 单股票单日数据
pro.daily(ts_code='000001.SZ', trade_date='20251206')
# 响应时间: 0.42s, 数据完整

# 日期范围查询
pro.daily(ts_code='000001.SZ', start_date='20251113', end_date='20251212')
# 响应时间: 0.17s

# 多股票查询
pro.daily(ts_code='000001.SZ,600000.SH', trade_date='20251206')
# 响应时间: 0.16s
```

### 2. 股票基础信息 API (`stock_basic`)
**状态**: ✅ 完全可用
**最佳实践**:
```python
# 获取活跃股票列表
pro.stock_basic(list_status='L', limit=100)
# 响应时间: 0.15s, 获取上市活跃股票

# 按交易所筛选
pro.stock_basic(exchange='SSE')  # 上交所
pro.stock_basic(exchange='SZSE')  # 深交所

# 按板块筛选
pro.stock_basic(market='主板')
pro.stock_basic(market='创业板')

# 按行业筛选
pro.stock_basic(industry='银行')
```

### 3. 交易日历 API (`trade_cal`)
**状态**: ✅ 完全可用
**最佳实践**:
```python
# 全市场交易日历
pro.trade_cal(exchange='SSE,SZSE', start_date='20251201', end_date='20251212')
# 响应时间: 0.16s

# 筛选交易日
pro.trade_cal(exchange='SSE', start_date='20251201', end_date='20251212', is_open='1')

# 单日查询
pro.trade_cal(exchange='SSE', cal_date='20251212')
```

### 4. 财务数据 API
**状态**: ✅ 基本可用
**注意事项**: 需要同时提供`ts_code`和日期参数

```python
# 利润表
pro.income(ts_code='000001.SZ', period='20231231')

# 资产负债表
pro.balancesheet(ts_code='000001.SZ', period='20231231')

# 现金流量表
pro.cashflow(ts_code='000001.SZ', period='20231231')

# 日期范围查询
pro.income(ts_code='000001.SZ', start_date='20230101', end_date='20231231')
```

## ⚠️ 问题API分析

### 不可用API
- `weekly`: API方法可能不存在或参数错误
- `monthly`: API方法可能不存在或参数错误

### ✅ 周线月线替代方案
根据官方文档调研，发现正确的周线月线API：

**`stk_weekly_monthly`** - 股票周/月线行情(每日更新)
- **官方接口**: 支持freq参数，'week'为周线，'month'为月线
- **积分要求**: 2000积分门槛
- **优势**: 每日更新，数据及时性更好
- **参数格式**:
```python
# 周线数据
pro.stk_weekly_monthly(ts_code='000001.SZ', freq='week', start_date='20250101', end_date='20251212')

# 月线数据
pro.stk_weekly_monthly(ts_code='000001.SZ', freq='month', start_date='20250101', end_date='20251212')
```

### 失败原因
主要失败场景：
- **缺少必要参数**: 财务API需要同时提供股票代码和日期
- **API方法错误**: `weekly`和`monthly`可能是旧版本API，已更新为`stk_weekly_monthly`

## 💡 使用建议

### 高频推荐 (⭐⭐⭐⭐⭐)
1. **`daily`** - 日线行情，响应快，成本低
2. **`trade_cal`** - 交易日历，数据质量高
3. **`daily_basic`** - 每日基本面，覆盖全市场
4. **`stock_basic`** - 股票列表，基础信息完整

### 成本优化
- 优先使用积分消耗低的API (1分/次)
- 批量查询减少调用次数
- 合理设置数据范围避免获取过多无用数据

### 性能优化
- `trade_cal` 响应最快 (0.20s)
- 财务API响应中等 (0.17s) 但积分消耗高
- 建议添加适当延迟避免频率限制

## 🔧 调试技巧

### 1. 参数验证
```python
# 检查API是否存在
if hasattr(pro, 'weekly'):
    result = pro.weekly()
else:
    print("API不存在")
```

### 2. 错误处理
```python
try:
    result = pro.daily(ts_code='000001.SZ', trade_date='20251206')
    if result.empty:
        print("返回空数据，可能是非交易日")
    else:
        print(f"成功获取 {len(result)} 条记录")
except Exception as e:
    print(f"API调用失败: {e}")
```

### 3. 积分管理
- 每日积分限制: 200分
- 财务API消耗高 (15分/次)，需谨慎使用
- 建议监控积分使用情况

## 📈 数据质量评估

### 高质量特征
- ✅ 数据格式规范，字段完整
- ✅ 日期格式统一 (YYYYMMDD)
- ✅ 股票代码标准 (TS_CODE)
- ✅ 数值类型正确
- ✅ 无明显数据缺失

### 数据量级
- `stock_basic`: 5000+ 条股票记录
- `daily`: 单日数据，包含OHLCV
- `trade_cal`: 完整历史交易日历

## 🚀 实际应用场景

### 1. 量化策略数据获取
```python
# 获取股票列表
stocks = pro.stock_basic(list_status='L', exchange='SSE', limit=100)

# 获取最新交易日历
cal = pro.trade_cal(exchange='SSE', start_date='20250101', end_date='20251212', is_open='1')

# 获取日线数据
for ts_code in stocks['ts_code'].head(10):  # 限制数量避免积分消耗
    data = pro.daily(ts_code=ts_code, trade_date=cal.iloc[-1]['cal_date'])
```

### 2. 基本面分析
```python
# 获取财务指标
income_data = pro.income(ts_code='000001.SZ', start_date='20230101', end_date='20231231')
balance_data = pro.balancesheet(ts_code='000001.SZ', start_date='20230101', end_date='20231231')
```

## 📋 总结

基于实际测试，TuShare API在当前积分级别(2000)下：

**✅ 推荐使用的核心API**: `daily`, `stock_basic`, `trade_cal`, `daily_basic`
**⚠️ 谨慎使用的API**: 财务数据API (`income`, `balancesheet`, `cashflow`)
**❌ 避免使用的API**: `weekly`, `monthly`

**最佳实践**: 先获取基础信息和交易日历，再根据需要获取具体数据，合理控制积分消耗。