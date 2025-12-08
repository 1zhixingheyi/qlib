# QMT集成文档

## 概述

QMT (迅投MiniQMT) 是专业的量化交易平台，提供实时行情数据和高频交易接口。qlib的QMT集成模块将QMT的能力与qlib的量化框架相结合，为用户提供完整的A股实盘交易解决方案。

## 功能特性

### 数据获取能力
- **实时行情数据**：支持tick级、分钟级实时行情
- **历史数据查询**：支持完整的历史K线数据
- **高频数据支持**：tick级逐笔成交数据
- **多市场覆盖**：沪深两市全市场股票数据
- **深度行情**：买卖盘口数据（需权限）

### 交易执行能力
- **实盘交易**：支持真实的股票买卖下单
- **多种订单类型**：市价单、限价单、最优价单
- **订单管理**：下单、撤单、状态查询
- **风险管理**：内置风险控制和资金管理
- **持仓管理**：实时持仓同步和查询

### 策略集成
- **qlib策略兼容**：无缝支持qlib策略框架
- **信号转换**：自动将qlib决策转换为QMT交易指令
- **实时执行**：支持策略信号的实时执行
- **状态同步**：投资组合状态实时同步

## 安装和配置

### 前置条件

1. **安装QMT**：
   - 下载并安装迅投MiniQMT客户端
   - 获取有效的QMT交易账号（模拟或实盘）

2. **安装依赖**：
   ```bash
   pip install qlib
   # QMT xtquant模块需要从QMT安装目录中获取
   ```

3. **环境配置**：
   - 将QMT安装目录下的Python库添加到系统路径
   - 确保QMT客户端可以正常登录

### 基本配置

创建配置文件 `config.yaml`：

```yaml
qmt:
  qmt_path: "C:/QMT"  # QMT安装路径
  session_id: 0       # 会话ID
  account:
    account_id: "your_account_id"

data:
  provider_type: "QMTDataProvider"
  default_frequency: "1d"
  instruments:
    - "000001.SZ"
    - "600000.SH"
```

## 快速开始

### 1. 初始化QMT组件

```python
from qlib.contrib.qmt import QMTDataProvider, QMTTrader, QMTStrategyAdapter

# 初始化数据提供者
data_provider = QMTDataProvider(
    qmt_path="C:/QMT",
    session_id=0
)

# 初始化交易接口
trader = QMTTrader(
    session_id=0,
    account_id="your_account_id"
)

# 初始化策略适配器
adapter = QMTStrategyAdapter(
    qmt_data_provider=data_provider,
    qmt_trader=trader
)
```

### 2. 获取市场数据

```python
# 获取K线数据
data = data_provider.get_market_data(
    instruments=["000001.SZ", "600000.SH"],
    fields=['open', 'high', 'low', 'close', 'volume'],
    frequency='1d',
    count=100
)

# 获取tick数据
tick_data = data_provider.get_tick_data(
    instruments=["000001.SZ"],
    count=1000
)
```

### 3. 执行交易

```python
from qlib.backtest.decision import Order, OrderDir

# 创建买入订单
buy_order = Order(
    stock_id="000001.SZ",
    amount=1000,  # 1000股
    direction=OrderDir.BUY
)

# 执行订单
result = adapter.execute_strategy_decisions([buy_order])

if result[0]['success']:
    print(f"订单成功执行: {result[0]['order_id']}")
else:
    print(f"订单执行失败: {result[0]['error']}")
```

### 4. 查询账户状态

```python
# 查询持仓
positions = trader.get_positions()
print(f"当前持仓: {positions}")

# 查询账户信息
account = trader.get_account_info()
print(f"账户信息: {account}")
```

## 使用示例

### 双均线策略

参考 `simple_strategy.py` 文件，这是一个基于双均线的简单策略：

```python
# 运行双均线策略
python examples/qmt/simple_strategy.py
```

该策略使用5日和20日移动平均线：
- 金叉（短期均线上穿长期均线）时买入
- 死叉（短期均线下穿长期均线）时卖出

### 高频交易策略

参考 `high_frequency_example.py` 文件，展示如何进行tick级高频交易：

```python
# 运行高频交易策略
python examples/qmt/high_frequency_example.py
```

该策略基于tick数据的动量变化进行交易。

## API参考

### QMTDataProvider

数据提供者类，负责从QMT获取行情数据。

#### 主要方法

- `get_market_data()`: 获取K线数据
- `get_tick_data()`: 获取tick数据
- `get_order_book()`: 获取盘口数据
- `subscribe_realtime()`: 订阅实时行情

```python
# 获取日线数据
daily_data = data_provider.get_market_data(
    instruments=["000001.SZ"],
    fields=['close', 'volume'],
    frequency='1d',
    start_date="2023-01-01",
    end_date="2023-12-31"
)

# 订阅实时数据
data_provider.subscribe_realtime(
    instruments=["000001.SZ"],
    frequency='tick',
    callback=lambda data: print(data)
)
```

### QMTTrader

交易接口类，负责执行交易操作。

#### 主要方法

- `place_order()`: 下单交易
- `cancel_order()`: 撤销订单
- `get_order_status()`: 查询订单状态
- `get_positions()`: 查询持仓
- `get_account_info()`: 查询账户信息

```python
# 限价买入
order_id = trader.place_order(
    instrument="000001.SZ",
    direction="buy",
    amount=1000,
    order_type="limit",
    price=10.50
)

# 查询订单状态
status = trader.get_order_status(order_id)
print(f"订单状态: {status}")
```

### QMTStrategyAdapter

策略适配器类，连接qlib策略与QMT交易。

#### 主要方法

- `execute_strategy_decisions()`: 执行策略决策
- `get_portfolio_status()`: 获取投资组合状态
- `update_order_status()`: 更新订单状态

## 风险管理

### 内置风险控制

1. **资金限制**：
   - 单笔订单金额限制
   - 日累计下单金额限制

2. **持仓限制**：
   - 单只股票持仓比例限制
   - 最大持仓数量限制

3. **价格检查**：
   - 涨跌停价格检查
   - 价格合理性验证

4. **交易时间检查**：
   - 只在交易时间执行下单

### 配置风险管理

在配置文件中设置风险参数：

```yaml
strategy:
  risk_management:
    max_position_ratio: 0.1    # 最大持仓比例10%
    max_positions: 20          # 最大持仓数量20只
    stop_loss_ratio: 0.05      # 止损比例5%
    take_profit_ratio: 0.2     # 止盈比例20%
```

## 最佳实践

### 1. 连接管理

```python
# 使用try-finally确保连接正确关闭
try:
    data_provider = QMTDataProvider()
    trader = QMTTrader()

    # 执行交易逻辑
    pass

finally:
    data_provider.close()
    trader.disconnect()
```

### 2. 错误处理

```python
# 健壮的错误处理
try:
    result = adapter.execute_strategy_decisions([order])
    if result[0]['success']:
        # 处理成功情况
        pass
    else:
        # 处理失败情况
        logger.error(f"交易失败: {result[0]['error']}")
except Exception as e:
    logger.error(f"交易异常: {e}")
```

### 3. 日志记录

```python
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    filename='qmt_trading.log'
)

# 在代码中记录重要事件
logger.info(f"订单执行成功: {order_id}")
logger.warning(f"价格异常: {instrument} - {price}")
logger.error(f"连接失败: {e}")
```

## 常见问题

### Q1: 连接QMT失败怎么办？

**解决方案**：
1. 检查QMT客户端是否正常运行
2. 确认QMT路径配置正确
3. 检查xtquant模块是否正确安装
4. 确认会话ID没有被其他程序占用

### Q2: 下单失败的原因？

**可能原因**：
1. 账户资金不足
2. 非交易时间下单
3. 超出风险限制
4. 价格超出涨跌停范围
5. 交易数量不符合要求（需为100的整数倍）

### Q3: 如何处理实时数据延迟？

**建议**：
1. 使用tick级数据减少延迟
2. 在策略中考虑数据延迟因素
3. 使用本地缓存提高响应速度
4. 监控数据质量，及时处理异常数据

### Q4: 如何进行策略回测？

**方法**：
1. 使用历史数据进行回测
2. 使用qlib的backtest模块
3. 在实盘前进行充分的模拟测试
4. 对比回测和实盘结果的差异

## 扩展开发

### 自定义数据源

```python
class CustomQMTDataProvider(QMTDataProvider):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 自定义初始化

    def custom_data_method(self):
        # 实现自定义数据获取方法
        pass
```

### 自定义交易逻辑

```python
class CustomStrategyAdapter(QMTStrategyAdapter):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 自定义初始化

    def custom_execution_logic(self, decisions):
        # 实现自定义执行逻辑
        pass
```

## 技术支持

如有问题，请参考：
1. QMT官方文档
2. qlib项目文档
3. GitHub Issues
4. 社区讨论

## 免责声明

本模块仅供学习和研究使用。实盘交易存在风险，请谨慎使用。开发者不对交易损失承担责任。在使用前，请充分了解相关风险并确保符合监管要求。