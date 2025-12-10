#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT直接数据下载 - 使用最基础的API调用
尝试所有可能的方法来获取数据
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


def test_all_methods():
    """测试所有可能的获取数据方法"""
    print("\n" + "="*60)
    print("🔬 测试所有数据获取方法")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    # 连接
    try:
        result = xtdata.connect()
        print(f"✅ 连接结果: {result}")
    except Exception as e:
        print(f"连接异常: {e}")

    # 测试股票列表
    print(f"\n📋 测试股票列表:")
    try:
        stocks = xtdata.get_stock_list_in_sector('创业板')
        print(f"创业板: {len(stocks)} 只")
        if stocks:
            test_symbol = stocks[0]
            print(f"选择测试股票: {test_symbol}")
    except Exception as e:
        print(f"获取股票列表失败: {e}")
        test_symbol = '000001.SZ'

    # 方法1: get_market_data with minimal params
    print(f"\n🔸 方法1: get_market_data 最小参数")
    try:
        result1 = xtdata.get_market_data(
            stock_list=[test_symbol],
            period='1d'
        )
        print(f"结果1: {type(result1)}, 字段: {list(result1.keys()) if result1 else 'None'}")
        if result1:
            first_key = list(result1.keys())[0]
            first_val = result1[first_key]
            print(f"   {first_key}: {type(first_val)}, 形状: {getattr(first_val, 'shape', 'No shape')}")
            if hasattr(first_val, 'columns'):
                print(f"   列名: {list(first_val.columns)}")
    except Exception as e:
        print(f"方法1失败: {e}")

    # 方法2: get_full_kline
    print(f"\n🔸 方法2: get_full_kline")
    try:
        result2 = xtdata.get_full_kline([test_symbol], period='1d', count=10)
        print(f"结果2: {type(result2)}")
        if isinstance(result2, dict):
            print(f"   字段: {list(result2.keys())}")
            if test_symbol in result2:
                data = result2[test_symbol]
                print(f"   {test_symbol}: {type(data)}, 形状: {getattr(data, 'shape', 'No shape')}")
    except Exception as e:
        print(f"方法2失败: {e}")

    # 方法3: 尝试不同的时间格式
    print(f"\n🔸 方法3: 不同时间格式")
    time_formats = [
        ('20241201', '20241202'),  # YYYYMMDD
        ('2024-12-01', '2024-12-02'),  # YYYY-MM-DD
        ('2024/12/01', '2024/12/02'),  # YYYY/MM/DD
    ]

    for start_fmt, end_fmt in time_formats:
        try:
            result3 = xtdata.get_market_data(
                stock_list=[test_symbol],
                period='1d',
                start_time=start_fmt,
                end_time=end_fmt,
                count=5
            )
            print(f"时间格式 {start_fmt}-{end_fmt}: {type(result3)}")
            if result3:
                first_key = list(result3.keys())[0]
                first_val = result3[first_key]
                if hasattr(first_val, 'shape'):
                    print(f"   形状: {first_val.shape}")
        except Exception as e:
            print(f"时间格式 {start_fmt} 失败: {e}")

    # 方法4: get_local_data
    print(f"\n🔸 方法4: get_local_data")
    try:
        result4 = xtdata.get_local_data([test_symbol], period='1d', count=5)
        print(f"结果4: {type(result4)}")
        if result4:
            print(f"   内容: {result4}")
    except Exception as e:
        print(f"方法4失败: {e}")

    # 方法5: 尝试获取历史交易日期
    print(f"\n🔸 方法5: 获取交易日期")
    try:
        trading_days = xtdata.get_trading_dates('SH', '20241201', '20241210')
        print(f"交易日期: {trading_days}")
    except Exception as e:
        print(f"获取交易日期失败: {e}")

    # 方法6: 尝试查询交易日历
    print(f"\n🔸 方法6: 查询交易日历")
    try:
        calendar = xtdata.get_trading_calendar('SH', '20241201', '20241210')
        print(f"交易日历: {calendar}")
    except Exception as e:
        print(f"查询交易日历失败: {e}")


def try_specific_time_range():
    """尝试特定的历史时间范围"""
    print("\n" + "="*60)
    print("📅 尝试特定历史时间范围")
    print("="*60)

    # 尝试一些确定的历史日期
    historical_dates = [
        ('20241101', '20241130'),  # 2024年11月
        ('20240101', '20240131'),  # 2024年1月
        ('20230601', '20230630'),  # 2023年6月
    ]

    test_symbol = '000001.SZ'

    for start_date, end_date in historical_dates:
        print(f"\n🔸 测试时间范围: {start_date} - {end_date}")
        try:
            result = xtdata.get_market_data(
                stock_list=[test_symbol],
                period='1d',
                start_time=start_date,
                end_time=end_date,
                count=-1  # 获取所有数据
            )

            if result:
                print(f"   ✅ 获取到数据: {list(result.keys())}")
                first_field = list(result.keys())[0]
                first_data = result[first_field]
                print(f"   {first_field}: {type(first_data)}, 形状: {getattr(first_data, 'shape', 'No shape')}")

                if isinstance(first_data, pd.DataFrame):
                    if not first_data.empty:
                        print(f"   ✅ DataFrame有数据: {first_data.shape}")
                        print(f"   示例:\n{first_data.head().to_string()}")
                    else:
                        print(f"   ⚠️ DataFrame为空")
                elif isinstance(first_data, np.ndarray):
                    if first_data.size > 0:
                        print(f"   ✅ ndarray有数据: {first_data.shape}")
                        print(f"   示例: {first_data[:5]}")
                    else:
                        print(f"   ⚠️ ndarray为空")
            else:
                print(f"   ❌ 返回None")

        except Exception as e:
            print(f"   ❌ 获取失败: {e}")


def test_market_status():
    """测试市场状态和权限"""
    print("\n" + "="*60)
    print("📊 测试市场状态和权限")
    print("="*60)

    try:
        # 获取市场信息
        print(f"\n🔸 市场信息:")
        try:
            markets = xtdata.get_markets()
            print(f"   市场列表: {markets}")
        except Exception as e:
            print(f"   获取市场信息失败: {e}")

        # 获取周期列表
        print(f"\n🔸 支持的周期:")
        try:
            periods = xtdata.get_period_list()
            print(f"   支持周期: {periods}")
        except Exception as e:
            print(f"   获取周期列表失败: {e}")

        # 获取最后交易日
        print(f"\n🔸 最后交易日:")
        try:
            last_trade = xtdata.get_market_last_trade_date('SH')
            print(f"   最后交易日: {last_trade}")
        except Exception as e:
            print(f"   获取最后交易日失败: {e}")

        # 获取服务器状态
        print(f"\n🔸 服务器状态:")
        try:
            status = xtdata.get_quote_server_status()
            print(f"   服务器状态: {status}")
        except Exception as e:
            print(f"   获取服务器状态失败: {e}")

    except Exception as e:
        print(f"市场状态测试失败: {e}")


def test_data_permission():
    """测试数据权限"""
    print("\n" + "="*60)
    print("🔒 测试数据权限")
    print("="*60)

    # 测试不同类型的股票
    test_symbols = [
        ('000001.SZ', '平安银行 - 深证主板'),
        ('600036.SH', '招商银行 - 上证主板'),
        ('300001.SZ', '特锐德 - 创业板'),
        ('688001.SH', '华兴源创 - 科创板'),
        ('399001.SZ', '深证成指 - 指数'),
        ('000001.SH', '上证指数 - 指数'),
    ]

    for symbol, desc in test_symbols:
        print(f"\n🔸 测试 {symbol} - {desc}")
        try:
            # 最简单的调用
            result = xtdata.get_market_data(
                stock_list=[symbol],
                period='1d',
                count=1  # 只要1条数据
            )

            if result:
                print(f"   ✅ 有返回数据")
                print(f"   字段: {list(result.keys())}")
            else:
                print(f"   ❌ 无返回数据")

        except Exception as e:
            print(f"   ❌ 访问失败: {e}")


def main():
    """主测试函数"""
    print("🚀 QMT直接数据下载测试")
    print("使用最基础的API调用尝试获取数据")
    print("")

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 逐步测试
        test_all_methods()
        try_specific_time_range()
        test_market_status()
        test_data_permission()

        print("\n" + "="*60)
        print("✅ 直接测试完成")
        print("根据测试结果分析数据获取能力")
        print("="*60)

    except Exception as e:
        print(f"❌ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()