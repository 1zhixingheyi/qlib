#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare综合测试运行器
简化测试执行流程，提供一键运行所有测试的功能

使用方法:
    python run_comprehensive_tests.py                    # 运行所有测试
    python run_comprehensive_tests.py --api              # 只运行API连接测试
    python run_comprehensive_tests.py --data-quality     # 只运行数据质量测试
    python run_comprehensive_tests.py --performance      # 只运行性能测试
    python run_comprehensive_tests.py --report           # 生成完整报告
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
from datetime import datetime

# 添加项目路径
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent.parent.parent
sys.path.append(str(project_root))

def clean_old_reports(days_old):
    """清理指定天数前的测试报告"""
    print(f"\n🧹 清理 {days_old} 天前的测试报告...")

    reports_dir = current_dir / "reports"
    if not reports_dir.exists():
        print("❌ 报告目录不存在")
        return

    import time
    cutoff_time = time.time() - (days_old * 24 * 3600)
    cleaned_count = 0

    # 清理HTML报告
    html_dir = reports_dir / "html"
    if html_dir.exists():
        for file_path in html_dir.glob("*.html"):
            if file_path.stat().st_mtime < cutoff_time:
                try:
                    file_path.unlink()
                    cleaned_count += 1
                except Exception as e:
                    print(f"⚠️ 删除HTML报告失败: {file_path}, 错误: {e}")

    # 清理JSON报告
    api_tests_dir = reports_dir / "api_tests"
    if api_tests_dir.exists():
        for file_path in api_tests_dir.glob("*.json"):
            # 保留latest开头的报告文件
            if not file_path.name.startswith("latest_") and file_path.stat().st_mtime < cutoff_time:
                try:
                    file_path.unlink()
                    cleaned_count += 1
                except Exception as e:
                    print(f"⚠️ 删除JSON报告失败: {file_path}, 错误: {e}")

    print(f"✅ 清理完成，删除了 {cleaned_count} 个旧报告文件")

def run_pytest_command(test_args, description):
    """运行pytest命令"""
    print(f"\n🚀 {description}")
    print("=" * 60)

    cmd = [sys.executable, "-m", "pytest"] + test_args
    print(f"执行命令: {' '.join(cmd)}")

    try:
        result = subprocess.run(cmd, cwd=current_dir, capture_output=False)
        return result.returncode == 0
    except KeyboardInterrupt:
        print("\n❌ 测试被用户中断")
        return False
    except Exception as e:
        print(f"\n❌ 测试执行异常: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Tushare综合测试运行器')
    parser.add_argument('--api', action='store_true', help='只运行API连接测试')
    parser.add_argument('--market-data', action='store_true', help='只运行市场数据测试')
    parser.add_argument('--financial', action='store_true', help='只运行财务数据测试')
    parser.add_argument('--data-quality', action='store_true', help='只运行数据质量测试')
    parser.add_argument('--performance', action='store_true', help='只运行性能测试')
    parser.add_argument('--error-handling', action='store_true', help='只运行错误处理测试')
    parser.add_argument('--report', action='store_true', help='生成HTML报告')
    parser.add_argument('--coverage', action='store_true', help='生成覆盖率报告')
    parser.add_argument('--clean', type=int, metavar='DAYS', help='清理指定天数前的测试报告')
    parser.add_argument('--verbose', '-v', action='store_true', help='详细输出')

    args = parser.parse_args()

    # 如果指定了清理选项，先执行清理
    if args.clean:
        clean_old_reports(args.clean)

    # 构建测试参数
    test_file = "test_tushare_comprehensive.py"
    base_args = [test_file]

    if args.verbose:
        base_args.append("-v")
    else:
        base_args.extend(["-v", "--tb=short"])

    # 添加报告选项
    if args.report:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        html_report = f"reports/html/comprehensive_test_report_{timestamp}.html"
        base_args.extend([
            f"--html={html_report}",
            "--self-contained-html"
        ])

    if args.coverage:
        base_args.extend([
            "--cov=test_tushare_comprehensive",
            "--cov-report=html:reports/coverage",
            "--cov-report=term-missing"
        ])

    # 确定要运行的测试类
    success_count = 0
    total_count = 0

    test_classes = []

    if args.api:
        test_classes.append("TestTushareAPIConnection")
    if args.market_data:
        test_classes.append("TestTushareMarketData")
    if args.financial:
        test_classes.append("TestTushareFinancialData")
    if args.data_quality:
        test_classes.append("TestTushareDataQuality")
    if args.performance:
        test_classes.append("TestTusharePerformance")
    if args.error_handling:
        test_classes.append("TestTushareErrorHandling")

    # 如果没有指定特定测试，运行所有测试
    if not test_classes and not any([args.api, args.market_data, args.financial,
                                  args.data_quality, args.performance, args.error_handling]):
        # 运行完整测试套件
        test_cmd = base_args.copy()
        if args.report or args.coverage:
            # 如果需要报告，添加特殊标记
            test_cmd.extend(["-k", "not slow"])

        success = run_pytest_command(test_cmd, "运行完整的Tushare测试套件")
        sys.exit(0 if success else 1)

    # 运行指定的测试类
    for test_class in test_classes:
        test_cmd = base_args.copy()
        test_cmd.append(f"-k")
        test_cmd.append(test_class)

        description = f"运行 {test_class} 测试"
        if run_pytest_command(test_cmd, description):
            success_count += 1
        total_count += 1

    # 输出总结
    print(f"\n{'='*60}")
    print(f"📊 测试执行总结")
    print(f"{'='*60}")
    print(f"✅ 成功: {success_count}/{total_count}")

    if args.report:
        print(f"📄 HTML报告已生成到: reports/html/ 目录")

    if args.coverage:
        print(f"📊 覆盖率报告已生成到: reports/coverage/index.html")

    sys.exit(0 if success_count == total_count else 1)

if __name__ == "__main__":
    main()