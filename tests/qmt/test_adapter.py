# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT策略适配器测试

测试QMTStrategyAdapter类的各项功能，包括：
- 策略决策执行
- 投资组合管理
- 订单状态同步
- 风险控制集成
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

# 导入所需的类，如果不可用则使用Mock
QMT_AVAILABLE = False
QMTStrategyAdapter = None
QMTDataProvider = None
QMTTrader = None
Order = None
OrderDir = None

try:
    from qlib.contrib.qmt.adapter import QMTStrategyAdapter
    from qlib.contrib.qmt.data_provider import QMTDataProvider
    from qlib.contrib.qmt.trader import QMTTrader
    from qlib.backtest.decision import Order, OrderDir
    QMT_AVAILABLE = True
except ImportError:
    # 如果无法导入，创建Mock类以供装饰器使用
    class QMTStrategyAdapter:
        pass

    class QMTDataProvider:
        pass

    class QMTTrader:
        pass

    class Order:
        pass

    class OrderDir:
        pass


@unittest.skipIf(not QMT_AVAILABLE, "QMT not available")
class TestQMTStrategyAdapter(unittest.TestCase):
    """QMT策略适配器测试类"""

    def setUp(self):
        """测试前准备"""
        # 模拟数据提供者和交易接口
        self.mock_data_provider = Mock(spec=QMTDataProvider)
        self.mock_trader = Mock(spec=QMTTrader)

        # 模拟配置
        self.account_id = "test_account"
        self.config = {
            'order_delay': 0.1,
            'retry_times': 3,
            'enable_risk_control': True
        }

        self.adapter = QMTStrategyAdapter(
            qmt_data_provider=self.mock_data_provider,
            qmt_trader=self.mock_trader,
            account_id=self.account_id,
            **self.config
        )

    def test_init(self):
        """测试初始化"""
        self.assertEqual(self.adapter.qmt_data, self.mock_data_provider)
        self.assertEqual(self.adapter.qmt_trader, self.mock_trader)
        self.assertEqual(self.adapter.account_id, self.account_id)
        self.assertEqual(self.adapter.order_delay, 0.1)
        self.assertTrue(self.adapter.enable_risk_control)

    @patch.object(QMTStrategyAdapter, '_sync_positions')
    def test_init_sync_positions(self, mock_sync):
        """测试初始化时同步持仓"""
        mock_sync.return_value = None

        adapter = QMTStrategyAdapter(
            qmt_data_provider=self.mock_data_provider,
            qmt_trader=self.mock_trader,
            account_id=self.account_id
        )

        mock_sync.assert_called_once()

    def test_execute_strategy_decisions_success(self):
        """测试成功执行策略决策"""
        # 模拟订单
        orders = [
            Order(stock_id="000001.SZ", amount=1000, direction=OrderDir.BUY),
            Order(stock_id="000002.SZ", amount=500, direction=OrderDir.SELL)
        ]

        # 模拟执行结果
        self.mock_trader.place_order.return_value = "test_order_123"

        # 模拟持仓同步
        self.adapter._sync_positions = Mock()

        results = self.adapter.execute_strategy_decisions(orders)

        self.assertEqual(len(results), 2)
        self.assertTrue(results[0]['success'])
        self.assertEqual(results[0]['order_id'], "test_order_123")

    def test_execute_strategy_decisions_failure(self):
        """测试执行策略决策失败"""
        # 模拟订单
        orders = [
            Order(stock_id="000001.SZ", amount=1000, direction=OrderDir.BUY)
        ]

        # 模拟执行失败
        self.mock_trader.place_order.return_value = None

        # 模拟持仓同步
        self.adapter._sync_positions = Mock()

        results = self.adapter.execute_strategy_decisions(orders)

        self.assertEqual(len(results), 1)
        self.assertFalse(results[0]['success'])
        self.assertIsNone(results[0]['order_id'])

    def test_execute_single_decision_order(self):
        """测试执行单个订单决策"""
        order = Order(stock_id="000001.SZ", amount=1000, direction=OrderDir.BUY)

        # 模拟价格获取
        self.mock_data_provider.get_market_data.return_value = pd.DataFrame({
            ('000001.SZ', 'close'): [10.50]
        })

        # 模拟下单
        self.mock_trader.place_order.return_value = "test_order_456"

        # 模拟风险检查通过
        with patch.object(self.adapter, '_check_risk_limits', return_value=True):
            result = self.adapter._execute_single_decision(order, datetime.now())

        self.assertEqual(result['decision'], order)
        self.assertTrue(result['success'])
        self.assertEqual(result['order_id'], "test_order_456")

    def test_convert_order_direction(self):
        """测试订单方向转换"""
        buy_direction = self.adapter._convert_order_direction(OrderDir.BUY)
        sell_direction = self.adapter._convert_order_direction(OrderDir.SELL)

        self.assertEqual(buy_direction.value, "buy")
        self.assertEqual(sell_direction.value, "sell")

    def test_get_current_price(self):
        """测试获取当前价格"""
        # 模拟市场数据
        mock_data = pd.DataFrame({
            ('000001.SZ', 'close'): [10.50]
        })

        self.mock_data_provider.get_market_data.return_value = mock_data

        price = self.adapter._get_current_price("000001.SZ")

        self.assertEqual(price, 10.50)

    def test_get_current_price_error(self):
        """测试获取当前价格错误处理"""
        # 模拟空数据
        self.mock_data_provider.get_market_data.return_value = pd.DataFrame()

        price = self.adapter._get_current_price("000001.SZ")

        self.assertEqual(price, 0.0)

    def test_check_risk_limits_buy(self):
        """测试买入风险检查"""
        # 模拟无持仓
        with patch.object(self.adapter, 'current_positions', {}):
            # 模拟交易时间
            with patch.object(self.adapter, '_is_trading_time', return_value=True):
                result = self.adapter._check_risk_limits(
                    instrument="000001.SZ",
                    direction="buy",
                    amount=1000,
                    current_price=10.0
                )
                self.assertTrue(result)

    def test_check_risk_limits_sell_insufficient(self):
        """测试卖出风险检查 - 持仓不足"""
        # 模拟有500股持仓，但想卖出1000股
        with patch.object(self.adapter, 'current_positions', {"000001.SZ": {"amount": 500}}):
            with patch.object(self.adapter, '_is_trading_time', return_value=True):
                result = self.adapter._check_risk_limits(
                    instrument="000001.SZ",
                    direction="sell",
                    amount=1000,
                    current_price=10.0
                )
                self.assertFalse(result)

    def test_check_risk_limits_non_trading_time(self):
        """测试非交易时间风险检查"""
        with patch.object(self.adapter, '_is_trading_time', return_value=False):
            result = self.adapter._check_risk_limits(
                instrument="000001.SZ",
                direction="buy",
                amount=1000,
                current_price=10.0
            )
            self.assertFalse(result)

    def test_is_trading_time_morning(self):
        """测试上午交易时间"""
        morning_time = datetime(2023, 12, 1, 10, 30, 0)
        result = self.adapter._is_trading_time(morning_time)
        self.assertTrue(result)

    def test_is_trading_time_afternoon(self):
        """测试下午交易时间"""
        afternoon_time = datetime(2023, 12, 1, 14, 30, 0)
        result = self.adapter._is_trading_time(afternoon_time)
        self.assertTrue(result)

    def test_is_trading_time_non_trading(self):
        """测试非交易时间"""
        lunch_time = datetime(2023, 12, 1, 12, 0, 0)
        result = self.adapter._is_trading_time(lunch_time)
        self.assertFalse(result)

    def test_is_trading_time_weekend(self):
        """测试周末时间"""
        saturday_time = datetime(2023, 12, 2, 10, 30, 0)  # 周六
        result = self.adapter._is_trading_time(saturday_time)
        self.assertFalse(result)

    def test_update_order_status(self):
        """测试更新订单状态"""
        # 模拟订单状态
        mock_orders = [
            Mock(order_id="test_order_1", status="filled"),
            Mock(order_id="test_order_2", status="pending")
        ]
        self.mock_trader.get_order_status.return_value = {
            "order_id": "test_order_1",
            "status": "filled"
        }

        # 模拟待处理订单
        self.adapter.pending_orders = {"test_order_1": {}, "test_order_2": {}}

        updated_orders = self.adapter.update_order_status()

        # 验证完成的订单被移到历史记录
        self.assertIn("test_order_1", self.adapter.order_history)
        self.assertNotIn("test_order_1", self.adapter.pending_orders)
        self.assertIn("test_order_2", self.adapter.pending_orders)

    def test_get_portfolio_status(self):
        """测试获取投资组合状态"""
        # 模拟账户信息
        mock_account = {
            "total_asset": 1000000,
            "cash": 100000,
            "market_value": 900000
        }

        # 模拟持仓信息
        mock_positions = [
            {"instrument": "000001.SZ", "amount": 1000},
            {"instrument": "000002.SZ", "amount": 500}
        ]

        self.mock_trader.get_account_info.return_value = mock_account
        self.mock_trader.get_positions.return_value = mock_positions

        status = self.adapter.get_portfolio_status()

        self.assertIsInstance(status, dict)
        self.assertIn('account', status)
        self.assertIn('positions', status)
        self.assertIn('pending_orders', status)
        self.assertIn('order_history_count', status)
        self.assertIn('last_update', status)

    def test_cancel_all_pending_orders(self):
        """测试撤销所有待处理订单"""
        # 模拟待处理订单
        self.adapter.pending_orders = {
            "test_order_1": {},
            "test_order_2": {}
        }

        # 模拟撤单成功
        self.mock_trader.cancel_order.return_value = True

        results = self.adapter.cancel_all_pending_orders()

        self.assertEqual(len(results), 2)
        self.assertTrue(results["test_order_1"])
        self.assertTrue(results["test_order_2"])
        self.assertEqual(len(self.adapter.pending_orders), 0)
        self.assertEqual(len(self.adapter.order_history), 2)

    def test_get_strategy_performance(self):
        """测试获取策略表现"""
        # 添加一些历史订单
        self.adapter.order_history = [
            {"status": "filled", "executed_time": datetime.now()},
            {"status": "filled", "executed_time": datetime.now()},
            {"status": "cancelled", "executed_time": datetime.now()}
        ]

        performance = self.adapter.get_strategy_performance()

        self.assertIsInstance(performance, dict)
        self.assertIn('total_orders', performance)
        self.assertIn('successful_orders', performance)
        self.assertIn('success_rate', performance)
        self.assertIn('pending_orders', performance)
        self.assertIn('daily_stats', performance)

        self.assertEqual(performance['total_orders'], 3)
        self.assertEqual(performance['successful_orders'], 2)
        self.assertAlmostEqual(performance['success_rate'], 2/3, places=2)

    def test_run_strategy_basic(self):
        """测试策略运行基本流程"""
        # 模拟策略
        mock_strategy = Mock()
        mock_strategy.generate_trade_decision.return_value = []

        # 模拟数据
        mock_data = pd.DataFrame()

        # 模拟执行配置
        execution_config = {
            'execution_interval': 60
        }

        data_config = {
            'instruments': ['000001.SZ'],
            'frequency': '1d'
        }

        # 使用patch避免实际运行循环
        with patch.object(self.adapter, 'execute_strategy_decisions') as mock_execute:
            with patch.object(self.adapter, 'update_order_status') as mock_update:
                with patch('time.sleep'):  # 避免实际等待
                    with patch('datetime.datetime') as mock_datetime:
                        # 模拟交易时间
                        mock_datetime.now.return_value = datetime(2023, 12, 1, 10, 30, 0)
                        with patch.object(self.adapter, '_is_trading_time', return_value=True):
                            self.adapter.run_strategy(mock_strategy, data_config, execution_config)

                            # 验证方法调用
                            mock_strategy.generate_trade_decision.assert_called_once()
                            mock_execute.assert_called_once()


class TestQMTStrategyAdapterIntegration(unittest.TestCase):
    """QMT策略适配器集成测试"""

    def setUp(self):
        """测试前准备"""
        # 检查是否有真实的QMT环境
        self.has_real_qmt = os.environ.get('QMT_TEST_REAL', 'false').lower() == 'true'

    @unittest.skipIf(True, "Skip real QMT integration test by default")
    def test_real_qmt_strategy_execution(self):
        """真实QMT策略执行测试（需要设置环境变量QMT_TEST_REAL=true）"""
        if not self.has_real_qmt:
            self.skipTest("Real QMT test not enabled")

        # 创建真实的QMT组件
        data_provider = QMTDataProvider(
            qmt_path=os.environ.get('QMT_PATH', ''),
            session_id=int(os.environ.get('QMT_SESSION_ID', '0'))
        )

        trader = QMTTrader(
            session_id=int(os.environ.get('QMT_SESSION_ID', '0')),
            account_id=os.environ.get('QMT_ACCOUNT_ID', ''),
            password=os.environ.get('QMT_PASSWORD', '')
        )

        if data_provider.is_connected() and trader.is_connected():
            # 创建适配器
            adapter = QMTStrategyAdapter(
                qmt_data_provider=data_provider,
                qmt_trader=trader,
                account_id=os.environ.get('QMT_ACCOUNT_ID', '')
            )

            # 测试获取投资组合状态
            portfolio_status = adapter.get_portfolio_status()
            self.assertIsInstance(portfolio_status, dict)

            # 测试获取策略表现
            performance = adapter.get_strategy_performance()
            self.assertIsInstance(performance, dict)

            # 测试交易统计
            trading_stats = adapter.get_trading_stats()
            self.assertIsInstance(trading_stats, dict)
        else:
            self.skipTest("QMT connection failed")


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)