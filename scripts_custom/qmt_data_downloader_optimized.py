#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT数据下载器 - 优化版本

完整的QMT数据下载解决方案，支持多周期、多市场、增量更新和数据质量控制。
包含完整的配置管理、进度监控和错误处理机制。

优化内容:
- 环境变量配置支持
- 性能优化和内存管理
- 代码结构优化
- 错误处理增强
- 类型注解完善

作者: Claude Code Assistant
创建时间: 2024-12-09
优化时间: 2024-12-09
"""

import os
import sys
import json
import hashlib
import argparse
import logging
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from contextlib import contextmanager

# 第三方导入
import pandas as pd
import numpy as np

# 统一下载工具导入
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
    UNIFIED_UTILS_AVAILABLE = True
except ImportError as e:
    print(f"警告：无法导入统一下载工具 - {e}")
    print("将使用内置的基础进度显示功能")
    UNIFIED_UTILS_AVAILABLE = False
    TQDM_AVAILABLE = False
    TABULATE_AVAILABLE = False
    PSUTIL_AVAILABLE = False

# QMT模块导入 - 按照官方规范
try:
    from xtquant import xtdata
    QMT_AVAILABLE = True
except ImportError as e:
    print(f"错误：无法导入xtquant模块 - {e}")
    print("请确保QMT客户端已启动并正确配置Python环境")
    QMT_AVAILABLE = False
    sys.exit(1)

try:
    from dotenv import load_dotenv
    # 加载项目根目录的.env文件
    env_path = Path(__file__).parent.parent / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        print(f"已加载环境配置文件: {env_path}")
    else:
        load_dotenv()  # 默认加载
        print("使用默认环境配置")
except ImportError:
    print("警告：未安装python-dotenv，将使用默认配置")


@dataclass
class QMTConnectionConfig:
    """QMT连接配置类 - 遵循QMT官方规范"""
    # 从.env文件读取的QMT配置
    session_id: int = field(default_factory=lambda: int(os.getenv('QMT_SESSION_ID', 0)))
    account_id: str = field(default_factory=lambda: os.getenv('QMT_ACCOUNT', ''))
    connection_mode: str = field(default_factory=lambda: os.getenv('QMT_CONNECTION_MODE', 'standard'))

    # QMT路径配置
    install_path: str = field(default_factory=lambda: os.getenv('QMT_INSTALL_PATH', 'D:\\国金QMT交易端模拟'))
    userdata_path: str = field(default_factory=lambda: os.getenv('QMT_USERDATA_DIR', 'D:\\国金QMT交易端模拟\\userdata_mini'))
    data_path: str = field(default_factory=lambda: os.getenv('QMT_DATA_DIR', 'D:\\国金QMT交易端模拟\\userdata_mini\\datadir'))

    # 连接参数配置
    server_address: str = field(default_factory=lambda: os.getenv('QMT_SERVER_ADDRESS', '127.0.0.1'))
    server_port: int = field(default_factory=lambda: int(os.getenv('QMT_SERVER_PORT', 58610)))
    token: str = field(default_factory=lambda: os.getenv('QMT_TOKEN', ''))

    # 客户端配置
    client_id: str = field(default_factory=lambda: os.getenv('QMT_CLIENT_ID', 'python_client_001'))
    app_id: str = field(default_factory=lambda: os.getenv('QMT_APP_ID', 'python_app_001'))
    app_version: str = field(default_factory=lambda: os.getenv('QMT_APP_VERSION', '1.0.0'))

    # 连接路径列表（用于尝试连接）
    qmt_paths: List[str] = field(init=False)

    def __post_init__(self):
        """初始化后处理"""
        self.qmt_paths = [
            self.userdata_path,
            self.install_path + '\\userdata_mini',
            self.install_path + '\\userdata',
            'D:\\QMT\\userdata',
            'C:\\QMT\\userdata',
            'E:\\QMT\\userdata',
            './'
        ]

    def validate(self) -> bool:
        """验证QMT连接配置有效性"""
        if self.session_id < 0:
            raise ValueError("QMT会话ID不能为负数")
        if self.server_port <= 0:
            raise ValueError("QMT服务器端口必须大于0")
        if not self.connection_mode in ['standard', 'port', 'token']:
            raise ValueError("QMT连接模式必须是standard、port或token")
        return True

    def get_connection_params(self) -> Dict[str, Any]:
        """获取连接参数"""
        return {
            'session_id': self.session_id,
            'path': self.userdata_path if self.connection_mode == 'standard' else None,
            'server_address': self.server_address,
            'server_port': self.server_port,
            'token': self.token if self.connection_mode == 'token' else None,
            'client_id': self.client_id,
            'app_id': self.app_id,
            'app_version': self.app_version
        }


@dataclass
class DownloadConfig:
    """下载配置类"""
    # 基础配置
    data_dir: str = field(default_factory=lambda: os.getenv('DATA_DIR', 'qmt_data'))
    config_file: str = field(default_factory=lambda: os.getenv('CONFIG_FILE', 'download_config.json'))
    default_start_date: str = field(default_factory=lambda: os.getenv('DEFAULT_START_DATE', '20200101'))
    default_end_date: str = field(default_factory=lambda: os.getenv('DEFAULT_END_DATE', datetime.now().strftime('%Y%m%d')))

    # QMT连接配置
    qmt_config: QMTConnectionConfig = field(default_factory=QMTConnectionConfig)

    # 性能配置
    batch_size: int = field(default_factory=lambda: int(os.getenv('BATCH_SIZE', 50)))
    max_workers: int = field(default_factory=lambda: int(os.getenv('MAX_WORKERS', 4)))
    download_delay: float = field(default_factory=lambda: float(os.getenv('DOWNLOAD_DELAY', 0.3)))
    retry_times: int = field(default_factory=lambda: int(os.getenv('RETRY_TIMES', 3)))
    timeout: int = field(default_factory=lambda: int(os.getenv('TIMEOUT', 60)))

    # 功能开关
    enable_data_validation: bool = field(default_factory=lambda: os.getenv('ENABLE_DATA_VALIDATION', 'true').lower() == 'true')
    enable_incremental: bool = field(default_factory=lambda: os.getenv('ENABLE_INCREMENTAL', 'true').lower() == 'true')
    backup_existing: bool = field(default_factory=lambda: os.getenv('BACKUP_EXISTING', 'false').lower() == 'true')
    enable_cache: bool = field(default_factory=lambda: os.getenv('ENABLE_CACHE', 'true').lower() == 'true')

    # 缓存配置
    cache_duration: int = field(default_factory=lambda: int(os.getenv('CACHE_DURATION', 3600)))

    # 日志配置
    log_level: str = field(default_factory=lambda: os.getenv('LOG_LEVEL', 'INFO'))
    log_file: str = field(default_factory=lambda: os.getenv('LOG_FILE', 'qmt_downloader.log'))

    # 市场配置
    default_markets: List[str] = field(default_factory=lambda: os.getenv('DEFAULT_MARKETS', '沪深A股,上证A股,深证A股').split(','))
    default_periods: List[str] = field(default_factory=lambda: os.getenv('DEFAULT_PERIODS', '1d,1m,5m').split(','))

    def validate(self) -> bool:
        """验证配置有效性"""
        # 验证QMT配置
        self.qmt_config.validate()

        # 验证日期格式
        try:
            datetime.strptime(self.default_start_date, '%Y%m%d')
            datetime.strptime(self.default_end_date, '%Y%m%d')
        except ValueError:
            raise ValueError("日期格式错误，应为YYYYMMDD")

        # 验证性能参数
        if self.batch_size <= 0:
            raise ValueError("批次大小必须大于0")
        if self.max_workers <= 0:
            raise ValueError("最大工作线程数必须大于0")

        return True


@dataclass
class DownloadStats:
    """下载统计类"""
    total_stocks: int = 0
    successful_downloads: int = 0
    failed_downloads: int = 0
    skipped_downloads: int = 0
    total_data_points: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    current_progress: int = 0
    error_details: List[str] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        """计算成功率"""
        total_attempts = self.successful_downloads + self.failed_downloads
        return (self.successful_downloads / total_attempts * 100) if total_attempts > 0 else 0.0

    @property
    def duration(self) -> Optional[str]:
        """计算执行时长"""
        if self.start_time and self.end_time:
            duration = self.end_time - self.start_time
            return str(duration)
        return None


class QMTDataDownloader:
    """QMT数据下载器 - 优化版本"""

    def __init__(self, config_file: Optional[str] = None, data_dir: Optional[str] = None):
        """
        初始化QMT数据下载器

        Args:
            config_file: 配置文件路径（可选）
            data_dir: 数据存储目录（可选）
        """
        # 初始化配置
        self.env_config = DownloadConfig()

        # 覆盖参数
        if config_file:
            self.env_config.config_file = config_file
        if data_dir:
            self.env_config.data_dir = data_dir

        # 验证配置
        self.env_config.validate()

        self.data_dir = Path(self.env_config.data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 加载JSON配置文件（作为补充配置）
        self.json_config = self._load_json_config(self.env_config.config_file)

        # 合并配置：以环境变量配置为主，JSON配置为补充
        self.config = {
            # QMT配置
            'qmt_session_id': self.env_config.qmt_config.session_id,
            'qmt_account_id': self.env_config.qmt_config.account_id,

            # 下载配置
            'download_periods': self.json_config.get('download_periods', self.env_config.default_periods),
            'stock_lists': self.json_config.get('stock_lists', self.env_config.default_markets),
            'start_date': self.json_config.get('start_date', self.env_config.default_start_date),
            'end_date': self.json_config.get('end_date', self.env_config.default_end_date),

            # 性能配置
            'batch_size': self.env_config.batch_size,
            'max_workers': self.env_config.max_workers,
            'download_delay': self.env_config.download_delay,
            'retry_times': self.env_config.retry_times,
            'timeout': self.env_config.timeout,

            # 功能开关
            'enable_incremental': self.env_config.enable_incremental,
            'data_validation': self.env_config.enable_data_validation,
            'backup_existing': self.env_config.backup_existing,
            'enable_cache': self.env_config.enable_cache,

            # 其他配置
            'output_format': self.json_config.get('output_format', 'qlib'),
            'compression': self.json_config.get('compression', False),
            'cache_duration': self.env_config.cache_duration,
            'log_level': self.env_config.log_level
        }

        # 初始化统计
        self.stats = DownloadStats()
        self.stats_lock = threading.Lock()

        # 初始化统一下载工具进度管理器
        if UNIFIED_UTILS_AVAILABLE:
            try:
                # 根据配置选择进度级别
                level = 'detailed' if self.env_config.log_level.upper() == 'DEBUG' else 'normal'
                self.progress_manager = create_progress_manager(level=level)
                self.logger.info(f"已启用统一下载工具，进度级别: {level}")
            except Exception as e:
                self.logger.warning(f"统一下载工具初始化失败，将使用内置进度显示: {e}")
                self.progress_manager = None
        else:
            self.progress_manager = None

        # 初始化日志
        self._setup_logging()

        # 创建目录结构
        self._create_directory_structure()

        self.logger.info(f"QMT数据下载器初始化完成，数据目录: {self.data_dir}")

    def _setup_logging(self):
        """设置日志配置"""
        log_level = getattr(logging, self.env_config.log_level.upper(), logging.INFO)

        # 避免重复设置日志
        if not logging.getLogger().handlers:
            logging.basicConfig(
                level=log_level,
                format='%(asctime)s - %(levelname)s - [%(threadName)s] %(message)s',
                handlers=[
                    logging.FileHandler(self.env_config.log_file, encoding='utf-8'),
                    logging.StreamHandler()
                ]
            )

        self.logger = logging.getLogger(__name__)

    def _load_json_config(self, config_file: str) -> Dict[str, Any]:
        """加载配置文件"""
        default_config = {
            "download_periods": self.env_config.default_periods,
            "stock_lists": self.env_config.default_markets,
            "start_date": self.env_config.default_start_date,
            "end_date": self.env_config.default_end_date,
            "batch_size": self.env_config.batch_size,
            "enable_incremental": self.env_config.enable_incremental,
            "retry_times": self.env_config.retry_times,
            "download_delay": self.env_config.download_delay,
            "data_validation": self.env_config.enable_data_validation,
            "log_level": self.env_config.log_level,
            "output_format": "qlib",
            "compression": False,
            "backup_existing": self.env_config.backup_existing,
            "max_workers": self.env_config.max_workers,
            "timeout": self.env_config.timeout,
            "enable_cache": self.env_config.enable_cache,
            "cache_duration": self.env_config.cache_duration,
            "qmt_session_id": int(os.getenv('QMT_SESSION_ID', 0)),
            "qmt_account_id": os.getenv('QMT_ACCOUNT_ID', '')
        }

        if os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                default_config.update(user_config)
            except Exception as e:
                self.logger.warning(f"加载配置文件失败，使用默认配置: {e}")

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

    @contextmanager
    def _qmt_connection(self):
        """QMT连接上下文管理器 - 基于实际API测试结果"""
        if not QMT_AVAILABLE:
            self.logger.error("✗ QMT模块未可用")
            yield False
            return

        try:
            self.logger.info("连接QMT...")
            qmt_config = self.env_config.qmt_config

            # 尝试连接QMT - 基于测试结果，连接返回的是API客户端对象
            connected = False
            connection_result = None

            # 方法1: 无参数连接（测试中有效的方法）
            try:
                connection_result = xtdata.connect()
                # 连接成功返回IPythonApiClient对象
                if connection_result is not None and hasattr(connection_result, '__class__'):
                    connected = True
                    self.logger.info("✓ QMT连接成功 (无参数连接)")
            except Exception as e:
                self.logger.debug(f"无参数连接失败: {e}")

            # 方法2: 使用session_id（备用）
            if not connected:
                try:
                    connection_result = xtdata.connect(qmt_config.session_id)
                    if connection_result is not None:
                        connected = True
                        self.logger.info("✓ QMT连接成功 (带session_id)")
                except Exception as e:
                    self.logger.debug(f"session_id连接失败: {e}")

            # 验证连接：尝试获取股票列表
            if connected:
                try:
                    stock_list = xtdata.get_stock_list_in_sector('沪深A股')
                    if stock_list and len(stock_list) > 0:
                        self.logger.info(f"✓ QMT功能验证成功，获取到 {len(stock_list)} 只股票")
                        self.logger.info(f"会话ID: {qmt_config.session_id}")
                        yield True
                        return
                    else:
                        self.logger.warning("QMT连接成功但无法获取股票数据")
                        connected = False
                except Exception as e:
                    self.logger.warning(f"QMT功能验证失败: {e}")
                    connected = False

            # 如果所有方法都失败，记录错误信息
            self.logger.error("✗ QMT连接失败")
            self._log_connection_tips()
            yield False

        except Exception as e:
            self.logger.error(f"✗ QMT连接异常: {e}")
            self._log_connection_tips()
            yield False

    def _log_connection_tips(self):
        """记录连接提示信息"""
        self.logger.error("连接失败排查步骤：")
        self.logger.error("1. 确保QMT客户端已启动")
        self.logger.error("2. 确保QMT客户端已完成登录")
        self.logger.error("3. 检查QMT安装路径是否正确")
        self.logger.error("4. 检查Python环境是否配置正确")
        self.logger.error("5. 尝试以管理员身份运行脚本")

    def _log_data_preview(self, stock: str, period: str, df: pd.DataFrame):
        """记录数据预览 - 使用统一下载工具"""
        if df is None or df.empty:
            return

        # 优先使用统一下载工具
        if self.progress_manager:
            try:
                self.progress_manager.show_data_preview(stock, period, df, "QMT")
                return
            except Exception as e:
                self.logger.warning(f"统一下载工具数据预览失败，使用内置方法: {e}")

        # 内置数据预览作为后备方案
        # 只打印前几只股票的数据预览，避免输出过多
        if hasattr(self, '_preview_count'):
            if self._preview_count >= 3:  # 最多显示3只股票的预览
                return
        else:
            self._preview_count = 0

        self._preview_count += 1

        self.logger.info(f"\n📊 {stock} {period} 数据预览 (前5行):")
        self.logger.info("=" * 80)

        # 显示列信息
        self.logger.info(f"数据列: {list(df.columns)}")
        self.logger.info(f"数据形状: {df.shape}")
        self.logger.info("")

        # 显示前5行数据
        preview_data = df.head().to_string()
        self.logger.info(f"数据内容:\n{preview_data}")

        # 显示数据类型
        self.logger.info(f"\n数据类型:\n{df.dtypes.to_string()}")

        # 显示基本统计信息
        if len(df) > 0:
            self.logger.info(f"\n基本统计:")
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                stats = df[numeric_cols].describe().to_string()
                self.logger.info(stats)

        self.logger.info("=" * 80)
        self.logger.info("")

    def get_stock_list(self, market: str) -> List[str]:
        """
        获取股票列表

        Args:
            market: 市场名称

        Returns:
            股票代码列表
        """
        try:
            self.logger.info(f"获取{market}股票列表...")

            # 市场名称映射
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
                self.logger.warning(f"{market}股票列表为空")
                return []

            # 过滤和验证股票代码
            valid_stocks = self._filter_stock_codes(stocks)

            self.logger.info(f"✓ {market}股票列表获取成功，共{len(valid_stocks)}只")
            return valid_stocks

        except Exception as e:
            self.logger.error(f"获取{market}股票列表失败: {e}")
            return []

    def _filter_stock_codes(self, stocks: List[str]) -> List[str]:
        """过滤和标准化股票代码"""
        valid_stocks = []
        seen = set()  # 用于去重

        for stock in stocks:
            if not isinstance(stock, str) or len(stock) < 6:
                continue

            # 标准化代码格式
            if stock.endswith(('.SZ', '.SH')):
                normalized_stock = stock
            else:
                if stock.startswith('0') or stock.startswith('3'):
                    normalized_stock = f"{stock}.SZ"
                elif stock.startswith('6'):
                    normalized_stock = f"{stock}.SH"
                else:
                    continue

            # 去重
            if normalized_stock not in seen:
                valid_stocks.append(normalized_stock)
                seen.add(normalized_stock)

        return valid_stocks

    def get_existing_data_info(self, stock: str, period: str) -> Dict[str, Any]:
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
                    'data_points': 0,
                    'file_size': 0,
                    'md5': ''
                }

            # 使用更高效的文件信息获取
            file_stat = data_file.stat()
            file_size = file_stat.st_size

            # 只在需要时读取文件内容
            if file_size == 0:
                return {
                    'exists': True,
                    'last_date': None,
                    'data_points': 0,
                    'file_size': file_size,
                    'md5': ''
                }

            df = pd.read_csv(data_file, index_col=0, parse_dates=True)

            if df.empty:
                return {
                    'exists': True,
                    'last_date': None,
                    'data_points': 0,
                    'file_size': file_size,
                    'md5': self._calculate_file_md5(data_file)
                }

            last_date = df.index[-1] if len(df) > 0 else None

            return {
                'exists': True,
                'last_date': last_date.strftime('%Y%m%d') if last_date else None,
                'data_points': len(df),
                'file_size': file_size,
                'md5': self._calculate_file_md5(data_file)
            }

        except Exception as e:
            self.logger.warning(f"获取{stock} {period}已存在数据信息失败: {e}")
            return {
                'exists': False,
                'last_date': None,
                'data_points': 0,
                'file_size': 0,
                'md5': ''
            }

    def _calculate_file_md5(self, file_path: Path) -> str:
        """计算文件MD5"""
        try:
            hash_md5 = hashlib.md5()
            chunk_size = 8192  # 8KB chunks

            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(chunk_size), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return ""

    def download_stock_data(self, stock: str, period: str, start_date: str, end_date: str,
                          incremental: bool = False) -> Tuple[bool, Optional[pd.DataFrame], str]:
        """
        下载单只股票数据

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
            actual_start_date = start_date
            if incremental:
                existing_info = self.get_existing_data_info(stock, period)
                if existing_info['exists'] and existing_info['last_date']:
                    last_date = datetime.strptime(existing_info['last_date'], '%Y%m%d')
                    next_date = last_date + timedelta(days=1)
                    actual_start_date = next_date.strftime('%Y%m%d')
                    self.logger.debug(f"{stock} {period}增量更新从{actual_start_date}开始")

            # 检查日期范围
            start_dt = datetime.strptime(actual_start_date, '%Y%m%d')
            end_dt = datetime.strptime(end_date, '%Y%m%d')

            if start_dt > end_dt:
                return True, pd.DataFrame(), "数据已是最新"

            self.logger.debug(f"下载 {stock} {period}数据: {actual_start_date} - {end_date}")

            # 下载数据
            data = xtdata.get_market_data(
                stock_list=[stock],
                period=period,
                start_time=actual_start_date,
                end_time=end_date
            )

            if data and stock in data and data[stock] is not None:
                df = data[stock]

                if df.empty:
                    return True, pd.DataFrame(), "无新数据"

                # 数据验证
                if self.config.get('data_validation', True):
                    if not self._validate_stock_data(df, period):
                        return False, None, "数据验证失败"

                # 增量更新：合并已有数据
                if incremental and self._has_existing_data(stock, period):
                    df = self._merge_incremental_data(stock, period, df)

                # 打印数据预览（前5行）
                self._log_data_preview(stock, period, df)

                # 更新统一下载工具统计
                if self.progress_manager:
                    try:
                        self.progress_manager.update_stats(
                            successful=1,
                            data_points=len(df),
                            file_size=df.memory_usage(deep=True).sum()
                        )
                    except Exception as e:
                        self.logger.warning(f"统一下载工具统计更新失败: {e}")

                self.logger.debug(f"✓ {stock} {period}数据下载成功，数据量: {len(df)}")
                return True, df, ""

            else:
                # 更新统一下载工具失败统计
                if self.progress_manager:
                    try:
                        self.progress_manager.update_stats(failed=1)
                    except Exception as stats_e:
                        self.logger.warning(f"统一下载工具统计更新失败: {stats_e}")

                return False, None, "QMT数据获取失败"

        except Exception as e:
            error_msg = f"下载{stock} {period}数据异常: {e}"
            self.logger.error(error_msg)

            # 更新统一下载工具失败统计
            if self.progress_manager:
                try:
                    self.progress_manager.update_stats(failed=1)
                except Exception as stats_e:
                    self.logger.warning(f"统一下载工具统计更新失败: {stats_e}")

            return False, None, error_msg

    def _has_existing_data(self, stock: str, period: str) -> bool:
        """检查是否存在已有数据"""
        try:
            existing_info = self.get_existing_data_info(stock, period)
            return existing_info['exists'] and existing_info['data_points'] > 0
        except Exception:
            return False

    def _validate_stock_data(self, df: pd.DataFrame, period: str) -> bool:
        """
        验证股票数据 - 优化版本

        Args:
            df: 数据DataFrame
            period: 数据周期

        Returns:
            是否通过验证
        """
        try:
            # 快速基本检查
            if df.empty:
                return False

            # 检查必需列
            required_columns = ['close', 'volume']
            if period != 'tick':
                required_columns.extend(['open', 'high', 'low'])

            if not all(col in df.columns for col in required_columns):
                missing_cols = set(required_columns) - set(df.columns)
                self.logger.debug(f"缺少必需列: {missing_cols}")
                return False

            # 数据完整性检查
            if period != 'tick':
                # OHLC逻辑检查 - 优化版本
                ohlc_cols = ['open', 'high', 'low', 'close']
                if all(col in df.columns for col in ohlc_cols):
                    # 使用向量化操作提高性能
                    invalid_mask = (
                        (df['high'] < df['low']) |
                        (df['high'] < df['open']) |
                        (df['high'] < df['close']) |
                        (df['low'] > df['open']) |
                        (df['low'] > df['close'])
                    )

                    invalid_count = invalid_mask.sum()
                    if invalid_count > len(df) * 0.1:
                        self.logger.debug(f"OHLC逻辑错误过多: {invalid_count}/{len(df)}")
                        return False

            # 价格合理性检查 - 优化版本
            if 'close' in df.columns:
                close_prices = df['close'].dropna()
                if len(close_prices) == 0:
                    return False

                # 使用向量化操作
                if (close_prices <= 0).any() or (close_prices > 10000).any():
                    self.logger.debug("价格数据异常")
                    return False

            return True

        except Exception as e:
            self.logger.debug(f"数据验证失败: {e}")
            return False

    def _merge_incremental_data(self, stock: str, period: str, new_data: pd.DataFrame) -> pd.DataFrame:
        """
        合并增量数据 - 优化版本

        Args:
            stock: 股票代码
            period: 数据周期
            new_data: 新数据

        Returns:
            合并后的数据
        """
        try:
            data_file = self.data_dir / "raw_data" / period / f"{stock.replace('.', '_')}.csv"

            # 使用更高效的读取方式
            existing_data = pd.read_csv(data_file, index_col=0, parse_dates=True)

            # 使用concat的ignore_index参数提高性能
            merged_data = pd.concat([existing_data, new_data], ignore_index=False)

            # 去重并排序 - 优化版本
            merged_data = merged_data[~merged_data.index.duplicated(keep='last')]
            merged_data.sort_index(inplace=True)

            self.logger.debug(f"{stock} {period}数据合并完成: {len(existing_data)} + {len(new_data)} -> {len(merged_data)}")
            return merged_data

        except Exception as e:
            self.logger.warning(f"合并{stock} {period}增量数据失败: {e}")
            return new_data

    def save_stock_data(self, stock: str, period: str, data: pd.DataFrame) -> bool:
        """
        保存股票数据 - 优化版本

        Args:
            stock: 股票代码
            period: 数据周期
            data: 数据DataFrame

        Returns:
            是否保存成功
        """
        try:
            if data.empty:
                self.logger.debug(f"{stock} {period}数据为空，跳过保存")
                return True

            data_file = self.data_dir / "raw_data" / period / f"{stock.replace('.', '_')}.csv"

            # 备份现有文件
            if self.config.get('backup_existing', False) and data_file.exists():
                backup_file = data_file.with_suffix('.csv.bak')
                data_file.rename(backup_file)

            # 保存数据 - 优化版本
            data.to_csv(data_file, index=False, encoding='utf-8')

            self.logger.debug(f"✓ {stock} {period}数据保存成功: {data_file}")
            return True

        except Exception as e:
            self.logger.error(f"保存{stock} {period}数据失败: {e}")
            return False

    def download_batch(self, stocks: List[str], period: str, start_date: str, end_date: str,
                      incremental: bool = False) -> Dict[str, Any]:
        """
        批量下载股票数据 - 优化版本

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
            'errors': [],
            'download_time': 0,
            'start_time': time.time()
        }

        download_delay = self.config.get('download_delay', 0.3)

        for i, stock in enumerate(stocks):
            try:
                # 下载延迟
                if i > 0:  # 第一个股票不需要延迟
                    time.sleep(download_delay)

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
                    self.stats.current_progress += 1

            except Exception as e:
                batch_results['failed_downloads'] += 1
                batch_results['errors'].append(f"{stock}: {str(e)}")
                self.logger.error(f"下载{stock}数据失败: {e}")

        batch_results['download_time'] = time.time() - batch_results['start_time']
        return batch_results

    def parallel_download(self, stocks: List[str], periods: List[str], start_date: str, end_date: str) -> Dict[str, Any]:
        """
        并行下载数据 - 优化版本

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

        total_start_time = time.time()

        for period in periods:
            self.logger.info(f"开始下载{period}数据...")
            period_results = {
                'successful_downloads': 0,
                'failed_downloads': 0,
                'skipped_downloads': 0,
                'total_data_points': 0,
                'errors': [],
                'batches_completed': 0,
                'total_batches': 0,
                'download_time': 0
            }

            # 重置进度
            with self.stats_lock:
                self.stats.current_progress = 0

            # 计算总批次数
            total_batches = (len(stocks) + batch_size - 1) // batch_size
            period_results['total_batches'] = total_batches

            # 初始化统一下载工具进度条
            period_progress = None
            if self.progress_manager and TQDM_AVAILABLE:
                try:
                    period_progress = self.progress_manager.create_period_progress(
                        total_stocks=len(stocks),
                        period=period
                    )
                    self.logger.info(f"已启用{period}数据下载的实时进度条")
                except Exception as e:
                    self.logger.warning(f"统一下载工具进度条创建失败，使用内置进度显示: {e}")

            # 分批处理
            for i in range(0, len(stocks), batch_size):
                batch_stocks = stocks[i:i+batch_size]
                batch_num = i // batch_size + 1

                self.logger.info(f"处理{period}数据第{batch_num}/{total_batches}批次，股票数量: {len(batch_stocks)}")

                batch_start_time = time.time()
                batch_result = self.download_batch(
                    batch_stocks, period, start_date, end_date,
                    self.config.get('enable_incremental', False)
                )
                batch_time = time.time() - batch_start_time

                # 累加结果
                period_results['successful_downloads'] += batch_result['successful_downloads']
                period_results['failed_downloads'] += batch_result['failed_downloads']
                period_results['skipped_downloads'] += batch_result['skipped_downloads']
                period_results['total_data_points'] += batch_result['total_data_points']
                period_results['errors'].extend(batch_result['errors'])
                period_results['batches_completed'] += 1

                # 进度报告
                processed_stocks = min((batch_num) * batch_size, len(stocks))
                progress = processed_stocks / len(stocks) * 100

                # 更新统一下载工具进度条
                if period_progress:
                    try:
                        # 更新进度条
                        progress_update = {
                            'successful': period_results['successful_downloads'],
                            'failed': period_results['failed_downloads'],
                            'skipped': period_results['skipped_downloads'],
                            'speed': f"{batch_result['successful_downloads']/batch_time:.1f}只/秒" if batch_time > 0 else "0只/秒"
                        }
                        self.progress_manager.update_period_progress(
                            period_progress,
                            len(batch_stocks),
                            progress_update
                        )
                    except Exception as e:
                        self.logger.warning(f"统一下载工具进度更新失败: {e}")

                self.logger.info(f"{period}进度: {progress:.1f}% ({processed_stocks}/{len(stocks)})")

            # 关闭统一下载工具进度条
            if period_progress:
                try:
                    period_progress.close()
                except Exception as e:
                    self.logger.warning(f"统一下载工具进度条关闭失败: {e}")

            period_results['download_time'] = time.time() - total_start_time
            all_results['period_results'][period] = period_results

        # 生成汇总统计
        all_results['total_download_time'] = time.time() - total_start_time
        self._generate_summary_stats(all_results)

        return all_results

    def _generate_summary_stats(self, results: Dict[str, Any]):
        """生成汇总统计"""
        summary = {
            'total_stocks': results['download_info']['total_stocks'],
            'total_periods': len(results['download_info']['periods']),
            'overall_successful': 0,
            'overall_failed': 0,
            'overall_skipped': 0,
            'total_data_points': 0,
            'success_rate': 0.0,
            'download_duration': None,
            'performance_stats': {
                'stocks_per_second': 0,
                'data_points_per_second': 0,
                'average_batch_time': 0
            }
        }

        total_successful = 0
        total_failed = 0
        total_skipped = 0
        total_data_points = 0
        total_batch_times = []

        for period_result in results['period_results'].values():
            total_successful += period_result['successful_downloads']
            total_failed += period_result['failed_downloads']
            total_skipped += period_result['skipped_downloads']
            total_data_points += period_result['total_data_points']
            if 'download_time' in period_result:
                total_batch_times.append(period_result['download_time'])

        summary['overall_successful'] = total_successful
        summary['overall_failed'] = total_failed
        summary['overall_skipped'] = total_skipped
        summary['total_data_points'] = total_data_points

        total_attempts = total_successful + total_failed
        if total_attempts > 0:
            summary['success_rate'] = round(total_successful / total_attempts * 100, 2)

        # 性能统计
        total_download_time = results.get('total_download_time', 0)
        if total_download_time > 0:
            summary['download_duration'] = f"{total_download_time:.2f}秒"
            summary['performance_stats']['stocks_per_second'] = round(total_successful / total_download_time, 2)
            summary['performance_stats']['data_points_per_second'] = round(total_data_points / total_download_time, 2)

            if total_batch_times:
                summary['performance_stats']['average_batch_time'] = round(
                    sum(total_batch_times) / len(total_batch_times), 2
                )

        results['summary'] = summary

    def run_download(self, markets: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        运行下载任务 - 优化版本

        Args:
            markets: 市场列表，默认使用配置中的市场

        Returns:
            下载结果
        """
        if markets is None:
            markets = self.config.get('stock_lists', ['沪深A股'])

        self.logger.info("="*80)
        self.logger.info("开始QMT数据下载任务")
        self.logger.info("="*80)

        self.stats.start_time = datetime.now()

        try:
            # 1. 连接QMT
            with self._qmt_connection() as connected:
                if not connected:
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
                self.stats.total_stocks = len(all_stocks)

                self.logger.info(f"总共获取{len(all_stocks)}只股票")

                # 3. 获取时间范围
                start_date = self.config.get('start_date', '20200101')
                end_date = self.config.get('end_date', datetime.now().strftime('%Y%m%d'))
                periods = self.config.get('download_periods', ['1d'])

                self.logger.info(f"下载时间范围: {start_date} - {end_date}")
                self.logger.info(f"下载周期: {', '.join(periods)}")

                # 4. 开始下载
                results = self.parallel_download(all_stocks, periods, start_date, end_date)

                # 5. 保存下载报告
                self.stats.end_time = datetime.now()
                self._save_download_report(results)

                self.logger.info("✓ QMT数据下载任务完成！")
                return results

        except Exception as e:
            self.logger.error(f"✗ 下载任务失败: {e}")
            self.stats.end_time = datetime.now()
            raise

    def _save_download_report(self, results: Dict[str, Any]):
        """保存下载报告"""
        try:
            report = {
                'download_statistics': {
                    'total_stocks': self.stats.total_stocks,
                    'successful_downloads': self.stats.successful_downloads,
                    'failed_downloads': self.stats.failed_downloads,
                    'skipped_downloads': self.stats.skipped_downloads,
                    'total_data_points': self.stats.total_data_points,
                    'success_rate': self.stats.success_rate,
                    'start_time': self.stats.start_time.isoformat() if self.stats.start_time else None,
                    'end_time': self.stats.end_time.isoformat() if self.stats.end_time else None,
                    'duration': self.stats.duration,
                    'error_details': self.stats.error_details
                },
                'download_results': results,
                'configuration': self.config,
                'report_time': datetime.now().isoformat()
            }

            report_file = self.data_dir / "metadata" / "download_report.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2, default=str)

            self.logger.info(f"下载报告已保存: {report_file}")

        except Exception as e:
            self.logger.error(f"保存下载报告失败: {e}")


def main():
    """主函数 - 优化版本"""
    parser = argparse.ArgumentParser(
        description='QMT数据下载器 - 优化版本',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python qmt_data_downloader_optimized.py
  python qmt_data_downloader_optimized.py --config custom_config.json
  python qmt_data_downloader_optimized.py --markets "沪深A股" --periods 1d 1m
  python qmt_data_downloader_optimized.py --start-date 20240101 --end-date 20241209
        """
    )

    parser.add_argument('--config', type=str, default=None,
                       help='配置文件路径 (默认: download_config.json)')
    parser.add_argument('--data-dir', type=str, default=None,
                       help='数据存储目录 (默认: qmt_data)')
    parser.add_argument('--markets', type=str, nargs='+',
                       default=None,
                       help='股票市场列表 (默认: 使用配置文件或环境变量设置)')
    parser.add_argument('--periods', type=str, nargs='+',
                       choices=['tick', '1m', '5m', '15m', '30m', '1h', '1d'],
                       help='下载周期 (默认: 使用配置文件或环境变量设置)')
    parser.add_argument('--start-date', type=str, default=None,
                       help='开始日期 (格式: YYYYMMDD)')
    parser.add_argument('--end-date', type=str, default=None,
                       help='结束日期 (格式: YYYYMMDD)')
    parser.add_argument('--no-incremental', action='store_true',
                       help='禁用增量更新')
    parser.add_argument('--batch-size', type=int, default=None,
                       help='批次大小')
    parser.add_argument('--max-workers', type=int, default=None,
                       help='最大工作线程数')
    parser.add_argument('--log-level', type=str, choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default=None, help='日志级别')

    args = parser.parse_args()

    try:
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
        if args.batch_size:
            downloader.config['batch_size'] = args.batch_size
        if args.max_workers:
            downloader.config['max_workers'] = args.max_workers
        if args.log_level:
            downloader.config['log_level'] = args.log_level
            # 重新设置日志级别
            logging.getLogger().handlers[0].setLevel(getattr(logging, args.log_level))

        # 运行下载
        results = downloader.run_download()

        # 输出结果摘要
        summary = results.get('summary', {})
        print(f"\n" + "="*50)
        print(f"下载任务完成!")
        print(f"="*50)
        print(f"成功下载: {summary.get('overall_successful', 0)}")
        print(f"下载失败: {summary.get('overall_failed', 0)}")
        print(f"跳过下载: {summary.get('overall_skipped', 0)}")
        print(f"成功率: {summary.get('success_rate', 0):.1f}%")
        print(f"总数据点: {summary.get('total_data_points', 0):,}")

        if 'download_duration' in summary:
            print(f"执行时间: {summary['download_duration']}")

        perf_stats = summary.get('performance_stats', {})
        if perf_stats.get('stocks_per_second', 0) > 0:
            print(f"下载速度: {perf_stats['stocks_per_second']:.2f}只/秒")

        print(f"="*50)

    except KeyboardInterrupt:
        print("\n用户中断下载任务")
        sys.exit(1)
    except Exception as e:
        print(f"下载失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()