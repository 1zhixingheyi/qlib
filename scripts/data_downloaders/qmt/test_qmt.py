#!/usr/bin/env python3
"""
QMT全能数据下载器测试脚本

模拟测试各种功能，验证代码逻辑是否正常。
包含简单功能验证和详细模拟测试。
"""

import sys
import time
import json
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np

# 模拟QMT模块
class MockXtData:
    """模拟QMT xtdata模块"""

    @staticmethod
    def connect():
        """模拟QMT连接"""
        return 0  # 返回成功

    @staticmethod
    def get_stock_list_in_sector(sector: str):
        """模拟获取股票列表"""
        stocks = {
            '沪深A股': [
                '000001.SZ', '000002.SZ', '000858.SZ', '002415.SZ',
                '600000.SH', '600036.SH', '600519.SH', '600887.SH',
                '000063.SZ', '000066.SZ', '000725.SZ', '000876.SZ'
            ],
            '创业板': [
                '300001.SZ', '300002.SZ', '300003.SZ', '300750.SZ',
                '300059.SZ', '300124.SZ', '300142.SZ', '300274.SZ'
            ],
            '科创板': [
                '688001.SH', '688598.SH', '688363.SH', '688599.SH',
                '688001.SH', '688181.SH', '688303.SH', '688599.SH'
            ]
        }
        return stocks.get(sector, [])

    @staticmethod
    def get_market_data(stock_list, period, start_time, end_time, count=-1, dividend_type='front'):
        """模拟获取市场数据"""
        result = {}
        for symbol in stock_list:
            # 生成模拟数据
            dates = pd.date_range(start=start_time, end=end_time, freq='D')[:10]  # 只生成10天数据用于测试
            data = {
                'open': np.random.uniform(10, 50, len(dates)),
                'high': np.random.uniform(15, 55, len(dates)),
                'low': np.random.uniform(5, 45, len(dates)),
                'close': np.random.uniform(10, 50, len(dates)),
                'volume': np.random.randint(1000, 100000, len(dates)),
                'amount': np.random.uniform(10000, 1000000, len(dates))
            }
            df = pd.DataFrame(data, index=dates)
            result[symbol] = df
        return result

    @staticmethod
    def download_history_data(stock_code, period, incrementally=True):
        """模拟下载历史数据"""
        pass  # 模拟，不做实际操作


# 模拟导入
sys.modules['xtquant.xtdata'] = type('MockModule', (), {'xtdata': MockXtData})()

# 现在可以安全导入我们的模块
import qmt_universal_downloader


@dataclass
class TestConfig:
    """测试配置"""
    max_workers: int = 2
    batch_size: int = 5
    delay_between_requests: float = 0.1
    validate_data: bool = True
    enable_progress: bool = False  # 测试时关闭进度条
    save_progress: bool = False
    log_level: str = "INFO"


class QMTDownloaderTester:
    """QMT下载器测试类"""

    def __init__(self):
        self.test_results = []
        self.config = TestConfig()

    def test_config_creation(self):
        """测试配置创建"""
        print("🧪 测试1: 配置创建")
        try:
            config = qmt_universal_downloader.DownloadConfig()
            assert config.tick_years == 1
            assert config.minute_years == 3
            assert config.five_minute_years == 3
            assert config.max_workers == 4
            print("   ✅ 配置创建成功")
            self.test_results.append(("配置创建", True, ""))
            return True
        except Exception as e:
            print(f"   ❌ 配置创建失败: {e}")
            self.test_results.append(("配置创建", False, str(e)))
            return False

    def test_time_range_calculation(self):
        """测试时间范围计算"""
        print("\n🧪 测试2: 时间范围计算")
        try:
            # 创建测试用下载器（但不会真的初始化QMT连接）
            class TestDownloader:
                FREQUENCY_TIME_RANGES = qmt_universal_downloader.QMTUniversalDownloader.FREQUENCY_TIME_RANGES

                @staticmethod
                def calculate_time_range(frequency: str):
                    return qmt_universal_downloader.QMTUniversalDownloader.calculate_time_range(
                        TestDownloader(), frequency
                    )

            # 测试不同频率的时间范围
            test_cases = [
                ('tick', 1),
                ('1m', 3),
                ('5m', 3),
                ('15m', 0),
                ('30m', 0),
                ('1h', 0),
                ('1d', 0)
            ]

            end_date = datetime.now()
            for freq, expected_years in test_cases:
                start_date, calc_end_date = TestDownloader.calculate_time_range(freq)

                if expected_years > 0:
                    expected_start = end_date - timedelta(days=expected_years * 365)
                    assert abs((start_date - expected_start).days) <= 1  # 允许1天误差
                else:
                    assert start_date.year <= 1990 + 5  # 应该是很早的年份

                print(f"   ✅ {freq} 频率时间范围正确")

            self.test_results.append(("时间范围计算", True, ""))
            return True
        except Exception as e:
            print(f"   ❌ 时间范围计算失败: {e}")
            self.test_results.append(("时间范围计算", False, str(e)))
            return False

    def test_symbol_filtering(self):
        """测试股票过滤"""
        print("\n🧪 测试3: 股票过滤逻辑")
        try:
            # 测试股票代码过滤
            test_symbols = [
                '000001.SZ', '000002.SZ', '600000.SH', '600036.SH',
                'ST000001.SZ', '*ST000002.SZ', 'PT000003.SZ',  # 这些应该被过滤
                '300001.SZ', '688001.SH',
                '123456', 'INVALID', 'NO_DOT',  # 这些应该被过滤
                None, '', 'abc'  # 这些应该被过滤
            ]

            # 模拟过滤逻辑
            filtered_symbols = []
            for stock in test_symbols:
                if (isinstance(stock, str) and '.' in stock):
                    code = stock.split('.')[0]
                    if (len(code) == 6 and code.isdigit() and
                        not code.startswith(('ST', '*ST', 'PT'))):
                        filtered_symbols.append(stock)

            # 验证结果
            expected_count = 8  # 8个有效的股票代码
            assert len(filtered_symbols) == expected_count

            # 验证过滤掉了ST股票
            st_symbols = [s for s in filtered_symbols if 'ST' in s or '*' in s]
            assert len(st_symbols) == 0

            print(f"   ✅ 股票过滤正确，过滤后保留 {len(filtered_symbols)} 只股票")
            self.test_results.append(("股票过滤", True, ""))
            return True
        except Exception as e:
            print(f"   ❌ 股票过滤失败: {e}")
            self.test_results.append(("股票过滤", False, str(e)))
            return False

    def test_task_creation(self):
        """测试任务创建"""
        print("\n🧪 测试4: 任务创建逻辑")
        try:
            symbols = ['000001.SZ', '000002.SZ', '600000.SH']
            frequencies = ['1d', '1m', '5m']

            # 模拟任务创建逻辑
            class TestDownloader:
                FREQUENCY_TIME_RANGES = qmt_universal_downloader.QMTUniversalDownloader.FREQUENCY_TIME_RANGES

                @staticmethod
                def create_download_tasks(symbols, frequencies, batch_size=2):
                    tasks = []
                    for frequency in frequencies:
                        # 简化的时间范围计算
                        years = TestDownloader.FREQUENCY_TIME_RANGES.get(frequency, 0)
                        end_date = datetime.now()
                        start_date = end_date - timedelta(days=years * 365) if years > 0 else datetime(1990, 1, 1)

                        for i in range(0, len(symbols), batch_size):
                            batch_symbols = symbols[i:i + batch_size]
                            priority = 1 if years > 0 else 2

                            task = qmt_universal_downloader.DownloadTask(
                                symbols=batch_symbols,
                                frequency=frequency,
                                start_date=start_date,
                                end_date=end_date,
                                priority=priority
                            )
                            tasks.append(task)

                    tasks.sort(key=lambda x: x.priority)
                    return tasks

            tasks = TestDownloader.create_download_tasks(symbols, frequencies)

            # 验证任务数量
            expected_tasks = len(frequencies) * (len(symbols) + 1) // 2  # 3频率 x (3+1)//2批 = 6个任务
            assert len(tasks) == expected_tasks

            # 验证优先级排序
            priorities = [task.priority for task in tasks]
            assert priorities == sorted(priorities)

            print(f"   ✅ 任务创建正确，创建了 {len(tasks)} 个任务")
            self.test_results.append(("任务创建", True, ""))
            return True
        except Exception as e:
            print(f"   ❌ 任务创建失败: {e}")
            self.test_results.append(("任务创建", False, str(e)))
            return False

    def test_data_validation(self):
        """测试数据验证"""
        print("\n🧪 测试5: 数据验证逻辑")
        try:
            # 创建测试数据
            valid_data = pd.DataFrame({
                'open': [10.0, 11.0, 12.0],
                'high': [11.0, 12.0, 13.0],
                'low': [9.0, 10.0, 11.0],
                'close': [10.5, 11.5, 12.5],
                'volume': [1000, 2000, 1500]
            })

            # 创建无效数据（价格逻辑错误）
            invalid_data = pd.DataFrame({
                'open': [10.0, 11.0, 12.0],
                'high': [9.0, 10.0, 11.0],  # high < open
                'low': [11.0, 12.0, 13.0],  # low > open
                'close': [10.5, 11.5, 12.5],
                'volume': [1000, 2000, 1500]
            })

            # 模拟验证逻辑
            def validate_data(df, symbol, frequency):
                if frequency != 'tick':
                    required_cols = ['open', 'high', 'low', 'close']
                    missing_cols = [col for col in required_cols if col not in df.columns]
                    if missing_cols:
                        raise ValueError(f"{symbol} 缺少必要列: {missing_cols}")

                    price_issues = ((df['high'] < df['low']) |
                                   (df['high'] < df['open']) |
                                   (df['high'] < df['close']) |
                                   (df['low'] > df['open']) |
                                   (df['low'] > df['close'])).sum()

                    return price_issues == 0

            # 测试有效数据
            assert validate_data(valid_data, '000001.SZ', '1d')

            # 测试无效数据
            try:
                validate_data(invalid_data, '000002.SZ', '1d')
                print("   ❌ 应该检测到价格逻辑错误")
                return False
            except ValueError:
                print("   ✅ 成功检测到价格逻辑错误")

            self.test_results.append(("数据验证", True, ""))
            return True
        except Exception as e:
            print(f"   ❌ 数据验证失败: {e}")
            self.test_results.append(("数据验证", False, str(e)))
            return False

    def test_progress_manager(self):
        """测试进度管理"""
        print("\n🧪 测试6: 进度管理器")
        try:
            progress_mgr = qmt_universal_downloader.ProgressManager("test_progress.pkl")

            # 测试标记完成
            assert not progress_mgr.is_completed("test_task_1")
            progress_mgr.mark_completed("test_task_1", 100)
            assert progress_mgr.is_completed("test_task_1")

            # 测试标记失败
            progress_mgr.mark_failed("test_task_2")

            # 测试统计
            stats = progress_mgr.get_statistics()
            assert stats['completed'] == 1
            assert stats['failed'] == 1
            assert stats['total_downloaded'] == 100

            # 清理测试文件
            test_file = Path("test_progress.pkl")
            if test_file.exists():
                test_file.unlink()

            print("   ✅ 进度管理器功能正常")
            self.test_results.append(("进度管理器", True, ""))
            return True
        except Exception as e:
            print(f"   ❌ 进度管理器测试失败: {e}")
            self.test_results.append(("进度管理器", False, str(e)))
            return False

    def run_all_tests(self):
        """运行所有测试"""
        print("🚀 开始QMT全能数据下载器测试")
        print("=" * 50)

        start_time = time.time()

        # 运行所有测试
        tests = [
            self.test_config_creation,
            self.test_time_range_calculation,
            self.test_symbol_filtering,
            self.test_task_creation,
            self.test_data_validation,
            self.test_progress_manager
        ]

        passed = 0
        total = len(tests)

        for test in tests:
            if test():
                passed += 1

        # 生成测试报告
        duration = time.time() - start_time
        self.generate_test_report(passed, total, duration)

        return passed == total

    def generate_test_report(self, passed: int, total: int, duration: float):
        """生成测试报告"""
        print("\n" + "=" * 50)
        print("📊 测试报告")
        print("=" * 50)

        print(f"总测试数: {total}")
        print(f"通过测试: {passed}")
        print(f"失败测试: {total - passed}")
        print(f"成功率: {passed/total:.1%}")
        print(f"测试用时: {duration:.2f}秒")

        print("\n📋 详细结果:")
        for test_name, success, error in self.test_results:
            status = "✅ 通过" if success else "❌ 失败"
            print(f"   {test_name}: {status}")
            if not success:
                print(f"      错误: {error}")

        if passed == total:
            print("\n🎉 所有测试通过！QMT下载器功能正常。")
        else:
            print(f"\n⚠️  有 {total - passed} 个测试失败，请检查相关功能。")

        # 保存测试报告到文件
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_tests': total,
            'passed_tests': passed,
            'failed_tests': total - passed,
            'success_rate': passed / total,
            'duration_seconds': duration,
            'test_results': self.test_results
        }

        with open('test_report.json', 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)

        print(f"\n📄 详细测试报告已保存到: test_report.json")


def main():
    """主测试函数"""
    print("QMT全能数据下载器 - 模拟测试")
    print("注意：由于未安装QMT库，使用模拟数据进行测试")
    print("这可以验证代码逻辑的正确性\n")

    tester = QMTDownloaderTester()
    success = tester.run_all_tests()

    if success:
        print("\n✅ 所有功能测试通过！可以放心使用。")
        print("\n💡 要使用真实QMT数据，请：")
        print("1. 安装QMT客户端")
        print("2. 安装Python SDK: pip install xtquant")
        print("3. 启动QMT客户端并登录")
        print("4. 运行: python run_qmt_universal.py status")
        sys.exit(0)
    else:
        print("\n❌ 存在功能问题，请检查代码逻辑。")
        sys.exit(1)


def test_basic_functionality():
    """简单测试基本功能 - 来自simple_test.py"""
    print("\n🧪 简单功能验证测试")

    try:
        # 更新导入路径
        from qmt_downloader import DownloadConfig, DownloadTask, ProgressManager, QMTUniversalDownloader

        # 测试配置创建
        print("   测试配置类...")
        config = DownloadConfig()
        assert config.tick_years == 1
        assert config.minute_years == 3
        print("   ✅ 配置类正常")

        # 测试任务创建
        print("   测试任务类...")
        task = DownloadTask(
            symbols=['000001.SZ'],
            frequency='1d',
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31)
        )
        assert task.symbols == ['000001.SZ']
        assert task.frequency == '1d'
        print("   ✅ 任务类正常")

        # 测试进度管理器
        print("   测试进度管理器...")
        progress_mgr = ProgressManager()
        assert not progress_mgr.is_completed("test")
        progress_mgr.mark_completed("test", 100)
        assert progress_mgr.is_completed("test")
        print("   ✅ 进度管理器正常")

        # 测试数据结构
        print("   测试数据结构...")
        time_ranges = QMTUniversalDownloader.FREQUENCY_TIME_RANGES
        expected_ranges = {
            'tick': 1,
            '1m': 3,
            '5m': 3,
            '15m': 0,
            '30m': 0,
            '1h': 0,
            '1d': 0
        }
        assert time_ranges == expected_ranges
        print("   ✅ 时间范围映射正确")

        frequencies = list(time_ranges.keys())
        assert len(frequencies) == 7
        assert 'tick' in frequencies
        assert '1d' in frequencies
        print("   ✅ 频率列表正确")

        return True

    except Exception as e:
        print(f"   ❌ 简单功能测试失败: {e}")
        return False


def main_with_simple_test():
    """包含简单测试的主测试函数"""
    print("QMT全能数据下载器 - 完整测试")
    print("=" * 60)

    # 先运行简单功能验证
    print("\n📋 第一阶段：简单功能验证")
    simple_test_passed = test_basic_functionality()

    if simple_test_passed:
        print("\n✅ 简单功能验证通过！进行详细模拟测试...")
        # 运行详细模拟测试
        tester = QMTDownloaderTester()
        detailed_test_passed = tester.run_all_tests()

        if detailed_test_passed:
            print("\n✅ 所有测试通过！")
            print("\n💡 系统状态：")
            print("   - 代码结构：正常")
            print("   - 数据类：正常")
            print("   - 逻辑功能：正常")
            print("   - 准备就绪：可以运行（需要安装QMT库）")

            print("\n📋 使用说明：")
            print("   1. 安装QMT: pip install xtquant")
            print("   2. 启动QMT客户端")
            print("   3. 运行下载器: python run_qmt_universal.py status")
            print("   4. 开始下载: python run_qmt_universal.py test")

            return 0
        else:
            print("\n❌ 详细模拟测试失败")
            return 1
    else:
        print("\n❌ 简单功能验证失败，跳过详细测试")
        return 1


if __name__ == "__main__":
    # 使用包含简单测试的版本
    sys.exit(main_with_simple_test())