#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT连接测试脚本
用于测试QMT连接配置是否正确
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv
    # 加载项目根目录的.env文件
    env_path = project_root / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✓ 已加载环境配置文件: {env_path}")
    else:
        load_dotenv()
        print("使用默认环境配置")
except ImportError:
    print("警告：未安装python-dotenv")

# QMT模块导入
try:
    from xtquant import xtdata
    print("✓ QMT模块导入成功")
except ImportError as e:
    print(f"✗ QMT模块导入失败: {e}")
    sys.exit(1)

def test_qmt_connection():
    """测试QMT连接"""
    print("\n" + "="*50)
    print("QMT连接测试")
    print("="*50)

    # 读取配置
    session_id = int(os.getenv('QMT_SESSION_ID', 0))
    userdata_path = os.getenv('QMT_USERDATA_DIR', 'D:\\国金QMT交易端模拟\\userdata_mini')
    install_path = os.getenv('QMT_INSTALL_PATH', 'D:\\国金QMT交易端模拟')

    print(f"会话ID: {session_id}")
    print(f"用户数据路径: {userdata_path}")
    print(f"安装路径: {install_path}")

    # 测试连接方法 - 根据实际API调整
    connection_methods = [
        ("无参数连接", lambda: xtdata.connect()),
        ("带session_id", lambda: xtdata.connect(session_id)),
        ("带路径", lambda: xtdata.connect(userdata_path) if os.path.exists(userdata_path) else None),
    ]

    for method_name, connect_func in connection_methods:
        print(f"\n--- 测试方法: {method_name} ---")
        try:
            print("尝试连接...")
            result = connect_func()

            if result is None:  # 路径不存在的情况
                continue

            print(f"连接结果: {result}")
            print(f"连接结果类型: {type(result)}")

            # QMT连接成功的判断条件可能不同
            if result is None or result == 0 or result == True:
                print("✅ QMT连接成功!")

                # 测试基本功能
                print("\n测试基本功能...")
                try:
                    # 获取股票列表
                    stock_list = xtdata.get_stock_list_in_sector('沪深A股')
                    print(f"✓ 获取到 {len(stock_list)} 只股票")

                    # 获取时间
                    current_time = xtdata.get_trading_date('SH', '20241209')
                    print(f"✓ 获取交易时间: {current_time}")

                    print("🎉 QMT功能测试全部通过!")
                    return True

                except Exception as e:
                    print(f"⚠️ 功能测试失败: {e}")

            else:
                print(f"❌ 连接失败，返回值: {result}")

        except Exception as e:
            print(f"❌ 连接异常: {e}")

    # 尝试直接测试功能（可能不需要显式连接）
    print("\n--- 尝试直接测试功能（可能QMT已自动连接） ---")
    try:
        stock_list = xtdata.get_stock_list_in_sector('沪深A股')
        print(f"✓ 直接获取到 {len(stock_list)} 只股票")
        print("🎉 QMT功能正常!")
        return True
    except Exception as e:
        print(f"❌ 直接功能测试失败: {e}")

    print("\n" + "="*50)
    print("连接失败排查指南:")
    print("1. 确保QMT客户端已启动")
    print("2. 确保QMT客户端已完成账号登录")
    print("3. 检查QMT安装路径是否正确")
    print("4. 确保Python环境配置正确")
    print("5. 尝试以管理员身份运行")
    print("6. 检查防火墙是否阻止了连接")
    print("7. 检查xtquant版本是否与QMT客户端匹配")
    print("="*50)

    return False

if __name__ == "__main__":
    success = test_qmt_connection()
    if success:
        print("\n🎉 QMT连接测试成功!")
    else:
        print("\n❌ QMT连接测试失败，请根据排查指南检查配置")

    input("\n按回车键退出...")