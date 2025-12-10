#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
快速测试脚本
验证统一调度器的基本功能
"""

import sys
import tempfile
import yaml
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_basic_functionality():
    """测试基本功能"""
    print("🧪 开始快速测试...")

    try:
        # 导入调度器
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).parent))
        from scheduler import DataSourceScheduler, UnifiedDataDownloader
        print("✅ 调度器导入成功")

        # 创建临时配置文件
        temp_config = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        test_config = {
            "data_sources": {
                "daily": [
                    {"name": "baostock", "priority": 1, "enabled": True}
                ]
            },
            "global_settings": {
                "auto_switch_enabled": True,
                "max_retries": 2,
                "max_workers": 4
            }
        }
        yaml.dump(test_config, temp_config, default_flow_style=False)
        temp_config.close()

        # 创建调度器
        scheduler = DataSourceScheduler(temp_config.name)
        print("✅ 调度器创建成功")

        # 获取配置摘要
        summary = scheduler.get_config_summary()
        print(f"✅ 配置摘要: {summary['total_collectors']} 个收集器")

        # 测试映射函数
        mapped = scheduler._map_interval("1d")
        print(f"✅ 周期映射: 1d -> {mapped}")

        # 获取可用收集器
        collectors = scheduler.get_collector_for_interval("daily")
        print(f"✅ 日线收集器数量: {len(collectors)}")

        # 创建下载器
        downloader = UnifiedDataDownloader()
        print("✅ 下载器创建成功")

        # 清理临时文件
        Path(temp_config.name).unlink()

        print("\n🎉 所有基本功能测试通过!")
        return True

    except ImportError as e:
        print(f"❌ 导入错误: {e}")
        return False
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False

def test_command_line_tool():
    """测试命令行工具"""
    print("\n🔧 测试命令行工具...")

    try:
        import subprocess
        import sys

        # 测试帮助信息
        result = subprocess.run([
            sys.executable, "download.py", "--help"
        ], capture_output=True, text=True, cwd=Path(__file__).parent)

        if result.returncode == 0:
            print("✅ 命令行工具帮助信息正常")
            return True
        else:
            print(f"❌ 命令行工具错误: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ 命令行工具测试失败: {e}")
        return False

def test_configuration():
    """测试配置文件"""
    print("\n⚙️ 测试配置文件...")

    try:
        config_path = Path(__file__).parent / "config" / "data_source_config.yaml"

        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            print("✅ 配置文件加载成功")
            print(f"✅ 数据源配置: {list(config.get('data_sources', {}).keys())}")
            print(f"✅ 全局设置: {list(config.get('global_settings', {}).keys())}")
            return True
        else:
            print("❌ 配置文件不存在")
            return False

    except Exception as e:
        print(f"❌ 配置文件测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("Qlib 统一数据下载器 - 快速测试")
    print("=" * 60)

    tests = [
        ("基本功能测试", test_basic_functionality),
        ("命令行工具测试", test_command_line_tool),
        ("配置文件测试", test_configuration),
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
    print(f"📊 测试结果: {passed}/{total} 通过")

    if passed == total:
        print("🎉 所有测试通过! 系统已准备就绪。")
        return 0
    else:
        print("⚠️ 部分测试失败，请检查配置和依赖。")
        return 1

if __name__ == "__main__":
    sys.exit(main())