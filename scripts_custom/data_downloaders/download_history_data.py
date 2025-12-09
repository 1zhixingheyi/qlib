#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
批量下载QMT历史数据
根据官方文档，需要先下载历史数据到本地，然后才能获取
"""

import os
import sys
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

try:
    from xtquant import xtdata
except ImportError:
    print("错误：无法导入xtquant模块")
    exit(1)

def download_history_data():
    """下载历史数据"""
    print("="*60)
    print("QMT历史数据批量下载")
    print("="*60)

    # 1. 连接QMT
    print("1. 连接QMT...")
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

    # 2. 获取股票列表
    print("\n2. 获取股票列表...")
    try:
        # 获取部分上证A股进行测试
        all_stocks = xtdata.get_stock_list_in_sector("上证A股")
        # 只取前10只股票进行测试
        test_stocks = all_stocks[:10]
        print(f"✓ 获取{len(all_stocks)}只上证A股，测试前{len(test_stocks)}只")
    except Exception as e:
        print(f"✗ 获取股票列表失败: {e}")
        return

    # 3. 下载历史数据
    print("\n3. 开始下载历史数据...")
    period = "1d"

    for i, stock in enumerate(test_stocks):
        try:
            print(f"  [{i+1}/{len(test_stocks)}] 下载 {stock} 历史数据...")

            # 下载历史数据
            # 根据官方文档，使用incrementally=True进行增量下载
            xtdata.download_history_data(
                stock,
                period=period,
                start_time='20240101',  # 从2024年开始
                incrementally=True
            )

            print(f"    ✓ {stock} 下载完成")

            # 短暂延迟，避免请求过快
            time.sleep(0.5)

        except Exception as e:
            print(f"    ✗ {stock} 下载失败: {e}")

    # 4. 测试数据获取
    print("\n4. 测试数据获取...")
    test_stock = test_stocks[0]

    try:
        # 获取下载后的数据
        data = xtdata.get_market_data_ex(
            field_list=['close', 'volume', 'open', 'high', 'low'],
            stock_list=[test_stock],
            period=period,
            count=5  # 获取最近5天
        )

        if data and test_stock in data:
            df = data[test_stock]
            print(f"✓ {test_stock} 数据获取成功")
            print(f"  数据形状: {df.shape}")
            if not df.empty:
                print(f"  日期范围: {df.index[0]} 到 {df.index[-1]}")
                print(f"  最新收盘价: {df['close'].iloc[-1]}")
            else:
                print(f"  数据为空")
        else:
            print(f"✗ {test_stock} 数据获取失败")

    except Exception as e:
        print(f"✗ 测试数据获取失败: {e}")

    # 5. 获取更多时间范围的数据
    print("\n5. 尝试获取更长时间范围的数据...")

    try:
        # 尝试获取更多数据
        data = xtdata.get_market_data_ex(
            field_list=['close'],
            stock_list=[test_stock],
            period=period,
            start_time='20240101',
            end_time='20241209'
        )

        if data and test_stock in data:
            df = data[test_stock]
            print(f"✓ {test_stock} 长期数据获取成功")
            print(f"  数据形状: {df.shape}")
            if not df.empty:
                print(f"  日期范围: {df.index[0]} 到 {df.index[-1]}")

                # 保存测试数据
                save_dir = os.path.join(os.getcwd(), "downloaded_data")
                os.makedirs(save_dir, exist_ok=True)

                save_file = os.path.join(save_dir, f"{test_stock.replace('.', '_')}_1d.csv")
                df.to_csv(save_file)
                print(f"  ✓ 数据已保存到: {save_file}")
            else:
                print(f"  数据仍为空")

    except Exception as e:
        print(f"✗ 获取长期数据失败: {e}")

    print("\n" + "="*60)
    print("下载完成！")
    print("\n注意:")
    print("1. 如果数据仍为空，可能需要在QMT客户端中手动下载数据")
    print("2. 进入QMT客户端 -> 下载管理 -> 选择股票和时间范围下载")
    print("3. 确保登录账户有相应的数据权限")

if __name__ == "__main__":
    download_history_data()