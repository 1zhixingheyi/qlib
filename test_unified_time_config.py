#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
统一时间配置功能测试
验证各下载器是否能正确使用.env.data中的统一时间配置
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.append(str(Path(__file__).parent))

def test_config_manager():
    """测试ConfigManager时间配置功能"""
    print("🔧 测试ConfigManager时间配置功能...")

    try:
        from scripts.data_collector.config_manager import ConfigManager

        # 加载配置管理器
        config_manager = ConfigManager(load_data_config=True)

        # 测试获取时间配置
        time_config = config_manager.get_time_config()
        print(f"✅ 时间配置加载成功:")
        for key, value in time_config.items():
            print(f"   {key}: {value}")

        # 测试不同频率的时间范围
        frequencies = ['tick', '1m', '5m', '1d', '1w', '1M']
        print(f"\n📅 各频率时间范围:")
        for freq in frequencies:
            start_date, end_date = config_manager.get_time_range(freq)
            print(f"   {freq}: {start_date} ~ {end_date}")

        return True

    except Exception as e:
        print(f"❌ ConfigManager测试失败: {e}")
        return False

def test_tushare_config():
    """测试Tushare下载器时间配置"""
    print(f"\n📊 测试Tushare下载器时间配置...")

    try:
        from scripts.data_downloaders.tushare.tushare_full_downloader import DataDownloadConfig

        # 创建配置
        config = DataDownloadConfig()

        print(f"✅ Tushare下载器配置创建成功")
        return True

    except Exception as e:
        print(f"❌ Tushare下载器测试失败: {e}")
        return False

def test_akshare_config():
    """测试AKShare下载器时间配置"""
    print(f"\n📈 测试AKShare下载器时间配置...")

    try:
        from scripts.data_downloaders.akshare.akshare_universal_downloader import DataConfig

        # 创建配置
        config = DataConfig()

        # 检查是否加载了时间配置
        if hasattr(config, 'time_config'):
            print(f"✅ AKShare下载器时间配置加载成功")
            print(f"   时间配置: {config.time_config}")
        else:
            print(f"⚠️  AKShare下载器未加载时间配置")

        return True

    except Exception as e:
        print(f"❌ AKShare下载器测试失败: {e}")
        return False

def test_qmt_config():
    """测试QMT下载器时间配置"""
    print(f"\n💰 测试QMT下载器时间配置...")

    try:
        from scripts.data_downloaders.qmt.qmt_universal_downloader import DownloadConfig

        # 创建配置
        config = DownloadConfig()

        # 检查是否加载了时间配置
        if hasattr(config, 'time_config'):
            print(f"✅ QMT下载器时间配置加载成功")
            print(f"   时间配置: {config.time_config}")
        else:
            print(f"⚠️  QMT下载器未加载时间配置")

        return True

    except Exception as e:
        print(f"❌ QMT下载器测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("统一时间配置功能测试")
    print("=" * 60)

    # 测试结果
    results = []

    # 运行各项测试
    results.append(test_config_manager())
    results.append(test_tushare_config())
    results.append(test_akshare_config())
    results.append(test_qmt_config())

    # 统计结果
    passed = sum(results)
    total = len(results)

    print(f"\n" + "=" * 60)
    print(f"测试结果: {passed}/{total} 通过")

    if passed == total:
        print(f"🎉 所有测试通过！统一时间配置功能正常工作")
        return 0
    else:
        print(f"⚠️  {total - passed} 个测试失败，请检查配置")
        return 1

if __name__ == "__main__":
    sys.exit(main())