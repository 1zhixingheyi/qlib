#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare数据收集器快速入门示例

这是一个最简单的使用示例，帮助新手快速上手AKShare数据收集器
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

def quick_start():
    """快速开始：下载几只A股的日线数据"""
    print("🚀 AKShare数据收集器快速入门")
    print("=" * 40)

    # 方法1: 使用命令行接口（推荐新手使用）
    print("\n📋 方法1: 使用命令行接口")
    print("在终端中运行以下命令：")
    print("cd scripts/data_collector/akshare")
    print("python run.py download_data --region CN --interval 1d --start 2023-12-01 --end 2023-12-31 --limit_nums 5 --delay 1.0")

    # 方法2: 使用Python代码
    print("\n🐍 方法2: 使用Python代码")
    try:
        from data_collector.akshare.run import Run

        # 创建运行器
        runner = Run(
            source_dir="./quick_start_data",
            normalize_dir="./quick_start_data_normalized",
            region="CN",
            interval="1d"
        )

        # 下载少量数据进行测试
        print("开始下载5只股票的测试数据...")
        runner.download_data(
            start="2023-12-01",
            end="2023-12-31",
            delay=1.0,
            limit_nums=5  # 只下载5只股票
        )
        print("✅ 数据下载完成！")

        # 标准化数据
        print("开始标准化数据...")
        runner.normalize_data()
        print("✅ 数据标准化完成！")

        # 显示结果
        source_files = list(Path("./quick_start_data").glob("*.csv"))
        normalized_files = list(Path("./quick_start_data_normalized").glob("*.csv"))

        print(f"\n📊 下载结果:")
        print(f"原始数据文件: {len(source_files)} 个")
        print(f"标准化文件: {len(normalized_files)} 个")

        if source_files:
            print(f"原始数据保存在: ./quick_start_data/")
            print(f"标准化数据保存在: ./quick_start_data_normalized/")

    except ImportError as e:
        print(f"❌ 导入错误: {e}")
        print("请确保已安装AKShare: pip install akshare")
    except Exception as e:
        print(f"❌ 执行错误: {e}")

    print("\n📚 下一步:")
    print("1. 查看下载的数据文件")
    print("2. 运行 python basic_usage.py 了解更多示例")
    print("3. 阅读 README.md 了解详细配置")
    print("4. 根据需要修改 config.yaml 配置文件")


if __name__ == "__main__":
    quick_start()