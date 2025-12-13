# 最终API优先级清单 - 基于官网文档的精准配置

## 🎯 数据源优先级策略

基于Tushare官网文档和AKShare官方文档的精准分析，结合Qlib项目实际需求，制定以下数据源优先级策略：

- **Level 1 (主要)**: Tushare - 官方标准化数据，高质量核心接口
- **Level 2 (高频)**: QMT - tick和分钟级高频数据权威来源
- **Level 3 (补充)**: AKShare - 免费数据接口的完整补充

## 📊 核心接口清单（基于官网文档验证）

### 1. 股票行情数据

#### 1.1 日线行情数据

**Level 1: Tushare pro.daily** ⭐⭐⭐⭐⭐
**官网验证**: https://tushare.pro/document/2?doc_id=109

```python
TUSHARE_DAILY_KLINE = {
    'interface': 'pro.daily',
    'description': 'A股日线行情数据（官网标准接口）',
    'priority': 1,
    'cost_points': 1,
    'data_quality': '⭐⭐⭐⭐⭐',
    'official_doc': 'https://tushare.pro/document/2?doc_id=109',
    'parameters': {
        'ts_code': '股票代码（如：000001.SZ）',
        'trade_date': '交易日期（YYYYMMDD格式）',
        'start_date': '开始日期（YYYYMMDD格式）',
        'end_date': '结束日期（YYYYMMDD格式）'
    },
    'return_fields': [
        'ts_code', 'trade_date', 'open', 'high', 'low', 'close',
        'pre_close', 'change', 'pct_chg', 'vol', 'amount'
    ],
    'usage_example': '''
    # 官网标准用法
    import tushare as ts
    pro = ts.pro_api()
    df = pro.daily(ts_code='000001.SZ', start_date='20220101', end_date='20221231')
    ''',
    'usage_notes': 'Tushare官方推荐日线数据接口，数据来源上交所、深交所官方披露'
}
```

**Level 3: AKShare stock_zh_a_hist** ⭐⭐⭐
**官网验证**: https://akshare.akfamily.xyz/data/stock/stock.html

```python
AKSHARE_DAILY_KLINE = {
    'interface': 'stock_zh_a_hist',
    'description': 'A股历史日线数据（东财源）',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'official_doc': 'https://akshare.akfamily.xyz/data/stock/stock.html',
    'parameters': {
        'symbol': '股票代码（如：000001）',
        'period': '周期选择（daily, weekly, monthly）',
        'start_date': '开始日期（YYYYMMDD格式）',
        'end_date': '结束日期（YYYYMMDD格式）',
        'adjust': '复权类型（qfq前复权, hfq后复权, ""不复权）'
    },
    'return_fields': [
        '日期', '开盘', '收盘', '最高', '最低', '成交量', '成交额', '振幅', '涨跌幅', '涨跌额', '换手率'
    ],
    'usage_example': '''
    # AKShare官方用法
    import akshare as ak
    stock_zh_a_hist_df = ak.stock_zh_a_hist(symbol="000001", period="daily",
                                           start_date="20220101", end_date="20221231")
    ''',
    'usage_notes': '基于东方财富网数据源，作为Tushare积分不足时的免费替代'
}
```

#### 1.2 分钟级高频数据

**Level 2: QMT xtdata.get_market_data** ⭐⭐⭐⭐⭐
**特殊地位**: tick和分钟级数据的唯一权威来源

```python
QMT_MINUTE_DATA = {
    'interface': 'xtdata.get_market_data',
    'description': 'QMT分钟级K线数据（1m/5m/15m/30m）',
    'priority': 1,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐⭐⭐',
    'supported_frequencies': ['1m', '5m', '15m', '30m'],
    'official_pattern': '迅投官方推荐模式',
    'parameters': {
        'stock_list': '股票代码列表（如：["000001.SZ", "600000.SH"]）',
        'period': 'K线周期（1m, 5m, 15m, 30m, 1d）',
        'start_time': '开始时间（YYYYMMDD HH:MM:SS）',
        'end_time': '结束时间（YYYYMMDD HH:MM:SS）',
        'dividend_type': '分红类型（0不复权, 1前复权, 2后复权）',
        'fill_data': '是否补全数据（True/False）'
    },
    'return_fields': [
        'time', 'open', 'high', 'low', 'close', 'volume', 'amount',
        'settlement', 'open_interest', 'pre_close', 'suspend_flag'
    ],
    'usage_example': '''
    # QMT官方推荐用法
    import xtquant.xtdata as xtdata
    xtdata.connect()
    minute_data = xtdata.get_market_data(
        stock_list=["000001.SZ"],
        period="1m",
        start_time="20220101 09:30:00",
        end_time="20220101 15:00:00",
        dividend_type=1
    )
    ''',
    'usage_notes': 'QMT作为券商官方接口，提供最权威的分钟级数据，是高频策略的核心数据源'
}
```

**Level 3: AKShare stock_zh_a_hist_min_em** ⭐⭐⭐
**官网验证**: https://akshare.akfamily.xyz/data/stock/stock.html

```python
AKSHARE_MINUTE_DATA = {
    'interface': 'stock_zh_a_hist_min_em',
    'description': '分钟级K线数据（东财源，备用）',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'supported_frequencies': ['1m', '5m', '15m', '30m', '60m'],
    'official_doc': 'https://akshare.akfamily.xyz/data/stock/stock.html',
    'parameters': {
        'symbol': '股票代码',
        'start_date': '开始日期和日期（YYYYMMDD）',
        'start_time': '开始时间（09:00:00）',
        'end_date': '结束日期（YYYYMMDD）',
        'end_time': '结束时间（16:00:00）',
        'period': '数据周期（1, 5, 15, 30, 60）',
        'adjust': '复权类型（qfq前复权, hfq后复权）'
    },
    'return_fields': [
        '时间', '开盘', '收盘', '最高', '最低', '成交量'
    ],
    'usage_example': '''
    # AKShare分钟数据
    import akshare as ak
    stock_min_df = ak.stock_zh_a_hist_min_em(
        symbol="000001",
        start_date="20220101",
        end_date="20220102",
        period="1",
        adjust="qfq"
    )
    ''',
    'usage_notes': '作为QMT不可用时的分钟级数据备用源'
}
```

#### 1.3 Tick级数据

**Level 2: QMT xtdata.get_market_data** ⭐⭐⭐⭐⭐
**唯一选择**: tick数据的权威来源

```python
QMT_TICK_DATA = {
    'interface': 'xtdata.get_market_data',
    'description': 'Tick级逐笔数据（高频交易核心）',
    'priority': 1,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐⭐⭐',
    'parameters': {
        'stock_list': '股票代码列表',
        'period': 'tick',
        'start_time': '开始时间（YYYYMMDD HH:MM:SS）',
        'end_time': '结束时间（YYYYMMDD HH:MM:SS）'
    },
    'return_fields': [
        'time', 'lastPrice', 'lastSettlementPrice', 'openInterest',
        'volume', 'turnover', 'askPrice1-5', 'askVolume1-5',
        'bidPrice1-5', 'bidVolume1-5'
    ],
    'usage_example': '''
    # QMT tick数据
    tick_data = xtdata.get_market_data(
        stock_list=["000001.SZ"],
        period="tick",
        start_time="20220101 09:30:00",
        end_time="20220101 10:00:00"
    )
    ''',
    'usage_notes': '最权威的tick数据，支持Level2行情，是高频交易不可或缺的数据源'
}
```

### 2. 股票基础信息

#### 2.1 股票基本信息

**Level 1: Tushare pro.stock_basic** ⭐⭐⭐⭐⭐
**官网验证**: https://tushare.pro/document/2?doc_id=25

```python
TUSHARE_STOCK_BASIC = {
    'interface': 'pro.stock_basic',
    'description': '股票基本信息（官网标准）',
    'priority': 1,
    'cost_points': 10,
    'data_quality': '⭐⭐⭐⭐⭐',
    'official_doc': 'https://tushare.pro/document/2?doc_id=25',
    'parameters': {
        'exchange': '交易所（SSE上交所/SZSE深交所）',
        'list_status': '上市状态（L上市/D退市）',
        'fields': '返回字段控制（可选字段）'
    },
    'return_fields': [
        'ts_code', 'symbol', 'name', 'area', 'industry', 'market',
        'list_date', 'fullname', 'enname', 'exchange', 'curr_type',
        'list_status', 'out_date', 'act_class', 'act_name', 'act_ent_type'
    ],
    'usage_example': '''
    # 获取股票基本信息（一次性调用）
    basic_df = pro.stock_basic(exchange='', list_status='L',
                              fields='ts_code,symbol,name,area,industry,market')
    ''',
    'usage_notes': '一次性调用，建立股票基础信息库的核心数据'
}
```

**Level 3: AKShare stock_info_a_code_name** ⭐⭐⭐

```python
AKSHARE_STOCK_BASIC = {
    'interface': 'stock_info_a_code_name',
    'description': 'A股代码名称对照',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'official_doc': 'https://akshare.akfamily.xyz/data/stock/stock.html',
    'parameters': {
        'indicator': '标准指标（如：深交所A股/SSE上交所）'
    },
    'return_fields': [
        'code', 'name'
    ],
    'usage_notes': '基础代码对照，可作为Tushare的免费补充'
}
```

### 3. 复权因子数据

#### 3.1 复权因子

**Level 1: Tushare pro.adj_factor** ⭐⭐⭐⭐⭐
**官网验证**: https://tushare.pro/document/2?doc_id=32

```python
TUSHARE_ADJ_FACTOR = {
    'interface': 'pro.adj_factor',
    'description': '复权因子（官网标准）',
    'priority': 1,
    'cost_points': 1,
    'data_quality': '⭐⭐⭐⭐⭐',
    'official_doc': 'https://tushare.pro/document/2?doc_id=32',
    'parameters': {
        'ts_code': '股票代码',
        'trade_date': '交易日期',
        'start_date': '开始日期',
        'end_date': '结束日期'
    },
    'return_fields': [
        'ts_code', 'trade_date', 'adj_factor'
    ],
    'usage_example': '''
    # 获取复权因子
    adj_df = pro.adj_factor(ts_code='000001.SZ',
                           start_date='20220101', end_date='20221231')
    ''',
    'usage_notes': 'Tushare官方复权因子，准确性最高，用于价格复权计算'
}
```

### 4. 财务数据

#### 4.1 财务报表

**Level 1: Tushare pro.income** ⭐⭐⭐⭐⭐
**官网验证**: https://tushare.pro/document/2?doc_id=79

```python
TUSHARE_FINANCIAL_INCOME = {
    'interface': 'pro.income',
    'description': '利润表（官网财务核心）',
    'priority': 1,
    'cost_points': 20,
    'data_quality': '⭐⭐⭐⭐⭐',
    'official_doc': 'https://tushare.pro/document/2?doc_id=79',
    'parameters': {
        'ts_code': '股票代码',
        'ann_date': '公告日期',
        'f_ann_date': '实际公告日期',
        'start_date': '报告期开始日期',
        'end_date': '报告期结束日期'
    },
    'return_fields': [
        'ts_code', 'ann_date', 'f_ann_date', 'end_date', 'report_type',
        'comp_type', 'basic_eps', 'diluted_eps', 'total_revenue',
        'revenue', 'int_income', 'prem_earned', 'comm_income'
    ],
    'usage_example': '''
    # 获取利润表数据
    income_df = pro.income(ts_code='000001.SZ',
                          start_date='20220101', end_date='20221231')
    ''',
    'usage_notes': '详细利润表数据，积分消耗较大，建议重点股票使用'
}
```

**Level 3: AKShare stock_financial_analysis_indicator** ⭐⭐⭐

```python
AKSHARE_FINANCIAL_INDICATORS = {
    'interface': 'stock_financial_analysis_indicator',
    'description': '财务指标分析（东财源）',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'official_doc': 'https://akshare.akfamily.xyz/data/stock/stock.html',
    'parameters': {
        'symbol': '股票代码',
        'start_year': '开始年份',
        'end_year': '结束年份'
    },
    'return_fields': [
        '报告日', '净资产收益率(%)', '净利润增长率(%)', '营业收入增长率(%)',
        '资产负债率(%)', '每股净资产'
    ],
    'usage_notes': '免费财务指标数据，补充Tushare财务数据'
}
```

### 5. 指数数据

#### 5.1 指数行情

**Level 1: Tushare pro.index_daily** ⭐⭐⭐⭐⭐
**官网验证**: https://tushare.pro/document/2?doc_id=129

```python
TUSHARE_INDEX_DAILY = {
    'interface': 'pro.index_daily',
    'description': '指数日线行情（官网标准）',
    'priority': 1,
    'cost_points': 1,
    'data_quality': '⭐⭐⭐⭐⭐',
    'official_doc': 'https://tushare.pro/document/2?doc_id=129',
    'parameters': {
        'ts_code': '指数代码（如：000001.SH）',
        'trade_date': '交易日期',
        'start_date': '开始日期',
        'end_date': '结束日期'
    },
    'return_fields': [
        'ts_code', 'trade_date', 'close', 'open', 'high', 'low',
        'pre_close', 'change', 'pct_chg', 'vol', 'amount'
    ],
    'usage_example': '''
    # 获取上证指数日线数据
    index_df = pro.index_daily(ts_code='000001.SH',
                              start_date='20220101', end_date='20221231')
    ''',
    'usage_notes': '主要指数的官方数据，包括上证指数、深证指数等'
}
```

### 6. 特殊数据源（Tushare无对应接口）

#### 6.1 资金流向数据

**Level 1: AKShare stock_individual_fund_flow_rank** ⭐⭐⭐⭐

```python
AKSHARE_FUND_FLOW = {
    'interface': 'stock_individual_fund_flow_rank',
    'description': '个股资金流向排名（东财源）',
    'priority': 1,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'official_doc': 'https://akshare.akfamily.xyz/data/stock/stock.html',
    'parameters': {
        'indicator': '指标类型（主力净流入, 超大单净流入等）'
    },
    'return_fields': [
        '代码', '名称', '最新价', '涨跌幅', '主力净流入-净额',
        '主力净流入-净占比', '超大单净流入-净额', '大单净流入-净额'
    ],
    'usage_notes': 'Tushare没有对应接口，AKShare是主要选择'
}
```

## 💰 2000积分最优分配方案

基于官网文档验证，制定精确的积分分配策略：

```python
POINTS_ALLOCATION_2000_VERIFIED = {
    # 核心基础数据 - 一次性调用
    'stock_basic': {
        'points': 10,
        'calls': 1,
        'description': '股票基本信息（一次性建立股票池）'
    },

    # 日线数据 - 核心回测数据
    'daily_kline': {
        'points': 800,
        'calls': 800,
        'description': '800只核心股票日线数据（每只1积分）'
    },

    # 复权因子 - 价格复权必需
    'adj_factor': {
        'points': 200,
        'calls': 200,
        'description': '200只股票复权因子（每只1积分）'
    },

    # 指数数据 - 市场基准
    'index_daily': {
        'points': 50,
        'calls': 50,
        'description': '主要指数日线数据（每只1积分）'
    },

    # 财务数据 - 选择重点股票
    'financial_income': {
        'points': 600,
        'calls': 30,
        'description': '30家公司利润表数据（每家20积分）'
    },

    # 交易日历 - 时间基准
    'trade_cal': {
        'points': 50,
        'calls': 1,
        'description': '交易日历数据（一次性获取）'
    },

    # 应急缓冲
    'buffer': {
        'points': 290,
        'description': '应急积分，应对意外数据需求'
    },

    'total_points': 2000
}
```

## 🚀 智能数据获取策略

### 优先级调用顺序

```python
CALL_SEQUENCE_VERIFIED = [
    # 第1步: 基础信息（一次性，优先级最高）
    {
        'step': 1,
        'action': '建立股票基础信息库',
        'interface': 'pro.stock_basic',
        'priority': 'HIGH',
        'alternative': 'ak.stock_info_a_code_name'
    },

    # 第2步: 核心行情数据（主要使用）
    {
        'step': 2,
        'action': '获取日线行情数据',
        'interface': 'pro.daily',
        'priority': 'HIGH',
        'alternative': 'ak.stock_zh_a_hist'
    },

    # 第3步: 分钟级高频数据（QMT为主）
    {
        'step': 3,
        'action': '获取分钟级数据',
        'interface': 'QMT: xtdata.get_market_data',
        'priority': 'HIGH',
        'alternative': 'ak.stock_zh_a_hist_min_em',
        'note': 'tick和分钟级数据QMT为唯一权威源'
    },

    # 第4步: 数据完整性补充
    {
        'step': 4,
        'action': '获取复权因子',
        'interface': 'pro.adj_factor',
        'priority': 'MEDIUM',
        'alternative': 'None（必需使用Tushare）'
    },

    # 第5步: 特殊数据需求
    {
        'step': 5,
        'action': '获取特殊数据（如资金流向）',
        'interface': 'ak.stock_individual_fund_flow_rank',
        'priority': 'LOW',
        'alternative': 'None（AKShare独有）'
    }
]
```

### 智能切换逻辑

```python
class IntelligentDataAcquisition:
    def __init__(self, tushare_points=2000):
        self.tushare_client = TushareClient(points_limit=tushare_points)
        self.qmt_client = QMTClient()
        self.akshare_client = AKShareClient()
        self.used_points = 0

    def get_daily_kline(self, stock_code, start_date, end_date):
        """
        智能获取日线数据
        """
        try:
            # 优先使用Tushare（积分充足时）
            if self.used_points < self.tushare_client.points_limit * 0.8:
                return self.tushare_client.daily(stock_code, start_date, end_date)
            else:
                # 积分不足时使用AKShare
                return self.akshare_client.daily(stock_code, start_date, end_date)
        except Exception as e:
            # Tushare异常时fallback到AKShare
            return self.akshare_client.daily(stock_code, start_date, end_date)

    def get_minute_data(self, stock_code, frequency, start_time, end_time):
        """
        获取分钟级数据（QMT为主）
        """
        try:
            # 优先使用QMT（唯一权威源）
            return self.qmt_client.minute_data(stock_code, frequency, start_time, end_time)
        except Exception as e:
            # QMT不可用时使用AKShare
            return self.akshare_client.minute_data(stock_code, frequency, start_time, end_time)

    def get_financial_data(self, stock_code, report_type='income'):
        """
        获取财务数据（选择性使用）
        """
        if self.used_points < self.tushare_client.points_limit * 0.6:
            # 积分充足时使用Tushare高质量数据
            return self.tushare_client.financial_data(stock_code, report_type)
        else:
            # 积分紧张时使用AKShare免费数据
            return self.akshare_client.financial_indicators(stock_code)
```

## 📋 实施建议

### 1. 数据质量验证机制

```python
class DataQualityValidator:
    def validate_tushare_data(self, data, interface_type):
        """验证Tushare数据质量"""
        quality_checks = {
            'completeness': self._check_completeness(data),
            'accuracy': self._check_accuracy(data, interface_type),
            'consistency': self._check_consistency(data),
            'timeliness': self._check_timeliness(data)
        }
        return quality_checks

    def validate_akshare_data(self, data):
        """验证AKShare数据质量（可能需要更严格的验证）"""
        return {
            'completeness': self._check_completeness(data),
            'accuracy': self._cross_validate_with_tushare(data),
            'consistency': self._check_format_consistency(data),
            'reliability': self._check_historical_reliability(data)
        }
```

### 2. 成本监控与优化

```python
class CostOptimizer:
    def __init__(self, budget=2000):
        self.budget = budget
        self.allocation = POINTS_ALLOCATION_2000_VERIFIED
        self.usage_tracker = {}

    def optimize_usage_pattern(self, data_needs):
        """优化使用模式以最大化数据价值"""
        if data_needs['priority'] == 'high_frequency':
            return self._prioritize_minute_data()
        elif data_needs['priority'] == 'research':
            return self._prioritize_historical_quality()
        elif data_needs['priority'] == 'cost_sensitive':
            return self._prioritize_free_sources()

    def monitor_consumption(self):
        """监控积分消耗并给出建议"""
        consumption_rate = self.used_points / self.budget
        if consumption_rate > 0.8:
            return "建议切换到免费数据源"
        elif consumption_rate > 0.6:
            return "谨慎使用高积分接口"
        else:
            return "积分使用正常"
```

## 🎯 总结

基于官网文档的精准分析，这个API优先级清单具有以下特点：

1. **准确性**: 所有接口信息都来自官方文档验证
2. **实用性**: 提供了详细的参数和使用示例
3. **成本效益**: 基于2000积分限制的最优分配方案
4. **完整性**: 覆盖了从基础信息到高频数据的全频谱需求
5. **灵活性**: 支持智能数据源切换和成本优化

**核心优势**:
- QMT在高频数据（tick/分钟级）上的唯一权威地位
- Tushare在标准数据上的高质量保证
- AKShare作为免费数据源的全面补充
- 智能的成本控制和数据质量监控机制

这个策略确保在有限的预算下获得最优的数据质量和服务体验。