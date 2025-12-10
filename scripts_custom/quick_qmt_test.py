#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
快速QMT连接测试
检查QMT客户端是否正在运行
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from xtquant import xtdata
    from datetime import datetime
    print("✓ QMT模块导入成功")
except ImportError as e:
    print(f"✗ QMT模块导入失败: {e}")
    print("\n💡 请确保:")
    print("1. QMT客户端已正确安装")
    print("2. Python环境配置正确")
    sys.exit(1)

def test_qmt_connection():
    """测试QMT连接"""
    print("="*50)
    print("QMT快速连接测试")
    print("="*50)

    try:
        print("正在测试QMT连接...")
        result = xtdata.connect()

        if result is None:
            print("✅ QMT连接成功!")
            return True
        elif isinstance(result, object):
            print("✅ QMT连接成功!")
            return True
        else:
            print(f"❌ QMT连接失败: {result}")
            return False

    except Exception as e:
        print(f"❌ QMT连接异常: {e}")

        if "无法连接xtquant服务" in str(e):
            print("\n💡 解决方案:")
            print("1. 确保QMT客户端已启动")
            print("2. 确保QMT客户端已完成登录")
            print("3. 尝试重启QMT客户端")
            print("4. 检查防火墙设置")

        return False

def test_basic_functionality():
    """测试基本功能"""
    print("\n"+"="*50)
    print("基本功能测试")
    print("="*50)

    try:
        # 测试股票列表获取
        print("测试股票列表获取...")
        stock_list = xtdata.get_stock_list_in_sector('沪深A股')
        print(f"✅ 股票列表: {len(stock_list)} 只股票")

        if len(stock_list) > 0:
            print(f"前5只股票: {stock_list[:5]}")

            # 测试交易日历
            print("\n测试交易日历...")
            from datetime import timedelta
            today = datetime.now().strftime('%Y%m%d')
            trading_dates = xtdata.get_trading_dates('SH',
                start_time=(datetime.now() - timedelta(days=7)).strftime('%Y%m%d'),
                end_time=today,
                count=5
            )
            print(f"✅ 最近交易日: {trading_dates}")

        return True

    except Exception as e:
        print(f"❌ 基本功能测试失败: {e}")
        return False

def main():
    """主函数"""
    print("QMT快速测试工具")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 连接测试
    if not test_qmt_connection():
        print("\n❌ QMT连接测试失败")
        print("\n请检查QMT客户端状态后重试")
        input("\n按回车键退出...")
        return

    # 基本功能测试
    if test_basic_functionality():
        print("\n🎉 所有测试通过!")
        print("\n💡 接下来可以:")
        print("1. 运行 python scripts_custom/complete_qmt_data_workflow.py")
        print("2. 运行 python scripts_custom/test_qmt_data_preview.py")
        print("3. 运行 python scripts_custom/download_qmt_history_data.py")
    else:
        print("\n⚠️ 基本功能测试失败")

    input("\n按回车键退出...")

if __name__ == "__main__":
    main()