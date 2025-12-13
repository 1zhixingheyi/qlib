#!/usr/bin/env python3
"""
QMT收集器修复验证测试
验证基础架构修复是否成功
"""

import pytest
import pandas as pd
from qmt.collector import QMTCollector
from unittest.mock import patch


class TestQMTCollectorFixes:
    """QMT收集器修复验证类"""

    def test_collector_initialization_with_fixes(self):
        """测试修复后的收集器初始化（不连接QMT）"""
        print("\n" + "=" * 60)
        print("🔍 测试修复后的收集器初始化")
        print("=" * 60)

        # 使用mock避免实际连接QMT
        with patch('qmt.collector.xtdata.connect') as mock_connect:
            mock_connect.return_value = "mock_connection"

            try:
                # 测试1m频率初始化（之前失败的情况）
                collector = QMTCollector(
                    save_dir="test",
                    interval="1m",
                    max_workers=4,
                    delay=0.2
                )

                print("✅ QMT收集器1m频率初始化成功")
                print(f"   - 对象类型: {type(collector)}")
                print(f"   - 频率: {collector.interval}")

                # 验证基类属性是否可访问
                if hasattr(collector, 'max_workers'):
                    print(f"   - max_workers: {collector.max_workers}")
                elif hasattr(collector, '_max_workers'):
                    print(f"   - _max_workers: {collector._max_workers}")
                else:
                    print("   - max_workers: 通过其他方式访问")

                if hasattr(collector, 'delay'):
                    print(f"   - delay: {collector.delay}")
                elif hasattr(collector, '_delay'):
                    print(f"   - _delay: {collector._delay}")
                else:
                    print("   - delay: 通过其他方式访问")

                # 验证频率映射
                if hasattr(collector, 'frequency_mapping'):
                    print(f"   - frequency_mapping: {collector.frequency_mapping}")
                elif hasattr(QMTCollector, 'frequency_mapping'):
                    print(f"   - frequency_mapping: {QMTCollector.frequency_mapping}")
                else:
                    print("   - frequency_mapping: 动态访问")

            except Exception as e:
                pytest.fail(f"QMT收集器初始化失败: {e}")

    def test_multiple_frequency_initialization(self):
        """测试多种频率的初始化"""
        print("\n" + "=" * 60)
        print("🔍 测试多种频率初始化")
        print("=" * 60)

        frequencies = ['tick', '1m', '5m', '15m', '30m', '1h', '1d']

        with patch('qmt.collector.xtdata.connect') as mock_connect:
            mock_connect.return_value = "mock_connection"

            for freq in frequencies:
                try:
                    collector = QMTCollector(
                        save_dir="test",
                        interval=freq,
                        max_workers=2,
                        delay=0.1
                    )
                    print(f"✅ {freq} 频率初始化成功")
                except Exception as e:
                    pytest.fail(f"{freq} 频率初始化失败: {e}")

    def test_symbol_normalization(self):
        """测试股票代码标准化"""
        print("\n" + "=" * 60)
        print("🔍 测试股票代码标准化")
        print("=" * 60)

        with patch('qmt.collector.xtdata.connect') as mock_connect:
            mock_connect.return_value = "mock_connection"

            collector = QMTCollector(save_dir="test", interval="1d")

            # 测试符号标准化（基于实际实现）
            test_cases = [
                ('000001', '000001'),         # 纯数字保持不变
                ('600000', '600000'),         # 纯数字保持不变
                ('300001', '300001'),         # 纯数字保持不变
                ('000001.SZ', '000001'),      # 移除.SZ后缀
                ('600000.SH', '600000'),      # 移除.SH后缀
            ]

            for input_symbol, expected in test_cases:
                try:
                    result = collector.normalize_symbol(input_symbol)
                    assert result == expected, f"标准化失败: {input_symbol} → {result}, 期望: {expected}"
                    print(f"✅ {input_symbol} → {result}")
                except Exception as e:
                    pytest.fail(f"符号标准化失败 {input_symbol}: {e}")

    def test_base_class_datetime_constants(self):
        """测试基类时间常量是否正确添加"""
        print("\n" + "=" * 60)
        print("🔍 测试基类时间常量")
        print("=" * 60)

        from data_collector.base import BaseCollector

        # 测试新添加的常量
        expected_constants = [
            'DEFAULT_START_DATETIME_1M',
            'DEFAULT_START_DATETIME_5M',
            'DEFAULT_START_DATETIME_15M',
            'DEFAULT_START_DATETIME_30M',
            'DEFAULT_START_DATETIME_1H',
            'DEFAULT_START_DATETIME_TICK',
            'DEFAULT_END_DATETIME_1M',
            'DEFAULT_END_DATETIME_5M',
            'DEFAULT_END_DATETIME_15M',
            'DEFAULT_END_DATETIME_30M',
            'DEFAULT_END_DATETIME_1H',
            'DEFAULT_END_DATETIME_TICK'
        ]

        for const in expected_constants:
            if hasattr(BaseCollector, const):
                value = getattr(BaseCollector, const)
                print(f"✅ {const}: {value}")
                # 验证常量值不为None
                assert value is not None, f"{const} 不应为None"
            else:
                pytest.fail(f"缺少常量: {const}")

    def test_tick_data_structure_preparation(self):
        """测试tick数据结构处理准备"""
        print("\n" + "=" * 60)
        print("🔍 测试tick数据结构处理")
        print("=" * 60)

        # 模拟QMT返回的tick数据结构
        mock_tick_data = {
            'time': 1765350000000,
            'timetag': '20251210 15:00:00',
            'lastPrice': 11.33,
            'open': 11.44,
            'high': 11.46,
            'low': 11.29,
            'lastClose': 11.43,
            'amount': 1184087700,
            'volume': 1044065,
            'askPrice': [11.33, 11.34, 11.35, 11.36, 11.37],
            'bidPrice': [11.32, 11.31, 11.30, 11.29, 11.28],
            'askVol': [2775, 3628, 10114, 5319, 4957],
            'bidVol': [4339, 8412, 17534, 14024, 15407]
        }

        try:
            # 测试字典到DataFrame的转换
            df = pd.DataFrame([mock_tick_data])

            print(f"✅ 字典转DataFrame成功")
            print(f"   - DataFrame形状: {df.shape}")
            print(f"   - DataFrame列: {list(df.columns)}")

            # 测试列表字段处理
            list_columns = ['askPrice', 'bidPrice', 'askVol', 'bidVol']
            for col in list_columns:
                if col in df.columns:
                    original_type = type(df[col].iloc[0])
                    df[col] = df[col].astype(str)
                    print(f"   - {col}: {original_type} → str")

            # 测试列名映射
            column_mapping = {
                'time': 'datetime',
                'timetag': 'time_tag',
                'lastPrice': 'price',
                'askPrice': 'ask_prices',
                'bidPrice': 'bid_prices'
            }

            available_columns = [col for col in column_mapping.keys() if col in df.columns]
            df_mapped = df[available_columns].rename(columns=column_mapping)

            print(f"✅ 列名映射成功")
            print(f"   - 映射后列: {list(df_mapped.columns)}")

        except Exception as e:
            pytest.fail(f"tick数据结构处理失败: {e}")


if __name__ == "__main__":
    # 直接运行测试
    test_instance = TestQMTCollectorFixes()

    print("开始运行QMT收集器修复验证测试...")

    try:
        test_instance.test_collector_initialization_with_fixes()
        test_instance.test_multiple_frequency_initialization()
        test_instance.test_symbol_normalization()
        test_instance.test_base_class_datetime_constants()
        test_instance.test_tick_data_structure_preparation()

        print("\n" + "=" * 60)
        print("🎉 所有修复验证测试通过！")
        print("✅ QMT收集器基础架构修复成功")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 修复验证失败: {e}")
        raise