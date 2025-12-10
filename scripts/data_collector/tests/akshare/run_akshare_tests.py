#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AKShare数据采集器测试运行器
提供便捷的测试执行和报告生成功能

Author: Claude Code Assistant
Date: 2025-01-10
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
from datetime import datetime

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent.parent  # tests目录
PROJECT_ROOT = CUR_DIR.parent.parent  # qlib目录
AKSHARE_DIR = CUR_DIR / "akshare"  # akshare模块目录
sys.path.insert(0, str(PROJECT_ROOT))

def run_test_command(cmd, description):
    """运行测试命令"""
    print(f"\n{'='*60}")
    print(f"🧪 {description}")
    print(f"{'='*60}")
    print(f"执行命令: {' '.join(cmd)}")
    print("-" * 60)

    try:
        # 确保日志目录存在
        log_dir = CUR_DIR / "logs" / "pytest"
        log_dir.mkdir(parents=True, exist_ok=True)

        # 运行测试
        result = subprocess.run(cmd, cwd=CUR_DIR, capture_output=False, text=True)

        if result.returncode == 0:
            print(f"\n✅ {description} - 成功")
            # 输出报告保存位置（如果有）
            report_files = [arg for arg in cmd if any(arg.startswith(prefix) for prefix in ["--junitxml=", "--cov-report=", "--benchmark-", "--html="])]
            for report_file in report_files:
                if "=" in report_file:
                    report_path = report_file.split("=")[1]
                    print(f"📄 测试报告已保存: {report_path}")
        else:
            print(f"\n❌ {description} - 失败 (返回码: {result.returncode})")

        return result.returncode == 0

    except Exception as e:
        print(f"\n💥 {description} - 异常: {e}")
        return False

def run_unit_tests():
    """运行单元测试"""
    # 确保报告目录存在
    reports_dir = AKSHARE_DIR / "reports" / "unit"
    reports_dir.mkdir(parents=True, exist_ok=True)

    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    cmd = [
        sys.executable, "-m", "pytest",
        "test_collector_unit.py",
        "test_collector_comprehensive.py",
        "-m", "unit",
        "-v",
        "--tb=short",
        f"--junitxml={reports_dir}/unit_test_results_{timestamp}.xml",
        f"--html={reports_dir}/unit_test_report_{timestamp}.html"
    ]
    return run_test_command(cmd, "AKShare单元测试")

def run_integration_tests():
    """运行集成测试"""
    # 确保报告目录存在
    reports_dir = AKSHARE_DIR / "reports" / "integration"
    reports_dir.mkdir(parents=True, exist_ok=True)

    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    cmd = [
        sys.executable, "-m", "pytest",
        "test_integration_real.py",
        "-m", "integration and not slow",
        "-v",
        "--tb=short",
        f"--junitxml={reports_dir}/integration_test_results_{timestamp}.xml",
        f"--html={reports_dir}/integration_test_report_{timestamp}.html"
    ]
    return run_test_command(cmd, "AKShare集成测试（非慢速）")

def run_performance_tests():
    """运行性能测试"""
    # 确保报告目录存在
    reports_dir = AKSHARE_DIR / "reports" / "performance"
    reports_dir.mkdir(parents=True, exist_ok=True)

    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    cmd = [
        sys.executable, "-m", "pytest",
        "test_performance_benchmark.py",
        "-m", "performance",
        "-v",
        "--tb=short",
        f"--benchmark-only",
        f"--benchmark-json={reports_dir}/benchmark_{timestamp}.json",
        f"--benchmark-html={reports_dir}/benchmark_{timestamp}.html"
    ]
    return run_test_command(cmd, "AKShare性能基准测试")

def run_coverage_tests():
    """运行覆盖率测试"""
    # 检查是否安装了pytest-cov
    try:
        import pytest_cov
        coverage_available = True
    except ImportError:
        coverage_available = False

    if not coverage_available:
        print("⚠️ pytest-cov 未安装，跳过覆盖率测试")
        print("   安装命令: pip install pytest-cov")
        return False

    # 确保报告目录存在
    reports_dir = AKSHARE_DIR / "reports" / "coverage"
    reports_dir.mkdir(parents=True, exist_ok=True)

    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    cmd = [
        sys.executable, "-m", "pytest",
        "akshare/",
        "--cov=scripts/data_collector/akshare",
        "--cov-report=term-missing",
        f"--cov-report=html:{reports_dir}/html_{timestamp}",
        f"--cov-report=xml:{reports_dir}/coverage_{timestamp}.xml",
        "--cov-fail-under=70",
        "-v",
        "--tb=short",
        f"--junitxml={reports_dir}/junit_{timestamp}.xml"
    ]
    return run_test_command(cmd, "AKShare覆盖率测试")

def run_all_tests():
    """运行所有测试"""
    print("🚀 开始运行所有AKShare测试...")

    results = {
        "单元测试": run_unit_tests(),
        "集成测试": run_integration_tests(),
        "性能测试": run_performance_tests(),
        "覆盖率测试": run_coverage_tests()
    }

    # 生成测试报告摘要
    print(f"\n{'='*60}")
    print("📊 测试结果摘要")
    print(f"{'='*60}")

    for test_type, success in results.items():
        status = "✅ 通过" if success else "❌ 失败"
        print(f"{test_type:12} : {status}")

    total_tests = len(results)
    passed_tests = sum(results.values())
    success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0

    print(f"\n总计: {passed_tests}/{total_tests} 测试套件通过 ({success_rate:.1f}%)")

    if passed_tests == total_tests:
        print("🎉 所有测试套件都通过了！")
        return True
    else:
        print("⚠️ 部分测试套件失败，请检查上述输出")
        return False

def run_quick_tests():
    """运行快速测试（跳过慢速和网络测试）"""
    cmd = [
        sys.executable, "-m", "pytest",
        "test_collector_unit.py",
        "test_collector_comprehensive.py",
        "-m", "unit and not slow and not network",
        "-v",
        "--tb=short"
    ]
    return run_test_command(cmd, "AKShare快速测试")

def check_environment():
    """检查测试环境"""
    print(f"🔍 检查测试环境...")

    # 检查Python版本
    python_version = sys.version.split()[0]
    print(f"Python版本: {python_version}")

    # 检查项目路径
    print(f"项目路径: {PROJECT_ROOT}")
    print(f"测试目录: {CUR_DIR}")

    # 检查关键依赖
    dependencies = [
        ("pytest", "测试框架"),
        ("pandas", "数据处理"),
        ("numpy", "数值计算"),
        ("loguru", "日志记录")
    ]

    for module, desc in dependencies:
        try:
            __import__(module)
            print(f"✅ {module} - {desc}")
        except ImportError:
            print(f"❌ {module} - {desc} - 未安装")

    # 检查AKShare
    try:
        import akshare as ak
        print(f"✅ akshare - 数据源 ({ak.__version__})")
    except ImportError:
        print(f"❌ akshare - 数据源 - 未安装")
        print("   安装命令: pip install akshare")
        return False

    # 检查测试目录结构
    required_dirs = ["akshare", "logs"]
    for dir_name in required_dirs:
        dir_path = CUR_DIR / dir_name
        if dir_path.exists():
            print(f"✅ {dir_name}/ - 目录存在")
        else:
            print(f"⚠️ {dir_name}/ - 目录不存在，将自动创建")
            dir_path.mkdir(parents=True, exist_ok=True)

    print("✅ 环境检查完成")
    return True

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="AKShare数据采集器测试运行器")
    parser.add_argument("--check", action="store_true", help="检查测试环境")
    parser.add_argument("--unit", action="store_true", help="运行单元测试")
    parser.add_argument("--integration", action="store_true", help="运行集成测试")
    parser.add_argument("--performance", action="store_true", help="运行性能测试")
    parser.add_argument("--coverage", action="store_true", help="运行覆盖率测试")
    parser.add_argument("--quick", action="store_true", help="运行快速测试")
    parser.add_argument("--all", action="store_true", help="运行所有测试")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")

    args = parser.parse_args()

    # 显示标题
    print(f"🧪 AKShare数据采集器测试套件")
    print(f"⏰ 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # 环境检查
    if not check_environment():
        print("❌ 环境检查失败，请安装缺少的依赖")
        return 1

    # 根据参数运行相应的测试
    success = True

    if args.check:
        # 只进行环境检查
        pass
    elif args.unit:
        success = run_unit_tests()
    elif args.integration:
        success = run_integration_tests()
    elif args.performance:
        success = run_performance_tests()
    elif args.coverage:
        success = run_coverage_tests()
    elif args.quick:
        success = run_quick_tests()
    elif args.all:
        success = run_all_tests()
    else:
        # 默认运行快速测试
        print("未指定测试类型，运行快速测试...")
        success = run_quick_tests()

    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())