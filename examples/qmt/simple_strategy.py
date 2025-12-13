# -*- coding: utf-8 -*-
"""
简单双均线策略示例

使用QMT数据源和交易接口的双均线策略演示
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yaml
import logging

import qlib
from qlib.config import REG_CN
from qlib.contrib.strategy.strategy import TopkDropoutStrategy
from qlib.backtest.executor import SimulatorExecutor
from qlib.backtest.backtest import backtest_executor

# 导入QMT集成模块
from qlib.contrib.qmt import QMTDataProvider, QMTTrader, QMTStrategyAdapter


class SimpleMovingAverageStrategy:
    """
    简单双均线策略
    金叉买入，死叉卖出
    """

    def __init__(self, short_window=5, long_window=20):
        self.short_window = short_window
        self.long_window = long_window
        self.positions = {}  # 持仓记录
        self.logger = logging.getLogger(__name__)

    def generate_signals(self, data):
        """
        生成交易信号

        Parameters
        ----------
        data : pd.DataFrame
            价格数据，MultiIndex格式：(instrument, datetime)

        Returns
        -------
        pd.DataFrame
            交易信号
        """
        signals = {}

        for instrument in data.columns.get_level_values(0).unique():
            if (instrument, 'close') in data.columns:
                close_prices = data[(instrument, 'close')].dropna()

                if len(close_prices) >= self.long_window:
                    # 计算移动平均线
                    short_ma = close_prices.rolling(window=self.short_window).mean()
                    long_ma = close_prices.rolling(window=self.long_window).mean()

                    # 生成交易信号
                    latest_short = short_ma.iloc[-1]
                    latest_long = long_ma.iloc[-1]
                    prev_short = short_ma.iloc[-2] if len(short_ma) > 1 else latest_short
                    prev_long = long_ma.iloc[-2] if len(long_ma) > 1 else latest_long

                    # 金叉买入信号
                    if (prev_short <= prev_long) and (latest_short > latest_long):
                        if instrument not in self.positions or self.positions[instrument] <= 0:
                            signals[instrument] = 'buy'
                            self.logger.info(f"BUY signal for {instrument}")

                    # 死叉卖出信号
                    elif (prev_short >= prev_long) and (latest_short < latest_long):
                        if instrument in self.positions and self.positions[instrument] > 0:
                            signals[instrument] = 'sell'
                            self.logger.info(f"SELL signal for {instrument}")

        return signals


def load_config(config_path="examples/qmt/config.yaml"):
    """加载配置文件"""
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config


def main():
    """主函数"""
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)

    # 加载配置
    config = load_config()
    qmt_config = config['qmt']
    data_config = config['data']

    try:
        # 初始化QMT数据提供者
        logger.info("Initializing QMT Data Provider...")
        data_provider = QMTDataProvider(
            qmt_path=qmt_config['qmt_path'],
            session_id=qmt_config['session_id']
        )

        if not data_provider.is_connected():
            logger.error("Failed to connect to QMT Data Provider")
            return

        # 初始化QMT交易接口
        logger.info("Initializing QMT Trader...")
        trader = QMTTrader(
            session_id=qmt_config['session_id'],
            account_id=qmt_config['account']['account_id'],
            **qmt_config['trader']
        )

        if not trader.is_connected():
            logger.error("Failed to connect to QMT Trader")
            return

        # 初始化策略适配器
        logger.info("Initializing QMT Strategy Adapter...")
        adapter = QMTStrategyAdapter(
            qmt_data_provider=data_provider,
            qmt_trader=trader,
            account_id=qmt_config['account']['account_id'],
            **qmt_config['trader']
        )

        # 创建策略实例
        strategy = SimpleMovingAverageStrategy(
            short_window=5,
            long_window=20
        )

        # 获取股票列表
        instruments = data_config['instruments']
        frequency = data_config['default_frequency']

        logger.info(f"Starting strategy for {len(instruments)} instruments...")

        # 运行策略主循环
        main_loop(strategy, adapter, data_provider, instruments, frequency, config)

    except KeyboardInterrupt:
        logger.info("Strategy stopped by user")
    except Exception as e:
        logger.error(f"Error in main: {e}")
    finally:
        # 清理资源
        if 'trader' in locals():
            trader.disconnect()
        if 'data_provider' in locals():
            data_provider.close()
        logger.info("Strategy execution finished")


def main_loop(strategy, adapter, data_provider, instruments, frequency, config):
    """策略主循环"""
    logger = logging.getLogger(__name__)
    strategy_config = config['strategy']
    execution_interval = strategy_config['execution_interval']

    while True:
        try:
            current_time = datetime.now()

            # 检查交易时间
            if not is_trading_time(current_time, strategy_config['trading_hours']):
                logger.info(f"Not in trading time: {current_time.strftime('%H:%M:%S')}")
                time.sleep(60)  # 等待1分钟
                continue

            # 获取市场数据
            logger.info(f"Getting market data at {current_time.strftime('%H:%M:%S')}")
            market_data = data_provider.get_market_data(
                instruments=instruments,
                fields=['open', 'high', 'low', 'close', 'volume'],
                frequency=frequency,
                count=100  # 获取最近100根K线
            )

            if market_data.empty:
                logger.warning("No market data available")
                time.sleep(execution_interval)
                continue

            # 生成交易信号
            signals = strategy.generate_signals(market_data)

            if signals:
                logger.info(f"Generated {len(signals)} trading signals")

                # 执行交易信号
                execution_results = execute_signals(adapter, signals, market_data)

                # 记录执行结果
                for result in execution_results:
                    if result['success']:
                        logger.info(f"Order executed: {result['order_id']}")
                    else:
                        logger.error(f"Order failed: {result['error']}")
            else:
                logger.info("No trading signals generated")

            # 更新订单状态
            adapter.update_order_status()

            # 输出投资组合状态
            portfolio_status = adapter.get_portfolio_status()
            if portfolio_status:
                logger.info(f"Portfolio: Total Asset={portfolio_status.get('account', {}).get('total_asset', 0):.2f}, "
                           f"Cash={portfolio_status.get('account', {}).get('cash', 0):.2f}, "
                           f"Positions={len(portfolio_status.get('positions', []))}")

            # 等待下一次执行
            time.sleep(execution_interval)

        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            time.sleep(10)  # 出错后等待10秒


def execute_signals(adapter, signals, market_data):
    """执行交易信号"""
    from qlib.backtest.decision import Order, OrderDir

    execution_results = []
    current_time = datetime.now()

    for instrument, signal in signals.items():
        try:
            # 获取当前价格
            if (instrument, 'close') in market_data.columns:
                current_price = float(market_data[(instrument, 'close')].iloc[-1])
            else:
                current_price = 0.0

            if current_price <= 0:
                logger.warning(f"Invalid price for {instrument}: {current_price}")
                continue

            # 计算交易数量（简化为固定数量）
            trade_amount = 1000  # 固定交易1000股

            if signal == 'buy':
                order = Order(
                    stock_id=instrument,
                    amount=trade_amount,
                    direction=OrderDir.BUY
                )
            elif signal == 'sell':
                order = Order(
                    stock_id=instrument,
                    amount=trade_amount,
                    direction=OrderDir.SELL
                )
            else:
                continue

            # 执行订单
            result = adapter.execute_strategy_decisions([order], current_time)
            execution_results.extend(result)

        except Exception as e:
            logger.error(f"Error executing signal for {instrument}: {e}")
            execution_results.append({
                'instrument': instrument,
                'signal': signal,
                'success': False,
                'error': str(e),
                'order_id': None
            })

    return execution_results


def is_trading_time(current_time, trading_hours_config):
    """检查是否为交易时间"""
    if current_time.weekday() >= 5:  # 周末
        return False

    time_str = current_time.strftime('%H:%M')

    # 检查上午交易时间
    morning_start = trading_hours_config['morning']['start']
    morning_end = trading_hours_config['morning']['end']
    if morning_start <= time_str <= morning_end:
        return True

    # 检查下午交易时间
    afternoon_start = trading_hours_config['afternoon']['start']
    afternoon_end = trading_hours_config['afternoon']['end']
    if afternoon_start <= time_str <= afternoon_end:
        return True

    return False


if __name__ == "__main__":
    import time
    main()