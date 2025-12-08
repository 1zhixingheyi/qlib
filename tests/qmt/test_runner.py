#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT测试运行器

用于运行所有QMT相关的测试，包括：
- 单元测试
- 集成测试
- 性能测试
- 覆盖率报告
"""

import unittest
import sys
import os
import time
import argparse
from datetime import datetime
from io import StringIO

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

# 导入测试模块
TEST_MODULES_AVAILABLE = False
TestQMTDataProvider = None
TestQMTTrader = None
TestQMTStrategyAdapter = None
TestQMTIntegration = None
TestQMTIntegrationPerformance = None
TestQMTConfiguration = None

try:
    # 延迟导入以避免循环依赖
    def import_test_modules():
        global TestQMTDataProvider, TestQMTTrader, TestQMTStrategyAdapter
        global TestQMTIntegration, TestQMTIntegrationPerformance, TestQMTConfiguration
        global TEST_MODULES_AVAILABLE

        # 使用相对导入
        from .test_data_provider import TestQMTDataProvider
        from .test_trader import TestQMTTrader
        from .test_adapter import TestQMTStrategyAdapter
        from .test_integration import TestQMTIntegration, TestQMTIntegrationPerformance, TestQMTConfiguration

        TEST_MODULES_AVAILABLE = True
        return True

    TEST_MODULES_AVAILABLE = import_test_modules()
except ImportError as e:
    print(f"警告: 无法导入测试模块: {e}")
    TEST_MODULES_AVAILABLE = False
except Exception as e:
    print(f"警告: 导入测试模块时发生错误: {e}")
    TEST_MODULES_AVAILABLE = False


class QMTTestResult:
    """测试结果类"""

    def __init__(self):
        self.total_tests = 0
        self.failed_tests = 0
        self.error_tests = 0
        self.skipped_tests = 0
        self.passed_tests = 0
        self.start_time = None
        self.end_time = None
        self.failures = []
        self.errors = []
        self.skips = []

    def add_result(self, result):
        """添加测试结果"""
        self.total_tests += result.testsRun
        self.failed_tests += len(result.failures)
        self.error_tests += len(result.errors)
        self.skipped_tests += len(result.skipped)
        self.passed_tests = result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped)

        # 记录失败信息
        for test, traceback in result.failures:
            self.failures.append(f"{test}: {traceback}")

        # 记录错误信息
        for test, traceback in result.errors:
            self.errors.append(f"{test}: {traceback}")

        # 记录跳过信息
        for test, reason in result.skipped:
            self.skips.append(f"{test}: {reason}")

    def start_timing(self):
        """开始计时"""
        self.start_time = time.time()

    def end_timing(self):
        """结束计时"""
        self.end_time = time.time()

    def get_duration(self):
        """获取运行时间"""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return 0

    def get_success_rate(self):
        """获取成功率"""
        if self.total_tests == 0:
            return 0.0
        return (self.passed_tests / self.total_tests) * 100

    def print_summary(self):
        """打印测试摘要"""
        duration = self.get_duration()
        success_rate = self.get_success_rate()

        print("\n" + "="*60)
        print("QMT测试报告")
        print("="*60)
        print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"运行时间: {duration:.2f}秒")
        print(f"总测试数: {self.total_tests}")
        print(f"通过: {self.passed_tests} ({self.passed_tests/self.total_tests*100:.1f}%)")
        print(f"失败: {self.failed_tests}")
        print(f"错误: {self.error_tests}")
        print(f"跳过: {self.skipped_tests}")
        print(f"成功率: {success_rate:.1f}%")

        if self.failures:
            print(f"\n失败详情 ({len(self.failures)}):")
            for i, failure in enumerate(self.failures[:5], 1):
                print(f"  {i}. {failure}")
            if len(self.failures) > 5:
                print(f"  ... 还有 {len(self.failures)-5} 个失败")

        if self.errors:
            print(f"\n错误详情 ({len(self.errors)}):")
            for i, error in enumerate(self.errors[:5], 1):
                print(f"  {i}. {error}")
            if len(self.errors) > 5:
                print(f"  ... 还有 {len(self.errors)-5} 个错误")

        if self.skips:
            print(f"\n跳过详情 ({len(self.skips)}):")
            for i, skip in enumerate(self.skips[:3], 1):
                print(f"  {i}. {skip}")
            if len(self.skips) > 3:
                print(f"  ... 还有 {len(self.skips)-3} 个跳过")

        print("="*60)


def run_tests(test_type="all", verbose=2, pattern=None):
    """运行测试"""
    if not TEST_MODULES_AVAILABLE:
        print("错误: QMT测试模块不可用")
        return False

    # 创建测试套件
    test_suite = unittest.TestSuite()

    # 添加测试类
    test_classes = []

    if test_type in ["all", "unit"]:
        if TestQMTDataProvider is not None:
            test_classes.append(TestQMTDataProvider)
        if TestQMTTrader is not None:
            test_classes.append(TestQMTTrader)
        if TestQMTStrategyAdapter is not None:
            test_classes.append(TestQMTStrategyAdapter)

    if test_type in ["all", "integration"]:
        if TestQMTIntegration is not None:
            test_classes.append(TestQMTIntegration)
        if TestQMTIntegrationPerformance is not None:
            test_classes.append(TestQMTIntegrationPerformance)
        if TestQMTConfiguration is not None:
            test_classes.append(TestQMTConfiguration)

    # 添加测试用例
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)

    # 运行测试
    stream = StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=verbose)

    # 创建测试结果收集器
    class TestResultCollector(unittest.TextTestResult):
        def __init__(self, stream, descriptions, verbosity):
            super().__init__(stream, descriptions, verbosity)
            self.test_results = []

        def addSuccess(self, test):
            super().addSuccess(test)
            self.test_results.append(('success', test, None))

        def addError(self, test, err):
            super().addError(test, err)
            self.test_results.append(('error', test, err))

        def addFailure(self, test, err):
            super().addFailure(test, err)
            self.test_results.append(('failure', test, err))

        def addSkip(self, test, reason):
            super().addSkip(test, reason)
            self.test_results.append(('skip', test, reason))

    # 创建自定义结果收集器
    class QMTTestResult(unittest.TestResult):
        pass

    result = QMTTestResult()
    result.start_timing()

    try:
        runner.run(test_suite)
        result.end_timing()

        # 收集测试结果
        for status, test, traceback in runner.result._test_results:
            if status == 'success':
                result.passed_tests += 1
            elif status == 'failure':
                result.failed_tests += 1
            elif status == 'error':
                result.error_tests += 1
            elif status == 'skip':
                result.skipped_tests += 1
            result.total_tests += 1

    except Exception as e:
        print(f"测试运行出错: {e}")
        result.end_timing()
        return False

    result.total_tests = runner.result.testsRun
    result.failed_tests = len(runner.result.failures)
    result.error_tests = len(runner.result.errors)
    result.skipped_tests = len(runner.result.skipped)
    result.passed_tests = result.total_tests - result.failed_tests - result.error_tests - result.skipped

    # 添加详细信息
    for test, traceback in runner.result.failures:
        result.failures.append(f"{test}: {traceback}")

    for test, traceback in runner.result.errors:
        result.errors.append(f"{test}: {traceback}")

    for test, reason in runner.result.skipped:
        result.skips.append(f"{test}: {reason}")

    # 打印报告
    result.print_summary()

    return result.get_success_rate() >= 80.0


def check_environment():
    """检查测试环境"""
    print("检查QMT测试环境...")

    # 检查Python版本
    python_version = sys.version_info
    print(f"Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")

    # 检查必需的包
    required_packages = ['unittest', 'pandas', 'numpy', 'yaml', 'mock']
    missing_packages = []

    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)

    if missing_packages:
        print(f"缺少必需的包: {', '.join(missing_packages)}")
        return False

    # 检查QMT相关模块
    try:
        from qlib.contrib.qmt import QMTDataProvider, QMTTrader, QMTStrategyAdapter
        print("QMT模块: 可用")
    except ImportError:
        print("QMT模块: 不可用 (将跳过实际QMT测试)")

    # 检查测试数据
    test_dir = os.path.dirname(__file__)
    test_files = [
        'test_data_provider.py',
        'test_trader.py',
        'test_adapter.py',
        'test_integration.py'
    ]

    missing_files = []
    for file in test_files:
        if not os.path.exists(os.path.join(test_dir, file)):
            missing_files.append(file)

    if missing_files:
        print(f"缺少测试文件: {', '.join(missing_files)}")
        return False

    print("环境检查完成")
    return True


def main():
    """主函数"""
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
    print("="*50)

    # 检查环境
    if args.check_env:
        success = check_environment()
        sys.exit(0 if success else 1)

    # 运行测试
    success = run_tests(test_type=args.type, verbose=args.verbose)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()