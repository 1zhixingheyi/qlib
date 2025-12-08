# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT交易接口测试

测试QMTTrader类的各项功能，包括：
- 下单功能
- 订单管理
- 持仓查询
- 账户查询
- 风险控制
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import numpy as np
from datetime import datetime
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

try:
    from qlib.contrib.qmt.trader import QMTTrader, OrderType, OrderDirection, OrderStatus
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False


@unittest.skipIf(not QMT_AVAILABLE, "QMT not available")
class TestQMTTrader(unittest.TestCase):
    """QMT交易接口测试类"""

    def setUp(self):
        """测试前准备"""
        self.test_config = {
            'session_id': 0,
            'account_id': 'test_account',
            'password': 'test_password',
            'max_single_order_amount': 1000000,
            'max_daily_order_amount': 10000000,
            'order_delay': 0.1,
            'retry_times': 3,
            'enable_risk_control': True
        }

    @patch('qlib.contrib.qmt.trader.xttrader')
    @patch('qlib.contrib.qmt.trader.xtconstant')
    def test_init(self, mock_xtconstant, mock_xttrader):
        """测试初始化"""
        mock_trader = Mock()
        mock_xttrader.XtTrader.return_value = mock_trader
        mock_trader.connect.return_value = 0

        trader = QMTTrader(**self.test_config)

        self.assertEqual(trader.session_id, 0)
        self.assertEqual(trader.account_id, 'test_account')
        self.assertEqual(trader.max_single_order_amount, 1000000)
        self.assertEqual(trader.max_daily_order_amount, 10000000)

    @patch('qlib.contrib.qmt.trader.xttrader')
    @patch('qlib.contrib.qmt.trader.xtconstant')
    def test_connect_success(self, mock_xtconstant, mock_xttrader):
        """测试连接成功"""
        mock_trader = Mock()
        mock_xttrader.XtTrader.return_value = mock_trader
        mock_trader.connect.return_value = 0

        trader = QMTTrader(**self.test_config)
        result = trader.connect()

        self.assertTrue(result)

    @patch('qlib.contrib.qmt.trader.xttrader')
    @patch('qlib.contrib.qmt.trader.xtconstant')
    def test_connect_failure(self, mock_xtconstant, mock_xttrader):
        """测试连接失败"""
        mock_trader = Mock()
        mock_xttrader.XtTrader.return_value = mock_trader
        mock_trader.connect.return_value = 1

        trader = QMTTrader(**self.test_config)
        result = trader.connect()

        self.assertFalse(result)

    @patch('qlib.contrib.qmt.trader.xttrader')
    @patch('qlib.contrib.qmt.trader.xtconstant')
    def test_place_order_buy(self, mock_xtconstant, mock_xttrader):
        """测试买入下单"""
        mock_trader = Mock()
        mock_xttrader.XtTrader.return_value = mock_trader
        mock_trader.connect.return_value = 0
        mock_trader.order_stock.return_value = 'test_order_123'

        # 模拟常量
        mock_xtconstant.STOCK_BUY = 23
        mock_xtconstant.FIX_PRICE = 2

        trader = QMTTrader(**self.test_config)
        trader.trader = mock_trader
        trader._connected = True

        order_id = trader.place_order(
            instrument='000001.SZ',
            direction=OrderDirection.BUY,
            amount=1000,
            order_type=OrderType.LIMIT,
            price=10.50
        )

        self.assertEqual(order_id, 'test_order_123')
        mock_trader.order_stock.assert_called_once()

    @patch('qlib.contrib.qmt.trader.xttrader')
    @patch('qlib.contrib.qmt.trader.xtconstant')
    def test_place_order_sell(self, mock_xtconstant, mock_xttrader):
        """测试卖出下单"""
        mock_trader = Mock()
        mock_xttrader.XtTrader.return_value = mock_trader
        mock_trader.connect.return_value = 0
        mock_trader.order_stock.return_value = 'test_order_456'

        # 模拟常量
        mock_xtconstant.STOCK_SELL = 24
        mock_xtconstant.FIX_PRICE = 2

        trader = QMTTrader(**self.test_config)
        trader.trader = mock_trader
        trader._connected = True

        order_id = trader.place_order(
            instrument='000001.SZ',
            direction=OrderDirection.SELL,
            amount=1000,
            order_type=OrderType.MARKET
        )

        self.assertEqual(order_id, 'test_order_456')

    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_cancel_order(self, mock_xttrader):
        """测试撤单"""
        mock_trader = Mock()
        mock_xttrader.XtTrader.return_value = mock_trader
        mock_trader.connect.return_value = 0
        mock_trader.cancel_order_stock.return_value = 0

        trader = QMTTrader(**self.test_config)
        trader.trader = mock_trader
        trader._connected = True

        result = trader.cancel_order('test_order_123')

        self.assertTrue(result)
        mock_trader.cancel_order_stock.assert_called_once_with('test_order_123')

    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_get_positions(self, mock_xttrader):
        """测试查询持仓"""
        mock_trader = Mock()
        mock_xttrader.XtTrader.return_value = mock_trader
        mock_trader.connect.return_value = 0

        # 模拟持仓数据
        mock_position = Mock()
        mock_position.stock_code = '000001.SZ'
        mock_position.can_use_volume = 1000
        mock_position.open_price = 10.50
        mock_position.market_value = 10500
        mock_position.unrealized_pnl = 500
        mock_position.unrealized_pnl_ratio = 0.05

        mock_trader.query_stock_positions.return_value = [mock_position]

        trader = QMTTrader(**self.test_config)
        trader.trader = mock_trader
        trader._connected = True

        positions = trader.get_positions()

        self.assertIsInstance(positions, list)
        self.assertEqual(len(positions), 1)
        self.assertEqual(positions[0]['instrument'], '000001.SZ')
        self.assertEqual(positions[0]['amount'], 1000)

    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_get_account_info(self, mock_xttrader):
        """测试查询账户信息"""
        mock_trader = Mock()
        mock_xttrader.XtTrader.return_value = mock_trader
        mock_trader.connect.return_value = 0

        # 模拟账户数据
        mock_asset = Mock()
        mock_asset.total_asset = 1000000
        mock_asset.cash = 100000
        mock_asset.market_value = 900000
        mock_asset.frozen_cash = 0

        mock_trader.query_stock_asset.return_value = mock_asset

        trader = QMTTrader(**self.test_config)
        trader.trader = mock_trader
        trader._connected = True

        account_info = trader.get_account_info()

        self.assertIsInstance(account_info, dict)
        self.assertEqual(account_info['total_asset'], 1000000)
        self.assertEqual(account_info['cash'], 100000)
        self.assertEqual(account_info['market_value'], 900000)

    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_get_orders(self, mock_xttrader):
        """测试查询历史订单"""
        mock_trader = Mock()
        mock_xttrader.XtTrader.return_value = mock_trader
        mock_trader.connect.return_value = 0

        # 模拟订单数据
        mock_order = Mock()
        mock_order.order_id = 'test_order_123'
        mock_order.stock_code = '000001.SZ'
        mock_order.order_volume = 1000
        mock_order.traded_volume = 500
        mock_order.order_price = 10.50
        mock_order.traded_price = 10.52
        mock_order.order_time = datetime.now()
        mock_order.order_remark = 'test'

        # 模拟常量
        with patch('qlib.contrib.qmt.trader.xtconstant') as mock_constant:
            mock_constant.ORDER_SUCCEEDED = 3
            mock_constant.STOCK_BUY = 23

            mock_trader.query_order.return_value = [mock_order]

            trader = QMTTrader(**self.test_config)
            trader.trader = mock_trader
            trader._connected = True

            orders = trader.get_orders()

            self.assertIsInstance(orders, list)
            self.assertEqual(len(orders), 1)
            self.assertEqual(orders[0]['order_id'], 'test_order_123')
            self.assertEqual(orders[0]['instrument'], '000001.SZ')

    def test_risk_check(self):
        """测试风险控制检查"""
        # 模拟连接状态
        with patch('qlib.contrib.qmt.trader.xttrader') as mock_xttrader:
            mock_trader = Mock()
            mock_xttrader.XtTrader.return_value = mock_trader
            mock_trader.connect.return_value = 0

            trader = QMTTrader(**self.test_config)
            trader._connected = True

            # 测试正常交易
            with patch.object(trader, '_get_current_price', return_value=10.50):
                result = trader._risk_check(
                    instrument='000001.SZ',
                    direction=OrderDirection.BUY,
                    amount=1000,
                    current_price=10.50
                )
                self.assertTrue(result)

            # 测试超过单笔限制
            with patch.object(trader, '_get_current_price', return_value=1100):
                result = trader._risk_check(
                    instrument='000001.SZ',
                    direction=OrderDirection.BUY,
                    amount=1000,
                    current_price=1100
                )
                self.assertFalse(result)

            # 测试超过日累计限制
            trader.daily_order_amount = 9500000
            with patch.object(trader, '_get_current_price', return_value=10.50):
                result = trader._risk_check(
                    instrument='000001.SZ',
                    direction=OrderDirection.BUY,
                    amount=100000,
                    current_price=10.50
                )
                self.assertFalse(result)

            # 测试交易单位不是100的倍数
            with patch.object(trader, '_get_current_price', return_value=10.50):
                result = trader._risk_check(
                    instrument='000001.SZ',
                    direction=OrderDirection.BUY,
                    amount=150,
                    current_price=10.50
                )
                self.assertFalse(result)

    def test_trading_stats(self):
        """测试交易统计"""
        with patch('qlib.contrib.qmt.trader.xttrader') as mock_xttrader:
            mock_trader = Mock()
            mock_xttrader.XtTrader.return_value = mock_trader
            mock_trader.connect.return_value = 0

            trader = QMTTrader(**self.test_config)
            trader._connected = True

            stats = trader.get_trading_stats()

            self.assertIsInstance(stats, dict)
            self.assertIn('daily_order_amount', stats)
            self.assertIn('daily_order_limit', stats)
            self.assertIn('connected', stats)
            self.assertEqual(stats['connected'], True)

    def test_order_types(self):
        """测试订单类型枚举"""
        self.assertEqual(OrderType.MARKET.value, "market")
        self.assertEqual(OrderType.LIMIT.value, "limit")
        self.assertEqual(OrderType.BEST.value, "best")

    def test_order_directions(self):
        """测试订单方向枚举"""
        self.assertEqual(OrderDirection.BUY.value, "buy")
        self.assertEqual(OrderDirection.SELL.value, "sell")

    def test_order_status(self):
        """测试订单状态枚举"""
        self.assertEqual(OrderStatus.PENDING.value, "pending")
        self.assertEqual(OrderStatus.FILLED.value, "filled")
        self.assertEqual(OrderStatus.CANCELLED.value, "cancelled")


class TestQMTTraderIntegration(unittest.TestCase):
    """QMT交易接口集成测试"""

    def setUp(self):
        """测试前准备"""
        # 检查是否有真实的QMT环境
        self.has_real_qmt = os.environ.get('QMT_TEST_REAL', 'false').lower() == 'true'

    @unittest.skipIf(True, "Skip real QMT integration test by default")
    def test_real_qmt_trading(self):
        """真实QMT交易测试（需要设置环境变量QMT_TEST_REAL=true）"""
        if not self.has_real_qmt:
            self.skipTest("Real QMT test not enabled")

        trader = QMTTrader(
            session_id=int(os.environ.get('QMT_SESSION_ID', '0')),
            account_id=os.environ.get('QMT_ACCOUNT_ID', ''),
            password=os.environ.get('QMT_PASSWORD', '')
        )

        if trader.is_connected():
            # 测试获取账户信息
            account_info = trader.get_account_info()
            self.assertIsInstance(account_info, dict)

            # 测试获取持仓
            positions = trader.get_positions()
            self.assertIsInstance(positions, list)

            # 获取交易统计
            stats = trader.get_trading_stats()
            self.assertIsInstance(stats, dict)
            self.assertTrue(stats['connected'])
        else:
            self.skipTest("QMT connection failed")


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)