#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT正确数据解析器
基于发现的真实数据结构：{field: DataFrame(index=[symbol])}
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


def parse_qmt_data_structure(result, symbols=None):
    """正确解析QMT数据结构"""
    """
    QMT返回的结构:
    {
        'time': DataFrame(index=[symbol1, symbol2, ...]),
        'open': DataFrame(index=[symbol1, symbol2, ...]),
        'high': DataFrame(index=[symbol1, symbol2, ...]),
        ...
    }
    """
    if not result or not isinstance(result, dict):
        return None

    print(f"🔍 解析QMT数据结构:")
    print(f"   字段: {list(result.keys())}")

    # 获取所有股票代码
    all_symbols = set()
    for field, data in result.items():
        if isinstance(data, pd.DataFrame):
            symbols_in_field = set(data.index.tolist())
            all_symbols.update(symbols_in_field)
            print(f"   {field}: 股票索引 {list(symbols_in_field)}")

    print(f"   发现股票: {list(all_symbols)}")

    if not all_symbols:
        print("   ❌ 未发现股票代码")
        return None

    # 如果指定了股票，只处理指定的
    if symbols:
        all_symbols = all_symbols.intersection(set(symbols))

    # 为每个股票构建数据
    stock_data = {}
    for symbol in all_symbols:
        stock_rows = []
        timestamps = []

        # 获取时间数据（如果存在）
        if 'time' in result:
            time_df = result['time']
            if symbol in time_df.index:
                time_data = time_df.loc[symbol]
                if hasattr(time_data, '__iter__') and not isinstance(time_data, str):
                    timestamps = list(time_data)
                else:
                    timestamps = [time_data]

        # 获取其他字段数据
        stock_record = {'symbol': symbol}
        for field, data in result.items():
            if field == 'time':
                continue

            if isinstance(data, pd.DataFrame) and symbol in data.index:
                field_data = data.loc[symbol]
                if hasattr(field_data, '__iter__') and not isinstance(field_data, str):
                    stock_record[field] = list(field_data)
                else:
                    stock_record[field] = [field_data]

        # 如果有时间戳，创建多行数据
        if timestamps and len(timestamps) > 1:
            for i, timestamp in enumerate(timestamps):
                row = {'symbol': symbol, 'datetime': timestamp}
                for field in stock_record:
                    if field == 'symbol':
                        continue
                    if field in stock_record and i < len(stock_record[field]):
                        row[field] = stock_record[field][i]
                stock_rows.append(row)
        else:
            # 单行数据
            row = {'symbol': symbol}
            if timestamps:
                row['datetime'] = timestamps[0]
            for field in stock_record:
                if field != 'symbol':
                    row[field] = stock_record[field][0] if stock_record[field] else None
            stock_rows.append(row)

        if stock_rows:
            df = pd.DataFrame(stock_rows)
            stock_data[symbol] = df
            print(f"   ✅ {symbol}: {df.shape}")
        else:
            print(f"   ❌ {symbol}: 无数据")

    return stock_data


def test_data_parsing():
    """测试数据解析"""
    print("\n" + "="*60)
    print("🔧 测试QMT数据解析")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 连接
        xtdata.connect()
        print("✅ QMT连接成功")

        # 获取测试数据
        test_symbol = '000001.SZ'
        print(f"\n📊 获取 {test_symbol} 测试数据...")

        result = xtdata.get_market_data(
            stock_list=[test_symbol],
            period='1d',
            count=5
        )

        if result:
            print(f"原始数据类型: {type(result)}")
            print(f"原始数据字段: {list(result.keys())}")

            # 解析数据
            parsed_data = parse_qmt_data_structure(result, [test_symbol])

            if parsed_data and test_symbol in parsed_data:
                df = parsed_data[test_symbol]
                print(f"\n✅ 解析成功:")
                print(f"   形状: {df.shape}")
                print(f"   列名: {list(df.columns)}")
                print(f"   数据:\n{df.to_string()}")

                # 保存解析后的数据
                filename = f"parsed_{test_symbol}_data.csv"
                df.to_csv(filename, index=False)
                print(f"   💾 已保存到: {filename}")
            else:
                print(f"❌ 解析失败")
        else:
            print("❌ 未获取到数据")

    except Exception as e:
        print(f"❌ 数据解析测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_multi_symbol_parsing():
    """测试多股票数据解析"""
    print("\n" + "="*60)
    print("🔧 测试多股票数据解析")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        test_symbols = ['000001.SZ', '600036.SH', '300001.SZ']
        print(f"测试股票: {test_symbols}")

        result = xtdata.get_market_data(
            stock_list=test_symbols,
            period='1d',
            count=3
        )

        if result:
            # 解析多股票数据
            parsed_data = parse_qmt_data_structure(result, test_symbols)

            if parsed_data:
                print(f"\n✅ 多股票解析成功:")
                all_data = []

                for symbol, df in parsed_data.items():
                    print(f"   {symbol}: {df.shape}")
                    if not df.empty:
                        print(f"      示例: {df.iloc[0].to_dict()}")
                        all_data.append(df)

                if all_data:
                    # 合并所有数据
                    combined_df = pd.concat(all_data, ignore_index=True)
                    print(f"\n📊 合并数据: {combined_df.shape}")
                    print(f"   列名: {list(combined_df.columns)}")
                    print(f"   股票数量: {combined_df['symbol'].nunique()}")
                    print(f"   示例数据:\n{combined_df.head().to_string()}")

                    # 保存合并数据
                    filename = "combined_multi_symbol_data.csv"
                    combined_df.to_csv(filename, index=False)
                    print(f"   💾 已保存到: {filename}")
            else:
                print("❌ 多股票解析失败")
        else:
            print("❌ 未获取到多股票数据")

    except Exception as e:
        print(f"❌ 多股票解析失败: {e}")
        import traceback
        traceback.print_exc()


def test_different_frequencies():
    """测试不同频率的数据解析"""
    print("\n" + "="*60)
    print("🔄 测试不同频率数据解析")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        test_symbol = '000001.SZ'
        frequencies = ['1d', '1h', '30m', '15m', '5m', '1m']

        for freq in frequencies:
            print(f"\n🔸 测试 {freq} 频率:")
            try:
                result = xtdata.get_market_data(
                    stock_list=[test_symbol],
                    period=freq,
                    count=10
                )

                if result:
                    parsed_data = parse_qmt_data_structure(result, [test_symbol])

                    if parsed_data and test_symbol in parsed_data:
                        df = parsed_data[test_symbol]
                        print(f"   ✅ {freq}: {df.shape}")
                        if not df.empty:
                            print(f"      时间范围: {df.iloc[0].get('datetime', 'N/A')} - {df.iloc[-1].get('datetime', 'N/A')}")
                    else:
                        print(f"   ❌ {freq}: 解析失败")
                else:
                    print(f"   ❌ {freq}: 无数据返回")

            except Exception as e:
                print(f"   ❌ {freq}: 失败 - {e}")

    except Exception as e:
        print(f"❌ 频率测试失败: {e}")
        import traceback
        traceback.print_exc()


def main():
    """主函数"""
    print("🔍 QMT正确数据解析器")
    print("基于发现的实际数据结构解析数据")
    print("")

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        test_data_parsing()
        test_multi_symbol_parsing()
        test_different_frequencies()

        print("\n" + "="*60)
        print("✅ 数据解析测试完成")
        print("基于正确的数据结构解析QMT数据")
        print("="*60)

    except Exception as e:
        print(f"❌ 解析测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()