#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT实际数据下载测试
不管环境类型，直接尝试下载数据看看结果
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import time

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


def actual_download_kline_data():
    """实际下载K线数据测试"""
    print("\n" + "="*60)
    print("📊 实际K线数据下载测试")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    # 确保连接
    try:
        xtdata.connect()
        print("✅ QMT连接成功")
    except:
        print("⚠️ 连接状态未知，继续尝试")

    # 测试不同的股票和时间范围
    test_cases = [
        {
            'name': '平安银行 - 最近1天',
            'symbol': '000001.SZ',
            'period': '1m',
            'start_time': (datetime.now() - timedelta(days=1)).strftime('%Y%m%d'),
            'end_time': datetime.now().strftime('%Y%m%d'),
            'count': 100
        },
        {
            'name': '平安银行 - 最近1小时',
            'symbol': '000001.SZ',
            'period': '1m',
            'start_time': datetime.now().strftime('%Y%m%d'),
            'end_time': datetime.now().strftime('%Y%m%d'),
            'count': 60
        },
        {
            'name': '招商银行 - 日线数据',
            'symbol': '600036.SH',
            'period': '1d',
            'count': 30
        },
        {
            'name': '特锐德 - 5分钟数据',
            'symbol': '300001.SZ',
            'period': '5m',
            'count': 50
        }
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🔸 测试 {i}: {test_case['name']}")
        print(f"   股票: {test_case['symbol']}")
        print(f"   周期: {test_case['period']}")

        # 构建参数
        params = {
            'stock_list': [test_case['symbol']],
            'period': test_case['period'],
            'count': test_case.get('count', 100)
        }

        if 'start_time' in test_case:
            params['start_time'] = test_case['start_time']
        if 'end_time' in test_case:
            params['end_time'] = test_case['end_time']

        print(f"   参数: {params}")

        try:
            # 调用API
            print(f"   正在下载...")
            start_time = time.time()

            result = xtdata.get_market_data(**params)

            elapsed = time.time() - start_time
            print(f"   耗时: {elapsed:.2f}秒")

            if result is None:
                print(f"   ❌ 返回None")
                continue

            print(f"   返回类型: {type(result)}")

            if isinstance(result, dict):
                print(f"   字段: {list(result.keys())}")

                if len(result) == 0:
                    print(f"   ❌ 空字典")
                    continue

                # 检查第一个字段
                first_field = list(result.keys())[0]
                first_data = result[first_field]

                print(f"   {first_field} 类型: {type(first_data)}")
                print(f"   {first_field} 形状: {getattr(first_data, 'shape', '无shape')}")

                # 处理数据
                if isinstance(first_data, pd.DataFrame):
                    df = first_data
                    print(f"   ✅ 直接返回DataFrame: {df.shape}")

                    if not df.empty:
                        print(f"   列名: {list(df.columns)}")
                        print(f"   示例数据:\n{df.head().to_string()}")

                        # 保存数据
                        filename = f"kline_{test_case['symbol']}_{test_case['period']}.csv"
                        df.to_csv(filename, index=False)
                        print(f"   💾 数据已保存到: {filename}")

                elif isinstance(first_data, np.ndarray):
                    print(f"   ✅ 返回numpy数组: {first_data.shape}")

                    if first_data.size > 0:
                        # 重构DataFrame
                        df_data = {}
                        for field, data in result.items():
                            if isinstance(data, np.ndarray) and data.shape == first_data.shape:
                                df_data[field] = data

                        if df_data:
                            df = pd.DataFrame(df_data)
                            print(f"   重构DataFrame: {df.shape}")
                            print(f"   列名: {list(df.columns)}")
                            print(f"   示例数据:\n{df.head().to_string()}")

                            # 保存数据
                            filename = f"kline_{test_case['symbol']}_{test_case['period']}.csv"
                            df.to_csv(filename, index=False)
                            print(f"   💾 数据已保存到: {filename}")
                        else:
                            print(f"   ❌ 无法重构DataFrame")
                    else:
                        print(f"   ⚠️ 空数组")
                else:
                    print(f"   ⚠️ 未知数据类型: {type(first_data)}")
            else:
                print(f"   ❌ 返回了意外的类型: {type(result)}")

        except Exception as e:
            print(f"   ❌ 下载失败: {e}")
            import traceback
            traceback.print_exc()

        print(f"   {'='*50}")


def actual_download_tick_data():
    """实际下载Tick数据测试"""
    print("\n" + "="*60)
    print("📈 实际Tick数据下载测试")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    # 测试tick数据
    test_cases = [
        {
            'name': '平安银行 - 最近Tick',
            'symbol': '000001.SZ',
            'count': 200
        },
        {
            'name': '招商银行 - 最近Tick',
            'symbol': '600036.SH',
            'count': 100
        }
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🔸 Tick测试 {i}: {test_case['name']}")

        try:
            print(f"   正在下载Tick数据...")
            start_time = time.time()

            result = xtdata.get_market_data(
                stock_list=[test_case['symbol']],
                period='tick',
                count=test_case['count']
            )

            elapsed = time.time() - start_time
            print(f"   耗时: {elapsed:.2f}秒")

            if result is None:
                print(f"   ❌ 返回None")
                continue

            print(f"   返回类型: {type(result)}")

            if isinstance(result, dict):
                print(f"   字段: {list(result.keys())}")

                # tick数据通常是{symbol: array}格式
                symbol = test_case['symbol']
                if symbol in result:
                    tick_data = result[symbol]
                    print(f"   {symbol} Tick数据类型: {type(tick_data)}")
                    print(f"   {symbol} Tick数据形状: {getattr(tick_data, 'shape', '无shape')}")

                    if isinstance(tick_data, np.ndarray):
                        if tick_data.size > 0:
                            print(f"   ✅ Tick数据: {tick_data.shape}")

                            # 尝试理解数据结构
                            if tick_data.ndim == 2:
                                print(f"   Tick数据维度: {tick_data.shape}")
                                print(f"   第一行示例: {tick_data[0]}")

                                # 保存原始数据
                                filename = f"tick_{test_case['symbol']}_raw.csv"
                                pd.DataFrame(tick_data).to_csv(filename, index=False)
                                print(f"   💾 原始Tick数据已保存到: {filename}")
                            else:
                                print(f"   Tick数据形状: {tick_data.shape}")
                                print(f"   Tick数据示例: {tick_data[:5] if len(tick_data) > 0 else '空'}")
                        else:
                            print(f"   ⚠️ Tick数据为空")
                    else:
                        print(f"   ⚠️ Tick数据不是数组类型: {type(tick_data)}")
                else:
                    print(f"   ❌ 未找到{symbol}的数据")
            else:
                print(f"   ❌ 返回了意外的类型: {type(result)}")

        except Exception as e:
            print(f"   ❌ Tick下载失败: {e}")
            import traceback
            traceback.print_exc()

        print(f"   {'='*50}")


def test_data_quality():
    """测试数据质量"""
    print("\n" + "="*60)
    print("🔍 数据质量测试")
    print("="*60)

    # 查看当前目录下是否有下载的数据文件
    current_dir = Path('.')
    csv_files = list(current_dir.glob("*.csv"))

    if csv_files:
        print(f"📁 找到 {len(csv_files)} 个CSV文件:")
        for file in csv_files:
            print(f"   {file.name}")
            try:
                df = pd.read_csv(file)
                print(f"      形状: {df.shape}")
                print(f"      列名: {list(df.columns)}")
                if not df.empty:
                    print(f"      数据范围:")
                    for col in df.select_dtypes(include=[np.number]).columns:
                        print(f"        {col}: {df[col].min():.4f} - {df[col].max():.4f}")
                print(f"      文件大小: {file.stat().st_size / 1024:.1f} KB")
            except Exception as e:
                print(f"      读取失败: {e}")
            print("")
    else:
        print("📁 未找到CSV数据文件")


def main():
    """主测试函数"""
    print("🚀 QMT实际数据下载测试")
    print("不管环境类型，直接尝试下载")
    print("")

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 实际下载测试
        actual_download_kline_data()
        actual_download_tick_data()

        # 数据质量测试
        test_data_quality()

        print("\n" + "="*60)
        print("✅ 实际下载测试完成")
        print("请查看下载的CSV文件以验证数据内容")
        print("="*60)

    except Exception as e:
        print(f"❌ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()