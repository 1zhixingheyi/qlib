#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试新的周线月线API
"""

import sys
from pathlib import Path

# 添加父目录到路径
sys.path.append(str(Path(__file__).parent.parent))

try:
    import tushare as ts
    from tushare_config import get_config_manager
    from loguru import logger

    # 获取配置
    config_manager = get_config_manager()
    tushare_config = config_manager.get_config("tushare", {})

    # 初始化TuShare Pro
    token = tushare_config.get("token", "")
    if not token:
        logger.error("TuShare Token未配置，请检查.env.data文件")
        sys.exit(1)

    pro = ts.pro_api(token)
    logger.success("TuShare Pro API初始化成功")

    # 测试新的周线月线API
    print("\n" + "="*60)
    print("🧪 测试新的周线月线API (stk_weekly_monthly)")
    print("="*60)

    # 测试周线数据
    try:
        print("\n📈 测试周线数据获取...")
        weekly_data = pro.stk_weekly_monthly(
            ts_code='000001.SZ',
            freq='week',
            start_date='20250101',
            end_date='20251212'
        )

        if weekly_data is not None and not weekly_data.empty:
            print(f"✅ 周线数据获取成功: {len(weekly_data)}条记录")
            print(f"📊 数据列: {list(weekly_data.columns)}")
            print("📋 示例数据:")
            print(weekly_data.head(2).to_string())
        else:
            print("⚠️ 周线数据为空")

    except Exception as e:
        print(f"❌ 周线数据获取失败: {e}")

    # 测试月线数据
    try:
        print("\n📊 测试月线数据获取...")
        monthly_data = pro.stk_weekly_monthly(
            ts_code='000001.SZ',
            freq='month',
            start_date='20240101',
            end_date='20251212'
        )

        if monthly_data is not None and not monthly_data.empty:
            print(f"✅ 月线数据获取成功: {len(monthly_data)}条记录")
            print(f"📊 数据列: {list(monthly_data.columns)}")
            print("📋 示例数据:")
            print(monthly_data.head(2).to_string())
        else:
            print("⚠️ 月线数据为空")

    except Exception as e:
        print(f"❌ 月线数据获取失败: {e}")

    # 测试旧API是否真的不可用
    print("\n" + "="*60)
    print("🔍 验证旧API确实不可用")
    print("="*60)

    try:
        print("\n📈 测试旧weekly API...")
        old_weekly = pro.weekly(ts_code='000001.SZ', start_date='20250101', end_date='20251212')
        print(f"⚠️ 意外：旧weekly API可用，返回{len(old_weekly)}条记录")
    except Exception as e:
        print(f"✅ 确认：旧weekly API不可用: {e}")

    try:
        print("\n📊 测试旧monthly API...")
        old_monthly = pro.monthly(ts_code='000001.SZ', start_date='20240101', end_date='20251212')
        print(f"⚠️ 意外：旧monthly API可用，返回{len(old_monthly)}条记录")
    except Exception as e:
        print(f"✅ 确认：旧monthly API不可用: {e}")

    print("\n" + "="*60)
    print("🎉 API测试完成！")
    print("="*60)

except ImportError as e:
    print(f"❌ 导入模块失败: {e}")
except Exception as e:
    print(f"❌ 测试失败: {e}")