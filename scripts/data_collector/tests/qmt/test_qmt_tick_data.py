#!/usr/bin/env python3
"""
QMT Tick数据专项测试
专门测试tick数据获取和处理功能
"""

import pytest
import pandas as pd
import xtquant.xtdata as xtdata
from datetime import datetime, timedelta
import json


class TestQMTTickData:
    """QMT Tick数据测试类"""

    @classmethod
    def setup_class(cls):
        """类初始化"""
        cls.test_symbols = ['000001.SZ', '600036.SH', '300001.SZ']
        # 连接QMT
        xtdata.connect()

    def test_get_full_tick_basic(self):
        """测试基础tick数据获取"""
        print("\n" + "=" * 60)
        print("🔍 测试基础tick数据获取")
        print("=" * 60)

        # 获取tick数据
        tick_data = xtdata.get_full_tick(code_list=self.test_symbols)

        # 验证返回类型
        assert isinstance(tick_data, dict), "tick数据应该是字典类型"
        assert len(tick_data) > 0, "应该有返回数据"

        print(f"✅ 获取到 {len(tick_data)} 只股票的tick数据")

        # 验证每只股票的数据
        for symbol in self.test_symbols:
            assert symbol in tick_data, f"应该包含股票 {symbol} 的数据"

            symbol_data = tick_data[symbol]
            assert isinstance(symbol_data, dict), f"{symbol} 的数据应该是字典类型"
            assert len(symbol_data) > 0, f"{symbol} 应该有数据字段"

            print(f"📊 股票 {symbol}: {len(symbol_data)} 个数据字段")
            print(f"   数据字段: {list(symbol_data.keys())}")

        # 验证必要的数据字段
        sample_data = tick_data[self.test_symbols[0]]
        required_fields = ['time', 'lastPrice', 'open', 'high', 'low', 'volume', 'amount']

        for field in required_fields:
            assert field in sample_data, f"tick数据应该包含 {field} 字段"

        print(f"✅ 所有必要字段都存在: {required_fields}")

    def test_tick_data_quality(self):
        """测试tick数据质量"""
        print("\n" + "=" * 60)
        print("🔍 测试tick数据质量")
        print("=" * 60)

        tick_data = xtdata.get_full_tick(code_list=self.test_symbols)

        for symbol, data in tick_data.items():
            print(f"\n📈 验证股票 {symbol} 的数据质量:")

            # 检查价格数据的合理性
            price_fields = ['lastPrice', 'open', 'high', 'low']
            for field in price_fields:
                if field in data:
                    price = data[field]
                    assert isinstance(price, (int, float)), f"{field} 应该是数值类型"
                    assert price > 0, f"{field} 应该大于0，当前值: {price}"
                    print(f"   ✅ {field}: {price} (合理)")

            # 检查成交量数据
            if 'volume' in data:
                volume = data['volume']
                assert isinstance(volume, (int, float)), f"volume 应该是数值类型"
                assert volume >= 0, f"volume 应该非负，当前值: {volume}"
                print(f"   ✅ volume: {volume} (合理)")

            # 检查成交金额数据
            if 'amount' in data:
                amount = data['amount']
                assert isinstance(amount, (int, float)), f"amount 应该是数值类型"
                assert amount >= 0, f"amount 应该非负，当前值: {amount}"
                print(f"   ✅ amount: {amount:,} (合理)")

            # 检查买卖盘数据
            if 'askPrice' in data:
                ask_prices = data['askPrice']
                ask_vols = data['askVol']
                assert isinstance(ask_prices, list), "askPrice 应该是列表"
                assert isinstance(ask_vols, list), "askVol 应该是列表"
                assert len(ask_prices) == len(ask_vols), "askPrice和askVol长度应该相同"

                # 验证价格排序
                for i in range(len(ask_prices) - 1):
                    assert ask_prices[i] <= ask_prices[i + 1], f"askPrice应该升序排列"
                print(f"   ✅ 卖盘数据: {len(ask_prices)}档，价格排序正确")

            if 'bidPrice' in data:
                bid_prices = data['bidPrice']
                bid_vols = data['bidVol']
                assert isinstance(bid_prices, list), "bidPrice 应该是列表"
                assert isinstance(bid_vols, list), "bidVol 应该是列表"
                assert len(bid_prices) == len(bid_vols), "bidPrice和bidVol长度应该相同"

                # 验证价格排序
                for i in range(len(bid_prices) - 1):
                    assert bid_prices[i] >= bid_prices[i + 1], f"bidPrice应该降序排列"
                print(f"   ✅ 买盘数据: {len(bid_prices)}档，价格排序正确")

    def test_tick_data_structure(self):
        """测试tick数据结构"""
        print("\n" + "=" * 60)
        print("🔍 测试tick数据结构")
        print("=" * 60)

        tick_data = xtdata.get_full_tick(code_list=self.test_symbols[:1])  # 只测试一只股票
        symbol = self.test_symbols[0]
        data = tick_data[symbol]

        print(f"📋 股票 {symbol} 的完整数据结构:")

        # 显示所有数据字段
        for key, value in data.items():
            if isinstance(value, list):
                print(f"   {key}: {value} (列表，长度: {len(value)})")
            else:
                print(f"   {key}: {value}")

        # 转换为DataFrame格式测试
        try:
            # 创建DataFrame
            df = pd.DataFrame([data])
            print(f"\n✅ 成功转换为DataFrame，形状: {df.shape}")

            # 保存为CSV
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"tick_data_{symbol}_{timestamp}.csv"
            df.to_csv(filename, index=False, encoding='utf-8')
            print(f"✅ 数据已保存到: {filename}")

        except Exception as e:
            print(f"❌ DataFrame转换失败: {e}")
            pytest.fail(f"tick数据应该能转换为DataFrame: {e}")

    def test_multi_symbol_tick_data(self):
        """测试多股票tick数据获取"""
        print("\n" + "=" * 60)
        print("🔍 测试多股票tick数据获取")
        print("=" * 60)

        # 获取多股票tick数据
        tick_data = xtdata.get_full_tick(code_list=self.test_symbols)

        # 验证数据完整性
        assert len(tick_data) == len(self.test_symbols), "返回的股票数量应该等于请求的股票数量"

        print(f"✅ 成功获取 {len(tick_data)} 只股票的tick数据")

        # 转换为多行DataFrame
        all_data = []
        for symbol, data in tick_data.items():
            data_copy = data.copy()
            data_copy['symbol'] = symbol
            all_data.append(data_copy)

        df = pd.DataFrame(all_data)
        print(f"✅ 转换为DataFrame，形状: {df.shape}")
        print(f"   包含股票: {df['symbol'].tolist()}")

        # 保存多股票数据
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"multi_symbol_tick_data_{timestamp}.csv"
        df.to_csv(filename, index=False, encoding='utf-8')
        print(f"✅ 多股票数据已保存到: {filename}")

    def test_real_time_tick_updates(self):
        """测试实时tick数据更新"""
        print("\n" + "=" * 60)
        print("🔍 测试实时tick数据更新")
        print("=" * 60)

        symbol = self.test_symbols[0]

        # 获取第一次tick数据
        tick_data1 = xtdata.get_full_tick(code_list=[symbol])
        time1 = tick_data1[symbol]['time']
        print(f"第一次获取时间: {tick_data1[symbol]['timetag']}")

        # 等待一小段时间
        import time
        time.sleep(1)

        # 获取第二次tick数据
        tick_data2 = xtdata.get_full_tick(code_list=[symbol])
        time2 = tick_data2[symbol]['time']
        print(f"第二次获取时间: {tick_data2[symbol]['timetag']}")

        # 验证时间戳
        assert time2 >= time1, "第二次获取的时间戳应该大于等于第一次"

        # 比较数据变化
        data1 = tick_data1[symbol]
        data2 = tick_data2[symbol]

        changed_fields = []
        for key in data1.keys():
            if key not in ['timetag']:  # 忽略时间标签字段
                if data1[key] != data2[key]:
                    changed_fields.append(key)

        print(f"✅ 数据验证通过")
        if changed_fields:
            print(f"📊 发生变化的字段: {changed_fields}")
            for field in changed_fields[:5]:  # 只显示前5个变化的字段
                print(f"   {field}: {data1[field]} → {data2[field]}")
        else:
            print("📊 数据无变化（正常，非交易时间）")

    def test_tick_data_export_formats(self):
        """测试tick数据多种导出格式"""
        print("\n" + "=" * 60)
        print("🔍 测试tick数据多种导出格式")
        print("=" * 60)

        tick_data = xtdata.get_full_tick(code_list=self.test_symbols[:1])
        symbol = self.test_symbols[0]
        data = tick_data[symbol]

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # 1. CSV格式
        df = pd.DataFrame([data])
        csv_file = f"tick_{symbol}_{timestamp}.csv"
        df.to_csv(csv_file, index=False, encoding='utf-8')
        print(f"✅ CSV格式保存: {csv_file}")

        # 2. JSON格式
        json_file = f"tick_{symbol}_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        print(f"✅ JSON格式保存: {json_file}")

        # 3. Excel格式（如果支持）
        try:
            excel_file = f"tick_{symbol}_{timestamp}.xlsx"
            df.to_excel(excel_file, index=False)
            print(f"✅ Excel格式保存: {excel_file}")
        except ImportError:
            print("⚠️ Excel格式保存跳过（需要openpyxl库）")
        except Exception as e:
            print(f"⚠️ Excel格式保存失败: {e}")

        print(f"✅ 数据导出测试完成，支持多种格式")


if __name__ == "__main__":
    # 直接运行测试
    test_instance = TestQMTTickData()
    test_instance.setup_class()

    print("开始运行QMT Tick数据专项测试...")

    try:
        test_instance.test_get_full_tick_basic()
        test_instance.test_tick_data_quality()
        test_instance.test_tick_data_structure()
        test_instance.test_multi_symbol_tick_data()
        test_instance.test_real_time_tick_updates()
        test_instance.test_tick_data_export_formats()

        print("\n" + "=" * 60)
        print("🎉 所有Tick数据测试通过！")
        print("✅ QMT Tick数据功能完全正常")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        raise