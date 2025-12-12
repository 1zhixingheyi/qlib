#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare全能数据下载系统 - 快速启动脚本
==================================

这是一个简化的启动脚本，提供最常用的下载功能。
适合快速开始使用，无需了解复杂配置。

快速使用：
1. 下载少量股票数据（测试）
   python akshare_quick_start.py --test

2. 下载指定股票
   python akshare_quick_start.py --symbols 000001 000002 600000

3. 下载所有股票数据（耗时较长）
   python akshare_quick_start.py --all

作者: Claude Code AI Assistant
版本: v1.0
更新时间: 2025-12-11
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

# 添加路径
sys.path.append(str(Path(__file__).parent))

try:
    from akshare_master_downloader import AKShareMasterDownloader, MasterDownloaderConfig
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    print("请确保 akshare_master_downloader.py 在同一目录")
    sys.exit(1)


def test_download():
    """测试下载 - 下载少量数据验证系统工作"""
    print("🧪 运行测试下载...")

    config = MasterDownloaderConfig(
        data_dir="./test_data",
        max_workers=4,
        limit_stocks=3,      # 只下载3只股票
        limit_categories=2,  # 只下载2个分类
        save_format="csv",
        enable_processing=True
    )

    downloader = AKShareMasterDownloader(config)

    try:
        results = downloader.download_all_data()
        print("✅ 测试下载完成！系统工作正常")
        return True
    except Exception as e:
        print(f"❌ 测试下载失败: {e}")
        return False


def download_symbols(symbols):
    """下载指定股票数据"""
    print(f"📥 下载指定股票: {symbols}")

    config = MasterDownloaderConfig(
        data_dir="./symbol_data",
        max_workers=6,
        save_format="parquet",
        enable_processing=True
    )

    downloader = AKShareMasterDownloader(config)

    try:
        results = downloader.download_specific_symbols(symbols, frequency="all")
        print("✅ 指定股票下载完成！")
        return results
    except Exception as e:
        print(f"❌ 指定股票下载失败: {e}")
        return None


def download_all_categories():
    """下载所有分类数据"""
    print("🚀 开始下载所有分类数据...")
    print("⚠️ 这可能需要很长时间，请耐心等待")

    config = MasterDownloaderConfig(
        data_dir="./full_data",
        max_workers=8,
        save_format="parquet",
        enable_processing=True,
        create_index=True
    )

    downloader = AKShareMasterDownloader(config)

    try:
        results = downloader.download_all_data()
        print("🎉 所有数据下载完成！")
        return results
    except Exception as e:
        print(f"❌ 全量下载失败: {e}")
        return None


def download_high_frequency():
    """下载高频数据"""
    print("⚡ 下载高频数据...")

    config = MasterDownloaderConfig(
        data_dir="./high_freq_data",
        max_workers=6,
        high_freq_years=2,  # 2年高频数据
        save_format="parquet",
        limit_stocks=10     # 限制股票数量
    )

    downloader = AKShareMasterDownloader(config)

    # 选择一些活跃股票
    symbols = ["000001", "000002", "600000", "600036", "000858",
               "002415", "300750", "601318", "000858", "002594"]

    try:
        results = downloader.download_specific_symbols(symbols, frequency="1m")
        print("✅ 高频数据下载完成！")
        return results
    except Exception as e:
        print(f"❌ 高频数据下载失败: {e}")
        return None


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='AKShare全能数据下载系统 - 快速启动',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python akshare_quick_start.py --test                    # 测试系统
  python akshare_quick_start.py --symbols 000001 000002  # 下载指定股票
  python akshare_quick_start.py --all                     # 下载所有数据
  python akshare_quick_start.py --high-freq               # 下载高频数据
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)

    group.add_argument('--test', action='store_true',
                       help='测试下载 - 下载少量数据验证系统')

    group.add_argument('--symbols', type=str, nargs='+',
                       help='下载指定股票代码，如: 000001 000002 600000')

    group.add_argument('--all', action='store_true',
                       help='下载所有分类数据（耗时较长）')

    group.add_argument('--high-freq', action='store_true',
                       help='下载高频数据（1分钟级别）')

    parser.add_argument('--data-dir', type=str,
                       help='自定义数据存储目录')

    args = parser.parse_args()

    print("🚀 AKShare全能数据下载系统 - 快速启动")
    print("="*50)
    print(f"⏰ 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*50)

    result = None

    try:
        if args.test:
            result = test_download()

        elif args.symbols:
            result = download_symbols(args.symbols)

        elif args.all:
            result = download_all_categories()

        elif args.high_freq:
            result = download_high_frequency()

        # 显示结果摘要
        if result is not None:
            print(f"\n🎉 任务完成！")
            if isinstance(result, dict):
                print(f"📊 下载数据分类数: {len(result)}")
        else:
            print(f"\n❌ 任务失败！")

    except KeyboardInterrupt:
        print(f"\n⚠️ 用户中断任务")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 程序异常: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()