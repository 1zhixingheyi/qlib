#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AkShare基础验证脚本
==================

验证AkShare基础功能，检查模块导入和基本API调用能力。

作者: Claude Code AI Assistant
版本: v1.0
创建时间: 2025-12-13
"""

import sys
import traceback
from datetime import datetime

def main():
    print("🔍 AkShare基础验证")
    print("=" * 40)

    # 1. 检查模块导入
    print("\n1️⃣ 检查模块导入...")
    try:
        import akshare as ak
        print(f"   ✅ AkShare导入成功")
        print(f"   📦 版本: {getattr(ak, '__version__', 'unknown')}")
    except ImportError as e:
        print(f"   ❌ AkShare导入失败: {e}")
        return False
    except Exception as e:
        print(f"   ⚠️ AkShare导入异常: {e}")
        return False

    # 2. 检查pandas
    print("\n2️⃣ 检查依赖库...")
    try:
        import pandas as pd
        import numpy as np
        print(f"   ✅ pandas {pd.__version__}")
        print(f"   ✅ numpy {np.__version__}")
    except ImportError as e:
        print(f"   ❌ 依赖库缺失: {e}")
        return False

    # 3. 检查核心函数是否存在
    print("\n3️⃣ 检查核心API函数...")
    core_functions = [
        "stock_zh_a_hist",          # A股历史数据
        "stock_zh_a_spot_em",       # A股实时行情
        "stock_zh_index_daily",     # 指数日线数据
        "macro_china_cpi",          # CPI数据
        "futures_zh_daily_sina",    # 期货数据
        "fund_etf_spot_em",         # ETF数据
        "tool_trade_date_hist_sina" # 交易日历
    ]

    available_functions = []
    for func_name in core_functions:
        if hasattr(ak, func_name):
            available_functions.append(func_name)
            print(f"   ✅ {func_name}")
        else:
            print(f"   ❌ {func_name}")

    print(f"\n   📊 可用函数: {len(available_functions)}/{len(core_functions)}")

    # 4. 尝试简单的API调用（不发送网络请求）
    print("\n4️⃣ 检查函数可调用性...")
    test_functions = [
        ("stock_individual_info_em", {"symbol": "000001"}),
        ("macro_china_cpi", {})
    ]

    successful_calls = 0
    for func_name, params in test_functions:
        if hasattr(ak, func_name):
            try:
                func = getattr(ak, func_name)
                print(f"   📋 {func_name}: 函数可访问")
                successful_calls += 1
            except Exception as e:
                print(f"   ❌ {func_name}: 访问失败 - {e}")
        else:
            print(f"   ❌ {func_name}: 函数不存在")

    # 5. 生成验证报告
    print("\n" + "=" * 50)
    print("📋 验证结果摘要")
    print("=" * 50)

    verification_result = {
        "timestamp": datetime.now().isoformat(),
        "akshare_available": True,
        "version": getattr(ak, '__version__', 'unknown'),
        "core_functions_count": len(available_functions),
        "total_core_functions": len(core_functions),
        "function_availability_rate": len(available_functions) / len(core_functions) * 100,
        "available_functions": available_functions,
        "successful_function_checks": successful_calls
    }

    # 判断是否推荐使用
    if len(available_functions) >= len(core_functions) * 0.8:
        recommendation = "✅ 推荐使用 - 大部分核心接口可用"
        print(f"🎯 状态: {recommendation}")
    elif len(available_functions) >= len(core_functions) * 0.5:
        recommendation = "⚠️ 谨慎使用 - 部分接口可用"
        print(f"⚠️ 状态: {recommendation}")
    else:
        recommendation = "❌ 不推荐使用 - 大部分接口不可用"
        print(f"❌ 状态: {recommendation}")

    print(f"📊 接口可用率: {verification_result['function_availability_rate']:.1f}%")
    print(f"🔧 可用函数数: {verification_result['core_functions_count']}/{verification_result['total_core_functions']}")

    # 保存验证结果
    try:
        import json
        output_file = "接口实测/akshare_verification_result.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(verification_result, f, ensure_ascii=False, indent=2)
        print(f"📄 验证结果已保存: {output_file}")
    except Exception as e:
        print(f"⚠️ 保存验证结果失败: {e}")

    return verification_result['function_availability_rate'] >= 50


if __name__ == "__main__":
    try:
        success = main()
        if success:
            print(f"\n✅ AkShare基础验证通过")
            print(f"💡 建议进行网络连接测试以验证实际数据获取能力")
        else:
            print(f"\n❌ AkShare基础验证失败")
            print(f"💡 建议检查AkShare安装或重新安装")
            sys.exit(1)
    except KeyboardInterrupt:
        print(f"\n⚠️ 验证被用户中断")
    except Exception as e:
        print(f"\n❌ 验证过程中发生错误: {e}")
        traceback.print_exc()
        sys.exit(1)