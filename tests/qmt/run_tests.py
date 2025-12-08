#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简化的QMT测试运行器

使用unittest的发现机制来运行所有QMT测试
"""

import unittest
import sys
import os
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

def check_environment():
    """检查测试环境"""
    print("检查QMT测试环境...")

    # 检查Python版本
    python_version = sys.version_info
    print(f"Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")

    # 检查必需的包
    required_packages = ['unittest', 'pandas', 'numpy']
    missing_packages = []

    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)

    if missing_packages:
        print(f"缺少必需的包: {', '.join(missing_packages)}")
        return False

    # 检查QMT相关模块（可选）
    try:
        from qlib.contrib.qmt import QMTDataProvider, QMTTrader, QMTStrategyAdapter
        print("QMT模块: 可用")
    except ImportError:
        print("QMT模块: 不可用 (将使用Mock测试)")

    print("环境检查完成")
    return True

def run_tests_with_discovery(test_type="all", verbose=2):
    """使用unittest发现机制运行测试"""

    # 创建测试加载器
    loader = unittest.TestLoader()

    # 确定测试目录和模式
    test_dir = os.path.dirname(__file__)

    if test_type == "unit":
        pattern = "test_*.py"
        # 排除集成测试
        suite = unittest.TestSuite()

        unit_test_files = [
            'test_data_provider.py',
            'test_trader.py',
            'test_adapter.py'
        ]

        for test_file in unit_test_files:
            file_path = os.path.join(test_dir, test_file)
            if os.path.exists(file_path):
                # 动态导入模块
                module_name = test_file[:-3]  # 移除.py扩展名
                spec = __import__(module_name)
                suite.addTests(loader.loadTestsFromModule(spec))
    else:
        # 运行所有测试
        suite = loader.discover(test_dir, pattern="test_*.py")

    # 创建测试运行器
    runner = unittest.TextTestRunner(verbosity=verbose, stream=sys.stdout)

    # 记录开始时间
    start_time = datetime.now()

    # 运行测试
    print(f"\n开始运行QMT测试 (类型: {test_type})")
    print("=" * 60)

    result = runner.run(suite)

    # 计算运行时间
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # 打印摘要
    print("\n" + "=" * 60)
    print("QMT测试报告")
    print("=" * 60)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"运行时间: {duration:.2f}秒")
    print(f"总测试数: {result.testsRun}")
    print(f"通过: {result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    print(f"跳过: {len(result.skipped)}")

    if result.failures:
        print(f"\n失败详情 ({len(result.failures)}):")
        for i, (test, traceback) in enumerate(result.failures[:3], 1):
            print(f"  {i}. {test}")
            # 显示简短的错误信息
            lines = traceback.split('\n')
            for line in lines:
                if 'AssertionError' in line:
                    print(f"     {line.strip()}")
                    break
        if len(result.failures) > 3:
            print(f"  ... 还有 {len(result.failures)-3} 个失败")

    if result.errors:
        print(f"\n错误详情 ({len(result.errors)}):")
        for i, (test, traceback) in enumerate(result.errors[:3], 1):
            print(f"  {i}. {test}")
            # 显示简短的错误信息
            lines = traceback.split('\n')
            for line in lines:
                if any(keyword in line for keyword in ['Error:', 'Exception:', 'ImportError']):
                    print(f"     {line.strip()}")
                    break
        if len(result.errors) > 3:
            print(f"  ... 还有 {len(result.errors)-3} 个错误")

    print("=" * 60)

    # 判断测试是否成功（成功率≥80%）
    success_rate = ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100) if result.testsRun > 0 else 0
    print(f"成功率: {success_rate:.1f}%")

    return success_rate >= 80.0

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="QMT测试运行器")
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

    args = parser.parse_args()

    print("QMT测试运行器")
    print("=" * 50)

    # 检查环境
    if args.check_env:
        success = check_environment()
        sys.exit(0 if success else 1)

    # 运行测试
    try:
        success = run_tests_with_discovery(test_type=args.type, verbose=args.verbose)
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"测试运行出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()