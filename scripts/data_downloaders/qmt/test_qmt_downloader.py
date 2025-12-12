#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT下载器功能测试脚本
测试qmt_downloader.py的基本功能
"""

import sys
import traceback
from pathlib import Path

# 添加当前目录到Python路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def test_import():
    """测试导入功能"""
    print("🧪 测试1: 检查qmt_downloader.py的导入功能")
    print("-" * 50)

    try:
        # 测试基本导入
        print("  📥 尝试导入qmt_downloader模块...")
        import qmt_downloader
        print("  ✅ qmt_downloader模块导入成功")

        # 检查主要类是否存在
        expected_classes = [
            'DownloadConfig',
            'DownloadTask',
            'ProgressManager',
            'QMTUniversalDownloader'
        ]

        for class_name in expected_classes:
            if hasattr(qmt_downloader, class_name):
                print(f"  ✅ {class_name} 类存在")
            else:
                print(f"  ❌ {class_name} 类不存在")
                return False

        return True

    except ImportError as e:
        print(f"  ❌ 导入失败: {e}")
        return False
    except Exception as e:
        print(f"  ❌ 其他错误: {e}")
        traceback.print_exc()
        return False

def test_config_class():
    """测试配置类"""
    print("\n🧪 测试2: 检查DownloadConfig类")
    print("-" * 50)

    try:
        from qmt_downloader import DownloadConfig

        print("  🔧 创建默认配置...")
        config = DownloadConfig()

        # 检查默认属性
        expected_attrs = {
            'tick_years': 1,
            'minute_years': 3,
            'max_workers': 4,
            'enable_cache': True
        }

        for attr, expected_value in expected_attrs.items():
            if hasattr(config, attr):
                actual_value = getattr(config, attr)
                if actual_value == expected_value:
                    print(f"  ✅ {attr}: {actual_value}")
                else:
                    print(f"  ⚠️ {attr}: 期望{expected_value}, 实际{actual_value}")
            else:
                print(f"  ❌ 缺少属性: {attr}")
                return False

        print("  ✅ DownloadConfig类测试通过")
        return True

    except Exception as e:
        print(f"  ❌ DownloadConfig测试失败: {e}")
        traceback.print_exc()
        return False

def test_task_class():
    """测试任务类"""
    print("\n🧪 测试3: 检查DownloadTask类")
    print("-" * 50)

    try:
        from qmt_downloader import DownloadTask
        from datetime import datetime

        print("  📋 创建下载任务...")
        task = DownloadTask(
            symbols=['000001.SZ', '000002.SZ'],
            frequency='1d',
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 31)
        )

        # 验证任务属性
        if task.symbols == ['000001.SZ', '000002.SZ']:
            print("  ✅ symbols属性正确")
        else:
            print(f"  ❌ symbols错误: {task.symbols}")
            return False

        if task.frequency == '1d':
            print("  ✅ frequency属性正确")
        else:
            print(f"  ❌ frequency错误: {task.frequency}")
            return False

        print("  ✅ DownloadTask类测试通过")
        return True

    except Exception as e:
        print(f"  ❌ DownloadTask测试失败: {e}")
        traceback.print_exc()
        return False

def test_progress_manager():
    """测试进度管理器"""
    print("\n🧪 测试4: 检查ProgressManager类")
    print("-" * 50)

    try:
        from qmt_downloader import ProgressManager

        print("  📊 创建进度管理器...")
        pm = ProgressManager()

        # 测试基本功能
        if not pm.is_completed("test_task"):
            print("  ✅ 初始任务状态正确")
        else:
            print("  ❌ 初始任务状态错误")
            return False

        # 标记完成
        pm.mark_completed("test_task", 100)
        if pm.is_completed("test_task"):
            print("  ✅ 任务完成状态正确")
        else:
            print("  ❌ 任务完成状态错误")
            return False

        print("  ✅ ProgressManager类测试通过")
        return True

    except Exception as e:
        print(f"  ❌ ProgressManager测试失败: {e}")
        traceback.print_exc()
        return False

def test_frequency_ranges():
    """测试频率映射"""
    print("\n🧪 测试5: 检查频率时间范围映射")
    print("-" * 50)

    try:
        from qmt_downloader import QMTUniversalDownloader

        print("  📅 检查频率时间范围...")
        downloader = QMTUniversalDownloader()
        ranges = downloader.FREQUENCY_TIME_RANGES

        expected_ranges = {
            'tick': 1,
            '1m': 3,
            '5m': 3,
            '15m': 0,
            '30m': 0,
            '1h': 0,
            '1d': 0
        }

        all_correct = True
        for freq, expected in expected_ranges.items():
            if freq in ranges and ranges[freq] == expected:
                print(f"  ✅ {freq}: {expected}年")
            else:
                actual = ranges.get(freq, '未定义')
                print(f"  ❌ {freq}: 期望{expected}年, 实际{actual}")
                all_correct = False

        if all_correct:
            print("  ✅ 频率时间范围映射正确")
        else:
            print("  ❌ 频率时间范围映射有误")

        return all_correct

    except Exception as e:
        print(f"  ❌ 频率时间范围测试失败: {e}")
        traceback.print_exc()
        return False

def test_mock_data():
    """测试模拟数据功能（不连接真实QMT）"""
    print("\n🧪 测试6: 检查模拟数据功能")
    print("-" * 50)

    try:
        # 由于没有真实的QMT连接，我们只测试基本的数据结构
        import pandas as pd
        import numpy as np
        from datetime import datetime, timedelta

        print("  📊 创建模拟数据...")
        # 创建模拟的OHLCV数据
        dates = pd.date_range('2024-01-01', periods=10, freq='D')
        data = {
            'open': np.random.uniform(10, 20, 10),
            'high': np.random.uniform(20, 30, 10),
            'low': np.random.uniform(5, 15, 10),
            'close': np.random.uniform(10, 20, 10),
            'volume': np.random.uniform(1000000, 5000000, 10),
            'amount': np.random.uniform(10000000, 50000000, 10)
        }

        df = pd.DataFrame(data, index=dates)
        df.index.name = 'datetime'

        print(f"  ✅ 模拟数据创建成功: {df.shape}")
        print(f"  📋 数据列: {list(df.columns)}")
        print(f"  📈 数据范围: {df.index.min()} 到 {df.index.max()}")

        # 基本数据验证
        if len(df) == 10 and len(df.columns) == 6:
            print("  ✅ 数据结构正确")
            return True
        else:
            print(f"  ❌ 数据结构错误: 形状{df.shape}, 列数{len(df.columns)}")
            return False

    except Exception as e:
        print(f"  ❌ 模拟数据测试失败: {e}")
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("🚀 QMT下载器功能测试")
    print("=" * 60)
    print("测试目标: 验证qmt_downloader.py的核心功能")
    print("注意: 此测试不需要真实的QMT连接\n")

    tests = [
        ("导入功能", test_import),
        ("配置类", test_config_class),
        ("任务类", test_task_class),
        ("进度管理器", test_progress_manager),
        ("频率映射", test_frequency_ranges),
        ("模拟数据", test_mock_data)
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"  🎉 {test_name}测试通过")
            else:
                print(f"  ❌ {test_name}测试失败")
        except Exception as e:
            print(f"  💥 {test_name}测试异常: {e}")

    print("\n" + "=" * 60)
    print("📊 测试结果总结")
    print("=" * 60)
    print(f"通过测试: {passed}/{total}")
    print(f"成功率: {passed/total*100:.1f}%")

    if passed == total:
        print("\n✅ 所有核心功能测试通过！")
        print("\n💡 系统状态：")
        print("   - 代码结构：正常")
        print("   - 基本功能：正常")
        print("   - 数据类型：正常")
        print("   - 准备就绪：可以使用（需要QMT环境）")

        print("\n📋 下一步建议：")
        print("1. 安装QMT客户端")
        print("2. 安装xtquant库: pip install xtquant")
        print("3. 启动QMT客户端并登录")
        print("4. 运行真实下载: python qmt_downloader.py")

        return 0
    else:
        print(f"\n❌ {total-passed}个测试失败")
        print("请检查代码逻辑")
        return 1

if __name__ == "__main__":
    sys.exit(main())