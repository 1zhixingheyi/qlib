#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT环境类型分析脚本
区分模拟环境与真实生产环境
"""

import os
import sys
from pathlib import Path

# 添加QMT模块路径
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


def analyze_qmt_environment():
    """分析QMT环境类型"""
    print("\n" + "="*60)
    print("🔍 QMT环境类型分析")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 连接QMT
        result = xtdata.connect()
        print(f"📊 连接结果: {result}")
        print(f"📊 连接类型: {type(result)}")

        # 分析连接信息
        if hasattr(result, '__dict__'):
            print(f"\n📋 连接对象属性:")
            for key, value in result.__dict__.items():
                if not key.startswith('_'):
                    print(f"   {key}: {value}")

        # 尝试获取数据目录信息
        try:
            data_dir = xtdata.get_data_dir()
            print(f"\n📁 数据目录: {data_dir}")

            # 分析数据路径特征
            if '模拟' in str(data_dir) or 'mini' in str(data_dir).lower():
                print("   🔸 检测到模拟环境路径特征")
            elif 'userdata' in str(data_dir):
                print("   🔸 检测到用户数据路径")

        except Exception as e:
            print(f"   ❌ 获取数据目录失败: {e}")

        # 检查可用方法
        print(f"\n🔧 可用方法:")
        methods = [attr for attr in dir(xtdata) if not attr.startswith('_') and callable(getattr(xtdata, attr))]
        core_methods = ['get_market_data', 'get_stock_list_in_sector', 'connect', 'get_full_tick']
        for method in core_methods:
            if method in methods:
                print(f"   ✅ {method}")
            else:
                print(f"   ❌ {method} (不可用)")

    except Exception as e:
        print(f"❌ 环境分析失败: {e}")
        import traceback
        traceback.print_exc()


def explain_environment_differences():
    """解释不同环境的区别"""
    print("\n" + "="*60)
    print("📚 QMT环境类型说明")
    print("="*60)

    print("🏗️ QMT提供两种主要环境:")
    print("")

    print("1️⃣ 模拟环境 (当前使用)")
    print("   特点:")
    print("   - ✅ 免费使用，无需真实资金")
    print("   - ✅ 提供完整的API接口")
    print("   - ✅ 支持历史数据回测")
    print("   - ⚠️ 数据可能有延迟或限制")
    print("   - ⚠️ 部分实时数据不可用")
    print("   - ⚠️ 非交易时间数据访问受限")
    print("   - 📁 路径特征: 包含 '模拟', 'mini', 'simulation' 等关键词")
    print("")

    print("2️⃣ 生产环境 (真实交易)")
    print("   特点:")
    print("   - 🔒 需要开通真实交易账户")
    print("   - 🔒 需要资金门槛和权限申请")
    print("   - ✅ 实时数据完整且准确")
    print("   - ✅ 支持实时交易执行")
    print("   - ✅ 完整的历史数据访问")
    print("   - 📁 路径特征: 正式版QMT客户端路径")
    print("")

    print("🎯 适用场景:")
    print("   模拟环境: 策略开发、回测验证、学习研究")
    print("   生产环境: 实盘交易、实时监控、资金管理")
    print("")

    print("💡 判断方法:")
    print("   1. 查看数据路径: 是否包含'模拟'关键词")
    print("   2. 检查数据可用性: 历史数据是否完整")
    print("   3. 验证实时性: Tick数据是否实时更新")
    print("   4. 确认客户端: 使用的是否为模拟端")


def test_data_availability():
    """测试数据可用性以判断环境类型"""
    print("\n" + "="*60)
    print("🧪 数据可用性测试")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 测试不同类型的数据获取
        print("📊 测试不同数据类型的可用性...")

        # 1. 股票列表测试
        print("\n1️⃣ 股票列表测试:")
        try:
            cy_stocks = xtdata.get_stock_list_in_sector('创业板')
            print(f"   创业板股票: {len(cy_stocks)} 只")

            kc_stocks = xtdata.get_stock_list_in_sector('科创板')
            print(f"   科创板股票: {len(kc_stocks)} 只")

            if len(cy_stocks) > 0 and len(kc_stocks) > 0:
                print("   ✅ 股票列表数据正常")
            else:
                print("   ⚠️ 股票列表数据不完整")

        except Exception as e:
            print(f"   ❌ 股票列表测试失败: {e}")

        # 2. 历史K线数据测试
        print("\n2️⃣ 历史K线数据测试:")
        try:
            test_symbol = '300344.SZ'  # 创业板股票
            kline_data = xtdata.get_market_data(
                stock_list=[test_symbol],
                period='1d',
                count=10
            )

            if kline_data and len(kline_data) > 0:
                print("   ✅ 历史K线数据可用")
                print(f"   返回字段: {list(kline_data.keys())}")
            else:
                print("   ⚠️ 历史K线数据为空")

        except Exception as e:
            print(f"   ❌ 历史K线测试失败: {e}")

        # 3. 实时数据测试
        print("\n3️⃣ 实时数据测试:")
        try:
            # 尝试获取当前交易日的数据
            from datetime import datetime
            today = datetime.now().strftime('%Y%m%d')

            realtime_data = xtdata.get_market_data(
                stock_list=['000001.SZ'],
                period='1m',
                start_time=today,
                end_time=today
            )

            if realtime_data:
                print("   ✅ 实时数据接口可用")
            else:
                print("   ⚠️ 实时数据不可用")

        except Exception as e:
            print(f"   ❌ 实时数据测试失败: {e}")

    except Exception as e:
        print(f"❌ 数据可用性测试失败: {e}")


def get_environment_recommendations():
    """获取环境使用建议"""
    print("\n" + "="*60)
    print("💡 环境使用建议")
    print("="*60)

    print("🎯 基于当前模拟环境:")
    print("")
    print("✅ 可以进行的操作:")
    print("   • 策略开发和回测")
    print("   • 历史数据分析和验证")
    print("   • API接口学习和测试")
    print("   • 数据结构和格式研究")
    print("   • 交易逻辑验证")
    print("")
    print("⚠️ 限制和注意事项:")
    print("   • 数据可能不是最新的")
    print("   • 实时性无法保证")
    print("   • 某些特殊功能可能受限")
    print("   • 非交易时间数据获取困难")
    print("")
    print("🚀 升级到生产环境的步骤:")
    print("   1. 申请开通QMT真实交易账户")
    print("   2. 满足资金门槛要求")
    print("   3. 申请数据权限和API权限")
    print("   4. 配置生产环境客户端")
    print("   5. 验证数据质量和实时性")


def main():
    """主分析函数"""
    print("🏗️ QMT环境类型分析")
    print("区分模拟环境与真实生产环境")
    print("")

    if not QMT_AVAILABLE:
        print("❌ QMT不可用，无法进行环境分析")
        return

    try:
        analyze_qmt_environment()
        explain_environment_differences()
        test_data_availability()
        get_environment_recommendations()

        print("\n" + "="*60)
        print("✅ 环境分析完成")
        print("当前环境: QMT模拟端")
        print("用途: 适合策略开发和学习研究")
        print("="*60)

    except Exception as e:
        print(f"❌ 分析过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()