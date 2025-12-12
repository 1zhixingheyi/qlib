#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT数据下载器

完整的QMT数据下载解决方案，支持多周期、多市场、增量更新和数据质量控制。
包含完整的配置管理、进度监控和错误处理机制。

作者: Claude Code Assistant
创建时间: 2024-12-09
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Union, Tuple
import argparse
import logging
import time
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib

# 导入统一下载工具包
try:
    from scripts.data_downloaders import (
        create_progress_manager,
        create_simple_progress_manager,
        create_detailed_progress_manager,
        ProgressLevel,
        TQDM_AVAILABLE,
        TABULATE_AVAILABLE,
        PSUTIL_AVAILABLE
    )
    UTILS_AVAILABLE = True
    print("✅ 已启用统一下载工具包")
except ImportError as e:
    print(f"警告: 无法导入统一下载工具包: {e}")
    print("将使用内置基础功能")
    UTILS_AVAILABLE = False

# 检查tqdm是否可用（用于兼容性）
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

try:
    from xtquant import xtdata
except ImportError:
    print("错误：无法导入xtquant模块，请确保QMT客户端已启动并正确配置Python环境")
    exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - [%(threadName)s] %(message)s',
    handlers=[
        logging.FileHandler('qmt_downloader.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class QMTDataDownloader:
    """QMT数据下载器 - 集成通用进度显示"""

    def __init__(self, config_file: str = "download_config.json", data_dir: str = "qmt_data",
                 progress_level: str = "detailed"):
        """
        初始化QMT数据下载器

        Args:
            config_file: 配置文件路径
            data_dir: 数据存储目录
            progress_level: 进度显示级别 (simple/detailed)
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 加载配置
        self.config = self._load_config(config_file)

        # 创建统一下载工具包进度管理器
        if UTILS_AVAILABLE:
            # 根据参数选择配置级别
            if progress_level.lower() == "simple":
                self.progress_manager = create_simple_progress_manager(logger=logger)
            elif progress_level.lower() == "detailed":
                self.progress_manager = create_detailed_progress_manager(logger=logger)
            else:
                self.progress_manager = create_progress_manager(level=progress_level, logger=logger)

            logger.info(f"✅ 已启用{progress_level}进度显示模式")
            logger.info(f"📊 功能状态: TQDM={TQDM_AVAILABLE}, Tabulate={TABULATE_AVAILABLE}, Psutil={PSUTIL_AVAILABLE}")
        else:
            self.progress_manager = None
            logger.info("⚠️  使用内置基础进度显示")

        # 初始化状态
        self.download_stats = {
            'total_stocks': 0,
            'successful_downloads': 0,
            'failed_downloads': 0,
            'total_data_points': 0,
            'start_time': None,
            'end_time': None,
            'current_progress': 0,
            'error_details': []
        }

        # 线程锁
        self.stats_lock = threading.Lock()

        # 创建目录结构
        self._create_directory_structure()

        logger.info(f"QMT数据下载器初始化完成，数据目录: {self.data_dir}")
        logger.info(f"📊 进度显示模式: {progress_level}")

    def _load_config(self, config_file: str) -> Dict:
        """加载配置文件"""
        default_config = {
            "download_periods": ["1d", "1m", "5m"],
            "stock_lists": ["沪深A股", "上证A股", "深证A股"],
            "start_date": "20200101",
            "end_date": datetime.now().strftime('%Y%m%d'),
            "batch_size": 50,
            "enable_incremental": True,
            "retry_times": 3,
            "download_delay": 0.3,
            "data_validation": True,
            "log_level": "INFO",
            "output_format": "qlib",
            "compression": False,
            "backup_existing": False,
            "max_workers": 4,
            "timeout": 60,
            "enable_cache": True,
            "cache_duration": 3600
        }

        if os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                default_config.update(user_config)
            except Exception as e:
                logger.warning(f"加载配置文件失败，使用默认配置: {e}")

        return default_config

    def _create_directory_structure(self):
        """创建目录结构"""
        directories = [
            self.data_dir / "raw_data",
            self.data_dir / "processed_data",
            self.data_dir / "metadata",
            self.data_dir / "logs",
            self.data_dir / "cache"
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

        # 按周期创建子目录
        for period in self.config.get('download_periods', []):
            period_dir = self.data_dir / "raw_data" / period
            period_dir.mkdir(parents=True, exist_ok=True)

    def connect_qmt(self) -> bool:
        """连接QMT"""
        try:
            logger.info("连接QMT...")
            result = xtdata.connect()
            if result:
                logger.info("✓ QMT连接成功")
                return True
            else:
                logger.error("✗ QMT连接失败")
                return False
        except Exception as e:
            logger.error(f"✗ QMT连接异常: {e}")
            return False

    def get_stock_list(self, market: str) -> List[str]:
        """
        获取股票列表

        Args:
            market: 市场名称

        Returns:
            股票代码列表
        """
        try:
            logger.info(f"获取{market}股票列表...")

            # 映射市场名称
            market_mapping = {
                "沪深A股": "沪深A股",
                "上证A股": "上证A股",
                "深证A股": "深证A股",
                "沪深300": "沪深300",
                "中证500": "中证500",
                "全部A股": "沪深A股"
            }

            sector_name = market_mapping.get(market, market)
            stocks = xtdata.get_stock_list_in_sector(sector_name)

            if not stocks:
                logger.warning(f"{market}股票列表为空")
                return []

            # 过滤和验证股票代码
            valid_stocks = []
            for stock in stocks:
                if isinstance(stock, str) and len(stock) >= 9:
                    if stock.endswith(('.SZ', '.SH')):
                        valid_stocks.append(stock)
                    else:
                        # 修复股票代码格式
                        if stock.startswith('0') or stock.startswith('3'):
                            valid_stocks.append(f"{stock}.SZ")
                        elif stock.startswith('6'):
                            valid_stocks.append(f"{stock}.SH")

            logger.info(f"✓ {market}股票列表获取成功，共{len(valid_stocks)}只")
            return valid_stocks

        except Exception as e:
            logger.error(f"获取{market}股票列表失败: {e}")
            return []

    def get_existing_data_info(self, stock: str, period: str) -> Dict:
        """
        获取已存在数据信息

        Args:
            stock: 股票代码
            period: 数据周期

        Returns:
            已存在数据信息
        """
        try:
            data_file = self.data_dir / "raw_data" / period / f"{stock.replace('.', '_')}.csv"

            if not data_file.exists():
                return {
                    'exists': False,
                    'last_date': None,
                    'data_points': 0
                }

            df = pd.read_csv(data_file, index_col=0, parse_dates=True)

            if df.empty:
                return {
                    'exists': True,
                    'last_date': None,
                    'data_points': 0
                }

            last_date = df.index[-1] if len(df) > 0 else None

            return {
                'exists': True,
                'last_date': last_date.strftime('%Y%m%d') if last_date else None,
                'data_points': len(df),
                'file_size': data_file.stat().st_size,
                'md5': self._calculate_file_md5(data_file)
            }

        except Exception as e:
            logger.warning(f"获取{stock} {period}已存在数据信息失败: {e}")
            return {
                'exists': False,
                'last_date': None,
                'data_points': 0
            }

    def _calculate_file_md5(self, file_path: Path) -> str:
        """计算文件MD5"""
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return ""

    def _log_data_preview(self, stock: str, period: str, df: pd.DataFrame):
        """记录数据预览 - 让用户早期验证数据质量"""
        if df is None or df.empty:
            return

        # 只显示前10只股票的预览，避免输出过多
        if hasattr(self, '_preview_count'):
            if self._preview_count >= 10:  # 增加到10只股票的预览
                return
        else:
            self._preview_count = 0

        self._preview_count += 1

        logger.info(f"\n📊 {stock} {period} 数据预览 (第{self._preview_count}只股票):")
        logger.info("=" * 80)
        logger.info(f"📈 数据范围: {df.index.min()} 到 {df.index.max()}")
        logger.info(f"📊 数据形状: {df.shape} (行数 x 列数)")
        logger.info(f"📋 数据列: {list(df.columns)}")
        logger.info("")

        # 显示前10行数据
        logger.info(f"🔍 前10行数据样本:")
        preview_data = df.head(10).to_string()
        logger.info(preview_data)

        # 如果数据量大于15行，显示最后5行
        if len(df) > 15:
            logger.info(f"\n🔍 最后5行数据样本:")
            tail_data = df.tail(5).to_string()
            logger.info(tail_data)

        # 数据类型信息
        logger.info(f"\n📋 数据类型:")
        logger.info(df.dtypes.to_string())

        # 基本统计信息
        if len(df) > 0:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                logger.info(f"\n📈 数值列统计信息:")
                stats = df[numeric_cols].describe().to_string()
                logger.info(stats)

        # 数据质量检查
        self._check_data_quality(stock, period, df)

        logger.info("=" * 80)
        logger.info("")

    def _check_data_quality(self, stock: str, period: str, df: pd.DataFrame):
        """检查数据质量"""
        try:
            quality_issues = []

            # 检查缺失值
            missing_values = df.isnull().sum()
            if missing_values.sum() > 0:
                quality_issues.append(f"缺失值: {missing_values[missing_values > 0].to_dict()}")

            # 检查OHLC逻辑（如果是K线数据）
            if period != 'tick' and all(col in df.columns for col in ['open', 'high', 'low', 'close']):
                invalid_ohlc = ((df['high'] < df['low']) |
                               (df['high'] < df['open']) |
                               (df['high'] < df['close']) |
                               (df['low'] > df['open']) |
                               (df['low'] > df['close'])).sum()

                if invalid_ohlc > 0:
                    quality_issues.append(f"OHLC逻辑错误: {invalid_ohlc}条记录")

            # 检查价格异常
            if 'close' in df.columns:
                close_prices = df['close'].dropna()
                if len(close_prices) > 0:
                    zero_prices = (close_prices <= 0).sum()
                    extreme_prices = (close_prices > 10000).sum()

                    if zero_prices > 0:
                        quality_issues.append(f"零价格记录: {zero_prices}条")
                    if extreme_prices > 0:
                        quality_issues.append(f"异常高价记录: {extreme_prices}条")

            # 输出质量检查结果
            if quality_issues:
                logger.warning(f"⚠️  {stock} {period} 数据质量问题:")
                for issue in quality_issues:
                    logger.warning(f"   - {issue}")
            else:
                logger.info(f"✅ {stock} {period} 数据质量检查通过")

        except Exception as e:
            logger.warning(f"数据质量检查失败: {e}")

    def download_stock_data(self, stock: str, period: str, start_date: str, end_date: str,
                          incremental: bool = False) -> Tuple[bool, Optional[pd.DataFrame], str]:
        """
        下载单只股票数据 - 使用通用进度管理器

        Args:
            stock: 股票代码
            period: 数据周期
            start_date: 开始日期
            end_date: 结束日期
            incremental: 是否增量更新

        Returns:
            (是否成功, 数据, 错误信息)
        """
        try:
            # 增量更新逻辑
            if incremental:
                existing_info = self.get_existing_data_info(stock, period)
                if existing_info['exists'] and existing_info['last_date']:
                    # 从最后日期的下一天开始下载
                    last_date = datetime.strptime(existing_info['last_date'], '%Y%m%d')
                    start_date = (last_date + timedelta(days=1)).strftime('%Y%m%d')
                    logger.debug(f"{stock} {period}增量更新从{start_date}开始")

            # 检查日期范围
            start_dt = datetime.strptime(start_date, '%Y%m%d')
            end_dt = datetime.strptime(end_date, '%Y%m%d')

            if start_dt > end_dt:
                if self.progress_manager:
                    self.progress_manager.log_progress_update(1, 1)
                return True, pd.DataFrame(), "数据已是最新"

            logger.debug(f"下载 {stock} {period}数据: {start_date} - {end_date}")

            # 下载数据
            data = xtdata.get_market_data(
                stock_list=[stock],
                period=period,
                start_time=start_date,
                end_time=end_date
            )

            if data and stock in data and data[stock] is not None:
                df = data[stock]

                if df.empty:
                    if self.progress_manager:
                        self.progress_manager.log_progress_update(1, 1)
                    return True, pd.DataFrame(), "无新数据"

                # 数据验证
                if self.config.get('data_validation', True):
                    if not self._validate_stock_data(df, period):
                        if self.progress_manager:
                            self.progress_manager.stats.update_failure("数据验证失败")
                        return False, None, "数据验证失败"

                # 增量更新：合并已有数据
                if incremental and existing_info['exists']:
                    df = self._merge_incremental_data(stock, period, df)

                # 数据预览（使用统一下载工具包）
                if UTILS_AVAILABLE and self.progress_manager:
                    self.progress_manager.show_data_preview(stock, period, df, "QMT")
                else:
                    # 降级到内置预览
                    self._log_data_preview(stock, period, df)

                logger.debug(f"✓ {stock} {period}数据下载成功，数据量: {len(df)}")
                return True, df, ""

            else:
                if self.progress_manager:
                    self.progress_manager.stats.update_failure("QMT数据获取失败")
                return False, None, "QMT数据获取失败"

        except Exception as e:
            error_msg = f"下载{stock} {period}数据异常: {e}"
            logger.error(error_msg)
            if self.progress_manager:
                self.progress_manager.stats.update_failure(error_msg)
            return False, None, error_msg

    def _validate_stock_data(self, df: pd.DataFrame, period: str) -> bool:
        """
        验证股票数据

        Args:
            df: 数据DataFrame
            period: 数据周期

        Returns:
            是否通过验证
        """
        try:
            # 基本检查
            if df.empty:
                return False

            # 检查必需列
            required_columns = ['close', 'volume']
            if period != 'tick':
                required_columns.extend(['open', 'high', 'low'])

            missing_columns = set(required_columns) - set(df.columns)
            if missing_columns:
                logger.debug(f"缺少必需列: {missing_columns}")
                return False

            # 检查数据逻辑
            if period != 'tick' and all(col in df.columns for col in ['open', 'high', 'low', 'close']):
                # 检查OHLC逻辑
                invalid_ohlc = ((df['high'] < df['low']) |
                               (df['high'] < df['open']) |
                               (df['high'] < df['close']) |
                               (df['low'] > df['open']) |
                               (df['low'] > df['close'])).sum()

                if invalid_ohlc > len(df) * 0.1:  # 超过10%的数据有问题
                    logger.debug(f"OHLC逻辑错误过多: {invalid_ohlc}/{len(df)}")
                    return False

            # 检查价格合理性
            if 'close' in df.columns:
                close_prices = df['close'].dropna()
                if len(close_prices) == 0:
                    return False

                if (close_prices <= 0).any() or (close_prices > 10000).any():
                    logger.debug("价格数据异常")
                    return False

            return True

        except Exception as e:
            logger.debug(f"数据验证失败: {e}")
            return False

    def _merge_incremental_data(self, stock: str, period: str, new_data: pd.DataFrame) -> pd.DataFrame:
        """
        合并增量数据

        Args:
            stock: 股票代码
            period: 数据周期
            new_data: 新数据

        Returns:
            合并后的数据
        """
        try:
            data_file = self.data_dir / "raw_data" / period / f"{stock.replace('.', '_')}.csv"
            existing_data = pd.read_csv(data_file, index_col=0, parse_dates=True)

            # 合并数据，去重
            merged_data = pd.concat([existing_data, new_data]).sort_index()
            merged_data = merged_data[~merged_data.index.duplicated(keep='last')]

            logger.debug(f"{stock} {period}数据合并完成: {len(existing_data)} + {len(new_data)} -> {len(merged_data)}")
            return merged_data

        except Exception as e:
            logger.warning(f"合并{stock} {period}增量数据失败: {e}")
            return new_data

    def save_stock_data(self, stock: str, period: str, data: pd.DataFrame) -> bool:
        """
        保存股票数据

        Args:
            stock: 股票代码
            period: 数据周期
            data: 数据DataFrame

        Returns:
            是否保存成功
        """
        try:
            if data.empty:
                logger.debug(f"{stock} {period}数据为空，跳过保存")
                return True

            data_file = self.data_dir / "raw_data" / period / f"{stock.replace('.', '_')}.csv"

            # 备份现有文件
            if self.config.get('backup_existing', False) and data_file.exists():
                backup_file = data_file.with_suffix('.csv.bak')
                data_file.rename(backup_file)

            # 保存数据（qlib标准格式：index=False）
            data.to_csv(data_file, index=False, encoding='utf-8')

            logger.debug(f"✓ {stock} {period}数据保存成功: {data_file}")
            return True

        except Exception as e:
            logger.error(f"保存{stock} {period}数据失败: {e}")
            return False

    def download_batch(self, stocks: List[str], period: str, start_date: str, end_date: str,
                      incremental: bool = False) -> Dict:
        """
        批量下载股票数据

        Args:
            stocks: 股票列表
            period: 数据周期
            start_date: 开始日期
            end_date: 结束日期
            incremental: 是否增量更新

        Returns:
            批次下载结果
        """
        batch_results = {
            'total_stocks': len(stocks),
            'successful_downloads': 0,
            'failed_downloads': 0,
            'skipped_downloads': 0,
            'total_data_points': 0,
            'errors': []
        }

        for stock in stocks:
            try:
                # 下载延迟
                time.sleep(self.config.get('download_delay', 0.3))

                # 下载数据
                success, data, error_msg = self.download_stock_data(
                    stock, period, start_date, end_date, incremental
                )

                if success:
                    if data is not None and not data.empty:
                        # 保存数据
                        if self.save_stock_data(stock, period, data):
                            batch_results['successful_downloads'] += 1
                            batch_results['total_data_points'] += len(data)
                        else:
                            batch_results['failed_downloads'] += 1
                            batch_results['errors'].append(f"{stock}: 保存失败")
                    else:
                        batch_results['skipped_downloads'] += 1
                else:
                    batch_results['failed_downloads'] += 1
                    batch_results['errors'].append(f"{stock}: {error_msg}")

                # 更新统计信息
                with self.stats_lock:
                    self.download_stats['current_progress'] += 1

            except Exception as e:
                batch_results['failed_downloads'] += 1
                batch_results['errors'].append(f"{stock}: {str(e)}")
                logger.error(f"下载{stock}数据失败: {e}")

        return batch_results

    def parallel_download(self, stocks: List[str], periods: List[str], start_date: str, end_date: str) -> Dict:
        """
        并行下载数据 - KISS简化版本

        Args:
            stocks: 股票列表
            periods: 数据周期列表
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            下载结果
        """
        max_workers = self.config.get('max_workers', 4)
        batch_size = self.config.get('batch_size', 50)

        logger.info(f"🚀 开始并行下载: {len(stocks)}只股票 × {len(periods)}个周期")
        logger.info(f"⚙️  配置: {max_workers}线程, 批次大小{batch_size}")

        all_results = {
            'download_info': {
                'total_stocks': len(stocks),
                'periods': periods,
                'start_date': start_date,
                'end_date': end_date,
                'max_workers': max_workers,
                'batch_size': batch_size
            },
            'period_results': {},
            'summary': {}
        }

        # 使用统一下载工具包的统计
        if UTILS_AVAILABLE and self.progress_manager:
            # 重置进度管理器状态
            self.progress_manager.reset()
            self.progress_manager.stats.total_stocks = len(stocks)
            logger.info(f"📊 开始下载: {len(stocks)}只股票 × {len(periods)}个周期")

        try:
            for period in periods:
                logger.info(f"📥 开始下载{period}数据...")
                period_results = {
                    'successful_downloads': 0,
                    'failed_downloads': 0,
                    'skipped_downloads': 0,
                    'total_data_points': 0,
                    'errors': []
                }

                # 重置预览计数
                self._preview_count = 0

                # 使用统一下载工具包创建周期进度条
                if UTILS_AVAILABLE and self.progress_manager:
                    with self.progress_manager.create_overall_progress(len(stocks), f"{period}周期下载") as period_bar:
                        pass  # progress_bar会在下载过程中更新

                period_start_time = time.time()

                # 分批处理
                for i in range(0, len(stocks), batch_size):
                    batch_stocks = stocks[i:i+batch_size]
                    batch_num = i // batch_size + 1
                    total_batches = (len(stocks) + batch_size - 1) // batch_size

                    logger.info(f"🔄 处理批次{batch_num}/{total_batches} ({len(batch_stocks)}只股票)")

                    # 执行批次下载
                    batch_result = self.download_batch(
                        batch_stocks, period, start_date, end_date,
                        self.config.get('enable_incremental', False)
                    )

                    # 累加结果
                    period_results['successful_downloads'] += batch_result['successful_downloads']
                    period_results['failed_downloads'] += batch_result['failed_downloads']
                    period_results['skipped_downloads'] += batch_result['skipped_downloads']
                    period_results['total_data_points'] += batch_result['total_data_points']
                    period_results['errors'].extend(batch_result['errors'])

                    # 更新统一下载工具包统计
                    if UTILS_AVAILABLE and self.progress_manager:
                        # 更新成功和失败的统计
                        for _ in range(batch_result['successful_downloads']):
                            self.progress_manager.stats.update_success()  # 数据点已经在下载批次中统计

                        for error in batch_result['errors']:
                            self.progress_manager.stats.update_failure(error)

                    # 进度显示
                    completed_tasks += len(batch_stocks)
                    progress = (completed_tasks / total_tasks) * 100

                    if UTILS_AVAILABLE and self.progress_manager:
                        # 使用统一下载工具包的进度更新
                        self.progress_manager.log_progress_update(
                            completed_tasks, total_tasks,
                            period_results['successful_downloads'],
                            period_results['failed_downloads']
                        )
                    else:
                        # 降级到简单进度显示
                        logger.info(f"📊 总进度: {progress:.1f}% ({completed_tasks}/{total_tasks})")

                period_time = time.time() - period_start_time
                logger.info(f"✅ {period}下载完成: 耗时{period_time:.1f}秒, 成功{period_results['successful_downloads']}只")
                all_results['period_results'][period] = period_results

        except Exception as e:
            logger.error(f"下载过程异常: {e}")

        # 生成最终统计
        self._generate_summary_stats(all_results)
        return all_results

    def _legacy_parallel_download(self, stocks: List[str], periods: List[str], start_date: str, end_date: str) -> Dict:
        """备用并行下载实现（无进度管理器）"""
        # 这里可以实现原有的简化逻辑
        logger.info("使用备用下载模式")
        return self._generate_summary_stats({})

    def _generate_summary_stats(self, results: Dict):
        """生成汇总统计"""
        summary = {
            'total_stocks': results['download_info']['total_stocks'],
            'total_periods': len(results['download_info']['periods']),
            'overall_successful': 0,
            'overall_failed': 0,
            'overall_skipped': 0,
            'total_data_points': 0,
            'success_rate': 0,
            'download_duration': None
        }

        for period_result in results['period_results'].values():
            summary['overall_successful'] += period_result['successful_downloads']
            summary['overall_failed'] += period_result['failed_downloads']
            summary['overall_skipped'] += period_result['skipped_downloads']
            summary['total_data_points'] += period_result['total_data_points']

        total_attempts = summary['overall_successful'] + summary['overall_failed']
        if total_attempts > 0:
            summary['success_rate'] = summary['overall_successful'] / total_attempts * 100

        if self.download_stats['start_time'] and self.download_stats['end_time']:
            duration = self.download_stats['end_time'] - self.download_stats['start_time']
            summary['download_duration'] = str(duration)

        results['summary'] = summary

    def run_download(self, markets: List[str] = None) -> Dict:
        """
        运行下载任务

        Args:
            markets: 市场列表，默认使用配置中的市场

        Returns:
            下载结果
        """
        if markets is None:
            markets = self.config.get('stock_lists', ['沪深A股'])

        logger.info("="*80)
        logger.info("开始QMT数据下载任务")
        logger.info("="*80)

        self.download_stats['start_time'] = datetime.now()

        try:
            # 1. 连接QMT
            if not self.connect_qmt():
                raise Exception("QMT连接失败")

            # 2. 获取股票列表
            all_stocks = []
            for market in markets:
                stocks = self.get_stock_list(market)
                if stocks:
                    all_stocks.extend(stocks)

            if not all_stocks:
                raise Exception("未获取到任何股票")

            # 去重
            all_stocks = list(set(all_stocks))
            self.download_stats['total_stocks'] = len(all_stocks)

            logger.info(f"总共获取{len(all_stocks)}只股票")

            # 3. 获取时间范围
            start_date = self.config.get('start_date', '20200101')
            end_date = self.config.get('end_date', datetime.now().strftime('%Y%m%d'))
            periods = self.config.get('download_periods', ['1d'])

            logger.info(f"下载时间范围: {start_date} - {end_date}")
            logger.info(f"下载周期: {', '.join(periods)}")

            # 4. 开始下载
            results = self.parallel_download(all_stocks, periods, start_date, end_date)

            # 5. 保存下载报告
            self.download_stats['end_time'] = datetime.now()
            self._save_download_report(results)

            logger.info("✓ QMT数据下载任务完成！")
            return results

        except Exception as e:
            logger.error(f"✗ 下载任务失败: {e}")
            self.download_stats['end_time'] = datetime.now()
            raise

    def _save_download_report(self, results: Dict):
        """保存下载报告"""
        try:
            report = {
                'download_statistics': self.download_stats,
                'download_results': results,
                'configuration': self.config,
                'report_time': datetime.now().isoformat()
            }

            report_file = self.data_dir / "metadata" / "download_report.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2, default=str)

            logger.info(f"下载报告已保存: {report_file}")

        except Exception as e:
            logger.error(f"保存下载报告失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='QMT数据下载器')
    parser.add_argument('--config', type=str, default='download_config.json',
                       help='配置文件路径 (默认: download_config.json)')
    parser.add_argument('--data-dir', type=str, default='qmt_data',
                       help='数据存储目录 (默认: qmt_data)')
    parser.add_argument('--markets', type=str, nargs='+',
                       default=None,
                       help='股票市场列表 (默认: 使用配置文件设置)')
    parser.add_argument('--periods', type=str, nargs='+',
                       choices=['tick', '1m', '5m', '15m', '30m', '1h', '1d'],
                       help='下载周期 (默认: 使用配置文件设置)')
    parser.add_argument('--start-date', type=str, default=None,
                       help='开始日期 (格式: YYYYMMDD)')
    parser.add_argument('--end-date', type=str, default=None,
                       help='结束日期 (格式: YYYYMMDD)')
    parser.add_argument('--no-incremental', action='store_true',
                       help='禁用增量更新')

    args = parser.parse_args()

    # 创建下载器
    downloader = QMTDataDownloader(args.config, args.data_dir)

    # 覆盖配置参数
    if args.markets:
        downloader.config['stock_lists'] = args.markets
    if args.periods:
        downloader.config['download_periods'] = args.periods
    if args.start_date:
        downloader.config['start_date'] = args.start_date
    if args.end_date:
        downloader.config['end_date'] = args.end_date
    if args.no_incremental:
        downloader.config['enable_incremental'] = False

    # 运行下载
    try:
        results = downloader.run_download()

        # 输出简要结果
        summary = results.get('summary', {})
        print(f"\n下载完成!")
        print(f"成功下载: {summary.get('overall_successful', 0)}")
        print(f"下载失败: {summary.get('overall_failed', 0)}")
        print(f"跳过下载: {summary.get('overall_skipped', 0)}")
        print(f"成功率: {summary.get('success_rate', 0):.1f}%")
        print(f"总数据点: {summary.get('total_data_points', 0):,}")

    except Exception as e:
        logger.error(f"下载失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()