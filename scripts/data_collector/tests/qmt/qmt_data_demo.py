#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT数据下载演示脚本
展示如何使用QMT API下载不同频率的数据

运行前确保:
1. QMT客户端已启动并登录
2. 环境变量配置正确 (E:\AI\AI_project\qlib\.env.data)
3. 具备相应的数据权限
"""

import os
import sys
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta

# 正确添加QMT模块路径
CUR_DIR = Path(__file__).resolve().parent
QMT_MODULE_PATH = CUR_DIR.parent.parent / 'qmt'  # scripts/data_collector/qmt
sys.path.insert(0, str(QMT_MODULE_PATH))

try:
    from collector import (
        QMTCollector, QMTCollectorTick, QMTCollector1m,
        QMTCollector5m, QMTCollector15m
    )
    QMT_AVAILABLE = True
    print("✅ QMT模块加载成功")
    print(f"📍 从路径加载: {QMT_MODULE_PATH}")
except ImportError as e:
    print(f"❌ QMT模块导入失败: {e}")
    print(f"🔍 尝试路径: {QMT_MODULE_PATH}")
    QMT_AVAILABLE = False


def demonstrate_connection():
    """演示QMT连接"""
    print("\n" + "="*60)
    print("🔗 QMT连接测试")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用，跳过连接测试")
        return

    try:
        collector = QMTCollector()
        print("✅ QMT连接已建立")

        # 测试连接
        stock_list = collector.get_stock_list()
        print(f"📊 获取股票列表: {len(stock_list)} 只A股")

        return collector

    except Exception as e:
        print(f"❌ QMT连接失败: {e}")
        return None


def demonstrate_tick_data():
    """演示Tick数据下载"""
    print("\n" + "="*60)
    print("📈 Tick数据演示 (高频数据)")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用，跳过Tick数据演示")
        return

    try:
        # 选择流动性强的大盘股
        symbol = '000001.SZ'  # 平安银行
        start_time = pd.Timestamp('2024-12-09 09:30:00')
        end_time = pd.Timestamp('2024-12-09 10:00:00')  # 30分钟数据

        print(f"📊 获取 {symbol} Tick数据")
        print(f"⏰ 时间范围: {start_time} - {end_time}")

        collector = QMTCollectorTick(save_dir="./demo_data/tick")
        df = collector.get_data(symbol, 'tick', start_time, end_time)

        if not df.empty:
            print(f"✅ 成功获取 {len(df)} 条Tick数据")
            print("\n📋 数据结构:")
            print(f"   - 列数: {len(df.columns)}")
            print(f"   - 字段: {list(df.columns)}")

            print("\n📄 数据示例 (前5行):")
            print(df.head())

            print("\n📊 Tick数据统计:")
            print(f"   - 价格范围: {df['price'].min():.2f} - {df['price'].max():.2f}")
            print(f"   - 平均成交量: {df['volume'].mean():.0f}")
            print(f"   - 总成交额: {df['amount'].sum():,.0f}")

            # 五档盘口信息展示
            bid_ask_cols = [col for col in df.columns if 'ask' in col or 'bid' in col]
            if bid_ask_cols:
                print(f"\n💰 五档盘口字段: {bid_ask_cols}")

        else:
            print("❌ 未获取到Tick数据")

    except Exception as e:
        print(f"❌ Tick数据获取失败: {e}")


def demonstrate_kline_data():
    """演示K线数据下载"""
    print("\n" + "="*60)
    print("📊 K线数据演示 (多频率)")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用，跳过K线数据演示")
        return

    # 测试不同频率的K线数据
    frequencies = [
        ('1m', QMTCollector1m, "1分钟K线"),
        ('5m', QMTCollector5m, "5分钟K线"),
        ('15m', QMTCollector15m, "15分钟K线"),
    ]

    symbol = '600036.SH'  # 招商银行
    start_time = pd.Timestamp('2024-12-09 09:30:00')
    end_time = pd.Timestamp('2024-12-09 11:30:00')  # 2小时数据

    print(f"📈 获取 {symbol} 多频率K线数据")
    print(f"⏰ 时间范围: {start_time} - {end_time}")
    print("")

    for freq, collector_class, freq_name in frequencies:
        try:
            print(f"🔸 {freq_name} ({freq}):")
            collector = collector_class(save_dir=f"./demo_data/{freq}")
            df = collector.get_data(symbol, freq, start_time, end_time)

            if not df.empty:
                print(f"   ✅ {len(df)} 条K线数据")
                print(f"   📋 字段: {list(df.columns)}")

                # OHLCV统计
                print(f"   📊 价格统计: 开 {df['open'].iloc[0]:.2f} "
                      f"高 {df['high'].max():.2f} "
                      f"低 {df['low'].min():.2f} "
                      f"收 {df['close'].iloc[-1]:.2f}")
                print(f"   💰 成交量: {df['volume'].sum():,.0f}")
            else:
                print(f"   ❌ 未获取到数据")

        except Exception as e:
            print(f"   ❌ 获取失败: {e}")


def demonstrate_multiple_stocks():
    """演示多股票数据下载"""
    print("\n" + "="*60)
    print("🏢 多股票数据演示")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用，跳过多股票演示")
        return

    # 选择不同板块的代表股票
    stocks = {
        '000001.SZ': '平安银行(深证主板)',
        '600000.SH': '浦发银行(上证主板)',
        '300001.SZ': '特锐德(创业板)',
        '688001.SH': '华兴源创(科创板)'
    }

    start_time = pd.Timestamp('2024-12-09 09:30:00')
    end_time = pd.Timestamp('2024-12-09 10:00:00')

    print(f"📊 获取多股票1分钟K线数据")
    print(f"⏰ 时间范围: {start_time} - {end_time}")
    print("")

    collector = QMTCollector1m(save_dir="./demo_data/multi_stocks")
    total_data = 0

    for symbol, description in stocks.items():
        try:
            print(f"🔸 {symbol} - {description}:")
            df = collector.get_data(symbol, '1m', start_time, end_time)

            if not df.empty:
                count = len(df)
                total_data += count
                price_change = (df['close'].iloc[-1] - df['open'].iloc[0]) / df['open'].iloc[0] * 100
                print(f"   ✅ {count} 条数据, 涨跌幅: {price_change:+.2f}%")
            else:
                print(f"   ❌ 未获取到数据")

        except Exception as e:
            print(f"   ❌ 获取失败: {e}")

    print(f"\n📈 总计获取 {total_data} 条数据记录")


def demonstrate_stock_list():
    """演示股票列表获取"""
    print("\n" + "="*60)
    print("📋 股票列表演示")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用，跳过股票列表演示")
        return

    try:
        collector = QMTCollector()
        all_stocks = collector.get_stock_list()

        print(f"✅ 获取A股股票列表: {len(all_stocks)} 只")
        print("")

        # 按板块统计
        sz_main = [s for s in all_stocks if s.endswith('.SZ') and s.split('.')[1].startswith('0')]
        sh_main = [s for s in all_stocks if s.endswith('.SH') and s.split('.')[1].startswith('6') and not s.split('.')[1].startswith('688')]
        cy_board = [s for s in all_stocks if s.endswith('.SZ') and s.split('.')[1].startswith('3')]
        kc_board = [s for s in all_stocks if s.endswith('.SH') and s.split('.')[1].startswith('688')]

        print("📊 板块分布:")
        print(f"   深证主板: {len(sz_main)} 只")
        print(f"   上证主板: {len(sh_main)} 只")
        print(f"   创业板: {len(cy_board)} 只")
        print(f"   科创板: {len(kc_board)} 只")

        print("\n🔍 股票示例:")
        print(f"   深证主板: {sz_main[:5]}")
        print(f"   上证主板: {sh_main[:5]}")
        print(f"   创业板: {cy_board[:5]}")
        print(f"   科创板: {kc_board[:5]}")

        # 测试限制数量
        limited_stocks = collector.get_instrument_list()
        if len(limited_stocks) < len(all_stocks):
            print(f"\n⚠️ 当前设置限制下载数量为: {len(limited_stocks)} 只")

    except Exception as e:
        print(f"❌ 股票列表获取失败: {e}")


def demonstrate_data_quality():
    """演示数据质量检查"""
    print("\n" + "="*60)
    print("🔍 数据质量检查演示")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用，跳过数据质量检查")
        return

    try:
        symbol = '000858.SZ'  # 五粮液
        start_time = pd.Timestamp('2024-12-09 09:30:00')
        end_time = pd.Timestamp('2024-12-09 10:00:00')

        # 获取tick和1分钟数据
        tick_collector = QMTCollectorTick(save_dir="./demo_data/quality_check")
        kline_collector = QMTCollector1m(save_dir="./demo_data/quality_check")

        tick_df = tick_collector.get_data(symbol, 'tick', start_time, end_time)
        kline_df = kline_collector.get_data(symbol, '1m', start_time, end_time)

        print(f"📊 对 {symbol} 进行数据质量检查")
        print("")

        # Tick数据质量检查
        if not tick_df.empty:
            print("🔸 Tick数据质量:")
            print(f"   数据量: {len(tick_df)} 条")
            print(f"   缺失值: {tick_df.isnull().sum().sum()} 个")

            # 价格合理性检查
            price_range = tick_df['price'].max() - tick_df['price'].min()
            print(f"   价格波动: {price_range:.2f}")

            # 成交量检查
            zero_volume = (tick_df['volume'] == 0).sum()
            if zero_volume > 0:
                print(f"   ⚠️ 零成交量: {zero_volume} 条")

        # K线数据质量检查
        if not kline_df.empty:
            print("\n🔸 K线数据质量:")
            print(f"   数据量: {len(kline_df)} 条")
            print(f"   缺失值: {kline_df.isnull().sum().sum()} 个")

            # OHLC逻辑检查
            ohlc_errors = ((kline_df['high'] < kline_df['low']) |
                          (kline_df['high'] < kline_df['open']) |
                          (kline_df['high'] < kline_df['close']) |
                          (kline_df['low'] > kline_df['open']) |
                          (kline_df['low'] > kline_df['close'])).sum()
            if ohlc_errors == 0:
                print("   ✅ OHLC数据逻辑正确")
            else:
                print(f"   ❌ OHLC逻辑错误: {ohlc_errors} 条")

        # 数据一致性检查
        if not tick_df.empty and not kline_df.empty:
            print("\n🔸 数据一致性检查:")
            # 时间范围对比
            tick_start = tick_df['datetime'].min()
            tick_end = tick_df['datetime'].max()
            kline_start = kline_df['datetime'].min()
            kline_end = kline_df['datetime'].max()

            print(f"   Tick时间范围: {tick_start} - {tick_end}")
            print(f"   K线时间范围: {kline_start} - {kline_end}")

    except Exception as e:
        print(f"❌ 数据质量检查失败: {e}")


def main():
    """主演示函数"""
    print("🚀 QMT数据下载演示")
    print("基于迅投MiniQMT官方API")
    print("")

    # 环境检查
    if not QMT_AVAILABLE:
        print("❌ QMT不可用，请检查:")
        print("   1. QMT客户端是否已启动并登录")
        print("   2. Python环境是否正确配置")
        print("   3. 相关依赖包是否已安装")
        return

    # 创建数据目录
    demo_data_dir = Path("./demo_data")
    demo_data_dir.mkdir(exist_ok=True)

    try:
        # 1. 连接测试
        collector = demonstrate_connection()
        if not collector:
            return

        # 2. 股票列表演示
        demonstrate_stock_list()

        # 3. Tick数据演示
        demonstrate_tick_data()

        # 4. K线数据演示
        demonstrate_kline_data()

        # 5. 多股票演示
        demonstrate_multiple_stocks()

        # 6. 数据质量检查
        demonstrate_data_quality()

        print("\n" + "="*60)
        print("✅ QMT数据演示完成!")
        print("📁 数据已保存到: ./demo_data/")
        print("📖 详细API文档: QMT_API_INTERFACES_DOCUMENTATION.md")
        print("="*60)

    except KeyboardInterrupt:
        print("\n⚠️ 用户中断演示")
    except Exception as e:
        print(f"\n❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()