#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
通用下载工具集成示例
展示如何在不同数据源的下载脚本中集成进度显示和数据预览功能

作者: Claude Code Assistant
创建时间: 2024-12-11
"""

import pandas as pd
import time
import logging
from datetime import datetime
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# === 1. 导入通用下载工具 ===
from scripts.data_downloaders import (
    create_progress_manager,
    detailed_progress_manager,
    simple_progress_manager,
    ProgressLevel
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_tushare_integration():
    """Tushare数据源集成示例"""
    print("\n" + "="*60)
    print("🏦 Tushare数据源集成示例")
    print("="*60)

    # 创建进度管理器
    pm = create_progress_manager(level="detailed", logger=logger)

    # 模拟股票列表
    stocks = ["000001.SZ", "000002.SZ", "600000.SH", "600036.SH", "000858.SZ"]
    periods = ["1d", "1w", "1m"]

    print(f"\n📥 开始下载 {len(stocks)} 只股票的数据...")
    pm.stats.start_time = time.time()

    for period in periods:
        print(f"\n🔄 处理 {period} 周期...")
        for stock in stocks:
            try:
                # 模拟下载数据
                print(f"⬇️  下载 {stock} {period} 数据...")
                df = simulate_data_download(stock, period)

                if df is not None and not df.empty:
                    # 🎯 核心功能：数据预览（前10只会显示详细信息）
                    pm.show_data_preview(stock, period, df, "Tushare")

                    # 更新成功统计
                    pm.stats.update_success(len(df))
                else:
                    pm.stats.update_failure("数据为空")

                # 模拟下载延迟
                time.sleep(0.1)

            except Exception as e:
                pm.stats.update_failure(f"下载失败: {e}")
                logger.error(f"下载 {stock} 失败: {e}")

    # 完成并生成报告
    pm.stats.finish()
    report = pm.get_summary_report()

    print(f"\n✅ Tushare下载完成!")
    print(f"📊 最终统计: {report}")


def example_akshare_integration():
    """AKShare数据源集成示例（使用预配置实例）"""
    print("\n" + "="*60)
    print("🔥 AKShare数据源集成示例")
    print("="*60)

    # 使用预配置的详细进度管理器
    pm = detailed_progress_manager
    pm.logger = logger  # 设置logger

    # 模拟A股数据
    a_stock_codes = ["000001", "000002", "600000", "600036", "000858"]

    print(f"\n📥 开始下载 {len(a_stock_codes)} 只A股数据...")

    for i, stock_code in enumerate(a_stock_codes):
        try:
            # 模拟AKShare数据下载
            print(f"⬇️  AKShare下载 {stock_code}...")
            df = simulate_akshare_data(stock_code)

            # 使用预配置进度管理器进行数据预览
            pm.show_data_preview(f"{stock_code}.SZ", "1d", df, "AKShare")

            # 更新统计
            pm.stats.update_success(len(df))

            time.sleep(0.1)

        except Exception as e:
            pm.stats.update_failure(f"AKShare下载失败: {e}")
            logger.error(f"AKShare下载 {stock_code} 失败: {e}")

    # 完成统计
    pm.stats.finish()
    report = pm.get_summary_report()

    print(f"\n✅ AKShare下载完成!")
    print(f"📊 统计报告: {report}")


def example_qmt_integration():
    """QMT数据源集成示例（简单模式）"""
    print("\n" + "="*60)
    print("⚡ QMT数据源集成示例（简单模式）")
    print("="*60)

    # 使用简单模式的进度管理器
    pm = simple_progress_manager
    pm.logger = logger

    # 模拟QMT股票池
    qmt_stocks = ["000001.SZ", "000002.SZ", "600000.SH", "600036.SH"]

    print(f"\n📥 QMT简单模式下载 {len(qmt_stocks)} 只股票...")

    for stock in qmt_stocks:
        try:
            # 模拟QMT数据下载
            print(f"⬇️  QMT下载 {stock}...")
            df = simulate_qmt_data(stock)

            # 简单模式的数据预览（输出较少）
            pm.show_data_preview(stock, "tick", df, "QMT")

            pm.stats.update_success(len(df))
            time.sleep(0.1)

        except Exception as e:
            pm.stats.update_failure(f"QMT下载失败: {e}")

    pm.stats.finish()
    print(f"\n✅ QMT简单模式下载完成!")


def simulate_data_download(stock: str, period: str) -> pd.DataFrame:
    """模拟Tushare数据下载"""
    # 生成模拟数据
    dates = pd.date_range('2024-01-01', periods=50, freq='D')
    data = {
        'trade_date': dates.strftime('%Y%m%d'),
        'open': 100 + pd.Series(range(50)) * 0.1 + pd.Series(range(50)).apply(lambda x: x % 5),
        'high': 105 + pd.Series(range(50)) * 0.1 + pd.Series(range(50)).apply(lambda x: x % 3),
        'low': 95 + pd.Series(range(50)) * 0.1 - pd.Series(range(50)).apply(lambda x: x % 2),
        'close': 100 + pd.Series(range(50)) * 0.1,
        'volume': 1000000 + pd.Series(range(50)) * 10000,
        'amount': 100000000 + pd.Series(range(50)) * 1000000
    }

    df = pd.DataFrame(data)
    df['ts_code'] = stock

    return df


def simulate_akshare_data(stock_code: str) -> pd.DataFrame:
    """模拟AKShare数据下载"""
    dates = pd.date_range('2024-01-01', periods=30, freq='D')
    data = {
        '日期': dates,
        '开盘': 20 + pd.Series(range(30)) * 0.5,
        '收盘': 20 + pd.Series(range(30)) * 0.5 + pd.Series(range(30)).apply(lambda x: x % 2),
        '最高': 25 + pd.Series(range(30)) * 0.5,
        '最低': 15 + pd.Series(range(30)) * 0.5,
        '成交量': 500000 + pd.Series(range(30)) * 5000,
        '成交额': 10000000 + pd.Series(range(30)) * 100000
    }

    return pd.DataFrame(data)


def simulate_qmt_data(stock: str) -> pd.DataFrame:
    """模拟QMT tick数据下载"""
    # 生成tick数据
    times = pd.date_range('2024-01-01 09:30:00', periods=100, freq='1min')
    data = {
        'time': times,
        'price': 10.0 + pd.Series(range(100)).apply(lambda x: x % 50) * 0.01,
        'volume': 100 + pd.Series(range(100)).apply(lambda x: x % 10) * 10,
        'bid1': 9.99,
        'ask1': 10.01,
        'bid1_volume': 1000,
        'ask1_volume': 1000
    }

    return pd.DataFrame(data)


def main():
    """主函数 - 运行所有集成示例"""
    print("🚀 通用下载工具集成示例")
    print("本示例展示如何在不同的数据源下载脚本中集成通用下载工具")

    # 运行各种集成示例
    example_tushare_integration()
    example_akshare_integration()
    example_qmt_integration()

    print("\n" + "="*60)
    print("🎉 所有集成示例运行完成!")
    print("="*60)

    print("\n📋 集成要点总结:")
    print("1. ✅ 导入通用下载工具模块")
    print("2. ✅ 创建进度管理器（简单/详细模式）")
    print("3. ✅ 在下载循环中调用 show_data_preview()")
    print("4. ✅ 使用 stats.update_success() / update_failure() 更新统计")
    print("5. ✅ 调用 stats.finish() 完成统计")
    print("6. ✅ 调用 get_summary_report() 获取最终报告")

    print("\n🔧 推荐的集成方式:")
    print("  - 从 scripts.data_downloaders 导入工具")
    print("  - 使用 create_progress_manager() 创建实例")
    print("  - 详细模式用于调试，简单模式用于生产")
    print("  - 数据预览功能自动限制显示数量（前10只股票）")


if __name__ == "__main__":
    main()