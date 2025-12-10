#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare测试体系验证脚本
快速验证测试套件的完整性和可用性
"""

import sys
import os
import importlib.util
from pathlib import Path
import traceback

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))
sys.path.append(str(CUR_DIR.parent.parent / "tushare"))


def validate_imports():
    """验证所有测试模块的导入"""
    print("🔍 验证测试模块导入...")

    test_modules = [
        'conftest',
        'test_collector_unit',
        'test_board_collector_unit',
        'test_integration',
        'test_e2e',
        'test_performance',
        'test_data_manager',
        'test_runner'
    ]

    results = {}

    for module_name in test_modules:
        try:
            module_path = CUR_DIR / f"{module_name}.py"
            if module_path.exists():
                spec = importlib.util.spec_from_file_location(module_name, module_path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                results[module_name] = {"status": "✅ 成功", "error": None}
                print(f"  ✅ {module_name}")
            else:
                results[module_name] = {"status": "❌ 文件不存在", "error": "File not found"}
                print(f"  ❌ {module_name}: 文件不存在")

        except Exception as e:
            results[module_name] = {"status": "❌ 导入失败", "error": str(e)}
            print(f"  ❌ {module_name}: {e}")

    return results


def validate_collectors():
    """验证收集器类是否可以正常实例化"""
    print("\n🏭 验证收集器实例化...")

    results = {}

    try:
        # 测试基础收集器
        from collector import TushareCollector
        try:
            collector = TushareCollector(save_dir="temp_test")
            results['TushareCollector'] = {"status": "✅ 成功", "error": None}
            print("  ✅ TushareCollector")
        except Exception as e:
            results['TushareCollector'] = {"status": "❌ 失败", "error": str(e)}
            print(f"  ❌ TushareCollector: {e}")

        # 测试打板收集器
        from board_collector import TushareBoardCollector
        try:
            board_collector = TushareBoardCollector(save_dir="temp_test")
            results['TushareBoardCollector'] = {"status": "✅ 成功", "error": None}
            print("  ✅ TushareBoardCollector")
        except Exception as e:
            results['TushareBoardCollector'] = {"status": "❌ 失败", "error": str(e)}
            print(f"  ❌ TushareBoardCollector: {e}")

    except ImportError as e:
        results['import_error'] = {"status": "❌ 导入失败", "error": str(e)}
        print(f"  ❌ 导入失败: {e}")

    return results


def validate_test_data_manager():
    """验证测试数据管理器"""
    print("\n💾 验证测试数据管理器...")

    try:
        from test_data_manager import TestDataManager, get_test_data_manager

        # 测试数据管理器初始化
        manager = get_test_data_manager()

        # 测试基本功能
        cache_info = manager.get_cache_info()
        available_data = manager.list_available_data()
        template = manager.create_test_dataset_template()

        print("  ✅ 数据管理器初始化")
        print("  ✅ 缓存信息获取")
        print("  ✅ 数据列表获取")
        print("  ✅ 数据模板创建")

        return {
            "status": "✅ 成功",
            "cache_info_keys": list(cache_info.keys()) if isinstance(cache_info, dict) else [],
            "available_data_count": len(available_data) if isinstance(available_data, dict) else 0,
            "template_keys": list(template.keys()) if isinstance(template, dict) else []
        }

    except Exception as e:
        print(f"  ❌ 数据管理器验证失败: {e}")
        return {"status": "❌ 失败", "error": str(e)}


def validate_pytest_compatibility():
    """验证pytest兼容性"""
    print("\n🧪 验证pytest兼容性...")

    try:
        import pytest

        # 检查pytest版本
        pytest_version = pytest.__version__
        print(f"  ✅ pytest版本: {pytest_version}")

        # 检查测试目录
        test_dir = CUR_DIR
        if test_dir.exists():
            print(f"  ✅ 测试目录存在: {test_dir}")
        else:
            print(f"  ❌ 测试目录不存在: {test_dir}")
            return {"status": "❌ 测试目录不存在"}

        # 检查conftest.py
        conftest_file = test_dir / "conftest.py"
        if conftest_file.exists():
            print(f"  ✅ conftest.py存在")
        else:
            print(f"  ❌ conftest.py不存在")
            return {"status": "❌ conftest.py不存在"}

        # 尝试收集测试（不运行）
        try:
            args = [str(test_dir), "--collect-only", "-q"]
            result = pytest.main(args)
            if result == 0:
                print("  ✅ 测试收集成功")
                return {"status": "✅ 成功", "pytest_version": pytest_version}
            else:
                print(f"  ⚠️ 测试收集有警告，退出码: {result}")
                return {"status": "⚠️ 有警告", "pytest_version": pytest_version, "exit_code": result}

        except Exception as e:
            print(f"  ❌ 测试收集失败: {e}")
            return {"status": "❌ 收集失败", "error": str(e)}

    except ImportError:
        print("  ❌ pytest未安装")
        return {"status": "❌ pytest未安装"}


def validate_environment():
    """验证测试环境配置"""
    print("\n🌍 验证测试环境...")

    env_checks = {}

    # 检查必需的环境变量
    required_vars = ['TUSHARE_TOKEN', 'TUSHARE_POINTS_LEVEL']
    optional_vars = ['TUSHARE_TEST_TOKEN', 'TUSHARE_TEST_POINTS_LEVEL']

    for var in required_vars:
        value = os.getenv(var)
        if value:
            env_checks[var] = {"status": "✅ 已设置", "value": "***" if "TOKEN" in var else value}
            print(f"  ✅ {var}: {'***' if 'TOKEN' in var else value}")
        else:
            env_checks[var] = {"status": "⚠️ 未设置", "value": None}
            print(f"  ⚠️ {var}: 未设置")

    for var in optional_vars:
        value = os.getenv(var)
        if value:
            env_checks[var] = {"status": "✅ 已设置", "value": "***" if "TOKEN" in var else value}
            print(f"  ✅ {var}: {'***' if 'TOKEN' in var else value}")

    # 检查Python版本
    python_version = sys.version
    print(f"  ✅ Python版本: {python_version.split()[0]}")

    # 检查关键依赖
    dependencies = ['pandas', 'pytest', 'tushare']
    for dep in dependencies:
        try:
            __import__(dep)
            print(f"  ✅ {dep}: 已安装")
        except ImportError:
            print(f"  ❌ {dep}: 未安装")
            env_checks[f'{dep}_missing'] = {"status": "❌ 未安装", "dependency": dep}

    return env_checks


def validate_directory_structure():
    """验证目录结构"""
    print("\n📁 验证目录结构...")

    expected_files = [
        'conftest.py',
        'test_collector_unit.py',
        'test_board_collector_unit.py',
        'test_integration.py',
        'test_e2e.py',
        'test_performance.py',
        'test_data_manager.py',
        'test_runner.py',
        'README.md'
    ]

    results = {}

    for file_name in expected_files:
        file_path = CUR_DIR / file_name
        if file_path.exists():
            size = file_path.stat().st_size
            results[file_name] = {"status": "✅ 存在", "size": size}
            print(f"  ✅ {file_name} ({size:,} bytes)")
        else:
            results[file_name] = {"status": "❌ 不存在", "size": 0}
            print(f"  ❌ {file_name}")

    # 检查报告目录
    reports_dir = CUR_DIR / "reports"
    if reports_dir.exists():
        print(f"  ✅ reports目录存在")
    else:
        print(f"  ⚠️ reports目录不存在，将在首次运行时创建")

    # 检查测试数据目录
    test_data_dir = CUR_DIR / "test_data"
    if test_data_dir.exists():
        print(f"  ✅ test_data目录存在")
    else:
        print(f"  ⚠️ test_data目录不存在，将在首次运行时创建")

    return results


def main():
    """主验证函数"""
    print("=" * 80)
    print("🧪 Tushare测试体系验证")
    print("=" * 80)

    validation_results = {}

    # 执行各项验证
    validation_results['directory_structure'] = validate_directory_structure()
    validation_results['environment'] = validate_environment()
    validation_results['imports'] = validate_imports()
    validation_results['collectors'] = validate_collectors()
    validation_results['data_manager'] = validate_test_data_manager()
    validation_results['pytest'] = validate_pytest_compatibility()

    # 生成验证报告
    print("\n" + "=" * 80)
    print("📊 验证报告摘要")
    print("=" * 80)

    total_checks = 0
    passed_checks = 0

    for category, results in validation_results.items():
        print(f"\n🔍 {category.upper()}:")

        if isinstance(results, dict):
            for item, result in results.items():
                total_checks += 1
                if isinstance(result, dict) and 'status' in result:
                    status = result['status']
                    if '✅' in status:
                        passed_checks += 1
                    print(f"  {status} {item}")
                else:
                    passed_checks += 1
                    print(f"  ✅ {item}")

    print(f"\n📈 总体结果: {passed_checks}/{total_checks} 项通过")

    if passed_checks == total_checks:
        print("🎉 所有验证项目通过！测试体系已准备就绪。")
        return 0
    elif passed_checks >= total_checks * 0.8:
        print("⚠️ 大部分验证项目通过，测试体系基本可用。")
        return 0
    else:
        print("❌ 多项验证失败，请检查配置后再运行测试。")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)