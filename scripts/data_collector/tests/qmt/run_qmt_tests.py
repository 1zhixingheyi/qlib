#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT数据收集器测试运行器
提供便捷的测试执行和报告生成功能

Author: Claude Code Assistant
Date: 2025-01-10
"""

import sys
import os
import time
import argparse
from pathlib import Path
from datetime import datetime
import subprocess
import importlib.util

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent.parent))

def check_dependencies():
    """检查测试依赖"""
    required_packages = [
        'pytest',
        'pandas',
        'numpy',
        'psutil'
    ]

    missing_packages = []
    for package in required_packages:
        if package == 'psutil':
            spec = importlib.util.find_spec('psutil')
        else:
            spec = importlib.util.find_spec(package)

        if spec is None:
            missing_packages.append(package)

    if missing_packages:
        print(f"❌ 缺少依赖包: {', '.join(missing_packages)}")
        print("请运行: pip install " + " ".join(missing_packages))
        return False

    print("✅ 所有依赖包检查通过")
    return True

def run_test_suite(test_type="all", verbose=False):
    """运行测试套件"""

    test_files = [
        "test_qmt_comprehensive.py",
        "test_qmt_benchmarks.py"
    ]

    markers = {
        "unit": "-m unit",
        "integration": "-m integration",
        "performance": "-m performance",
        "benchmark": "-m benchmark",
        "error_handling": "-m 'not benchmark and not performance'",
        "data_quality": "-m data_quality"
    }

    print("=" * 80)
    print("🚀 QMT数据收集器测试运行器")
    print("=" * 80)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"测试类型: {test_type}")
    print(f"详细输出: {verbose}")
    print("=" * 80)

    total_tests = 0
    total_passed = 0
    total_failed = 0
    total_skipped = 0

    start_time = time.time()

    for test_file in test_files:
        print(f"\n📋 运行测试文件: {test_file}")
        print("-" * 60)

        # 构建pytest命令
        cmd = ["python", "-m", "pytest", test_file]

        if verbose:
            cmd.append("-v")
        else:
            cmd.append("-q")

        cmd.append("--tb=short")

        # 添加标记
        if test_type in markers:
            cmd.extend(markers[test_type].split())
        elif test_type == "all":
            pass  # 运行所有测试
        else:
            print(f"⚠️  未知测试类型: {test_type}")
            continue

        try:
            # 运行测试
            result = subprocess.run(
                cmd,
                cwd=str(CUR_DIR),
                capture_output=True,
                text=True,
                timeout=300  # 5分钟超时
            )

            # 解析输出
            output = result.stdout + result.stderr

            # 统计测试结果
            if "passed" in output:
                passed_count = output.count("passed")
                total_passed += passed_count
                print(f"✅ 通过: {passed_count}")

            if "failed" in output:
                failed_count = output.count("failed")
                total_failed += failed_count
                print(f"❌ 失败: {failed_count}")

            if "skipped" in output:
                skipped_count = output.count("skipped")
                total_skipped += skipped_count
                print(f"⏭️  跳过: {skipped_count}")

            total_tests = total_passed + total_failed + total_skipped

            # 显示简要输出
            if result.returncode != 0:
                print("❌ 测试执行失败")
                if verbose:
                    print("错误输出:")
                    print(result.stderr)
            else:
                print("✅ 测试执行成功")

        except subprocess.TimeoutExpired:
            print(f"⏰ 测试超时: {test_file}")
            total_failed += 1
        except Exception as e:
            print(f"❌ 测试执行异常: {e}")
            total_failed += 1

    end_time = time.time()
    duration = end_time - start_time

    # 生成测试总结
    print("\n" + "=" * 80)
    print("📊 测试执行总结")
    print("=" * 80)
    print(f"总测试数: {total_tests}")
    print(f"通过: {total_passed} ✅")
    print(f"失败: {total_failed} ❌")
    print(f"跳过: {total_skipped} ⏭️")
    print(f"执行时间: {duration:.2f} 秒")
    print(f"成功率: {total_passed/total_tests*100:.1f}%" if total_tests > 0 else "成功率: N/A")

    if total_failed == 0:
        print("\n🎉 所有测试通过！")
    else:
        print(f"\n⚠️  {total_failed} 个测试失败")

    print("=" * 80)

    return total_failed == 0

def generate_coverage_report():
    """生成测试覆盖率报告"""
    print("\n📈 生成测试覆盖率报告...")

    try:
        # 尝试运行覆盖率测试
        cmd = [
            "python", "-m", "pytest",
            "--cov=../qmt",
            "--cov-report=term-missing",
            "--cov-report=html:htmlcov",
            "--cov-report=xml",
            "test_qmt_comprehensive.py"
        ]

        result = subprocess.run(
            cmd,
            cwd=str(CUR_DIR),
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            print("✅ 覆盖率报告生成完成")
            print("📁 HTML报告: scripts/data_collector/tests/htmlcov/index.html")
        else:
            print("⚠️  覆盖率报告生成失败")
            if "module not found" in result.stderr:
                print("💡 提示: 安装pytest-cov以生成覆盖率报告")
                print("   pip install pytest-cov")

    except Exception as e:
        print(f"❌ 覆盖率生成异常: {e}")

def benchmark_report():
    """生成性能基准报告"""
    print("\n⚡ 运行性能基准测试...")

    try:
        cmd = [
            "python", "-m", "pytest",
            "test_qmt_benchmarks.py",
            "-v",
            "-m benchmark",
            "--tb=short"
        ]

        result = subprocess.run(
            cmd,
            cwd=str(CUR_DIR),
            capture_output=True,
            text=True
        )

        print("📊 性能基准测试结果:")
        print(result.stdout)

    except Exception as e:
        print(f"❌ 性能基准测试异常: {e}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="QMT数据收集器测试运行器")
    parser.add_argument(
        "--type",
        choices=["all", "unit", "integration", "performance", "benchmark", "error_handling", "data_quality"],
        default="all",
        help="指定要运行的测试类型"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="显示详细输出"
    )
    parser.add_argument(
        "--coverage", "-c",
        action="store_true",
        help="生成测试覆盖率报告"
    )
    parser.add_argument(
        "--benchmark", "-b",
        action="store_true",
        help="运行性能基准测试"
    )

    args = parser.parse_args()

    # 检查依赖
    if not check_dependencies():
        sys.exit(1)

    # 运行测试
    success = run_test_suite(args.type, args.verbose)

    # 生成额外报告
    if args.coverage:
        generate_coverage_report()

    if args.benchmark:
        benchmark_report()

    # 返回结果
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()