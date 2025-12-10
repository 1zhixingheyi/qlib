#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试报告查看工具
提供便捷的报告查看和管理功能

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

    # 按修改时间排序，返回最新的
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

def list_reports(module="akshare", report_type="all"):
    """列出指定模块的报告"""
    base_dir = Path(__file__).parent
    module_dir = base_dir / module

    if not module_dir.exists():
        print(f"❌ 模块目录不存在: {module_dir}")
        return

    print(f"\n📋 {module.upper()} 模块报告列表:")
    print("=" * 60)

    report_types = {
        "coverage": "覆盖率报告",
        "performance": "性能报告",
        "unit": "单元测试报告",
        "integration": "集成测试报告"
    }

    if report_type == "all":
        report_dirs = [module_dir / rt for rt in report_types.keys() if (module_dir / rt).exists()]
    else:
        report_dirs = [module_dir / report_type] if (module_dir / report_type).exists() else []

    for report_dir in report_dirs:
        if report_dir.exists():
            print(f"\n📁 {report_types.get(report_dir.name, report_dir.name)}:")
            files = list(report_dir.glob("*"))
            for file in sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)[:5]:  # 显示最近5个
                mod_time = datetime.fromtimestamp(file.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                size = file.stat().st_size
                size_str = f"{size/1024:.1f}KB" if size < 1024*1024 else f"{size/(1024*1024):.1f}MB"
                print(f"   📄 {file.name} ({mod_time}, {size_str})")

def view_latest_report(module="akshare", report_type="coverage"):
    """查看最新的报告"""
    base_dir = Path(__file__).parent
    report_dir = base_dir / module / report_type

    latest_file = get_latest_report(report_dir)
    if not latest_file:
        print(f"❌ 未找到 {module} 模块的 {report_type} 报告")
        return

    print(f"📄 找到最新报告: {latest_file}")

    if latest_file.suffix == '.html':
        open_html_report(latest_file)
    elif latest_file.suffix in ['.xml', '.json']:
        print(f"📄 报告文件: {latest_file}")
        print(f"   类型: XML/JSON 格式，可用专用工具查看")
        # 尝试用文本编辑器打开
        try:
            if sys.platform == "win32":
                os.startfile(latest_file)
            elif sys.platform == "darwin":
                subprocess.run(["open", str(latest_file)])
            else:
                subprocess.run(["xdg-open", str(latest_file)])
        except Exception as e:
            print(f"⚠️ 无法自动打开文件: {e}")

def clean_old_reports(module="akshare", days_to_keep=30):
    """清理旧报告"""
    base_dir = Path(__file__).parent
    module_dir = base_dir / module

    if not module_dir.exists():
        print(f"❌ 模块目录不存在: {module_dir}")
        return

    cutoff_time = datetime.now().timestamp() - (days_to_keep * 24 * 3600)
    deleted_count = 0

    for report_dir in module_dir.iterdir():
        if report_dir.is_dir():
            for file_path in report_dir.glob("*"):
                if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
                    try:
                        file_path.unlink()
                        deleted_count += 1
                        print(f"🗑️ 已删除: {file_path.relative_to(base_dir)}")
                    except Exception as e:
                        print(f"⚠️ 无法删除 {file_path}: {e}")

    print(f"✅ 清理完成，删除了 {deleted_count} 个旧报告文件")

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="测试报告查看工具")
    parser.add_argument("--module", "-m", default="akshare",
                       choices=["akshare", "qmt", "tushare"],
                       help="指定模块 (默认: akshare)")
    parser.add_argument("--type", "-t", default="coverage",
                       choices=["coverage", "performance", "unit", "integration", "all"],
                       help="报告类型 (默认: coverage)")
    parser.add_argument("--list", "-l", action="store_true",
                       help="列出报告文件")
    parser.add_argument("--view", "-v", action="store_true",
                       help="查看最新报告")
    parser.add_argument("--clean", "-c", type=int, metavar="DAYS",
                       help="清理N天前的报告")
    parser.add_argument("--open", "-o", metavar="FILE",
                       help="打开指定报告文件")

    args = parser.parse_args()

    print("🔍 测试报告查看工具")
    print("=" * 60)

    if args.open:
        file_path = Path(args.open)
        if file_path.exists():
            if file_path.suffix == '.html':
                open_html_report(file_path)
            else:
                print(f"📄 报告文件: {file_path}")
        else:
            print(f"❌ 文件不存在: {file_path}")

    elif args.list:
        list_reports(args.module, args.type)

    elif args.view:
        view_latest_report(args.module, args.type)

    elif args.clean:
        clean_old_reports(args.module, args.clean)

    else:
        # 默认显示帮助和最新报告信息
        print("使用示例:")
        print("  python view_reports.py --list                    # 列出akshare所有报告")
        print("  python view_reports.py --view                    # 查看akshare最新覆盖率报告")
        print("  python view_reports.py --view --type performance # 查看最新性能报告")
        print("  python view_reports.py --module qmt --view      # 查看qmt最新报告")
        print("  python view_reports.py --clean 30              # 清理30天前的报告")
        print()

        # 显示最新报告摘要
        modules = ["akshare", "qmt", "tushare"]
        report_types = ["coverage", "performance"]

        print("\n📊 最新报告摘要:")
        for module in modules:
            module_dir = Path(__file__).parent / module
            if module_dir.exists():
                print(f"\n🔸 {module.upper()}:")
                for report_type in report_types:
                    latest = get_latest_report(module_dir / report_type)
                    if latest:
                        mod_time = datetime.fromtimestamp(latest.stat().st_mtime).strftime("%m-%d %H:%M")
                        print(f"   {report_type:10}: {latest.name:30} ({mod_time})")
                    else:
                        print(f"   {report_type:10}: {'无报告':30}")

if __name__ == "__main__":
    main()