# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT测试配置和Fixture

提供QMT测试所需的配置、fixture和通用工具函数。
"""

import os
import pytest
import unittest.mock as mock
from unittest.mock import Mock, MagicMock
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# 测试环境变量
QMT_TEST_ENV_VARS = {
    'QMT_PATH': 'D:/Test/QMT',
    'QMT_SESSION_ID': '0',
    'QMT_ACCOUNT_ID': 'test_account',
    'QMT_PASSWORD': 'test_password',
    'QMT_TEST_REAL': 'false'
}


@pytest.fixture(scope="session", autouse=True)
def setup_qmt_environment():
    """设置QMT测试环境变量"""
    for key, value in QMT_TEST_ENV_VARS.items():
        if key not in os.environ:
            os.environ[key] = value


@pytest.fixture
def mock_qmt_data_provider():
    """模拟QMT数据提供者"""
    provider = Mock()
    provider.is_connected.return_value = True

    # 模拟市场数据
    market_data = pd.DataFrame({
        ('000001.SZ', 'open'): [10.0, 10.5, 11.0],
        ('000001.SZ', 'high'): [10.5, 11.0, 11.5],
        ('000001.SZ', 'low'): [9.5, 10.0, 10.5],
        ('000001.SZ', 'close'): [10.5, 11.0, 11.5],
        ('000001.SZ', 'volume'): [1000, 1500, 2000]
    })

    provider.get_market_data.return_value = market_data

    # 模拟股票列表
    provider.get_instruments.return_value = ['000001.SZ', '000002.SZ', '600000.SH']

    # 模拟tick数据
    tick_data = {
        '000001.SZ': pd.DataFrame({
            'lastPrice': [10.50, 10.51, 10.52],
            'volume': [100, 200, 150],
            'time': ['09:30:00', '09:30:01', '09:30:02']
        })
    }

    provider.get_tick_data.return_value = tick_data

    return provider


@pytest.fixture
def mock_qmt_trader():
    """模拟QMT交易接口"""
    trader = Mock()
    trader.is_connected.return_value = True

    # 模拟下单
    trader.place_order.return_value = 'test_order_123'

    # 模拟持仓
    mock_position = Mock()
    mock_position.stock_code = '000001.SZ'
    mock_position.can_use_volume = 1000
    mock_position.open_price = 10.50
    mock_position.market_value = 10500
    mock_position.unrealized_pnl = 500
    mock_position.unrealized_pnl_ratio = 0.05

    trader.get_positions.return_value = [mock_position]

    # 模拟账户信息
    mock_asset = Mock()
    mock_asset.total_asset = 1000000
    mock_asset.cash = 100000
    mock_asset.market_value = 900000
    mock_asset.frozen_cash = 0

    trader.get_account_info.return_value = {
        'total_asset': 1000000,
        'cash': 100000,
        'market_value': 900000
    }

    # 模拟订单状态
    mock_order = Mock()
    mock_order.order_id = 'test_order_123'
    mock_order.stock_code = '000001.SZ'
    mock_order.order_volume = 1000
    mock_order.traded_volume = 500
    mock_order.order_price = 10.50
    mock_order.traded_price = 10.52
    mock_order.order_time = datetime.now()
    mock_order.order_remark = 'test'

    trader.get_order_status.return_value = {
        'order_id': 'test_order_123',
        'status': 'filled',
        'instrument': '000001.SZ',
        'executed_amount': 500
    }

    trader.get_orders.return_value = [mock_order]

    return trader


@pytest.fixture
def sample_market_data():
    """示例市场数据"""
    return pd.DataFrame({
        ('000001.SZ', 'open'): [10.0, 10.5, 11.0, 11.5, 12.0],
        ('000001.SZ', 'high'): [10.5, 11.0, 11.5, 12.0, 12.5],
        ('000001.SZ', 'low'): [9.5, 10.0, 10.5, 11.0, 11.5],
        ('000001.SZ', 'close'): [10.5, 11.0, 11.5, 12.0, 12.5],
        ('000001.SZ', 'volume'): [1000, 1500, 2000, 1800, 2200],
        ('000002.SZ', 'open'): [20.0, 20.5, 21.0, 21.5, 22.0],
        ('000002.SZ', 'high'): [20.5, 21.0, 21.5, 22.0, 22.5],
        ('000002.SZ', 'low'): [19.5, 20.0, 20.5, 21.0, 21.5],
        ('000002.SZ', 'close'): [20.5, 21.0, 21.5, 22.0, 22.5],
        ('000002.SZ', 'volume'): [2000, 2500, 3000, 2800, 3200]
    }, index=pd.date_range('2023-12-01', periods=5, freq='D'))


@pytest.fixture
def sample_order():
    """示例订单"""
    from qlib.backtest.decision import Order, OrderDir
    return Order(stock_id="000001.SZ", amount=1000, direction=OrderDir.BUY)


@pytest.fixture
def sample_orders():
    """示例订单列表"""
    from qlib.backtest.decision import Order, OrderDir
    return [
        Order(stock_id="000001.SZ", amount=1000, direction=OrderDir.BUY),
        Order(stock_id="000002.SZ", amount=500, direction=OrderDir.SELL),
        Order(stock_id="600000.SH", amount=800, direction=OrderDir.BUY)
    ]


@pytest.fixture
def trading_hours_config():
    """交易时间配置"""
    return {
        'morning': {'start': '09:30', 'end': '11:30'},
        'afternoon': {'start': '13:00', 'end': '15:00'}
    }


class QMTTestBase(unittest.TestCase):
    """QMT测试基类"""

    def setUp(self):
        """测试前准备"""
        super().setUp()
        # 确保测试环境变量设置
        for key, value in QMT_TEST_ENV_VARS.items():
            if key not in os.environ:
                os.environ[key] = value

    def assertValidDataFrame(self, df, min_rows=1, required_columns=None):
        """验证DataFrame格式"""
        self.assertIsInstance(df, pd.DataFrame)
        self.assertGreaterEqual(len(df), min_rows)

        if required_columns:
            for col in required_columns:
                self.assertIn(col, df.columns)

    def assertValidOrderResult(self, result, expected_success=True):
        """验证订单结果格式"""
        self.assertIsInstance(result, dict)
        self.assertIn('success', result)
        self.assertEqual(result['success'], expected_success)

        if expected_success:
            self.assertIn('order_id', result)
            self.assertIsInstance(result['order_id'], str)
        else:
            self.assertIn('error', result)
            self.assertIsInstance(result['error'], str)

    def createMockQMTEnvironment(self):
        """创建模拟QMT环境"""
        with mock.patch('qlib.contrib.qmt.data_provider.xtdata') as mock_xtdata:
            with mock.patch('qlib.contrib.qmt.trader.xttrader') as mock_xttrader:
                with mock.patch('qlib.contrib.qmt.trader.xtconstant') as mock_constant:
                    # 设置模拟常量
                    mock_constant.STOCK_BUY = 23
                    mock_constant.STOCK_SELL = 24
                    mock_constant.FIX_PRICE = 2
                    mock_constant.MARKET_PRICE = 1
                    mock_constant.BEST_PRICE = 3
                    mock_constant.ORDER_SUCCEEDED = 3

                    # 设置连接成功
                    mock_xtdata.connect.return_value = 0
                    mock_xttrader.XtTrader.return_value = Mock()
                    mock_xttrader.XtTrader().connect.return_value = 0

                    yield mock_xtdata, mock_xttrader


def skip_if_no_qmt():
    """如果没有QMT环境则跳过测试的装饰器"""
    def decorator(func):
        def wrapper(self, *args, **kwargs):
            if os.environ.get('QMT_TEST_REAL', 'false').lower() != 'true':
                self.skipTest("Real QMT test not enabled. Set QMT_TEST_REAL=true to enable.")
            return func(self, *args, **kwargs)
        return wrapper
    return decorator


def mock_qmt_unavailable():
    """模拟QMT不可用的装饰器"""
    def decorator(func):
        def wrapper(self, *args, **kwargs):
            with mock.patch('qlib.contrib.qmt.data_provider.QMT_AVAILABLE', False):
                with mock.patch('qlib.contrib.qmt.trader.QMT_AVAILABLE', False):
                    with mock.patch('qlib.contrib.qmt.adapter.QMT_AVAILABLE', False):
                        self.skipTest("QMT not available in test environment")
        return wrapper
    return decorator


def create_test_config(**overrides):
    """创建测试配置"""
    base_config = {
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

    # 应用覆盖配置
    for key, value in overrides.items():
        if key in base_config:
            base_config[key].update(value)
        else:
            base_config[key] = value

    return base_config