#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据收集器测试分析脚本
分析测试文件的完整性和覆盖范围
"""

import os
import sys
from pathlib import Path
import importlib.util

# 添加项目路径
current_dir = Path(__file__).resolve().parent
sys.path.append(str(current_dir))

def analyze_test_structure():
    """分析测试结构"""
    print("=" * 60)
    print("数据收集器测试结构分析")
    print("=" * 60)

    tests_dir = current_dir / "tests"

    if not tests_dir.exists():
        print("❌ 测试目录不存在")
        return

    print(f"📁 测试目录: {tests_dir}")

    # 分析每个数据源的测试
    collectors = ["tushare", "akshare", "qmt"]

    for collector in collectors:
        collector_dir = tests_dir / collector
        print(f"\n📊 {collector.upper()} 测试分析:")
        print("-" * 40)

        if not collector_dir.exists():
            print(f"   ❌ {collector} 测试目录不存在")
            continue

        # 列出测试文件
        test_files = list(collector_dir.glob("test_*.py"))
        print(f"   📄 测试文件数量: {len(test_files)}")

        for test_file in test_files:
            print(f"      - {test_file.name}")

        # 检查conftest.py
        conftest_file = collector_dir / "conftest.py"
        if conftest_file.exists():
            print(f"   ✅ conftest.py 存在")
            # 读取conftest.py内容分析fixtures
            try:
                with open(conftest_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                # 简单统计fixtures
                fixture_count = content.count("@pytest.fixture")
                marker_count = content.count("pytest_markers")
                print(f"      🔧 Fixtures数量: {fixture_count}")
                if marker_count > 0:
                    print(f"      🏷️  自定义标记: {marker_count}")

            except Exception as e:
                print(f"      ⚠️  读取conftest.py失败: {e}")
        else:
            print(f"   ❌ conftest.py 不存在")

        # 检查__init__.py
        init_file = collector_dir / "__init__.py"
        if init_file.exists():
            print(f"   ✅ __init__.py 存在")
        else:
            print(f"   ⚠️  __init__.py 不存在")

def analyze_collector_modules():
    """分析收集器模块"""
    print("\n" + "=" * 60)
    print("数据收集器模块分析")
    print("=" * 60)

    collectors = ["tushare", "akshare", "qmt"]

    for collector in collectors:
        print(f"\n🔍 {collector.upper()} 模块分析:")
        print("-" * 40)

        collector_dir = current_dir / collector
        collector_file = collector_dir / "collector.py"

        if not collector_file.exists():
            print(f"   ❌ collector.py 不存在")
            continue

        try:
            # 读取collector.py分析
            with open(collector_file, 'r', encoding='utf-8') as f:
                content = f.read()

            print(f"   📄 文件大小: {len(content)} 字符")

            # 统计类和函数
            class_count = content.count("class ")
            def_count = content.count("def ")

            print(f"   🏗️  类数量: {class_count}")
            print(f"   ⚙️  函数数量: {def_count}")

            # 检查BaseCollector继承
            if "BaseCollector" in content:
                print(f"   ✅ 继承BaseCollector")
            else:
                print(f"   ❌ 未继承BaseCollector")

            # 检查关键方法
            key_methods = ["get_data", "get_instrument_list", "normalize_symbol"]
            for method in key_methods:
                if method in content:
                    print(f"   ✅ 包含 {method} 方法")
                else:
                    print(f"   ❌ 缺少 {method} 方法")

        except Exception as e:
            print(f"   ❌ 分析失败: {e}")

def analyze_dependencies():
    """分析依赖关系"""
    print("\n" + "=" * 60)
    print("依赖关系分析")
    print("=" * 60)

    # 检查关键依赖
    dependencies = {
        "pandas": "pd",
        "pytest": "pytest",
        "tushare": "tushare",
        "akshare": "akshare",
        "xtquant": "xtquant",  # QMT依赖
    }

    for dep_name, import_name in dependencies.items():
        try:
            if dep_name == "pandas":
                import pandas
                print(f"   ✅ {dep_name}: {pandas.__version__}")
            elif dep_name == "pytest":
                import pytest
                print(f"   ✅ {dep_name}: {pytest.__version__}")
            else:
                __import__(import_name)
                print(f"   ✅ {dep_name}: 可用")
        except ImportError:
            print(f"   ❌ {dep_name}: 未安装")
        except Exception as e:
            print(f"   ⚠️  {dep_name}: {e}")

def analyze_test_coverage():
    """分析测试覆盖范围"""
    print("\n" + "=" * 60)
    print("测试覆盖范围分析")
    print("=" * 60)

    test_categories = {
        "单元测试": ["unit", "test_collector"],
        "集成测试": ["integration", "test_integration"],
        "端到端测试": ["e2e", "test_e2e"],
        "性能测试": ["performance", "test_performance"],
        "数据测试": ["data", "test_data"],
    }

    tests_dir = current_dir / "tests"

    if not tests_dir.exists():
        print("❌ 测试目录不存在")
        return

    for category, keywords in test_categories.items():
        print(f"\n📋 {category}:")
        found_files = []

        for keyword in keywords:
            found_files.extend(list(tests_dir.rglob(f"*{keyword}*.py")))

        # 去重
        found_files = list(set(found_files))

        if found_files:
            print(f"   ✅ 找到 {len(found_files)} 个文件")
            for file_path in found_files[:3]:  # 只显示前3个
                rel_path = file_path.relative_to(current_dir)
                print(f"      - {rel_path}")
            if len(found_files) > 3:
                print(f"      ... 还有 {len(found_files) - 3} 个文件")
        else:
            print(f"   ❌ 未找到相关测试")

def generate_report():
    """生成分析报告"""
    print("\n" + "=" * 60)
    print("分析总结")
    print("=" * 60)

    # 统计文件
    tests_dir = current_dir / "tests"

    if tests_dir.exists():
        test_files = list(tests_dir.rglob("test_*.py"))
        conftest_files = list(tests_dir.rglob("conftest.py"))

        print(f"📊 测试文件统计:")
        print(f"   - 测试用例文件: {len(test_files)}")
        print(f"   - 配置文件: {len(conftest_files)}")

        # 按数据源分类
        collectors = ["tushare", "akshare", "qmt"]
        for collector in collectors:
            collector_tests = [f for f in test_files if collector in str(f)]
            print(f"   - {collector}: {len(collector_tests)} 个测试文件")

    print(f"\n🎯 建议:")
    print(f"   1. 修复模块导入问题（可能是qlib编译问题）")
    print(f"   2. 检查依赖包是否完整安装")
    print(f"   3. 确保测试路径配置正确")
    print(f"   4. 验证数据源API可用性")

if __name__ == "__main__":
    print("🔍 开始分析数据收集器测试状态...")

    analyze_test_structure()
    analyze_collector_modules()
    analyze_dependencies()
    analyze_test_coverage()
    generate_report()

    print(f"\n✅ 分析完成！")
    print(f"💡 提示: 如果遇到导入错误，请确保在qlib项目根目录运行，并已正确安装依赖。")