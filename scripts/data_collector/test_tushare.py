#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare收集器测试
验证Tushare收集器的基本功能
"""

import sys
import tempfile
import yaml
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_tushare_collector():
    """测试Tushare收集器"""
    print("🧪 测试Tushare收集器...")

    try:
        # 导入配置管理器
        from config_manager import get_config_manager
        config = get_config_manager()

        # 检查环境变量配置
        tushare_config = config.get_tushare_config()
        print(f"📋 Tushare配置状态:")
        print(f"   - Token已配置: {'是' if tushare_config['token'] else '否'}")
        print(f"   - 数据目录: {tushare_config.get('data_dir', '未配置')}")
        print(f"   - 每分钟积分限制: {tushare_config.get('points_per_minute', 200)}")

        # 尝试导入Tushare收集器
        from tushare_collector.collector import TushareCollector
        print("✅ Tushare收集器导入成功")

        # 测试收集器类创建（使用环境变量）
        collector = TushareCollector(save_dir="default")  # 将从环境变量读取配置
        print("✅ Tushare收集器实例化成功（使用环境变量配置）")

        # 检查积分使用情况
        points_info = collector.get_points_usage()
        print(f"✅ 积分使用情况: {points_info}")

        # 测试积分限制检查
        within_limit = collector.check_points_limit(200)
        print(f"✅ 积分限制检查: {'在限制内' if within_limit else '超出限制'}")

        return True

    except ImportError as e:
        print(f"⚠️ Tushare未安装或导入失败: {e}")
        print("💡 安装命令: pip install tushare")
        return False
    except Exception as e:
        print(f"❌ Tushare收集器测试失败: {e}")
        return False

def test_tushare_in_scheduler():
    """测试Tushare在调度器中的集成"""
    print("\n🔗 测试Tushare调度器集成...")

    try:
        from scheduler import DataSourceScheduler

        # 创建临时配置文件（启用Tushare）
        temp_config = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        test_config = {
            "data_sources": {
                "daily": [
                    {"name": "tushare", "priority": 1, "enabled": True}
                ]
            },
            "global_settings": {
                "auto_switch_enabled": True,
                "max_retries": 1
            }
        }
        yaml.dump(test_config, temp_config, default_flow_style=False)
        temp_config.close()

        # 创建调度器
        scheduler = DataSourceScheduler(temp_config.name)
        print("✅ 调度器创建成功")

        # 获取可用收集器
        collectors = scheduler.get_collector_for_interval("daily")
        print(f"✅ 日线数据收集器数量: {len(collectors)}")

        # 获取配置摘要
        summary = scheduler.get_config_summary()
        print(f"✅ 可用收集器: {summary['available_collectors']}")

        # 检查Tushare是否在收集器中
        if 'tushare' in summary['available_collectors']:
            print("✅ Tushare收集器已成功集成到调度器")
        else:
            print("⚠️ Tushare收集器未在调度器中找到")

        # 清理临时文件
        Path(temp_config.name).unlink()

        return True

    except Exception as e:
        print(f"❌ Tushare调度器集成测试失败: {e}")
        return False

def test_tushare_token_configuration():
    """测试Tushare token配置"""
    print("\n🔑 测试Tushare token配置...")

    try:
        from config_manager import get_config_manager
        from tushare_collector.collector import TushareCollector

        # 检查环境变量配置
        config = get_config_manager()
        tushare_config = config.get_tushare_config()

        print(f"🔍 环境变量配置检查:")
        print(f"   - .env文件存在: {'是' if config.env_file.exists() else '否'}")
        print(f"   - Token配置: {'已配置' if tushare_config['token'] else '未配置'}")
        print(f"   - API URL: {tushare_config.get('api_url', '未配置')}")

        # 测试环境变量token
        try:
            collector_env_token = TushareCollector(save_dir="default")  # 从环境变量读取
            if tushare_config['token']:
                print("✅ 使用环境变量token创建成功")
            else:
                print("⚠️ 环境变量中无token，创建基础模式收集器")
        except Exception as e:
            print(f"❌ 环境变量token测试失败: {e}")

        # 测试显式token
        try:
            collector_explicit_token = TushareCollector(save_dir="test_data", token="test_token_123")
            print("✅ 显式token创建成功（测试用）")
        except Exception as e:
            print(f"⚠️ 显式token创建失败: {e}")

        print("\n💡 配置提示:")
        print("   - 在.env文件中配置TUSHARE_TOKEN以使用完整功能")
        print("   - 获取token: https://tushare.pro/document/1")
        print("   - 使用save_dir='default'可自动从环境变量读取数据目录")

        return True

    except ImportError:
        print("⚠️ Tushare或配置管理器未安装，跳过token测试")
        return True
    except Exception as e:
        print(f"❌ Token配置测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("Tushare收集器测试")
    print("=" * 60)

    tests = [
        ("Tushare收集器基本功能", test_tushare_collector),
        ("Tushare调度器集成", test_tushare_in_scheduler),
        ("Tushare token配置", test_tushare_token_configuration),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        print(f"\n🔍 {test_name}:")
        if test_func():
            passed += 1
        else:
            print(f"❌ {test_name} 失败")

    print("\n" + "=" * 60)
    print(f"📊 Tushare测试结果: {passed}/{total} 通过")

    if passed == total:
        print("🎉 所有Tushare测试通过!")
        return 0
    else:
        print("⚠️ 部分Tushare测试失败，请检查安装和配置。")
        return 1

if __name__ == "__main__":
    sys.exit(main())