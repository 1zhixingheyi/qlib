#!/usr/bin/env python3
"""
简单的QMT下载器功能验证测试
"""

import sys
import json
from datetime import datetime
from pathlib import Path

# 测试导入
try:
    print("📥 测试导入模块...")
    from qmt_universal_downloader import DownloadConfig, DownloadTask, ProgressManager, QMTUniversalDownloader
    print("✅ 核心模块导入成功")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

def test_basic_functionality():
    """测试基本功能"""
    print("\n🧪 测试基本功能")

    # 测试配置创建
    try:
        config = DownloadConfig()
        assert config.tick_years == 1
        assert config.minute_years == 3
        print("   ✅ 配置类正常")
    except Exception as e:
        print(f"   ❌ 配置类失败: {e}")
        return False

    # 测试任务创建
    try:
        from datetime import datetime
        task = DownloadTask(
            symbols=['000001.SZ'],
            frequency='1d',
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31)
        )
        assert task.symbols == ['000001.SZ']
        assert task.frequency == '1d'
        print("   ✅ 任务类正常")
    except Exception as e:
        print(f"   ❌ 任务类失败: {e}")
        return False

    # 测试进度管理器
    try:
        progress_mgr = ProgressManager()
        assert not progress_mgr.is_completed("test")
        progress_mgr.mark_completed("test", 100)
        assert progress_mgr.is_completed("test")
        print("   ✅ 进度管理器正常")
    except Exception as e:
        print(f"   ❌ 进度管理器失败: {e}")
        return False

    return True

def test_data_structures():
    """测试数据结构"""
    print("\n🧪 测试数据结构")

    try:
        # 测试时间范围映射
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

        # 测试频率列表
        frequencies = list(time_ranges.keys())
        assert len(frequencies) == 7
        assert 'tick' in frequencies
        assert '1d' in frequencies
        print("   ✅ 频率列表正确")

    except Exception as e:
        print(f"   ❌ 数据结构测试失败: {e}")
        return False

    return True

def main():
    """主测试函数"""
    print("🚀 QMT全能数据下载器 - 简单功能验证")
    print("=" * 50)

    all_passed = True

    # 运行测试
    all_passed &= test_basic_functionality()
    all_passed &= test_data_structures()

    # 生成测试结果报告
    print("\n" + "=" * 50)
    print("📊 测试结果总结")
    print("=" * 50)

    if all_passed:
        print("✅ 所有核心功能测试通过！")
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
        print("❌ 部分功能测试失败")
        return 1

if __name__ == "__main__":
    sys.exit(main())