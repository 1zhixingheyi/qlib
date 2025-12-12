# -*- coding: utf-8 -*-
"""
统一数据下载工具包
集成基础进度显示、企业级功能、Tushare特定功能

遵循KISS原则：一个文件解决所有下载工具需求

🚀 快速开始:
    from scripts.data_downloaders import create_progress_manager

    pm = create_progress_manager(level="detailed")
    pm.show_data_preview("000001.SZ", "1d", dataframe, "数据源")

📚 更多用法请查看 download_utils.py 文件头的集成指南
"""

# 统一导入核心功能
from .download_utils import (
    ProgressManager,
    ProgressConfig,
    DownloadStats,
    ProgressLevel,
    PreviewLevel,
    create_progress_manager,
    create_simple_progress_manager,
    create_detailed_progress_manager,
    create_tushare_progress_manager,
    create_enterprise_progress_manager,
    simple_progress_manager,
    detailed_progress_manager,
    simple_enterprise_manager,
    detailed_enterprise_manager,
    # 可用性标志
    TQDM_AVAILABLE,
    NUMPY_AVAILABLE,
    TABULATE_AVAILABLE,
    PSUTIL_AVAILABLE,
    TUSHARE_AVAILABLE
)

__version__ = "2.0.0"
__author__ = "Claude Code Assistant"

# 🎯 推荐的导入方式
__all__ = [
    # 核心类
    'ProgressManager',
    'ProgressConfig',
    'DownloadStats',
    'ProgressLevel',
    'PreviewLevel',

    # 创建函数
    'create_progress_manager',
    'create_simple_progress_manager',
    'create_detailed_progress_manager',
    'create_tushare_progress_manager',
    'create_enterprise_progress_manager',

    # 预配置实例
    'simple_progress_manager',
    'detailed_progress_manager',
    'simple_enterprise_manager',
    'detailed_enterprise_manager',

    # 可用性标志
    'TQDM_AVAILABLE',
    'NUMPY_AVAILABLE',
    'TABULATE_AVAILABLE',
    'PSUTIL_AVAILABLE',
    'TUSHARE_AVAILABLE'
]

# 📋 快速使用示例
"""
# ===== 最简单的使用方式 =====
from scripts.data_downloaders import create_progress_manager

# 创建进度管理器
pm = create_progress_manager(level="detailed")

# 数据预览（下载后立即调用）
pm.show_data_preview(stock_code, period, dataframe, "数据源")

# ===== 常用模式推荐 =====
# 1. 简单模式 - 最少输出
pm = create_progress_manager(level="simple")

# 2. 详细模式 - 完整信息（推荐用于调试）
pm = create_progress_manager(level="detailed")

# 3. Tushare模式 - 包含API积分跟踪
pm = create_tushare_progress_manager(level="detailed", api_token="your_token")

# 4. 使用预配置实例
from scripts.data_downloaders import detailed_progress_manager
detailed_progress_manager.show_data_preview("000001.SZ", "1d", df, "QMT")

# ===== 完整示例 =====
def example_download():
    from scripts.data_downloaders import create_progress_manager
    import logging

    logger = logging.getLogger(__name__)
    pm = create_progress_manager(level="detailed", logger=logger)

    # 模拟下载过程
    stocks = ["000001.SZ", "000002.SZ", "600000.SH"]

    for i, stock in enumerate(stocks):
        # 模拟下载数据
        df = download_stock_data(stock)

        # 数据预览（前10只会显示详细信息）
        pm.show_data_preview(stock, "1d", df, "Tushare")

        # 更新统计
        pm.stats.update_success(len(df))

    # 完成并获取报告
    pm.stats.finish()
    report = pm.get_summary_report()
    print(f"下载完成: {report}")
"""