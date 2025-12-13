#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
调试存储管理器初始化问题
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

try:
    from tushare_storage import StorageConfig, TushareStorageManager, StorageFormat, CompressionType
    print("✅ 成功导入存储模块")

    # 测试默认配置
    config = StorageConfig()
    print(f"默认格式: {config.default_format}")
    print(f"默认压缩: {config.default_compression}")

    # 尝试创建存储管理器
    storage = TushareStorageManager(config)
    print("✅ 存储管理器创建成功")

except Exception as e:
    import traceback
    print(f"❌ 错误: {e}")
    print("详细错误信息:")
    traceback.print_exc()