# 综合API优先级清单 - Tushare为主、QMT为辅助、AKShare补充

## 🎯 数据源优先级策略

基于您的需求，我们采用以下分层优先级策略：

- **Level 1 (主要)**: Tushare - 标准化、高质量的核心数据
- **Level 2 (高频辅助)**: QMT - tick和分钟级高频数据
- **Level 3 (补充)**: AKShare - 其他数据补充和备用

## 📊 A股数据接口完整清单

### 1. 股票行情数据

#### 1.1 日线行情数据
```python
# Level 1: Tushare (主要数据源)
TUSHARE_DAILY_KLINE = {
    'interface': 'pro.daily',
    'description': 'A股日线行情数据',
    'priority': 1,
    'cost_points': 1,
    'data_quality': '⭐⭐⭐⭐⭐',
    'parameters': {
        'ts_code': '股票代码(如: 000001.SZ)',
        'trade_date': '交易日期(YYYYMMDD)',
        'start_date': '开始日期',
        'end_date': '结束日期'
    },
    'return_fields': [
        'ts_code', 'trade_date', 'open', 'high', 'low', 'close',
        'pre_close', 'change', 'pct_chg', 'vol', 'amount'
    ],
    'usage_notes': 'Tushare官方标准日线数据，质量最高，推荐作为主要数据源'
}

# Level 3: AKShare (补充数据源)
AKSHARE_DAILY_KLINE = {
    'interface': 'stock_zh_a_hist',
    'description': 'A股历史日线数据',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'parameters': {
        'symbol': '股票代码(如: 000001)',
        'period': '周期选择(daily, weekly, monthly)',
        'start_date': '开始日期(YYYYMMDD)',
        'end_date': '结束日期(YYYYMMDD)'
    },
    'return_fields': [
        '日期', '开盘', '收盘', '最高', '最低', '成交量', '成交额', '振幅', '涨跌幅', '涨跌额', '换手率'
    ],
    'usage_notes': '免费补充数据源，当Tushare积分不足时使用'
}
```

#### 1.2 分钟级高频数据 (1m/5m/15m)
```python
# Level 2: QMT (主要高频数据源)
QMT_MINUTE_KLINE = {
    'interface': 'xtdata.get_market_data',
    'description': '分钟级K线数据 (1m/5m/15m/30m)',
    'priority': 1,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐⭐⭐',
    'supported_frequencies': ['1m', '5m', '15m', '30m'],
    'parameters': {
        'stock_list': ['股票代码列表', '如: ["000001.SZ", "600000.SH"]'],
        'period': 'K线周期(1m, 5m, 15m, 30m, 1d)',
        'start_time': '开始时间(YYYYMMDD HH:MM:SS)',
        'end_time': '结束时间(YYYYMMDD HH:MM:SS)'
    },
    'return_fields': [
        'time', 'open', 'high', 'low', 'close', 'volume', 'amount',
        'settlement', 'open_interest', 'pre_close', 'suspend_flag'
    ],
    'usage_notes': 'QMT提供最权威的分钟级数据，支持1m、5m、15m等周期，是高频策略的首选'
}

# Level 3: AKShare (补充高频数据源)
AKSHARE_MINUTE_KLINE = {
    'interface': 'stock_zh_a_hist_min_em',
    'description': '分钟级K线数据(东财)',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'supported_frequencies': ['1m', '5m', '15m', '30m', '60m'],
    'parameters': {
        'symbol': '股票代码',
        'start_date': '开始日期和日期(YYYYMMDD)',
        'start_time': '开始时间(HHMM)',
        'end_date': '结束日期(YYYYMMDD)',
        'end_time': '结束时间(HHMM)',
        'period': '数据周期(1, 5, 15, 30, 60)'
    },
    'return_fields': [
        '时间', '开盘', '收盘', '最高', '最低', '成交量'
    ],
    'usage_notes': '东财分钟数据，可作为QMT的备用数据源'
}
```

#### 1.3 Tick级数据
```python
# Level 2: QMT (主要tick数据源)
QMT_TICK_DATA = {
    'interface': 'xtdata.get_market_data',
    'description': 'Tick级逐笔数据',
    'priority': 1,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐⭐⭐',
    'parameters': {
        'stock_list': ['股票代码列表'],
        'period': 'tick',
        'start_time': '开始时间(YYYYMMDD HH:MM:SS)',
        'end_time': '结束时间(YYYYMMDD HH:MM:SS)'
    },
    'return_fields': [
        'time', 'lastPrice', 'lastSettlementPrice', 'openInterest',
        'volume', 'turnover', 'askPrice1-5', 'askVolume1-5',
        'bidPrice1-5', 'bidVolume1-5'
    ],
    'usage_notes': '最权威的tick数据，支持Level2行情，是高频交易的核心数据源'
}

# Level 3: AKShare (补充tick数据源)
AKSHARE_TICK_DATA = {
    'interface': 'stock_zh_a_tick_tx',
    'description': 'tick级逐笔数据(腾讯)',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐',
    'parameters': {
        'symbol': '股票代码',
        'trade_date': '交易日期(YYYYMMDD)'
    },
    'return_fields': [
        '成交时间', '成交价', '成交量', '成交额', '买卖方向'
    ],
    'usage_notes': '腾讯tick数据，数据质量一般，仅作为备用选择'
}
```

### 2. 股票基础信息

#### 2.1 股票基本信息
```python
# Level 1: Tushare (主要数据源)
TUSHARE_STOCK_BASIC = {
    'interface': 'pro.stock_basic',
    'description': '股票基本信息',
    'priority': 1,
    'cost_points': 10,
    'data_quality': '⭐⭐⭐⭐⭐',
    'parameters': {
        'exchange': '交易所(SSE上交所/SZSE深交所)',
        'list_status': '上市状态(L上市/D退市)',
        'fields': '返回字段控制'
    },
    'return_fields': [
        'ts_code', 'symbol', 'name', 'area', 'industry', 'market',
        'list_date', 'fullname', 'enname', 'exchange', 'curr_type',
        'list_status', 'out_date', 'act_class', 'act_name', 'act_ent_type'
    ],
    'usage_notes': '一次性调用，建立股票基础信息库'
}

# Level 3: AKShare (补充数据源)
AKSHARE_STOCK_BASIC = {
    'interface': 'stock_info_a_code_name',
    'description': 'A股代码名称对照',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'parameters': {
        'indicator': '标准指标(如: 深交所A股/SSE上交所)'
    },
    'return_fields': [
        'code', 'name'
    ],
    'usage_notes': '基础代码对照，可作为Tushare的补充'
}
```

### 3. 复权因子数据

#### 3.1 复权因子
```python
# Level 1: Tushare (主要数据源)
TUSHARE_ADJ_FACTOR = {
    'interface': 'pro.adj_factor',
    'description': '复权因子',
    'priority': 1,
    'cost_points': 1,
    'data_quality': '⭐⭐⭐⭐⭐',
    'parameters': {
        'ts_code': '股票代码',
        'trade_date': '交易日期',
        'start_date': '开始日期',
        'end_date': '结束日期'
    },
    'return_fields': [
        'ts_code', 'trade_date', 'adj_factor'
    ],
    'usage_notes': 'Tushare官方复权因子，准确性最高'
}

# Level 3: AKShare (补充数据源)
AKSHARE_ADJ_FACTOR = {
    'interface': 'stock_zh_a_hist',
    'description': '前复权历史数据',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'parameters': {
        'symbol': '股票代码',
        'period': 'daily',
        'adjust': 'qfq',  # 前复权
        'start_date': '开始日期',
        'end_date': '结束日期'
    },
    'return_fields': [
        '日期', '开盘', '收盘', '最高', '最低', '成交量(已复权)'
    ],
    'usage_notes': '东财前复权数据，可作为复权计算的补充'
}
```

### 4. 财务数据

#### 4.1 财务报表
```python
# Level 1: Tushare (主要数据源)
TUSHARE_INCOME = {
    'interface': 'pro.income',
    'description': '利润表',
    'priority': 1,
    'cost_points': 20,
    'data_quality': '⭐⭐⭐⭐⭐',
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
        'revenue', 'int_income', 'prem_earned', 'comm_income',
        'n_commis_income', 'n_oth_b_income', 'n_oth_r_income',
        'total_cogs', 'oper_cost', 'biz_tax_surchg', 'sell_exp',
        'admin_exp', 'fin_exp', 'assets_impair_loss', 'credit_impair_loss'
    ],
    'usage_notes': '详细的利润表数据，积分消耗较大，建议重点使用'
}

# Level 3: AKShare (补充数据源)
AKSHARE_FINANCIAL_REPORT = {
    'interface': 'stock_financial_analysis_by_report_em',
    'description': '财务指标分析(东财)',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'parameters': {
        'symbol': '股票代码',
        'period': '报告期'
    },
    'return_fields': [
        '报告日期', '每股收益', '每股净资产', '净资产收益率',
        '净利润增长率', '营业收入增长率', '资产负债率'
    ],
    'usage_notes': '东财财务指标，免费补充Tushare财务数据'
}
```

### 5. 指数数据

#### 5.1 指数行情
```python
# Level 1: Tushare (主要数据源)
TUSHARE_INDEX_DAILY = {
    'interface': 'pro.index_daily',
    'description': '指数日线行情',
    'priority': 1,
    'cost_points': 1,
    'data_quality': '⭐⭐⭐⭐⭐',
    'parameters': {
        'ts_code': '指数代码(如: 000001.SH)',
        'trade_date': '交易日期',
        'start_date': '开始日期',
        'end_date': '结束日期'
    },
    'return_fields': [
        'ts_code', 'trade_date', 'close', 'open', 'high', 'low',
        'pre_close', 'change', 'pct_chg', 'vol', 'amount'
    ],
    'usage_notes': '主要指数的官方数据，包括上证指数、深证指数等'
}

# Level 3: AKShare (补充数据源)
AKSHARE_INDEX_DATA = {
    'interface': 'stock_zh_index_daily',
    'description': '指数日线数据(新浪)',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'parameters': {
        'symbol': '指数代码'
    },
    'return_fields': [
        'date', 'open', 'high', 'low', 'close', 'volume', 'amount'
    ],
    'usage_notes': '新浪指数数据，可作为Tushare的补充'
}
```

### 6. 资金流向数据

#### 6.1 主力资金流入
```python
# Level 3: AKShare (主要数据源 - Tushare无对应接口)
AKSHARE_MONEY_FLOW = {
    'interface': 'stock_zh_a_gdhs',
    'description': '沪深A股个股资金流向(东财)',
    'priority': 1,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'parameters': {
        'symbol': '股票代码'
    },
    'return_fields': [
        '代码', '名称', '最新价', '涨跌幅', '主力净流入',
        '超大单净流入', '大单净流入', '中单净流入', '小单净流入',
        '主力净流入占比', '超大单净流入占比', '大单净流入占比',
        '中单净流入占比', '小单净流入占比'
    ],
    'usage_notes': '东财资金流向数据，Tushare没有对应接口，AKShare是主要选择'
}
```

### 7. 宏观数据

#### 7.1 货币供应量
```python
# Level 1: Tushare (主要数据源)
TUSHARE_MONEY_SUPPLY = {
    'interface': 'pro.shibor',
    'description': 'SHIBOR利率数据',
    'priority': 1,
    'cost_points': 1,
    'data_quality': '⭐⭐⭐⭐⭐',
    'parameters': {
        'start_date': '开始日期',
        'end_date': '结束日期'
    },
    'return_fields': [
        'date', 'on', '1w', '2w', '1m', '3m', '6m', '9m', '1y'
    ],
    'usage_notes': '官方SHIBOR利率数据'
}

# Level 3: AKShare (补充数据源)
AKSHARE_MACRO_ECONOMY = {
    'interface': 'macro_china_gdp',
    'description': '中国GDP数据',
    'priority': 3,
    'cost_points': 0,
    'data_quality': '⭐⭐⭐',
    'parameters': {
        'year': '年份(可选)'
    },
    'return_fields': [
        '统计年度', '国内生产总值', '第一产业增加值', '第二产业增加值',
        '第三产业增加值', '人均国内生产总值'
    ],
    'usage_notes': '宏观经济数据补充'
}
```

## 🔧 数据源使用策略

### 策略1: 高优先级数据 (主要使用)
```python
HIGH_PRIORITY_INTERFACES = {
    'daily_kline': 'TUSHARE_DAILY_KLINE',
    'stock_basic': 'TUSHARE_STOCK_BASIC',
    'adj_factor': 'TUSHARE_ADJ_FACTOR',
    'minute_kline': 'QMT_MINUTE_KLINE',
    'tick_data': 'QMT_TICK_DATA'
}
```

### 策略2: 中优先级数据 (按需使用)
```python
MEDIUM_PRIORITY_INTERFACES = {
    'financial_data': 'TUSHARE_INCOME',
    'index_data': 'TUSHARE_INDEX_DAILY',
    'macro_data': 'TUSHARE_MONEY_SUPPLY'
}
```

### 策略3: 补充数据 (备用选择)
```python
SUPPLEMENT_INTERFACES = {
    'backup_daily': 'AKSHARE_DAILY_KLINE',
    'backup_minute': 'AKSHARE_MINUTE_KLINE',
    'money_flow': 'AKSHARE_MONEY_FLOW',
    'backup_basic': 'AKSHARE_STOCK_BASIC',
    'backup_adj': 'AKSHARE_ADJ_FACTOR'
}
```

## 💰 2000积分优化分配

### 推荐积分分配方案
```python
POINTS_ALLOCATION_2000 = {
    # 核心基础数据 - 一次性调用
    'stock_basic': 10,           # 股票基本信息

    # 日线数据 - 核心回测数据
    'daily_kline': 800,          # 800只股票日线数据

    # 复权因子 - 价格复权必需
    'adj_factor': 200,           # 200只股票复权因子

    # 财务数据 - 选择重点股票
    'financial_data': 600,       # 30家公司财务数据(20积分/家)

    # 指数和宏观数据
    'index_macro': 200,          # 指数和宏观数据

    # 备用积分
    'buffer': 190,               # 灵活使用

    'total': 2000
}
```

### 优先级调用顺序
```python
CALL_SEQUENCE = [
    # 第1步: 基础信息 (一次性)
    'stock_basic',               # 建立股票基础信息库

    # 第2步: 核心行情 (主要使用)
    'daily_kline',              # 日线数据(核心)
    'adj_factor',               # 复权因子

    # 第3步: 补充数据 (按需)
    'index_macro',              # 指数和宏观
    'financial_data',           # 重点股票财务数据

    # 第4步: 备用积分 (灵活)
    'buffer_usage'              # 应急使用
]
```

## 🚀 实施建议

### 集成架构设计
```python
class HybridDataManager:
    def __init__(self):
        self.tushare_client = TushareClient()    # 主要数据源
        self.qmt_client = QMTClient()            # 高频数据源
        self.akshare_client = AKShareClient()     # 补充数据源

    def get_daily_kline(self, stock_code, start_date, end_date):
        """
        获取日线数据的智能选择逻辑
        """
        try:
            # 优先使用Tushare
            return self.tushare_client.get_daily_kline(
                stock_code, start_date, end_date
            )
        except PointsExhaustedException:
            # 积分不足时使用AKShare
            return self.akshare_client.get_daily_kline(
                stock_code, start_date, end_date
            )

    def get_minute_kline(self, stock_code, period, start_time, end_time):
        """
        获取分钟级数据的智能选择逻辑
        """
        try:
            # 优先使用QMT
            return self.qmt_client.get_minute_kline(
                stock_code, period, start_time, end_time
            )
        except QMTUnavailableException:
            # QMT不可用时使用AKShare
            return self.akshare_client.get_minute_kline(
                stock_code, period, start_time, end_time
            )
```

通过这种分层策略，您可以在2000积分限制下获得最优的数据质量和覆盖面，同时确保高频数据的需求得到满足。