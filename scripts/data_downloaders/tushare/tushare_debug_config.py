#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
调试配置加载问题
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

try:
    from tushare_storage import StorageConfig, StorageFormat, CompressionType

    print("测试1: 直接创建StorageConfig")
    config1 = StorageConfig()
    print(f"格式: {config1.default_format}, 压缩: {config1.default_compression}")

    print("\n测试2: 使用字典创建StorageConfig")
    config_dict = {
        "base_dir": "test_storage",
        "default_format": "csv",
        "default_compression": "gzip",
        "enable_compression": True,
        "enable_caching": True
    }
    config2 = StorageConfig(**config_dict)
    print(f"格式: {config2.default_format}, 压缩: {config2.default_compression}")

    print("\n测试3: 创建存储管理器（模拟从配置加载）")
    from tushare_storage import TushareStorageManager
    storage = TushareStorageManager(config2)
    print(f"存储管理器创建成功，格式: {storage.config.default_format}")

    print("\n测试3: 检查枚举值")
    print(f"StorageFormat.CSV: {StorageFormat.CSV}")
    print(f"CompressionType.GZIP: {CompressionType.GZIP}")

except Exception as e:
    import traceback
    print(f"❌ 错误: {e}")
    print("详细错误信息:")
    traceback.print_exc()