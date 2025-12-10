#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tushare测试报告查看工具

Author: Claude Code Assistant
Date: 2025-01-10
"""

import os
import sys
import subprocess
import webbrowser
from pathlib import Path
from datetime import datetime

def get_latest_report(report_dir, pattern="*"):
    """获取最新的报告文件"""
    report_path = Path(report_dir)
    if not report_path.exists():
        return None

    files = list(report_path.glob(pattern))
    if not files:
        return None

    latest_file = max(files, key=lambda f: f.stat().st_mtime)
    return latest_file

def open_html_report(file_path):
    """在浏览器中打开HTML报告"""
    try:
        webbrowser.open(f"file://{file_path.absolute()}")
        print(f"🌐 已在浏览器中打开: {file_path}")
        return True
    except Exception as e:
        print(f"❌ 无法打开报告: {e}")
        return False

def list_reports(report_type="all"):
    """列出Tushare报告"""
    base_dir = Path(__file__).parent / "reports"

    if not base_dir.exists():
        print(f"❌ 报告目录不存在: {base_dir}")
        return

    print(f"\n📋 Tushare 模块报告列表:")
    print("=" * 50)

    report_types = {
        "coverage": "覆盖率报告",
        "performance": "性能报告",
        "unit": "单元测试报告",
        "integration": "集成测试报告"
    }

    if report_type == "all":
        report_dirs = [base_dir / rt for rt in report_types.keys() if (base_dir / rt).exists()]
    else:
        report_dirs = [base_dir / report_type] if (base_dir / report_type).exists() else []

    for report_dir in report_dirs:
        if report_dir.exists():
            print(f"\n📁 {report_types.get(report_dir.name, report_dir.name)}:")
            files = list(report_dir.glob("*"))
            for file in sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)[:5]:
                mod_time = datetime.fromtimestamp(file.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                size = file.stat().st_size
                size_str = f"{size/1024:.1f}KB" if size < 1024*1024 else f"{size/(1024*1024):.1f}MB"
                print(f"   📄 {file.name} ({mod_time}, {size_str})")

def view_latest_report(report_type="coverage"):
    """查看最新的Tushare报告"""
    base_dir = Path(__file__).parent / "reports"
    report_dir = base_dir / report_type

    latest_file = get_latest_report(report_dir)
    if not latest_file:
        print(f"❌ 未找到Tushare模块的 {report_type} 报告")
        return

    print(f"📄 找到最新报告: {latest_file}")

    if latest_file.suffix == '.html':
        open_html_report(latest_file)
    elif latest_file.suffix in ['.xml', '.json']:
        print(f"📄 报告文件: {latest_file}")
        print(f"   类型: XML/JSON 格式，可用专用工具查看")

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="Tushare测试报告查看工具")
    parser.add_argument("--type", "-t", default="coverage",
                       choices=["coverage", "performance", "unit", "integration", "all"],
                       help="报告类型 (默认: coverage)")
    parser.add_argument("--list", "-l", action="store_true",
                       help="列出报告文件")
    parser.add_argument("--view", "-v", action="store_true",
                       help="查看最新报告")

    args = parser.parse_args()

    print("🔍 Tushare测试报告查看工具")
    print("=" * 50)

    if args.list:
        list_reports(args.type)

    elif args.view:
        view_latest_report(args.type)

    else:
        # 默认显示帮助和最新报告信息
        print("使用示例:")
        print("  python view_reports.py --list                    # 列出所有报告")
        print("  python view_reports.py --view                    # 查看最新覆盖率报告")
        print("  python view_reports.py --view --type performance # 查看最新性能报告")
        print()

        # 显示最新报告摘要
        base_dir = Path(__file__).parent / "reports"
        report_types = ["coverage", "performance"]

        if base_dir.exists():
            print("\n📊 最新报告摘要:")
            for report_type in report_types:
                latest = get_latest_report(base_dir / report_type)
                if latest:
                    mod_time = datetime.fromtimestamp(latest.stat().st_mtime).strftime("%m-%d %H:%M")
                    print(f"   {report_type:10}: {latest.name:30} ({mod_time})")
                else:
                    print(f"   {report_type:10}: {'无报告':30}")

if __name__ == "__main__":
    main()