#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare全能数据下载系统使用示例
演示如何使用新的Tushare下载系统

Author: Claude Code Assistant
Date: 2025-01-11
"""

import os
import sys
from pathlib import Path

# 添加必要的路径
sys.path.append(str(Path(__file__).parent.parent.parent))
sys.path.append(str(Path(__file__).parent.parent / 'tushare'))

def basic_usage_example():
    """基础使用示例"""
    print("=" * 60)
    print("Tushare全能数据下载系统 - 基础使用示例")
    print("=" * 60)

    try:
        from tushare_main import TushareDownloadSystem

        # 1. 创建系统实例
        print("1. 创建下载系统...")
        system = TushareDownloadSystem()

        # 2. 初始化系统
        print("2. 初始化系统组件...")
        system.initialize()

        # 3. 生成系统报告
        print("3. 生成系统状态报告...")
        system.generate_system_report()

        print("✅ 基础示例运行成功！")
        print("\n💡 提示：")
        print("- 请设置环境变量 TUSHARE_TOKEN")
        print("- 使用 --create-config 创建配置文件")
        print("- 使用 --mode full 运行完整下载")

    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print("请确保已安装必要依赖：pip install tushare pandas numpy loguru")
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

        # 2. 获取Tushare配置
        print("2. 获取Tushare配置...")
        tushare_config = config_manager.get_tushare_config()

        # 3. 显示配置内容
        print("3. Tushare配置内容：")
        print(f"   API URL: {tushare_config['api_url']}")
        print(f"   每分钟积分限制: {tushare_config['points_per_minute']}")
        print(f"   数据目录: {tushare_config['data_dir']}")
        print(f"   缓存目录: {tushare_config['cache_dir']}")
        print(f"   日志级别: {tushare_config['log_level']}")
        print(f"   Token状态: {'已设置' if tushare_config['token'] else '未设置'}")

        # 4. 环境变量配置示例
        print("4. 环境变量配置示例：")
        print("   可在.env.data文件中设置：")
        print("   TUSHARE_TOKEN=your_token_here")
        print("   TUSHARE_POINTS_PER_MINUTE=500")
        print("   TUSHARE_DATA_DIR=./tushare_data")
        print("   TUSHARE_LOG_LEVEL=INFO")

        print("✅ 配置示例运行成功！")
        print("💡 提示：配置统一由ConfigManager管理，通过.env.data文件设置")

    except Exception as e:
        print(f"❌ 配置示例失败: {e}")
        print("请确保scripts/data_collector/config_manager.py可用")

def quality_check_example():
    """数据质量检查示例"""
    print("\n" + "=" * 60)
    print("数据质量检查示例")
    print("=" * 60)

    try:
        import pandas as pd
        import numpy as np
        from tushare_quality_manager import TushareQualityManager

        # 1. 创建示例数据
        print("1. 创建示例数据...")
        dates = pd.date_range('2024-01-01', periods=100, freq='D')
        data = {
            'ts_code': ['000001.SZ'] * 100,
            'trade_date': [d.strftime('%Y%m%d') for d in dates],
            'open': np.random.uniform(10, 20, 100),
            'high': np.random.uniform(10, 25, 100),
            'low': np.random.uniform(5, 20, 100),
            'close': np.random.uniform(10, 20, 100),
            'volume': np.random.uniform(1000000, 10000000, 100)
        }
        df = pd.DataFrame(data)

        # 2. 故意引入一些质量问题
        print("2. 引入数据质量问题...")
        df.loc[10, 'open'] = np.nan  # 缺失值
        df.loc[20:25, 'volume'] = -1000  # 负值
        df.loc[30, 'high'] = 5  # 价格逻辑错误

        # 3. 创建质量管理器
        print("3. 创建质量管理器...")
        quality_manager = TushareQualityManager(enable_auto_fix=True)

        # 4. 执行质量检查
        print("4. 执行质量检查...")
        report = quality_manager.check_data_quality(df, 'daily')

        # 5. 显示结果
        print("5. 质量检查结果：")
        print(f"   质量分数: {report.quality_score:.3f}")
        print(f"   质量等级: {report.quality_level.value}")
        print(f"   发现问题: {len(report.issues)} 个")

        for i, issue in enumerate(report.issues[:3], 1):
            print(f"   问题{i}: {issue.description} ({issue.severity.value})")

        print("✅ 质量检查示例运行成功！")

    except Exception as e:
        print(f"❌ 质量检查示例失败: {e}")

def storage_example():
    """存储管理示例"""
    print("\n" + "=" * 60)
    print("存储管理示例")
    print("=" * 60)

    try:
        import pandas as pd
        from tushare_storage import create_storage_manager

        # 1. 创建示例数据
        print("1. 创建示例数据...")
        data = {
            'ts_code': ['000001.SZ', '000002.SZ'],
            'close': [10.5, 20.8],
            'volume': [1000000, 2000000]
        }
        df = pd.DataFrame(data)

        # 2. 创建存储管理器
        print("2. 创建存储管理器...")
        storage = create_storage_manager("example_storage")

        # 3. 保存数据
        print("3. 保存数据...")
        file_path = storage.save_data(
            df,
            api_name="daily",
            symbol="000001.SZ",
            start_date="20240101",
            end_date="20240102"
        )
        print(f"   保存位置: {file_path}")

        # 4. 加载数据
        print("4. 加载数据...")
        loaded_data = storage.load_data("daily", symbol="000001.SZ")
        if loaded_data is not None:
            print(f"   加载成功: {len(loaded_data)} 条记录")

        # 5. 显示存储统计
        print("5. 存储统计:")
        stats = storage.get_storage_stats()
        print(f"   总文件数: {stats['total_files']}")
        print(f"   总大小: {stats['total_size_mb']:.2f} MB")

        print("✅ 存储管理示例运行成功！")

    except Exception as e:
        print(f"❌ 存储管理示例失败: {e}")

def main():
    """主函数"""
    print("🎯 Tushare全能数据下载系统 - 使用示例")
    print("请确保已安装依赖: pip install tushare pandas numpy loguru pyarrow\n")

    # 检查Token
    if not os.getenv('TUSHARE_TOKEN'):
        print("⚠️  警告: 未检测到 TUSHARE_TOKEN 环境变量")
        print("   某些示例可能无法正常运行\n")

    # 运行各个示例
    basic_usage_example()
    config_example()
    quality_check_example()
    storage_example()

    print("\n" + "=" * 60)
    print("🎉 所有示例运行完成！")
    print("=" * 60)

    print("\n📚 更多信息:")
    print("- 完整文档: ./tushare/TUSHARE_README.md")
    print("- 运行系统: python run_tushare.py --help")
    print("- 配置管理: 通过.env.data文件和环境变量配置")
    print("- 统一配置: scripts/data_collector/config_manager.py")

if __name__ == "__main__":
    main()