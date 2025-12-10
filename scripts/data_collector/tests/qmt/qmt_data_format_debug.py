#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT数据格式问题调试脚本
基于第一性原理，从最基础的API调用开始分析数据格式
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import traceback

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


def debug_basic_connection():
    """第一层：基础连接调试"""
    print("\n" + "="*60)
    print("🔍 第一层：基础连接调试")
    print("="*60)

    try:
        # 检查xtdata模块属性
        print("📋 xtdata模块属性:")
        attrs = [attr for attr in dir(xtdata) if not attr.startswith('_')]
        print(f"   总计 {len(attrs)} 个属性/方法")
        print(f"   核心方法: {[attr for attr in attrs if 'get' in attr or 'connect' in attr]}")

        # 尝试连接
        print("\n🔗 尝试连接QMT...")
        result = xtdata.connect()
        print(f"   连接结果类型: {type(result)}")
        print(f"   连接结果: {result}")

        # 检查连接状态
        print("\n📊 连接后检查...")
        print(f"   模块连接状态: {hasattr(xtdata, 'connected')}")

        return True

    except Exception as e:
        print(f"❌ 连接调试失败: {e}")
        traceback.print_exc()
        return False


def debug_stock_list_api():
    """第二层：股票列表API调试"""
    print("\n" + "="*60)
    print("🔍 第二层：股票列表API调试")
    print("="*60)

    try:
        # 测试不同的板块名称
        test_sectors = [
            '创业板', '科创板', '深证主板A股', '上证主板A股',
            '中小板', 'ST板块', '全部A股'
        ]

        print("📋 测试不同板块的股票列表获取:")
        for sector in test_sectors:
            try:
                print(f"\n   🔸 测试板块: '{sector}'")
                stocks = xtdata.get_stock_list_in_sector(sector)

                print(f"      返回类型: {type(stocks)}")
                if isinstance(stocks, (list, np.ndarray)):
                    print(f"      数量: {len(stocks)}")
                    if len(stocks) > 0:
                        print(f"      示例: {stocks[:3]}")
                else:
                    print(f"      内容: {stocks}")

            except Exception as e:
                print(f"      ❌ 失败: {e}")

    except Exception as e:
        print(f"❌ 股票列表调试失败: {e}")
        traceback.print_exc()


def debug_market_data_api_structure():
    """第三层：市场数据API结构调试"""
    print("\n" + "="*60)
    print("🔍 第三层：市场数据API结构调试")
    print("="*60)

    # 使用一个热门股票进行测试
    test_symbol = '000001.SZ'  # 平安银行

    # 测试不同的参数组合
    test_configs = [
        {
            'name': '最小参数',
            'params': {'stock_list': [test_symbol], 'period': '1m'}
        },
        {
            'name': '标准参数',
            'params': {
                'stock_list': [test_symbol],
                'period': '1m',
                'start_time': '20241201',
                'end_time': '20241202',
                'count': 10
            }
        },
        {
            'name': '完整参数',
            'params': {
                'stock_list': [test_symbol],
                'period': '1m',
                'start_time': '20241201',
                'end_time': '20241202',
                'count': 10,
                'dividend_type': 'front'
            }
        }
    ]

    for config in test_configs:
        print(f"\n   🔸 测试配置: {config['name']}")
        print(f"      参数: {config['params']}")

        try:
            result = xtdata.get_market_data(**config['params'])

            print(f"      返回类型: {type(result)}")

            if result is None:
                print(f"      结果: None (可能无数据或权限问题)")
            elif isinstance(result, dict):
                print(f"      字典键: {list(result.keys())}")
                if test_symbol in result:
                    data = result[test_symbol]
                    print(f"      {test_symbol} 数据类型: {type(data)}")
                    print(f"      {test_symbol} 数据形状: {getattr(data, 'shape', '无shape属性')}")
                    print(f"      {test_symbol} 是否为空: {getattr(data, 'empty', '无empty属性')}")

                    # 尝试转换为DataFrame
                    if isinstance(data, np.ndarray):
                        print("      尝试转换numpy数组到DataFrame...")
                        try:
                            df = pd.DataFrame(data)
                            print(f"         转换成功: {df.shape}")
                            print(f"         列名: {list(df.columns)}")
                            if len(df) > 0:
                                print(f"         示例数据:\n{df.head(2).to_string()}")
                        except Exception as e:
                            print(f"         转换失败: {e}")
                    elif hasattr(data, 'columns'):  # 已经是DataFrame
                        print(f"         列名: {list(data.columns)}")
                        if len(data) > 0:
                            print(f"         示例数据:\n{data.head(2).to_string()}")
            else:
                print(f"      意外的返回类型内容: {result}")

        except Exception as e:
            print(f"      ❌ 失败: {e}")
            traceback.print_exc()


def debug_tick_data_structure():
    """第四层：Tick数据结构调试"""
    print("\n" + "="*60)
    print("🔍 第四层：Tick数据结构调试")
    print("="*60)

    test_symbol = '000001.SZ'

    # 测试不同的tick数据获取方式
    tick_methods = [
        {
            'name': 'get_market_data (tick)',
            'func': lambda: xtdata.get_market_data(
                stock_list=[test_symbol],
                period='tick',
                start_time='20241201',
                end_time='20241202',
                count=100
            )
        },
        {
            'name': 'get_full_tick',
            'func': lambda: xtdata.get_full_tick(
                [test_symbol],
                '20241201',
                '20241202'
            )
        }
    ]

    for method in tick_methods:
        print(f"\n   🔸 测试方法: {method['name']}")

        try:
            result = method['func']()
            print(f"      返回类型: {type(result)}")

            if result is None:
                print(f"      结果: None")
            elif isinstance(result, dict):
                print(f"      字典键: {list(result.keys())}")
                if test_symbol in result:
                    tick_data = result[test_symbol]
                    print(f"      {test_symbol} Tick数据类型: {type(tick_data)}")
                    print(f"      {test_symbol} Tick数据形状: {getattr(tick_data, 'shape', '无shape属性')}")

                    # 分析tick数据结构
                    if isinstance(tick_data, np.ndarray):
                        print("      Tick数据是numpy数组")
                        print(f"         形状: {tick_data.shape}")
                        if tick_data.shape[0] > 0:
                            print(f"         第一行数据: {tick_data[0]}")
                            if tick_data.shape[1] > 0:
                                print(f"         第一列数据类型: {type(tick_data[0, 0])}")
                    elif hasattr(tick_data, 'columns'):  # DataFrame
                        print("      Tick数据是DataFrame")
                        print(f"         列名: {list(tick_data.columns)}")
                        if len(tick_data) > 0:
                            print(f"         示例数据:\n{tick_data.head().to_string()}")
            elif isinstance(result, (np.ndarray, pd.DataFrame)):
                print(f"      直接返回数据: {type(result)}")
                print(f"      数据形状: {getattr(result, 'shape', '无shape属性')}")

        except Exception as e:
            print(f"      ❌ 失败: {e}")
            traceback.print_exc()


def debug_data_content():
    """第五层：数据内容深度分析"""
    print("\n" + "="*60)
    print("🔍 第五层：数据内容深度分析")
    print("="*60)

    # 尝试获取最简单的数据
    try:
        # 尝试获取最近一天的1分钟数据
        print("📊 尝试获取最简单的1分钟数据...")

        today = datetime.now().strftime('%Y%m%d')
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')

        print(f"   时间范围: {yesterday} - {today}")

        # 使用最少的参数
        result = xtdata.get_market_data(
            stock_list=['000001.SZ'],
            period='1m',
            count=5  # 只要5条数据
        )

        print(f"   返回类型: {type(result)}")

        if result and '000001.SZ' in result:
            data = result['000001.SZ']
            print(f"   数据类型: {type(data)}")
            print(f"   数据形状: {getattr(data, 'shape', '无shape属性')}")

            # 详细的类型分析
            if isinstance(data, np.ndarray):
                print(f"   Numpy数组详情:")
                print(f"      维度: {data.ndim}")
                print(f"      形状: {data.shape}")
                print(f"      数据类型: {data.dtype}")

                if data.size > 0:
                    print(f"      第一个元素类型: {type(data.flat[0])}")
                    print(f"      第一个元素值: {data.flat[0]}")

                    if data.ndim == 2:
                        print(f"      第一行: {data[0]}")
                        print(f"      第一列: {data[:, 0]}")

                        # 尝试推断列名
                        print("   尝试推断数据结构...")
                        if data.shape[1] >= 6:  # 至少OHLCV
                            columns = ['time', 'open', 'high', 'low', 'close', 'volume']
                            if data.shape[1] > 6:
                                for i in range(6, data.shape[1]):
                                    columns.append(f'col_{i}')

                            try:
                                df = pd.DataFrame(data, columns=columns[:data.shape[1]])
                                print(f"   转换后的DataFrame:")
                                print(f"      形状: {df.shape}")
                                print(f"      列名: {list(df.columns)}")
                                print(f"      示例数据:\n{df.head().to_string()}")
                            except Exception as e:
                                print(f"   DataFrame转换失败: {e}")

            elif hasattr(data, 'columns'):  # 已经是DataFrame
                print(f"   DataFrame详情:")
                print(f"      形状: {data.shape}")
                print(f"      列名: {list(data.columns)}")
                print(f"      数据类型:\n{data.dtypes}")
                print(f"      示例数据:\n{data.head().to_string()}")

        else:
            print("   ❌ 未获取到有效数据")

    except Exception as e:
        print(f"   ❌ 数据内容分析失败: {e}")
        traceback.print_exc()


def debug_xtdata_version():
    """调试xtdata版本信息"""
    print("\n" + "="*60)
    print("🔍 xtdata版本信息调试")
    print("="*60)

    try:
        # 检查模块版本
        print(f"   模块文件: {xtdata.__file__}")

        # 检查是否有版本信息
        if hasattr(xtdata, '__version__'):
            print(f"   版本: {xtdata.__version__}")

        # 检查关键方法
        key_methods = ['connect', 'get_market_data', 'get_stock_list_in_sector', 'get_full_tick']
        print(f"   关键方法检查:")
        for method in key_methods:
            if hasattr(xtdata, method):
                func = getattr(xtdata, method)
                print(f"      ✅ {method}: {type(func)}")
            else:
                print(f"      ❌ {method}: 不存在")

        # 检查get_trading_date方法
        print(f"\n   get_trading_date方法:")
        if hasattr(xtdata, 'get_trading_date'):
            try:
                result = xtdata.get_trading_date('SH')
                print(f"      调用成功: {result} (类型: {type(result)})")
            except Exception as e:
                print(f"      调用失败: {e}")
        else:
            print(f"      方法不存在")

    except Exception as e:
        print(f"   版本信息获取失败: {e}")


def main():
    """主调试函数"""
    print("🔍 QMT数据格式问题深度调试")
    print("基于第一性原理，从最基础的API开始分析")
    print("")

    if not QMT_AVAILABLE:
        print("❌ QMT不可用，无法进行调试")
        return

    try:
        # 逐层调试
        debug_xtdata_version()
        debug_basic_connection()
        debug_stock_list_api()
        debug_market_data_api_structure()
        debug_tick_data_structure()
        debug_data_content()

        print("\n" + "="*60)
        print("✅ 调试完成")
        print("请查看上述输出，找出数据格式问题的根本原因")
        print("="*60)

    except Exception as e:
        print(f"❌ 调试过程中出现错误: {e}")
        traceback.print_exc()


if __name__ == "__main__":
    main()