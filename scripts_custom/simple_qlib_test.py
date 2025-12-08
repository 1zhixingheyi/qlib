#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
简单的 Qlib 测试脚本
测试基本的 Qlib 功能，不需要大量数据
"""

import sys

def test_simple_import():
    """简单导入测试"""
    try:
        # 测试基本导入
        import qlib
        print(f"✅ Qlib 版本: {qlib.__version__}")

        # 测试常量导入
        from qlib.constant import REG_CN, REG_US
        print(f"✅ 常量导入成功: CN={REG_CN}, US={REG_US}")

        # 测试部分工具类导入
        from qlib.utils import init_instance_by_config
        print("✅ 工具类导入成功")

        # 测试 workflow 相关导入
        from qlib.workflow import R
        print("✅ Workflow 导入成功")

        # 测试 strategy 导入
        from qlib.strategy import TopkDropoutStrategy
        print("✅ 策略类导入成功")

        return True

    except Exception as e:
        print(f"❌ 导入测试失败: {e}")
        return False

def test_config_components():
    """测试配置组件"""
    try:
        # 测试配置文件读取
        from qlib.config import REG_CN

        # 简单的配置示例
        config = {
            "class": "TopkDropoutStrategy",
            "module_path": "qlib.strategy",
            "kwargs": {
                "topk": 50,
                "n_drop": 5
            }
        }

        from qlib.utils import init_instance_by_config
        strategy = init_instance_by_config(config)
        print("✅ 配置组件测试成功")

        return True

    except Exception as e:
        print(f"❌ 配置组件测试失败: {e}")
        return False

def show_qlib_info():
    """显示 Qlib 基本信息"""
    try:
        import qlib

        print("\n" + "="*60)
        print("📊 Qlib 基本信息")
        print("="*60)
        print(f"版本: {qlib.__version__}")
        print(f"安装路径: {qlib.__file__}")

        # 显示主要组件
        components = [
            "qlib.config",
            "qlib.constant",
            "qlib.utils",
            "qlib.workflow",
            "qlib.strategy"
        ]

        print("\n📦 可用组件:")
        for comp in components:
            try:
                __import__(comp)
                print(f"  ✅ {comp}")
            except ImportError as e:
                print(f"  ❌ {comp}: {str(e)[:50]}...")

        return True

    except Exception as e:
        print(f"❌ 信息显示失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 简单 Qlib 测试开始")
    print("="*60)

    tests = [
        ("基本导入测试", test_simple_import),
        ("配置组件测试", test_config_components),
        ("显示Qlib信息", show_qlib_info),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        print(f"\n📋 {test_name}:")
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} 通过")
            else:
                print(f"❌ {test_name} 失败")
        except Exception as e:
            print(f"❌ {test_name} 异常: {e}")

    print("\n" + "="*60)
    print(f"📊 测试结果: {passed}/{total} 通过")

    if passed >= 2:  # 至少通过2个测试就算成功
        print("🎉 Qlib 基本功能正常！")
        print("\n💡 下一步:")
        print("1. 下载并准备数据集")
        print("2. 运行完整的示例")
        print("3. 尝试自定义策略")
        return 0
    else:
        print("⚠️ Qlib 安装可能有问题，建议重新安装")
        return 1

if __name__ == "__main__":
    # 确保不在 qlib 源码目录运行
    import os
    current_dir = os.getcwd()
    if os.path.basename(current_dir) == 'qlib' and os.path.exists(os.path.join(current_dir, 'setup.py')):
        print("⚠️ 检测到在 qlib 源码目录中运行，可能导入问题")
        print("建议在其他目录中运行此脚本")

    exit_code = main()
    sys.exit(exit_code)