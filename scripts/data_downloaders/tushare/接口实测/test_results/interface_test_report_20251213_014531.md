# TuShare接口全面测试报告

**测试时间**: 2025-12-13T01:45:19.275795
**测试股票**: 000001.SZ
**测试日期范围**: 20251101 - 20251212

## 📈 日线行情API (daily)

### ✅ 单股票单日
- **状态**: 成功
- **数据条数**: 1
- **响应时间**: 0.873s
- **描述**: 获取单只股票单日数据
- **参数**: `{'ts_code': '000001.SZ', 'trade_date': '20251212'}`
- **数据列**: ['ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close', 'change', 'pct_chg', 'vol', 'amount']

### ✅ 单股票日期范围
- **状态**: 成功
- **数据条数**: 30
- **响应时间**: 0.156s
- **描述**: 获取单只股票日期范围数据
- **参数**: `{'ts_code': '000001.SZ', 'start_date': '20251101', 'end_date': '20251212'}`
- **数据列**: ['ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close', 'change', 'pct_chg', 'vol', 'amount']

### ✅ 多股票单日
- **状态**: 成功
- **数据条数**: 2
- **响应时间**: 0.165s
- **描述**: 获取多只股票单日数据
- **参数**: `{'ts_code': '000001.SZ,600000.SH', 'trade_date': '20251212'}`
- **数据列**: ['ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close', 'change', 'pct_chg', 'vol', 'amount']

### ✅ 全市场单日
- **状态**: 成功
- **数据条数**: 5444
- **响应时间**: 0.365s
- **描述**: 获取全市场单日数据
- **参数**: `{'trade_date': '20251212'}`
- **数据列**: ['ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close', 'change', 'pct_chg', 'vol', 'amount']

## 📊 周线月线API (stk_weekly_monthly)

### ✅ 周线数据
- **状态**: 成功
- **数据条数**: 50
- **响应时间**: 0.193s
- **描述**: 获取周线行情数据
- **参数**: `{'ts_code': '000001.SZ', 'freq': 'week', 'start_date': '20250101', 'end_date': '20251212'}`
- **数据列**: ['ts_code', 'trade_date', 'end_date', 'freq', 'open', 'high', 'low', 'close', 'pre_close', 'vol', 'amount', 'change', 'pct_chg']

### ✅ 月线数据
- **状态**: 成功
- **数据条数**: 30
- **响应时间**: 0.198s
- **描述**: 获取月线行情数据
- **参数**: `{'ts_code': '000001.SZ', 'freq': 'month', 'start_date': '20240101', 'end_date': '20251212'}`
- **数据列**: ['ts_code', 'trade_date', 'end_date', 'freq', 'open', 'high', 'low', 'close', 'pre_close', 'vol', 'amount', 'change', 'pct_chg']

## ⚠️ 旧API测试结果

### weekly API
- **实际结果**: ❌ 成功
- **预期结果**: ✅ 失败 (API已不可用)
- **测试结果**: ❌ 不符合预期
- **错误信息**: 成功

### monthly API
- **实际结果**: ❌ 成功
- **预期结果**: ✅ 失败 (API已不可用)
- **测试结果**: ❌ 不符合预期
- **错误信息**: 成功

