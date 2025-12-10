#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
调试tushare导入问题
"""

import pytest
import sys
import os
from pathlib import Path

def test_tushare_import_directly():
    """直接测试tushare导入"""
    print("\n=== 直接导入测试 ===")

    try:
        import tushare as ts
        print(f"✅ Tushare版本: {ts.__version__}")
        print(f"✅ 当前工作目录: {os.getcwd()}")
        print(f"✅ Python路径: {sys.path[:3]}")
        print(f"✅ tushare模块路径: {ts.__file__}")
        print(f"✅ pro_api存在: {hasattr(ts, 'pro_api')}")
        print(f"✅ pro_api类型: {type(ts.pro_api) if hasattr(ts, 'pro_api') else 'None'}")

        # 列出所有包含'pro'的属性
        pro_attrs = [attr for attr in dir(ts) if 'pro' in attr.lower()]
        print(f"✅ 包含'pro'的属性: {pro_attrs}")

        return True

    except Exception as e:
        print(f"❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False

@pytest.fixture
def debug_import():
    """在pytest fixture中调试导入"""
    print("\n=== Fixture中调试导入 ===")

    try:
        import tushare as ts
        print(f"✅ Fixture中导入成功")
        print(f"✅ 版本: {ts.__version__}")
        print(f"✅ pro_api存在: {hasattr(ts, 'pro_api')}")

        if hasattr(ts, 'pro_api'):
            print(f"✅ pro_api函数: {ts.pro_api}")
            # 测试调用
            token = "5307a1ee47d71dd7db023120cbd088a8dabff1f082570573688e32d7"
            client = ts.pro_api(token)
            print(f"✅ 客户端创建: {type(client)}")
            return client

        return None

    except Exception as e:
        print(f"❌ Fixture导入失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_with_fixture(debug_import):
    """使用fixture测试"""
    print(f"\n=== 使用Fixture测试 ===")
    if debug_import:
        print("✅ Fixture测试成功")
    else:
        print("❌ Fixture测试失败")

def test_environment_check():
    """检查环境变量"""
    print(f"\n=== 环境变量检查 ===")

    project_root = Path(__file__).parent.parent.parent.parent
    print(f"✅ 项目根目录: {project_root}")

    # 检查.env文件
    env_files = [
        project_root / ".env.data",
        project_root / ".env.test",
        project_root / ".env"
    ]

    for env_file in env_files:
        if env_file.exists():
            print(f"✅ 找到环境文件: {env_file}")
        else:
            print(f"❌ 环境文件不存在: {env_file}")

    # 检查环境变量
    token = os.getenv('TUSHARE_TOKEN')
    print(f"✅ TUSHARE_TOKEN: {token[:10] if token else 'None'}...")

if __name__ == "__main__":
    # 直接运行测试
    test_tushare_import_directly()
    test_environment_check()

    # 运行pytest
    print("\n" + "="*50)
    print("运行pytest测试...")
    os.system("python -m pytest test_debug_import.py -v -s")