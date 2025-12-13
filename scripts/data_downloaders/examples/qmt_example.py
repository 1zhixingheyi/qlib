#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT全能数据下载系统使用示例
演示如何使用新的QMT下载系统

Author: Claude Code Assistant
Date: 2025-01-11
"""

import os
import sys
from pathlib import Path

# 添加必要的路径
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent / 'qmt'))

def basic_usage_example():
    """基础使用示例"""
    print("=" * 60)
    print("QMT全能数据下载系统 - 基础使用示例")
    print("=" * 60)

    try:
        from qmt_downloader import DownloadConfig, DownloadTask, QMTUniversalDownloader

        # 1. 创建下载配置
        print("1. 创建下载配置...")
        config = DownloadConfig()
        print(f"   Tick数据年数: {config.tick_years}")
        print(f"   分钟数据年数: {config.minute_years}")

        # 2. 创建下载任务
        print("2. 创建下载任务...")
        task = DownloadTask(
            symbols=['000001.SZ', '000002.SZ'],
            frequency='1d',
            start_date='2024-01-01',
            end_date='2024-12-31'
        )
        print(f"   股票代码: {task.symbols}")
        print(f"   数据频率: {task.frequency}")

        # 3. 创建下载器实例
        print("3. 创建下载器...")
        downloader = QMTUniversalDownloader(config)
        print("   ✅ 下载器创建成功")

        print("\n💡 提示：")
        print("- 请确保已安装QMT: pip install xtquant")
        print("- 请启动QMT客户端并登录")
        print("- 运行前请执行: python run_qmt_universal.py status")

    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print("请确保已安装必要依赖：pip install xtquant pandas numpy loguru")
    except Exception as e:
        print(f"❌ 运行失败: {e}")

def config_example():
    """配置示例"""
    print("\n" + "=" * 60)
    print("配置示例")
    print("=" * 60)

    try:
        # 使用统一的配置管理器
        project_root = Path(__file__).parent.parent.parent.parent
        config_path = project_root / 'scripts' / 'data_collector'
        sys.path.insert(0, str(config_path))
        print(f"添加配置路径: {config_path}")
        from config_manager import ConfigManager

        # 1. 创建配置管理器
        print("1. 创建统一配置管理器...")
        config_manager = ConfigManager(load_data_config=True)

        # 2. 获取QMT配置
        print("2. 获取QMT配置...")
        qmt_config = config_manager.get_qmt_config()

        # 3. 显示配置内容
        print("3. QMT配置内容：")
        print(f"   数据目录: {qmt_config['data_dir']}")
        print(f"   缓存目录: {qmt_config['cache_dir']}")
        print(f"   日志级别: {qmt_config['log_level']}")
        print(f"   最大工作线程: {qmt_config['max_workers']}")

        # 4. 环境变量配置示例
        print("4. 环境变量配置示例：")
        print("   可在.env.data文件中设置：")
        print("   QMT_DATA_DIR=./qmt_data")
        print("   QMT_CACHE_DIR=./qmt_cache")
        print("   QMT_LOG_LEVEL=INFO")
        print("   QMT_MAX_WORKERS=4")

        print("✅ 配置示例运行成功！")
        print("💡 提示：配置统一由ConfigManager管理，通过.env.data文件设置")

    except Exception as e:
        print(f"❌ 配置示例失败: {e}")
        print("请确保scripts/data_collector/config_manager.py可用")

def quick_start_example():
    """快速启动示例"""
    print("\n" + "=" * 60)
    print("快速启动示例")
    print("=" * 60)

    try:
        from qmt_quick_start import QuickDataCollector

        # 1. 创建快速收集器
        print("1. 创建快速数据收集器...")
        collector = QuickDataCollector()

        # 2. 显示支持的操作
        print("2. 支持的操作：")
        print("   - check_connection: 检查QMT连接")
        print("   - list_available_data: 列出可用数据")
        print("   - download_daily_data: 下载日线数据")
        print("   - download_minute_data: 下载分钟数据")
        print("   - download_tick_data: 下载tick数据")

        # 3. 模拟快速操作
        print("3. 快速操作示例：")
        print("   # 检查连接")
        print("   collector.check_connection()")
        print("   ")
        print("   # 下载日线数据")
        print("   collector.download_daily_data(['000001.SZ'], '2024-01-01', '2024-12-31')")

        print("✅ 快速启动示例运行成功！")
        print("💡 提示：使用python qmt_quick_start.py直接运行")

    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print("请确保qmt_quick_start.py可用")
    except Exception as e:
        print(f"❌ 快速启动示例失败: {e}")

def diagnostic_example():
    """诊断工具示例"""
    print("\n" + "=" * 60)
    print("诊断工具示例")
    print("=" * 60)

    try:
        from qmt_diagnostic import QMTDiagnosticTool

        # 1. 创建诊断工具
        print("1. 创建QMT诊断工具...")
        diagnostic = QMTDiagnosticTool()

        # 2. 显示诊断功能
        print("2. 诊断功能：")
        print("   - check_environment: 检查运行环境")
        print("   - check_qmt_connection: 检查QMT连接")
        print("   - test_data_download: 测试数据下载")
        print("   - generate_report: 生成诊断报告")

        # 3. 模拟诊断操作
        print("3. 诊断操作示例：")
        print("   # 运行完整诊断")
        print("   diagnostic.run_full_diagnostic()")
        print("   ")
        print("   # 检查环境")
        print("   diagnostic.check_environment()")

        print("✅ 诊断工具示例运行成功！")
        print("💡 提示：使用python qmt_diagnostic.py直接运行诊断")

    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print("请确保qmt_diagnostic.py可用")
    except Exception as e:
        print(f"❌ 诊断工具示例失败: {e}")

def main():
    """主函数"""
    print("🎯 QMT全能数据下载系统 - 使用示例")
    print("请确保已安装依赖: pip install xtquant pandas numpy loguru\n")

    # 检查QMT环境
    try:
        import xtquant
        print("✅ 检测到xtquant库")
    except ImportError:
        print("⚠️  警告: 未检测到 xtquant 库")
        print("   请安装: pip install xtquant\n")

    # 运行各个示例
    basic_usage_example()
    config_example()
    quick_start_example()
    diagnostic_example()

    print("\n" + "=" * 60)
    print("🎉 所有示例运行完成！")
    print("=" * 60)

    print("\n📚 更多信息:")
    print("- 完整文档: ./qmt/QMT_README.md")
    print("- 运行系统: python run_qmt_universal.py --help")
    print("- 配置管理: 通过.env.data文件和环境变量配置")
    print("- 统一配置: scripts/data_collector/config_manager.py")

    print("\n🚀 快速开始:")
    print("1. 启动QMT客户端并登录")
    print("2. 检查状态: python run_qmt_universal.py status")
    print("3. 测试下载: python run_qmt_universal.py test")
    print("4. 开始下载: python run_qmt_universal.py download --symbols 000001.SZ")

if __name__ == "__main__":
    main()