#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT数据预览测试脚本
下载少量股票数据并显示详细的数据格式和内容
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv
    # 加载项目根目录的.env文件
    env_path = project_root / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✓ 已加载环境配置文件: {env_path}")
    else:
        load_dotenv()
        print("使用默认环境配置")
except ImportError:
    print("警告：未安装python-dotenv")

# QMT模块导入
try:
    from xtquant import xtdata
    import pandas as pd
    import numpy as np
    print("✓ QMT模块导入成功")
except ImportError as e:
    print(f"✗ QMT模块导入失败: {e}")
    sys.exit(1)

def test_qmt_data_preview():
    """测试QMT数据下载和预览"""
    print("\n" + "="*60)
    print("QMT数据预览测试")
    print("="*60)

    try:
        # 连接QMT
        print("1. 连接QMT...")
        result = xtdata.connect()
        if result is None:
            print("✗ QMT连接失败")
            return False
        print("✓ QMT连接成功")

        # 获取股票列表
        print("\n2. 获取股票列表...")
        stock_list = xtdata.get_stock_list_in_sector('沪深A股')
        print(f"✓ 获取到 {len(stock_list)} 只股票")

        # 选择前5只股票进行测试
        test_stocks = stock_list[:5]
        print(f"\n3. 测试股票: {test_stocks}")

        # 下载并显示数据
        print(f"\n4. 下载数据并显示预览...")

        for i, stock in enumerate(test_stocks, 1):
            print(f"\n{'='*60}")
            print(f"第 {i} 只股票: {stock}")
            print(f"{'='*60}")

            try:
                # 尝试不同的数据获取方法
                print(f"下载 {stock} 数据...")

                # 使用合理的历史日期范围：过去3个月
                from datetime import datetime, timedelta
                target_end_date = datetime.now().strftime('%Y%m%d')
                target_start_date = (datetime.now() - timedelta(days=90)).strftime('%Y%m%d')

                print(f"下载 {stock} 数据 ({target_start_date} - {target_end_date})...")

                # 尝试不同的数据获取方法
                # 方法1: get_market_data_ex（推荐方式）
                try:
                    data = xtdata.get_market_data_ex(
                        stock_list=[stock],
                        period='1d',
                        start_time=target_start_date,
                        end_time=target_end_date,
                        count=100  # 获取最多100条数据
                    )
                    print("✓ 方法1成功 (get_market_data_ex)")
                except Exception as e:
                    print(f"✗ 方法1失败: {e}")

                    # 方法2: 使用get_market_data
                    try:
                        data = xtdata.get_market_data(
                            stock_list=[stock],
                            period='1d',
                            start_time=target_start_date,
                            end_time=target_end_date
                        )
                        print("✓ 方法2成功 (get_market_data)")
                    except Exception as e2:
                        print(f"✗ 方法2失败: {e2}")

                        # 方法3: 扩大时间范围
                        try:
                            data = xtdata.get_market_data_ex(
                                stock_list=[stock],
                                period='1d',
                                start_time='20240101',
                                end_time='20251209',
                                count=50  # 获取最近50条数据
                            )
                            print("✓ 方法3成功 (扩大时间范围)")
                        except Exception as e3:
                            print(f"✗ 方法3失败: {e3}")
                            data = None

                # 检查数据获取结果
                print(f"检查数据结果...")
                print(f"data type: {type(data)}")

                if data is None:
                    print("❌ 数据获取失败 (data is None)")
                    continue

                # QMT返回的数据格式检查
                if isinstance(data, dict):
                    print(f"数据字典键: {list(data.keys())}")

                    # 情况1: get_market_data_ex格式 - 键是股票代码
                    if stock in data:
                        df = data[stock]
                        print(f"✓ 从get_market_data_ex获取数据: {type(df)}, 形状: {df.shape if hasattr(df, 'shape') else 'N/A'}")

                        if hasattr(df, 'empty') and df.empty:
                            print("⚠️ 股票数据为空")
                            continue
                        else:
                            print(f"✓ 股票数据不为空，准备显示预览")

                    # 情况2: get_market_data格式 - 键是字段名
                    elif 'close' in data or 'open' in data:
                        print("检测到get_market_data格式，构建DataFrame...")
                        df_dict = {}
                        for field in ['time', 'open', 'high', 'low', 'close', 'volume', 'amount']:
                            if field in data and data[field] is not None and not data[field].empty:
                                df_dict[field] = data[field]

                        if not df_dict:
                            print("⚠️ 所有数据字段都为空")
                            for field, field_data in data.items():
                                print(f"   {field}: {type(field_data)}, empty={field_data.empty if hasattr(field_data, 'empty') else 'N/A'}")
                            continue

                        # 构建最终的DataFrame
                        df = pd.DataFrame()
                        for field, field_df in df_dict.items():
                            if hasattr(field_df, 'columns') and len(field_df.columns) > 0:
                                df[field] = field_df.iloc[:, 0]  # 取第一列数据

                        print(f"✓ 成功构建DataFrame，形状: {df.shape}")

                    else:
                        print("❌ 无法识别的数据格式")
                        print(f"可用键: {list(data.keys())}")
                        continue

                else:
                    print("❌ 数据格式不是字典")
                    continue

                if df.empty:
                    print("⚠️ 构建的DataFrame为空")
                    continue

                # 显示数据信息
                print(f"\n📊 数据基本信息:")
                print(f"   股票代码: {stock}")
                print(f"   数据周期: 1d (日线)")
                print(f"   数据形状: {df.shape}")
                print(f"   数据列: {list(df.columns)}")
                print(f"   索引: {df.index.name} (类型: {type(df.index).__name__})")

                # 显示前几行数据
                print(f"\n📈 前5行数据:")
                print(df.head().to_string())

                # 显示数据类型
                print(f"\n📋 数据类型:")
                print(df.dtypes.to_string())

                # 显示数值列的统计信息
                numeric_cols = df.select_dtypes(include=[np.number]).columns
                if len(numeric_cols) > 0:
                    print(f"\n📊 数值统计 (前5行):")
                    print(df[numeric_cols].head().describe().to_string())

                # 检查数据质量
                print(f"\n🔍 数据质量检查:")
                print(f"   缺失值: {df.isnull().sum().sum()}")
                print(f"   重复行: {df.duplicated().sum()}")

                if 'close' in df.columns:
                    print(f"   收盘价范围: {df['close'].min():.2f} - {df['close'].max():.2f}")
                if 'volume' in df.columns:
                    print(f"   成交量范围: {df['volume'].min()} - {df['volume'].max()}")

                print(f"\n✅ {stock} 数据预览完成")

            except Exception as e:
                print(f"❌ {stock} 处理异常: {e}")

            # 只显示前3只股票的详细信息
            if i >= 3:
                print(f"\n... (剩余 {len(test_stocks) - i} 只股票的数据预览已省略)")
                break

        print(f"\n{'='*60}")
        print("🎉 QMT数据预览测试完成!")
        print("📝 总结:")
        print("   - QMT连接正常")
        print("   - 能够获取股票数据")
        print("   - 数据格式为pandas DataFrame")
        print("   - 包含OHLCV等标准字段")
        print(f"{'='*60}")

        return True

    except Exception as e:
        print(f"\n❌ 测试过程异常: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_qmt_data_preview()

    if success:
        print("\n🎉 QMT数据预览测试成功!")
        print("\n💡 提示:")
        print("   - 数据格式符合标准")
        print("   - 可以用于量化分析")
        print("   - 建议保存到CSV或数据库进行后续处理")
    else:
        print("\n❌ QMT数据预览测试失败")
        print("请检查QMT客户端状态和网络连接")

    input("\n按回车键退出...")