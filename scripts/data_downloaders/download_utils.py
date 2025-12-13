#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
统一的下载工具包 - 集成所有功能
包含基础进度显示、企业级功能、Tushare特定功能

遵循KISS原则：一个文件解决所有下载工具需求

作者: Claude Code Assistant
创建时间: 2024-12-11
更新时间: 2025-12-12
"""

import time
import logging
import threading
from typing import List, Dict, Optional, Any, Union
from enum import Enum
from dataclasses import dataclass, field
from contextlib import contextmanager
import pandas as pd

# 可选依赖处理
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

try:
    from tabulate import tabulate
    TABULATE_AVAILABLE = True
except ImportError:
    TABULATE_AVAILABLE = False

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

# Tushare特定导入
try:
    import tushare as ts
    TUSHARE_AVAILABLE = True
except ImportError:
    TUSHARE_AVAILABLE = False


class ProgressLevel(Enum):
    """进度显示级别"""
    SIMPLE = "simple"      # 简单模式：基本进度信息
    DETAILED = "detailed"  # 详细模式：完整统计和性能信息


class PreviewLevel(Enum):
    """数据预览级别"""
    BASIC = "basic"        # 基础预览：简单信息
    EXTENDED = "extended"  # 扩展预览：详细统计


@dataclass
class ProgressConfig:
    """统一的进度显示配置 - 支持所有功能"""
    level: ProgressLevel = ProgressLevel.DETAILED
    show_speed: bool = True
    show_time_estimation: bool = True
    show_data_preview: bool = True
    preview_level: PreviewLevel = PreviewLevel.EXTENDED
    max_preview_stocks: int = 10
    preview_rows: int = 10
    update_interval: float = 1.0
    enable_colors: bool = True
    show_statistics: bool = True

    # 企业级功能配置
    enable_table_format: bool = True      # 启用表格格式显示
    track_api_points: bool = True        # API积分消耗跟踪
    show_memory_usage: bool = True        # 显示内存使用情况
    track_data_quality: bool = True       # 数据质量跟踪
    table_format: str = "grid"            # 表格格式
    decimal_places: int = 4               # 数值显示小数位数

    # 进度条样式
    bar_format: str = '{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]'
    position: int = 0
    leave: bool = True

    # 性能监控
    track_memory: bool = False
    track_api_calls: bool = False
    enable_performance_warnings: bool = True

    # Tushare特定配置
    points_warning_threshold: int = 100  # 积分消耗警告阈值
    show_api_efficiency: bool = True     # 显示API效率


@dataclass
class DownloadStats:
    """统一的下载统计信息 - 支持所有功能"""
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    total_stocks: int = 0
    successful_downloads: int = 0
    failed_downloads: int = 0
    skipped_downloads: int = 0
    total_data_points: int = 0
    api_calls: int = 0
    current_progress: int = 0
    errors: List[str] = field(default_factory=list)

    # 性能指标
    avg_download_speed: float = 0.0
    peak_memory_usage: float = 0.0
    avg_batch_time: float = 0.0

    # 企业级统计指标
    total_api_points: int = 0            # API积分消耗总数
    api_points_per_stock: float = 0.0  # 平均每只股票积分消耗
    points_per_record: float = 0.0       # 平均每条记录积分消耗
    api_efficiency: float = 0.0          # API效率（数据点/积分）
    current_memory_usage: float = 0.0   # 当前内存使用（MB）

    # 数据质量统计
    data_quality_score: float = 0.0     # 数据质量评分（0-100）
    total_quality_checks: int = 0       # 质量检查次数
    quality_issues_found: int = 0       # 发现的质量问题数

    # Tushare特定统计
    pro_api_calls: int = 0               # Pro API调用次数
    free_api_calls: int = 0              # 免费API调用次数
    rate_limit_hits: int = 0             # 触发频率限制次数

    # 线程锁
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def update_success(self, data_points: int = 0):
        """更新成功下载统计"""
        with self._lock:
            self.successful_downloads += 1
            self.total_data_points += data_points
            self.current_progress += 1
            self._update_speed()

    def update_failure(self, error_msg: str):
        """更新失败下载统计"""
        with self._lock:
            self.failed_downloads += 1
            self.current_progress += 1
            self.errors.append(error_msg)
            self._update_speed()

    def update_skipped(self):
        """更新跳过下载统计"""
        with self._lock:
            self.skipped_downloads += 1
            self.current_progress += 1
            self._update_speed()

    def update_with_api_info(self, data_points: int, api_points: int, is_pro_api: bool = False):
        """使用API信息更新统计 - Tushare特定功能"""
        self.update_success(data_points)

        if is_pro_api:
            self.pro_api_calls += 1
        else:
            self.free_api_calls += 1

        self.total_api_points += api_points

        if self.total_api_points > 0:
            self.api_points_per_stock = self.total_api_points / max(1, self.successful_downloads)
            self.points_per_record = self.total_api_points / max(1, self.total_data_points)
            self.api_efficiency = self.total_data_points / max(1, self.total_api_points)

    def update_memory_usage(self):
        """更新内存使用统计"""
        if PSUTIL_AVAILABLE:
            try:
                process = psutil.Process()
                self.current_memory_usage = process.memory_info().rss / 1024 / 1024  # MB
                self.peak_memory_usage = max(self.peak_memory_usage, self.current_memory_usage)
            except:
                pass

    def update_data_quality(self, quality_score: float, issues_found: int = 0):
        """更新数据质量统计"""
        with self._lock:
            self.total_quality_checks += 1
            self.quality_issues_found += issues_found
            # 计算平均质量评分
            total_score = self.data_quality_score * (self.total_quality_checks - 1) + quality_score
            self.data_quality_score = total_score / self.total_quality_checks

    def update_stats(self, successful: int = 0, failed: int = 0, skipped: int = 0,
                     data_points: int = 0, file_size: int = 0):
        """便捷的统计更新方法"""
        with self._lock:
            if successful > 0:
                self.successful_downloads += successful
                self.total_data_points += data_points
                # 更新API效率指标
                if self.total_api_points > 0:
                    self.api_efficiency = self.total_data_points / self.total_api_points
            if failed > 0:
                self.failed_downloads += failed
            if skipped > 0:
                self.skipped_downloads += skipped

    def _update_speed(self):
        """更新下载速度"""
        if self.current_progress > 0:
            elapsed = time.time() - self.start_time
            self.avg_download_speed = self.current_progress / elapsed if elapsed > 0 else 0

    def finish(self):
        """完成下载统计"""
        self.end_time = time.time()
        self._update_speed()

    @property
    def success_rate(self) -> float:
        """成功率"""
        total = self.successful_downloads + self.failed_downloads
        return (self.successful_downloads / total * 100) if total > 0 else 0

    @property
    def duration(self) -> float:
        """总耗时"""
        end = self.end_time if self.end_time else time.time()
        return end - self.start_time

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'start_time': self.start_time,
            'end_time': self.end_time,
            'total_stocks': self.total_stocks,
            'successful_downloads': self.successful_downloads,
            'failed_downloads': self.failed_downloads,
            'skipped_downloads': self.skipped_downloads,
            'total_data_points': self.total_data_points,
            'api_calls': self.api_calls,
            'current_progress': self.current_progress,
            'avg_download_speed': self.avg_download_speed,
            'peak_memory_usage': self.peak_memory_usage,
            'total_api_points': self.total_api_points,
            'api_efficiency': self.api_efficiency,
            'data_quality_score': self.data_quality_score,
            'success_rate': self.success_rate,
            'duration': self.duration
        }


class ProgressManager:
    """统一的进度管理器 - 支持所有功能"""

    def __init__(self, config: Optional[ProgressConfig] = None,
                 api_token: Optional[str] = None,
                 logger: Optional[logging.Logger] = None):
        self.config = config or ProgressConfig()
        self.logger = logger or logging.getLogger(__name__)
        self.stats = DownloadStats()
        self._preview_count = 0

        # Tushare特定设置
        self.api_token = api_token
        self._api_points_history = []

        # 验证Tushare连接
        if TUSHARE_AVAILABLE and api_token:
            self._validate_tushare_connection()

    def _validate_tushare_connection(self):
        """验证Tushare API连接"""
        try:
            if self.api_token:
                ts.set_token(self.api_token)
                pro = ts.pro_api()
                # 测试API连接
                trade_cal = pro.trade_cal(exchange='SSE', start_date='20240101', end_date='20240105')
                if not trade_cal.empty:
                    self.logger.info("✅ Tushare API连接验证成功")
                else:
                    self.logger.warning("⚠️  Tushare API连接异常")
        except Exception as e:
            self.logger.warning(f"❌ Tushare API连接验证失败: {e}")

    def show_data_preview(self, stock_code: str, period: str, data: pd.DataFrame,
                         source_name: str = "数据源", api_points: int = 0):
        """显示数据预览 - 统一实现"""
        if not self.config.show_data_preview or data is None or data.empty:
            return

        # 检查预览限制
        if self._preview_count >= self.config.max_preview_stocks:
            return

        self._preview_count += 1

        # 更新内存使用
        if self.config.show_memory_usage:
            self.stats.update_memory_usage()

        # 显示基本信息
        message = f"\n📊 {stock_code} {period} 数据预览 ({source_name} 第{self._preview_count}只):"
        self.logger.info(message)
        self.logger.info("=" * 80)

        # 基本信息
        self.logger.info(f"📈 数据范围: {data.index.min()} 到 {data.index.max()}")
        self.logger.info(f"📊 数据形状: {data.shape} (行数 x 列数)")
        self.logger.info(f"📋 数据列: {list(data.columns)}")

        # 内存使用信息
        if self.config.show_memory_usage:
            try:
                memory_usage = data.memory_usage(deep=True).sum() / 1024 / 1024  # MB
                self.logger.info(f"💾 内存使用: {memory_usage:.2f} MB")
            except:
                pass

        # API积分信息（Tushare特定）
        if self.config.track_api_points and api_points > 0:
            self.logger.info(f"🎯 本次API调用消耗: {api_points} 积分")
            self.logger.info(f"💰 累计积分消耗: {self.stats.total_api_points} 积分")

            # 显示效率信息
            if self.config.show_api_efficiency and len(data) > 0:
                efficiency = len(data) / api_points if api_points > 0 else 0
                self.logger.info(f"⚡ API效率: {efficiency:.1f} 数据点/积分")

        # 积分消耗警告
        if (self.config.points_warning_threshold > 0 and
            self.stats.total_api_points > self.config.points_warning_threshold):
            self.logger.warning(f"⚠️  积分消耗已超过警告阈值: {self.stats.total_api_points} > {self.config.points_warning_threshold}")

        # 显示数据样本（支持表格格式）
        self._show_data_sample(data, stock_code, period)

        # 数据质量检查
        if self.config.track_data_quality:
            quality_score, issues = self._perform_quality_check(stock_code, period, data)
            self.stats.update_data_quality(quality_score, issues)

        # Tushare特定的数据格式检查
        if TUSHARE_AVAILABLE:
            self._check_tushare_data_format(stock_code, period, data)

        self.logger.info("=" * 80)
        self.logger.info("")

    def _show_data_sample(self, data: pd.DataFrame, stock_code: str, period: str):
        """显示数据样本（支持表格格式）"""
        preview_rows = min(self.config.preview_rows, len(data))
        self.logger.info(f"\n🔍 前{preview_rows}行数据样本:")

        # 使用表格格式（如果可用）
        if self.config.enable_table_format and TABULATE_AVAILABLE:
            try:
                preview_df = data.head(preview_rows).copy()
                # 格式化数值列
                if NUMPY_AVAILABLE:
                    for col in preview_df.select_dtypes(include=[np.number]).columns:
                        preview_df[col] = preview_df[col].apply(
                            lambda x: f"{x:.{self.config.decimal_places}f}" if pd.notna(x) else "NaN"
                        )

                # 转换为列表格式
                table_data = preview_df.values.tolist()
                headers = preview_df.columns.tolist()

                table_str = tabulate(
                    table_data,
                    headers=headers,
                    tablefmt=self.config.table_format,
                    showindex=True
                )
                self.logger.info(table_str)
            except Exception as e:
                # 降级到普通显示
                self.logger.info(f"表格格式显示失败，使用普通格式: {e}")
                self.logger.info(data.head(preview_rows).to_string())
        else:
            # 普通文本格式
            self.logger.info(data.head(preview_rows).to_string())

        # 显示尾部数据
        if len(data) > preview_rows * 2:
            tail_rows = min(5, len(data) - preview_rows)
            self.logger.info(f"\n🔍 最后{tail_rows}行数据样本:")
            self.logger.info(data.tail(tail_rows).to_string())

        # 数据类型
        if self.config.level == ProgressLevel.DETAILED:
            self.logger.info(f"\n📋 数据类型:")
            self.logger.info(data.dtypes.to_string())

        # 统计信息
        if self.config.show_statistics and len(data) > 0:
            self._show_data_statistics(data)

    def _show_data_statistics(self, data: pd.DataFrame):
        """显示数据统计信息"""
        if NUMPY_AVAILABLE:
            numeric_cols = data.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                self.logger.info(f"\n📈 数值列统计信息:")
                stats = data[numeric_cols].describe().to_string()
                self.logger.info(stats)

    def _perform_quality_check(self, stock_code: str, period: str, data: pd.DataFrame) -> tuple:
        """执行数据质量检查"""
        try:
            quality_issues = []
            quality_score = 100.0  # 满分100

            # 检查缺失值
            missing_values = data.isnull().sum()
            total_missing = missing_values.sum()
            if total_missing > 0:
                missing_ratio = total_missing / (len(data) * len(data.columns))
                quality_issues.append(f"缺失值: {total_missing}个 ({missing_ratio:.1%})")
                quality_score -= missing_ratio * 20

            # OHLC逻辑检查
            if period != 'tick' and all(col in data.columns for col in ['open', 'high', 'low', 'close']):
                invalid_ohlc = ((data['high'] < data['low']) |
                               (data['high'] < data['open']) |
                               (data['high'] < data['close']) |
                               (data['low'] > data['open']) |
                               (data['low'] > data['close'])).sum()

                if invalid_ohlc > 0:
                    ohlc_error_rate = invalid_ohlc / len(data)
                    quality_issues.append(f"OHLC逻辑错误: {invalid_ohlc}条 ({ohlc_error_rate:.1%})")
                    quality_score -= ohlc_error_rate * 30

            # 价格异常检查
            if 'close' in data.columns:
                close_prices = data['close'].dropna()
                if len(close_prices) > 0:
                    zero_prices = (close_prices <= 0).sum()
                    negative_prices = (close_prices < 0).sum()

                    if zero_prices > 0:
                        zero_ratio = zero_prices / len(close_prices)
                        quality_issues.append(f"零价格记录: {zero_prices}条 ({zero_ratio:.1%})")
                        quality_score -= zero_ratio * 25

                    if negative_prices > 0:
                        neg_ratio = negative_prices / len(close_prices)
                        quality_issues.append(f"负价格记录: {negative_prices}条 ({neg_ratio:.1%})")
                        quality_score -= neg_ratio * 25

            # 输出检查结果
            if quality_issues:
                self.logger.warning(f"⚠️  {stock_code} {period} 数据质量问题:")
                for issue in quality_issues:
                    self.logger.warning(f"   - {issue}")
                self.logger.warning(f"📊 数据质量评分: {quality_score:.1f}/100")
            else:
                self.logger.info(f"✅ {stock_code} {period} 数据质量检查通过")
                self.logger.info(f"📊 数据质量评分: {quality_score:.1f}/100")

            return max(0, quality_score), len(quality_issues)

        except Exception as e:
            self.logger.warning(f"数据质量检查失败: {e}")
            return 50.0, 1

    def _check_tushare_data_format(self, stock_code: str, period: str, data: pd.DataFrame):
        """检查Tushare数据格式 - Tushare特定功能"""
        try:
            # Tushare标准列检查
            expected_columns = ['ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close', 'change', 'pct_chg', 'vol', 'amount']

            missing_columns = [col for col in expected_columns if col not in data.columns]
            if missing_columns:
                self.logger.warning(f"⚠️  {stock_code} 缺少Tushare标准列: {missing_columns}")
            else:
                self.logger.info(f"✅ {stock_code} 数据格式符合Tushare标准")

            # 检查ts_code格式
            if 'ts_code' in data.columns:
                invalid_ts_codes = data[data['ts_code'].str.match(r'^\d{6}\.(SH|SZ)$') == False]
                if not invalid_ts_codes.empty:
                    self.logger.warning(f"⚠️  {stock_code} 发现异常ts_code格式")

            # 检查trade_date格式
            if 'trade_date' in data.columns:
                # Tushare日期格式为YYYYMMDD
                try:
                    pd.to_datetime(data['trade_date'], format='%Y%m%d', errors='raise')
                    self.logger.info(f"✅ {stock_code} 日期格式正确")
                except:
                    self.logger.warning(f"⚠️  {stock_code} trade_date格式异常，应为YYYYMMDD")

        except Exception as e:
            self.logger.warning(f"❌ {stock_code} Tushare格式检查失败: {e}")

    def log_api_call(self, api_name: str, points: int, data_points: int, is_pro: bool = False):
        """记录API调用详情 - Tushare特定功能"""
        self._api_points_history.append({
            'time': time.time(),
            'api_name': api_name,
            'points': points,
            'data_points': data_points,
            'is_pro': is_pro
        })

        # 更新统计
        self.stats.update_with_api_info(data_points, points, is_pro)

        # 记录日志
        level_str = "Pro" if is_pro else "Free"
        self.logger.info(f"📡 {api_name} API调用 ({level_str}): {points}积分, {data_points}数据点")

    def get_summary_report(self) -> Dict[str, Any]:
        """获取统一摘要报告"""
        base_report = {
            "下载统计": {
                "总股票数": self.stats.total_stocks,
                "成功下载数": self.stats.successful_downloads,
                "下载数失败": self.stats.failed_downloads,
                "跳过下载数": self.stats.skipped_downloads,
                "成功率": f"{self.stats.success_rate:.1f}%",
                "总数据点": self.stats.total_data_points,
                "总耗时": f"{self.stats.duration:.1f}秒",
                "平均速度": f"{self.stats.avg_download_speed:.1f}只/秒"
            },
            "错误信息": self.stats.errors[:5] if self.stats.errors else []
        }

        # 添加企业级特定信息
        if self.config.track_api_points or self.stats.total_api_points > 0:
            base_report["API积分统计"] = {
                "总积分消耗": self.stats.total_api_points,
                "平均每只股票积分": f"{self.stats.api_points_per_stock:.1f}",
                "平均每条记录积分": f"{self.stats.points_per_record:.4f}",
                "API效率": f"{self.stats.api_efficiency:.1f} 数据点/积分",
                "Pro API调用次数": self.stats.pro_api_calls,
                "免费API调用次数": self.stats.free_api_calls,
                "触发频率限制次数": self.stats.rate_limit_hits
            }

        if self.config.show_memory_usage and self.stats.peak_memory_usage > 0:
            base_report["内存使用统计"] = {
                "峰值内存使用": f"{self.stats.peak_memory_usage:.2f} MB",
                "当前内存使用": f"{self.stats.current_memory_usage:.2f} MB"
            }

        if self.config.track_data_quality and self.stats.total_quality_checks > 0:
            base_report["数据质量统计"] = {
                "数据质量评分": f"{self.stats.data_quality_score:.1f}/100",
                "质量检查次数": self.stats.total_quality_checks,
                "发现问题数": self.stats.quality_issues_found
            }

        # 添加优化建议
        suggestions = []
        if self.stats.total_api_points > 0:
            if self.stats.api_efficiency < 10:
                suggestions.append("API效率较低，建议优化查询参数")
            if self.stats.api_points_per_stock > 50:
                suggestions.append("单只股票积分消耗较高，建议分批下载")
            if self.stats.pro_api_calls > self.stats.free_api_calls:
                suggestions.append("Pro API调用较多，注意积分余额")

        if self.stats.data_quality_score < 80:
            suggestions.append("数据质量评分较低，建议检查数据源或增加数据清洗")

        if suggestions:
            base_report["优化建议"] = suggestions

        return base_report

    def log_progress_update(self, current: int, total: int, successful: int = 0,
                            failed: int = 0, speed: float = 0.0, additional_info: Optional[Dict[str, Any]] = None):
        """记录进度更新"""
        if self.config.level == ProgressLevel.SIMPLE:
            progress_pct = (current / total * 100) if total > 0 else 0
            self.logger.info(f"进度: {progress_pct:.1f}% ({current}/{total})")
        else:
            # 详细模式显示更多信息
            info_parts = [f"进度: {current}/{total}"]

            if successful > 0 or failed > 0:
                info_parts.append(f"成功: {successful}")
                if failed > 0:
                    info_parts.append(f"失败: {failed}")

            if speed > 0:
                info_parts.append(f"速度: {speed:.1f}只/秒")

            # 内存使用信息
            if self.config.show_memory_usage and self.stats.current_memory_usage > 0:
                info_parts.append(f"内存: {self.stats.current_memory_usage:.1f}MB")

            # API积分信息
            if self.config.track_api_points and self.stats.total_api_points > 0:
                info_parts.append(f"积分: {self.stats.total_api_points}")

            # 数据质量信息
            if self.config.track_data_quality and self.stats.total_quality_checks > 0:
                info_parts.append(f"质量: {self.stats.data_quality_score:.1f}/100")

            self.logger.info(" | ".join(info_parts))

    @contextmanager
    def create_overall_progress(self, total_items: int, description: str = "总体进度"):
        """创建总体进度条"""
        if not TQDM_AVAILABLE:
            self.logger.info(f"开始{description}，总计{total_items}项")
            yield None
            return

        progress_bar = tqdm(
            total=total_items,
            desc=f"🚀 {description}",
            bar_format=self.config.bar_format,
            position=self.config.position,
            leave=self.config.leave
        )

        try:
            yield progress_bar
        finally:
            progress_bar.close()

    def update_stats(self, successful: int = 0, failed: int = 0, skipped: int = 0,
                     data_points: int = 0, file_size: int = 0):
        """便捷的统计更新方法 - 委托给stats对象"""
        self.stats.update_stats(successful, failed, skipped, data_points, file_size)

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return self.stats.to_dict()

    def reset(self):
        """重置管理器状态"""
        self.stats = DownloadStats()
        self._preview_count = 0

    def get_enterprise_summary_report(self) -> Dict[str, Any]:
        """获取企业级摘要报告（别名，与get_summary_report相同）"""
        return self.get_summary_report()


# 便捷函数
def create_progress_manager(level: str = "detailed",
                          api_token: Optional[str] = None,
                          logger: Optional[logging.Logger] = None) -> ProgressManager:
    """创建进度管理器的便捷函数"""
    if level.lower() == "simple":
        config = ProgressConfig(
            level=ProgressLevel.SIMPLE,
            enable_table_format=False,
            track_data_quality=False,
            show_memory_usage=False,
            track_api_points=False
        )
    else:
        config = ProgressConfig(
            level=ProgressLevel.DETAILED,
            enable_table_format=True,
            track_data_quality=True,
            show_memory_usage=True,
            track_api_points=True
        )

    return ProgressManager(config, api_token, logger)


def create_simple_progress_manager(logger: Optional[logging.Logger] = None) -> ProgressManager:
    """创建简单进度管理器"""
    return create_progress_manager("simple", None, logger)


def create_detailed_progress_manager(api_token: Optional[str] = None,
                                   logger: Optional[logging.Logger] = None) -> ProgressManager:
    """创建详细进度管理器"""
    return create_progress_manager("detailed", api_token, logger)


def create_tushare_progress_manager(level: str = "detailed",
                                   api_token: Optional[str] = None,
                                   logger: Optional[logging.Logger] = None) -> ProgressManager:
    """创建Tushare进度管理器的便捷函数（别名）"""
    return create_progress_manager(level, api_token, logger)


def create_enterprise_progress_manager(level: str = "detailed",
                                     logger: Optional[logging.Logger] = None) -> ProgressManager:
    """创建企业级进度管理器的便捷函数（别名）"""
    return create_progress_manager(level, None, logger)


# 预配置实例（向后兼容）
simple_progress_manager = create_simple_progress_manager()
detailed_progress_manager = create_detailed_progress_manager()
simple_enterprise_manager = create_simple_progress_manager()
detailed_enterprise_manager = create_detailed_progress_manager()

# 兼容性别名
EnterpriseProgressManager = ProgressManager
EnterpriseProgressConfig = ProgressConfig
EnterpriseDownloadStats = DownloadStats
TushareProgressManager = ProgressManager
TushareProgressConfig = ProgressConfig
TushareDownloadStats = DownloadStats

# 导出的主要接口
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

    # 兼容性别名
    'EnterpriseProgressManager',
    'EnterpriseProgressConfig',
    'EnterpriseDownloadStats',
    'TushareProgressManager',
    'TushareProgressConfig',
    'TushareDownloadStats',

    # 可用性标志
    'TQDM_AVAILABLE',
    'NUMPY_AVAILABLE',
    'TABULATE_AVAILABLE',
    'PSUTIL_AVAILABLE',
    'TUSHARE_AVAILABLE'
]


if __name__ == "__main__":
    # 简单测试
    print("🧪 测试统一下载工具包...")

    # 测试基本功能
    manager = create_simple_progress_manager()
    print(f"✅ 简单进度管理器创建成功")

    manager_detailed = create_detailed_progress_manager()
    print(f"✅ 详细进度管理器创建成功")

    # 测试Tushare功能
    if TUSHARE_AVAILABLE:
        manager_tushare = create_tushare_progress_manager('detailed', 'test_token')
        print(f"✅ Tushare进度管理器创建成功")

    # 测试企业级功能
    manager_enterprise = create_enterprise_progress_manager('detailed')
    print(f"✅ 企业级进度管理器创建成功")

    print(f"✅ TQDM可用: {TQDM_AVAILABLE}")
    print(f"✅ Tabulate可用: {TABULATE_AVAILABLE}")
    print(f"✅ Numpy可用: {NUMPY_AVAILABLE}")
    print(f"✅ Psutil可用: {PSUTIL_AVAILABLE}")
    print(f"✅ Tushare可用: {TUSHARE_AVAILABLE}")

    print("🎉 统一下载工具包测试完成!")