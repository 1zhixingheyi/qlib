#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
环境变量配置使用示例
演示如何使用统一的配置管理器

Author: Claude Code Assistant
Date: 2024-12-10
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

def test_config_manager():
    """测试配置管理器功能"""
    print("🔧 配置管理器测试")
    print("=" * 60)

    try:
        from config_manager import get_config_manager

        # 获取配置管理器实例
        config = get_config_manager()
        config.print_config_summary()

        # 测试各种配置获取
        print("\n📊 配置获取测试:")
        print(f"   Qlib数据目录: {config.get_path('QLIB_DATA_DIR')}")
        print(f"   请求延迟: {config.get_float('REQUEST_DELAY', 0.1)}秒")
        print(f"   最大重试: {config.get_int('MAX_RETRIES', 5)}次")

        # 测试Tushare配置
        print(f"\n🔵 Tushare配置:")
        tushare_config = config.get_tushare_config()
        print(f"   Token状态: {'已配置' if tushare_config['token'] else '未配置'}")
        print(f"   数据目录: {tushare_config['data_dir']}")
        print(f"   积分限制: {tushare_config['points_per_minute']}/分钟")

        # 测试QMT配置
        print(f"\n🏆 QMT配置:")
        qmt_config = config.get_qmt_config()
        print(f"   安装路径: {qmt_config['install_path']}")
        print(f"   连接模式: {qmt_config['connection_mode']}")
        print(f"   会话ID: {qmt_config['session_id']}")

        # 验证配置
        print(f"\n✅ 配置验证:")
        print(f"   Tushare配置: {'有效' if config.validate_tushare_config() else '无效'}")
        print(f"   QMT配置: {'有效' if config.validate_qmt_config() else '无效'}")

        return True

    except Exception as e:
        print(f"❌ 配置管理器测试失败: {e}")
        return False


def test_tushare_collector():
    """测试Tushare收集器"""
    print("\n📊 Tushare收集器测试")
    print("=" * 60)

    try:
        from tushare_collector.collector import TushareCollector

        # 使用环境变量配置创建收集器
        collector = TushareCollector(save_dir="default")  # 从环境变量读取配置
        print("✅ Tushare收集器创建成功（使用环境变量配置）")

        # 检查配置状态
        points_info = collector.get_points_usage()
        print(f"   积分配置: {points_info}")

        # 测试股票列表设置
        test_stocks = ["000001.SZ", "600000.SH"]
        collector.set_instrument_list(test_stocks)
        print(f"   设置测试股票: {len(test_stocks)} 只")

        return True

    except Exception as e:
        print(f"❌ Tushare收集器测试失败: {e}")
        return False


def test_qmt_collector():
    """测试QMT收集器"""
    print("\n🏆 QMT收集器测试")
    print("=" * 60)

    try:
        from qmt.collector import QMTCollector

        # 使用环境变量配置创建收集器
        collector = QMTCollector(save_dir="default", interval="1d")
        print("✅ QMT收集器创建成功（使用环境变量配置）")

        # 检查配置状态
        print(f"   配置信息:")
        print(f"   - 会话ID: {collector.session_id}")
        print(f"   - 连接模式: {collector.qmt_connection_mode}")
        print(f"   - 数据频率: {collector.interval}")

        return True

    except Exception as e:
        print(f"❌ QMT收集器测试失败: {e}")
        return False


def create_usage_example():
    """创建使用示例"""
    print("\n📝 使用示例代码")
    print("=" * 60)

    example_code = '''
# 1. 使用配置管理器
from config_manager import get_config_manager

config = get_config_manager()
tushare_token = config.get('TUSHARE_TOKEN')
qmt_path = config.get_path('QMT_INSTALL_PATH')

# 2. 创建Tushare收集器（自动读取环境变量）
from tushare_collector.collector import TushareCollector

# 使用默认配置（从.env读取）
collector = TushareCollector(save_dir="default")

# 手动指定配置
collector = TushareCollector(
    save_dir="./my_data",
    token="your_token_here",
    delay=1.0
)

# 3. 创建QMT收集器（自动读取环境变量）
from qmt.collector import QMTCollector

# 使用默认配置（从.env读取）
collector = QMTCollector(save_dir="default", interval="1m")

# 4. 验证配置
config = get_config_manager()
if config.validate_tushare_config():
    print("Tushare配置有效")

if config.validate_qmt_config():
    print("QMT配置有效")

# 5. 创建必要目录
config.create_directories()
'''

    print(example_code)


def main():
    """主函数"""
    print("🚀 环境变量配置使用示例")
    print("=" * 60)

    tests = [
        ("配置管理器", test_config_manager),
        ("Tushare收集器", test_tushare_collector),
        ("QMT收集器", test_qmt_collector),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                print(f"❌ {test_name} 测试失败")
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {e}")

    print(f"\n📊 测试结果: {passed}/{total} 通过")

    # 显示使用示例
    create_usage_example()

    # 提供配置建议
    print("\n💡 配置建议:")
    print("1. 确保.env文件包含所有必要的配置项")
    print("2. 不要将.env文件提交到版本控制系统")
    print("3. 使用save_dir='default'自动读取环境变量配置")
    print("4. 调用config.create_directories()创建必要的目录")
    print("5. 使用config.validate_*_config()验证配置有效性")

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())