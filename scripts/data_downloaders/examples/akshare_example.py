#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare全能数据下载系统使用示例
===============================

本文件展示了AKShare全能数据下载系统的各种使用场景和最佳实践。
包含从基础使用到高级配置的完整示例。

示例内容：
- 基础数据下载
- 指定分类和股票下载
- 高频数据下载
- 批量数据处理
- 定时任务配置
- 数据查询和分析

作者: Claude Code AI Assistant
版本: v1.0
更新时间: 2025-12-11
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

# 添加上级目录到路径
sys.path.append(str(Path(__file__).parent.parent))

try:
    from akshare_master_downloader import (
        AKShareMasterDownloader,
        MasterDownloaderConfig
    )
    from akshare_optimized_downloader import (
        AKShareOptimizedDownloader,
        AKShareConfig
    )
    from akshare_data_processor import (
        AKShareDataProcessor,
        ProcessingConfig
    )
except ImportError as e:
    print(f"导入模块失败: {e}")
    print("请确保相关模块文件在同一目录中")
    sys.exit(1)


def example_1_basic_download():
    """示例1: 基础数据下载"""
    print("\n" + "="*60)
    print("示例1: 基础数据下载")
    print("="*60)

    # 创建基础配置
    config = MasterDownloaderConfig(
        data_dir="./example_data/basic_download",
        max_workers=8,
        save_format="parquet",
        enable_processing=True,
        limit_stocks=5,  # 限制股票数量用于演示
        limit_categories=2  # 限制分类数量
    )

    # 创建下载器
    downloader = AKShareMasterDownloader(config)

    try:
        # 下载所有数据
        results = downloader.download_all_data()
        print(f"✅ 下载完成，结果分类数: {len(results)}")
        return results
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        return None


def example_2_category_download():
    """示例2: 指定分类下载"""
    print("\n" + "="*60)
    print("示例2: 指定分类下载")
    print("="*60)

    config = MasterDownloaderConfig(
        data_dir="./example_data/category_download",
        max_workers=6,
        save_format="csv",
        categories=["股票数据", "指数数据"],  # 只下载股票和指数
        enable_processing=True,
        limit_stocks=3
    )

    downloader = AKShareMasterDownloader(config)

    try:
        # 下载指定分类
        results = downloader.download_specific_categories(config.categories)
        print(f"✅ 分类下载完成: {config.categories}")
        return results
    except Exception as e:
        print(f"❌ 分类下载失败: {e}")
        return None


def example_3_symbol_download():
    """示例3: 指定股票下载"""
    print("\n" + "="*60)
    print("示例3: 指定股票下载")
    print("="*60)

    config = MasterDownloaderConfig(
        data_dir="./example_data/symbol_download",
        max_workers=4,
        save_format="parquet"
    )

    downloader = AKShareMasterDownloader(config)

    # 指定股票代码
    symbols = ["000001", "000002", "600000", "600036"]  # 平安银行、万科A、浦发银行、招商银行

    try:
        # 下载指定股票的分钟级数据
        results = downloader.download_specific_symbols(
            symbols=symbols,
            frequency="1m"  # 下载分钟数据
        )
        print(f"✅ 股票下载完成: {symbols}")
        return results
    except Exception as e:
        print(f"❌ 股票下载失败: {e}")
        return None


def example_4_high_frequency_download():
    """示例4: 高频数据下载"""
    print("\n" + "="*60)
    print("示例4: 高频数据下载")
    print("="*60)

    # 配置高频下载
    config = AKShareConfig(
        data_dir="./example_data/high_freq",
        max_workers=6,
        high_freq_periods=["1m", "5m", "15m"],
        high_freq_years=2,  # 下载2年高频数据
        save_format="parquet",
        enable_quality_check=True
    )

    downloader = AKShareOptimizedDownloader(config)

    # 选择一些活跃股票
    symbols = ["000001", "000002", "600000", "600036", "000858"]

    try:
        # 下载高频数据
        results = downloader.download_high_frequency_data(
            symbols=symbols,
            years=1  # 1年高频数据
        )
        print(f"✅ 高频数据下载完成: {len(results)} 个文件")
        return results
    except Exception as e:
        print(f"❌ 高频数据下载失败: {e}")
        return None


def example_5_data_processing():
    """示例5: 数据处理"""
    print("\n" + "="*60)
    print("示例5: 数据处理")
    print("="*60)

    # 配置数据处理器
    config = ProcessingConfig(
        base_dir="./example_data/processed",
        save_format="parquet",
        compress=True,
        create_index=True,
        remove_duplicates=True,
        validate_prices=True
    )

    processor = AKShareDataProcessor(config)

    # 假设有一个原始数据目录
    raw_data_dir = "./example_data/raw_data"
    if not os.path.exists(raw_data_dir):
        print(f"⚠️ 原始数据目录不存在: {raw_data_dir}")
        return None

    try:
        # 批量处理数据
        results = processor.process_directory(
            input_dir=raw_data_dir,
            pattern="*.csv"
        )
        print(f"✅ 数据处理完成: {len(results)} 个文件")

        # 生成处理报告
        report_path = processor.generate_processing_report(results)
        print(f"📋 处理报告: {report_path}")

        return results
    except Exception as e:
        print(f"❌ 数据处理失败: {e}")
        return None


def example_6_data_indexing():
    """示例6: 数据索引和查询"""
    print("\n" + "="*60)
    print("示例6: 数据索引和查询")
    print("="*60)

    from akshare_data_processor import DataIndexManager

    # 创建索引管理器
    index_manager = DataIndexManager("./example_data/index.db")

    try:
        # 查询所有股票数据
        stock_files = index_manager.query_files(category="股票数据")
        print(f"📊 股票数据文件数: {len(stock_files)}")

        # 查询特定股票
        stock_000001_files = index_manager.query_files(
            category="股票数据",
            symbol="000001"
        )
        print(f"📈 000001数据文件数: {len(stock_000001_files)}")

        # 查询指定日期范围的数据
        date_range_files = index_manager.query_files(
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        print(f"📅 2024年数据文件数: {len(date_range_files)}")

        # 获取统计信息
        stats = index_manager.get_statistics()
        print(f"📋 数据统计:")
        print(f"  总文件数: {stats['total_files']}")
        print(f"  总行数: {stats['total_rows']:,}")
        print(f"  总大小: {stats['total_size_mb']:.2f} MB")
        print(f"  分类分布: {stats['category_distribution']}")

        return stats
    except Exception as e:
        print(f"❌ 数据索引查询失败: {e}")
        return None


def example_7_scheduled_download():
    """示例7: 定时下载任务"""
    print("\n" + "="*60)
    print("示例7: 定时下载任务")
    print("="*60)

    import schedule
    import time

    def daily_download_task():
        """每日下载任务"""
        print(f"⏰ 开始执行每日下载任务: {datetime.now()}")

        config = MasterDownloaderConfig(
            data_dir="./example_data/scheduled",
            max_workers=4,
            categories=["股票数据", "指数数据"],
            save_format="parquet"
        )

        downloader = AKShareMasterDownloader(config)

        try:
            # 下载昨日数据
            results = downloader.download_specific_categories(config.categories)
            print(f"✅ 每日下载完成: {len(results)} 个分类")
        except Exception as e:
            print(f"❌ 每日下载失败: {e}")

    def weekly_full_download_task():
        """每周全量下载任务"""
        print(f"📅 开始执行每周全量下载: {datetime.now()}")

        config = MasterDownloaderConfig(
            data_dir="./example_data/scheduled",
            max_workers=8,
            save_format="parquet",
            limit_stocks=10  # 限制数量避免时间过长
        )

        downloader = AKShareMasterDownloader(config)

        try:
            results = downloader.download_all_data()
            print(f"✅ 每周全量下载完成")
        except Exception as e:
            print(f"❌ 每周下载失败: {e}")

    # 设置定时任务（仅用于演示，不会实际运行）
    print("🕐 定时任务配置:")
    print("  - 每日 02:00 执行数据更新")
    print("  - 每周日 03:00 执行全量下载")
    print("  - 每5分钟检查任务状态")

    # 实际项目中，可以取消注释下面的代码来启用定时任务
    """
    schedule.every().day.at("02:00").do(daily_download_task)
    schedule.every().sunday.at("03:00").do(weekly_full_download_task)

    print("🚀 定时任务已启动，按 Ctrl+C 停止")

    try:
        while True:
            schedule.run_pending()
            time.sleep(60)
    except KeyboardInterrupt:
        print("⚠️ 定时任务已停止")
    """


def example_8_performance_optimization():
    """示例8: 性能优化配置"""
    print("\n" + "="*60)
    print("示例8: 性能优化配置")
    print("="*60)

    # 高性能配置
    config = AKShareConfig(
        data_dir="./example_data/high_performance",
        max_workers=16,           # 增加并发数
        retry_times=5,            # 增加重试次数
        request_delay=0.2,        # 减少请求间隔（注意API限制）
        timeout=60,               # 增加超时时间
        save_format="parquet",    # 使用高效的Parquet格式
        enable_quality_check=False,  # 禁用质量检查提升速度
        enable_progress_bar=False  # 禁用进度条节省资源
    )

    downloader = AKShareOptimizedDownloader(config)

    # 选择少量股票进行性能测试
    symbols = ["000001", "000002"]

    try:
        start_time = datetime.now()

        results = downloader.download_specific_symbols(symbols)

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        print(f"⚡ 性能测试结果:")
        print(f"  耗时: {duration:.2f} 秒")
        print(f"  下载文件数: {len(results)}")
        print(f"  平均速度: {len(results)/duration:.2f} 文件/秒")

        return results
    except Exception as e:
        print(f"❌ 性能测试失败: {e}")
        return None


def example_9_error_handling():
    """示例9: 错误处理和恢复"""
    print("\n" + "="*60)
    print("示例9: 错误处理和恢复")
    print("="*60)

    # 容错配置
    config = MasterDownloaderConfig(
        data_dir="./example_data/error_handling",
        max_workers=4,
        retry_times=10,           # 增加重试次数
        request_delay=2.0,        # 增加请求延迟
        save_format="csv",        # 使用更稳定的CSV格式
        enable_quality_check=False,  # 禁用质量检查
        limit_stocks=3           # 限制数量便于调试
    )

    downloader = AKShareMasterDownloader(config)

    try:
        # 尝试下载，包含错误处理
        results = downloader.download_all_data()

        # 统计成功和失败的下载
        successful = sum(
            sum(1 for r in results.values() if isinstance(r, dict) and "error" not in r and
                any(item.get("status") == "success" for item in r.values()))
            for results in results.values()
            if isinstance(results, dict)
        )

        total_attempts = sum(
            len(results) for results in results.values()
            if isinstance(results, dict)
        )

        print(f"📊 错误处理统计:")
        print(f"  总尝试: {total_attempts}")
        print(f"  成功: {successful}")
        print(f"  成功率: {successful/total_attempts*100:.1f}%")

        return results
    except Exception as e:
        print(f"❌ 错误处理演示失败: {e}")
        return None


def example_10_custom_interface():
    """示例10: 自定义接口扩展"""
    print("\n" + "="*60)
    print("示例10: 自定义接口扩展")
    print("="*60)

    # 这里演示如何扩展AKShare接口
    from akshare_optimized_downloader import AKShareInterface, AKShareDataSource

    class CustomDataSource(AKShareDataSource):
        """自定义数据源"""

        def add_custom_interfaces(self):
            """添加自定义接口"""
            # 示例：添加自定义数据接口
            custom_interfaces = {
                "custom_stock_data": AKShareInterface(
                    name="custom_stock_data",
                    ak_func=ak.stock_zh_a_hist,  # 使用现有的AKShare函数
                    category="自定义数据",
                    frequency="daily",
                    description="自定义股票数据接口",
                    required_params=["symbol"],
                    optional_params={"period": "daily"},
                    data_years=5
                )
            }

            self.interfaces.update(custom_interfaces)
            self.categories["自定义数据"] = list(custom_interfaces.keys())

    # 创建自定义数据源
    custom_source = CustomDataSource()
    custom_source.add_custom_interfaces()

    print(f"🔧 自定义接口添加完成:")
    print(f"  总接口数: {len(custom_source.interfaces)}")
    print(f"  新增分类: 自定义数据")


def main():
    """运行所有示例"""
    print("🚀 AKShare全能数据下载系统使用示例")
    print("="*80)

    examples = [
        ("基础数据下载", example_1_basic_download),
        ("指定分类下载", example_2_category_download),
        ("指定股票下载", example_3_symbol_download),
        ("高频数据下载", example_4_high_frequency_download),
        ("数据处理", example_5_data_processing),
        ("数据索引查询", example_6_data_indexing),
        ("定时下载任务", example_7_scheduled_download),
        ("性能优化配置", example_8_performance_optimization),
        ("错误处理恢复", example_9_error_handling),
        ("自定义接口扩展", example_10_custom_interface),
    ]

    results = {}

    for name, example_func in examples:
        try:
            print(f"\n🏃 开始运行示例: {name}")
            result = example_func()
            results[name] = result
            print(f"✅ 示例 {name} 运行完成")
        except Exception as e:
            print(f"❌ 示例 {name} 运行失败: {e}")
            results[name] = None

    # 打印示例总结
    print("\n" + "="*80)
    print("📊 示例运行总结")
    print("="*80)

    successful = sum(1 for r in results.values() if r is not None)
    total = len(results)

    for name, result in results.items():
        status = "✅ 成功" if result is not None else "❌ 失败"
        print(f"  {name}: {status}")

    print(f"\n总体结果: {successful}/{total} 成功")
    print("🎉 所有示例运行完成！")


if __name__ == "__main__":
    # 创建示例数据目录
    example_dir = Path("./example_data")
    example_dir.mkdir(exist_ok=True)

    # 运行所有示例
    main()