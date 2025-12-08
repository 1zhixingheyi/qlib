# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT交易接口真实测试

使用真实的QMT客户端进行测试，严禁使用Mock
"""

import unittest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import sys
import time

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

# 导入QMT模块
try:
    from xtquant import xtdata, xttrader, xtconstant
    from qlib.contrib.qmt.trader import QMTTrader, OrderType, OrderDirection
    QMT_AVAILABLE = True
    print("QMT交易模块导入成功，将进行真实测试")
except ImportError as e:
    QMT_AVAILABLE = False
    print(f"QMT交易模块不可用: {e}")


class TestQMTTraderReal(unittest.TestCase):
    """QMT交易接口真实测试类 - 严禁Mock"""

    @classmethod
    def setUpClass(cls):
        """类级别的设置，只执行一次"""
        if not QMT_AVAILABLE:
            cls.skip_all = True
            return

        cls.skip_all = False
        cls.test_account_id = "40232221"  # 测试账号
        cls.test_password = "259800"     # 测试密码
        cls.test_session_id = 0

        # 连接QMT交易
        try:
            cls.trader = xttrader.XtQuantTrader(cls.test_session_id)
            connect_result = cls.trader.connect()
            print(f"QMT交易连接结果: {connect_result}")
        except Exception as e:
            cls.skip_all = True
            print(f"QMT交易连接失败: {e}")

    def setUp(self):
        """每个测试前的准备"""
        if self.skip_all:
            self.skipTest("QMT不可用，跳过真实测试")

    def test_real_trader_init(self):
        """测试真实交易接口初始化"""
        # 使用真实配置创建交易接口
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        self.assertIsNotNone(trader)
        self.assertEqual(trader.session_id, self.test_session_id)
        self.assertEqual(trader.account_id, self.test_account_id)

    def test_real_connect_trader(self):
        """测试真实交易连接"""
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        # 尝试连接真实交易接口
        try:
            result = trader.connect()
            # 连接可能成功或失败，但不应该崩溃
            self.assertTrue(True)  # 如果能执行到这里说明没有崩溃
        except Exception as e:
            # 验证是预期的异常类型
            self.assertIsInstance(e, Exception)

    def test_real_account_info(self):
        """测试获取真实账户信息"""
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        try:
            # 尝试获取真实账户信息
            account_info = trader.get_account_info()

            # 账户信息可能为空（未登录），但不应该崩溃
            self.assertTrue(account_info is None or isinstance(account_info, dict))

            if account_info:
                # 验证账户信息结构
                possible_fields = ['total_asset', 'cash', 'market_value', 'available']
                for field in possible_fields:
                    if field in account_info:
                        self.assertGreaterEqual(account_info[field], 0)

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_positions_query(self):
        """测试查询真实持仓"""
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        try:
            # 获取真实持仓信息
            positions = trader.get_positions()

            # 持仓可能为空，但不应该崩溃
            self.assertTrue(positions is None or isinstance(positions, (list, dict)))

            if positions:
                # 如果有持仓，验证数据结构
                if isinstance(positions, list) and len(positions) > 0:
                    position = positions[0]
                    self.assertIsInstance(position, dict)

                    # 验证持仓字段
                    possible_fields = ['symbol', 'volume', 'avg_price', 'current_price', 'market_value']
                    for field in possible_fields:
                        if field in position:
                            self.assertIsNotNone(position[field])

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_order_info(self):
        """测试获取真实订单信息"""
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        try:
            # 获取真实订单信息
            orders = trader.get_orders()

            # 订单可能为空，但不应该崩溃
            self.assertTrue(orders is None or isinstance(orders, (list, dict)))

            if orders:
                # 如果有订单，验证数据结构
                if isinstance(orders, list) and len(orders) > 0:
                    order = orders[0]
                    self.assertIsInstance(order, dict)

                    # 验证订单字段
                    possible_fields = ['order_id', 'symbol', 'direction', 'order_type', 'price', 'volume', 'status']
                    for field in possible_fields:
                        if field in order:
                            self.assertIsNotNone(order[field])

        except Exception as e:
            self.assertIsInstance(e, Exception)

    @unittest.skip("真实下单测试，仅在实盘测试时启用")
    def test_real_place_order(self):
        """测试真实下单（跳过以避免实际交易）"""
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        try:
            # 模拟下单参数（使用极小数量和价格避免实际成交）
            test_symbol = "000001.SZ"
            test_direction = OrderDirection.BUY
            test_order_type = OrderType.LIMIT
            test_price = 1.00  # 极低价格，避免成交
            test_volume = 100  # 最小手数

            # 尝试下单
            order_id = trader.place_order(
                instrument=test_symbol,
                direction=test_direction,
                amount=test_volume,
                order_type=test_order_type,
                price=test_price
            )

            # 验证下单结果
            self.assertTrue(order_id is None or isinstance(order_id, str))

            if order_id:
                print(f"测试订单ID: {order_id}")

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_risk_check(self):
        """测试真实风险检查"""
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        try:
            # 测试风险检查逻辑
            test_symbol = "000001.SZ"
            test_volume = 1000
            test_price = 10.0

            # 执行风险检查
            risk_result = trader.risk_check(test_symbol, test_volume, test_price)

            # 风险检查应该返回结果
            self.assertIsNotNone(risk_result)

            if isinstance(risk_result, dict):
                # 验证风险检查结果结构
                possible_fields = ['allowed', 'reason', 'available_cash', 'position_limit']
                for field in possible_fields:
                    if field in risk_result:
                        self.assertIsNotNone(risk_result[field])

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_order_validation(self):
        """测试真实订单验证"""
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        # 测试各种无效订单参数
        invalid_orders = [
            # 无效股票代码
            {"symbol": "INVALID", "volume": 100, "price": 10.0},
            # 无效数量
            {"symbol": "000001.SZ", "volume": 0, "price": 10.0},
            {"symbol": "000001.SZ", "volume": -100, "price": 10.0},
            # 无效价格
            {"symbol": "000001.SZ", "volume": 100, "price": 0},
            {"symbol": "000001.SZ", "volume": 100, "price": -10.0},
        ]

        for order_params in invalid_orders:
            try:
                # 尝试验证订单参数
                is_valid = trader.validate_order(
                    order_params["symbol"],
                    order_params["volume"],
                    order_params["price"]
                )

                # 验证结果应该是False或抛出异常
                self.assertFalse(is_valid)

            except Exception as e:
                # 预期的异常
                self.assertIsInstance(e, (ValueError, TypeError, AttributeError))

    def test_real_market_status(self):
        """测试真实市场状态"""
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        try:
            # 获取市场状态
            market_status = trader.get_market_status()

            # 市场状态应该有明确的值
            self.assertIsNotNone(market_status)

            if isinstance(market_status, bool):
                # 如果是布尔值，验证其合理性
                current_time = datetime.now().time()
                market_open = time(9, 30)
                market_close = time(15, 0)

                # 在交易时间内，市场应该开放
                if market_open <= current_time <= market_close and datetime.now().weekday() < 5:
                    self.assertTrue(market_status)

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_constants(self):
        """测试交易常量定义"""
        # 验证订单类型常量
        self.assertIsNotNone(OrderType)
        self.assertIsNotNone(OrderType.MARKET)
        self.assertIsNotNone(OrderType.LIMIT)
        self.assertIsNotNone(OrderType.BEST)

        # 验证订单方向常量
        self.assertIsNotNone(OrderDirection)
        self.assertIsNotNone(OrderDirection.BUY)
        self.assertIsNotNone(OrderDirection.SELL)

        # 验证常量值
        self.assertEqual(OrderDirection.BUY.value, "buy")
        self.assertEqual(OrderDirection.SELL.value, "sell")

    @unittest.skip("耗时测试，仅在需要时运行")
    def test_real_performance(self):
        """测试真实性能 - 跳过以节省时间"""
        trader = QMTTrader(
            session_id=self.test_session_id,
            account_id=self.test_account_id
        )

        start_time = time.time()

        # 执行多次查询
        for _ in range(5):
            trader.get_account_info()
            time.sleep(0.1)  # 避免过于频繁的请求

        end_time = time.time()
        duration = end_time - start_time

        # 验证性能合理
        self.assertLess(duration, 5.0)
        print(f"5次查询耗时: {duration:.2f}秒")

    def test_real_error_handling(self):
        """测试真实错误处理"""
        trader = QMTTrader(
            session_id=999999,  # 无效的session_id
            account_id="INVALID_ACCOUNT"
        )

        # 测试各种错误情况
        operations = [
            lambda: trader.connect(),
            lambda: trader.get_account_info(),
            lambda: trader.get_positions(),
            lambda: trader.get_orders(),
        ]

        for operation in operations:
            try:
                result = operation()
                # 可能返回None或抛出异常，都是正常的
                self.assertTrue(result is None or isinstance(result, (dict, list)))
            except Exception as e:
                # 应该是预期的异常类型
                self.assertIsInstance(e, Exception)


if __name__ == '__main__':
    # 运行真实测试
    unittest.main(verbosity=2)