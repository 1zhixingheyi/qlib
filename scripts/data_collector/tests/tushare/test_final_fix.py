#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
最终修复测试
"""

import pytest
import sys
import os
from pathlib import Path

def test_import_debug():
    """调试导入问题"""
    print("\n=== 导入调试 ===")

    # 显示路径
    print("当前sys.path:")
    for i, path in enumerate(sys.path):
        print(f"  {i}: {path}")

    # 查找冲突路径
    conflict_paths = [path for path in sys.path if 'data_collector' in path]
    print(f"\n冲突路径: {conflict_paths}")

    # 尝试不同导入方式
    try:
        print("\n=== 尝试1: 直接导入 ===")
        import tushare as ts
        print(f"tushare文件: {ts.__file__}")
        print(f"pro_api存在: {hasattr(ts, 'pro_api')}")

        if hasattr(ts, 'pro_api'):
            print("✅ 找到pro_api")
        else:
            print("❌ 未找到pro_api")
            print(f"可用属性: {[attr for attr in dir(ts) if not attr.startswith('_')][:20]}")

    except Exception as e:
        print(f"直接导入失败: {e}")

@pytest.fixture
def clean_import():
    """清理导入环境"""
    print("\n=== 清理导入环境 ===")

    # 备份路径
    original_path = sys.path.copy()

    # 移除冲突路径
    removed_paths = []
    for path in sys.path[:]:
        if 'data_collector' in str(path):
            sys.path.remove(path)
            removed_paths.append(path)

    print(f"移除的路径: {removed_paths}")
    print(f"剩余路径: {sys.path[:10]}")

    # 清除模块缓存
    removed_modules = []
    for module_name in list(sys.modules.keys()):
        if 'tushare' in module_name:
            del sys.modules[module_name]
            removed_modules.append(module_name)

    print(f"清除的模块: {removed_modules}")

    yield

    # 恢复路径
    sys.path[:] = original_path

def test_clean_import(clean_import):
    """在清理环境中测试导入"""
    print("\n=== 清理环境导入测试 ===")

    try:
        import tushare as ts
        print(f"✅ tushare文件: {ts.__file__}")
        print(f"✅ pro_api存在: {hasattr(ts, 'pro_api')}")

        if hasattr(ts, 'pro_api'):
            # 测试API调用
            token = "5307a1ee47d71dd7db023120cbd088a8dabff1f082570573688e32d7"
            client = ts.pro_api(token)
            print(f"✅ 客户端创建: {type(client)}")

            # 测试API
            df = client.trade_cal(exchange='SSE', start_date='20241201', end_date='20241201')
            print(f"✅ API调用成功: {len(df)} 行数据")
        else:
            print("❌ 仍然没有pro_api")

    except Exception as e:
        print(f"❌ 清理环境导入失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_import_debug()

    # 手动运行pytest
    print("\n" + "="*50)
    print("运行pytest测试...")
    os.system("python -m pytest test_final_fix.py::test_clean_import -v -s")