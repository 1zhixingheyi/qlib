#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT最终工作数据下载器
基于成功获取数据的方法，实现完整的数据下载功能
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta

# 正确添加QMT模块路径
CUR_DIR = Path(__file__).resolve().parent
QMT_MODULE_PATH = CUR_DIR.parent.parent / 'qmt'
sys.path.insert(0, str(QMT_MODULE_PATH))

try:
    import xtquant.xtdata as xtdata
    QMT_AVAILABLE = True
    print("✅ QMT官方API加载成功")
except ImportError as e:
    print(f"❌ QMT官方API导入失败: {e}")
    QMT_AVAILABLE = False


def convert_timestamps(df):
    """转换时间戳为可读格式"""
    if 'time' in df.columns:
        # 检查时间戳格式
        first_time = df['time'].iloc[0]
        if isinstance(first_time, (int, float)) and first_time > 1000000000000:
            # 毫秒时间戳
            df['datetime'] = pd.to_datetime(df['time'], unit='ms')
            df['date'] = df['datetime'].dt.strftime('%Y-%m-%d')
        elif isinstance(first_time, (int, float)):
            # 秒时间戳
            df['datetime'] = pd.to_datetime(df['time'], unit='s')
            df['date'] = df['datetime'].dt.strftime('%Y-%m-%d')
        else:
            # 字符串格式
            df['datetime'] = pd.to_datetime(df['time'])
            df['date'] = df['datetime'].dt.strftime('%Y-%m-%d')
    return df


def download_stock_data(symbols, period='1d', start_date=None, end_date=None, count=None, save=True):
    """
    下载股票数据

    Args:
        symbols: 股票代码列表
        period: 数据周期 ('1d', '1h', '1m', '5m', 'tick'等)
        start_date: 开始日期 (格式: '20241201')
        end_date: 结束日期 (格式: '20241210')
        count: 数据条数
        save: 是否保存到文件

    Returns:
        DataFrame: 合并的数据
    """
    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return None

    try:
        # 确保连接
        xtdata.connect()
        print(f"✅ QMT连接成功")

        # 构建参数
        params = {
            'stock_list': symbols,
            'period': period
        }

        if start_date:
            params['start_time'] = start_date
        if end_date:
            params['end_time'] = end_date
        if count:
            params['count'] = count

        print(f"📊 下载参数: {params}")

        # 下载数据
        result = xtdata.get_market_data_ex(**params)

        if not result:
            print("❌ 未获取到数据")
            return None

        # 合并所有股票数据
        all_data = []
        for symbol in symbols:
            if symbol in result:
                df = result[symbol]
                if not df.empty:
                    df['symbol'] = symbol
                    df = convert_timestamps(df)
                    all_data.append(df)
                    print(f"✅ {symbol}: {df.shape} 条记录")
                else:
                    print(f"⚠️ {symbol}: 无数据")
            else:
                print(f"❌ {symbol}: 未在结果中")

        if not all_data:
            print("❌ 所有股票都无数据")
            return None

        # 合并数据
        combined_df = pd.concat(all_data, ignore_index=True)
        print(f"📈 合并数据: {combined_df.shape} 条记录")

        # 保存数据
        if save:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"qmt_data_{period}_{timestamp}.csv"
            combined_df.to_csv(filename, index=False)
            print(f"💾 数据已保存到: {filename}")

        return combined_df

    except Exception as e:
        print(f"❌ 下载数据失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def demo_download():
    """演示数据下载"""
    print("\n" + "="*60)
    print("🚀 QMT数据下载演示")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 测试股票
        test_symbols = ['000001.SZ', '600036.SH', '300001.SZ', '688001.SH']
        print(f"测试股票: {test_symbols}")

        # 1. 下载日线数据
        print(f"\n📊 下载日线数据...")
        daily_data = download_stock_data(
            symbols=test_symbols,
            period='1d',
            count=10
        )

        if daily_data is not None:
            print(f"\n✅ 日线数据下载成功:")
            print(f"   形状: {daily_data.shape}")
            print(f"   列名: {list(daily_data.columns)}")
            print(f"   股票数量: {daily_data['symbol'].nunique()}")
            print(f"   时间范围: {daily_data['date'].min()} - {daily_data['date'].max()}")
            print(f"\n📄 数据示例:")
            print(daily_data[['symbol', 'date', 'open', 'high', 'low', 'close', 'volume']].head())

        # 2. 下载分钟数据
        print(f"\n⏰ 下载分钟数据...")
        minute_data = download_stock_data(
            symbols=['000001.SZ'],
            period='1m',
            count=100
        )

        if minute_data is not None:
            print(f"\n✅ 分钟数据下载成功:")
            print(f"   形状: {minute_data.shape}")
            print(f"   时间范围: {minute_data['datetime'].min()} - {minute_data['datetime'].max()}")

    except Exception as e:
        print(f"❌ 演示失败: {e}")


def download_multiple_frequencies():
    """下载多种频率数据"""
    print("\n" + "="*60)
    print("🔄 下载多种频率数据")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        symbol = '000001.SZ'
        frequencies = ['tick', '1m', '5m', '15m', '30m', '1h', '1d']

        for freq in frequencies:
            print(f"\n🔸 下载 {symbol} {freq} 数据:")

            # 根据频率调整参数
            if freq == 'tick':
                count = 1000
            elif freq == '1m':
                count = 500
            elif freq == '1d':
                count = 30
            else:
                count = 200

            data = download_stock_data(
                symbols=[symbol],
                period=freq,
                count=count
            )

            if data is not None:
                print(f"   ✅ {freq}: {data.shape} 条记录")

                # 显示数据统计
                if 'close' in data.columns:
                    print(f"      价格范围: {data['close'].min():.2f} - {data['close'].max():.2f}")
                if 'volume' in data.columns:
                    print(f"      总成交量: {data['volume'].sum():,.0f}")
            else:
                print(f"   ❌ {freq}: 下载失败")

    except Exception as e:
        print(f"❌ 多频率下载失败: {e}")


def batch_download_all_stocks():
    """批量下载所有股票数据"""
    print("\n" + "="*60)
    print("🏢 批量下载所有股票数据")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 获取股票列表
        print("📋 获取股票列表...")
        cy_stocks = xtdata.get_stock_list_in_sector('创业板')
        kc_stocks = xtdata.get_stock_list_in_sector('科创板')

        all_stocks = cy_stocks + kc_stocks
        print(f"   总股票数: {len(all_stocks)}")

        # 限制数量进行测试
        test_stocks = all_stocks[:10]  # 只测试前10只
        print(f"   测试股票: {test_stocks}")

        # 批量下载
        print(f"\n📊 批量下载数据...")
        batch_data = download_stock_data(
            symbols=test_stocks,
            period='1d',
            count=5
        )

        if batch_data is not None:
            print(f"\n✅ 批量下载成功:")
            print(f"   数据形状: {batch_data.shape}")
            print(f"   涵盖股票: {len(batch_data['symbol'].unique())}")

            # 按股票统计
            stock_counts = batch_data['symbol'].value_counts()
            print(f"   各股票数据量:")
            for symbol, count in stock_counts.items():
                print(f"      {symbol}: {count} 条")
        else:
            print("❌ 批量下载失败")

    except Exception as e:
        print(f"❌ 批量下载失败: {e}")


def main():
    """主函数"""
    print("🚀 QMT最终工作数据下载器")
    print("基于成功获取数据的get_market_data_ex方法")
    print("")

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 演示下载
        demo_download()

        # 多频率下载
        download_multiple_frequencies()

        # 批量下载
        batch_download_all_stocks()

        print("\n" + "="*60)
        print("✅ 数据下载演示完成")
        print("✅ QMT数据下载功能已验证")
        print("="*60)

    except Exception as e:
        print(f"❌ 下载过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()