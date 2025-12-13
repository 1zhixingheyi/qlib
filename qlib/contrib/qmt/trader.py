# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT交易接口模块

实现基于QMT的实盘交易功能，支持：
1. 股票买卖下单
2. 订单状态查询
3. 持仓和资金查询
4. 风险控制
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union, Any, Tuple
from datetime import datetime, timedelta
import threading
import time
from enum import Enum

try:
    from xtquant import xttrader, xtconstant, xtdata
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False
    print("Warning: QMT xtquant module not found. Please install QMT to use this trader.")

from qlib.log import get_module_logger


class OrderType(Enum):
    """订单类型枚举"""
    MARKET = "market"  # 市价单
    LIMIT = "limit"    # 限价单
    BEST = "best"      # 最优价单


class OrderDirection(Enum):
    """订单方向枚举"""
    BUY = "buy"    # 买入
    SELL = "sell"  # 卖出


class OrderStatus(Enum):
    """订单状态枚举"""
    PENDING = "pending"        # 待成交
    PARTIAL = "partial"        # 部分成交
    FILLED = "filled"          # 完全成交
    CANCELLED = "cancelled"    # 已撤销
    REJECTED = "rejected"      # 已拒绝
    ERROR = "error"           # 错误


class QMTTrader:
    """
    QMT交易接口类

    提供基于QMT的实盘交易功能，支持股票买卖、订单管理、持仓查询等
    """

    def __init__(
        self,
        session_id: int = 0,
        account_id: str = None,
        password: str = None,
        **kwargs
    ):
        """
        初始化QMT交易接口

        Parameters
        ----------
        session_id : int, default 0
            QMT会话ID
        account_id : str, optional
            交易账户ID
        password : str, optional
            交易密码
        **kwargs : dict
            其他配置参数
        """
        if not QMT_AVAILABLE:
            raise ImportError("QMT xtquant module is required. Please install QMT first.")

        self.logger = get_module_logger("QMTTrader")
        self.session_id = session_id
        self.account_id = account_id
        self.password = password
        self.kwargs = kwargs

        # 交易接口实例
        self.trader = None

        # 连接状态
        self._connected = False
        self._connect_lock = threading.Lock()

        # 订单缓存
        self._order_cache = {}
        self._order_lock = threading.Lock()

        # 风险控制参数
        self.max_single_order_amount = kwargs.get('max_single_order_amount', 1000000)  # 单笔最大金额
        self.max_daily_order_amount = kwargs.get('max_daily_order_amount', 10000000)   # 日最大金额
        self.daily_order_amount = 0  # 当日下单金额

        # 初始化交易接口
        self._init_trader()

    def _init_trader(self):
        """初始化交易接口"""
        try:
            # 创建交易接口实例
            self.trader = xttrader.XtTrader()

            # 连接交易接口
            connect_result = self.connect()

            if connect_result:
                self.logger.info(f"Successfully initialized QMT trader (session_id: {self.session_id})")
            else:
                self.logger.error("Failed to initialize QMT trader")

        except Exception as e:
            self.logger.error(f"Error initializing QMT trader: {e}")
            self.trader = None

    def connect(self) -> bool:
        """连接QMT交易接口"""
        with self._connect_lock:
            try:
                # 连接交易接口
                result = self.trader.connect(self.session_id)

                if result == 0:
                    self._connected = True
                    self.logger.info(f"Connected to QMT trader (session_id: {self.session_id})")
                    return True
                else:
                    self.logger.error(f"Failed to connect to QMT trader, error code: {result}")
                    return False

            except Exception as e:
                self.logger.error(f"Error connecting to QMT trader: {e}")
                self._connected = False
                return False

    def disconnect(self):
        """断开交易接口连接"""
        try:
            if self.trader:
                self.trader.disconnect()
            self._connected = False
            self.logger.info("Disconnected from QMT trader")
        except Exception as e:
            self.logger.error(f"Error disconnecting from QMT trader: {e}")

    def is_connected(self) -> bool:
        """检查连接状态"""
        return self._connected and (self.trader is not None)

    def place_order(
        self,
        instrument: str,
        direction: Union[str, OrderDirection],
        amount: int,
        order_type: Union[str, OrderType] = OrderType.LIMIT,
        price: float = None,
        remark: str = ""
    ) -> Optional[str]:
        """
        下单交易

        Parameters
        ----------
        instrument : str
            股票代码
        direction : str or OrderDirection
            买卖方向：'buy' 或 'sell'
        amount : int
            交易数量（股数）
        order_type : str or OrderType, default OrderType.LIMIT
            订单类型：'market', 'limit', 'best'
        price : float, optional
            委托价格，限价单必须提供
        remark : str, default ""
            订单备注

        Returns
        -------
        Optional[str]
            订单ID，失败返回None
        """
        if not self.is_connected():
            self.logger.error("Trader is not connected")
            return None

        # 参数验证和转换
        if isinstance(direction, str):
            direction = OrderDirection(direction.lower())
        if isinstance(order_type, str):
            order_type = OrderType(order_type.lower())

        # 风险控制检查
        if not self._risk_check(instrument, direction, amount, order_type, price):
            return None

        try:
            # 转换为QMT参数格式
            if direction == OrderDirection.BUY:
                xt_direction = xtconstant.STOCK_BUY
            else:
                xt_direction = xtconstant.STOCK_SELL

            if order_type == OrderType.MARKET:
                xt_price_type = xtconstant.FIX_PRICE
                price = 0  # 市价单价格为0
            elif order_type == OrderType.BEST:
                xt_price_type = xtconstant.BEST_PRICE
                price = 0  # 最优价单价格为0
            else:  # LIMIT
                xt_price_type = xtconstant.FIX_PRICE
                if price is None:
                    raise ValueError("Price must be provided for limit orders")

            # 执行下单
            order_id = self.trader.order_stock(
                instrument,
                xt_direction,
                amount,
                xt_price_type,
                price,
                self.session_id,
                remark
            )

            if order_id:
                # 记录订单
                with self._order_lock:
                    self._order_cache[order_id] = {
                        'instrument': instrument,
                        'direction': direction.value,
                        'amount': amount,
                        'order_type': order_type.value,
                        'price': price,
                        'remark': remark,
                        'create_time': datetime.now(),
                        'status': OrderStatus.PENDING.value
                    }

                # 更新当日下单金额
                current_price = self._get_current_price(instrument)
                order_value = current_price * amount
                self.daily_order_amount += order_value

                self.logger.info(f"Order placed successfully: {order_id}, {instrument}, {direction.value}, {amount}@{price}")
                return order_id
            else:
                self.logger.error(f"Failed to place order for {instrument}")
                return None

        except Exception as e:
            self.logger.error(f"Error placing order: {e}")
            return None

    def cancel_order(self, order_id: str) -> bool:
        """
        撤销订单

        Parameters
        ----------
        order_id : str
            订单ID

        Returns
        -------
        bool
            是否成功撤销
        """
        if not self.is_connected():
            self.logger.error("Trader is not connected")
            return False

        try:
            result = self.trader.cancel_order_stock(order_id)

            if result == 0:
                # 更新订单状态
                with self._order_lock:
                    if order_id in self._order_cache:
                        self._order_cache[order_id]['status'] = OrderStatus.CANCELLED.value

                self.logger.info(f"Order cancelled successfully: {order_id}")
                return True
            else:
                self.logger.error(f"Failed to cancel order: {order_id}")
                return False

        except Exception as e:
            self.logger.error(f"Error cancelling order: {e}")
            return False

    def get_order_status(self, order_id: str) -> Dict[str, Any]:
        """
        查询订单状态

        Parameters
        ----------
        order_id : str
            订单ID

        Returns
        -------
        Dict[str, Any]
            订单状态信息
        """
        if not self.is_connected():
            return {}

        try:
            # 从QMT查询订单状态
            orders = self.trader.query_order()

            for order in orders:
                if order.order_id == order_id:
                    # 转换状态
                    status_map = {
                        xtconstant.ORDER_UNREPORTED: OrderStatus.PENDING.value,
                        xtconstant.ORDER_WAITING: OrderStatus.PENDING.value,
                        xtconstant.ORDER_PART_SUCC: OrderStatus.PARTIAL.value,
                        xtconstant.ORDER_SUCCEEDED: OrderStatus.FILLED.value,
                        xtconstant.ORDER_CANCELED: OrderStatus.CANCELLED.value,
                        xtconstant.ORDER_JUNK: OrderStatus.REJECTED.value
                    }

                    return {
                        'order_id': order.order_id,
                        'instrument': order.stock_code,
                        'direction': 'buy' if order.direction == xtconstant.STOCK_BUY else 'sell',
                        'amount': order.order_volume,
                        'executed_amount': order.traded_volume,
                        'price': order.order_price,
                        'avg_price': order.traded_price,
                        'status': status_map.get(order.order_status, OrderStatus.ERROR.value),
                        'create_time': order.order_time,
                        'remark': order.order_remark
                    }

        except Exception as e:
            self.logger.error(f"Error querying order status: {e}")

        return {}

    def get_positions(self) -> List[Dict[str, Any]]:
        """
        查询持仓信息

        Returns
        -------
        List[Dict[str, Any]]
            持仓列表
        """
        if not self.is_connected():
            return []

        try:
            positions = self.trader.query_stock_positions(self.session_id)

            position_list = []
            for pos in positions:
                position_list.append({
                    'instrument': pos.stock_code,
                    'amount': pos.can_use_volume,
                    'available_amount': pos.can_use_volume,
                    'avg_price': pos.open_price,
                    'market_value': pos.market_value,
                    'pnl': pos.unrealized_pnl,
                    'pnl_ratio': pos.unrealized_pnl_ratio
                })

            return position_list

        except Exception as e:
            self.logger.error(f"Error querying positions: {e}")
            return []

    def get_account_info(self) -> Dict[str, Any]:
        """
        查询账户信息

        Returns
        -------
        Dict[str, Any]
            账户信息
        """
        if not self.is_connected():
            return {}

        try:
            asset = self.trader.query_stock_asset(self.session_id)

            return {
                'total_asset': asset.total_asset,
                'cash': asset.cash,
                'available_cash': asset.cash,
                'market_value': asset.market_value,
                'frozen_cash': asset.frozen_cash,
                'pnl': asset.total_asset - asset.total_asset  # 需要计算
            }

        except Exception as e:
            self.logger.error(f"Error querying account info: {e}")
            return {}

    def get_orders(
        self,
        start_date: str = None,
        end_date: str = None,
        status: str = None
    ) -> List[Dict[str, Any]]:
        """
        查询历史订单

        Parameters
        ----------
        start_date : str, optional
            开始日期
        end_date : str, optional
            结束日期
        status : str, optional
            订单状态筛选

        Returns
        -------
        List[Dict[str, Any]]
            订单列表
        """
        if not self.is_connected():
            return []

        try:
            orders = self.trader.query_order()

            order_list = []
            for order in orders:
                # 状态映射
                status_map = {
                    xtconstant.ORDER_UNREPORTED: OrderStatus.PENDING.value,
                    xtconstant.ORDER_WAITING: OrderStatus.PENDING.value,
                    xtconstant.ORDER_PART_SUCC: OrderStatus.PARTIAL.value,
                    xtconstant.ORDER_SUCCEEDED: OrderStatus.FILLED.value,
                    xtconstant.ORDER_CANCELED: OrderStatus.CANCELLED.value,
                    xtconstant.ORDER_JUNK: OrderStatus.REJECTED.value
                }

                order_info = {
                    'order_id': order.order_id,
                    'instrument': order.stock_code,
                    'direction': 'buy' if order.direction == xtconstant.STOCK_BUY else 'sell',
                    'amount': order.order_volume,
                    'executed_amount': order.traded_volume,
                    'price': order.order_price,
                    'avg_price': order.traded_price,
                    'status': status_map.get(order.order_status, OrderStatus.ERROR.value),
                    'create_time': order.order_time,
                    'remark': order.order_remark
                }

                # 应用筛选条件
                if status and order_info['status'] != status:
                    continue

                order_list.append(order_info)

            return order_list

        except Exception as e:
            self.logger.error(f"Error querying orders: {e}")
            return []

    def _risk_check(
        self,
        instrument: str,
        direction: OrderDirection,
        amount: int,
        order_type: OrderType,
        price: float = None
    ) -> bool:
        """
        风险控制检查

        Parameters
        ----------
        instrument : str
            股票代码
        direction : OrderDirection
            买卖方向
        amount : int
            交易数量
        order_type : OrderType
            订单类型
        price : float, optional
            委托价格

        Returns
        -------
        bool
            是否通过风控检查
        """
        try:
            # 获取当前价格
            current_price = self._get_current_price(instrument)
            if current_price <= 0:
                self.logger.error(f"Invalid price for {instrument}: {current_price}")
                return False

            # 计算订单金额
            if price is None or order_type != OrderType.LIMIT:
                price = current_price

            order_value = price * amount

            # 单笔订单金额限制
            if order_value > self.max_single_order_amount:
                self.logger.error(f"Order value {order_value} exceeds single order limit {self.max_single_order_amount}")
                return False

            # 日累计订单金额限制
            if self.daily_order_amount + order_value > self.max_daily_order_amount:
                self.logger.error(f"Daily order value would exceed limit {self.max_daily_order_amount}")
                return False

            # 检查最小交易单位（A股100股）
            if amount % 100 != 0:
                self.logger.error(f"Order amount {amount} must be multiple of 100")
                return False

            # 检查涨跌停价格
            if price and order_type == OrderType.LIMIT:
                if not self._check_price_limit(instrument, price, direction):
                    return False

            return True

        except Exception as e:
            self.logger.error(f"Error in risk check: {e}")
            return False

    def _get_current_price(self, instrument: str) -> float:
        """获取当前价格"""
        try:
            data = xtdata.get_market_data(stock_list=[instrument], period='1d')
            if data and instrument in data:
                return float(data[instrument]['close'].iloc[-1])
        except Exception as e:
            self.logger.error(f"Error getting current price for {instrument}: {e}")
        return 0.0

    def _check_price_limit(self, instrument: str, price: float, direction: OrderDirection) -> bool:
        """检查价格是否在涨跌停范围内"""
        try:
            data = xtdata.get_market_data(stock_list=[instrument], period='1d')
            if data and instrument in data:
                latest_data = data[instrument].iloc[-1]
                close_price = float(latest_data['close'])
                high_price = float(latest_data['high'])
                low_price = float(latest_data['low'])

                # 计算涨跌停价格（A股涨跌停为10%）
                limit_up = close_price * 1.1
                limit_down = close_price * 0.9

                if direction == OrderDirection.BUY and price > limit_up:
                    self.logger.error(f"Buy price {price} exceeds limit up {limit_up}")
                    return False
                elif direction == OrderDirection.SELL and price < limit_down:
                    self.logger.error(f"Sell price {price} below limit down {limit_down}")
                    return False

            return True

        except Exception as e:
            self.logger.error(f"Error checking price limit: {e}")
            return False

    def reset_daily_limits(self):
        """重置每日限制"""
        self.daily_order_amount = 0
        self.logger.info("Daily limits reset")

    def get_trading_stats(self) -> Dict[str, Any]:
        """
        获取交易统计信息

        Returns
        -------
        Dict[str, Any]
            交易统计
        """
        return {
            'daily_order_amount': self.daily_order_amount,
            'daily_order_limit': self.max_daily_order_amount,
            'single_order_limit': self.max_single_order_amount,
            'connected': self.is_connected()
        }