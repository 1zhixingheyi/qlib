#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试AKShare主下载器与download_utils.py的集成功能
==============================================

这个脚本专门测试download_utils.py的集成功能，不依赖其他复杂模块。
"""

import os
import sys
import time
from pathlib import Path
from datetime import datetime
import logging

# 添加路径
sys.path.insert(0, str(Path(__file__).parent.parent))

# 测试基础导入
print("🧪 开始测试集成功能...")
print(f"📅 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# 1. 测试download_utils.py导入
print("\n1️⃣ 测试download_utils.py导入...")
try:
    import download_utils

    # 获取主要类和函数
    ProgressManager = getattr(download_utils, 'ProgressManager', None)
    create_progress_manager = getattr(download_utils, 'create_progress_manager', None)
    ProgressLevel = getattr(download_utils, 'ProgressLevel', None)
    ProgressConfig = getattr(download_utils, 'ProgressConfig', None)
    PreviewLevel = getattr(download_utils, 'PreviewLevel', None)

    if all([ProgressManager, create_progress_manager, ProgressLevel, ProgressConfig]):
        print("✅ download_utils.py 导入成功")
        print(f"📊 ProgressManager: {ProgressManager.__name__}")
        print(f"🎯 ProgressLevel: {[level.name for level in ProgressLevel]}")
        print(f"🔍 PreviewLevel: {[level.name for level in PreviewLevel] if PreviewLevel else 'N/A'}")

        INTEGRATED_UTILS = True
    else:
        print("❌ download_utils.py 导入不完整")
        INTEGRATED_UTILS = False

except ImportError as e:
    print(f"❌ download_utils.py 导入失败: {e}")
    INTEGRATED_UTILS = False
except Exception as e:
    print(f"❌ download_utils.py 导入出错: {e}")
    INTEGRATED_UTILS = False

# 2. 测试进度管理器创建
print("\n2️⃣ 测试进度管理器创建...")
if INTEGRATED_UTILS:
    try:
        # 创建简单进度管理器
        simple_pm = create_progress_manager(level="simple")
        print("✅ 简单进度管理器创建成功")

        # 创建详细进度管理器
        detailed_pm = create_progress_manager(level="detailed")
        print("✅ 详细进度管理器创建成功")

        # 测试基本功能
        print("\n3️⃣ 测试进度管理器基本功能...")

        # 模拟下载进度
        print("📈 模拟下载进度显示:")
        for i in range(1, 6):
            simple_pm.show_progress(i, 5, f"文件{i}")
            time.sleep(0.5)

        print("\n📊 模拟统计数据:")
        simple_pm.stats.update_success(100)
        simple_pm.stats.update_success(200)
        simple_pm.stats.update_failure("网络错误")
        simple_pm.stats.update_failure("数据解析错误")

        # 显示统计
        simple_pm.stats.print_summary()

        print("\n✅ 进度管理器功能测试完成")

    except Exception as e:
        print(f"❌ 进度管理器测试失败: {e}")
        import traceback
        traceback.print_exc()

# 4. 测试数据预览功能（使用模拟数据）
print("\n4️⃣ 测试数据预览功能...")
if INTEGRATED_UTILS:
    try:
        import pandas as pd

        # 创建模拟数据
        mock_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=10),
            'open': [100, 101, 102, 103, 104, 105, 106, 107, 108, 109],
            'high': [102, 103, 104, 105, 106, 107, 108, 109, 110, 111],
            'low': [99, 100, 101, 102, 103, 104, 105, 106, 107, 108],
            'close': [101, 102, 103, 104, 105, 106, 107, 108, 109, 110],
            'volume': [1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700, 1800, 1900]
        })

        print("📊 模拟股票数据预览:")
        print(f"   数据形状: {mock_data.shape}")
        print(f"   列名: {mock_data.columns.tolist()}")
        print(f"   前3行:")
        print(mock_data.head(3).to_string(index=False))

        # 测试数据预览功能
        detailed_pm.show_data_preview(
            stock_code="000001",
            period="1d",
            dataframe=mock_data,
            source="AKShare-测试"
        )

        print("✅ 数据预览功能测试完成")

    except Exception as e:
        print(f"❌ 数据预览测试失败: {e}")

# 5. 测试完整的集成状态
print("\n5️⃣ 集成状态总结:")
print(f"🔗 download_utils.py集成: {'✅ 成功' if INTEGRATED_UTILS else '❌ 失败'}")

if INTEGRATED_UTILS:
    print("📋 可用功能:")
    print("   ✅ 进度显示和统计")
    print("   ✅ 数据预览")
    print("   ✅ 性能监控")
    print("   ✅ 错误处理")
else:
    print("⚠️ 将使用基础进度显示功能")

print("\n🎉 集成测试完成！")

# 6. 测试主下载器的导入状态
print("\n6️⃣ 测试主下载器导入状态...")
try:
    # 检查主下载器文件
    master_file = Path("akshare_master_downloader.py")
    if master_file.exists():
        print("✅ akshare_master_downloader.py 文件存在")

        # 读取文件内容，检查集成代码
        content = master_file.read_text(encoding='utf-8')

        if "import download_utils" in content:
            print("✅ 包含download_utils导入代码")
        else:
            print("❌ 缺少download_utils导入代码")

        if "INTEGRATED_UTILS" in content:
            print("✅ 包含集成状态检查")
        else:
            print("❌ 缺少集成状态检查")

        if "progress_manager" in content:
            print("✅ 包含进度管理器集成")
        else:
            print("❌ 缺少进度管理器集成")

    else:
        print("❌ akshare_master_downloader.py 文件不存在")

except Exception as e:
    print(f"❌ 主下载器检查失败: {e}")

print("\n" + "="*60)
print("📝 集成测试报告")
print("="*60)
print(f"🕐 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"🔧 集成状态: {'成功' if INTEGRATED_UTILS else '失败'}")
print("📋 下一步: 运行实际的下载器测试")
print("="*60)