#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT数据获取修正演示脚本
基于第一性原理分析，正确处理QMT API的实际数据格式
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


def correct_get_kline_data(symbol='000001.SZ', period='1m', start_date=None, end_date=None, count=100):
    """修正后的K线数据获取方法"""
    try:
        print(f"📊 获取 {symbol} {period} K线数据")

        # 构建参数
        params = {
            'stock_list': [symbol],
            'period': period,
            'count': count
        }

        if start_date:
            params['start_time'] = start_date
        if end_date:
            params['end_time'] = end_date

        print(f"   参数: {params}")

        # 调用API
        result = xtdata.get_market_data(**params)

        if not result:
            print("   ❌ API返回None")
            return None

        print(f"   返回类型: {type(result)}")
        print(f"   字段: {list(result.keys())}")

        # 关键修正：QMT返回的是{field: array}结构，不是{symbol: DataFrame}
        if isinstance(result, dict) and len(result) > 0:
            # 检查第一个字段的数据
            first_field = list(result.keys())[0]
            first_data = result[first_field]

            print(f"   {first_field} 数据类型: {type(first_data)}")
            print(f"   {first_field} 数据形状: {getattr(first_data, 'shape', '无shape属性')}")

            # 如果有数据
            if isinstance(first_data, np.ndarray) and len(first_data) > 0:
                # 构建DataFrame
                df_data = {}
                for field, data in result.items():
                    if isinstance(data, np.ndarray) and len(data) == len(first_data):
                        df_data[field] = data

                df = pd.DataFrame(df_data)
                print(f"   ✅ 成功构建DataFrame: {df.shape}")
                print(f"   列名: {list(df.columns)}")

                # 添加symbol列
                df['symbol'] = symbol

                # 时间处理（如果有time字段）
                if 'time' in df.columns:
                    print(f"   原始时间数据类型: {df['time'].dtype}")
                    if df['time'].dtype in ['int64', 'float64']:
                        df['datetime'] = pd.to_datetime(df['time'], unit='ms')
                    else:
                        df['datetime'] = pd.to_datetime(df['time'])

                    # 设置时间索引
                    df.set_index('datetime', inplace=True)

                # 字段重命名（映射到标准名称）
                column_mapping = {
                    'time': 'original_time',
                    'open': 'open',
                    'high': 'high',
                    'low': 'low',
                    'close': 'close',
                    'volume': 'volume',
                    'amount': 'amount',
                    'preClose': 'pre_close',
                    'suspendFlag': 'suspend_flag'
                }

                # 应用映射
                available_columns = [col for col in column_mapping.keys() if col in df.columns]
                if available_columns:
                    df = df.rename(columns={col: column_mapping[col] for col in available_columns})

                return df
            else:
                print("   ⚠️ 数据为空或格式异常")
                return None
        else:
            print("   ❌ 返回数据格式异常")
            return None

    except Exception as e:
        print(f"   ❌ 数据获取失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def correct_get_tick_data(symbol='000001.SZ', start_date=None, end_date=None, count=1000):
    """修正后的Tick数据获取方法"""
    try:
        print(f"📈 获取 {symbol} Tick数据")

        # 构建参数
        params = {
            'stock_list': [symbol],
            'period': 'tick',
            'count': count
        }

        if start_date:
            params['start_time'] = start_date
        if end_date:
            params['end_time'] = end_date

        result = xtdata.get_market_data(**params)

        if not result:
            print("   ❌ API返回None")
            return None

        print(f"   字段: {list(result.keys())}")

        # 使用相同的修正逻辑
        if isinstance(result, dict) and len(result) > 0:
            first_field = list(result.keys())[0]
            first_data = result[first_field]

            if isinstance(first_data, np.ndarray) and len(first_data) > 0:
                # 构建DataFrame
                df_data = {}
                for field, data in result.items():
                    if isinstance(data, np.ndarray) and len(data) == len(first_data):
                        df_data[field] = data

                df = pd.DataFrame(df_data)
                print(f"   ✅ 成功构建Tick DataFrame: {df.shape}")

                # 添加symbol列
                df['symbol'] = symbol

                # 时间处理
                if 'time' in df.columns:
                    if df['time'].dtype in ['int64', 'float64']:
                        df['datetime'] = pd.to_datetime(df['time'], unit='ms')
                    else:
                        df['datetime'] = pd.to_datetime(df['time'])

                    df.set_index('datetime', inplace=True)

                # Tick数据字段映射
                tick_mapping = {
                    'time': 'original_time',
                    'lastPrice': 'price',
                    'volume': 'volume',
                    'amount': 'amount',
                    'askPrice1': 'ask_price_1',
                    'askVol1': 'ask_volume_1',
                    'bidPrice1': 'bid_price_1',
                    'bidVol1': 'bid_volume_1'
                }

                # 应用映射
                available_columns = [col for col in tick_mapping.keys() if col in df.columns]
                if available_columns:
                    df = df.rename(columns={col: tick_mapping[col] for col in available_columns})

                return df
            else:
                print("   ⚠️ Tick数据为空")
                return None
        else:
            print("   ❌ Tick数据格式异常")
            return None

    except Exception as e:
        print(f"   ❌ Tick数据获取失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def demonstrate_corrected_data():
    """演示修正后的数据获取"""
    print("\n" + "="*60)
    print("🚀 修正后的QMT数据获取演示")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    # 连接QMT
    try:
        xtdata.connect()
        print("✅ QMT连接成功")
    except Exception as e:
        print(f"⚠️ 连接状态: {e}")

    # 测试股票
    test_symbols = ['000001.SZ', '300344.SZ', '688031.SH']

    for symbol in test_symbols:
        print(f"\n{'='*40}")
        print(f"🔸 测试股票: {symbol}")
        print(f"{'='*40}")

        # 1. 获取K线数据
        print(f"\n📊 K线数据演示:")
        kline_df = correct_get_kline_data(
            symbol=symbol,
            period='1m',
            count=20
        )

        if kline_df is not None:
            print(f"\n✅ K线数据获取成功:")
            print(f"   数据形状: {kline_df.shape}")
            print(f"   列名: {list(kline_df.columns)}")
            print(f"   数据类型:\n{kline_df.dtypes}")
            print(f"   示例数据:\n{kline_df.head().to_string()}")

            # OHLCV统计
            if all(col in kline_df.columns for col in ['open', 'high', 'low', 'close']):
                print(f"\n📈 OHLCV统计:")
                print(f"   开盘价: {kline_df['open'].iloc[0]:.2f}")
                print(f"   最高价: {kline_df['high'].max():.2f}")
                print(f"   最低价: {kline_df['low'].min():.2f}")
                print(f"   收盘价: {kline_df['close'].iloc[-1]:.2f}")

                if 'volume' in kline_df.columns:
                    print(f"   总成交量: {kline_df['volume'].sum():,.0f}")

        # 2. 获取Tick数据
        print(f"\n📈 Tick数据演示:")
        tick_df = correct_get_tick_data(
            symbol=symbol,
            count=100
        )

        if tick_df is not None:
            print(f"\n✅ Tick数据获取成功:")
            print(f"   数据形状: {tick_df.shape}")
            print(f"   列名: {list(tick_df.columns)}")
            print(f"   示例数据:\n{tick_df.head().to_string()}")

            # Tick数据统计
            if 'price' in tick_df.columns:
                print(f"\n📊 Tick数据统计:")
                print(f"   价格范围: {tick_df['price'].min():.2f} - {tick_df['price'].max():.2f}")
                print(f"   平均价格: {tick_df['price'].mean():.2f}")

                if 'volume' in tick_df.columns:
                    print(f"   总成交量: {tick_df['volume'].sum():,.0f}")


def demonstrate_multi_frequency():
    """演示多频率数据获取"""
    print("\n" + "="*60)
    print("🔄 多频率数据演示")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    symbol = '300344.SZ'  # 使用创业板股票
    frequencies = ['1m', '5m', '15m', '30m']

    for freq in frequencies:
        print(f"\n🔸 {freq} 频率数据:")
        df = correct_get_kline_data(
            symbol=symbol,
            period=freq,
            count=10
        )

        if df is not None:
            print(f"   ✅ {df.shape} 条数据")
            if 'close' in df.columns:
                print(f"   📈 最新收盘价: {df['close'].iloc[-1]:.2f}")
        else:
            print(f"   ❌ 未获取到数据")


def main():
    """主演示函数"""
    print("🔍 QMT数据格式问题修正演示")
    print("基于第一性原理分析，正确处理QMT API数据结构")
    print("")

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        demonstrate_corrected_data()
        demonstrate_multi_frequency()

        print("\n" + "="*60)
        print("✅ 修正演示完成!")
        print("\n💡 关键发现:")
        print("   1. QMT返回{field: array}结构，不是{symbol: DataFrame}")
        print("   2. 需要将字段数组重新组合成DataFrame")
        print("   3. 股票列表只支持创业板和科创板（模拟环境）")
        print("   4. get_trading_date方法在当前版本中不存在")
        print("="*60)

    except Exception as e:
        print(f"❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()