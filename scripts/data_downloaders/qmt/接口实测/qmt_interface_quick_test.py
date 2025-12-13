#!/usr/bin/env python3
"""
QMT接口快速测试脚本

基于实测结果，快速验证可用的核心接口
"""

import time
import pandas as pd
from datetime import datetime

def quick_qmt_test():
    """快速测试QMT核心接口"""
    print("🚀 QMT接口快速测试")
    print("="*50)

    try:
        from xtquant import xtdata
        print("✅ xtdata模块导入成功")
    except ImportError as e:
        print(f"❌ xtdata模块导入失败: {e}")
        return

    # 测试连接
    print("\n1. 测试QMT连接...")
    try:
        result = xtdata.connect()
        if 'IPythonApiClient' in str(result) or result == 0:
            print("✅ QMT连接成功")
            qmt_connected = True
        else:
            print(f"⚠️ QMT连接状态未知: {result}")
            qmt_connected = False
    except Exception as e:
        print(f"❌ QMT连接失败: {e}")
        qmt_connected = False

    if not qmt_connected:
        print("❌ QMT未连接，停止测试")
        return

    # 测试用例
    test_cases = [
        {
            'name': 'get_instrument_detail',
            'func': lambda: xtdata.get_instrument_detail('000001.SZ'),
            'desc': '股票详情查询'
        },
        {
            'name': 'get_trading_dates',
            'func': lambda: xtdata.get_trading_dates('SH', start_time='20241201', end_time='20241210', count=5),
            'desc': '交易日历查询'
        },
        {
            'name': 'get_market_data',
            'func': lambda: xtdata.get_market_data(
                stock_list=['000001.SZ'],
                period='1d',
                start_time='20241201',
                end_time='20241205'
            ),
            'desc': '行情数据查询'
        },
        {
            'name': 'get_market_data_ex',
            'func': lambda: xtdata.get_market_data_ex(
                field_list=['open', 'high', 'low', 'close', 'volume'],
                stock_list=['000001.SZ', '600000.SH'],
                period='1d',
                start_time='20241201',
                end_time='20241205'
            ),
            'desc': '扩展行情数据查询'
        },
        {
            'name': 'get_sector_list',
            'func': lambda: xtdata.get_sector_list(),
            'desc': '板块列表查询'
        },
        {
            'name': 'get_stock_list_in_sector',
            'func': lambda: xtdata.get_stock_list_in_sector('沪深A股')[:10],  # 只取前10个
            'desc': '板块股票查询(前10个)'
        },
        {
            'name': 'download_history_data',
            'func': lambda: xtdata.download_history_data('000001.SZ', period='1d', incrementally=True),
            'desc': '历史数据下载'
        }
    ]

    # 执行测试
    success_count = 0
    total_count = len(test_cases)

    print(f"\n2. 测试{total_count}个核心接口...")

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n[{i}/{total_count}] {test_case['name']} - {test_case['desc']}")

        start_time = time.time()
        try:
            result = test_case['func']
            execution_time = time.time() - start_time

            if callable(result):
                result = result()

            print(f"✅ 成功 ({execution_time:.3f}s)")

            # 显示结果信息
            if result is None:
                print("   返回: None")
            elif isinstance(result, dict):
                print(f"   返回: 字典 ({len(result)} 键)")
                if result:
                    print(f"   示例键: {list(result.keys())[:3]}")
            elif isinstance(result, list):
                print(f"   返回: 列表 ({len(result)} 项)")
                if result:
                    print(f"   示例项: {result[0] if len(result) > 0 else 'empty'}")
            elif hasattr(result, 'shape'):
                print(f"   返回: {type(result).__name__} {result.shape}")
            else:
                print(f"   返回: {type(result).__name__}")

            success_count += 1

        except Exception as e:
            execution_time = time.time() - start_time
            print(f"❌ 失败 ({execution_time:.3f}s)")
            print(f"   错误: {str(e)[:100]}")

    # 测试结果摘要
    success_rate = (success_count / total_count) * 100
    print(f"\n" + "="*50)
    print(f"📊 测试摘要")
    print(f"✅ 成功: {success_count}/{total_count} ({success_rate:.1f}%)")
    print(f"❌ 失败: {total_count - success_count}/{total_count}")

    if success_rate >= 80:
        print("🎉 QMT接口功能良好，可以正常使用")
    elif success_rate >= 60:
        print("⚠️ QMT接口部分可用，建议检查配置")
    else:
        print("❌ QMT接口问题较多，建议检查环境和权限")

    print("="*50)

if __name__ == "__main__":
    quick_qmt_test()