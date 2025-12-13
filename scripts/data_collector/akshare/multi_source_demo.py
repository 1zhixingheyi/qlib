#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多数据源演示脚本
展示如何使用多数据源收集器，避开东方财富网依赖问题

运行方式:
python multi_source_demo.py --demo
"""

import sys
from pathlib import Path
import argparse
from datetime import datetime, timedelta
from loguru import logger

# 添加路径
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / 'collectors'))

try:
    from multi_source_collector import MultiSourceCollector
    from config.data_sources import (
        TUSHARE_CONFIG, AKSHARE_CONFIG, BAOSTOCK_CONFIG,
        DATA_SOURCE_PRIORITY
    )
except ImportError as e:
    logger.error(f"Import error: {e}")
    logger.info("Please ensure you're running from the correct directory")
    sys.exit(1)


def demo_multi_source_collector():
    """演示多数据源收集器"""
    logger.info("🚀 启动多数据源收集器演示")

    # 初始化收集器
    collector = MultiSourceCollector()

    # 显示可用数据源
    sources_status = collector.get_available_sources()
    logger.info("📊 数据源状态:")
    for source, available in sources_status.items():
        status = "✅ 可用" if available else "❌ 不可用"
        logger.info(f"  {source}: {status}")

    # 测试股票列表获取
    logger.info("\n📋 测试股票列表获取...")
    symbols = collector.get_stock_list()
    logger.info(f"获取到 {len(symbols)} 个股票: {symbols[:5]}")

    # 测试数据获取
    if symbols:
        test_symbol = symbols[0]
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')

        logger.info(f"\n📥 测试数据下载: {test_symbol} ({start_date} 到 {end_date})")

        data = collector.get_stock_data(test_symbol, start_date, end_date)
        if not data.empty:
            logger.success(f"✅ 成功获取数据: {len(data)} 条记录")
            logger.info(f"数据列: {list(data.columns)}")
            logger.info(f"数据预览:\n{data.head()}")
        else:
            logger.error("❌ 未能获取数据")

    # 测试不同数据源优先级
    logger.info("\n🎯 数据源优先级配置:")
    for data_type, sources in DATA_SOURCE_PRIORITY.items():
        logger.info(f"  {data_type}: {' → '.join(sources)}")


def demo_tushare_only():
    """演示仅使用Tushare"""
    logger.info("🎯 演示仅使用Tushare数据源")

    # 配置仅使用Tushare
    config = {
        'tushare': {**TUSHARE_CONFIG, 'enabled': True},
        'akshare': {**AKSHARE_CONFIG, 'enabled': False},
        'baostock': {**BAOSTOCK_CONFIG, 'enabled': False}
    }

    collector = MultiSourceCollector(config)
    sources_status = collector.get_available_sources()
    logger.info("数据源状态:", sources_status)


def demo_avoid_eastmoney():
    """演示避开东方财富网的配置"""
    logger.info("🚫 演示避开东方财富网配置")

    # 配置避开东方财富网
    config = {
        'tushare': {**TUSHARE_CONFIG, 'enabled': True},
        'akshare': {**AKSHARE_CONFIG, 'enabled': True, 'avoid_eastmoney': True},
        'baostock': {**BAOSTOCK_CONFIG, 'enabled': True}
    }

    collector = MultiSourceCollector(config)
    logger.info("已配置避开东方财富网，测试数据获取...")


def main():
    parser = argparse.ArgumentParser(description='多数据源收集器演示')
    parser.add_argument('--demo', action='store_true', help='运行完整演示')
    parser.add_argument('--tushare-only', action='store_true', help='仅使用Tushare')
    parser.add_argument('--avoid-eastmoney', action='store_true', help='避开东方财富网')
    parser.add_argument('--symbol', type=str, help='测试特定股票')

    args = parser.parse_args()

    if args.demo:
        demo_multi_source_collector()
    elif args.tushare_only:
        demo_tushare_only()
    elif args.avoid_eastmoney:
        demo_avoid_eastmoney()
    elif args.symbol:
        # 测试特定股票
        collector = MultiSourceCollector()
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')

        data = collector.get_stock_data(args.symbol, start_date, end_date)
        if not data.empty:
            logger.success(f"✅ {args.symbol} 数据获取成功: {len(data)} 条")
            print(data)
        else:
            logger.error(f"❌ {args.symbol} 数据获取失败")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()