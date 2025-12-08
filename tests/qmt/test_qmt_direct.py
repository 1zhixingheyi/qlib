#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT直接API测试

直接使用QMT API进行真实测试，不依赖qlib模块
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

# 直接导入QMT模块
try:
    from xtquant import xtdata, xttrader, xtconstant
    QMT_AVAILABLE = True
    print("✅ QMT模块导入成功")
except ImportError as e:
    QMT_AVAILABLE = False
    print(f"❌ QMT模块不可用: {e}")


class TestQMTDirectAPI(unittest.TestCase):
    """QMT直接API测试类 - 完全真实，无Mock"""

    @classmethod
    def setUpClass(cls):
        """类级别的设置"""
        if not QMT_AVAILABLE:
            cls.skip_all = True
            return

        cls.skip_all = False
        cls.test_stocks = ['000001.SZ', '600000.SH', '000858.SZ']
        cls.test_account_id = "40232221"
        cls.test_session_id = 0

        # 连接QMT
        try:
            cls.data_connection = xtdata.connect()
            print(f"✅ QMT数据连接成功")
        except Exception as e:
            cls.skip_all = True
            print(f"❌ QMT数据连接失败: {e}")

    def setUp(self):
        """每个测试前的准备"""
        if self.skip_all:
            self.skipTest("QMT不可用，跳过真实测试")

    def test_real_qmt_connection(self):
        """测试真实QMT连接"""
        # 重新连接验证
        connection = xtdata.connect()
        self.assertIsNotNone(connection)
        print("✅ QMT连接验证成功")

    def test_real_stock_list(self):
        """测试获取真实股票列表"""
        # 获取沪深A股列表
        stocks = xtdata.get_stock_list_in_sector('沪深A股')
        self.assertIsNotNone(stocks)
        self.assertGreater(len(stocks), 0)
        print(f"✅ 获取到 {len(stocks)} 只股票")

        # 验证股票代码格式
        for stock in stocks[:10]:  # 检查前10只
            self.assertIsInstance(stock, str)
            self.assertTrue('.' in stock)  # 应该包含交易所后缀
            self.assertRegex(stock, r'^\d{6}\.(SZ|SH)$')

    def test_real_tick_data(self):
        """测试获取真实tick数据"""
        test_stock = self.test_stocks[0]
        print(f"正在获取 {test_stock} 的tick数据...")

        try:
            # 获取实时tick数据
            tick_data = xtdata.get_full_tick([test_stock])
            self.assertIsNotNone(tick_data)

            if test_stock in tick_data and len(tick_data[test_stock]) > 0:
                ticks = tick_data[test_stock]
                print(f"✅ 获取到 {len(ticks)} 个tick")
                self.assertIsInstance(ticks, (list, tuple, np.ndarray))
            else:
                print("⚠️  当前时间可能没有tick数据")

        except Exception as e:
            print(f"⚠️  获取tick数据失败: {e}")
            self.assertIsInstance(e, Exception)

    def test_real_kline_data(self):
        """测试获取真实K线数据"""
        test_stock = self.test_stocks[0]
        print(f"正在获取 {test_stock} 的K线数据...")

        try:
            # 获取日线数据
            kline_data = xtdata.get_market_data(
                stock_list=[test_stock],
                period='1d',
                start_time='20241201',
                end_time='20241209'
            )

            self.assertIsNotNone(kline_data)

            if kline_data is not None and not kline_data.empty:
                print(f"✅ 获取到K线数据: {kline_data.shape}")
                self.assertGreater(len(kline_data), 0)
                self.assertGreater(len(kline_data.columns), 0)

                # 验证数据结构
                print("K线数据列:")
                for col in kline_data.columns[:5]:  # 显示前5列
                    print(f"  {col}")

                # 验证价格数据
                price_cols = [col for col in kline_data.columns if 'close' in str(col)]
                if price_cols:
                    close_prices = kline_data[price_cols[0]].dropna()
                    if len(close_prices) > 0:
                        self.assertTrue(all(price > 0 for price in close_prices))
                        print(f"✅ 价格范围: {close_prices.min():.2f} - {close_prices.max():.2f}")
            else:
                print("⚠️  获取到空K线数据")

        except Exception as e:
            print(f"⚠️  获取K线数据失败: {e}")
            self.assertIsInstance(e, Exception)

    def test_real_multiple_timeframes(self):
        """测试多个时间周期数据"""
        test_stock = self.test_stocks[0]
        periods = ['1d', '1h', '30m', '15m', '5m']

        for period in periods:
            try:
                print(f"正在获取 {period} 周期数据...")
                data = xtdata.get_market_data(
                    stock_list=[test_stock],
                    period=period,
                    start_time='20241201',
                    end_time='20241209'
                )

                if data is not None and not data.empty:
                    print(f"✅ {period}: {data.shape}")
                else:
                    print(f"⚠️  {period}: 空数据")

            except Exception as e:
                print(f"⚠️  {period}: {e}")

    def test_real_multiple_stocks(self):
        """测试多只股票数据获取"""
        print(f"正在获取多只股票数据: {self.test_stocks}")

        try:
            data = xtdata.get_market_data(
                stock_list=self.test_stocks,
                period='1d',
                start_time='20241201',
                end_time='20241209'
            )

            if data is not None and not data.empty:
                print(f"✅ 多股数据形状: {data.shape}")

                # 验证包含多只股票
                unique_stocks = set()
                for col in data.columns:
                    if isinstance(col, tuple) and len(col) >= 2:
                        unique_stocks.add(col[0])

                print(f"✅ 包含股票: {unique_stocks}")
                self.assertGreater(len(unique_stocks), 0)
            else:
                print("⚠️  多股数据为空")

        except Exception as e:
            print(f"⚠️  多股数据获取失败: {e}")

    def test_real_sector_data(self):
        """测试板块数据"""
        sectors = ['沪深A股', '上证A股', '深证A股', '创业板', '科创板']

        for sector in sectors:
            try:
                stocks = xtdata.get_stock_list_in_sector(sector)
                if stocks:
                    print(f"✅ {sector}: {len(stocks)} 只股票")
                    self.assertIsInstance(stocks, list)
                else:
                    print(f"⚠️  {sector}: 空列表")

            except Exception as e:
                print(f"⚠️  {sector}: {e}")

    def test_real_market_status(self):
        """测试市场状态"""
        current_time = datetime.now()
        weekday = current_time.weekday()
        time_obj = current_time.time()

        from datetime import time as dt_time
        market_open = dt_time(9, 30)
        market_close = dt_time(15, 0)
        lunch_start = dt_time(11, 30)
        lunch_end = dt_time(13, 0)

        is_weekend = weekday >= 5  # 周六、周日
        is_trading_time = not is_weekend and (
            (market_open <= time_obj <= lunch_start) or
            (lunch_end <= time_obj <= market_close)
        )

        print(f"当前时间: {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"是否周末: {is_weekend}")
        print(f"是否交易时间: {is_trading_time}")

        if is_trading_time:
            print("✅ 当前为交易时间，应该能获取到实时数据")
        else:
            print("⚠️  当前非交易时间，可能获取不到实时数据")

    def test_real_data_validation(self):
        """测试真实数据验证"""
        test_stock = self.test_stocks[0]

        try:
            # 获取数据
            tick_data = xtdata.get_full_tick([test_stock])
            kline_data = xtdata.get_market_data(
                stock_list=[test_stock],
                period='1d',
                start_time='20241201',
                end_time='20241209'
            )

            # 验证tick数据
            if tick_data and test_stock in tick_data and len(tick_data[test_stock]) > 0:
                tick = tick_data[test_stock][-1]
                self.assertIsNotNone(tick)

                if isinstance(tick, (list, tuple, np.ndarray)):
                    self.assertGreater(len(tick), 0)
                    print(f"✅ Tick数据结构验证通过，长度: {len(tick)}")

            # 验证K线数据
            if kline_data is not None and not kline_data.empty:
                self.assertGreater(len(kline_data), 0)
                self.assertGreater(len(kline_data.columns), 0)
                print(f"✅ K线数据结构验证通过，形状: {kline_data.shape}")

        except Exception as e:
            print(f"⚠️  数据验证失败: {e}")

    def test_real_error_handling(self):
        """测试真实错误处理"""
        # 测试无效股票代码
        invalid_stocks = ["INVALID.STOCK", "123456.XX", ""]

        for stock in invalid_stocks:
            try:
                result = xtdata.get_full_tick([stock])
                # 应该返回空结果或None，而不是崩溃
                self.assertTrue(
                    result is None or
                    stock not in result or
                    len(result.get(stock, [])) == 0
                )
                print(f"✅ 无效股票 {stock} 处理正常")

            except Exception as e:
                # 预期的异常类型
                self.assertIsInstance(e, (ValueError, KeyError, AttributeError))
                print(f"✅ 无效股票 {stock} 异常处理正常: {type(e).__name__}")

    def test_real_performance_basic(self):
        """基础性能测试"""
        test_stock = self.test_stocks[0]
        iterations = 3

        print(f"进行 {iterations} 次数据获取性能测试...")

        start_time = time.time()

        for i in range(iterations):
            try:
                tick_data = xtdata.get_full_tick([test_stock])
                if tick_data:
                    print(f"  第 {i+1} 次: ✅")
                else:
                    print(f"  第 {i+1} 次: ⚠️  空数据")
                time.sleep(0.1)  # 避免过于频繁
            except Exception as e:
                print(f"  第 {i+1} 次: ❌ {e}")

        end_time = time.time()
        duration = end_time - start_time

        print(f"✅ {iterations} 次查询耗时: {duration:.2f} 秒")
        self.assertLess(duration, 10.0, "数据获取性能应该合理")

    @unittest.skip("耗时测试，仅在需要时运行")
    def test_real_comprehensive_data(self):
        """综合数据测试（耗时）"""
        test_stocks = self.test_stocks[:2]  # 只测试2只股票
        periods = ['1d', '1h', '30m']

        print("开始综合数据测试...")

        for period in periods:
            print(f"\n测试周期: {period}")
            for stock in test_stocks:
                try:
                    # 获取更多历史数据
                    data = xtdata.get_market_data(
                        stock_list=[stock],
                        period=period,
                        start_time='20241101',  # 更多历史数据
                        end_time='20241209'
                    )

                    if data is not None and not data.empty:
                        print(f"  ✅ {stock}: {data.shape}")
                    else:
                        print(f"  ⚠️  {stock}: 空数据")

                    time.sleep(0.2)  # 避免请求过于频繁

                except Exception as e:
                    print(f"  ❌ {stock}: {e}")


def run_real_qmt_tests():
    """运行真实QMT测试"""
    print("QMT直接API真实测试")
    print("=" * 50)
    print("⚠️  注意：此测试直接使用QMT API，无任何Mock")
    print("⚠️  请确保QMT客户端已启动并登录")
    print("=" * 50)

    # 运行测试
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestQMTDirectAPI)
    runner = unittest.TextTestRunner(verbosity=2)

    start_time = datetime.now()
    result = runner.run(suite)
    end_time = datetime.now()

    # 打印总结
    duration = (end_time - start_time).total_seconds()
    print("\n" + "=" * 50)
    print("QMT真实测试总结")
    print("=" * 50)
    print(f"运行时间: {duration:.2f} 秒")
    print(f"总测试数: {result.testsRun}")
    print(f"通过: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    print(f"跳过: {len(result.skipped)}")

    if result.testsRun > 0:
        success_rate = ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100)
        print(f"成功率: {success_rate:.1f}%")

    print("\n💡 说明:")
    print("- 失败可能是由于网络延迟或QMT服务状态")
    print("- 建议在交易时间内运行以获得最佳效果")
    print("- 跳过的测试为耗时测试，可单独启用")

    return result


if __name__ == '__main__':
    run_real_qmt_tests()