# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT策略适配器模块

实现qlib策略框架与QMT交易接口的适配，支持：
1. qlib策略信号转换为QMT交易指令
2. 交易执行和状态管理
3. 投资组合同步
4. 风险控制集成
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union, Any, Tuple
from datetime import datetime, timedelta
import threading
import time
from collections import defaultdict

from qlib.strategy.base import BaseStrategy
from qlib.backtest.executor import BaseExecutor
from qlib.backtest.decision import BaseTradeDecision, Order, OrderDir
from qlib.backtest.position import Position
from qlib.backtest.account import Account
from qlib.contrib.qmt.data_provider import QMTDataProvider
from qlib.contrib.qmt.trader import QMTTrader, OrderType, OrderDirection
from qlib.log import get_module_logger


class QMTStrategyAdapter:
    """
    QMT策略适配器

    负责将qlib策略的决策转换为QMT的实际交易指令，并管理交易执行过程
    """

    def __init__(
        self,
        qmt_data_provider: QMTDataProvider,
        qmt_trader: QMTTrader,
        account_id: str = "default",
        **kwargs
    ):
        """
        初始化QMT策略适配器

        Parameters
        ----------
        qmt_data_provider : QMTDataProvider
            QMT数据提供者
        qmt_trader : QMTTrader
            QMT交易接口
        account_id : str, default "default"
            账户ID
        **kwargs : dict
            其他配置参数
        """
        self.logger = get_module_logger("QMTStrategyAdapter")
        self.qmt_data = qmt_data_provider
        self.qmt_trader = qmt_trader
        self.account_id = account_id
        self.kwargs = kwargs

        # 交易配置
        self.order_delay = kwargs.get('order_delay', 0.1)  # 下单延迟(秒)
        self.retry_times = kwargs.get('retry_times', 3)    # 重试次数
        self.enable_risk_control = kwargs.get('enable_risk_control', True)  # 启用风控

        # 状态管理
        self.current_positions = {}  # 当前持仓
        self.pending_orders = {}     # 待处理订单
        self.order_history = []      # 订单历史

        # 同步锁
        self._position_lock = threading.Lock()
        self._order_lock = threading.Lock()

        # 初始化
        self._init()

    def _init(self):
        """初始化适配器"""
        try:
            # 同步当前持仓
            self._sync_positions()
            self.logger.info("QMT strategy adapter initialized successfully")
        except Exception as e:
            self.logger.error(f"Error initializing QMT strategy adapter: {e}")

    def _sync_positions(self):
        """同步持仓信息"""
        try:
            qmt_positions = self.qmt_trader.get_positions()

            with self._position_lock:
                self.current_positions = {}
                for pos in qmt_positions:
                    self.current_positions[pos['instrument']] = {
                        'amount': pos['amount'],
                        'available_amount': pos['available_amount'],
                        'avg_price': pos['avg_price'],
                        'market_value': pos['market_value']
                    }

            self.logger.debug(f"Synced positions for {len(self.current_positions)} instruments")

        except Exception as e:
            self.logger.error(f"Error syncing positions: {e}")

    def execute_strategy_decisions(
        self,
        decisions: List[BaseTradeDecision],
        current_time: datetime = None
    ) -> List[Dict[str, Any]]:
        """
        执行策略决策

        Parameters
        ----------
        decisions : List[BaseTradeDecision]
            策略决策列表
        current_time : datetime, optional
            当前时间

        Returns
        -------
        List[Dict[str, Any]]
            执行结果列表
        """
        if current_time is None:
            current_time = datetime.now()

        execution_results = []

        for decision in decisions:
            try:
                result = self._execute_single_decision(decision, current_time)
                execution_results.append(result)

                # 下单延迟
                if self.order_delay > 0:
                    time.sleep(self.order_delay)

            except Exception as e:
                self.logger.error(f"Error executing decision {decision}: {e}")
                execution_results.append({
                    'decision': decision,
                    'success': False,
                    'error': str(e),
                    'order_id': None
                })

        # 更新持仓信息
        self._sync_positions()

        return execution_results

    def _execute_single_decision(
        self,
        decision: BaseTradeDecision,
        current_time: datetime
    ) -> Dict[str, Any]:
        """执行单个策略决策"""
        result = {
            'decision': decision,
            'success': False,
            'error': None,
            'order_id': None,
            'executed_time': current_time
        }

        try:
            # 转换决策类型
            if isinstance(decision, Order):
                return self._execute_order(decision, current_time)
            else:
                result['error'] = f"Unsupported decision type: {type(decision)}"
                return result

        except Exception as e:
            self.logger.error(f"Error executing single decision: {e}")
            result['error'] = str(e)
            return result

    def _execute_order(self, order: Order, current_time: datetime) -> Dict[str, Any]:
        """执行订单"""
        result = {
            'decision': order,
            'success': False,
            'error': None,
            'order_id': None,
            'executed_time': current_time
        }

        try:
            # 转换订单参数
            instrument = order.stock_id
            direction = self._convert_order_direction(order.order_dir)
            amount = abs(int(order.factor))  # 确保为正整数

            # 获取当前价格
            current_price = self._get_current_price(instrument)
            if current_price <= 0:
                result['error'] = f"Invalid price for {instrument}: {current_price}"
                return result

            # 确定订单类型和价格
            if hasattr(order, 'price') and order.price is not None:
                order_type = OrderType.LIMIT
                price = order.price
            else:
                order_type = OrderType.MARKET
                price = None

            # 风险控制检查
            if self.enable_risk_control:
                if not self._check_risk_limits(instrument, direction, amount, current_price):
                    result['error'] = "Risk control check failed"
                    return result

            # 执行下单
            order_id = self.qmt_trader.place_order(
                instrument=instrument,
                direction=direction,
                amount=amount,
                order_type=order_type,
                price=price,
                remark=f"qlib_strategy_{current_time.strftime('%Y%m%d%H%M%S')}"
            )

            if order_id:
                result['success'] = True
                result['order_id'] = order_id

                # 记录订单
                with self._order_lock:
                    self.pending_orders[order_id] = {
                        'order': order,
                        'executed_time': current_time,
                        'status': 'pending'
                    }

                self.logger.info(f"Order executed successfully: {order_id}, {instrument}, {direction.value}, {amount}")
            else:
                result['error'] = "Failed to place order"

            return result

        except Exception as e:
            self.logger.error(f"Error executing order: {e}")
            result['error'] = str(e)
            return result

    def _convert_order_direction(self, order_dir: OrderDir) -> OrderDirection:
        """转换订单方向"""
        if order_dir == OrderDir.BUY:
            return OrderDirection.BUY
        elif order_dir == OrderDir.SELL:
            return OrderDirection.SELL
        else:
            raise ValueError(f"Unsupported order direction: {order_dir}")

    def _get_current_price(self, instrument: str) -> float:
        """获取当前价格"""
        try:
            # 从QMT数据提供者获取实时价格
            data = self.qmt_data.get_market_data(
                instruments=[instrument],
                fields=['close'],
                frequency='1d',
                count=1
            )

            if not data.empty and instrument in data.columns:
                return float(data[instrument]['close'].iloc[-1])

        except Exception as e:
            self.logger.error(f"Error getting current price for {instrument}: {e}")

        return 0.0

    def _check_risk_limits(
        self,
        instrument: str,
        direction: OrderDirection,
        amount: int,
        current_price: float
    ) -> bool:
        """风险控制检查"""
        try:
            # 检查持仓限制
            with self._position_lock:
                if direction == OrderDirection.SELL:
                    # 卖出检查：确保有足够持仓
                    current_position = self.current_positions.get(instrument, {}).get('amount', 0)
                    if amount > current_position:
                        self.logger.warning(f"Insufficient position for {instrument}: have {current_position}, want to sell {amount}")
                        return False

            # 检查交易时间
            current_time = datetime.now()
            if not self._is_trading_time(current_time):
                self.logger.warning(f"Not in trading time: {current_time}")
                return False

            return True

        except Exception as e:
            self.logger.error(f"Error in risk limit check: {e}")
            return False

    def _is_trading_time(self, current_time: datetime) -> bool:
        """检查是否为交易时间"""
        # 简单的交易时间检查（可根据需要扩展）
        if current_time.weekday() >= 5:  # 周末
            return False

        # A股交易时间：9:30-11:30, 13:00-15:00
        time_str = current_time.strftime('%H:%M')

        morning_start = '09:30'
        morning_end = '11:30'
        afternoon_start = '13:00'
        afternoon_end = '15:00'

        return (morning_start <= time_str <= morning_end) or (afternoon_start <= time_str <= afternoon_end)

    def update_order_status(self) -> Dict[str, Any]:
        """更新订单状态"""
        updated_orders = {}

        try:
            with self._order_lock:
                # 获取待处理订单列表
                pending_order_ids = list(self.pending_orders.keys())

            for order_id in pending_order_ids:
                # 查询订单状态
                order_status = self.qmt_trader.get_order_status(order_id)

                if order_status:
                    with self._order_lock:
                        if order_id in self.pending_orders:
                            # 更新订单状态
                            self.pending_orders[order_id]['status'] = order_status['status']

                            # 如果订单完成，移到历史记录
                            if order_status['status'] in ['filled', 'cancelled', 'rejected']:
                                completed_order = self.pending_orders.pop(order_id)
                                completed_order['completed_time'] = datetime.now()
                                self.order_history.append(completed_order)
                                updated_orders[order_id] = completed_order

        except Exception as e:
            self.logger.error(f"Error updating order status: {e}")

        return updated_orders

    def get_portfolio_status(self) -> Dict[str, Any]:
        """获取投资组合状态"""
        try:
            # 获取账户信息
            account_info = self.qmt_trader.get_account_info()

            # 获取持仓信息
            positions = self.qmt_trader.get_positions()

            # 获取待处理订单
            with self._order_lock:
                pending_orders = dict(self.pending_orders)

            return {
                'account': account_info,
                'positions': positions,
                'pending_orders': len(pending_orders),
                'order_history_count': len(self.order_history),
                'last_update': datetime.now()
            }

        except Exception as e:
            self.logger.error(f"Error getting portfolio status: {e}")
            return {}

    def cancel_all_pending_orders(self) -> Dict[str, bool]:
        """撤销所有待处理订单"""
        cancel_results = {}

        try:
            with self._order_lock:
                pending_order_ids = list(self.pending_orders.keys())

            for order_id in pending_order_ids:
                result = self.qmt_trader.cancel_order(order_id)
                cancel_results[order_id] = result

                if result:
                    # 更新本地状态
                    with self._order_lock:
                        if order_id in self.pending_orders:
                            completed_order = self.pending_orders.pop(order_id)
                            completed_order['completed_time'] = datetime.now()
                            completed_order['status'] = 'cancelled'
                            self.order_history.append(completed_order)

        except Exception as e:
            self.logger.error(f"Error cancelling pending orders: {e}")

        return cancel_results

    def get_strategy_performance(self) -> Dict[str, Any]:
        """获取策略表现统计"""
        try:
            # 基本统计
            total_orders = len(self.order_history)
            successful_orders = sum(1 for order in self.order_history if order['status'] == 'filled')

            # 按日期统计
            daily_stats = defaultdict(lambda: {'orders': 0, 'successful': 0})
            for order in self.order_history:
                date = order['executed_time'].date()
                daily_stats[date]['orders'] += 1
                if order['status'] == 'filled':
                    daily_stats[date]['successful'] += 1

            return {
                'total_orders': total_orders,
                'successful_orders': successful_orders,
                'success_rate': successful_orders / total_orders if total_orders > 0 else 0,
                'pending_orders': len(self.pending_orders),
                'daily_stats': dict(daily_stats),
                'last_update': datetime.now()
            }

        except Exception as e:
            self.logger.error(f"Error getting strategy performance: {e}")
            return {}

    def run_strategy(
        self,
        strategy: BaseStrategy,
        data_config: Dict[str, Any],
        execution_config: Dict[str, Any] = None
    ) -> None:
        """
        运行策略

        Parameters
        ----------
        strategy : BaseStrategy
            qlib策略实例
        data_config : Dict[str, Any]
            数据配置
        execution_config : Dict[str, Any], optional
            执行配置
        """
        if execution_config is None:
            execution_config = {}

        self.logger.info("Starting strategy execution...")

        try:
            # 获取数据
            instruments = data_config.get('instruments', [])
            frequency = data_config.get('frequency', '1d')

            # 主循环
            while True:
                try:
                    current_time = datetime.now()

                    # 检查交易时间
                    if not self._is_trading_time(current_time):
                        time.sleep(60)  # 非交易时间，等待1分钟
                        continue

                    # 获取最新数据
                    market_data = self.qmt_data.get_market_data(
                        instruments=instruments,
                        frequency=frequency,
                        count=100  # 获取最近100根K线
                    )

                    # 生成交易决策
                    decisions = strategy.generate_trade_decision(market_data)

                    if decisions:
                        # 执行交易决策
                        execution_results = self.execute_strategy_decisions(decisions, current_time)

                        # 记录执行结果
                        for result in execution_results:
                            if result['success']:
                                self.logger.info(f"Decision executed: {result['order_id']}")
                            else:
                                self.logger.error(f"Decision failed: {result['error']}")

                    # 更新订单状态
                    self.update_order_status()

                    # 控制执行频率
                    time.sleep(execution_config.get('execution_interval', 60))

                except KeyboardInterrupt:
                    self.logger.info("Strategy execution stopped by user")
                    break
                except Exception as e:
                    self.logger.error(f"Error in strategy execution loop: {e}")
                    time.sleep(10)  # 出错后等待10秒

        except Exception as e:
            self.logger.error(f"Fatal error in strategy execution: {e}")
        finally:
            # 清理工作
            self.logger.info("Cleaning up strategy execution...")
            self.cancel_all_pending_orders()
            self.logger.info("Strategy execution finished")