#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试基于官方文档模式的数据获取
验证官方文档的API调用方式是否能获取到实际数据
"""

import sys
import os
import pandas as pd
from datetime import datetime

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

try:
    from xtquant import xtdata
    print("✓ xtquant模块导入成功")
except ImportError as e:
    print(f"✗ 无法导入xtquant模块: {e}")
    sys.exit(1)

def test_official_pattern():
    """测试官方文档模式"""
    print("="*60)
    print("测试官方文档的API调用模式")
    print("="*60)

    # 1. 连接
    print("\n1. 连接QMT...")
    try:
        result = xtdata.connect()
        if result:
            print("✓ QMT连接成功")
        else:
            print("✗ QMT连接失败")
            return
    except Exception as e:
        print(f"✗ 连接异常: {e}")
        return

    # 2. 选择测试股票
    test_stocks = ["000001.SZ", "600000.SH", "000002.SZ"]
    period = '1d'

    print(f"\n2. 测试股票: {test_stocks}")
    print(f"   时间周期: {period}")

    # 3. 使用官方文档模式获取数据
    print("\n3. 使用官方文档模式获取数据...")

    for i, stock in enumerate(test_stocks, 1):
        print(f"\n[{i}/{len(test_stocks)}] 测试股票: {stock}")

        try:
            # Step 1: 下载历史数据（官方示例）
            print(f"  步骤1: 下载历史数据...")
            xtdata.download_history_data(
                stock,
                period=period,
                start_time='20241201',  # 最近的数据
                end_time='20241209',
                incrementally=False
            )
            print(f"  ✓ 历史数据下载完成")

            # Step 2: 获取数据（官方示例）
            print(f"  步骤2: 获取数据...")
            data = xtdata.get_market_data(
                field_list=['close', 'open', 'high', 'low', 'volume'],
                stock_list=[stock],
                period=period,
                start_time='20241201',
                end_time='20241209',
                dividend_type='none'
            )

            if data and stock in data:
                df = data[stock]
                print(f"  ✓ 数据获取成功")
                print(f"    数据形状: {df.shape}")

                if not df.empty:
                    print(f"    日期范围: {df.index[0]} 到 {df.index[-1]}")
                    print(f"    列名: {list(df.columns)}")
                    print(f"    最新收盘价: {df['close'].iloc[-1] if 'close' in df.columns else 'N/A'}")

                    # 保存测试数据
                    output_dir = os.path.join(os.getcwd(), "test_official_pattern_data")
                    os.makedirs(output_dir, exist_ok=True)

                    filename = f"{stock.replace('.', '_')}_official_pattern.csv"
                    filepath = os.path.join(output_dir, filename)
                    df.to_csv(filepath)
                    print(f"    ✓ 数据已保存到: {filename}")
                else:
                    print(f"  ⚠ 数据为空")
            else:
                print(f"  ✗ 数据获取失败")

        except Exception as e:
            print(f"  ✗ 测试失败: {e}")
            import traceback
            traceback.print_exc()

    # 4. 尝试获取最近的数据（使用count参数）
    print(f"\n4. 尝试使用count参数获取最近数据...")

    test_stock = test_stocks[0]
    try:
        # 使用count参数获取最近数据
        data = xtdata.get_market_data_ex(
            field_list=['close', 'volume'],
            stock_list=[test_stock],
            period=period,
            count=10  # 最近10条数据
        )

        if data and test_stock in data:
            df = data[test_stock]
            print(f"✓ count模式数据获取成功")
            print(f"  数据形状: {df.shape}")
            if not df.empty:
                print(f"  日期范围: {df.index[0]} 到 {df.index[-1]}")

                # 保存count模式数据
                output_dir = os.path.join(os.getcwd(), "test_official_pattern_data")
                os.makedirs(output_dir, exist_ok=True)

                filename = f"{test_stock.replace('.', '_')}_count_mode.csv"
                filepath = os.path.join(output_dir, filename)
                df.to_csv(filepath)
                print(f"  ✓ count模式数据已保存到: {filename}")
            else:
                print(f"  ⚠ count模式数据为空")
        else:
            print(f"  ✗ count模式数据获取失败")

    except Exception as e:
        print(f"  ✗ count模式测试失败: {e}")

    print("\n" + "="*60)
    print("官方文档模式测试完成")
    print("\n结论:")
    print("1. 检查test_official_pattern_data目录中的CSV文件")
    print("2. 如果有数据，说明官方文档模式工作正常")
    print("3. 如果数据为空，可能是账户权限或数据可用性问题")

if __name__ == "__main__":
    test_official_pattern()