#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AkShare接口快速测试
==================

快速验证AkShare核心接口的可用性，以实际返回数据为判断依据。
包含网络连接检查和基本功能验证。

作者: Claude Code AI Assistant
版本: v1.0
创建时间: 2025-12-13
"""

import sys
import time
import json
from datetime import datetime
from pathlib import Path

# 导入akshare
try:
    import akshare as ak
    import pandas as pd
    AKSHARE_AVAILABLE = True
    print(f"✅ AkShare已安装，版本: {getattr(ak, '__version__', 'unknown')}")
except ImportError as e:
    AKSHARE_AVAILABLE = False
    print(f"❌ AkShare未安装: {e}")
    sys.exit(1)


def test_interface(name, func_name, params=None, timeout=30):
    """测试单个接口"""
    if params is None:
        params = {}

    print(f"\n🧪 测试: {name}")
    print(f"   参数: {params}")

    try:
        # 获取函数
        func = getattr(ak, func_name)

        # 设置超时
        import signal

        def timeout_handler(signum, frame):
            raise TimeoutError("接口调用超时")

        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(timeout)

        start_time = time.time()
        result = func(**params)
        execution_time = time.time() - start_time

        signal.alarm(0)  # 取消超时

        # 分析结果
        if isinstance(result, pd.DataFrame):
            print(f"   ✅ 成功 - 耗时: {execution_time:.2f}s")
            print(f"   📊 数据形状: {result.shape}")
            print(f"   📋 字段: {list(result.columns)}")

            if not result.empty:
                print(f"   📄 数据样例:")
                print(result.head(2).to_string(index=False))
                return True, execution_time, result.shape
            else:
                print(f"   ⚠️  返回空数据")
                return False, execution_time, (0, 0)

        else:
            print(f"   ✅ 成功 - 耗时: {execution_time:.2f}s")
            print(f"   📊 数据类型: {type(result)}")
            print(f"   📄 内容: {str(result)[:200]}...")
            return True, execution_time, None

    except TimeoutError as e:
        print(f"   ⏰ 超时: {e}")
        return False, timeout, None

    except Exception as e:
        print(f"   ❌ 失败: {type(e).__name__}: {e}")
        return False, 0, None

    finally:
        try:
            signal.alarm(0)
        except:
            pass


def main():
    """主测试函数"""
    print("🚀 AkShare接口快速测试")
    print("=" * 50)

    # 核心接口测试列表
    test_interfaces = [
        # 股票数据
        {
            "name": "A股实时行情(东财)",
            "function": "stock_zh_a_spot_em",
            "params": {},
            "priority": "high"
        },
        {
            "name": "A股历史数据",
            "function": "stock_zh_a_hist",
            "params": {"symbol": "000001", "period": "daily", "start_date": "20241201", "end_date": "20241205"},
            "priority": "high"
        },
        {
            "name": "指数日线数据",
            "function": "stock_zh_index_daily",
            "params": {"symbol": "sh000001"},
            "priority": "high"
        },
        {
            "name": "个股信息",
            "function": "stock_individual_info_em",
            "params": {"symbol": "000001"},
            "priority": "medium"
        },

        # 宏观数据
        {
            "name": "中国CPI数据",
            "function": "macro_china_cpi",
            "params": {},
            "priority": "medium"
        },
        {
            "name": "中国GDP数据",
            "function": "macro_china_gdp",
            "params": {},
            "priority": "medium"
        },

        # 期货数据
        {
            "name": "期货日线数据",
            "function": "futures_zh_daily_sina",
            "params": {"symbol": "IF0"},
            "priority": "low"
        },

        # 基金数据
        {
            "name": "ETF实时数据",
            "function": "fund_etf_spot_em",
            "params": {},
            "priority": "low"
        },

        # 交易日历
        {
            "name": "交易日历",
            "function": "tool_trade_date_hist_sina",
            "params": {},
            "priority": "medium"
        }
    ]

    results = []
    start_time = datetime.now()

    print(f"📋 准备测试 {len(test_interfaces)} 个核心接口")
    print("⚠️ 注意: 由于网络限制，某些接口可能暂时不可用\n")

    for i, interface in enumerate(test_interfaces, 1):
        print(f"\n🔄 [{i}/{len(test_interfaces)}] 正在测试...")

        success, exec_time, data_info = test_interface(
            interface["name"],
            interface["function"],
            interface["params"],
            timeout=15
        )

        result = {
            "name": interface["name"],
            "function": interface["function"],
            "priority": interface["priority"],
            "success": success,
            "execution_time": exec_time,
            "data_info": data_info,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        results.append(result)

        # 短暂延迟，避免请求过于频繁
        if i < len(test_interfaces):
            time.sleep(1)

    # 生成测试报告
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    total_tests = len(results)
    successful_tests = sum(1 for r in results if r["success"])
    failed_tests = total_tests - successful_tests

    print("\n" + "="*60)
    print("📊 AkShare接口快速测试报告")
    print("="*60)
    print(f"🕐 测试时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"⏱️  测试耗时: {duration:.2f}秒")
    print(f"📈 测试结果: {successful_tests}/{total_tests} 成功 ({successful_tests/total_tests*100:.1f}%)")
    print()

    # 按优先级显示结果
    print("🎯 高优先级接口 (推荐使用):")
    high_priority = [r for r in results if r["priority"] == "high"]
    for r in high_priority:
        status = "✅" if r["success"] else "❌"
        time_info = f"({r['execution_time']:.2f}s)" if r["execution_time"] > 0 else "(超时)"
        print(f"   {status} {r['name']} {time_info}")

    print("\n🔍 中优先级接口:")
    medium_priority = [r for r in results if r["priority"] == "medium"]
    for r in medium_priority:
        status = "✅" if r["success"] else "❌"
        time_info = f"({r['execution_time']:.2f}s)" if r["execution_time"] > 0 else "(超时)"
        print(f"   {status} {r['name']} {time_info}")

    print("\n📝 低优先级接口:")
    low_priority = [r for r in results if r["priority"] == "low"]
    for r in low_priority:
        status = "✅" if r["success"] else "❌"
        time_info = f"({r['execution_time']:.2f}s)" if r["execution_time"] > 0 else "(超时)"
        print(f"   {status} {r['name']} {time_info}")

    # 保存结果
    report_data = {
        "test_time": start_time.isoformat(),
        "duration_seconds": duration,
        "summary": {
            "total_tests": total_tests,
            "successful_tests": successful_tests,
            "failed_tests": failed_tests,
            "success_rate": successful_tests / total_tests * 100
        },
        "results": results
    }

    output_dir = Path("接口实测/测试结果")
    output_dir.mkdir(parents=True, exist_ok=True)

    report_file = output_dir / f"quick_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, ensure_ascii=False, indent=2, default=str)

    print(f"\n📄 详细报告已保存: {report_file}")

    # 总结建议
    print("\n💡 使用建议:")
    if successful_tests >= len(high_priority) * 0.8:
        print("   ✅ 核心接口可用，建议继续使用AkShare进行数据下载")
    else:
        print("   ⚠️ 多个核心接口不可用，建议检查网络连接或考虑其他数据源")

    if failed_tests > 0:
        print(f"   ⚠️ 有 {failed_tests} 个接口测试失败，建议:")
        print("      1. 检查网络连接")
        print("      2. 稍后重试测试")
        print("      3. 查看详细错误日志")

    return report_data


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n⚠️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()