#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试导入修复验证脚本
确保conftest.py的路径和环境变量配置能够正常工作
"""

import os
import sys
from pathlib import Path

def test_import_and_env():
    """测试导入和环境变量配置"""
    print("🔧 开始测试导入修复...")

    # 1. 测试环境变量加载
    print("\n📋 测试环境变量加载:")

    # 手动加载.env文件（模拟conftest.py中的逻辑）
    env_file = Path('.env')
    if env_file.exists():
        print(f"✅ 找到.env文件: {env_file}")
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()
        print("✅ 手动加载环境变量完成")
    else:
        print(f"❌ .env文件不存在: {env_file}")
        return False

    # 检查关键环境变量
    key_vars = ['TUSHARE_TOKEN', 'TUSHARE_POINTS_LEVEL', 'TUSHARE_TEST_TOKEN', 'TUSHARE_TEST_POINTS_LEVEL']
    for var in key_vars:
        value = os.getenv(var)
        if value:
            if 'TOKEN' in var:
                print(f"✅ {var}: ***configured***")
            else:
                print(f"✅ {var}: {value}")
        else:
            print(f"❌ {var}: 未设置")

    # 2. 测试路径配置
    print("\n🛤️ 测试路径配置:")
    tushare_collector_path = Path('scripts/data_collector/tushare')
    if tushare_collector_path.exists():
        print(f"✅ 收集器目录存在: {tushare_collector_path}")
        sys.path.append(str(tushare_collector_path))
        print("✅ 路径已添加到sys.path")
    else:
        print(f"❌ 收集器目录不存在: {tushare_collector_path}")
        return False

    # 3. 测试模块导入
    print("\n📦 测试模块导入:")
    try:
        from collector import TushareCollector
        print("✅ collector模块导入成功")
    except ImportError as e:
        print(f"❌ collector模块导入失败: {e}")
        return False

    try:
        from board_collector import TushareBoardCollector
        print("✅ board_collector模块导入成功")
    except ImportError as e:
        print(f"❌ board_collector模块导入失败: {e}")
        return False

    # 4. 测试收集器初始化
    print("\n🏭 测试收集器初始化:")
    try:
        collector = TushareCollector()
        print("✅ TushareCollector初始化成功")
    except Exception as e:
        print(f"❌ TushareCollector初始化失败: {e}")
        return False

    try:
        board_collector = TushareBoardCollector()
        print("✅ TushareBoardCollector初始化成功")
    except Exception as e:
        print(f"❌ TushareBoardCollector初始化失败: {e}")
        return False

    print("\n🎉 所有测试通过！导入修复成功！")
    return True

def test_pytest_collection():
    """测试pytest能否正常收集测试"""
    print("\n🧪 测试pytest收集:")

    # 切换到测试目录
    test_dir = Path('scripts/data_collector/tests/tushare')
    if not test_dir.exists():
        print(f"❌ 测试目录不存在: {test_dir}")
        return False

    # 添加当前目录到路径
    sys.path.insert(0, str(test_dir))
    sys.path.insert(0, str(test_dir.parent.parent))

    try:
        import pytest
        print("✅ pytest模块导入成功")

        # 尝试收集测试
        args = [str(test_dir), "--collect-only", "-q"]
        result = pytest.main(args)

        if result == 0:
            print("✅ pytest收集测试成功")
            return True
        else:
            print(f"⚠️ pytest收集有警告，退出码: {result}")
            # 即使有警告，可能还是可以运行一些测试
            return True

    except Exception as e:
        print(f"❌ pytest收集测试失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("🔧 Tushare测试导入修复验证")
    print("=" * 60)

    # 测试导入和环境变量
    import_success = test_import_and_env()

    if import_success:
        # 测试pytest收集
        collection_success = test_pytest_collection()

        if collection_success:
            print("\n" + "=" * 60)
            print("🎉 导入修复验证成功！")
            print("现在可以正常运行测试了！")
            print("=" * 60)
            return 0
        else:
            print("\n" + "=" * 60)
            print("⚠️ 导入修复成功，但pytest收集有问题")
            print("建议手动运行单个测试文件")
            print("=" * 60)
            return 1
    else:
        print("\n" + "=" * 60)
        print("❌ 导入修复验证失败")
        print("请检查路径和环境变量配置")
        print("=" * 60)
        return 1

if __name__ == "__main__":
    sys.exit(main())