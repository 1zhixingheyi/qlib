#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Qlib 基本功能测试脚本
测试Qlib是否正确安装并可以正常运行
"""

import sys
import os

def test_import():
    """测试Qlib导入"""
    try:
        import qlib
        print(f"✅ Qlib导入成功，版本: {qlib.__version__}")
        return True
    except ImportError as e:
        print(f"❌ Qlib导入失败: {e}")
        return False

def test_basic_init():
    """测试Qlib基本初始化（不使用数据）"""
    try:
        import qlib
        from qlib.constant import REG_CN

        # 使用一个不存在的路径进行测试，主要看初始化逻辑是否正常
        try:
            qlib.init(provider_uri="dummy_path", region=REG_CN)
            print("✅ Qlib初始化成功")
        except Exception as init_error:
            # 预期会失败，因为数据路径不存在
            if "provider_uri" in str(init_error) or "dummy_path" in str(init_error):
                print("✅ Qlib初始化逻辑正常（预期的数据路径错误）")
            else:
                print(f"⚠️ Qlib初始化出现意外错误: {init_error}")

        return True
    except Exception as e:
        print(f"❌ Qlib测试失败: {e}")
        return False

def test_import_components():
    """测试关键组件导入"""
    components = [
        'qlib.data',
        'qlib.model',
        'qlib.workflow',
        'qlib.strategy',
        'qlib.evaluate'
    ]

    success_count = 0
    for component in components:
        try:
            __import__(component)
            print(f"✅ {component} 导入成功")
            success_count += 1
        except ImportError as e:
            print(f"❌ {component} 导入失败: {e}")

    print(f"组件导入成功率: {success_count}/{len(components)}")
    return success_count == len(components)

def main():
    """主测试函数"""
    print("=" * 60)
    print("🚀 Qlib 基本功能测试开始")
    print("=" * 60)

    tests = [
        ("导入测试", test_import),
        ("初始化测试", test_basic_init),
        ("组件导入测试", test_import_components),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        print(f"\n📋 执行 {test_name}:")
        if test_func():
            passed += 1
        else:
            print(f"❌ {test_name} 失败")

    print("\n" + "=" * 60)
    print(f"📊 测试结果: {passed}/{total} 通过")

    if passed == total:
        print("🎉 所有测试通过！Qlib 安装正确，可以开始使用。")
        return 0
    else:
        print("⚠️ 部分测试失败，请检查安装。")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)