#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT数据状态诊断脚本
详细检查数据下载和获取的具体情况
"""

from xtquant import xtdata
import pandas as pd
import time

def diagnose_qmt_data():
    """诊断QMT数据状态"""
    print("="*60)
    print("QMT数据状态详细诊断")
    print("="*60)

    # 1. 连接QMT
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

    # 2. 测试股票和数据获取
    test_stocks = ["000001.SZ", "600519.SH", "000002.SZ"]
    period = "1d"
    start_date = "20241201"
    end_date = "20241210"

    print(f"\n2. 测试数据获取...")
    print(f"测试股票: {test_stocks}")
    print(f"时间范围: {start_date} - {end_date}")
    print(f"数据周期: {period}")

    # 3. 逐步诊断每只股票
    for stock in test_stocks:
        print(f"\n{'='*20} 诊断股票: {stock} {'='*20}")

        # Step 1: 尝试下载历史数据
        print(f"步骤1: 下载历史数据...")
        try:
            xtdata.download_history_data(stock, period, start_date, end_date)
            print(f"✓ 历史数据下载命令执行完成")
        except Exception as e:
            print(f"✗ 历史数据下载失败: {e}")
            continue

        # Step 2: 尝试获取数据（不同方式）
        print(f"步骤2: 获取数据测试...")

        # 方式1: get_market_data_ex - 使用start_time/end_time
        print(f"  方式1: get_market_data_ex (时间范围)...")
        try:
            data1 = xtdata.get_market_data_ex(
                field_list=['close', 'open', 'high', 'low', 'volume'],
                stock_list=[stock],
                period=period,
                start_time=start_date,
                end_time=end_date
            )

            if stock in data1:
                df1 = data1[stock]
                print(f"    ✓ 方式1成功 - 数据形状: {df1.shape}")
                if not df1.empty:
                    print(f"      日期范围: {df1.index[0]} 到 {df1.index[-1]}")
                    print(f"      最新数据: {df1.iloc[-1].to_dict()}")
                else:
                    print(f"      ⚠ 数据为空")
            else:
                print(f"    ✗ 方式1失败 - 股票不在返回数据中")
        except Exception as e:
            print(f"    ✗ 方式1异常: {e}")

        # 方式2: get_market_data_ex - 使用count
        print(f"  方式2: get_market_data_ex (count=10)...")
        try:
            data2 = xtdata.get_market_data_ex(
                field_list=['close', 'volume'],
                stock_list=[stock],
                period=period,
                count=10
            )

            if stock in data2:
                df2 = data2[stock]
                print(f"    ✓ 方式2成功 - 数据形状: {df2.shape}")
                if not df2.empty:
                    print(f"      日期范围: {df2.index[0]} 到 {df2.index[-1]}")
                    print(f"      最新数据: {df2.iloc[-1].to_dict()}")
                else:
                    print(f"      ⚠ 数据为空")
            else:
                print(f"    ✗ 方式2失败 - 股票不在返回数据中")
        except Exception as e:
            print(f"    ✗ 方式2异常: {e}")

        # 方式3: get_market_data (官方文档方式)
        print(f"  方式3: get_market_data (官方文档方式)...")
        try:
            data3 = xtdata.get_market_data(
                field_list=['close', 'volume'],
                stock_list=[stock],
                period=period,
                start_time=start_date,
                end_time=end_date,
                dividend_type='none'
            )

            if stock in data3:
                df3 = data3[stock]
                print(f"    ✓ 方式3成功 - 数据形状: {df3.shape}")
                if not df3.empty:
                    print(f"      日期范围: {df3.index[0]} 到 {df3.index[-1]}")
                    print(f"      最新数据: {df3.iloc[-1].to_dict()}")
                else:
                    print(f"      ⚠ 数据为空")
            else:
                print(f"    ✗ 方式3失败 - 股票不在返回数据中")
        except Exception as e:
            print(f"    ✗ 方式3异常: {e}")

        # Step 3: 尝试订阅并获取实时数据
        print(f"步骤3: 测试实时数据订阅...")
        try:
            xtdata.subscribe_quote(stock, period=period)
            time.sleep(1)  # 等待订阅

            # 获取全推数据
            tick_data = xtdata.get_full_tick([stock])
            if tick_data and stock in tick_data:
                print(f"✓ 实时数据获取成功")
                print(f"  最新价: {tick_data[stock].get('lastPrice', 'N/A')}")
                print(f"  数据内容: {tick_data[stock]}")
            else:
                print(f"⚠ 实时数据为空")
        except Exception as e:
            print(f"✗ 实时数据获取失败: {e}")

    # 4. 检查QMT数据目录
    print(f"\n4. 检查QMT数据目录...")
    try:
        if hasattr(xtdata, 'data_dir'):
            data_dir = xtdata.data_dir
            print(f"QMT数据目录: {data_dir}")
        else:
            print("无法获取QMT数据目录")
    except Exception as e:
        print(f"检查数据目录失败: {e}")

    # 5. 总结诊断结果
    print(f"\n{'='*60}")
    print("诊断总结")
    print(f"{'='*60}")

    print("\n可能的问题:")
    print("1. 模拟账户数据权限有限")
    print("2. 需要在QMT客户端手动下载数据")
    print("3. 非交易时间实时数据不可用")
    print("4. 特定时间范围可能没有数据")

    print("\n建议解决方案:")
    print("1. 在QMT客户端手动下载历史数据")
    print("2. 申请正式交易账户")
    print("3. 检查QMT客户端的数据下载设置")
    print("4. 在交易时间测试实时数据")

if __name__ == "__main__":
    diagnose_qmt_data()