#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare优化全能数据下载器
=========================

基于现有下载器架构，整合akshare所有数据接口的优化版本。
支持多频率数据下载策略：1m、5m下载3年历史，其他频率下载全部历史。

特性：
- 兼容现有下载器架构
- 完整的akshare接口支持
- 智能频率分类和下载策略
- 高效并发下载和错误重试
- Qlib标准数据格式
- 实时监控和详细报告

作者: Claude Code AI Assistant
版本: v2.0 (优化版)
更新时间: 2025-12-11
"""

import os
import sys
import json
import time
import asyncio
import argparse
import logging
import warnings
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any, Union
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict

import pandas as pd
import numpy as np
from tqdm import tqdm
import akshare as ak

# 禁用警告
warnings.filterwarnings("ignore")

# 添加qlib路径
sys.path.append(str(Path(__file__).parent.parent.parent))

# 导入配置管理器
try:
    from ..config_manager import ConfigManager, get_config_manager
    CONFIG_MANAGER_AVAILABLE = True
except ImportError:
    try:
        from config_manager import ConfigManager, get_config_manager
        CONFIG_MANAGER_AVAILABLE = True
    except ImportError:
        CONFIG_MANAGER_AVAILABLE = False
        print("⚠️ 配置管理器不可用，使用默认配置")

try:
    import qlib
    from qlib.constant import REG_CN
    from qlib.data import D
except ImportError:
    print("⚠️  qlib未安装，某些功能可能受限")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('akshare_downloader.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class AKShareConfig:
    """AKShare下载配置"""
    # 基础配置
    max_workers: int = 8
    retry_times: int = 3
    retry_delay: int = 2
    timeout: int = 30
    request_delay: float = 0.5  # 请求间隔

    # 数据策略
    high_freq_periods: List[str] = None
    high_freq_years: int = 3
    low_freq_all_history: bool = True
    min_history_years: int = 5  # 最低历史年数

    # 存储配置
    data_dir: str = "E:/Database/.qlib/akshare_optimized_data"
    save_format: str = "csv"  # csv, parquet (默认为CSV)
    compress_data: bool = True
    backup_enabled: bool = True

    # 质量控制
    enable_quality_check: bool = True
    min_data_rows: int = 10
    max_null_ratio: float = 0.15
    enable_data_validation: bool = True

    # 监控配置
    enable_progress_bar: bool = True
    enable_detailed_logging: bool = True
    generate_report: bool = True

    def __post_init__(self):
        if self.high_freq_periods is None:
            self.high_freq_periods = ["1m", "5m", "15m", "30m", "60m"]


class AKShareInterface:
    """AKShare接口定义"""

    def __init__(self, name: str, ak_func: callable, category: str,
                 frequency: str = None, description: str = "",
                 required_params: List[str] = None, optional_params: Dict[str, Any] = None,
                 data_years: int = None):
        self.name = name
        self.ak_func = ak_func
        self.category = category
        self.frequency = frequency
        self.description = description
        self.required_params = required_params or []
        self.optional_params = optional_params or {}
        self.data_years = data_years


class AKShareDataSource:
    """AKShare数据源管理"""

    def __init__(self):
        self.interfaces = {}
        self.categories = {}
        self.interface_mapping = self._get_interface_mapping()
        self._register_interfaces()

    def _get_interface_mapping(self) -> Dict[str, str]:
        """获取AKShare接口映射"""
        if CONFIG_MANAGER_AVAILABLE:
            config_manager = get_config_manager()
            return config_manager.get_akshare_interface_mapping()
        else:
            # 默认映射
            return {
                'stock_zh_a_hist_min': 'stock_zh_a_hist_min_em',
                'stock_zh_a_spot': 'stock_zh_a_spot_em',
                'fund_etf_hist': 'fund_etf_hist_em',
                'fund_etf_spot': 'fund_etf_spot_em',
                'future_zh_spot': 'future_zh_spot_em',
            }

    def _get_valid_function(self, interface_name: str):
        """获取有效的AKShare函数"""
        actual_name = self.interface_mapping.get(interface_name, interface_name)

        # 如果映射为None，说明接口已被废弃
        if actual_name is None:
            logger.warning(f"AKShare接口已废弃: {interface_name}")
            return None, None

        # 首先尝试映射后的名称
        if hasattr(ak, actual_name):
            return getattr(ak, actual_name), actual_name

        # 然后尝试原始名称
        if hasattr(ak, interface_name):
            return getattr(ak, interface_name), interface_name

        # 都不可用，返回None
        logger.error(f"AKShare接口不可用: {interface_name} -> {actual_name}")
        return None, None

    def _register_interfaces(self):
        """注册所有AKShare接口"""

        # 股票数据接口
        stock_interfaces = {}

        # A股历史行情
        hist_func, hist_actual_name = self._get_valid_function("stock_zh_a_hist")
        if hist_func:
            stock_interfaces["stock_zh_a_hist"] = AKShareInterface(
                name="stock_zh_a_hist",
                ak_func=hist_func,
                category="A股日线",
                frequency="daily",
                description="A股历史行情数据",
                required_params=["symbol"],
                optional_params={"period": "daily", "adjust": "qfq"},
                data_years=None
            )

        # A股分钟线
        min_func, min_actual_name = self._get_valid_function("stock_zh_a_hist_min")
        if min_func:
            stock_interfaces["stock_zh_a_hist_min"] = AKShareInterface(
                name="stock_zh_a_hist_min",
                ak_func=min_func,
                category="A股分钟线",
                frequency="1m",
                description="A股分钟级行情数据",
                required_params=["symbol"],
                optional_params={"period": "1", "adjust": "qfq"},
                data_years=3
            )

        # A股实时行情
        spot_func, spot_actual_name = self._get_valid_function("stock_zh_a_spot")
        if spot_func:
            stock_interfaces["stock_zh_a_spot"] = AKShareInterface(
                name="stock_zh_a_spot",
                ak_func=spot_func,
                category="A股实时",
                frequency="realtime",
                description="A股实时行情数据",
                required_params=[],
                optional_params={},
                data_years=0
            )

        # A股后复权日线
        daily_func, daily_actual_name = self._get_valid_function("stock_zh_a_daily")
        if daily_func:
            stock_interfaces["stock_zh_a_daily"] = AKShareInterface(
                name="stock_zh_a_daily",
                ak_func=daily_func,
                category="A股日线复权",
                frequency="daily",
                description="A股日线数据(后复权)",
                required_params=["symbol"],
                optional_params={},
                data_years=None
            )

        # A股前复权日线
        daily_qfq_func, daily_qfq_actual_name = self._get_valid_function("stock_zh_a_daily_qfq")
        if daily_qfq_func:
            stock_interfaces["stock_zh_a_daily_qfq"] = AKShareInterface(
                name="stock_zh_a_daily_qfq",
                ak_func=daily_qfq_func,
                category="A股日线前复权",
                frequency="daily",
                description="A股日线数据(前复权)",
                required_params=["symbol"],
                optional_params={},
                data_years=None
            )

        # 港股数据
        hk_hist_func, hk_hist_actual_name = self._get_valid_function("stock_hk_hist")
        if hk_hist_func:
            stock_interfaces["stock_hk_hist"] = AKShareInterface(
                name="stock_hk_hist",
                ak_func=hk_hist_func,
                category="港股历史",
                frequency="daily",
                description="港股历史行情数据",
                required_params=["symbol"],
                optional_params={"period": "daily", "adjust": "qfq"},
                data_years=None
            )

        # 美股数据
        us_hist_func, us_hist_actual_name = self._get_valid_function("stock_us_hist")
        if us_hist_func:
            stock_interfaces["stock_us_hist"] = AKShareInterface(
                name="stock_us_hist",
                ak_func=us_hist_func,
                category="美股历史",
                frequency="daily",
                description="美股历史行情数据",
                required_params=["symbol"],
                optional_params={"period": "daily", "adjust": "qfq"},
                data_years=None
            )

        # A股分钟数据（多个频率）
        hist_min_em_func, hist_min_em_actual_name = self._get_valid_function("stock_zh_a_hist_min_em")
        if hist_min_em_func:
            stock_interfaces["stock_zh_a_hist_min_em"] = AKShareInterface(
                name="stock_zh_a_hist_min_em",
                ak_func=hist_min_em_func,
                category="A股分钟线",
                frequency="1m",
                description="东方财富A股分钟数据",
                required_params=["symbol"],
                optional_params={"period": "1", "adjust": "qfq"},
                data_years=3
            )

        # 注册股票接口
        for name, interface in stock_interfaces.items():
            self.interfaces[name] = interface

        self.categories["股票数据"] = list(stock_interfaces.keys())

        # 期货数据接口 - 使用动态映射
        from config_manager import get_config_manager
        config_manager = get_config_manager()

        # 获取期货相关的动态函数
        future_spot_func, future_spot_name = self._get_valid_function("future_zh_spot")
        future_hist_func, future_hist_name = self._get_valid_function("future_zh_hist")
        cffex_hist_func, cffex_hist_name = self._get_valid_function("global_cffex_hist")

        future_interfaces = {}

        if future_spot_func:
            future_interfaces["future_zh_spot"] = AKShareInterface(
                name="future_zh_spot",
                ak_func=future_spot_func,
                category="期货实时",
                frequency="realtime",
                description="国内期货实时行情"
            )

        if future_hist_func:
            future_interfaces["future_zh_hist"] = AKShareInterface(
                name="future_zh_hist",
                ak_func=future_hist_func,
                category="期货历史",
                frequency="daily",
                description="国内期货历史数据",
                required_params=["symbol"],
                data_years=None
            )

        if cffex_hist_func:
            future_interfaces["global_cffex_hist"] = AKShareInterface(
                name="global_cffex_hist",
                ak_func=cffex_hist_func,
                category="国际期货",
                frequency="daily",
                description="国际期货历史数据",
                required_params=["symbol"],
                data_years=None
            )

        for name, interface in future_interfaces.items():
            self.interfaces[name] = interface

        self.categories["期货数据"] = list(future_interfaces.keys())

        # 基金数据接口
        fund_interfaces = {
            "fund_etf_spot": AKShareInterface(
                name="fund_etf_spot",
                ak_func=ak.fund_etf_spot,
                category="ETF实时",
                frequency="realtime",
                description="ETF基金实时数据"
            ),

            "fund_etf_hist": AKShareInterface(
                name="fund_etf_hist",
                ak_func=ak.fund_etf_hist,
                category="ETF历史",
                frequency="daily",
                description="ETF基金历史数据",
                required_params=["symbol"],
                data_years=None
            ),

            "fund_open_fund_info": AKShareInterface(
                name="fund_open_fund_info",
                ak_func=ak.fund_open_fund_info,
                category="开放基金",
                frequency="daily",
                description="开放基金信息",
                required_params=["fund"],
                data_years=None
            )
        }

        for name, interface in fund_interfaces.items():
            self.interfaces[name] = interface

        self.categories["基金数据"] = list(fund_interfaces.keys())

        # 指数数据接口
        index_interfaces = {
            "stock_zh_index_daily": AKShareInterface(
                name="stock_zh_index_daily",
                ak_func=ak.stock_zh_index_daily,
                category="指数日线",
                frequency="daily",
                description="指数日线数据",
                required_params=["symbol"],
                data_years=None
            ),

            "stock_zh_index_daily_em": AKShareInterface(
                name="stock_zh_index_daily_em",
                ak_func=ak.stock_zh_index_daily_em,
                category="指数日线",
                frequency="daily",
                description="东方财富指数日线数据",
                required_params=["symbol"],
                data_years=None
            )
        }

        for name, interface in index_interfaces.items():
            self.interfaces[name] = interface

        self.categories["指数数据"] = list(index_interfaces.keys())

        # 宏观数据接口
        macro_interfaces = {
            "macro_china_gdp": AKShareInterface(
                name="macro_china_gdp",
                ak_func=ak.macro_china_gdp,
                category="宏观经济",
                frequency="quarterly",
                description="中国GDP数据"
            ),

            "macro_china_cpi": AKShareInterface(
                name="macro_china_cpi",
                ak_func=ak.macro_china_cpi,
                category="宏观经济",
                frequency="monthly",
                description="中国CPI数据"
            ),

            "macro_china_ppi": AKShareInterface(
                name="macro_china_ppi",
                ak_func=ak.macro_china_ppi,
                category="宏观经济",
                frequency="monthly",
                description="中国PPI数据"
            ),

            "macro_china_pmi": AKShareInterface(
                name="macro_china_pmi",
                ak_func=ak.macro_china_pmi,
                category="宏观经济",
                frequency="monthly",
                description="中国PMI数据"
            ),

            "bond_zh_us_rate": AKShareInterface(
                name="bond_zh_us_rate",
                ak_func=ak.bond_zh_us_rate,
                category="债券数据",
                frequency="daily",
                description="美国国债收益率"
            ),

            "bond_zh_hs_rate": AKShareInterface(
                name="bond_zh_hs_rate",
                ak_func=ak.bond_zh_hs_rate,
                category="债券数据",
                frequency="daily",
                description="中国国债收益率"
            )
        }

        for name, interface in macro_interfaces.items():
            self.interfaces[name] = interface

        self.categories["宏观债券"] = list(macro_interfaces.keys())

        # 板块数据接口
        sector_interfaces = {
            "stock_board_concept_name_em": AKShareInterface(
                name="stock_board_concept_name_em",
                ak_func=ak.stock_board_concept_name_em,
                category="板块概念",
                frequency="realtime",
                description="概念板块列表"
            ),

            "stock_board_industry_name_em": AKShareInterface(
                name="stock_board_industry_name_em",
                ak_func=ak.stock_board_industry_name_em,
                category="板块行业",
                frequency="realtime",
                description="行业板块列表"
            )
        }

        for name, interface in sector_interfaces.items():
            self.interfaces[name] = interface

        self.categories["板块数据"] = list(sector_interfaces.keys())

        logger.info(f"AKShare数据接口注册完成，共 {len(self.interfaces)} 个接口")

    def get_interface(self, name: str) -> Optional[AKShareInterface]:
        """获取指定接口"""
        return self.interfaces.get(name)

    def get_interfaces_by_category(self, category: str) -> List[AKShareInterface]:
        """获取指定分类的接口"""
        names = self.categories.get(category, [])
        return [self.interfaces[name] for name in names if name in self.interfaces]

    def get_high_freq_interfaces(self) -> List[AKShareInterface]:
        """获取高频数据接口"""
        return [iface for iface in self.interfaces.values()
                if iface.frequency in ["1m", "5m", "15m", "30m", "60m"]]

    def get_all_categories(self) -> Dict[str, List[str]]:
        """获取所有分类"""
        return self.categories


class DataValidator:
    """数据验证器"""

    @staticmethod
    def validate_dataframe(df: pd.DataFrame, interface: AKShareInterface,
                          config: AKShareConfig) -> Tuple[bool, str]:
        """验证数据质量"""
        if df is None or df.empty:
            return False, "数据为空"

        # 检查最小行数
        if len(df) < config.min_data_rows:
            return False, f"数据行数 {len(df)} 少于最小要求 {config.min_data_rows}"

        # 检查空值比例
        null_ratio = df.isnull().sum().sum() / (len(df) * len(df.columns))
        if null_ratio > config.max_null_ratio:
            return False, f"空值比例 {null_ratio:.2%} 超过阈值 {config.max_null_ratio:.2%}"

        # 检查重复数据
        duplicate_ratio = df.duplicated().sum() / len(df)
        if duplicate_ratio > 0.2:
            return False, f"重复数据比例 {duplicate_ratio:.2%} 过高"

        # 检查价格数据逻辑（如果是行情数据）
        price_columns = ['open', 'high', 'low', 'close', '收盘', '开盘', '最高', '最低']
        available_price_cols = [col for col in price_columns if col in df.columns]

        if available_price_cols:
            # 基本价格逻辑检查
            for col in available_price_cols:
                if (df[col] <= 0).any():
                    return False, f"{col} 列存在非正值"

            # 如果有多列价格数据，检查逻辑关系
            if len(available_price_cols) >= 4:
                try:
                    # 尝试识别标准列名
                    if 'open' in df.columns and 'high' in df.columns and 'low' in df.columns and 'close' in df.columns:
                        if (df['high'] < df['low']).any():
                            return False, "最高价小于最低价"
                        if (df['high'] < df['open']).any() or (df['high'] < df['close']).any():
                            return False, "最高价小于开盘价或收盘价"
                        if (df['low'] > df['open']).any() or (df['low'] > df['close']).any():
                            return False, "最低价大于开盘价或收盘价"
                except:
                    pass  # 如果数据类型问题，跳过检查

        return True, "验证通过"

    @staticmethod
    def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
        """标准化列名"""
        if df.empty:
            return df

        # 列名映射
        column_mapping = {
            '日期': 'date',
            '股票代码': 'symbol',
            '代码': 'symbol',
            '名称': 'name',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume',
            '成交额': 'amount',
            '涨跌幅': 'change_pct',
            '涨跌额': 'change_amount',
            '振幅': 'amplitude',
            '换手率': 'turnover'
        }

        # 应用映射
        df = df.rename(columns=column_mapping)

        # 统一日期列
        date_columns = ['date', '日期', 'time', '时间', 'trade_date']
        for date_col in date_columns:
            if date_col in df.columns:
                df['date'] = pd.to_datetime(df[date_col])
                if date_col != 'date':
                    df = df.drop(columns=[date_col])
                break

        return df


class AKShareOptimizedDownloader:
    """AKShare优化下载器"""

    def __init__(self, config: AKShareConfig = None):
        # 集成配置管理器
        if CONFIG_MANAGER_AVAILABLE and config is None:
            self.config_manager = get_config_manager()
            # 从配置管理器创建配置
            config = AKShareConfig(
                data_dir=str(self.config_manager.get_data_dir() / "akshare"),
                max_workers=self.config_manager.get_int('AKSHARE_MAX_WORKERS', 8),
                request_delay=self.config_manager.get_float('AKSHARE_REQUEST_DELAY', 0.5),
                save_format=self.config_manager.get_save_format(),  # 默认CSV
                high_freq_years=self.config_manager.get_int('AKSHARE_HIGH_FREQ_YEARS', 3),
                enable_quality_check=self.config_manager.get_bool('ENABLE_QUALITY_CHECK', True)
            )
        else:
            self.config_manager = None
            config = config or AKShareConfig()

        self.config = config
        self.data_source = AKShareDataSource()
        self.validator = DataValidator()

        # 创建目录结构
        self.setup_directories()

        # 统计信息
        self.stats = {
            "total_requests": 0,
            "successful_downloads": 0,
            "failed_downloads": 0,
            "data_files_created": 0,
            "total_data_size_mb": 0,
            "start_time": None,
            "end_time": None
        }

    def setup_directories(self):
        """设置目录结构"""
        self.data_dir = Path(self.config.data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 创建分类目录
        for category in self.data_source.get_all_categories().keys():
            category_dir = self.data_dir / category
            category_dir.mkdir(exist_ok=True)

            # 为股票数据创建频率子目录
            if category == "股票数据":
                for freq in ['daily', '1m', '5m', '15m', '30m', '60m', 'weekly', 'monthly']:
                    (category_dir / freq).mkdir(exist_ok=True)

        # 创建其他目录
        (self.data_dir / "reports").mkdir(exist_ok=True)
        (self.data_dir / "logs").mkdir(exist_ok=True)

        logger.info(f"数据目录结构创建完成: {self.data_dir}")

    def get_stock_list(self) -> List[str]:
        """获取A股股票列表"""
        try:
            # 从东方财富获取股票列表
            stock_list = ak.stock_zh_a_spot_em()
            stocks = stock_list['代码'].tolist()
            logger.info(f"获取到A股股票列表: {len(stocks)} 只")
            return stocks
        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            return []

    def download_interface_data(self, interface_name: str, **kwargs) -> Optional[pd.DataFrame]:
        """下载单个接口数据"""
        interface = self.data_source.get_interface(interface_name)
        if not interface:
            logger.error(f"接口不存在: {interface_name}")
            return None

        # 确定下载参数
        params = {**interface.optional_params, **kwargs}

        # 添加日期范围参数
        if interface.data_years:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=interface.data_years * 365)

            # 尝试添加日期参数
            date_param_names = ['start_date', 'start', 'from_date', 'begin_date']
            for param_name in date_param_names:
                if param_name not in params:
                    params[param_name] = start_date.strftime('%Y%m%d')
                    break

            date_param_names = ['end_date', 'end', 'to_date', 'finish_date']
            for param_name in date_param_names:
                if param_name not in params:
                    params[param_name] = end_date.strftime('%Y%m%d')
                    break

        # 重试下载
        for attempt in range(self.config.retry_times):
            try:
                logger.debug(f"下载 {interface_name} (尝试 {attempt + 1}/{self.config.retry_times})")

                # 检查必需参数
                missing_params = [p for p in interface.required_params if p not in params]
                if missing_params:
                    logger.warning(f"{interface_name} 缺少必需参数: {missing_params}")
                    return None

                # 执行下载
                df = interface.ak_func(**params)

                if df is None or df.empty:
                    logger.warning(f"{interface_name} 返回空数据")
                    return None

                logger.success(f"成功下载 {interface_name}: {len(df)} 行数据")
                return df

            except Exception as e:
                logger.error(f"下载 {interface_name} 失败 (尝试 {attempt + 1}): {str(e)}")
                if attempt < self.config.retry_times - 1:
                    time.sleep(self.config.retry_delay * (2 ** attempt))  # 指数退避

        return None

    def save_dataframe(self, df: pd.DataFrame, interface: AKShareInterface,
                       symbol: str = None) -> Optional[str]:
        """保存DataFrame到文件"""
        if df.empty:
            return None

        try:
            # 标准化数据
            df = self.validator.standardize_columns(df)

            # 构建文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            if symbol:
                safe_symbol = symbol.replace('.', '_').replace('*', '_')
                filename = f"{interface.name}_{safe_symbol}_{timestamp}.{self.config.save_format}"
            else:
                filename = f"{interface.name}_{timestamp}.{self.config.save_format}"

            # 确定保存目录
            if interface.category == "股票数据" and interface.frequency:
                if interface.frequency in ["1m", "5m", "15m", "30m", "60m"]:
                    save_dir = self.data_dir / interface.category / interface.frequency
                elif interface.frequency == "daily":
                    save_dir = self.data_dir / interface.category / "daily"
                else:
                    save_dir = self.data_dir / interface.category
            else:
                save_dir = self.data_dir / interface.category

            file_path = save_dir / filename

            # 保存文件
            if self.config.save_format == "csv":
                df.to_csv(file_path, index=False, encoding='utf-8-sig')
            elif self.config.save_format == "parquet":
                df.to_parquet(file_path, index=False)

            # 更新统计
            file_size_mb = file_path.stat().st_size / (1024 * 1024)
            self.stats["data_files_created"] += 1
            self.stats["total_data_size_mb"] += file_size_mb

            logger.debug(f"数据已保存: {file_path} ({file_size_mb:.2f} MB)")
            return str(file_path)

        except Exception as e:
            logger.error(f"保存数据失败: {e}")
            return None

    def download_category(self, category: str, symbols: List[str] = None,
                         limit: int = None) -> Dict[str, Any]:
        """下载指定分类的数据"""
        interfaces = self.data_source.get_interfaces_by_category(category)
        if not interfaces:
            logger.warning(f"分类 {category} 没有接口")
            return {}

        if limit:
            interfaces = interfaces[:limit]

        logger.info(f"开始下载分类 {category} 的数据，共 {len(interfaces)} 个接口")

        results = {}
        successful_count = 0

        # 使用线程池并发下载
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            future_to_interface = {}

            for interface in interfaces:
                # 股票数据需要为每个股票下载
                if category == "股票数据" and symbols:
                    for symbol in symbols[:5]:  # 限制股票数量避免过多请求
                        future = executor.submit(
                            self._download_stock_data, interface, symbol
                        )
                        future_to_interface[future] = (interface, symbol)
                else:
                    # 其他数据直接下载
                    future = executor.submit(self.download_interface_data, interface.name)
                    future_to_interface[future] = (interface, None)

            # 处理结果
            with tqdm(total=len(future_to_interface),
                     desc=f"下载{category}",
                     disable=not self.config.enable_progress_bar) as pbar:

                for future in as_completed(future_to_interface):
                    interface, symbol = future_to_interface[future]
                    key = f"{interface.name}_{symbol}" if symbol else interface.name

                    try:
                        self.stats["total_requests"] += 1
                        df = future.result()

                        if df is not None:
                            # 数据质量检查
                            is_valid, msg = self.validator.validate_dataframe(
                                df, interface, self.config
                            )

                            if is_valid:
                                # 保存数据
                                file_path = self.save_dataframe(df, interface, symbol)
                                results[key] = {
                                    "status": "success",
                                    "rows": len(df),
                                    "file_path": file_path,
                                    "validation": msg
                                }
                                successful_count += 1
                                self.stats["successful_downloads"] += 1
                            else:
                                results[key] = {
                                    "status": "failed_validation",
                                    "message": msg,
                                    "rows": len(df)
                                }
                                self.stats["failed_downloads"] += 1
                        else:
                            results[key] = {
                                "status": "failed_download",
                                "message": "下载失败或数据为空"
                            }
                            self.stats["failed_downloads"] += 1

                    except Exception as e:
                        results[key] = {
                            "status": "error",
                            "message": str(e)
                        }
                        self.stats["failed_downloads"] += 1

                    pbar.update(1)

                    # 请求间隔控制
                    time.sleep(self.config.request_delay)

        logger.info(f"分类 {category} 下载完成: 成功 {successful_count}, 失败 {len(results) - successful_count}")
        return results

    def _download_stock_data(self, interface: AKShareInterface, symbol: str) -> Optional[pd.DataFrame]:
        """下载单只股票数据"""
        return self.download_interface_data(interface.name, symbol=symbol)

    def download_all_categories(self, symbols: List[str] = None,
                               categories: List[str] = None) -> Dict[str, Any]:
        """下载所有分类数据"""
        if categories is None:
            categories = list(self.data_source.get_all_categories().keys())

        logger.info(f"开始下载所有分类数据: {categories}")
        self.stats["start_time"] = datetime.now()

        all_results = {}

        for category in categories:
            try:
                results = self.download_category(category, symbols)
                all_results[category] = results

                # 分类间延迟
                time.sleep(1)

            except Exception as e:
                logger.error(f"下载分类 {category} 失败: {e}")
                all_results[category] = {"error": str(e)}

        self.stats["end_time"] = datetime.now()
        return all_results

    def download_high_frequency_data(self, symbols: List[str], years: int = None) -> Dict[str, Any]:
        """下载高频数据（1m、5m等）"""
        if years is None:
            years = self.config.high_freq_years

        high_freq_interfaces = self.data_source.get_high_freq_interfaces()

        logger.info(f"开始下载高频数据，时间跨度: {years} 年")

        results = {}
        with ThreadPoolExecutor(max_workers=min(self.config.max_workers, 4)) as executor:
            future_to_interface = {}

            for interface in high_freq_interfaces:
                for symbol in symbols[:10]:  # 限制数量
                    future = executor.submit(
                        self.download_interface_data,
                        interface.name,
                        symbol=symbol
                    )
                    future_to_interface[future] = (interface, symbol)

            for future in as_completed(future_to_interface):
                interface, symbol = future_to_interface[future]
                try:
                    df = future.result()
                    key = f"{interface.name}_{symbol}"

                    if df is not None:
                        file_path = self.save_dataframe(df, interface, symbol)
                        results[key] = {
                            "status": "success",
                            "rows": len(df),
                            "file_path": file_path
                        }
                    else:
                        results[key] = {"status": "failed"}

                except Exception as e:
                    key = f"{interface.name}_{symbol}"
                    results[key] = {"status": "error", "message": str(e)}

        return results

    def generate_comprehensive_report(self, results: Dict[str, Any]) -> str:
        """生成综合下载报告"""
        try:
            report_data = {
                "download_summary": {
                    "start_time": self.stats["start_time"].isoformat() if self.stats["start_time"] else None,
                    "end_time": self.stats["end_time"].isoformat() if self.stats["end_time"] else None,
                    "duration_minutes": (
                        (self.stats["end_time"] - self.stats["start_time"]).total_seconds() / 60
                        if self.stats["start_time"] and self.stats["end_time"] else 0
                    ),
                    "config": asdict(self.config)
                },
                "statistics": {
                    **self.stats,
                    "success_rate": (
                        self.stats["successful_downloads"] / self.stats["total_requests"] * 100
                        if self.stats["total_requests"] > 0 else 0
                    )
                },
                "category_results": {},
                "data_source_info": {
                    "total_interfaces": len(self.data_source.interfaces),
                    "categories": self.data_source.get_all_categories()
                }
            }

            # 分类统计
            for category, category_results in results.items():
                if isinstance(category_results, dict) and "error" not in category_results:
                    successful = sum(1 for r in category_results.values() if r.get("status") == "success")
                    total = len(category_results)
                    report_data["category_results"][category] = {
                        "total": total,
                        "successful": successful,
                        "success_rate": successful / total * 100 if total > 0 else 0
                    }

            # 保存报告
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_path = self.data_dir / "reports" / f"akshare_download_report_{timestamp}.json"

            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, ensure_ascii=False, indent=2)

            logger.info(f"综合报告已保存: {report_path}")
            return str(report_path)

        except Exception as e:
            logger.error(f"生成报告失败: {e}")
            return ""

    def print_summary(self):
        """打印下载摘要"""
        if not self.stats["start_time"] or not self.stats["end_time"]:
            return

        duration = (self.stats["end_time"] - self.stats["start_time"]).total_seconds() / 60
        success_rate = (
            self.stats["successful_downloads"] / self.stats["total_requests"] * 100
            if self.stats["total_requests"] > 0 else 0
        )

        print("\n" + "="*60)
        print("AKShare数据下载摘要")
        print("="*60)
        print(f"下载时间: {self.stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')} - "
              f"{self.stats['end_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"总耗时: {duration:.2f} 分钟")
        print(f"总请求数: {self.stats['total_requests']}")
        print(f"成功下载: {self.stats['successful_downloads']}")
        print(f"失败下载: {self.stats['failed_downloads']}")
        print(f"成功率: {success_rate:.2f}%")
        print(f"生成文件: {self.stats['data_files_created']}")
        print(f"数据大小: {self.stats['total_data_size_mb']:.2f} MB")
        print(f"数据目录: {self.data_dir}")
        print("="*60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='AKShare优化全能数据下载器')
    parser.add_argument('--data-dir', type=str,
                       default='E:/Database/.qlib/akshare_optimized_data',
                       help='数据存储目录')
    parser.add_argument('--categories', type=str, nargs='+',
                       help='指定下载的分类 (默认: 全部)')
    parser.add_argument('--symbols', type=str, nargs='+',
                       help='指定股票代码 (仅对股票数据有效)')
    parser.add_argument('--max-workers', type=int, default=8,
                       help='最大并发数 (默认: 8)')
    parser.add_argument('--high-freq-years', type=int, default=3,
                       help='高频数据下载年数 (默认: 3)')
    parser.add_argument('--save-format', type=str, choices=['csv', 'parquet'],
                       default='csv', help='保存格式 (默认: csv)')
    parser.add_argument('--no-quality-check', action='store_true',
                       help='禁用数据质量检查')
    parser.add_argument('--no-progress', action='store_true',
                       help='禁用进度条')
    parser.add_argument('--limit-stocks', type=int, default=50,
                       help='限制股票数量 (默认: 50)')

    args = parser.parse_args()

    # 创建配置
    config = AKShareConfig(
        data_dir=args.data_dir,
        max_workers=args.max_workers,
        high_freq_years=args.high_freq_years,
        save_format=args.save_format,
        enable_quality_check=not args.no_quality_check,
        enable_progress_bar=not args.no_progress
    )

    # 创建下载器
    downloader = AKShareOptimizedDownloader(config)

    print("AKShare优化全能数据下载器")
    print("="*60)
    print(f"数据目录: {config.data_dir}")
    print(f"并发数: {config.max_workers}")
    print(f"保存格式: {config.save_format}")
    print(f"质量控制: {'启用' if config.enable_quality_check else '禁用'}")

    try:
        # 获取股票列表
        if not args.symbols:
            logger.info("获取股票列表...")
            symbols = downloader.get_stock_list()[:args.limit_stocks]
            logger.info(f"限制下载股票数量: {len(symbols)}")
        else:
            symbols = args.symbols

        # 执行下载
        results = downloader.download_all_categories(
            symbols=symbols,
            categories=args.categories
        )

        # 生成报告
        if config.generate_report:
            downloader.generate_comprehensive_report(results)

        # 打印摘要
        downloader.print_summary()

        logger.info("🎉 AKShare数据下载任务完成！")

    except KeyboardInterrupt:
        logger.info("用户中断下载")
    except Exception as e:
        logger.error(f"下载过程出错: {e}")
        raise


if __name__ == "__main__":
    main()