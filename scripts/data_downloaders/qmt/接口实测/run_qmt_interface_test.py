#!/usr/bin/env python3
"""
QMT接口测试快速执行脚本
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent.parent.parent
sys.path.insert(0, str(project_root))

def main():
    """执行QMT接口测试"""
    print("🚀 启动QMT接口实测...")
    print("="*60)
    print("📋 测试内容：")
    print("  1. QMT模块可用性检查")
    print("  2. QMT连接状态测试")
    print("  3. 行情数据接口测试")
    print("  4. 基础信息接口测试")
    print("  5. 板块行业接口测试")
    print("  6. 财务数据接口测试")
    print("  7. 期货数据接口测试")
    print("  8. 期权数据接口测试")
    print("  9. 债券数据接口测试")
    print(" 10. 交易接口测试")
    print("="*60)

    try:
        # 导入并运行测试
        from qmt_interface_actual_test import QMTInterfaceActualTester

        tester = QMTInterfaceActualTester()
        json_file, report_file = tester.run_all_tests()

        print(f"\n🎉 测试完成！")
        print(f"📄 详细结果: {json_file}")
        print(f"📋 测试报告: {report_file}")
        print(f"\n💡 请查看生成的Markdown报告了解接口可用情况")

    except ImportError as e:
        print(f"❌ 导入测试模块失败: {e}")
        print("💡 请确保在正确的环境中运行此脚本")
    except Exception as e:
        print(f"❌ 测试执行失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()