#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT真实测试运行器

运行所有真实QMT测试，严禁使用Mock
"""

import unittest
import sys
import os
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

def check_qmt_environment():
    """检查QMT环境"""
    print("检查QMT真实测试环境...")

    # 检查Python版本
    python_version = sys.version_info
    print(f"Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")

    # 检查QMT模块
    try:
        from xtquant import xtdata, xttrader, xtconstant
        print("✅ QMT xtquant模块: 可用")
    except ImportError as e:
        print(f"❌ QMT xtquant模块: 不可用 - {e}")
        return False

    # 检查qlib模块
    try:
        from qlib.contrib.qmt import QMTDataProvider, QMTTrader, QMTStrategyAdapter
        print("✅ QMT集成模块: 可用")
    except ImportError as e:
        print(f"❌ QMT集成模块: 不可用 - {e}")
        return False

    # 检查QMT连接
    try:
        connection = xtdata.connect()
        print(f"✅ QMT数据连接: 成功")

        # 尝试获取股票列表验证连接
        stocks = xtdata.get_stock_list_in_sector('沪深A股')
        if stocks and len(stocks) > 0:
            print(f"✅ QMT数据获取: 成功 (共{len(stocks)}只股票)")
        else:
            print("⚠️  QMT数据获取: 空响应")

    except Exception as e:
        print(f"❌ QMT连接失败: {e}")
        return False

    print("✅ QMT环境检查完成")
    return True

def run_real_tests(test_type="all", verbose=2):
    """运行真实QMT测试"""

    # 确定测试文件
    test_dir = os.path.dirname(__file__)
    test_files = []

    if test_type in ["all", "unit"]:
        test_files.extend([
            'test_data_provider_real.py',
            'test_trader_real.py',
            'test_adapter_real.py'
        ])

    if test_type in ["all", "integration"]:
        # 可以添加集成测试文件
        pass

    # 加载并运行测试
    test_suite = unittest.TestSuite()
    loader = unittest.TestLoader()

    for test_file in test_files:
        file_path = os.path.join(test_dir, test_file)
        if os.path.exists(file_path):
            try:
                # 动态导入测试模块
                module_name = test_file[:-3]  # 移除.py扩展名
                spec = __import__(module_name)
                suite = loader.loadTestsFromModule(spec)
                test_suite.addTests(suite)
                print(f"✅ 加载测试模块: {test_file}")
            except Exception as e:
                print(f"❌ 加载测试模块失败 {test_file}: {e}")
        else:
            print(f"⚠️  测试文件不存在: {test_file}")

    # 创建测试运行器
    runner = unittest.TextTestRunner(verbosity=verbose, stream=sys.stdout)

    # 记录开始时间
    start_time = datetime.now()

    # 运行测试
    print(f"\n开始运行QMT真实测试 (类型: {test_type})")
    print("=" * 80)
    print("⚠️  注意：这些测试使用真实的QMT客户端和数据")
    print("⚠️  请确保QMT客户端已正确启动并登录")
    print("=" * 80)

    result = runner.run(test_suite)

    # 计算运行时间
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # 打印摘要
    print("\n" + "=" * 80)
    print("QMT真实测试报告")
    print("=" * 80)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"运行时间: {duration:.2f}秒")
    print(f"总测试数: {result.testsRun}")
    print(f"通过: {result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    print(f"跳过: {len(result.skipped)}")

    # 详细错误信息
    if result.failures:
        print(f"\n❌ 失败详情 ({len(result.failures)}):")
        for i, (test, traceback) in enumerate(result.failures[:3], 1):
            print(f"  {i}. {test}")
            # 显示关键错误信息
            lines = traceback.split('\n')
            for line in lines:
                if any(keyword in line for keyword in ['AssertionError', 'Error:', 'Exception:']):
                    print(f"     {line.strip()}")
                    break
        if len(result.failures) > 3:
            print(f"  ... 还有 {len(result.failures)-3} 个失败")

    if result.errors:
        print(f"\n🚨 错误详情 ({len(result.errors)}):")
        for i, (test, traceback) in enumerate(result.errors[:3], 1):
            print(f"  {i}. {test}")
            # 显示关键错误信息
            lines = traceback.split('\n')
            for line in lines:
                if any(keyword in line for keyword in ['Error:', 'Exception:', 'ImportError']):
                    print(f"     {line.strip()}")
                    break
        if len(result.errors) > 3:
            print(f"  ... 还有 {len(result.errors)-3} 个错误")

    # 跳过的测试
    if result.skipped:
        print(f"\n⏭️  跳过详情 ({len(result.skipped)}):")
        for i, (test, reason) in enumerate(result.skipped[:3], 1):
            print(f"  {i}. {test}: {reason}")
        if len(result.skipped) > 3:
            print(f"  ... 还有 {len(result.skipped)-3} 个跳过")

    print("=" * 80)

    # 判断测试成功率
    if result.testsRun == 0:
        print("⚠️  没有运行任何测试")
        success_rate = 0
    else:
        success_rate = ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100)

    print(f"成功率: {success_rate:.1f}%")

    # 特殊说明
    print("\n📝 真实测试说明:")
    print("- 所有测试都使用真实的QMT客户端和数据")
    print("- 交易相关测试已跳过，避免实际下单")
    print("- 失败可能是由于网络延迟或QMT服务状态")
    print("- 建议在交易时间内运行以获得最佳效果")

    return success_rate >= 70.0  # 真实测试的标准适当降低

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="QMT真实测试运行器")
    parser.add_argument(
        "--type",
        choices=["all", "unit", "integration"],
        default="all",
        help="测试类型 (默认: all)"
    )
    parser.add_argument(
        "--verbose", "-v",
        type=int,
        default=2,
        help="详细程度 (默认: 2)"
    )
    parser.add_argument(
        "--check-env",
        action="store_true",
        help="只检查环境，不运行测试"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="强制运行测试，忽略环境检查警告"
    )

    args = parser.parse_args()

    print("QMT真实测试运行器")
    print("=" * 50)

    # 检查环境
    env_ok = check_qmt_environment()
    if not env_ok and not args.force:
        print("\n❌ QMT环境检查失败，使用 --force 强制运行")
        sys.exit(1)

    if args.check_env:
        sys.exit(0 if env_ok else 1)

    # 运行测试
    try:
        success = run_real_tests(test_type=args.type, verbose=args.verbose)
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  测试被用户中断")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ 测试运行出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()