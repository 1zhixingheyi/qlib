#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT工作数据下载 - 基于发现的交易日期尝试实际下载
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


def get_trading_dates_and_download():
    """获取交易日期并下载数据"""
    print("\n" + "="*60)
    print("📅 获取交易日期并下载数据")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 连接
        xtdata.connect()
        print("✅ QMT连接成功")

        # 获取最近的交易日期
        print(f"\n📋 获取交易日期:")
        trading_dates = xtdata.get_trading_dates('SH', '20241201', '20241210')
        print(f"交易日期: {trading_dates}")

        if not trading_dates:
            print("❌ 未获取到交易日期")
            return

        # 转换时间戳为日期字符串
        trading_date_strings = []
        for ts in trading_dates:
            dt = datetime.fromtimestamp(ts/1000)
            date_str = dt.strftime('%Y%m%d')
            trading_date_strings.append(date_str)
            print(f"   {ts} -> {date_str}")

        print(f"转换后的交易日期: {trading_date_strings}")

        # 选择最近的几个交易日下载数据
        if len(trading_date_strings) >= 3:
            recent_dates = trading_date_strings[-3:]  # 最近3个交易日
            print(f"选择最近3个交易日: {recent_dates}")

            # 测试股票
            test_symbols = ['000001.SZ', '600036.SH', '300001.SZ']

            for symbol in test_symbols:
                print(f"\n🔸 下载 {symbol} 数据:")
                download_symbol_data(symbol, recent_dates)
        else:
            print("⚠️ 交易日期不足3个")

    except Exception as e:
        print(f"❌ 下载失败: {e}")
        import traceback
        traceback.print_exc()


def download_symbol_data(symbol, trading_dates):
    """下载指定股票的数据"""
    try:
        print(f"   正在下载 {symbol} 的数据...")

        # 尝试不同的方法下载数据
        methods = [
            {
                'name': '方法1: 使用交易日期范围',
                'func': lambda: xtdata.get_market_data(
                    stock_list=[symbol],
                    period='1d',
                    start_time=trading_dates[0],
                    end_time=trading_dates[-1]
                )
            },
            {
                'name': '方法2: 使用count参数',
                'func': lambda: xtdata.get_market_data(
                    stock_list=[symbol],
                    period='1d',
                    count=len(trading_dates)
                )
            },
            {
                'name': '方法3: 单日下载',
                'func': lambda: download_single_days(symbol, trading_dates[:2])  # 只下载前2天
            }
        ]

        for method in methods:
            print(f"   尝试 {method['name']}:")
            try:
                result = method['func']()

                if method['name'].startswith('方法3'):
                    # 单日下载的结果
                    print(f"      结果: {result}")
                elif result:
                    print(f"      返回类型: {type(result)}")
                    if isinstance(result, dict):
                        print(f"      字段: {list(result.keys())}")
                        if len(result) > 0:
                            first_field = list(result.keys())[0]
                            first_data = result[first_field]
                            print(f"      {first_field}: {type(first_data)}, 形状: {getattr(first_data, 'shape', 'No shape')}")

                            # 尝试处理数据
                            if isinstance(first_data, pd.DataFrame):
                                if not first_data.empty:
                                    print(f"      ✅ 获取到有效数据: {first_data.shape}")
                                    print(f"      列名: {list(first_data.columns)}")
                                    print(f"      示例数据:\n{first_data.head().to_string()}")
                                    return True
                                else:
                                    print(f"      ⚠️ DataFrame为空")
                            elif isinstance(first_data, np.ndarray):
                                if first_data.size > 0:
                                    print(f"      ✅ 获取到数组数据: {first_data.shape}")
                                    print(f"      示例: {first_data[:5]}")
                                    return True
                                else:
                                    print(f"      ⚠️ 数组为空")
                    else:
                        print(f"      非字典返回: {result}")
                else:
                    print(f"      ❌ 返回None")

            except Exception as e:
                print(f"      ❌ {method['name']} 失败: {e}")

        print(f"   ❌ {symbol} 所有方法都未获取到有效数据")
        return False

    except Exception as e:
        print(f"   ❌ {symbol} 下载过程出错: {e}")
        return False


def download_single_days(symbol, dates):
    """单日数据下载"""
    all_data = {}
    for date in dates:
        try:
            daily_data = xtdata.get_market_data(
                stock_list=[symbol],
                period='1d',
                start_time=date,
                end_time=date
            )
            if daily_data:
                print(f"      {date}: {type(daily_data)}")
                all_data[date] = daily_data
        except Exception as e:
            print(f"      {date}: 失败 - {e}")

    return all_data if all_data else None


def try_minute_data():
    """尝试获取分钟数据"""
    print("\n" + "="*60)
    print("⏰ 尝试获取分钟数据")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 使用今天的数据
        today = datetime.now().strftime('%Y%m%d')
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')

        print(f"测试日期: {yesterday} - {today}")

        # 尝试获取分钟数据
        result = xtdata.get_market_data(
            stock_list=['000001.SZ'],
            period='1m',
            start_time=yesterday,
            end_time=today,
            count=100  # 限制数量
        )

        if result:
            print(f"✅ 分钟数据返回: {type(result)}")
            print(f"字段: {list(result.keys())}")

            first_field = list(result.keys())[0]
            first_data = result[first_field]
            print(f"{first_field}: {type(first_data)}, 形状: {getattr(first_data, 'shape', 'No shape')}")

            if isinstance(first_data, pd.DataFrame) and not first_data.empty:
                print(f"✅ 分钟数据有效: {first_data.shape}")
                print(f"列名: {list(first_data.columns)}")
                print(f"示例数据:\n{first_data.head().to_string()}")
            else:
                print(f"⚠️ 分钟数据为空或格式异常")
        else:
            print("❌ 分钟数据返回None")

    except Exception as e:
        print(f"❌ 分钟数据获取失败: {e}")


def test_real_time_data():
    """测试实时数据"""
    print("\n" + "="*60)
    print("🔄 测试实时数据")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 获取最新数据
        current_time = datetime.now()
        print(f"当前时间: {current_time}")

        # 尝试获取最新行情
        result = xtdata.get_market_data(
            stock_list=['000001.SZ'],
            period='tick',
            count=10  # 只要10条
        )

        if result:
            print(f"✅ 实时数据返回: {type(result)}")
            print(f"字段: {list(result.keys())}")

            if '000001.SZ' in result:
                tick_data = result['000001.SZ']
                print(f"Tick数据: {type(tick_data)}, 形状: {getattr(tick_data, 'shape', 'No shape')}")

                if isinstance(tick_data, np.ndarray) and tick_data.size > 0:
                    print(f"✅ 实时Tick数据有效: {tick_data.shape}")
                    print(f"示例: {tick_data[:5]}")
                else:
                    print(f"⚠️ Tick数据为空")
        else:
            print("❌ 实时数据返回None")

    except Exception as e:
        print(f"❌ 实时数据获取失败: {e}")


def main():
    """主函数"""
    print("🚀 QMT工作数据下载")
    print("基于发现的交易日期尝试实际下载")
    print("")

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        get_trading_dates_and_download()
        try_minute_data()
        test_real_time_data()

        print("\n" + "="*60)
        print("✅ 数据下载测试完成")
        print("根据实际结果分析QMT数据获取能力")
        print("="*60)

    except Exception as e:
        print(f"❌ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()