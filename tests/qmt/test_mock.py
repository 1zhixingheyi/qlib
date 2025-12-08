# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT Mock测试

用于验证测试框架功能的简单Mock测试
"""

import unittest
from unittest.mock import Mock, patch
import pandas as pd
import numpy as np
from datetime import datetime
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


class TestQMTMock(unittest.TestCase):
    """QMT Mock测试类"""

    def setUp(self):
        """测试前准备"""
        self.test_data = {
            'symbol': '000001.SZ',
            'datetime': datetime(2023, 1, 1),
            'open': 10.0,
            'high': 11.0,
            'low': 9.5,
            'close': 10.5,
            'volume': 1000000
        }

    def test_mock_data_provider(self):
        """测试Mock数据提供者"""
        # 创建Mock数据提供者
        mock_provider = Mock()

        # 配置Mock返回值
        mock_provider.get_market_data.return_value = pd.DataFrame([self.test_data])

        # 测试调用
        result = mock_provider.get_market_data(['000001.SZ'], '2023-01-01', '2023-01-02', '1d')

        # 验证结果
        self.assertIsInstance(result, pd.DataFrame)
        self.assertEqual(len(result), 1)
        mock_provider.get_market_data.assert_called_once()

    def test_mock_trader(self):
        """测试Mock交易接口"""
        # 创建Mock交易接口
        mock_trader = Mock()

        # 配置Mock返回值
        mock_trader.place_order.return_value = 'ORDER_123456'

        # 测试下单
        order_id = mock_trader.place_order('000001.SZ', 'buy', 1000, 10.5)

        # 验证结果
        self.assertEqual(order_id, 'ORDER_123456')
        mock_trader.place_order.assert_called_once_with('000001.SZ', 'buy', 1000, 10.5)

    def test_order_calculation(self):
        """测试订单计算逻辑"""
        # 测试A股交易规则
        shares = 1000
        price = 10.5

        # 计算订单金额（A股最少100股，100股递增）
        amount = shares * price

        self.assertEqual(amount, 10500.0)
        self.assertGreaterEqual(shares, 100)  # 最少100股
        self.assertEqual(shares % 100, 0)     # 100股整数倍

    def test_risk_control(self):
        """测试风险控制逻辑"""
        # 模拟账户和持仓
        account_value = 1000000  # 100万
        current_position = 50000  # 当前持仓5万

        # 测试最大持仓比例（10%）
        max_position = account_value * 0.1
        available_for_new_position = max_position - current_position

        self.assertEqual(max_position, 100000)
        self.assertEqual(available_for_new_position, 50000)

        # 如果新订单超过限制，应该被拒绝
        new_order_value = 60000
        order_allowed = new_order_value <= available_for_new_position
        self.assertFalse(order_allowed)

    def test_data_validation(self):
        """测试数据验证"""
        # 测试有效的股票代码
        valid_codes = ['000001.SZ', '600000.SH', '300001.SZ']

        for code in valid_codes:
            self.assertRegex(code, r'^\d{6}\.(SZ|SH)$')

        # 测试无效的股票代码
        invalid_codes = ['001', 'ABC', '123456', '000001.sz']  # 小写后缀无效

        for code in invalid_codes:
            self.assertNotRegex(code, r'^\d{6}\.(SZ|SH)$')

    def test_price_limits(self):
        """测试涨跌停限制"""
        yesterday_close = 10.0

        # A股涨跌停限制（约10%）
        max_up = yesterday_close * 1.1    # 涨停价
        max_down = yesterday_close * 0.9  # 跌停价

        # 测试有效价格
        valid_prices = [9.5, 10.0, 10.8]  # 在涨跌停范围内

        for price in valid_prices:
            self.assertGreaterEqual(price, max_down)
            self.assertLessEqual(price, max_up)

        # 测试无效价格
        invalid_prices = [8.5, 11.5]  # 超出涨跌停

        for price in invalid_prices:
            self.assertTrue(price < max_down or price > max_up)

    def test_trading_time(self):
        """测试交易时间验证"""
        from datetime import time

        # A股交易时间
        morning_start = time(9, 30)
        morning_end = time(11, 30)
        afternoon_start = time(13, 0)
        afternoon_end = time(15, 0)

        # 测试有效交易时间
        valid_times = [
            time(10, 0),    # 上午
            time(14, 0)     # 下午
        ]

        for t in valid_times:
            is_morning = morning_start <= t <= morning_end
            is_afternoon = afternoon_start <= t <= afternoon_end
            self.assertTrue(is_morning or is_afternoon)

        # 测试无效交易时间
        invalid_times = [
            time(9, 0),     # 太早
            time(12, 0),    # 午休
            time(15, 30)    # 太晚
        ]

        for t in invalid_times:
            is_morning = morning_start <= t <= morning_end
            is_afternoon = afternoon_start <= t <= afternoon_end
            self.assertFalse(is_morning and is_afternoon)


if __name__ == '__main__':
    unittest.main()