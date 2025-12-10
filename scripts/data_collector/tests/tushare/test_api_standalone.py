#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
独立测试文件，用于验证Tushare API连接
"""

import os
import sys
from pathlib import Path

# 添加项目路径
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent.parent.parent
sys.path.append(str(project_root))

def test_direct_import():
    """直接测试tushare导入和API调用"""
    print("=== 直接导入测试 ===")

    try:
        import tushare as ts
        print(f"✅ Tushare版本: {ts.__version__}")
        print(f"✅ pro_api存在: {hasattr(ts, 'pro_api')}")

        # 设置token
        token = "5307a1ee47d71dd7db023120cbd088a8dabff1f082570573688e32d7"

        # 创建客户端
        client = ts.pro_api(token=token)
        print(f"✅ 客户端类型: {type(client)}")

        # 测试API调用
        df = client.trade_cal(exchange='SSE', start_date='20241201', end_date='20241201')
        print(f"✅ API调用成功: {len(df)} 行数据")

        return True

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_with_environment():
    """测试环境变量加载"""
    print("\n=== 环境变量测试 ===")

    try:
        from dotenv import load_dotenv

        # 尝试多个环境文件路径
        env_paths = [
            project_root / ".env.data",
            project_root / ".env.test",
            project_root / ".env"
        ]

        env_loaded = False
        for env_file in env_paths:
            if env_file.exists():
                load_dotenv(env_file)
                print(f"✅ 加载环境配置: {env_file}")
                env_loaded = True
                break

        if not env_loaded:
            print("⚠️ 未找到环境配置文件，使用系统环境变量")

        token = os.getenv('TUSHARE_TOKEN')
        points_level = os.getenv('TUSHARE_POINTS_LEVEL')

        print(f"Token: {token[:10] if token else 'None'}...")
        print(f"积分层级: {points_level}")

        if token:
            import tushare as ts
            client = ts.pro_api(token=token)
            df = client.trade_cal(exchange='SSE', start_date='20241201', end_date='20241201')
            print(f"✅ 环境变量API调用成功: {len(df)} 行数据")
            return True
        else:
            print("❌ 未找到TUSHARE_TOKEN")
            return False

    except Exception as e:
        print(f"❌ 环境变量测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Tushare API 连接测试")
    print("=" * 50)

    success1 = test_direct_import()
    success2 = test_with_environment()

    print("\n" + "=" * 50)
    if success1 and success2:
        print("✅ 所有测试通过")
    else:
        print("❌ 部分测试失败")