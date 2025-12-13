#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试运行脚本
运行所有单元测试和集成测试
"""

import sys
import unittest
from pathlib import Path
import time

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def run_all_tests():
    """运行所有测试"""
    print("🧪 开始运行测试套件...")
    print("=" * 60)

    # 发现并加载测试
    loader = unittest.TestLoader()
    start_dir = Path(__file__).parent
    suite = loader.discover(start_dir, pattern="test_*.py")

    # 运行测试
    runner = unittest.TextTestRunner(
        verbosity=2,
        stream=sys.stdout,
        buffer=True
    )

    start_time = time.time()
    result = runner.run(suite)
    end_time = time.time()

    # 输出测试结果摘要
    print("\n" + "=" * 60)
    print("📊 测试结果摘要:")
    print(f"  总测试数: {result.testsRun}")
    print(f"  成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  失败: {len(result.failures)}")
    print(f"  错误: {len(result.errors)}")
    print(f"  跳过: {len(result.skipped) if hasattr(result, 'skipped') else 0}")
    print(f"  耗时: {end_time - start_time:.2f}秒")

    if result.failures:
        print("\n❌ 失败的测试:")
        for test, traceback in result.failures:
            print(f"  - {test}")

    if result.errors:
        print("\n💥 错误的测试:")
        for test, traceback in result.errors:
            print(f"  - {test}")

    success_rate = (result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun

    print(f"\n🎯 测试通过率: {success_rate:.1%}")

    if success_rate == 1.0:
        print("🎉 所有测试通过!")
        return 0
    else:
        print("⚠️  部分测试失败，请检查代码")
        return 1


def run_unit_tests():
    """只运行单元测试"""
    print("🔬 运行单元测试...")
    test_modules = [
        "test_scheduler",
    ]

    suite = unittest.TestSuite()
    loader = unittest.TestLoader()

    for module in test_modules:
        try:
            suite.addTests(loader.loadTestsFromName(module))
        except Exception as e:
            print(f"⚠️  无法加载测试模块 {module}: {e}")

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return 0 if result.wasSuccessful() else 1


def run_integration_tests():
    """只运行集成测试"""
    print("🔗 运行集成测试...")
    test_modules = [
        "test_integration",
    ]

    suite = unittest.TestSuite()
    loader = unittest.TestLoader()

    for module in test_modules:
        try:
            suite.addTests(loader.loadTestsFromName(module))
        except Exception as e:
            print(f"⚠️  无法加载测试模块 {module}: {e}")

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return 0 if result.wasSuccessful() else 1


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="运行测试套件")
    parser.add_argument(
        "--unit",
        action="store_true",
        help="只运行单元测试"
    )
    parser.add_argument(
        "--integration",
        action="store_true",
        help="只运行集成测试"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="详细输出"
    )

    args = parser.parse_args()

    if args.unit:
        return run_unit_tests()
    elif args.integration:
        return run_integration_tests()
    else:
        return run_all_tests()


if __name__ == "__main__":
    sys.exit(main())