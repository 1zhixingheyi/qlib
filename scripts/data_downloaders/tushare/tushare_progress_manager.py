#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare进度管理器 - 集成企业级下载工具包
结合 download_utils.py 的企业级功能和 Tushare 特定功能

Author: Claude Code Assistant
Date: 2025-01-11
"""

import sys
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from datetime import datetime

# 添加上级目录路径以导入通用工具包
sys.path.append(str(Path(__file__).parent.parent))

# 导入企业级下载工具包
try:
    from download_utils import (
        ProgressManager as BaseProgressManager,
        ProgressConfig as BaseProgressConfig,
        ProgressLevel,
        PreviewLevel,
        DownloadStats,
        create_progress_manager,
        simple_progress_manager,
        detailed_progress_manager
    )
    ENTERPRISE_UTILS_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  无法导入企业级下载工具包: {e}")
    ENTERPRISE_UTILS_AVAILABLE = False

# 导入Tushare特定功能
try:
    from tabulate import tabulate
    TABULATE_AVAILABLE = True
except ImportError:
    TABULATE_AVAILABLE = False

import pandas as pd
from loguru import logger


@dataclass
class TushareProgressConfig:
    """Tushare进度显示配置"""
    # 基础配置
    use_enterprise_utils: bool = True
    progress_level: str = "detailed"  # simple, detailed
    show_data_preview: bool = True
    preview_rows: int = 5
    preview_stocks: int = 10

    # Tushare特定配置
    track_points_usage: bool = True
    show_api_stats: bool = True
    show_time_estimation: bool = True
    track_download_speed: bool = True

    # 企业级功能配置
    enable_data_quality_check: bool = True
    enable_performance_monitoring: bool = True
    batch_reporting: bool = True


class TushareProgressManager:
    """Tushare进度管理器 - 集成企业级和专用功能"""

    def __init__(self, config: Optional[TushareProgressConfig] = None):
        self.config = config or TushareProgressConfig()
        self.logger = logger

        # 统计信息
        self.start_time = time.time()
        self.total_tasks = 0
        self.completed_tasks = 0
        self.failed_tasks = 0
        self.total_records = 0
        self.points_used = 0
        self.errors: List[str] = []

        # 预览控制
        self.preview_count = 0

        # 企业级进度管理器
        if self.config.use_enterprise_utils and ENTERPRISE_UTILS_AVAILABLE:
            # 创建企业级配置
            base_config = self._create_enterprise_config()
            self.enterprise_manager = create_progress_manager(
                config=base_config,
                level=self.config.progress_level,
                logger=self.logger
            )
        else:
            self.enterprise_manager = None

    def _create_enterprise_config(self):
        """创建企业级配置"""
        if not ENTERPRISE_UTILS_AVAILABLE:
            return None

        from download_utils import ProgressConfig, PreviewLevel

        # 映射预览级别
        preview_map = {
            3: PreviewLevel.BASIC,
            10: PreviewLevel.EXTENDED,
            50: PreviewLevel.COMPREHENSIVE
        }
        preview_level = preview_map.get(self.config.preview_stocks, PreviewLevel.EXTENDED)

        # 映射进度级别
        progress_map = {
            "simple": ProgressLevel.SIMPLE,
            "detailed": ProgressLevel.DETAILED
        }
        progress_level = progress_map.get(self.config.progress_level, ProgressLevel.DETAILED)

        return ProgressConfig(
            level=progress_level,
            show_data_preview=self.config.show_data_preview,
            preview_level=preview_level,
            max_preview_stocks=self.config.preview_stocks,
            preview_rows=self.config.preview_rows,
            show_statistics=True,
            track_api_calls=self.config.track_points_usage,
            enable_performance_warnings=self.config.enable_performance_monitoring
        )

    def start(self, total_items: int, description: str = "Tushare数据下载"):
        """开始进度显示"""
        self.total_tasks = total_items
        self.start_time = time.time()

        if self.enterprise_manager:
            # 使用企业级总体进度条
            self.progress_context = self.enterprise_manager.create_overall_progress(
                total_items, description
            )
            self.progress_context.__enter__()
        else:
            logger.info(f"🚀 开始{description}，总计{total_items}项任务")

    def update_task(self, task_name: str, success: bool = True,
                   records_count: int = 0, points_used: int = 0,
                   error_msg: str = None, data_preview: pd.DataFrame = None):
        """更新任务进度"""
        self.completed_tasks += 1

        if success:
            self.total_records += records_count
            self.points_used += points_used
        else:
            self.failed_tasks += 1
            if error_msg:
                self.errors.append(f"{task_name}: {error_msg}")

        # 显示数据预览
        if self.config.show_data_preview and data_preview is not None and not data_preview.empty:
            self._show_data_preview(task_name, data_preview)

        # 更新进度条
        if self.enterprise_manager:
            if hasattr(self, 'progress_context') and self.progress_context:
                self.progress_context.update(1)

        # 记录进度信息
        if not self.enterprise_manager or self.config.progress_level == "detailed":
            self._log_progress_update(task_name, success)

    def _show_data_preview(self, task_name: str, df: pd.DataFrame):
        """显示Tushare数据预览"""
        # 使用企业级预览功能（如果可用）
        if self.enterprise_manager and hasattr(self.enterprise_manager, 'show_data_preview'):
            # 提取股票代码和周期信息
            stock_code = self._extract_stock_code(task_name)
            period = self._extract_period(task_name)

            # 转换索引为日期时间（如果是字符串格式）
            df_preview = df.copy()
            if 'trade_date' in df_preview.columns:
                try:
                    df_preview['trade_date'] = pd.to_datetime(df_preview['trade_date'], format='%Y%m%d')
                    df_preview.set_index('trade_date', inplace=True)
                except:
                    pass

            self.enterprise_manager.show_data_preview(stock_code, period, df_preview, "Tushare")
        else:
            # 使用自定义预览功能
            if self.preview_count < self.config.preview_stocks:
                self.preview_count += 1
                self._log_custom_preview(task_name, df)

    def _extract_stock_code(self, task_name: str) -> str:
        """从任务名提取股票代码"""
        # 尝试从任务名中解析股票代码
        parts = task_name.split('_')
        for part in parts:
            if '.' in part and len(part) > 6:  # 类似 000001.SZ 的格式
                return part
        return task_name

    def _extract_period(self, task_name: str) -> str:
        """从任务名提取数据周期"""
        if 'daily' in task_name.lower():
            return '日线'
        elif 'weekly' in task_name.lower():
            return '周线'
        elif 'monthly' in task_name.lower():
            return '月线'
        elif 'minute' in task_name.lower() or '1min' in task_name.lower():
            return '1分钟'
        elif '5min' in task_name.lower():
            return '5分钟'
        elif 'bar' in task_name.lower():
            return '分钟线'
        else:
            return '未知周期'

    def _log_custom_preview(self, task_name: str, df: pd.DataFrame):
        """记录自定义数据预览"""
        print(f"\n📊 {task_name} - 数据预览 (第{self.preview_count}个):")
        print("=" * 80)

        # 基本信息
        print(f"📈 数据维度: {df.shape[0]} 行 × {df.shape[1]} 列")

        # 使用tabulate美化表格显示
        if TABULATE_AVAILABLE:
            preview_df = df.head(self.config.preview_rows).copy()

            # 格式化数值列
            for col in preview_df.select_dtypes(include=['number']).columns:
                preview_df[col] = preview_df[col].apply(
                    lambda x: f"{x:.4f}" if pd.notna(x) and isinstance(x, (int, float)) else x
                )

            print(f"\n🔍 前{self.config.preview_rows}行数据:")
            print(tabulate(preview_df, headers='keys', tablefmt='grid', showindex=False))
        else:
            # 简单文本格式
            print(f"\n🔍 前{self.config.preview_rows}行数据:")
            print(df.head(self.config.preview_rows).to_string(index=False))

        # 数据质量简要统计
        print(f"\n📈 数据质量:")
        print(f"   • 缺失值: {df.isnull().sum().sum()}")
        print(f"   • 重复行: {df.duplicated().sum()}")

        if df.select_dtypes(include=['number']).shape[1] > 0:
            numeric_cols = df.select_dtypes(include=['number']).columns
            for col in numeric_cols[:3]:  # 显示前3个数值列的基本统计
                if col in df.columns:
                    print(f"   • {col}: min={df[col].min():.4f}, max={df[col].max():.4f}, mean={df[col].mean():.4f}")

        print("=" * 80)

    def _log_progress_update(self, task_name: str, success: bool):
        """记录进度更新"""
        progress_pct = (self.completed_tasks / self.total_tasks * 100) if self.total_tasks > 0 else 0
        elapsed = time.time() - self.start_time

        status = "✅" if success else "❌"

        info_parts = [
            f"{status} {task_name}",
            f"进度: {progress_pct:.1f}% ({self.completed_tasks}/{self.total_tasks})",
        ]

        if self.config.track_points_usage:
            info_parts.append(f"积分: {self.points_used}")

        if self.total_records > 0:
            info_parts.append(f"记录: {self.total_records:,}")

        if elapsed > 0:
            speed = self.completed_tasks / elapsed
            info_parts.append(f"速度: {speed:.1f}任务/秒")

        if self.config.show_time_estimation and self.completed_tasks > 0:
            remaining_tasks = self.total_tasks - self.completed_tasks
            if speed > 0:
                eta = remaining_tasks / speed
                info_parts.append(f"剩余: {eta:.0f}秒")

        if self.failed_tasks > 0:
            info_parts.append(f"失败: {self.failed_tasks}")

        print(" | ".join(info_parts))

    def finish(self):
        """完成进度显示"""
        if self.enterprise_manager and hasattr(self, 'progress_context'):
            self.progress_context.__exit__(None, None, None)

        self._log_final_summary()

    def _log_final_summary(self):
        """记录最终摘要"""
        total_time = time.time() - self.start_time
        success_rate = (self.completed_tasks - self.failed_tasks) / self.total_tasks * 100 if self.total_tasks > 0 else 0

        print(f"\n🎉 Tushare数据下载完成!")
        print("=" * 80)
        print(f"📊 最终统计:")
        print(f"   总任务数: {self.total_tasks}")
        print(f"   成功任务: {self.completed_tasks - self.failed_tasks}")
        print(f"   失败任务: {self.failed_tasks}")
        print(f"   成功率: {success_rate:.1f}%")
        print(f"   总记录数: {self.total_records:,}")
        print(f"   总积分消耗: {self.points_used}")
        print(f"   总用时: {total_time:.1f}秒")

        if self.completed_tasks > 0:
            avg_speed = self.completed_tasks / total_time
            print(f"   平均速度: {avg_speed:.2f}任务/秒")

        if self.errors:
            print(f"\n⚠️  错误信息 (前5条):")
            for error in self.errors[:5]:
                print(f"   • {error}")

        print("=" * 80)

    def get_summary_dict(self) -> Dict[str, Any]:
        """获取摘要字典"""
        total_time = time.time() - self.start_time
        success_rate = (self.completed_tasks - self.failed_tasks) / self.total_tasks * 100 if self.total_tasks > 0 else 0

        return {
            'total_tasks': self.total_tasks,
            'successful_tasks': self.completed_tasks - self.failed_tasks,
            'failed_tasks': self.failed_tasks,
            'success_rate': success_rate,
            'total_records': self.total_records,
            'points_used': self.points_used,
            'duration': total_time,
            'average_speed': self.completed_tasks / total_time if total_time > 0 else 0,
            'errors': self.errors
        }


def create_tushare_progress_manager(config: Optional[TushareProgressConfig] = None,
                                   level: str = "detailed") -> TushareProgressManager:
    """创建Tushare进度管理器的便捷函数"""
    if config is None:
        config = TushareProgressConfig(progress_level=level)

    return TushareProgressManager(config)


# 便捷函数
def simple_tushare_progress_manager() -> TushareProgressManager:
    """创建简单Tushare进度管理器"""
    return create_tushare_progress_manager(level="simple")


def detailed_tushare_progress_manager() -> TushareProgressManager:
    """创建详细Tushare进度管理器"""
    return create_tushare_progress_manager(level="detailed")


if __name__ == "__main__":
    # 测试集成功能
    print("🧪 测试Tushare进度管理器...")

    # 测试配置
    config = TushareProgressConfig(
        progress_level="detailed",
        show_data_preview=True,
        preview_rows=3,
        preview_stocks=5,
        track_points_usage=True
    )

    # 创建管理器
    manager = create_tushare_progress_manager(config)
    print("✅ Tushare进度管理器创建成功!")

    # 测试企业级工具包可用性
    print(f"📦 企业级工具包: {'✅ 可用' if ENTERPRISE_UTILS_AVAILABLE else '❌ 不可用'}")
    print(f"📊 Tabulate: {'✅ 可用' if TABULATE_AVAILABLE else '❌ 不可用'}")

    print("\n🎉 集成测试完成!")