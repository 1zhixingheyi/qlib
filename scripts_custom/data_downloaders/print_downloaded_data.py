#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
打印已下载的QMT数据
检查并显示所有下载的数据文件内容
"""

import os
import pandas as pd
from pathlib import Path
import glob

def print_downloaded_data():
    """打印已下载的数据"""
    print("="*60)
    print("QMT已下载数据检查")
    print("="*60)

    # 检查的数据目录
    data_dirs = [
        "qmt_data",
        "qmt_data_v2",
        "qmt_data_v3",
        "qmt_data_v4",
        "test_data",
        "official_example_data"
    ]

    for data_dir in data_dirs:
        print(f"\n📁 检查目录: {data_dir}")
        print("-" * 40)

        if not os.path.exists(data_dir):
            print("❌ 目录不存在")
            continue

        # 查找所有CSV文件
        csv_files = []
        for root, dirs, files in os.walk(data_dir):
            for file in files:
                if file.endswith('.csv'):
                    csv_files.append(os.path.join(root, file))

        if not csv_files:
            print("⚠️ 没有找到CSV数据文件")
            continue

        print(f"✓ 找到 {len(csv_files)} 个CSV文件")

        # 检查每个文件
        for csv_file in csv_files:
            try:
                relative_path = os.path.relpath(csv_file, data_dir)
                print(f"\n📄 文件: {relative_path}")

                # 读取CSV文件
                df = pd.read_csv(csv_file)

                if df.empty:
                    print("  ⚠️ 数据为空，只有表头")
                    if len(df.columns) > 0:
                        print(f"  📋 表头: {list(df.columns)}")
                else:
                    print(f"  ✅ 数据形状: {df.shape}")
                    print(f"  📋 列名: {list(df.columns)}")

                    if not df.empty:
                        print(f"  📅 时间范围: {df.index[0]} 到 {df.index[-1]}")

                        # 显示前几行和后几行
                        if len(df) > 0:
                            print(f"  🔢 总行数: {len(df)}")

                            # 显示最新的几行数据
                            print(f"  📊 最新数据（后3行）:")
                            print(df.tail(3).to_string())

                            # 如果是股票数据，显示最新价格
                            if 'close' in df.columns and not df['close'].empty:
                                latest_close = df['close'].iloc[-1]
                                print(f"  💰 最新收盘价: {latest_close}")

                            if 'volume' in df.columns and not df['volume'].empty:
                                latest_volume = df['volume'].iloc[-1]
                                print(f"  📈 最新成交量: {latest_volume}")

            except Exception as e:
                print(f"  ❌ 读取文件失败: {e}")

    # 检查QMT原始数据目录
    print(f"\n📁 检查QMT原始数据目录")
    print("-" * 40)

    qmt_data_dir = r"D:\国金QMT交易端模拟\datadir"
    if os.path.exists(qmt_data_dir):
        print(f"✓ QMT数据目录存在: {qmt_data_dir}")

        # 检查SH和SZ目录
        sh_dir = os.path.join(qmt_data_dir, "SH")
        sz_dir = os.path.join(qmt_data_dir, "SZ")

        print(f"\n📊 上海股票数据目录:")
        if os.path.exists(sh_dir):
            sh_subdirs = [d for d in os.listdir(sh_dir) if os.path.isdir(os.path.join(sh_dir, d))]
            print(f"  ✓ 找到 {len(sh_subdirs)} 个子目录: {sh_subdirs[:5]}")

            # 检查0目录下的文件
            sh_0_dir = os.path.join(sh_dir, "0")
            if os.path.exists(sh_0_dir):
                sh_files = [f for f in os.listdir(sh_0_dir) if f.endswith('.DAT')]
                print(f"  ✓ 0目录下有 {len(sh_files)} 个DAT文件: {sh_files[:5]}")
        else:
            print("  ❌ SH目录不存在")

        print(f"\n📊 深圳股票数据目录:")
        if os.path.exists(sz_dir):
            sz_subdirs = [d for d in os.listdir(sz_dir) if os.path.isdir(os.path.join(sz_dir, d))]
            print(f"  ✓ 找到 {len(sz_subdirs)} 个子目录: {sz_subdirs[:5]}")

            # 检查0目录下的文件
            sz_0_dir = os.path.join(sz_dir, "0")
            if os.path.exists(sz_0_dir):
                sz_files = [f for f in os.listdir(sz_0_dir) if f.endswith('.DAT')]
                print(f"  ✓ 0目录下有 {len(sz_files)} 个DAT文件: {sz_files[:5]}")
        else:
            print("  ❌ SZ目录不存在")
    else:
        print(f"❌ QMT数据目录不存在: {qmt_data_dir}")

    # 尝试连接QMT并检查数据
    print(f"\n🔗 尝试连接QMT并直接获取数据")
    print("-" * 40)

    try:
        from xtquant import xtdata
        print("✓ xtquant模块导入成功")

        # 连接QMT
        result = xtdata.connect()
        if result:
            print("✓ QMT连接成功")

            # 测试获取数据
            test_stocks = ["000001.SZ", "600000.SH"]
            data = xtdata.get_market_data_ex(
                field_list=['close', 'volume'],
                stock_list=test_stocks,
                period='1d',
                count=5
            )

            if data:
                print(f"✓ 直接获取数据成功")
                for stock in test_stocks:
                    if stock in data:
                        df = data[stock]
                        if not df.empty:
                            print(f"  📊 {stock}: {df.shape}")
                            print(f"    最新收盘价: {df['close'].iloc[-1]}")
                            print(f"    最新成交量: {df['volume'].iloc[-1]}")
                        else:
                            print(f"  ⚠️ {stock}: 数据为空")
                    else:
                        print(f"  ❌ {stock}: 无数据")
            else:
                print("⚠️ 直接获取数据为空")
        else:
            print("❌ QMT连接失败")

    except ImportError:
        print("❌ 无法导入xtquant模块")
    except Exception as e:
        print(f"❌ QMT数据获取异常: {e}")

    print(f"\n" + "="*60)
    print("数据检查完成")
    print("="*60)

if __name__ == "__main__":
    print_downloaded_data()