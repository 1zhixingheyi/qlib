# AkShare接口实测计划

## 📋 测试目标
对AkShare所有配置的接口进行实测，以实际返回数据为判断依据，记录接口的可用性和数据质量。

## 🗂️ 测试分类
基于现有配置，将接口分为以下几类进行测试：

### 1. 股票数据接口
- `stock_zh_a_hist` - A股历史数据
- `stock_zh_a_spot` - A股实时数据
- `stock_zh_index_daily` - 指数日线数据
- `stock_zh_a_daily` - A股日线数据
- `tool_trade_date_hist_sina` - 交易日历
- `stock_individual_spot_em` - 个股分时数据
- `stock_zh_a_spot_em` - 东方财富实时数据
- `stock_zh_a_minute` - 分钟级数据

### 2. 期货数据接口
- `futures_global_spot_em` - 全球期货实时
- `futures_zh_daily_sina` - 期货日线数据
- `futures_zh_spot` - 期货现货数据

### 3. 基金数据接口
- `fund_etf_spot_em` - ETF实时数据
- `fund_portfolio_hold_em` - 基金持仓数据
- `fund_open_fund_info_em` - 开放式基金信息

### 4. 宏观数据接口
- `macro_china_cpi` - 中国CPI数据
- `macro_china_gdp` - 中国GDP数据
- `macro_china_m2` - 中国M2数据
- `macro_china_pmi` - 中国PMI数据
- `macro_china_ppi` - 中国PPI数据
- `macro_us_jobless_claims` - 美国申请失业金人数

## 🧪 测试策略

### 测试维度
1. **接口可用性**: 是否能正常调用
2. **数据完整性**: 返回数据的字段完整性
3. **数据质量**: 数据格式、空值情况、异常值
4. **性能表现**: 响应时间
5. **参数要求**: 必需参数和可选参数

### 测试方法
1. **基础调用测试**: 使用默认参数调用
2. **参数组合测试**: 测试不同参数组合
3. **边界条件测试**: 测试极值参数
4. **数据格式验证**: 验证返回数据的格式
5. **错误处理测试**: 测试错误参数的处理

### 判断标准
- ✅ **可用**: 正常返回有效数据
- ⚠️ **部分可用**: 部分功能可用或有数据质量问题
- ❌ **不可用**: 无法调用或返回空数据
- 🔄 **不稳定**: 时而可用时而不可用

## 📝 测试记录格式

每个接口的测试记录包含：
- 接口名称和功能描述
- 测试时间
- 调用示例
- 返回数据样例
- 数据字段分析
- 可用性评级
- 问题和注意事项
- 推荐使用场景