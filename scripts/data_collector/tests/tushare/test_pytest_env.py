#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
检查pytest环境中的tushare模块
"""

import pytest
import sys
import os

def test_tushare_in_pytest():
    """在pytest环境中检查tushare"""
    print("\n=== pytest环境中的tushare检查 ===")

    # 显示Python路径
    print(f"Python路径:")
    for i, path in enumerate(sys.path[:10]):
        print(f"  {i}: {path}")

    print(f"\n当前工作目录: {os.getcwd()}")

    try:
        import tushare as ts
        print(f"✅ tushare导入成功")
        print(f"✅ tushare文件位置: {ts.__file__}")

        # 检查版本
        try:
            version = getattr(ts, '__version__', 'Unknown')
            print(f"✅ tushare版本: {version}")
        except:
            print("⚠️ 无法获取版本信息")

        # 检查所有属性
        all_attrs = dir(ts)
        print(f"✅ tushare总属性数: {len(all_attrs)}")

        # 查找pro相关属性
        pro_attrs = [attr for attr in all_attrs if 'pro' in attr.lower()]
        print(f"✅ 包含'pro'的属性: {pro_attrs}")

        # 检查pro_api
        if hasattr(ts, 'pro_api'):
            print(f"✅ pro_api存在，类型: {type(ts.pro_api)}")
        else:
            print(f"❌ pro_api不存在")

            # 查找可能的相关函数
            functions = [attr for attr in all_attrs if callable(getattr(ts, attr)) and 'api' in attr.lower()]
            print(f"可能相关的API函数: {functions}")

        # 尝试导入pro子模块
        try:
            from tushare import pro
            print(f"✅ pro子模块导入成功")
        except ImportError as e:
            print(f"❌ pro子模块导入失败: {e}")

    except Exception as e:
        print(f"❌ tushare导入失败: {e}")
        import traceback
        traceback.print_exc()

@pytest.fixture
def check_imports():
    """检查导入状态"""
    print("\n=== fixture中的导入检查 ===")

    # 检查当前目录中的文件
    current_dir = os.getcwd()
    print(f"当前目录: {current_dir}")

    # 查找是否有其他tushare文件
    for root, dirs, files in os.walk(current_dir):
        if any('tushare' in f.lower() for f in files):
            print(f"发现tushare相关文件: {root}")

def test_fixture_import(check_imports):
    """使用fixture测试导入"""
    pass

if __name__ == "__main__":
    test_tushare_in_pytest()