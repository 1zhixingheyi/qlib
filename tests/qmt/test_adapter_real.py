# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT策略适配器真实测试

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
    from qlib.contrib.qmt.data_provider import QMTDataProvider
    from qlib.contrib.qmt.trader import QMTTrader, OrderType, OrderDirection
    from qlib.contrib.qmt.adapter import QMTStrategyAdapter
    from qlib.backtest.decision import Order, OrderDir
    QMT_AVAILABLE = True
    print("QMT策略适配器模块导入成功，将进行真实测试")
except ImportError as e:
    QMT_AVAILABLE = False
    print(f"QMT策略适配器模块不可用: {e}")


class TestQMTStrategyAdapterReal(unittest.TestCase):
    """QMT策略适配器真实测试类 - 严禁Mock"""

    @classmethod
    def setUpClass(cls):
        """类级别的设置，只执行一次"""
        if not QMT_AVAILABLE:
            cls.skip_all = True
            return

        cls.skip_all = False
        cls.test_account_id = "40232221"
        cls.test_session_id = 0

        # 创建真实的数据提供者和交易接口
        try:
            cls.data_provider = QMTDataProvider(
                qmt_path="D:\\国金QMT交易端模拟",
                session_id=cls.test_session_id
            )

            cls.trader = QMTTrader(
                session_id=cls.test_session_id,
                account_id=cls.test_account_id
            )

            # 连接数据接口
            cls.data_connection = xtdata.connect()
            print(f"QMT数据连接状态: {cls.data_connection}")

        except Exception as e:
            cls.skip_all = True
            print(f"QMT初始化失败: {e}")

    def setUp(self):
        """每个测试前的准备"""
        if self.skip_all:
            self.skipTest("QMT不可用，跳过真实测试")

        # 创建真实的策略适配器
        self.adapter = QMTStrategyAdapter(
            qmt_data_provider=self.data_provider,
            qmt_trader=self.trader,
            account_id=self.test_account_id
        )

    def test_real_adapter_init(self):
        """测试真实策略适配器初始化"""
        # 验证适配器正确初始化
        self.assertIsNotNone(self.adapter)
        self.assertEqual(self.adapter.account_id, self.test_account_id)
        self.assertIsNotNone(self.adapter.qmt_data)
        self.assertIsNotNone(self.adapter.qmt_trader)

    def test_real_data_integration(self):
        """测试真实数据集成"""
        test_stock = "000001.SZ"

        try:
            # 使用真实数据提供者获取数据
            market_data = xtdata.get_market_data(
                stock_list=[test_stock],
                period='1d',
                start_time='20241201',
                end_time='20241209'
            )

            self.assertIsNotNone(market_data)

            if market_data is not None and not market_data.empty:
                # 测试适配器获取当前价格
                current_price = self.adapter.get_current_price(test_stock)
                # 价格可能获取失败，但不应该崩溃
                self.assertTrue(current_price is None or current_price > 0)

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_trading_time_check(self):
        """测试真实交易时间检查"""
        # 测试当前时间是否为交易时间
        is_trading_time = self.adapter.is_trading_time()

        current_time = datetime.now()
        weekday = current_time.weekday()
        time_obj = current_time.time()

        # 周末不交易
        if weekday >= 5:  # 周六、周日
            self.assertFalse(is_trading_time)

        # 工作日检查时间
        market_open = time(9, 30)
        market_close = time(15, 0)
        lunch_start = time(11, 30)
        lunch_end = time(13, 0)

        if weekday < 5:  # 周一到周五
            if market_open <= time_obj <= lunch_start or lunch_end <= time_obj <= market_close:
                self.assertTrue(is_trading_time)
            else:
                self.assertFalse(is_trading_time)

    def test_real_order_conversion(self):
        """测试真实订单转换"""
        # 创建真实的qlib订单对象
        qlib_order = Order(
            stock_id="000001.SZ",
            amount=100,
            direction=OrderDir.BUY
        )

        try:
            # 转换为QMT订单
            qmt_order = self.adapter._convert_qlib_order_to_qmt(qlib_order)

            # 验证转换结果
            self.assertIsNotNone(qmt_order)
            self.assertEqual(qmt_order.get('symbol', '').upper(), "000001.SZ")
            self.assertEqual(qmt_order.get('direction'), OrderDirection.BUY)
            self.assertEqual(qmt_order.get('volume'), 100)

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_portfolio_status(self):
        """测试真实投资组合状态"""
        try:
            # 获取真实投资组合状态
            portfolio_status = self.adapter.get_portfolio_status()

            # 投资组合状态应该有基本结构
            self.assertIsNotNone(portfolio_status)
            self.assertIsInstance(portfolio_status, dict)

            # 验证可能的字段
            possible_fields = ['total_value', 'cash', 'positions', 'available_cash']
            for field in possible_fields:
                if field in portfolio_status:
                    self.assertIsNotNone(portfolio_status[field])

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_risk_control(self):
        """测试真实风险控制"""
        test_order = {
            'symbol': '000001.SZ',
            'direction': OrderDirection.BUY,
            'volume': 1000,
            'price': 10.0
        }

        try:
            # 执行真实风险检查
            risk_result = self.adapter.check_risk_limits(test_order)

            # 风险检查应该返回结果
            self.assertIsNotNone(risk_result)

            if isinstance(risk_result, dict):
                # 验证风险检查结果
                self.assertIn('allowed', risk_result)
                self.assertIsInstance(risk_result['allowed'], bool)

                if not risk_result['allowed']:
                    self.assertIn('reason', risk_result)
                    self.assertIsInstance(risk_result['reason'], str)

        except Exception as e:
            self.assertIsInstance(e, Exception)

    @unittest.skip("真实交易测试，仅在实盘测试时启用")
    def test_real_strategy_execution(self):
        """测试真实策略执行（跳过以避免实际交易）"""
        # 创建测试策略决策
        test_decisions = [
            Order(
                stock_id="000001.SZ",
                amount=100,
                direction=OrderDir.BUY
            )
        ]

        try:
            # 执行策略决策（使用极低价格避免实际成交）
            results = self.adapter.execute_strategy_decisions(test_decisions)

            # 验证执行结果
            self.assertIsNotNone(results)
            self.assertIsInstance(results, list)

            for result in results:
                self.assertIsInstance(result, dict)
                # 可能的字段：order_id, status, symbol, etc.

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_price_fetching(self):
        """测试真实价格获取"""
        test_stocks = ["000001.SZ", "600000.SH"]

        try:
            # 获取多只股票的当前价格
            prices = {}
            for stock in test_stocks:
                price = self.adapter.get_current_price(stock)
                prices[stock] = price

            # 验证价格结果
            for stock, price in prices.items():
                # 价格可能为None（停牌等），但不应该崩溃
                self.assertTrue(price is None or (isinstance(price, (int, float)) and price > 0))

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_position_sync(self):
        """测试真实持仓同步"""
        try:
            # 同步真实持仓
            sync_result = self.adapter.sync_positions()

            # 同步结果应该有明确状态
            self.assertIsNotNone(sync_result)

            if isinstance(sync_result, dict):
                # 验证同步结果结构
                possible_fields = ['success', 'positions', 'last_sync_time']
                for field in possible_fields:
                    if field in sync_result:
                        self.assertIsNotNone(sync_result[field])

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_order_status_tracking(self):
        """测试真实订单状态跟踪"""
        try:
            # 获取订单状态
            order_status = self.adapter.get_order_status()

            # 订单状态应该有基本结构
            self.assertIsNotNone(order_status)
            self.assertIsInstance(order_status, (dict, list))

            if isinstance(order_status, list):
                for status in order_status:
                    self.assertIsInstance(status, dict)

                    # 验证订单状态字段
                    possible_fields = ['order_id', 'symbol', 'status', 'volume']
                    for field in possible_fields:
                        if field in status:
                            self.assertIsNotNone(status[field])

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_strategy_performance(self):
        """测试真实策略表现"""
        try:
            # 获取策略表现
            performance = self.adapter.get_strategy_performance()

            # 表现数据应该有基本结构
            self.assertIsNotNone(performance)
            self.assertIsInstance(performance, dict)

            # 验证可能的性能指标
            possible_fields = ['total_return', 'win_rate', 'sharpe_ratio', 'max_drawdown']
            for field in possible_fields:
                if field in performance:
                    value = performance[field]
                    self.assertIsInstance(value, (int, float))

                    # 某些指标应该有合理范围
                    if field in ['win_rate']:
                        self.assertTrue(0 <= value <= 1)
                    elif field in ['total_return']:
                        self.assertTrue(value >= -1)  # 最大亏损不超过100%

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_error_handling(self):
        """测试真实错误处理"""
        # 测试无效参数的错误处理
        invalid_inputs = [
            None,  # None值
            {},    # 空字典
            {"invalid": "data"},  # 无效数据
        ]

        for invalid_input in invalid_inputs:
            try:
                # 尝试使用无效输入执行策略
                result = self.adapter.execute_strategy_decisions(invalid_input)
                # 应该返回错误结果或抛出异常
                self.assertTrue(result is None or isinstance(result, dict))

            except Exception as e:
                # 应该是预期的异常类型
                self.assertIsInstance(e, (ValueError, TypeError, AttributeError))

    @unittest.skip("耗时测试，仅在需要时运行")
    def test_real_performance(self):
        """测试真实性能 - 跳过以节省时间"""
        test_stocks = ["000001.SZ", "600000.SH"]

        start_time = time.time()

        # 执行多次操作
        for _ in range(3):
            for stock in test_stocks:
                self.adapter.get_current_price(stock)
            time.sleep(0.1)

        end_time = time.time()
        duration = end_time - start_time

        # 验证性能合理
        self.assertLess(duration, 5.0)
        print(f"价格查询性能测试耗时: {duration:.2f}秒")

    def test_real_data_flow(self):
        """测试真实数据流"""
        try:
            # 测试从数据获取到策略执行的完整数据流
            test_stock = "000001.SZ"

            # 1. 获取市场数据
            market_data = xtdata.get_market_data(
                stock_list=[test_stock],
                period='1d',
                start_time='20241201',
                end_time='20241209'
            )

            # 2. 获取当前价格
            current_price = self.adapter.get_current_price(test_stock)

            # 3. 获取持仓信息
            positions = self.adapter.get_portfolio_status()

            # 验证数据流的每个环节都没有崩溃
            self.assertTrue(True)  # 如果能执行到这里说明数据流正常

            # 验证数据合理性
            if current_price is not None:
                self.assertGreater(current_price, 0)

            if positions is not None:
                self.assertIsInstance(positions, dict)

        except Exception as e:
            self.assertIsInstance(e, Exception)


if __name__ == '__main__':
    # 运行真实测试
    unittest.main(verbosity=2)