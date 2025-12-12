#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
AKShare全能数据下载系统
======================

基于akshare的所有可用数据接口的完整数据下载解决方案。
支持多频率数据下载策略：1m、5m下载3年历史数据，其他频率下载全部历史数据。

功能特性：
- 全面覆盖akshare所有数据接口
- 智能频率分类和下载策略
- 并发下载和错误重试机制
- 数据质量检查和验证
- 灵活的存储格式支持
- 实时进度监控和日志记录

作者: Claude Code AI Assistant
版本: v1.0
更新时间: 2025-12-11
"""

import os
import sys
import time
import json
import asyncio
import logging
import warnings
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
from abc import ABC, abstractmethod

import akshare as ak
import pandas as pd
import numpy as np
from tqdm import tqdm
import schedule
import yaml
from loguru import logger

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
    TQDM_AVAILABLE = False
    TABULATE_AVAILABLE = False

# 禁用警告
warnings.filterwarnings("ignore")

# 设置日志
logging.basicConfig(level=logging.INFO)
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)
logger.add(
    "logs/akshare_download_{time:YYYY-MM-DD}.log",
    rotation="1 day",
    retention="30 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG"
)


@dataclass
class DataConfig:
    """数据配置类"""
    # 下载配置
    max_workers: int = 10  # 最大并发数
    retry_times: int = 3   # 重试次数
    retry_delay: int = 5   # 重试延迟(秒)
    timeout: int = 30      # 请求超时时间(秒)

    # 频率策略配置 - 现在从ConfigManager统一时间配置获取
    high_freq_periods: List[str] = None  # 高频频率列表

    # 存储配置
    save_format: str = "parquet"  # 存储格式: csv, parquet, hdf5
    data_dir: str = "E:/Database/.qlib/akshare_data"  # 数据存储目录

    # 质量控制
    enable_quality_check: bool = True    # 启用数据质量检查
    min_data_size: int = 100             # 最小数据行数
    max_null_ratio: float = 0.1          # 最大空值比例

    def __post_init__(self):
        if self.high_freq_periods is None:
            self.high_freq_periods = ["1m", "5m", "15m", "30m", "60m"]

        # 初始化统一时间配置
        self._init_time_config()

    def _init_time_config(self):
        """初始化统一时间配置"""
        try:
            # 导入ConfigManager
            from scripts.data_collector.config_manager import ConfigManager
            config_manager = ConfigManager(load_data_config=True)
            self.time_config = config_manager.get_time_config()
        except ImportError:
            # 如果无法导入，使用默认配置
            self.time_config = {
                'minute1_years': 3,
                'minute5_years': 3,
                'daily_years': 0,
                'default_all_history': True,
                'fallback_start_year': 1990,
            }
        except Exception as e:
            logger.warning(f"加载统一时间配置失败: {e}")
            self.time_config = {
                'minute1_years': 3,
                'minute5_years': 3,
                'daily_years': 0,
                'default_all_history': True,
                'fallback_start_year': 1990,
            }


class DataInterface:
    """数据接口信息类"""

    def __init__(self, name: str, function: callable, category: str,
                 frequency: str = None, description: str = "",
                 required_params: List[str] = None, optional_params: Dict[str, Any] = None):
        self.name = name
        self.function = function
        self.category = category
        self.frequency = frequency
        self.description = description
        self.required_params = required_params or []
        self.optional_params = optional_params or {}

    def get_date_range(self, years: int = None, frequency: str = None) -> Tuple[str, str]:
        """获取日期范围 - 使用统一时间配置"""
        # 如果提供了years参数，保持向后兼容
        if years:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=years * 365)
            return start_date.strftime("%Y%m%d"), end_date.strftime("%Y%m%d")

        # 使用统一时间配置
        if frequency:
            try:
                from scripts.data_collector.config_manager import ConfigManager
                config_manager = ConfigManager(load_data_config=True)
                return config_manager.get_time_range(frequency)
            except Exception as e:
                logger.warning(f"获取统一时间配置失败: {e}")

        # 默认全部历史，从1990年开始
        return "19900101", datetime.now().strftime("%Y%m%d")


class DataSourceRegistry:
    """数据源注册表"""

    def __init__(self):
        self.interfaces = {}
        self.categories = {}
        self._register_all_interfaces()

    def _register_all_interfaces(self):
        """注册所有akshare数据接口"""
        logger.info("开始注册akshare数据接口...")

        # 股票数据接口
        self._register_stock_interfaces()

        # 期货数据接口
        self._register_future_interfaces()

        # 基金数据接口
        self._register_fund_interfaces()

        # 债券数据接口
        self._register_bond_interfaces()

        # 宏观数据接口
        self._register_macro_interfaces()

        # 新闻数据接口
        self._register_news_interfaces()

        logger.info(f"数据接口注册完成，共注册 {len(self.interfaces)} 个接口")

    def _register_stock_interfaces(self):
        """注册股票数据接口"""
        stock_interfaces = {
            # A股数据
            "stock_zh_a_hist": {
                "func": ak.stock_zh_a_hist,
                "category": "A股行情",
                "frequency": "daily",
                "description": "A股历史行情数据",
                "required_params": ["symbol"],
                "optional_params": {"period": "daily", "adjust": "qfq"}
            },
            "stock_zh_a_hist_min": {
                "func": ak.stock_zh_a_hist_min,
                "category": "A股分钟线",
                "frequency": "1m",
                "description": "A股分钟级历史行情数据",
                "required_params": ["symbol"],
                "optional_params": {"period": "1", "adjust": "qfq"}
            },
            "stock_zh_a_spot": {
                "func": ak.stock_zh_a_spot,
                "category": "A股实时",
                "frequency": "realtime",
                "description": "A股实时行情数据",
                "required_params": [],
                "optional_params": {}
            },
            "stock_zh_a_daily": {
                "func": ak.stock_zh_a_daily,
                "category": "A股日线",
                "frequency": "daily",
                "description": "A股日度行情数据（后复权）",
                "required_params": ["symbol"],
                "optional_params": {}
            },
            "stock_zh_a_factor": {
                "func": ak.stock_zh_a_factor,
                "category": "A股因子",
                "frequency": "daily",
                "description": "A股因子数据",
                "required_params": ["symbol"],
                "optional_params": {}
            },
            # 港股数据
            "stock_hk_spot": {
                "func": ak.stock_hk_spot,
                "category": "港股实时",
                "frequency": "realtime",
                "description": "港股实时行情数据",
                "required_params": [],
                "optional_params": {}
            },
            "stock_hk_hist": {
                "func": ak.stock_hk_hist,
                "category": "港股历史",
                "frequency": "daily",
                "description": "港股历史行情数据",
                "required_params": ["symbol"],
                "optional_params": {"period": "daily", "adjust": "qfq"}
            },
            # 美股数据
            "stock_us_spot": {
                "func": ak.stock_us_spot,
                "category": "美股实时",
                "frequency": "realtime",
                "description": "美股实时行情数据",
                "required_params": [],
                "optional_params": {}
            },
            "stock_us_hist": {
                "func": ak.stock_us_hist,
                "category": "美股历史",
                "frequency": "daily",
                "description": "美股历史行情数据",
                "required_params": ["symbol"],
                "optional_params": {"period": "daily", "adjust": "qfq"}
            }
        }

        for name, info in stock_interfaces.items():
            self.interfaces[name] = DataInterface(
                name=name,
                function=info["func"],
                category=info["category"],
                frequency=info["frequency"],
                description=info["description"],
                required_params=info["required_params"],
                optional_params=info["optional_params"]
            )

        self.categories["股票数据"] = list(stock_interfaces.keys())

    def _register_future_interfaces(self):
        """注册期货数据接口"""
        future_interfaces = {
            # 国内期货
            "future_zh_spot": {
                "func": ak.future_zh_spot,
                "category": "期货实时",
                "frequency": "realtime",
                "description": "国内期货实时行情",
                "required_params": [],
                "optional_params": {}
            },
            "future_zh_hist": {
                "func": ak.future_zh_hist,
                "category": "期货历史",
                "frequency": "daily",
                "description": "国内期货历史数据",
                "required_params": ["symbol"],
                "optional_params": {}
            },
            # 国际期货
            "global_cffex_hist": {
                "func": ak.global_cffex_hist,
                "category": "国际期货",
                "frequency": "daily",
                "description": "国际期货历史数据",
                "required_params": ["symbol"],
                "optional_params": {}
            }
        }

        for name, info in future_interfaces.items():
            self.interfaces[name] = DataInterface(
                name=name,
                function=info["func"],
                category=info["category"],
                frequency=info["frequency"],
                description=info["description"],
                required_params=info["required_params"],
                optional_params=info["optional_params"]
            )

        self.categories["期货数据"] = list(future_interfaces.keys())

    def _register_fund_interfaces(self):
        """注册基金数据接口"""
        fund_interfaces = {
            "fund_etf_spot": {
                "func": ak.fund_etf_spot,
                "category": "ETF实时",
                "frequency": "realtime",
                "description": "ETF基金实时数据",
                "required_params": [],
                "optional_params": {}
            },
            "fund_etf_hist": {
                "func": ak.fund_etf_hist,
                "category": "ETF历史",
                "frequency": "daily",
                "description": "ETF基金历史数据",
                "required_params": ["symbol"],
                "optional_params": {}
            },
            "fund_open_fund_info": {
                "func": ak.fund_open_fund_info,
                "category": "开放基金",
                "frequency": "daily",
                "description": "开放基金信息",
                "required_params": ["fund"],
                "optional_params": {}
            }
        }

        for name, info in fund_interfaces.items():
            self.interfaces[name] = DataInterface(
                name=name,
                function=info["func"],
                category=info["category"],
                frequency=info["frequency"],
                description=info["description"],
                required_params=info["required_params"],
                optional_params=info["optional_params"]
            )

        self.categories["基金数据"] = list(fund_interfaces.keys())

    def _register_bond_interfaces(self):
        """注册债券数据接口"""
        bond_interfaces = {
            "bond_zh_us_rate": {
                "func": ak.bond_zh_us_rate,
                "category": "美债收益率",
                "frequency": "daily",
                "description": "美国国债收益率",
                "required_params": [],
                "optional_params": {}
            },
            "bond_zh_hs_rate": {
                "func": ak.bond_zh_hs_rate,
                "category": "国债收益率",
                "frequency": "daily",
                "description": "中国国债收益率",
                "required_params": [],
                "optional_params": {}
            }
        }

        for name, info in bond_interfaces.items():
            self.interfaces[name] = DataInterface(
                name=name,
                function=info["func"],
                category=info["category"],
                frequency=info["frequency"],
                description=info["description"],
                required_params=info["required_params"],
                optional_params=info["optional_params"]
            )

        self.categories["债券数据"] = list(bond_interfaces.keys())

    def _register_macro_interfaces(self):
        """注册宏观经济数据接口"""
        macro_interfaces = {
            "macro_china_gdp": {
                "func": ak.macro_china_gdp,
                "category": "GDP数据",
                "frequency": "quarterly",
                "description": "中国GDP数据",
                "required_params": [],
                "optional_params": {}
            },
            "macro_china_cpi": {
                "func": ak.macro_china_cpi,
                "category": "CPI数据",
                "frequency": "monthly",
                "description": "中国CPI数据",
                "required_params": [],
                "optional_params": {}
            },
            "macro_china_ppi": {
                "func": ak.macro_china_ppi,
                "category": "PPI数据",
                "frequency": "monthly",
                "description": "中国PPI数据",
                "required_params": [],
                "optional_params": {}
            },
            "macro_china_pmi": {
                "func": ak.macro_china_pmi,
                "category": "PMI数据",
                "frequency": "monthly",
                "description": "中国PMI数据",
                "required_params": [],
                "optional_params": {}
            }
        }

        for name, info in macro_interfaces.items():
            self.interfaces[name] = DataInterface(
                name=name,
                function=info["func"],
                category=info["category"],
                frequency=info["frequency"],
                description=info["description"],
                required_params=info["required_params"],
                optional_params=info["optional_params"]
            )

        self.categories["宏观经济"] = list(macro_interfaces.keys())

    def _register_news_interfaces(self):
        """注册新闻数据接口"""
        news_interfaces = {
            "stock_news_em": {
                "func": ak.stock_news_em,
                "category": "财经新闻",
                "frequency": "realtime",
                "description": "东方财富财经新闻",
                "required_params": [],
                "optional_params": {}
            }
        }

        for name, info in news_interfaces.items():
            self.interfaces[name] = DataInterface(
                name=name,
                function=info["func"],
                category=info["category"],
                frequency=info["frequency"],
                description=info["description"],
                required_params=info["required_params"],
                optional_params=info["optional_params"]
            )

        self.categories["新闻数据"] = list(news_interfaces.keys())

    def get_interface_by_name(self, name: str) -> Optional[DataInterface]:
        """根据名称获取接口"""
        return self.interfaces.get(name)

    def get_interfaces_by_category(self, category: str) -> List[DataInterface]:
        """根据分类获取接口列表"""
        interface_names = self.categories.get(category, [])
        return [self.interfaces[name] for name in interface_names if name in self.interfaces]

    def get_all_interfaces(self) -> List[DataInterface]:
        """获取所有接口"""
        return list(self.interfaces.values())

    def get_high_freq_interfaces(self) -> List[DataInterface]:
        """获取高频数据接口"""
        return [iface for iface in self.interfaces.values()
                if iface.frequency in ["1m", "5m", "15m", "30m", "60m"]]

    def get_categories(self) -> Dict[str, List[str]]:
        """获取所有分类"""
        return self.categories


class DataDownloader:
    """数据下载器"""

    def __init__(self, config: DataConfig):
        self.config = config
        self.registry = DataSourceRegistry()
        self.data_dir = Path(config.data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 创建子目录
        for category in self.registry.get_categories().keys():
            (self.data_dir / category).mkdir(exist_ok=True)

        # 统计信息
        self.stats = {
            "total_downloads": 0,
            "successful_downloads": 0,
            "failed_downloads": 0,
            "data_size_mb": 0
        }

        # 初始化统一下载工具进度管理器
        self.progress_manager = None
        if UNIFIED_UTILS_AVAILABLE:
            try:
                self.progress_manager = create_simple_progress_manager()
                logger.info("已启用统一下载工具")
            except Exception as e:
                logger.warning(f"统一下载工具初始化失败: {e}")
                self.progress_manager = None
        else:
            self.progress_manager = None

    def download_single_interface(self, interface_name: str, **kwargs) -> Optional[pd.DataFrame]:
        """下载单个接口数据"""
        interface = self.registry.get_interface_by_name(interface_name)
        if not interface:
            logger.error(f"接口不存在: {interface_name}")
            return None

        # 确定日期范围
        if interface.frequency in self.config.high_freq_periods:
            start_date, end_date = interface.get_date_range(self.config.high_freq_years)
        else:
            start_date, end_date = interface.get_date_range()  # 全部历史

        # 构建参数
        params = {**interface.optional_params, **kwargs}

        # 添加日期参数（如果支持）
        if interface.function.__doc__ and "start_date" in interface.function.__doc__:
            params["start_date"] = start_date
            params["end_date"] = end_date

        # 重试机制
        for attempt in range(self.config.retry_times):
            try:
                logger.info(f"正在下载 {interface.name} (尝试 {attempt + 1}/{self.config.retry_times})")

                # 执行下载
                if interface.required_params:
                    # 需要必需参数的接口，这里使用默认值或跳过
                    logger.warning(f"接口 {interface.name} 需要必需参数 {interface.required_params}，跳过")
                    return None

                df = interface.function(**params)

                if df is None or df.empty:
                    logger.warning(f"接口 {interface.name} 返回空数据")

                    # 更新失败统计
                    if self.progress_manager:
                        try:
                            self.progress_manager.update_stats(failed=1)
                        except Exception as e:
                            logger.warning(f"统一下载工具统计更新失败: {e}")

                    return None

                # 更新成功统计
                if self.progress_manager:
                    try:
                        self.progress_manager.update_stats(
                            successful=1,
                            data_points=len(df),
                            file_size=df.memory_usage(deep=True).sum()
                        )
                    except Exception as e:
                        logger.warning(f"统一下载工具统计更新失败: {e}")

                # 使用统一下载工具显示数据预览
                if self.progress_manager:
                    try:
                        self.progress_manager.show_data_preview(
                            interface.name,
                            interface.frequency,
                            df,
                            "AKShare"
                        )
                    except Exception as e:
                        logger.warning(f"统一下载工具数据预览失败: {e}")

                logger.success(f"成功下载 {interface.name}，数据行数: {len(df)}")
                return df

            except Exception as e:
                logger.error(f"下载 {interface.name} 失败 (尝试 {attempt + 1}): {str(e)}")
                if attempt < self.config.retry_times - 1:
                    time.sleep(self.config.retry_delay)
                else:
                    logger.error(f"接口 {interface.name} 下载失败，已达到最大重试次数")
                    return None

    def save_data(self, df: pd.DataFrame, interface: DataInterface, symbol: str = None) -> str:
        """保存数据到文件"""
        # 构建文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if symbol:
            filename = f"{interface.name}_{symbol}_{timestamp}.{self.config.save_format}"
        else:
            filename = f"{interface.name}_{timestamp}.{self.config.save_format}"

        # 构建文件路径
        category_dir = self.data_dir / interface.category
        file_path = category_dir / filename

        # 保存数据
        if self.config.save_format == "csv":
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
        elif self.config.save_format == "parquet":
            df.to_parquet(file_path, index=False)
        elif self.config.save_format == "hdf5":
            df.to_hdf(file_path, key='data', mode='w')

        logger.success(f"数据已保存到: {file_path}")
        return str(file_path)

    def quality_check(self, df: pd.DataFrame, interface: DataInterface) -> bool:
        """数据质量检查"""
        if not self.config.enable_quality_check:
            return True

        try:
            # 检查数据大小
            if len(df) < self.config.min_data_size:
                logger.warning(f"{interface.name}: 数据行数 {len(df)} 小于最小值 {self.config.min_data_size}")
                return False

            # 检查空值比例
            null_ratio = df.isnull().sum().sum() / (len(df) * len(df.columns))
            if null_ratio > self.config.max_null_ratio:
                logger.warning(f"{interface.name}: 空值比例 {null_ratio:.2%} 超过阈值 {self.config.max_null_ratio:.2%}")
                return False

            # 检查重复数据
            duplicate_ratio = df.duplicated().sum() / len(df)
            if duplicate_ratio > 0.1:
                logger.warning(f"{interface.name}: 重复数据比例 {duplicate_ratio:.2%} 过高")

            logger.success(f"{interface.name}: 数据质量检查通过")
            return True

        except Exception as e:
            logger.error(f"{interface.name}: 数据质量检查失败: {str(e)}")
            return False

    def download_by_category(self, category: str, **kwargs) -> Dict[str, Any]:
        """按分类下载数据"""
        interfaces = self.registry.get_interfaces_by_category(category)
        if not interfaces:
            logger.warning(f"分类 {category} 没有找到接口")
            return {}

        logger.info(f"开始下载分类 {category} 的数据，共 {len(interfaces)} 个接口")

        results = {}
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            future_to_interface = {
                executor.submit(self.download_single_interface, iface.name, **kwargs): iface
                for iface in interfaces
            }

            for future in as_completed(future_to_interface):
                interface = future_to_interface[future]
                try:
                    df = future.result()
                    if df is not None:
                        # 数据质量检查
                        if self.quality_check(df, interface):
                            # 保存数据
                            file_path = self.save_data(df, interface)
                            results[interface.name] = {
                                "status": "success",
                                "rows": len(df),
                                "file_path": file_path
                            }
                            self.stats["successful_downloads"] += 1
                        else:
                            results[interface.name] = {
                                "status": "failed_quality_check",
                                "message": "数据质量检查未通过"
                            }
                            self.stats["failed_downloads"] += 1
                    else:
                        results[interface.name] = {
                            "status": "failed_download",
                            "message": "下载数据为空"
                        }
                        self.stats["failed_downloads"] += 1

                except Exception as e:
                    logger.error(f"处理接口 {interface.name} 时出错: {str(e)}")
                    results[interface.name] = {
                        "status": "error",
                        "message": str(e)
                    }
                    self.stats["failed_downloads"] += 1

                self.stats["total_downloads"] += 1

        logger.info(f"分类 {category} 下载完成: 成功 {sum(1 for r in results.values() if r['status'] == 'success')}, 失败 {sum(1 for r in results.values() if r['status'] != 'success')}")
        return results

    def download_all(self, **kwargs) -> Dict[str, Dict[str, Any]]:
        """下载所有数据"""
        logger.info("开始下载所有akshare数据...")

        all_results = {}
        categories = self.registry.get_categories()

        # 使用统一下载工具进度条或保持tqdm
        if self.progress_manager and TQDM_AVAILABLE:
            try:
                category_progress = self.progress_manager.create_overall_progress(
                    total_stocks=len(categories),
                    description="下载AKShare数据分类"
                )

                for category in categories.keys():
                    try:
                        results = self.download_by_category(category, **kwargs)
                        all_results[category] = results

                        # 更新进度条
                        category_progress.update(1)

                        # 添加延迟避免请求过于频繁
                        time.sleep(1)
                    except Exception as e:
                        logger.error(f"下载分类 {category} 时出错: {str(e)}")
                        all_results[category] = {"error": str(e)}

                # 关闭进度条
                category_progress.close()
            except Exception as e:
                logger.warning(f"统一下载工具进度条失败，使用默认进度显示: {e}")
                # 降级为默认tqdm
                for category in tqdm(categories.keys(), desc="下载进度"):
                    try:
                        results = self.download_by_category(category, **kwargs)
                        all_results[category] = results
                        time.sleep(1)
                    except Exception as e:
                        logger.error(f"下载分类 {category} 时出错: {str(e)}")
                        all_results[category] = {"error": str(e)}
        else:
            # 保持原有的tqdm显示
            for category in tqdm(categories.keys(), desc="下载进度"):
                try:
                    results = self.download_by_category(category, **kwargs)
                    all_results[category] = results
                    # 添加延迟避免请求过于频繁
                    time.sleep(1)
                except Exception as e:
                    logger.error(f"下载分类 {category} 时出错: {str(e)}")
                    all_results[category] = {"error": str(e)}

        # 打印统计信息
        self.print_stats()

        return all_results

    def download_specific_interfaces(self, interface_names: List[str], **kwargs) -> Dict[str, Any]:
        """下载指定接口的数据"""
        logger.info(f"开始下载指定的 {len(interface_names)} 个接口...")

        results = {}
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            future_to_interface = {
                executor.submit(self.download_single_interface, name, **kwargs): name
                for name in interface_names
            }

            for future in as_completed(future_to_interface):
                interface_name = future_to_interface[future]
                try:
                    df = future.result()
                    if df is not None:
                        interface = self.registry.get_interface_by_name(interface_name)
                        if self.quality_check(df, interface):
                            file_path = self.save_data(df, interface)
                            results[interface_name] = {
                                "status": "success",
                                "rows": len(df),
                                "file_path": file_path
                            }
                        else:
                            results[interface_name] = {
                                "status": "failed_quality_check"
                            }
                    else:
                        results[interface_name] = {
                            "status": "failed_download"
                        }
                except Exception as e:
                    logger.error(f"处理接口 {interface_name} 时出错: {str(e)}")
                    results[interface_name] = {
                        "status": "error",
                        "message": str(e)
                    }

        return results

    def print_stats(self):
        """打印统计信息"""
        logger.info("=" * 60)
        logger.info("下载统计信息:")
        logger.info(f"总下载任务: {self.stats['total_downloads']}")
        logger.info(f"成功下载: {self.stats['successful_downloads']}")
        logger.info(f"失败下载: {self.stats['failed_downloads']}")
        success_rate = self.stats['successful_downloads'] / self.stats['total_downloads'] * 100 if self.stats['total_downloads'] > 0 else 0
        logger.info(f"成功率: {success_rate:.2f}%")
        logger.info("=" * 60)

    def save_report(self, results: Dict[str, Any]):
        """保存下载报告"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = self.data_dir / f"download_report_{timestamp}.json"

        report = {
            "timestamp": timestamp,
            "config": asdict(self.config),
            "statistics": self.stats,
            "results": results
        }

        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        logger.info(f"下载报告已保存到: {report_path}")


class DataScheduler:
    """数据下载调度器"""

    def __init__(self, downloader: DataDownloader):
        self.downloader = downloader
        self.running = False

    def schedule_daily_download(self, time_str: str = "02:00"):
        """每日定时下载"""
        schedule.every().day.at(time_str).do(self._daily_download_task)
        logger.info(f"已设置每日 {time_str} 定时下载任务")

    def schedule_weekly_download(self, day: str = "sunday", time_str: str = "03:00"):
        """每周定时下载"""
        getattr(schedule.every(), day).at(time_str).do(self._weekly_download_task)
        logger.info(f"已设置每周 {day} {time_str} 定时下载任务")

    def _daily_download_task(self):
        """每日下载任务"""
        logger.info("开始执行每日数据下载任务...")
        results = self.downloader.download_all()
        self.downloader.save_report(results)
        logger.info("每日数据下载任务完成")

    def _weekly_download_task(self):
        """每周下载任务"""
        logger.info("开始执行每周全量数据下载任务...")
        results = self.downloader.download_all()
        self.downloader.save_report(results)
        logger.info("每周数据下载任务完成")

    def start_scheduler(self):
        """启动调度器"""
        self.running = True
        logger.info("数据下载调度器已启动")

        while self.running:
            schedule.run_pending()
            time.sleep(60)

    def stop_scheduler(self):
        """停止调度器"""
        self.running = False
        logger.info("数据下载调度器已停止")


def main():
    """主函数"""
    # 创建配置
    config = DataConfig(
        max_workers=8,
        retry_times=3,
        high_freq_periods=["1m", "5m"],
        high_freq_years=3,
        save_format="parquet",
        data_dir="E:/Database/.qlib/akshare_data"
    )

    # 创建下载器
    downloader = DataDownloader(config)

    # 创建调度器
    scheduler = DataScheduler(downloader)

    # 设置定时任务
    scheduler.schedule_daily_download("02:00")  # 每日凌晨2点下载
    scheduler.schedule_weekly_download("sunday", "03:00")  # 每周日凌晨3点全量下载

    try:
        # 立即执行一次下载
        logger.info("开始立即执行数据下载...")
        results = downloader.download_all()
        downloader.save_report(results)

        # 启动定时调度器
        logger.info("启动定时调度器...")
        scheduler.start_scheduler()

    except KeyboardInterrupt:
        logger.info("用户中断，正在停止调度器...")
        scheduler.stop_scheduler()
    except Exception as e:
        logger.error(f"程序执行出错: {str(e)}")
        scheduler.stop_scheduler()


if __name__ == "__main__":
    main()