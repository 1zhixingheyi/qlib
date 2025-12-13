# -*- coding: utf-8 -*-
"""
QMT高频交易示例

演示如何使用QMT进行tick级高频交易策略
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import threading
import yaml
import logging
from collections import deque

# 导入QMT集成模块
from qlib.contrib.qmt import QMTDataProvider, QMTTrader, QMTStrategyAdapter


class HighFrequencyStrategy:
    """
    高频交易策略示例

    基于tick数据的动量策略，当价格上涨突破一定阈值时买入
    """

    def __init__(self, instruments, price_threshold=0.001, volume_threshold=1000):
        self.instruments = instruments
        self.price_threshold = price_threshold  # 价格变化阈值
        self.volume_threshold = volume_threshold  # 成交量阈值
        self.logger = logging.getLogger(__name__)

        # 历史数据缓存
        self.price_history = {inst: deque(maxlen=100) for inst in instruments}
        self.volume_history = {inst: deque(maxlen=100) for inst in instruments}

        # 当前持仓
        self.positions = {}

    def on_tick_data(self, tick_data):
        """
        处理tick数据回调

        Parameters
        ----------
        tick_data : dict
            tick数据

        Returns
        -------
        dict
            交易信号
        """
        signals = {}

        for instrument, data in tick_data.items():
            try:
                if data.empty:
                    continue

                # 获取最新tick信息
                latest_tick = data.iloc[-1]
                current_price = float(latest_tick.get('lastPrice', 0))
                current_volume = int(latest_tick.get('volume', 0))
                timestamp = latest_tick.get('time', datetime.now())

                if current_price <= 0:
                    continue

                # 更新历史数据
                self.price_history[instrument].append(current_price)
                self.volume_history[instrument].append(current_volume)

                # 生成交易信号
                signal = self._generate_signal(instrument, current_price, current_volume)
                if signal:
                    signals[instrument] = signal

            except Exception as e:
                self.logger.error(f"Error processing tick data for {instrument}: {e}")

        return signals

    def _generate_signal(self, instrument, current_price, current_volume):
        """生成交易信号"""
        try:
            # 检查是否有足够的历史数据
            if len(self.price_history[instrument]) < 2:
                return None

            # 计算价格变化
            prev_price = self.price_history[instrument][-2]
            price_change = (current_price - prev_price) / prev_price

            # 检查成交量
            avg_volume = np.mean(self.volume_history[instrument]) if len(self.volume_history[instrument]) > 0 else 0

            # 当前持仓
            current_position = self.positions.get(instrument, 0)

            # 买入信号：价格上涨超过阈值，成交量放大
            if (price_change > self.price_threshold and
                current_volume > avg_volume * 1.5 and
                current_position <= 0):
                return 'buy'

            # 卖出信号：价格下跌超过阈值或止盈
            elif (price_change < -self.price_threshold or
                  (current_position > 0 and price_change > 0.01)):  # 1%止盈
                return 'sell'

            return None

        except Exception as e:
            self.logger.error(f"Error generating signal for {instrument}: {e}")
            return None

    def update_position(self, instrument, amount):
        """更新持仓"""
        self.positions[instrument] = self.positions.get(instrument, 0) + amount


class RealTimeDataSubscriber:
    """实时数据订阅器"""

    def __init__(self, data_provider, instruments, strategy, callback_interval=1.0):
        self.data_provider = data_provider
        self.instruments = instruments
        self.strategy = strategy
        self.callback_interval = callback_interval
        self.logger = logging.getLogger(__name__)

        # 控制变量
        self.running = False
        self.thread = None

        # 数据缓存
        self.tick_cache = {inst: pd.DataFrame() for inst in instruments}

    def start(self):
        """启动实时数据订阅"""
        if self.running:
            self.logger.warning("Real-time subscriber is already running")
            return

        self.running = True
        self.thread = threading.Thread(target=self._run_loop)
        self.thread.daemon = True
        self.thread.start()
        self.logger.info("Real-time subscriber started")

    def stop(self):
        """停止实时数据订阅"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        self.logger.info("Real-time subscriber stopped")

    def _run_loop(self):
        """主循环"""
        while self.running:
            try:
                # 获取最新tick数据
                tick_data = self.data_provider.get_tick_data(self.instruments, count=10)

                # 更新缓存
                for instrument, data in tick_data.items():
                    if not data.empty:
                        self.tick_cache[instrument] = data

                # 生成交易信号
                signals = self.strategy.on_tick_data(self.tick_cache)

                # 处理信号（回调外部函数）
                if signals:
                    self._process_signals(signals)

                # 控制频率
                time.sleep(self.callback_interval)

            except Exception as e:
                self.logger.error(f"Error in real-time loop: {e}")
                time.sleep(1)

    def _process_signals(self, signals):
        """处理交易信号"""
        # 这里应该由外部实现具体的交易逻辑
        pass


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

    # 高频交易股票列表（流动性好的大盘股）
    hf_instruments = [
        "000001.SZ",  # 平安银行
        "000002.SZ",  # 万科A
        "600000.SH",  # 浦发银行
        "600036.SH",  # 招商银行
        "600519.SH",  # 贵州茅台
        "000858.SZ",  # 五粮液
    ]

    try:
        # 初始化QMT数据提供者
        logger.info("Initializing QMT Data Provider for HF trading...")
        data_provider = QMTDataProvider(
            qmt_path=qmt_config['qmt_path'],
            session_id=qmt_config['session_id']
        )

        if not data_provider.is_connected():
            logger.error("Failed to connect to QMT Data Provider")
            return

        # 初始化QMT交易接口
        logger.info("Initializing QMT Trader for HF trading...")
        trader = QMTTrader(
            session_id=qmt_config['session_id'],
            account_id=qmt_config['account']['account_id'],
            **qmt_config['trader']
        )

        if not trader.is_connected():
            logger.error("Failed to connect to QMT Trader")
            return

        # 初始化策略适配器
        logger.info("Initializing QMT Strategy Adapter for HF trading...")
        adapter = QMTStrategyAdapter(
            qmt_data_provider=data_provider,
            qmt_trader=trader,
            account_id=qmt_config['account']['account_id'],
            **qmt_config['trader']
        )

        # 创建高频策略
        strategy = HighFrequencyStrategy(
            instruments=hf_instruments,
            price_threshold=0.001,  # 0.1%价格变化
            volume_threshold=1000   # 成交量阈值
        )

        # 创建实时数据订阅器
        subscriber = RealTimeDataSubscriber(
            data_provider=data_provider,
            instruments=hf_instruments,
            strategy=strategy,
            callback_interval=0.5  # 0.5秒检查一次
        )

        # 设置信号处理回调
        def process_signals(signals):
            """处理交易信号"""
            from qlib.backtest.decision import Order, OrderDir

            for instrument, signal in signals.items():
                try:
                    # 获取当前价格
                    tick_data = data_provider.get_tick_data([instrument], count=1)
                    if instrument not in tick_data or tick_data[instrument].empty:
                        continue

                    current_price = float(tick_data[instrument].iloc[-1].get('lastPrice', 0))
                    if current_price <= 0:
                        continue

                    # 交易数量（高频策略通常小批量）
                    trade_amount = 100  # 100股

                    # 创建订单
                    if signal == 'buy':
                        order = Order(
                            stock_id=instrument,
                            amount=trade_amount,
                            direction=OrderDir.BUY
                        )
                        logger.info(f"HF BUY signal for {instrument} at {current_price}")
                    elif signal == 'sell':
                        order = Order(
                            stock_id=instrument,
                            amount=trade_amount,
                            direction=OrderDir.SELL
                        )
                        logger.info(f"HF SELL signal for {instrument} at {current_price}")
                    else:
                        continue

                    # 执行订单
                    result = adapter.execute_strategy_decisions([order], datetime.now())

                    # 更新策略持仓
                    if result and result[0]['success']:
                        if signal == 'buy':
                            strategy.update_position(instrument, trade_amount)
                        elif signal == 'sell':
                            strategy.update_position(instrument, -trade_amount)

                except Exception as e:
                    logger.error(f"Error processing signal for {instrument}: {e}")

        subscriber._process_signals = process_signals

        # 启动实时数据订阅
        logger.info("Starting high-frequency trading...")
        subscriber.start()

        # 主循环
        run_hf_trading_loop(adapter, strategy, config)

    except KeyboardInterrupt:
        logger.info("High-frequency trading stopped by user")
    except Exception as e:
        logger.error(f"Error in main: {e}")
    finally:
        # 清理资源
        if 'subscriber' in locals():
            subscriber.stop()
        if 'trader' in locals():
            trader.disconnect()
        if 'data_provider' in locals():
            data_provider.close()
        logger.info("High-frequency trading finished")


def run_hf_trading_loop(adapter, strategy, config):
    """高频交易主循环"""
    logger = logging.getLogger(__name__)

    while True:
        try:
            current_time = datetime.now()

            # 检查交易时间
            if not is_trading_time(current_time, config['strategy']['trading_hours']):
                time.sleep(60)
                continue

            # 更新订单状态
            adapter.update_order_status()

            # 输出当前持仓
            logger.info(f"Current positions: {strategy.positions}")

            # 输出投资组合状态
            portfolio_status = adapter.get_portfolio_status()
            if portfolio_status:
                account = portfolio_status.get('account', {})
                logger.info(f"Portfolio - Total Asset: {account.get('total_asset', 0):.2f}, "
                           f"Cash: {account.get('cash', 0):.2f}")

            # 等待
            time.sleep(30)  # 30秒输出一次状态

        except Exception as e:
            logger.error(f"Error in HF trading loop: {e}")
            time.sleep(5)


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
    main()