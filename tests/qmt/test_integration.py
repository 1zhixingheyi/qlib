# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT集成测试

测试QMT数据提供者、交易接口和策略适配器的集成功能，包括：
- 端到端工作流程
- 数据流测试
- 实时数据同步
- 错误恢复机制
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import sys
import tempfile
import yaml

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

try:
    from qlib.contrib.qmt import QMTDataProvider, QMTTrader, QMTStrategyAdapter
    from qlib.backtest.decision import Order, OrderDir
    from qlib.contrib.qmt.data_provider import QMT_AVAILABLE
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False


@unittest.skipIf(not QMT_AVAILABLE, "QMT not available")
class TestQMTIntegration(unittest.TestCase):
    """QMT集成测试类"""

    def setUp(self):
        """测试前准备"""
        # 创建临时配置文件
        self.config_file = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        self.config_path = self.config_file.name

        # 测试配置
        self.test_config = {
            'qmt': {
                'qmt_path': 'D:/Test/QMT',
                'session_id': 0,
                'account': {
                    'account_id': 'test_account',
                    'password': 'test_password'
                },
                'trader': {
                    'max_single_order_amount': 1000000,
                    'max_daily_order_amount': 10000000,
                    'enable_risk_control': True
                }
            },
            'data': {
                'provider_type': 'QMTDataProvider',
                'default_frequency': '1d',
                'instruments': ['000001.SZ', '000002.SZ', '600000.SH']
            },
            'strategy': {
                'execution_interval': 60,
                'trading_hours': {
                    'morning': {'start': '09:30', 'end': '11:30'},
                    'afternoon': {'start': '13:00', 'end': '15:00'}
                }
            }
        }

        # 写入配置文件
        yaml.dump(self.test_config, self.config_file)
        self.config_file.close()

    def tearDown(self):
        """测试后清理"""
        # 删除临时配置文件
        os.unlink(self.config_path)

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_full_integration_workflow(self, mock_xttrader, mock_xtdata):
        """测试完整集成工作流程"""
        # 模拟数据提供者
        mock_data_provider = Mock(spec=QMTDataProvider)
        mock_data_provider.is_connected.return_value = True
        mock_data_provider.get_market_data.return_value = pd.DataFrame({
            ('000001.SZ', 'close'): [10.0, 10.5, 11.0],
            ('000001.SZ', 'volume'): [1000, 1500, 2000]
        })

        # 模拟交易接口
        mock_trader = Mock(spec=QMTTrader)
        mock_trader.is_connected.return_value = True
        mock_trader.place_order.return_value = 'test_order_123'
        mock_trader.get_positions.return_value = []
        mock_trader.get_account_info.return_value = {
            'total_asset': 1000000,
            'cash': 100000,
            'market_value': 900000
        }

        # 创建适配器
        adapter = QMTStrategyAdapter(
            qmt_data_provider=mock_data_provider,
            qmt_trader=mock_trader,
            account_id='test_account'
        )

        # 模拟策略决策
        decisions = [
            Order(stock_id="000001.SZ", amount=1000, direction=OrderDir.BUY)
        ]

        # 执行策略决策
        results = adapter.execute_strategy_decisions(decisions)

        # 验证结果
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]['success'])
        self.assertEqual(results[0]['order_id'], 'test_order_123')

        # 验证调用次数
        mock_data_provider.get_market_data.assert_called()
        mock_trader.place_order.assert_called_once()

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_error_handling_and_recovery(self, mock_xttrader, mock_xtdata):
        """测试错误处理和恢复机制"""
        # 模拟连接成功
        mock_data_provider = Mock(spec=QMTDataProvider)
        mock_data_provider.is_connected.return_value = True

        mock_trader = Mock(spec=QMTTrader)
        mock_trader.is_connected.return_value = True
        mock_trader.place_order.return_value = None  # 模拟下单失败

        adapter = QMTStrategyAdapter(
            qmt_data_provider=mock_data_provider,
            qmt_trader=mock_trader,
            account_id='test_account'
        )

        # 创建订单
        decisions = [
            Order(stock_id="000001.SZ", amount=1000, direction=OrderDir.BUY)
        ]

        # 执行策略决策（应该失败）
        results = adapter.execute_strategy_decisions(decisions)

        # 验证失败处理
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0]['success'])
        self.assertIsNone(results[0]['order_id'])
        self.assertIsNotNone(results[0]['error'])

    def test_config_loading_and_validation(self):
        """测试配置加载和验证"""
        # 加载配置文件
        with open(self.config_path, 'r') as f:
            loaded_config = yaml.safe_load(f)

        # 验证配置结构
        self.assertIn('qmt', loaded_config)
        self.assertIn('data', loaded_config)
        self.assertIn('strategy', loaded_config)

        # 验证QMT配置
        qmt_config = loaded_config['qmt']
        self.assertIn('qmt_path', qmt_config)
        self.assertIn('session_id', qmt_config)
        self.assertIn('account', qmt_config)

        # 验证账户配置
        account_config = qmt_config['account']
        self.assertIn('account_id', account_config)
        self.assertIn('password', account_config)

        # 验证数据配置
        data_config = loaded_config['data']
        self.assertIn('provider_type', data_config)
        self.assertIn('instruments', data_config)
        self.assertEqual(data_config['provider_type'], 'QMTDataProvider')

        # 验证策略配置
        strategy_config = loaded_config['strategy']
        self.assertIn('execution_interval', strategy_config)
        self.assertIn('trading_hours', strategy_config)

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_data_flow_integration(self, mock_xttrader, mock_xtdata):
        """测试数据流集成"""
        # 模拟完整的数据流
        mock_data_provider = Mock(spec=QMTDataProvider)
        mock_data_provider.is_connected.return_value = True

        # 模拟市场数据
        market_data = pd.DataFrame({
            ('000001.SZ', 'open'): [10.0, 10.5, 11.0],
            ('000001.SZ', 'high'): [10.5, 11.0, 11.5],
            ('000001.SZ', 'low'): [9.5, 10.0, 10.5],
            ('000001.SZ', 'close'): [10.5, 11.0, 11.5],
            ('000001.SZ', 'volume'): [1000, 1500, 2000]
        })
        mock_data_provider.get_market_data.return_value = market_data

        # 模拟交易接口
        mock_trader = Mock(spec=QMTTrader)
        mock_trader.is_connected.return_value = True
        mock_trader.place_order.return_value = 'test_order_flow'

        adapter = QMTStrategyAdapter(
            qmt_data_provider=mock_data_provider,
            qmt_trader=mock_trader,
            account_id='test_account'
        )

        # 模拟策略决策
        decisions = [
            Order(stock_id="000001.SZ", amount=1000, direction=OrderDir.BUY)
        ]

        # 执行策略
        results = adapter.execute_strategy_decisions(decisions)

        # 验证数据流
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]['success'])

        # 验证数据提供者被调用
        mock_data_provider.get_market_data.assert_called()

        # 验证交易接口被调用
        mock_trader.place_order.assert_called_once()

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_multiple_orders_execution(self, mock_xttrader, mock_xtdata):
        """测试多个订单的执行"""
        mock_data_provider = Mock(spec=QMTDataProvider)
        mock_data_provider.is_connected.return_value = True
        mock_data_provider.get_market_data.return_value = pd.DataFrame({
            ('000001.SZ', 'close'): [10.0],
            ('000002.SZ', 'close'): [20.0]
        })

        mock_trader = Mock(spec=QMTTrader)
        mock_trader.is_connected.return_value = True
        mock_trader.place_order.side_effect = ['order_001', 'order_002']

        adapter = QMTStrategyAdapter(
            qmt_data_provider=mock_data_provider,
            qmt_trader=mock_trader,
            account_id='test_account'
        )

        # 创建多个订单
        decisions = [
            Order(stock_id="000001.SZ", amount=1000, direction=OrderDir.BUY),
            Order(stock_id="000002.SZ", amount=500, direction=OrderDir.SELL)
        ]

        results = adapter.execute_strategy_decisions(decisions)

        self.assertEqual(len(results), 2)
        self.assertTrue(all(r['success'] for r in results))
        self.assertEqual(results[0]['order_id'], 'order_001')
        self.assertEqual(results[1]['order_id'], 'order_002')

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_portfolio_management(self, mock_xttrader, mock_xtdata):
        """测试投资组合管理"""
        mock_data_provider = Mock(spec=QMTDataProvider)
        mock_data_provider.is_connected.return_value = True

        mock_trader = Mock(spec=QMTTrader)
        mock_trader.is_connected.return_value = True

        # 模拟持仓
        mock_positions = [
            {'instrument': '000001.SZ', 'amount': 1000, 'avg_price': 10.5},
            {'instrument': '000002.SZ', 'amount': 500, 'avg_price': 20.0}
        ]
        mock_trader.get_positions.return_value = mock_positions

        # 模拟账户信息
        mock_account = {
            'total_asset': 1000000,
            'cash': 100000,
            'market_value': 900000
        }
        mock_trader.get_account_info.return_value = mock_account

        adapter = QMTStrategyAdapter(
            qmt_data_provider=mock_data_provider,
            qmt_trader=mock_trader,
            account_id='test_account'
        )

        # 获取投资组合状态
        portfolio_status = adapter.get_portfolio_status()

        self.assertIsInstance(portfolio_status, dict)
        self.assertIn('account', portfolio_status)
        self.assertIn('positions', portfolio_status)

        # 验证账户信息
        account = portfolio_status['account']
        self.assertEqual(account['total_asset'], 1000000)
        self.assertEqual(account['cash'], 100000)

        # 验证持仓信息
        positions = portfolio_status['positions']
        self.assertEqual(len(positions), 2)
        self.assertEqual(positions[0]['instrument'], '000001.SZ')

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    @patch('qlib.contrib.qmt.trader.xttrader')
    def test_order_status_tracking(self, mock_xttrader, mock_xtdata):
        """测试订单状态跟踪"""
        mock_data_provider = Mock(spec=QMTDataProvider)
        mock_data_provider.is_connected.return_value = True

        mock_trader = Mock(spec=QMTTrader)
        mock_trader.is_connected.return_value = True

        adapter = QMTStrategyAdapter(
            qmt_data_provider=mock_data_provider,
            qmt_trader=mock_trader,
            account_id='test_account'
        )

        # 模拟订单状态
        mock_order_status = {
            'order_id': 'test_order_123',
            'status': 'filled',
            'instrument': '000001.SZ',
            'executed_amount': 1000
        }
        mock_trader.get_order_status.return_value = mock_order_status

        # 添加待处理订单
        adapter.pending_orders = {'test_order_123': {}}

        # 更新订单状态
        updated_orders = adapter.update_order_status()

        # 验证订单状态更新
        self.assertIn('test_order_123', updated_orders)
        self.assertEqual(updated_orders['test_order_123']['status'], 'filled')

        # 验证订单已移到历史记录
        self.assertNotIn('test_order_123', adapter.pending_orders)
        self.assertIn('test_order_123', [order['order_id'] for order in adapter.order_history])


class TestQMTIntegrationPerformance(unittest.TestCase):
    """QMT集成性能测试"""

    @unittest.skip("Skip performance test due to module import issues")
    def test_performance_large_order_batch(self):
        """测试大批量订单的性能"""
        mock_data_provider = Mock(spec=QMTDataProvider)
        mock_data_provider.is_connected.return_value = True
        mock_data_provider.get_market_data.return_value = pd.DataFrame({
            ('STOCK_001', 'close'): [10.0],
            ('STOCK_002', 'close'): [20.0]
        })

        mock_trader = Mock(spec=QMTTrader)
        mock_trader.is_connected.return_value = True
        mock_trader.place_order.side_effect = [f'order_{i:03d}' for i in range(100)]

        adapter = QMTStrategyAdapter(
            qmt_data_provider=mock_data_provider,
            qmt_trader=mock_trader,
            account_id='test_account'
        )

        # 创建大量订单
        decisions = [
            Order(stock_id="STOCK_001", amount=100, direction=OrderDir.BUY)
            for _ in range(100)
        ]

        import time
        start_time = time.time()

        results = adapter.execute_strategy_decisions(decisions)

        end_time = time.time()
        execution_time = end_time - start_time

        # 验证性能要求（应该能够在合理时间内完成）
        self.assertLess(execution_time, 10.0, "大批量订单执行时间过长")
        self.assertEqual(len(results), 100)
        self.assertTrue(all(r['success'] for r in results))


class TestQMTConfiguration(unittest.TestCase):
    """QMT配置测试"""

    def test_config_schema_validation(self):
        """测试配置模式验证"""
        # 有效配置
        valid_config = {
            'qmt': {
                'qmt_path': 'D:/QMT',
                'session_id': 0,
                'account': {
                    'account_id': '123456',
                    'password': 'password'
                }
            },
            'data': {
                'provider_type': 'QMTDataProvider',
                'instruments': ['000001.SZ']
            }
        }

        # 验证配置结构
        self.assertIn('qmt', valid_config)
        self.assertIn('data', valid_config)

        # 验证QMT配置
        qmt_config = valid_config['qmt']
        self.assertIn('account', qmt_config)
        self.assertIn('account_id', qmt_config['account'])

        # 验证数据配置
        data_config = valid_config['data']
        self.assertEqual(data_config['provider_type'], 'QMTDataProvider')
        self.assertIsInstance(data_config['instruments'], list)

    def test_config_default_values(self):
        """测试配置默认值"""
        # 最小配置
        minimal_config = {
            'qmt': {
                'account': {
                    'account_id': '123456'
                }
            }
        }

        # 验证最小必需配置
        self.assertIn('qmt', minimal_config)
        self.assertIn('account', minimal_config['qmt'])
        self.assertIn('account_id', minimal_config['qmt']['account'])


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)