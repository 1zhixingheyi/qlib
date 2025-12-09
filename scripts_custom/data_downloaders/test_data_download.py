#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试QMT数据下载并打印结果
尝试下载和保存一些数据
"""

from xtquant import xtdata
import pandas as pd
import os
import time
from datetime import datetime

def test_data_download_and_save():
    """测试数据下载并保存"""
    print("="*60)
    print("QMT数据下载测试")
    print("="*60)

    # 1. 连接QMT
    try:
        result = xtdata.connect()
        if result:
            print("✓ QMT连接成功")
        else:
            print("✗ QMT连接失败")
            return
    except Exception as e:
        print(f"✗ QMT连接异常: {e}")
        return

    # 2. 测试股票
    test_stocks = ["000001.SZ", "600000.SH"]
    period = "1d"
    start_time = "20241201"
    end_time = "20241209"

    print(f"\n测试参数:")
    print(f"  股票: {test_stocks}")
    print(f"  周期: {period}")
    print(f"  时间范围: {start_time} - {end_time}")

    # 3. 尝试不同的下载和获取方法
    print(f"\n" + "="*50)
    print("方法1: 下载历史数据后获取")
    print("="*50)

    for stock in test_stocks:
        print(f"\n测试股票: {stock}")

        try:
            # 下载历史数据
            print(f"  步骤1: 下载历史数据...")
            xtdata.download_history_data(
                stock,
                period=period,
                start_time=start_time,
                end_time=end_time,
                incrementally=True
            )
            print(f"  ✓ 下载命令完成")

            # 等待一下
            time.sleep(1)

            # 获取数据
            print(f"  步骤2: 获取数据...")
            data = xtdata.get_market_data_ex(
                field_list=['close', 'open', 'high', 'low', 'volume'],
                stock_list=[stock],
                period=period,
                start_time=start_time,
                end_time=end_time
            )

            if data and stock in data:
                df = data[stock]
                print(f"  ✓ 数据获取成功")
                print(f"    数据形状: {df.shape}")

                if not df.empty:
                    print(f"    📊 数据不为空！")
                    print(f"    时间范围: {df.index[0]} 到 {df.index[-1]}")
                    print(f"    最新收盘价: {df['close'].iloc[-1]}")
                    print(f"    最新成交量: {df['volume'].iloc[-1]}")

                    # 保存数据
                    output_dir = "test_downloaded_data"
                    os.makedirs(output_dir, exist_ok=True)
                    filename = f"{stock.replace('.', '_')}_{period}_test.csv"
                    filepath = os.path.join(output_dir, filename)

                    df.to_csv(filepath, encoding='utf-8')
                    print(f"    💾 数据已保存到: {filepath}")

                    # 打印数据详情
                    print(f"    📋 数据详情:")
                    print(df.tail(3))

                else:
                    print(f"    ⚠️ 数据为空")

            else:
                print(f"    ✗ 数据获取失败")

        except Exception as e:
            print(f"    ❌ 异常: {e}")

    # 4. 尝试获取最近数据
    print(f"\n" + "="*50)
    print("方法2: 获取最近数据")
    print("="*50)

    for stock in test_stocks:
        print(f"\n测试股票: {stock}")

        try:
            # 订阅行情
            print(f"  订阅行情...")
            xtdata.subscribe_quote(stock, period=period)
            time.sleep(1)

            # 获取最新数据
            data = xtdata.get_market_data_ex(
                field_list=['close', 'volume'],
                stock_list=[stock],
                period=period,
                count=3
            )

            if data and stock in data:
                df = data[stock]
                print(f"  ✓ 最新数据获取成功")
                print(f"    数据形状: {df.shape}")

                if not df.empty:
                    print(f"    📊 最新数据不为空！")
                    print(f"    最新数据:")
                    print(df)

                    # 保存最新数据
                    output_dir = "test_downloaded_data"
                    filename = f"{stock.replace('.', '_')}_{period}_latest.csv"
                    filepath = os.path.join(output_dir, filename)

                    df.to_csv(filepath, encoding='utf-8')
                    print(f"    💾 最新数据已保存到: {filepath}")

                else:
                    print(f"    ⚠️ 最新数据为空")

            else:
                print(f"    ✗ 最新数据获取失败")

        except Exception as e:
            print(f"    ❌ 异常: {e}")

    # 5. 检查QMT数据目录中的文件
    print(f"\n" + "="*50)
    print("检查QMT原始数据目录")
    print("="*50)

    qmt_data_dir = r"D:\国金QMT交易端模拟\datadir"
    print(f"QMT数据目录: {qmt_data_dir}")

    for market in ['SH', 'SZ']:
        market_dir = os.path.join(qmt_data_dir, market, '0')
        print(f"\n{market} 0目录:")
        if os.path.exists(market_dir):
            files = [f for f in os.listdir(market_dir) if f.endswith('.DAT')]
            print(f"  文件数量: {len(files)}")
            if files:
                print(f"  文件示例: {files[:3]}")
                for file in files[:2]:
                    file_path = os.path.join(market_dir, file)
                    file_size = os.path.getsize(file_path)
                    print(f"    {file}: {file_size} bytes")

                    if file_size > 0:
                        print(f"      ⚠️ 文件有数据！")
                    else:
                        print(f"      ⚠️ 文件为空")
        else:
            print("  目录不存在")

    print(f"\n" + "="*60)
    print("测试完成")
    print("="*60)

if __name__ == "__main__":
    test_data_download_and_save()