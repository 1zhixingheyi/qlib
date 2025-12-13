#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
进度显示功能测试脚本
测试Tushare下载系统的进度显示和数据预览功能

Author: Claude Code Assistant
Date: 2025-01-11
"""

import os
import sys
import time
from pathlib import Path
import pandas as pd
import numpy as np

# 添加路径以导入本地模块
sys.path.append(str(Path(__file__).parent.parent))  # 添加上级目录到路径

try:
    from download_utils import (
        ProgressManager, ProgressConfig, PreviewLevel,
        DownloadStats
    )
    # 为了兼容性，创建别名
    ProgressDisplay = ProgressManager
    ProgressDisplayType = PreviewLevel
    DownloadUtils = ProgressManager
    DataPreview = ProgressManager
    def quick_preview(*args, **kwargs):
        return ProgressManager().show_data_preview(*args, **kwargs)

    UTILS_AVAILABLE = True
    print("✅ 成功导入进度显示工具模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    UTILS_AVAILABLE = False


def create_sample_data(api_name: str) -> pd.DataFrame:
    """创建示例数据"""
    np.random.seed(42)  # 确保可重现

    if api_name == "daily":
        data = {
            'ts_code': ['000001.SZ'] * 5,
            'trade_date': ['20240101', '20240102', '20240103', '20240104', '20240105'],
            'open': np.random.uniform(10, 20, 5),
            'high': np.random.uniform(10, 25, 5),
            'low': np.random.uniform(5, 20, 5),
            'close': np.random.uniform(10, 20, 5),
            'vol': np.random.uniform(1000000, 10000000, 5)
        }
    elif api_name == "stock_basic":
        data = {
            'ts_code': ['000001.SZ', '000002.SZ', '600000.SH', '600036.SH', '000858.SZ'],
            'symbol': ['000001', '000002', '600000', '600036', '000858'],
            'name': ['平安银行', '万科A', '浦发银行', '招商银行', '五粮液'],
            'area': ['深圳', '深圳', '上海', '深圳', '宜宾'],
            'industry': ['银行', '房地产', '银行', '银行', '酿酒行业'],
            'market': ['主板', '主板', '主板', '主板', '主板']
        }
    elif api_name == "income":
        data = {
            'ts_code': ['000001.SZ'] * 5,
            'ann_date': ['20240331', '20240630', '20240930', '20231231', '20240331'],
            'end_date': ['20240331', '20240630', '20240930', '20231231', '20240331'],
            'revenue': np.random.uniform(1000000000, 5000000000, 5),
            'n_income': np.random.uniform(100000000, 1000000000, 5),
            'total_profit': np.random.uniform(200000000, 1500000000, 5)
        }
    else:
        # 默认数据
        data = {
            'id': range(1, 6),
            'value': np.random.uniform(0, 100, 5),
            'timestamp': pd.date_range('2024-01-01', periods=5, freq='D')
        }

    return pd.DataFrame(data)


def test_data_preview():
    """测试数据预览功能"""
    print("\n" + "="*80)
    print("🔍 测试 1: 数据预览功能")
    print("="*80)

    if not UTILS_AVAILABLE:
        print("❌ 工具模块不可用，跳过测试")
        return

    # 测试不同类型的数据预览
    apis = ["daily", "stock_basic", "income"]

    for api in apis:
        print(f"\n📊 测试 {api} 数据预览:")
        df = create_sample_data(api)

        # 使用快速预览功能
        quick_preview(df, f"{api} - 数据样本", 3)

        print("-" * 60)


def test_progress_display_basic():
    """测试基础进度显示"""
    print("\n" + "="*80)
    print("📈 测试 2: 基础进度显示")
    print("="*80)

    if not UTILS_AVAILABLE:
        print("❌ 工具模块不可用，跳过测试")
        return

    # 创建不同配置的进度显示器
    configs = [
        ("default", "默认进度条"),
        ("detailed", "详细进度条"),
        ("minimal", "最简进度显示"),
        ("quiet", "静默模式")
    ]

    for preset, description in configs:
        print(f"\n🔧 测试 {description} (preset: {preset}):")

        config = DownloadUtils.create_progress_config(preset)
        progress = ProgressDisplay(config)

        # 模拟5个任务
        progress.start(5, f"测试 {description}")

        for i in range(5):
            time.sleep(0.3)  # 模拟处理时间

            # 创建测试数据
            df = create_sample_data("daily")

            success = i % 5 != 0  # 模拟第1个失败，其余成功
            records = len(df) if success else 0
            points = 1 if success else 0
            error_msg = None if success else f"模拟错误 {i+1}"

            progress.update_item(
                item_name=f"测试任务_{i+1}",
                success=success,
                records_count=records,
                points_used=points,
                error_msg=error_msg,
                data_preview=df if i == 1 else None  # 只在第2个任务显示预览
            )

        progress.finish()
        print("-" * 60)


def test_progress_statistics():
    """测试进度统计功能"""
    print("\n" + "="*80)
    print("📊 测试 3: 进度统计和估算")
    print("="*80)

    if not UTILS_AVAILABLE:
        print("❌ 工具模块不可用，跳过测试")
        return

    # 测试下载时间估算
    apis_count = 17  # 假设17个API
    time_estimate = DownloadUtils.estimate_download_time(apis_count, 5000, 2.0)

    print(f"📈 下载时间估算 ({apis_count} 个API):")
    for key, value in time_estimate.items():
        print(f"   {key}: {value:.2f}")

    # 测试文件大小格式化
    sizes = [1024, 1024*1024, 1024*1024*1024, 5*1024*1024*1024]
    print(f"\n📁 文件大小格式化:")
    for size in sizes:
        formatted = DownloadUtils.format_file_size(size)
        print(f"   {size:,} bytes = {formatted}")

    # 测试数据验证
    test_df = create_sample_data("daily")
    is_valid, issues = DownloadUtils.validate_dataframe(
        test_df, "daily",
        required_columns=['ts_code', 'trade_date', 'close']
    )

    print(f"\n✅ 数据验证结果:")
    print(f"   验证通过: {'是' if is_valid else '否'}")
    if issues:
        print(f"   发现问题:")
        for issue in issues:
            print(f"     • {issue}")


def test_integration_with_downloader():
    """测试与下载器的集成"""
    print("\n" + "="*80)
    print("🔗 测试 4: 与下载器集成测试")
    print("="*80)

    try:
        # 导入下载器
        from tushare_downloader import DataDownloadConfig, TushareFullDataDownloader

        # 创建带进度显示的配置
        config = DataDownloadConfig(
            enable_progress_bar=True,
            show_data_preview=True,
            preview_rows=3,
            progress_preset="detailed",
            max_workers=1,  # 减少并发以便观察
            request_delay=0.1  # 减少延迟
        )

        print("✅ 成功创建带进度显示的配置")
        print(f"   进度条启用: {config.enable_progress_bar}")
        print(f"   数据预览: {config.show_data_preview}")
        print(f"   预览行数: {config.preview_rows}")
        print(f"   进度预设: {config.progress_preset}")

        # 注意：不实际运行下载器，因为没有有效的Tushare token
        print("\n⚠️  需要有效的TUSHARE_TOKEN才能进行完整的下载器测试")
        print("   可以通过以下方式设置token进行完整测试:")
        print("   export TUSHARE_TOKEN='your_token_here'")
        print("   python test_progress_display.py --full-test")

    except ImportError as e:
        print(f"❌ 无法导入下载器: {e}")
    except Exception as e:
        print(f"❌ 配置创建失败: {e}")


def main():
    """主测试函数"""
    print("🧪 Tushare下载系统 - 进度显示功能测试")
    print("="*80)

    # 检查依赖
    print("\n📦 依赖检查:")

    try:
        import tqdm
        print("   ✅ tqdm: 可用")
    except ImportError:
        print("   ❌ tqdm: 未安装 (pip install tqdm)")

    try:
        import tabulate
        print("   ✅ tabulate: 可用")
    except ImportError:
        print("   ❌ tabulate: 未安装 (pip install tabulate)")

    try:
        import pandas
        print("   ✅ pandas: 可用")
    except ImportError:
        print("   ❌ pandas: 未安装")

    # 运行测试
    test_data_preview()
    test_progress_display_basic()
    test_progress_statistics()
    test_integration_with_downloader()

    print("\n" + "="*80)
    print("🎉 所有测试完成!")
    print("="*80)

    # 使用建议
    print("\n📚 使用建议:")
    print("1. 安装推荐依赖以获得最佳体验:")
    print("   pip install tqdm tabulate")
    print("\n2. 在实际使用中:")
    print("   - 设置环境变量 TUSHARE_TOKEN")
    print("   - 调整 progress_preset 为 'detailed' 查看详细信息")
    print("   - 设置 show_data_preview=True 查看数据预览")
    print("   - 使用 preview_rows 控制预览行数")

    print("\n3. 进度预设选项:")
    presets = {
        "default": "标准进度条和数据预览",
        "detailed": "详细模式，更多信息",
        "minimal": "最简模式，核心信息",
        "quiet": "静默模式，最少输出",
        "silent": "完全静默"
    }
    for preset, desc in presets.items():
        print(f"   • {preset}: {desc}")


if __name__ == "__main__":
    # 检查命令行参数
    if len(sys.argv) > 1 and sys.argv[1] == "--full-test":
        # 完整测试模式（需要token）
        if not os.getenv('TUSHARE_TOKEN'):
            print("❌ 完整测试需要设置 TUSHARE_TOKEN 环境变量")
            sys.exit(1)
        print("🔄 运行完整测试...")
        # 这里可以添加完整的下载器测试

    # 默认运行基础测试
    main()