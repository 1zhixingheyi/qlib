#!/usr/bin/env python3
"""
QMT全能数据下载系统 - 正式版本

基于用户需求实现：
- tick数据：下载1年历史数据
- 1分钟数据：下载3年历史数据
- 5分钟数据：下载3年历史数据
- 其他频率：下载全部历史数据

主要功能：
1. 多频率并发下载
2. 断点续传
3. 数据质量验证
4. 智能调度管理
5. 进度监控和报告

使用方法：
    python qmt_downloader.py run-full
    python qmt_downloader.py run-full --frequencies tick 1m 5m --limit 100
"""

import argparse
import json
import time
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import signal
import sys
import pickle
from tqdm import tqdm

# 导入统一下载工具
try:
    from ..download_utils import (
        create_progress_manager,
        create_simple_progress_manager,
        create_detailed_progress_manager,
        ProgressLevel,
        TQDM_AVAILABLE,
        TABULATE_AVAILABLE
    )
    UNIFIED_UTILS_AVAILABLE = True
except ImportError:
    UNIFIED_UTILS_AVAILABLE = False
    print("⚠️  警告: 无法导入通用下载工具，将使用内置进度管理")

# 导入QMT相关模块
QMT_AVAILABLE = False
xtdata = None

try:
    import xtquant.xtdata as xtdata
    QMT_AVAILABLE = True
except ImportError:
    print("⚠️  警告: 未安装xtquant.xtdata库，数据功能将无法使用")
    print("   安装方法: pip install xtquant")


@dataclass
class DownloadConfig:
    """下载配置类"""
    # 时间范围配置 - 现在从ConfigManager统一时间配置获取
    # 这些字段将不再使用，改为使用统一时间配置

    # 并发配置
    max_workers: int = 4         # 最大并发线程数
    batch_size: int = 50         # 每批处理的股票数量
    delay_between_requests: float = 0.2  # 请求间隔

    # 数据质量配置
    validate_data: bool = True   # 是否验证数据质量
    min_data_ratio: float = 0.8  # 最小数据完整率
    retry_failed: bool = True    # 是否重试失败的下载
    max_retries: int = 3         # 最大重试次数

    # 存储配置
    output_dir: str = "qmt_universal_data"
    save_format: str = "csv"     # 保存格式：csv, parquet, hdf5
    compress_data: bool = True   # 是否压缩数据

    # 监控配置
    enable_progress: bool = True      # 是否显示进度条
    save_progress: bool = True        # 是否保存进度
    log_level: str = "INFO"          # 日志级别

    # 通用进度管理配置
    use_universal_progress: bool = True   # 使用通用进度管理器
    progress_level: str = "detailed"      # 进度显示级别：simple, detailed
    preview_level: str = "extended"       # 数据预览级别：basic, extended, comprehensive
    max_preview_stocks: int = 10          # 最大预览股票数量
    show_performance_stats: bool = True   # 显示性能统计

    def __post_init__(self):
        """初始化后处理，加载统一时间配置"""
        self._init_time_config()

    def _init_time_config(self):
        """初始化统一时间配置"""
        try:
            # 修正导入路径 - 使用项目根目录的config_manager
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent
            sys.path.insert(0, str(project_root))

            # 尝试从项目根目录导入
            from config_manager import ConfigManager
            config_manager = ConfigManager(load_data_config=True)
            self.time_config = config_manager.get_time_config()
            print("✅ 已加载统一时间配置")
        except Exception as e:
            print(f"⚠️ 加载统一时间配置失败: {e}")
            # 使用默认配置
            self.time_config = {
                'tick_years': 1,
                'minute1_years': 3,
                'minute5_years': 3,
                'default_all_history': True,
                'fallback_start_year': 1990,
            }


@dataclass
class DownloadTask:
    """下载任务定义"""
    symbols: List[str]
    frequency: str
    start_date: datetime
    end_date: datetime
    priority: int = 1              # 优先级，数字越小优先级越高
    task_id: str = ""
    retry_count: int = 0
    status: str = "pending"        # pending, running, completed, failed

    def __post_init__(self):
        if not self.task_id:
            self.task_id = f"{self.frequency}_{len(self.symbols)}stocks_{int(time.time())}"


class ProgressManager:
    """进度管理器"""

    def __init__(self, progress_file: str = "download_progress.pkl"):
        self.progress_file = Path(progress_file)
        self.progress_data = self._load_progress()
        self.lock = threading.Lock()

    def _load_progress(self) -> Dict:
        """加载进度数据"""
        if self.progress_file.exists():
            try:
                with open(self.progress_file, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                logging.warning(f"加载进度文件失败: {e}")

        return {
            'completed_tasks': [],
            'failed_tasks': [],
            'current_batch': 0,
            'total_downloaded': 0,
            'total_failed': 0,
            'start_time': datetime.now().isoformat(),
            'last_update': datetime.now().isoformat()
        }

    def save_progress(self):
        """保存进度数据"""
        with self.lock:
            try:
                self.progress_data['last_update'] = datetime.now().isoformat()
                with open(self.progress_file, 'wb') as f:
                    pickle.dump(self.progress_data, f)
            except Exception as e:
                logging.error(f"保存进度文件失败: {e}")

    def mark_completed(self, task_id: str, record_count: int = 0):
        """标记任务完成"""
        with self.lock:
            self.progress_data['completed_tasks'].append(task_id)
            self.progress_data['total_downloaded'] += record_count
            self.save_progress()

    def mark_failed(self, task_id: str):
        """标记任务失败"""
        with self.lock:
            self.progress_data['failed_tasks'].append(task_id)
            self.progress_data['total_failed'] += 1
            self.save_progress()

    def is_completed(self, task_id: str) -> bool:
        """检查任务是否已完成"""
        return task_id in self.progress_data['completed_tasks']

    def get_statistics(self) -> Dict:
        """获取统计信息"""
        return {
            'completed': len(self.progress_data['completed_tasks']),
            'failed': len(self.progress_data['failed_tasks']),
            'total_downloaded': self.progress_data['total_downloaded'],
            'total_failed': self.progress_data['total_failed'],
            'success_rate': self.progress_data['total_downloaded'] / max(1,
                self.progress_data['total_downloaded'] + self.progress_data['total_failed'])
        }


class QMTUniversalDownloader:
    """QMT全能数据下载器"""

    # 频率到时间范围的映射
    FREQUENCY_TIME_RANGES = {
        'tick': 1,      # 1年
        '1m': 3,        # 3年
        '5m': 3,        # 3年
        '15m': 0,       # 全部历史
        '30m': 0,       # 全部历史
        '1h': 0,        # 全部历史
        '1d': 0         # 全部历史
    }

    def __init__(self, config: DownloadConfig):
        self.config = config
        self.logger = self._setup_logger()

        # 初始化进度管理器
        if UNIFIED_UTILS_AVAILABLE and config.use_universal_progress:
            self.progress_manager = self._create_universal_progress_manager()
            self.use_universal_progress = True
        else:
            self.progress_manager = ProgressManager()  # 保留原有的断点续传功能
            self.use_universal_progress = False

        self._running = True
        self._stats = {
            'total_tasks': 0,
            'completed_tasks': 0,
            'failed_tasks': 0,
            'total_records': 0,
            'start_time': datetime.now()
        }

        # 注册信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # 初始化QMT连接
        self._init_qmt()

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        self.logger.info("🛑 接收到停止信号，正在安全退出...")
        self._running = False
        self._save_final_report()

    def _setup_logger(self):
        """设置日志系统"""
        logger = logging.getLogger('QMTUniversalDownloader')
        logger.setLevel(getattr(logging, self.config.log_level))

        # 避免重复添加处理器
        if logger.handlers:
            return logger

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        # 文件处理器
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        file_handler = logging.FileHandler(
            log_dir / f"qmt_universal_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        return logger

    def _create_universal_progress_manager(self):
        """创建通用进度管理器"""
        if not UNIFIED_UTILS_AVAILABLE:
            return None

        # 创建进度配置
        progress_config = ProgressConfig(
            level=ProgressLevel.DETAILED if self.config.progress_level == "detailed" else ProgressLevel.SIMPLE,
            show_data_preview=True,
            preview_level=PreviewLevel.EXTENDED if self.config.preview_level == "extended" else PreviewLevel.BASIC,
            max_preview_stocks=self.config.max_preview_stocks,
            show_statistics=self.config.show_performance_stats,
            enable_colors=True,
            show_speed=True,
            show_time_estimation=True,
            track_memory=self.config.show_performance_stats
        )

        # 创建进度管理器
        return create_progress_manager(
            config=progress_config,
            logger=self.logger
        )

    def _init_qmt(self):
        """初始化QMT连接"""
        if not QMT_AVAILABLE:
            self.logger.error("❌ QMT库未安装，无法继续")
            self.logger.info("💡 解决方案:")
            self.logger.info("   1. 安装QMT Python SDK: pip install xtquant")
            self.logger.info("   2. 或将QMT安装目录下的Python文件复制到site-packages")
            self.logger.info("   3. 确保QMT客户端已启动并登录")
            raise ImportError("QMT库未安装")

        try:
            # 添加QMT路径（如果需要）
            import sys
            qmt_paths = [
                'D:/国金QMT交易端模拟/bin.x64',
                'D:/国金QMT交易端模拟',
                'D:/国金QMT交易端模拟/python'
            ]
            for path in qmt_paths:
                if path not in sys.path:
                    sys.path.insert(0, path)

            result = xtdata.connect()

            # QMT连接成功判断逻辑修复
            if result == 0:
                self.logger.info("✅ QMT连接成功 (状态码: 0)")
                self._connected = True
            elif isinstance(result, str) and 'success' in result.lower():
                self.logger.info(f"✅ QMT连接成功 ({result})")
                self._connected = True
            elif 'PythonApiClient' in str(type(result)) or 'IPythonApiClient' in str(type(result)):
                # QMT连接成功时会返回 IPythonApiClient 对象
                self.logger.info("✅ QMT连接成功 (Python API客户端)")
                self._connected = True
            elif hasattr(result, '__dict__'):
                # 其他连接对象
                if hasattr(result, 'success') and result.success:
                    self.logger.info("✅ QMT连接成功 (对象)")
                    self._connected = True
                else:
                    self.logger.error(f"❌ QMT连接失败，连接对象: {result}")
                    self._connected = False
            else:
                self.logger.error(f"❌ QMT连接失败，未知返回值: {result} (类型: {type(result)})")
                self._connected = False

        except Exception as e:
            self.logger.error(f"❌ QMT连接异常: {e}")
            self.logger.info("💡 请确保:")
            self.logger.info("   1. QMT客户端已启动")
            self.logger.info("   2. 已登录交易账户")
            self.logger.info("   3. Python SDK正确安装")
            self._connected = False
            raise

    def get_all_symbols(self) -> List[str]:
        """获取所有A股股票代码"""
        try:
            self.logger.info("🔍 获取A股股票列表...")

            all_stocks = []

            # 获取各板块股票
            sectors = ['沪深A股', '创业板', '科创板']
            for sector in sectors:
                try:
                    stocks = xtdata.get_stock_list_in_sector(sector)
                    if stocks:
                        all_stocks.extend(stocks)
                        self.logger.info(f"✅ {sector}: {len(stocks)} 只")
                except Exception as e:
                    self.logger.warning(f"获取{sector}失败: {e}")

            # 去重和过滤
            unique_stocks = list(set(all_stocks))
            filtered_stocks = []

            for stock in unique_stocks:
                if isinstance(stock, str) and '.' in stock:
                    code = stock.split('.')[0]
                    if (len(code) == 6 and code.isdigit() and
                        not code.startswith(('ST', '*ST', 'PT'))):
                        filtered_stocks.append(stock)

            filtered_stocks.sort()
            self.logger.info(f"✅ 总计获取 {len(filtered_stocks)} 只A股股票")
            return filtered_stocks

        except Exception as e:
            self.logger.error(f"获取股票列表失败: {e}")
            # 返回热门股票作为fallback
            return [
                '000001.SZ', '000002.SZ', '000858.SZ', '002415.SZ',
                '600000.SH', '600036.SH', '600519.SH', '600887.SH',
                '300001.SZ', '300750.SZ', '688001.SH', '688599.SH'
            ]

    def calculate_time_range(self, frequency: str) -> Tuple[datetime, datetime]:
        """计算下载时间范围 - 使用统一时间配置"""
        # 使用统一时间配置
        try:
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent
            sys.path.insert(0, str(project_root))

            from config_manager import ConfigManager
            config_manager = ConfigManager(load_data_config=True)

            # QMT频率映射到ConfigManager支持的格式
            freq_map = {
                'tick': 'tick',
                '1m': '1m',
                '5m': '5m',
                '15m': '15m',
                '30m': '30m',
                '1h': '1h',
                '1d': '1d',
            }

            config_freq = freq_map.get(frequency, '1d')
            start_date_str, end_date_str = config_manager.get_time_range(config_freq)

            start_date = datetime.strptime(start_date_str, "%Y%m%d")
            end_date = datetime.strptime(end_date_str, "%Y%m%d")

            self.logger.info(f"📅 {frequency}数据时间范围: {start_date.date()} 至 {end_date.date()} (统一配置)")

        except Exception as e:
            # 回退到原有逻辑
            self.logger.warning(f"获取统一时间配置失败，使用默认配置: {e}")
            end_date = datetime.now()
            years = self.FREQUENCY_TIME_RANGES.get(frequency, 0)

            if years > 0:
                start_date = end_date - timedelta(days=years * 365)
                self.logger.info(f"📅 {frequency}数据时间范围: {start_date.date()} 至 {end_date.date()} (默认配置)")
            else:
                # 全部历史数据，从1990年开始
                start_date = datetime(1990, 1, 1)
                self.logger.info(f"📅 {frequency}数据时间范围: 全部历史数据 ({start_date.date()} 至 {end_date.date()})")

        return start_date, end_date

    def create_download_tasks(self, symbols: List[str], frequencies: List[str]) -> List[DownloadTask]:
        """创建下载任务列表"""
        tasks = []

        for frequency in frequencies:
            start_date, end_date = self.calculate_time_range(frequency)

            # 分批处理，避免单次任务过大
            for i in range(0, len(symbols), self.config.batch_size):
                batch_symbols = symbols[i:i + self.config.batch_size]

                # 计算优先级：时间范围小的优先级高
                years = self.FREQUENCY_TIME_RANGES.get(frequency, 0)
                priority = 1 if years > 0 else 2

                task = DownloadTask(
                    symbols=batch_symbols,
                    frequency=frequency,
                    start_date=start_date,
                    end_date=end_date,
                    priority=priority
                )

                tasks.append(task)

        # 按优先级排序
        tasks.sort(key=lambda x: x.priority)

        self.logger.info(f"📋 创建了 {len(tasks)} 个下载任务")
        return tasks

    def download_single_task(self, task: DownloadTask) -> Dict[str, Any]:
        """执行单个下载任务"""
        if self.progress_manager.is_completed(task.task_id):
            self.logger.debug(f"⏭️ 任务 {task.task_id} 已完成，跳过")
            return {'status': 'skipped', 'records': 0}

        task.status = "running"
        self.logger.info(f"📥 开始执行任务: {task.task_id}")
        self.logger.info(f"   - 股票数量: {len(task.symbols)}")
        self.logger.info(f"   - 数据频率: {task.frequency}")
        self.logger.info(f"   - 时间范围: {task.start_date.date()} 至 {task.end_date.date()}")

        results = {
            'task_id': task.task_id,
            'success_count': 0,
            'failed_symbols': [],
            'total_records': 0,
            'errors': []
        }

        try:
            # 创建频率特定的输出目录
            freq_dir = Path(self.config.output_dir) / task.frequency
            freq_dir.mkdir(parents=True, exist_ok=True)

            # 下载每只股票的数据
            for symbol in task.symbols:
                if not self._running:
                    break

                try:
                    df = self._download_symbol_data(symbol, task.frequency,
                                                  task.start_date, task.end_date)

                    if df is not None and not df.empty:
                        # 数据质量验证
                        if self.config.validate_data:
                            self._validate_data_quality(df, symbol, task.frequency)

                        # 保存数据
                        self._save_symbol_data(df, symbol, task.frequency, freq_dir)

                        results['success_count'] += 1
                        results['total_records'] += len(df)

                        if self.config.enable_progress and len(task.symbols) <= 10:
                            self.logger.info(f"   ✅ {symbol}: {len(df)} 条记录")

                    else:
                        results['failed_symbols'].append(symbol)

                    # 请求延迟
                    time.sleep(self.config.delay_between_requests)

                except Exception as e:
                    self.logger.error(f"   ❌ {symbol}: 下载失败 - {e}")
                    results['failed_symbols'].append(symbol)
                    results['errors'].append(f"{symbol}: {e}")

            # 更新进度
            if results['success_count'] > 0:
                self.progress_manager.mark_completed(task.task_id, results['total_records'])
            else:
                self.progress_manager.mark_failed(task.task_id)

            task.status = "completed"
            self.logger.info(f"✅ 任务 {task.task_id} 完成: 成功 {results['success_count']}/{len(task.symbols)} 只股票")

        except Exception as e:
            task.status = "failed"
            self.logger.error(f"❌ 任务 {task.task_id} 执行失败: {e}")
            results['errors'].append(str(e))

            # 重试逻辑
            if self.config.retry_failed and task.retry_count < self.config.max_retries:
                task.retry_count += 1
                self.logger.info(f"🔄 重试任务 {task.task_id} (第{task.retry_count}次)")
                time.sleep(2 ** task.retry_count)  # 指数退避
                return self.download_single_task(task)

        results['status'] = task.status
        return results

    def _download_symbol_data(self, symbol: str, frequency: str,
                             start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """下载单只股票数据"""
        try:
            if frequency == 'tick':
                data = self._download_tick_data(symbol, start_date, end_date)
            else:
                data = self._download_kline_data(symbol, frequency, start_date, end_date)

            # 使用通用数据预览功能
            if self.use_universal_progress and data is not None and not data.empty:
                self.progress_manager.show_data_preview(symbol, frequency, data, "QMT")

            return data
        except Exception as e:
            self.logger.error(f"下载 {symbol} {frequency} 数据失败: {e}")
            return pd.DataFrame()

    def _download_tick_data(self, symbol: str, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """下载tick数据"""
        # tick数据按日下载，避免数据量过大
        all_data = []
        current_date = start_date.date()

        while current_date <= end_date.date():
            if not self._running:
                break

            try:
                date_str = current_date.strftime('%Y%m%d')
                tick_data = xtdata.get_market_data(
                    stock_list=[symbol],
                    period='tick',
                    start_time=date_str,
                    end_time=date_str,
                    count=-1,
                    dividend_type='front'
                )

                if tick_data and symbol in tick_data:
                    df = tick_data[symbol]
                    if not df.empty:
                        all_data.append(df)

            except Exception as e:
                self.logger.debug(f"获取 {symbol} {date_str} tick数据失败: {e}")

            current_date += timedelta(days=1)

            # 避免请求过于频繁
            if len(all_data) % 10 == 0:
                time.sleep(0.5)

        if all_data:
            return pd.concat(all_data, ignore_index=True)
        else:
            return pd.DataFrame()

    def _download_kline_data(self, symbol: str, frequency: str,
                            start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """下载K线数据"""
        try:
            # 先下载历史数据到本地
            xtdata.download_history_data(symbol, period=frequency, incrementally=True)

            # 获取数据
            kline_data = xtdata.get_market_data_ex(
                field_list=[],
                stock_list=[symbol],
                period=frequency,
                start_time=start_date.strftime('%Y%m%d'),
                end_time=end_date.strftime('%Y%m%d'),
                count=-1,
                dividend_type='front'
            )

            if kline_data and symbol in kline_data:
                return kline_data[symbol]
            else:
                return pd.DataFrame()

        except Exception as e:
            self.logger.debug(f"获取 {symbol} {frequency} K线数据失败: {e}")
            return pd.DataFrame()

    def _validate_data_quality(self, df: pd.DataFrame, symbol: str, frequency: str):
        """验证数据质量"""
        if df.empty:
            return

        # 基础检查
        if frequency != 'tick':
            required_cols = ['open', 'high', 'low', 'close']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                raise ValueError(f"{symbol} 缺少必要列: {missing_cols}")

            # 价格逻辑检查
            price_issues = ((df['high'] < df['low']) |
                           (df['high'] < df['open']) |
                           (df['high'] < df['close']) |
                           (df['low'] > df['open']) |
                           (df['low'] > df['close'])).sum()

            if price_issues > 0:
                self.logger.warning(f"⚠️ {symbol} 发现 {price_issues} 个价格逻辑问题")

        # 成交量检查
        if 'volume' in df.columns:
            zero_volume_ratio = (df['volume'] == 0).sum() / len(df)
            if zero_volume_ratio > 0.5:
                self.logger.warning(f"⚠️ {symbol} {zero_volume_ratio:.1%} 的记录成交量为0")

    def _save_symbol_data(self, df: pd.DataFrame, symbol: str, frequency: str, output_dir: Path):
        """保存股票数据"""
        if df.empty:
            return

        # 标准化数据格式
        df_standardized = self._standardize_data_format(df, symbol, frequency)

        # 标准化文件名
        symbol_clean = symbol.replace('.', '_')

        if self.config.save_format == "csv":
            filename = f"{symbol_clean}.{self.config.save_format}"
            output_file = output_dir / filename
            df_standardized.to_csv(output_file, index=False, encoding='utf-8')

        elif self.config.save_format == "parquet":
            filename = f"{symbol_clean}.{self.config.save_format}"
            output_file = output_dir / filename
            df_standardized.to_parquet(output_file, compression='snappy' if self.config.compress_data else None)

        elif self.config.save_format == "hdf5":
            filename = f"{symbol_clean}.{self.config.save_format}"
            output_file = output_dir / filename
            df_standardized.to_hdf(output_file, key='data', mode='w', complib='blosc' if self.config.compress_data else None)

    def _standardize_data_format(self, df: pd.DataFrame, symbol: str, frequency: str) -> pd.DataFrame:
        """标准化数据格式 - 基于QMT官方格式和项目通用标准"""
        df_standardized = df.copy()

        try:
            # 1. 时间戳标准化 - 根据QMT官方文档
            if 'time' in df_standardized.columns:
                # QMT时间戳可能是毫秒格式，需要转换为标准日期时间
                if df_standardized['time'].dtype in ['int64', 'float64']:
                    # 检查是否为毫秒时间戳（大于1e12）
                    if df_standardized['time'].iloc[0] > 1e12:
                        # 毫秒时间戳转换为datetime
                        df_standardized['datetime'] = pd.to_datetime(df_standardized['time'], unit='ms')
                    else:
                        # 秒时间戳转换为datetime
                        df_standardized['datetime'] = pd.to_datetime(df_standardized['time'], unit='s')

                    # 添加标准日期列
                    df_standardized['date'] = df_standardized['datetime'].dt.strftime('%Y-%m-%d')
                    df_standardized['time_str'] = df_standardized['datetime'].dt.strftime('%H:%M:%S')

                    self.logger.debug(f"✅ {symbol} 时间戳转换成功")

            # 2. 价格数据标准化 - 处理负数价格
            price_columns = ['open', 'high', 'low', 'close', 'lastPrice', 'settelementPrice', 'lastSettlementPrice']
            for col in price_columns:
                if col in df_standardized.columns:
                    # 处理负数价格（可能是复权问题）
                    if (df_standardized[col] < 0).any():
                        self.logger.warning(f"⚠️ {symbol} {col} 列存在负数值，进行绝对值处理")
                        df_standardized[col] = df_standardized[col].abs()

                    # 确保价格为正数
                    df_standardized[col] = df_standardized[col].clip(lower=0)

            # 3. 成交量和成交额标准化
            if 'volume' in df_standardized.columns:
                df_standardized['volume'] = df_standardized['volume'].clip(lower=0)

            if 'amount' in df_standardized.columns:
                df_standardized['amount'] = df_standardized['amount'].clip(lower=0)

            # 4. 列名标准化 - 映射到标准列名
            column_mapping = {
                'lastPrice': 'close',
                'lastClose': 'pre_close',
                'settelementPrice': 'settlement',
                'lastSettlementPrice': 'pre_settlement',
                'openInt': 'open_interest',
                'stockStatus': 'status',
                'pvolume': 'original_volume',
                'transactionNum': 'trade_count'
            }

            df_standardized = df_standardized.rename(columns=column_mapping)

            # 5. 添加标准元数据列
            df_standardized['symbol'] = symbol
            df_standardized['frequency'] = frequency
            df_standardized['ingest_time'] = datetime.now()

            # 6. 按标准列顺序排序
            standard_columns = [
                'datetime', 'date', 'time', 'time_str', 'symbol', 'frequency',
                'open', 'high', 'low', 'close', 'volume', 'amount',
                'pre_close', 'settlement', 'pre_settlement', 'open_interest',
                'status', 'trade_count', 'ingest_time'
            ]

            # 保留存在的列，按标准顺序
            existing_columns = [col for col in standard_columns if col in df_standardized.columns]
            other_columns = [col for col in df_standardized.columns if col not in standard_columns]
            final_columns = existing_columns + other_columns

            df_standardized = df_standardized[final_columns]

            self.logger.debug(f"✅ {symbol} 数据格式标准化完成，列数: {len(df_standardized.columns)}")

        except Exception as e:
            self.logger.warning(f"⚠️ {symbol} 数据格式标准化失败: {e}")
            # 如果标准化失败，返回原始数据但添加必要字段
            df_standardized['symbol'] = symbol
            df_standardized['frequency'] = frequency
            df_standardized['ingest_time'] = datetime.now()

        return df_standardized

    def run_full_download(self, frequencies: List[str] = None, symbols: List[str] = None):
        """执行完整下载流程"""
        self.logger.info("🚀 开始QMT全能数据下载")

        # 默认下载所有频率
        if frequencies is None:
            frequencies = list(self.FREQUENCY_TIME_RANGES.keys())

        # 获取股票列表
        if symbols is None:
            symbols = self.get_all_symbols()

        self.logger.info(f"📊 下载配置:")
        self.logger.info(f"   - 股票数量: {len(symbols)}")
        self.logger.info(f"   - 数据频率: {frequencies}")
        self.logger.info(f"   - 并发数: {self.config.max_workers}")
        self.logger.info(f"   - 批次大小: {self.config.batch_size}")

        # 创建下载任务
        tasks = self.create_download_tasks(symbols, frequencies)
        self._stats['total_tasks'] = len(tasks)

        # 使用通用进度管理器或传统进度条
        if self.use_universal_progress:
            self._run_with_universal_progress(tasks)
        else:
            self._run_with_traditional_progress(tasks)

        # 生成最终报告
        self._save_final_report()
        self.logger.info("🎉 QMT全能数据下载完成！")

    def _run_with_universal_progress(self, tasks):
        """使用通用进度管理器运行下载"""
        # 开始统计
        self.progress_manager.stats.start_time = time.time()

        with self.progress_manager.create_overall_progress(len(tasks), "QMT数据下载") as overall_pbar:
            with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
                # 提交任务
                future_to_task = {
                    executor.submit(self.download_single_task, task): task
                    for task in tasks
                }

                # 处理完成的任务
                for future in as_completed(future_to_task):
                    if not self._running:
                        break

                    task = future_to_task[future]

                    try:
                        result = future.result()

                        if result['status'] == 'completed':
                            self._stats['completed_tasks'] += 1
                            self._stats['total_records'] += result.get('total_records', 0)
                            self.progress_manager.stats.update_success(result.get('total_records', 0))
                        elif result['status'] == 'failed':
                            self._stats['failed_tasks'] += 1
                            self.progress_manager.stats.update_failure(f"任务 {task.task_id} 失败")

                    except Exception as e:
                        self.logger.error(f"任务 {task.task_id} 执行异常: {e}")
                        self._stats['failed_tasks'] += 1
                        self.progress_manager.stats.update_failure(f"任务 {task.task_id} 异常: {e}")

                    # 更新进度
                    if overall_pbar:
                        overall_pbar.update(1)

                    # 定期保存进度（保留原有的断点续传功能）
                    if (self._stats['completed_tasks'] + self._stats['failed_tasks']) % 10 == 0:
                        self.progress_manager.save_progress()

        # 完成统计
        self.progress_manager.stats.finish()

        # 生成通用进度报告
        final_report = {
            'successful': self._stats['completed_tasks'],
            'failed': self._stats['failed_tasks'],
            'skipped': 0,
            'total_data_points': self._stats['total_records'],
            'success_rate': (self._stats['completed_tasks'] / max(1, self._stats['total_tasks'])) * 100,
            'duration': self.progress_manager.stats.duration,
            'avg_speed': self.progress_manager.stats.avg_download_speed,
            'errors': []  # 可以添加错误详情
        }

        self.progress_manager.log_final_summary(final_report)

    def _run_with_traditional_progress(self, tasks):
        """使用传统进度条运行下载（保留原有功能）"""
        # 执行下载
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            # 提交任务
            future_to_task = {
                executor.submit(self.download_single_task, task): task
                for task in tasks
            }

            # 进度监控
            if self.config.enable_progress:
                pbar = tqdm(total=len(tasks), desc="下载进度")

            # 处理完成的任务
            for future in as_completed(future_to_task):
                if not self._running:
                    break

                task = future_to_task[future]

                try:
                    result = future.result()

                    if result['status'] == 'completed':
                        self._stats['completed_tasks'] += 1
                        self._stats['total_records'] += result.get('total_records', 0)
                    elif result['status'] == 'failed':
                        self._stats['failed_tasks'] += 1

                    if self.config.enable_progress:
                        pbar.update(1)
                        pbar.set_postfix({
                            '成功': self._stats['completed_tasks'],
                            '失败': self._stats['failed_tasks'],
                            '记录': f"{self._stats['total_records']:,}"
                        })

                except Exception as e:
                    self.logger.error(f"任务 {task.task_id} 执行异常: {e}")
                    self._stats['failed_tasks'] += 1

                # 定期保存进度
                if (self._stats['completed_tasks'] + self._stats['failed_tasks']) % 10 == 0:
                    self.progress_manager.save_progress()

            if self.config.enable_progress:
                pbar.close()

    def _save_final_report(self):
        """保存最终报告"""
        duration = (datetime.now() - self._stats['start_time']).total_seconds()

        report = {
            'config': {
                'tick_years': self.config.tick_years,
                'minute_years': self.config.minute_years,
                'five_minute_years': self.config.five_minute_years,
                'max_workers': self.config.max_workers,
                'batch_size': self.config.batch_size
            },
            'statistics': {
                'total_tasks': self._stats['total_tasks'],
                'completed_tasks': self._stats['completed_tasks'],
                'failed_tasks': self._stats['failed_tasks'],
                'total_records': self._stats['total_records'],
                'success_rate': self._stats['completed_tasks'] / max(1, self._stats['total_tasks']),
                'duration_seconds': duration,
                'duration_formatted': str(timedelta(seconds=duration))
            },
            'progress_stats': self.progress_manager.get_statistics(),
            'end_time': datetime.now().isoformat()
        }

        # 保存报告
        report_file = Path(self.config.output_dir) / f"download_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)

        self.logger.info(f"📄 下载报告已保存: {report_file}")

        # 打印摘要
        self.logger.info("📊 下载摘要:")
        self.logger.info(f"   - 总任务: {report['statistics']['total_tasks']}")
        self.logger.info(f"   - 成功任务: {report['statistics']['completed_tasks']}")
        self.logger.info(f"   - 失败任务: {report['statistics']['failed_tasks']}")
        self.logger.info(f"   - 总记录数: {report['statistics']['total_records']:,}")
        self.logger.info(f"   - 成功率: {report['statistics']['success_rate']:.1%}")
        self.logger.info(f"   - 用时: {report['statistics']['duration_formatted']}")


def create_default_config() -> DownloadConfig:
    """创建默认配置"""
    return DownloadConfig()


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="QMT全能数据下载系统 - 历史数据全覆盖",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 下载全部数据（按默认时间范围）
  python qmt_downloader.py run-full

  # 只下载特定频率
  python qmt_downloader.py run-full --frequencies tick 1m 5m

  # 限制股票数量（测试用）
  python qmt_downloader.py run-full --limit 100

  # 自定义时间范围
  python qmt_downloader.py run-full --tick-years 2 --minute-years 5

  # 使用通用进度管理器
  python qmt_downloader.py run-full --progress-level detailed --preview-level extended

  # 简单进度模式（更快）
  python qmt_downloader.py run-full --progress-level simple --max-preview-stocks 3

  # 禁用通用进度管理器（使用传统进度条）
  python qmt_downloader.py run-full --no-universal-progress
        """
    )

    # 基本参数
    parser.add_argument('--config', type=str, help='配置文件路径')
    parser.add_argument('--output-dir', default='qmt_universal_data', help='输出目录')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default='INFO', help='日志级别')

    # 时间范围参数
    parser.add_argument('--tick-years', type=int, default=1, help='tick数据年数（默认：1年）')
    parser.add_argument('--minute-years', type=int, default=3, help='分钟数据年数（默认：3年）')
    parser.add_argument('--five-minute-years', type=int, default=3, help='5分钟数据年数（默认：3年）')

    # 并发控制参数
    parser.add_argument('--max-workers', type=int, default=4, help='最大并发线程数')
    parser.add_argument('--batch-size', type=int, default=50, help='批处理大小')
    parser.add_argument('--delay', type=float, default=0.2, help='请求间隔秒数')

    # 数据控制参数
    parser.add_argument('--frequencies', nargs='+',
                       choices=['tick', '1m', '5m', '15m', '30m', '1h', '1d'],
                       help='指定下载的数据频率')
    parser.add_argument('--limit', type=int, help='限制下载数量（测试用）')
    parser.add_argument('--symbols', nargs='+', help='指定股票代码列表')

    # 功能开关参数
    parser.add_argument('--no-validate', action='store_true', help='跳过数据质量验证')
    parser.add_argument('--no-progress', action='store_true', help='不显示进度条')

    # 通用进度管理参数
    parser.add_argument('--progress-level', choices=['simple', 'detailed'],
                       default='detailed', help='进度显示级别')
    parser.add_argument('--preview-level', choices=['basic', 'extended', 'comprehensive'],
                       default='extended', help='数据预览级别')
    parser.add_argument('--max-preview-stocks', type=int, default=10,
                       help='最大预览股票数量')
    parser.add_argument('--no-universal-progress', action='store_true',
                       help='不使用通用进度管理器（使用传统进度条）')

    # 子命令
    subparsers = parser.add_subparsers(dest='command', help='可用命令')

    # 完整下载命令
    full_parser = subparsers.add_parser('run-full', help='执行完整数据下载')

    # 将所有参数添加到子命令中
    # 基本参数
    full_parser.add_argument('--config', type=str, help='配置文件路径')
    full_parser.add_argument('--output-dir', default='qmt_universal_data', help='输出目录')
    full_parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                           default='INFO', help='日志级别')

    # 时间范围参数
    full_parser.add_argument('--tick-years', type=int, default=1, help='tick数据年数（默认：1年）')
    full_parser.add_argument('--minute-years', type=int, default=3, help='分钟数据年数（默认：3年）')
    full_parser.add_argument('--five-minute-years', type=int, default=3, help='5分钟数据年数（默认：3年）')

    # 并发控制参数
    full_parser.add_argument('--max-workers', type=int, default=4, help='最大并发线程数')
    full_parser.add_argument('--batch-size', type=int, default=50, help='批处理大小')
    full_parser.add_argument('--delay', type=float, default=0.2, help='请求间隔秒数')

    # 数据控制参数
    full_parser.add_argument('--frequencies', nargs='+',
                           choices=['tick', '1m', '5m', '15m', '30m', '1h', '1d'],
                           help='指定下载的数据频率')
    full_parser.add_argument('--limit', type=int, help='限制下载数量（测试用）')
    full_parser.add_argument('--symbols', nargs='+', help='指定股票代码列表')

    # 功能开关参数
    full_parser.add_argument('--no-validate', action='store_true', help='跳过数据质量验证')
    full_parser.add_argument('--no-progress', action='store_true', help='不显示进度条')

    # 通用进度管理参数
    full_parser.add_argument('--progress-level', choices=['simple', 'detailed'],
                           default='detailed', help='进度显示级别')
    full_parser.add_argument('--preview-level', choices=['basic', 'extended', 'comprehensive'],
                           default='extended', help='数据预览级别')
    full_parser.add_argument('--max-preview-stocks', type=int, default=10,
                           help='最大预览股票数量')
    full_parser.add_argument('--no-universal-progress', action='store_true',
                           help='不使用通用进度管理器（使用传统进度条）')

    return parser.parse_args()


def main():
    """主函数"""
    args = parse_arguments()

    # 加载配置
    if args.config and Path(args.config).exists():
        with open(args.config, 'r', encoding='utf-8') as f:
            config_dict = json.load(f)
        config = DownloadConfig(**config_dict)
    else:
        config = create_default_config()

    # 应用命令行参数
    config.tick_years = args.tick_years
    config.minute_years = args.minute_years
    config.five_minute_years = args.five_minute_years
    config.max_workers = args.max_workers
    config.batch_size = args.batch_size
    config.delay_between_requests = args.delay
    config.output_dir = args.output_dir
    config.log_level = args.log_level
    config.validate_data = not args.no_validate
    config.enable_progress = not args.no_progress

    # 应用通用进度管理参数
    config.use_universal_progress = not args.no_universal_progress
    config.progress_level = getattr(args, 'progress_level', 'detailed')
    config.preview_level = getattr(args, 'preview_level', 'extended')
    config.max_preview_stocks = getattr(args, 'max_preview_stocks', 10)
    config.show_performance_stats = True

    # 创建下载器
    downloader = QMTUniversalDownloader(config)

    try:
        if args.command == 'run-full':
            # 执行完整下载
            frequencies = args.frequencies
            symbols = args.symbols

            # 如果限制了数量，获取部分股票进行测试
            if args.limit:
                all_symbols = downloader.get_all_symbols()
                symbols = all_symbols[:args.limit]

            downloader.run_full_download(frequencies=frequencies, symbols=symbols)
        else:
            print("❌ 请指定有效的命令")
            print("使用 --help 查看帮助信息")

    except KeyboardInterrupt:
        downloader.logger.info("⚠️ 用户中断下载")
    except Exception as e:
        downloader.logger.error(f"❌ 下载失败: {e}")
        raise
    finally:
        downloader.logger.info("📝 程序结束")


if __name__ == "__main__":
    main()