#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简化的QMT数据测试脚本
使用最基本的方法获取和显示数据
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv
    env_path = project_root / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✓ 已加载环境配置文件: {env_path}")
except ImportError:
    print("警告：未安装python-dotenv")

try:
    from xtquant import xtdata
    import pandas as pd
    print("✓ QMT模块导入成功")
except ImportError as e:
    print(f"✗ QMT模块导入失败: {e}")
    sys.exit(1)

def test_simple_data():
    """简单数据测试"""
    print("="*50)
    print("简化QMT数据测试")
    print("="*50)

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

        # 选择第一只股票测试
        test_stock = stock_list[0]
        print(f"\n3. 测试股票: {test_stock}")

        # 测试不同的获取方法
        print(f"\n4. 尝试不同的数据获取方法...")

        # 方法1: 使用count参数获取最近N条
        print("\n--- 方法1: 获取最近10条数据 ---")
        try:
            data = xtdata.get_market_data(
                stock_list=[test_stock],
                period='1d',
                count=10
            )
            print(f"数据获取结果: {type(data)}")
            if data and test_stock in data:
                df = data[test_stock]
                print(f"DataFrame形状: {df.shape}")
                if not df.empty:
                    print(f"✅ 方法1成功! 前3行数据:")
                    print(df.head(3).to_string())
                    print(f"数据列: {list(df.columns)}")
                else:
                    print("⚠️ 数据为空")
            else:
                print("❌ 数据获取失败")
        except Exception as e:
            print(f"❌ 方法1异常: {e}")

        # 方法2: 不指定时间范围，获取所有可用数据
        print("\n--- 方法2: 获取所有可用数据 ---")
        try:
            data = xtdata.get_market_data(
                stock_list=[test_stock],
                period='1d'
            )
            print(f"数据获取结果: {type(data)}")
            if data and test_stock in data:
                df = data[test_stock]
                print(f"DataFrame形状: {df.shape}")
                if not df.empty:
                    print(f"✅ 方法2成功! 前3行数据:")
                    print(df.head(3).to_string())
                else:
                    print("⚠️ 数据为空")
            else:
                print("❌ 数据获取失败")
        except Exception as e:
            print(f"❌ 方法2异常: {e}")

        # 方法3: 使用get_market_data_ex
        print("\n--- 方法3: 使用get_market_data_ex ---")
        try:
            data = xtdata.get_market_data_ex(
                stock_list=[test_stock],
                period='1d',
                count=20
            )
            print(f"数据获取结果: {type(data)}")
            if data and test_stock in data:
                df = data[test_stock]
                print(f"DataFrame形状: {df.shape}")
                if not df.empty:
                    print(f"✅ 方法3成功! 前3行数据:")
                    print(df.head(3).to_string())
                    print(f"数据列: {list(df.columns)}")

                    # 检查数据内容
                    print(f"\n数据检查:")
                    print(f"时间范围: {df.index.min()} - {df.index.max()}")
                    if 'close' in df.columns:
                        print(f"收盘价范围: {df['close'].min():.2f} - {df['close'].max():.2f}")
                else:
                    print("⚠️ 数据为空")
            else:
                print("❌ 数据获取失败")
        except Exception as e:
            print(f"❌ 方法3异常: {e}")

        # 检查当前时间是否为交易日
        print(f"\n--- 检查交易日信息 ---")
        try:
            # 获取交易日历
            today = datetime.now().strftime('%Y%m%d')
            trading_dates = xtdata.get_trading_dates('SH',
                start_time=(datetime.now() - timedelta(days=7)).strftime('%Y%m%d'),
                end_time=today,
                count=5
            )
            print(f"最近交易日: {trading_dates}")
            print(f"今天是交易日: {today in trading_dates}")
        except Exception as e:
            print(f"交易日检查失败: {e}")

        return True

    except Exception as e:
        print(f"❌ 测试过程异常: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_simple_data()

    if success:
        print("\n🎉 QMT数据测试完成!")
    else:
        print("\n❌ QMT数据测试失败")

    input("\n按回车键退出...")