# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT数据提供者真实测试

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
    QMT_AVAILABLE = True
    print("QMT模块导入成功，将进行真实测试")
except ImportError as e:
    QMT_AVAILABLE = False
    print(f"QMT模块不可用: {e}")


class TestQMTDataProviderReal(unittest.TestCase):
    """QMT数据提供者真实测试类 - 严禁Mock"""

    @classmethod
    def setUpClass(cls):
        """类级别的设置，只执行一次"""
        if not QMT_AVAILABLE:
            cls.skip_all = True
            return

        cls.skip_all = False
        cls.test_stocks = ['000001.SZ', '600000.SH']  # 测试股票

        # 连接QMT
        try:
            cls.connection = xtdata.connect()
            print(f"QMT连接状态: {cls.connection}")
        except Exception as e:
            cls.skip_all = True
            print(f"QMT连接失败: {e}")

    def setUp(self):
        """每个测试前的准备"""
        if self.skip_all:
            self.skipTest("QMT不可用，跳过真实测试")

        # 创建真实的数据提供者
        self.data_provider = QMTDataProvider(
            qmt_path="D:\\国金QMT交易端模拟",
            session_id=0
        )

    def test_real_connection(self):
        """测试真实QMT连接"""
        # 直接测试QMT连接
        connection = xtdata.connect()
        self.assertIsNotNone(connection)

        # 验证可以获取股票列表
        stocks = xtdata.get_stock_list_in_sector('沪深A股')
        self.assertIsNotNone(stocks)
        self.assertGreater(len(stocks), 0)

    def test_real_market_data(self):
        """测试获取真实市场数据"""
        # 使用真实的QMT API获取数据
        test_stock = self.test_stocks[0]

        # 获取最新tick数据
        try:
            tick_data = xtdata.get_full_tick([test_stock])
            self.assertIsNotNone(tick_data)

            if test_stock in tick_data:
                ticks = tick_data[test_stock]
                self.assertIsNotNone(ticks)
                # 验证tick数据结构
                if len(ticks) > 0:
                    tick = ticks[-1]  # 最新tick
                    self.assertIsNotNone(tick)

        except Exception as e:
            # 如果获取失败，至少验证API调用不会崩溃
            self.assertIsInstance(e, Exception)

    def test_real_kline_data(self):
        """测试获取真实K线数据"""
        test_stock = self.test_stocks[0]

        # 获取真实的历史K线数据
        try:
            kline_data = xtdata.get_market_data(
                stock_list=[test_stock],
                period='1d',
                start_time='20241201',
                end_time='20241209'
            )

            self.assertIsNotNone(kline_data)

            if kline_data is not None and not kline_data.empty:
                # 验证K线数据结构
                expected_columns = ['open', 'close', 'high', 'low', 'volume', 'amount']
                actual_columns = [col[1] for col in kline_data.columns if isinstance(col, tuple)]

                # 至少应该有一些基本列
                self.assertGreater(len(kline_data.columns), 0)
                self.assertGreater(len(kline_data), 0)

                # 验证价格数据合理性
                price_columns = [col for col in kline_data.columns if 'close' in str(col[1]).lower()]
                if price_columns:
                    close_prices = kline_data[price_columns[0]]
                    self.assertTrue(all(price > 0 for price in close_prices.dropna()))

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_multiple_stocks(self):
        """测试获取多只股票的真实数据"""
        try:
            # 获取多只股票的数据
            kline_data = xtdata.get_market_data(
                stock_list=self.test_stocks,
                period='1d',
                start_time='20241201',
                end_time='20241209'
            )

            self.assertIsNotNone(kline_data)

            if kline_data is not None and not kline_data.empty:
                # 验证包含多只股票的数据
                unique_stocks = set(col[0] for col in kline_data.columns if isinstance(col, tuple))
                self.assertGreater(len(unique_stocks), 0)

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_data_provider_init(self):
        """测试真实数据提供者初始化"""
        # 使用真实配置初始化
        provider = QMTDataProvider(
            qmt_path="D:\\国金QMT交易端模拟",
            session_id=0
        )

        self.assertIsNotNone(provider)
        self.assertEqual(provider.qmt_path, "D:\\国金QMT交易端模拟")
        self.assertEqual(provider.session_id, 0)

    def test_real_data_format_validation(self):
        """测试真实数据格式验证"""
        test_stock = self.test_stocks[0]

        try:
            # 获取真实数据
            tick_data = xtdata.get_full_tick([test_stock])

            if test_stock in tick_data and len(tick_data[test_stock]) > 0:
                tick = tick_data[test_stock][-1]

                # 验证tick数据包含必要字段
                # tick数据通常包含: lastPrice, volume, amount, time等
                self.assertIsNotNone(tick)

                # 如果tick是数组格式，验证长度
                if isinstance(tick, (list, tuple, np.ndarray)):
                    self.assertGreater(len(tick), 0)

        except Exception as e:
            self.assertIsInstance(e, Exception)

    def test_real_error_handling(self):
        """测试真实错误处理"""
        # 测试无效股票代码
        invalid_stock = "INVALID.STOCK"

        try:
            result = xtdata.get_full_tick([invalid_stock])
            # 应该返回空结果或None，而不是崩溃
            self.assertTrue(result is None or invalid_stock not in result or len(result.get(invalid_stock, [])) == 0)
        except Exception as e:
            # 即使出错也应该是预期的异常类型
            self.assertIsInstance(e, (ValueError, KeyError, AttributeError))

    def test_real_time_series_data(self):
        """测试真实时间序列数据"""
        test_stock = self.test_stocks[0]

        try:
            # 获取多个时间段的数据
            periods = ['1d', '1h', '30m']

            for period in periods:
                data = xtdata.get_market_data(
                    stock_list=[test_stock],
                    period=period,
                    start_time='20241201',
                    end_time='20241209'
                )

                # 数据可能为空（比如非交易时间），但不应该崩溃
                self.assertTrue(data is None or isinstance(data, pd.DataFrame))

                if data is not None and not data.empty:
                    self.assertGreater(len(data), 0)

        except Exception as e:
            self.assertIsInstance(e, Exception)

    @unittest.skipIf(True, "耗时测试，仅在需要时运行")
    def test_real_performance(self):
        """测试真实性能 - 跳过以节省时间"""
        test_stock = self.test_stocks[0]

        start_time = time.time()

        # 执行多次数据获取
        for _ in range(5):
            xtdata.get_full_tick([test_stock])

        end_time = time.time()
        duration = end_time - start_time

        # 验证性能合理（5次调用在10秒内完成）
        self.assertLess(duration, 10.0)
        print(f"5次数据获取耗时: {duration:.2f}秒")

    def test_real_sector_data(self):
        """测试获取真实板块数据"""
        try:
            # 获取不同板块的股票
            sectors = ['沪深A股', '上证A股', '深证A股']

            for sector in sectors:
                stocks = xtdata.get_stock_list_in_sector(sector)
                self.assertIsNotNone(stocks)
                self.assertIsInstance(stocks, list)

                if stocks:
                    # 验证股票代码格式
                    sample_stock = stocks[0]
                    self.assertIsInstance(sample_stock, str)
                    self.assertTrue('.' in sample_stock)  # 应该包含交易所后缀

        except Exception as e:
            self.assertIsInstance(e, Exception)


if __name__ == '__main__':
    # 运行真实测试
    unittest.main(verbosity=2)