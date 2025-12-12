#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare全能数据下载系统
支持所有Tushare Pro API接口的多频率数据批量下载

Author: Claude Code Assistant
Date: 2025-01-11
Version: 2.0
"""

import asyncio
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Union, Any, Tuple
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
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

# 导入配置管理器
try:
    # 修正路径 - 使用相对于当前文件的正确路径
    config_path = Path(__file__).parent.parent.parent / 'data_collector'
    sys.path.insert(0, str(config_path))
    from config_manager import ConfigManager
    CONFIG_MANAGER_AVAILABLE = True
except ImportError:
    CONFIG_MANAGER_AVAILABLE = False

import pandas as pd
import numpy as np
try:
    import tushare as ts
    TUSHARE_AVAILABLE = True
except ImportError:
    TUSHARE_AVAILABLE = False
    logger.error("Tushare未安装，请运行: pip install tushare")

# 注释掉不必要的外部依赖导入
# CUR_DIR = Path(__file__).resolve().parent
# sys.path.append(str(CUR_DIR.parent.parent))

# from data_collector.base import BaseCollector
# from data_collector.config_manager import get_config_manager


@dataclass
class DataDownloadConfig:
    """数据下载配置 - 兼容性包装器，内部使用新的统一配置管理器"""
    # === 兼容性配置项（保持向后兼容） ===
    save_dir: Union[str, Path] = "tushare_full_data"
    token: Optional[str] = None

    # 并发配置
    max_workers: int = 5
    request_delay: float = 0.2
    batch_size: int = 50

    # 积分管理
    daily_points_limit: int = 20000
    points_level: int = 2000

    # 重试配置
    max_retries: int = 3
    retry_delay: float = 1.0

    # 进度显示配置
    enable_progress_bar: bool = True
    show_data_preview: bool = True
    preview_rows: int = 5
    progress_preset: str = "default"

    # === 兼容性配置项 ===
    # 时间范围配置
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    full_history_data: bool = True

    # 股票范围配置
    target_symbols: Optional[List[str]] = None
    market_scope: str = "all"
    exclude_st_stocks: bool = False
    exclude_new_stocks_days: int = 60
    min_market_cap: Optional[float] = None
    max_market_cap: Optional[float] = None

    # 数据频率配置
    data_frequency: str = "all"
    include_minute_data: bool = True
    minute_data_years: int = 3

    # 复权配置
    adjust_type: Optional[str] = None

    # 存储配置（兼容性）
    save_format: str = "csv"
    compress_data: bool = True

    # 质量控制配置（兼容性）
    enable_data_validation: bool = True
    enable_duplicate_check: bool = True
    min_quality_score: float = 0.8
    generate_reports: bool = True

    # 其他配置
    log_level: str = "INFO"

    def __post_init__(self):
        """初始化后处理，使用统一配置管理"""
        # 从ConfigManager获取基础配置
        if CONFIG_MANAGER_AVAILABLE:
            try:
                config_manager = ConfigManager(load_data_config=True)
                tushare_config = config_manager.get_tushare_config()

                # 更新配置（如果没有显式设置）
                if self.token is None and tushare_config.get("token"):
                    self.token = tushare_config["token"]
                    logger.info("从ConfigManager获取Tushare Token")

                # 更新积分限制
                if self.daily_points_limit == 20000:  # 使用默认值
                    self.daily_points_limit = tushare_config.get("points_per_minute", 200) * 60

                logger.debug("已加载ConfigManager配置")
            except Exception as e:
                logger.warning(f"加载ConfigManager配置失败: {e}")
        else:
            logger.warning("ConfigManager不可用，使用默认配置")

        # 从环境变量获取Token（备用方案）
        if self.token is None:
            self.token = os.getenv("TUSHARE_TOKEN")
            if self.token:
                logger.info("从环境变量获取Tushare Token")

        # 确保保存目录路径正确
        self.save_dir = Path(self.save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"下载配置已初始化，保存目录: {self.save_dir}")

    def get_config_summary(self) -> Dict[str, Any]:
        """获取配置摘要（兼容性方法）"""
        return {
            "time_range": {
                "start_date": self.start_date,
                "end_date": self.end_date,
                "full_history": self.full_history_data
            },
            "stock_range": {
                "target_symbols": self.target_symbols,
                "market_scope": self.market_scope,
                "exclude_st_stocks": self.exclude_st_stocks
            },
            "data_range": {
                "data_frequency": self.data_frequency,
                "include_minute_data": self.include_minute_data,
                "minute_data_years": self.minute_data_years
            },
            "storage": {
                "save_dir": str(self.save_dir),
                "save_format": self.save_format,
                "compress_data": self.compress_data
            },
            "api": {
                "token": "已设置" if self.token else "未设置",
                "max_workers": self.max_workers,
                "request_delay": self.request_delay,
                "daily_points_limit": self.daily_points_limit
            }
        }


class TushareAPIDefinition:
    """Tushare API接口定义和配置"""

    # 所有Tushare Pro API接口定义
    APIS = {
        # === 行情数据类 ===
        "daily": {
            "name": "日线行情",
            "method": "daily",
            "points": 1,
            "frequency": "daily",
            "years_history": "all",
            "priority": 1,
            "description": "A股日线行情数据"
        },
        "daily_basic": {
            "name": "每日基本面",
            "method": "daily_basic",
            "points": 1,
            "frequency": "daily",
            "years_history": "all",
            "priority": 2,
            "description": "每日基本面指标"
        },
        "weekly": {
            "name": "周线行情",
            "method": "weekly",
            "points": 1,
            "frequency": "weekly",
            "years_history": "all",
            "priority": 2,
            "description": "A股周线行情数据"
        },
        "monthly": {
            "name": "月线行情",
            "method": "monthly",
            "points": 1,
            "frequency": "monthly",
            "years_history": "all",
            "priority": 2,
            "description": "A股月线行情数据"
        },
        "bar": {
            "name": "分钟线行情",
            "method": "bar",
            "points": 3,
            "frequency": "minute",
            "years_history": 3,
            "priority": 1,
            "description": "分钟级K线数据（支持1/5/15/30/60分钟）"
        },
        "stk_mins": {
            "name": "历史分钟行情",
            "method": "stk_mins",
            "points": 3,
            "frequency": "minute",
            "years_history": 3,
            "priority": 1,
            "description": "历史分笔数据"
        },

        # === 股票信息类 ===
        "stock_basic": {
            "name": "股票基础信息",
            "method": "stock_basic",
            "points": 5,
            "frequency": "once",
            "years_history": "all",
            "priority": 10,
            "description": "股票列表、上市状态、交易板块等基础信息"
        },
        "trade_cal": {
            "name": "交易日历",
            "method": "trade_cal",
            "points": 1,
            "frequency": "once",
            "years_history": "all",
            "priority": 9,
            "description": "各市场交易日历"
        },
        "namechange": {
            "name": "股票更名",
            "method": "namechange",
            "points": 1,
            "frequency": "once",
            "years_history": "all",
            "priority": 8,
            "description": "股票历史更名记录"
        },
        "stk_limit": {
            "name": "涨跌停价格",
            "method": "stk_limit",
            "points": 1,
            "frequency": "daily",
            "years_history": "all",
            "priority": 3,
            "description": "每日涨跌停价格限制"
        },

        # === 财务数据类 ===
        "income": {
            "name": "利润表",
            "method": "income",
            "points": 15,
            "frequency": "quarterly",
            "years_history": "all",
            "priority": 4,
            "description": "上市公司利润表数据"
        },
        "balancesheet": {
            "name": "资产负债表",
            "method": "balancesheet",
            "points": 15,
            "frequency": "quarterly",
            "years_history": "all",
            "priority": 4,
            "description": "上市公司资产负债表数据"
        },
        "cashflow": {
            "name": "现金流量表",
            "method": "cashflow",
            "points": 15,
            "frequency": "quarterly",
            "years_history": "all",
            "priority": 4,
            "description": "上市公司现金流量表数据"
        },
        "fina_indicator": {
            "name": "财务指标",
            "method": "fina_indicator",
            "points": 10,
            "frequency": "quarterly",
            "years_history": "all",
            "priority": 4,
            "description": "主要财务指标数据"
        },
        "fina_audit": {
            "name": "财务审计意见",
            "method": "fina_audit",
            "points": 5,
            "frequency": "quarterly",
            "years_history": "all",
            "priority": 6,
            "description": "上市公司财务审计意见"
        },
        "fina_mainbz": {
            "name": "主营业务构成",
            "method": "fina_mainbz",
            "points": 5,
            "frequency": "quarterly",
            "years_history": "all",
            "priority": 6,
            "description": "上市公司主营业务构成和收入分析"
        },

        # === 市场参考数据类 ===
        "adj_factor": {
            "name": "复权因子",
            "method": "adj_factor",
            "points": 1,
            "frequency": "daily",
            "years_history": "all",
            "priority": 1,
            "description": "复权因子数据，用于前后复权计算"
        },
        "moneyflow_hsgt": {
            "name": "沪深港通资金流向",
            "method": "moneyflow_hsgt",
            "points": 5,
            "frequency": "daily",
            "years_history": 5,
            "priority": 5,
            "description": "沪深港通每日资金流向数据"
        },
        "margin_detail": {
            "name": "融资融券明细",
            "method": "margin_detail",
            "points": 5,
            "frequency": "daily",
            "years_history": 5,
            "priority": 5,
            "description": "融资融券交易明细"
        },
        "top10_holders": {
            "name": "十大股东",
            "method": "top10_holders",
            "points": 5,
            "frequency": "quarterly",
            "years_history": "all",
            "priority": 6,
            "description": "上市公司十大股东"
        },
        "top10_floatholders": {
            "name": "十大流通股东",
            "method": "top10_floatholders",
            "points": 5,
            "frequency": "quarterly",
            "years_history": "all",
            "priority": 6,
            "description": "上市公司十大流通股东"
        },
        "holder_number": {
            "name": "股东户数",
            "method": "holder_number",
            "points": 3,
            "frequency": "quarterly",
            "years_history": "all",
            "priority": 6,
            "description": "上市公司股东户数"
        },

        # === 股息分红类 ===
        "dividend": {
            "name": "分红送股",
            "method": "dividend",
            "points": 2,
            "frequency": "event",
            "years_history": "all",
            "priority": 7,
            "description": "上市公司分红送股数据"
        },
        "sharefloat": {
            "name": "限售股解禁",
            "method": "sharefloat",
            "points": 3,
            "frequency": "event",
            "years_history": "all",
            "priority": 7,
            "description": "限售股解禁数据"
        },
        "repurchase": {
            "name": "股票回购",
            "method": "repurchase",
            "points": 2,
            "frequency": "event",
            "years_history": "all",
            "priority": 7,
            "description": "上市公司股票回购数据"
        },

        # === 发行上市类 ===
        "new_share": {
            "name": "新股发行",
            "method": "new_share",
            "points": 2,
            "frequency": "event",
            "years_history": "all",
            "priority": 7,
            "description": "新股发行数据"
        },
        "ipo_list": {
            "name": "新股列表",
            "method": "ipo_list",
            "points": 2,
            "frequency": "event",
            "years_history": "all",
            "priority": 7,
            "description": "新股发行列表"
        },

        # === 市场交易类 ===
        "susp": {
            "name": "停牌信息",
            "method": "susp",
            "points": 1,
            "frequency": "event",
            "years_history": "all",
            "priority": 8,
            "description": "股票停牌信息"
        },
        "stk_collateral": {
            "name": "股权质押",
            "method": "stk_collateral",
            "points": 5,
            "frequency": "event",
            "years_history": "all",
            "priority": 8,
            "description": "股票质押式回购数据"
        },

        # === 指数数据类 ===
        "index_basic": {
            "name": "指数基础信息",
            "method": "index_basic",
            "points": 2,
            "frequency": "once",
            "years_history": "all",
            "priority": 9,
            "description": "指数基础信息"
        },
        "index_daily": {
            "name": "指数日线",
            "method": "index_daily",
            "points": 1,
            "frequency": "daily",
            "years_history": "all",
            "priority": 5,
            "description": "指数日线行情"
        },
        "index_weekly": {
            "name": "指数周线",
            "method": "index_weekly",
            "points": 1,
            "frequency": "weekly",
            "years_history": "all",
            "priority": 5,
            "description": "指数周线行情"
        },
        "index_monthly": {
            "name": "指数月线",
            "method": "index_monthly",
            "points": 1,
            "frequency": "monthly",
            "years_history": "all",
            "priority": 5,
            "description": "指数月线行情"
        },
        "index_weight": {
            "name": "指数权重",
            "method": "index_weight",
            "points": 3,
            "frequency": "event",
            "years_history": "all",
            "priority": 8,
            "description": "指数成分股权重"
        },

        # === 板块数据类 ===
        "concept": {
            "name": "概念股",
            "method": "concept",
            "points": 2,
            "frequency": "once",
            "years_history": "all",
            "priority": 9,
            "description": "概念股分类"
        },
        "concept_detail": {
            "name": "概念股明细",
            "method": "concept_detail",
            "points": 2,
            "frequency": "once",
            "years_history": "all",
            "priority": 9,
            "description": "概念股成分明细"
        },
        "industry": {
            "name": "行业分类",
            "method": "industry",
            "points": 2,
            "frequency": "once",
            "years_history": "all",
            "priority": 9,
            "description": "股票行业分类"
        },

        # === 期货数据类（需要相应权限）===
        "fut_basic": {
            "name": "期货基础信息",
            "method": "fut_basic",
            "points": 5,
            "frequency": "once",
            "years_history": "all",
            "priority": 10,
            "description": "期货合约基础信息",
            "requires_high_points": True
        },
        "fut_daily": {
            "name": "期货日线",
            "method": "fut_daily",
            "points": 2,
            "frequency": "daily",
            "years_history": "all",
            "priority": 10,
            "description": "期货日线行情",
            "requires_high_points": True
        },

        # === 基金数据类 ===
        "fund_basic": {
            "name": "基金基础信息",
            "method": "fund_basic",
            "points": 2,
            "frequency": "once",
            "years_history": "all",
            "priority": 10,
            "description": "公募基金基础信息"
        },
        "fund_nav": {
            "name": "基金净值",
            "method": "fund_nav",
            "points": 1,
            "frequency": "daily",
            "years_history": "all",
            "priority": 10,
            "description": "基金净值数据"
        },
    }

    @classmethod
    def get_apis_by_priority(cls, min_priority: int = 1, max_priority: int = 10) -> Dict[str, Dict]:
        """根据优先级获取API列表"""
        return {
            k: v for k, v in cls.APIS.items()
            if min_priority <= v.get("priority", 5) <= max_priority
        }

    @classmethod
    def get_apis_by_frequency(cls, frequency: str) -> Dict[str, Dict]:
        """根据频率获取API列表"""
        return {
            k: v for k, v in cls.APIS.items()
            if v.get("frequency") == frequency
        }

    @classmethod
    def get_required_points(cls, api_name: str) -> int:
        """获取API所需积分"""
        return cls.APIS.get(api_name, {}).get("points", 1)

    @classmethod
    def get_api_info(cls, api_name: str) -> Dict:
        """获取API完整信息"""
        return cls.APIS.get(api_name, {})


class TushareFullDataDownloader:
    """Tushare全能数据下载器"""

    def __init__(self, config: DataDownloadConfig):
        """初始化下载器"""
        self.config = config
        self.pro_client = None
        self.points_used = 0
        self.start_time = time.time()

        # 设置日志
        logger.remove()
        logger.add(
            sys.stderr,
            level=config.log_level,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
        )

        # 创建保存目录
        self.save_dir = Path(config.save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)

        # 初始化Tushare客户端
        self._init_client()

        # 创建子目录结构
        self._create_directory_structure()

        # 加载股票列表
        self.stock_list = []
        self.index_list = []
        self.fund_list = []

        # 初始化统一下载工具进度管理器
        self.progress_manager = None
        if UNIFIED_UTILS_AVAILABLE and config.enable_progress_bar:
            try:
                # 根据配置选择进度级别
                level = 'detailed' if config.log_level.upper() == 'DEBUG' else 'normal'
                self.progress_manager = create_progress_manager(
                    level=level,
                    api_token=config.token
                )
                logger.info(f"已启用统一下载工具，进度级别: {level}")
            except Exception as e:
                logger.warning(f"统一下载工具初始化失败: {e}")
                self.progress_manager = None
        else:
            self.progress_manager = None

    def _init_client(self):
        """初始化Tushare Pro客户端"""
        if not TUSHARE_AVAILABLE:
            raise ImportError("Tushare未安装，请运行: pip install tushare")

        if not self.config.token:
            # 尝试从配置文件读取
            try:
                if CONFIG_MANAGER_AVAILABLE:
                    config_manager = ConfigManager(load_data_config=True)
                    tushare_config = config_manager.get_tushare_config()
                    token = tushare_config.get('token')
                    if token:
                        self.config.token = token
                        logger.info("✅ 从.env.data文件成功加载Tushare token")
                    else:
                        logger.warning("⚠️  .env.data文件中未找到Tushare token")
                else:
                    # 从环境变量读取
                    token = os.environ.get('TUSHARE_TOKEN')
                    if token:
                        self.config.token = token
                        logger.info("✅ 从环境变量成功加载Tushare token")
            except Exception as e:
                logger.warning(f"加载Tushare token时出错: {e}")

        if not self.config.token:
            raise ValueError("未配置Tushare token。请在.env.data文件中配置TUSHARE_TOKEN=your_token_here")

        try:
            self.pro_client = ts.pro_api(self.config.token)
            logger.info("Tushare Pro客户端初始化成功")
        except Exception as e:
            logger.error(f"Tushare Pro客户端初始化失败: {e}")
            raise

    def _create_directory_structure(self):
        """创建目录结构"""
        directories = [
            "stock/daily", "stock/weekly", "stock/monthly", "stock/minute",
            "stock/basic", "stock/financial", "stock/corporate",
            "index/daily", "index/weekly", "index/monthly", "index/basic",
            "fund/basic", "fund/nav",
            "market/calendar", "market/concept", "market/industry",
            "derivative/futures",
            "quality_reports", "logs", "cache"
        ]

        for dir_path in directories:
            full_path = self.save_dir / dir_path
            full_path.mkdir(parents=True, exist_ok=True)

        logger.info("目录结构创建完成")

    def load_basic_info(self):
        """加载基础信息（股票、指数、基金列表）"""
        logger.info("开始加载基础信息...")

        try:
            # 1. 加载股票列表
            if self.config.target_symbols:
                # 使用指定的目标股票列表
                self.stock_list = self.config.target_symbols.copy()
                logger.info(f"使用目标股票列表: {len(self.stock_list)} 只")
                # 验证股票代码有效性
                df_stock = self.pro_client.stock_basic(
                    list_status='L',
                    fields='ts_code,symbol,name,area,industry,market,list_date'
                )
                # 筛选出有效股票
                valid_stocks = set(df_stock['ts_code'].tolist())
                self.stock_list = [symbol for symbol in self.stock_list if symbol in valid_stocks]
                logger.info(f"有效目标股票: {len(self.stock_list)} 只")
            else:
                # 根据市场范围加载股票列表
                df_stock = self.pro_client.stock_basic(
                    list_status='L',
                    fields='ts_code,symbol,name,area,industry,market,list_date'
                )

                # 应用市场范围筛选
                if self.config.market_scope != "all":
                    market_filter = self.config.market_scope.upper()
                    original_count = len(df_stock)

                    if market_filter == "SH":
                        # 沪市股票 (上交所 - 以.SH结尾)
                        df_stock = df_stock[df_stock['ts_code'].str.endswith('.SH')]
                    elif market_filter == "SZ":
                        # 深市股票 (深交所 - 以.SZ结尾)
                        df_stock = df_stock[df_stock['ts_code'].str.endswith('.SZ')]
                    elif market_filter == "BJ":
                        # 北交所股票 (北交所 - 以.BJ结尾)
                        df_stock = df_stock[df_stock['ts_code'].str.endswith('.BJ')]
                    elif market_filter == "CYB":
                        # 创业板 (深交所创业板，通常以300开头)
                        df_stock = df_stock[df_stock['ts_code'].str.endswith('.SZ') &
                                        df_stock['symbol'].str.startswith('300')]
                    elif market_filter == "KCB":
                        # 科创板 (上交所科创板，通常以688开头)
                        df_stock = df_stock[df_stock['ts_code'].str.endswith('.SH') &
                                        df_stock['symbol'].str.startswith('688')]

                    logger.info(f"应用市场筛选 {market_filter}: {original_count} -> {len(df_stock)} 只股票")

                self.stock_list = df_stock['ts_code'].tolist()
                logger.info(f"加载股票列表: {len(self.stock_list)} 只")

            # 保存股票基础信息
            stock_file = self.save_dir / "stock/basic" / "stock_basic.csv"
            df_stock.to_csv(stock_file, index=False, encoding='utf-8-sig')

            # 2. 加载指数列表
            df_index = self.pro_client.index_basic(market='SSE,SW,SZSE')
            if not df_index.empty:
                self.index_list = df_index['ts_code'].tolist()
                logger.info(f"加载指数列表: {len(self.index_list)} 个")

                # 保存指数基础信息
                index_file = self.save_dir / "index/basic" / "index_basic.csv"
                df_index.to_csv(index_file, index=False, encoding='utf-8-sig')

            # 3. 加载基金列表（可选）
            try:
                df_fund = self.pro_client.fund_basic(market='E')
                if not df_fund.empty:
                    self.fund_list = df_fund['ts_code'].tolist()
                    logger.info(f"加载基金列表: {len(self.fund_list)} 只")

                    # 保存基金基础信息
                    fund_file = self.save_dir / "fund/basic" / "fund_basic.csv"
                    df_fund.to_csv(fund_file, index=False, encoding='utf-8-sig')
            except Exception as e:
                logger.warning(f"加载基金列表失败: {e}")

            # 4. 加载交易日历
            trade_cal = self.pro_client.trade_cal(
                exchange='SSE, SZSE',
                start_date='19900101',
                end_date=datetime.now().strftime('%Y%m%d')
            )
            if not trade_cal.empty:
                cal_file = self.save_dir / "market/calendar" / "trade_cal.csv"
                trade_cal.to_csv(cal_file, index=False, encoding='utf-8-sig')
                logger.info(f"加载交易日历: {len(trade_cal)} 条记录")

            logger.info("基础信息加载完成")

        except Exception as e:
            logger.error(f"加载基础信息失败: {e}")
            raise

    def calculate_date_range(self, api_name: str) -> Tuple[str, str]:
        """根据API配置计算日期范围 - 使用统一时间配置"""
        api_info = TushareAPIDefinition.get_api_info(api_name)
        frequency = api_info.get("frequency", "daily")

        # 如果配置了自定义日期范围，优先使用
        if self.config.start_date and self.config.end_date:
            return self.config.start_date, self.config.end_date

        # 使用统一时间配置
        if CONFIG_MANAGER_AVAILABLE:
            try:
                config_manager = ConfigManager(load_data_config=True)

                # 频率映射到ConfigManager支持的格式
                freq_map = {
                    "daily": "1d",
                    "weekly": "1w",
                    "monthly": "1M",
                    "minute": "1m",  # 默认分钟数据为1分钟
                }

                config_freq = freq_map.get(frequency, "1d")
                return config_manager.get_time_range(config_freq)

            except Exception as e:
                logger.warning(f"获取统一时间配置失败: {e}")

        # 回退到原有逻辑
        end_date = datetime.now()
        years_history = api_info.get("years_history", "all")

        if years_history == "all":
            # 全历史数据
            start_date = datetime(1990, 1, 1)  # A股市场起始
        elif isinstance(years_history, int):
            start_date = end_date - timedelta(days=years_history * 365)
        else:
            start_date = end_date - timedelta(days=365)  # 默认1年

        return start_date.strftime("%Y%m%d"), end_date.strftime("%Y%m%d")

    def save_data(self, df: pd.DataFrame, api_name: str, suffix: str = "") -> Path:
        """保存数据到文件"""
        if df.empty:
            return None

        # 确定保存路径
        api_info = TushareAPIDefinition.get_api_info(api_name)

        if api_name.startswith("stock") or api_name in ["daily", "weekly", "monthly", "bar"]:
            base_dir = self.save_dir / "stock"
        elif api_name.startswith("index"):
            base_dir = self.save_dir / "index"
        elif api_name.startswith("fund"):
            base_dir = self.save_dir / "fund"
        elif api_name in ["trade_cal", "concept", "industry"]:
            base_dir = self.save_dir / "market"
        else:
            base_dir = self.save_dir / "other"

        # 根据频率确定子目录
        frequency = api_info.get("frequency", "daily")
        if frequency == "daily":
            subdir = "daily"
        elif frequency == "weekly":
            subdir = "weekly"
        elif frequency == "monthly":
            subdir = "monthly"
        elif frequency == "minute":
            subdir = "minute"
        elif frequency == "once":
            subdir = "basic"
        elif frequency == "quarterly":
            subdir = "financial"
        elif frequency == "event":
            subdir = "corporate"
        else:
            subdir = "other"

        save_dir = base_dir / subdir
        save_dir.mkdir(parents=True, exist_ok=True)

        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{api_name}{suffix}_{timestamp}.csv"  # 默认CSV格式
        if self.config.save_format == "parquet":
            filename = f"{api_name}{suffix}_{timestamp}.parquet"

        file_path = save_dir / filename

        # 保存数据
        try:
            if self.config.save_format == "parquet":
                df.to_parquet(file_path, compression='snappy')
            elif self.config.save_format == "csv":
                df.to_csv(file_path, index=False, encoding='utf-8-sig')
            elif self.config.save_format == "hdf5":
                df.to_hdf(file_path, key='data', mode='w')

            logger.debug(f"数据已保存: {file_path} ({len(df)} 条记录)")
            return file_path

        except Exception as e:
            logger.error(f"保存数据失败: {e}")
            return None

    def download_api_data(self, api_name: str, **kwargs) -> Optional[pd.DataFrame]:
        """下载指定API的数据"""
        api_info = TushareAPIDefinition.get_api_info(api_name)
        if not api_info:
            logger.error(f"未知的API: {api_name}")
            return None

        method_name = api_info["method"]
        points_cost = api_info["points"]

        # 检查积分限制
        if self.points_used + points_cost > self.config.daily_points_limit:
            logger.warning(f"积分不足，跳过 {api_name} (需要 {points_cost} 积分)")
            return None

        try:
            # 获取API方法
            api_method = getattr(self.pro_client, method_name)

            # 根据API类型调用
            if api_name in ["stock_basic", "index_basic", "concept", "industry"]:
                # 一次性数据
                df = api_method(**kwargs)
            elif api_name in ["daily", "weekly", "monthly", "income", "balancesheet", "cashflow"]:
                # 需要股票代码的数据
                if not kwargs.get('ts_code'):
                    return pd.DataFrame()  # 需要股票代码参数
                df = api_method(**kwargs)
            elif api_name == "bar":
                # 分钟数据需要频率参数
                if not kwargs.get('freq'):
                    kwargs['freq'] = '1min'
                df = api_method(**kwargs)
            else:
                # 其他API
                df = api_method(**kwargs)

            if df is not None and not df.empty:
                # 更新积分使用量
                self.points_used += points_cost
                # 更新统一下载工具统计
                if self.progress_manager:
                    self.progress_manager.update_stats(data_points=len(df))
                else:
                    # 兼容旧版本统计方式
                    if not hasattr(self, '_total_records'):
                        self._total_records = 0
                    self._total_records += len(df)

                # 更新统一下载工具统计
                if self.progress_manager:
                    try:
                        self.progress_manager.update_stats(
                            successful=1,
                            data_points=len(df)
                        )
                        self.progress_manager.log_api_call(
                            api_name=api_name,
                            points=points_cost,
                            data_points=len(df),
                            is_pro=True
                        )
                    except Exception as e:
                        logger.warning(f"统一下载工具统计更新失败: {e}")

                logger.debug(f"下载 {api_name}: {len(df)} 条记录，消耗 {points_cost} 积分")

                return df
            else:
                # 更新失败统计
                if self.progress_manager:
                    try:
                        self.progress_manager.update_stats(failed=1)
                    except Exception as e:
                        logger.warning(f"统一下载工具统计更新失败: {e}")

                logger.warning(f"{api_name} 返回空数据")
                return pd.DataFrame()

        except Exception as e:
            logger.error(f"下载 {api_name} 失败: {e}")
            return pd.DataFrame()

    def batch_download_stock_data(self, api_name: str, stock_list: List[str],
                                date_range: Optional[Tuple[str, str]] = None) -> Dict[str, pd.DataFrame]:
        """批量下载股票数据"""
        results = {}

        if date_range:
            start_date, end_date = date_range
        else:
            start_date, end_date = self.calculate_date_range(api_name)

        logger.info(f"开始批量下载 {api_name}: {len(stock_list)} 只股票")

        # 创建统一下载工具进度条
        batch_progress = None
        if self.progress_manager and TQDM_AVAILABLE:
            try:
                batch_progress = self.progress_manager.create_overall_progress(
                    total_stocks=len(stock_list),
                    description=f"下载{api_name}数据"
                )
                logger.info("已启用实时进度条")
            except Exception as e:
                logger.warning(f"进度条创建失败: {e}")

        # 分批处理
        batch_size = self.config.batch_size
        total_batches = (len(stock_list) + batch_size - 1) // batch_size
        processed_count = 0

        for batch_idx in range(total_batches):
            start_idx = batch_idx * batch_size
            end_idx = min((batch_idx + 1) * batch_size, len(stock_list))
            batch_stocks = stock_list[start_idx:end_idx]

            logger.info(f"处理第 {batch_idx + 1}/{total_batches} 批: {len(batch_stocks)} 只股票")

            # 并发下载
            with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
                future_to_stock = {}

                for stock in batch_stocks:
                    # 准备参数
                    api_info = TushareAPIDefinition.get_api_info(api_name)
                    kwargs = {
                        'ts_code': stock,
                        'start_date': start_date,
                        'end_date': end_date
                    }

                    if api_name == "bar":
                        kwargs['freq'] = '1min'  # 可以根据需要调整

                    future = executor.submit(
                        self._download_with_retry,
                        api_name,
                        **kwargs
                    )
                    future_to_stock[future] = stock

                # 收集结果
                batch_results = {}
                for future in as_completed(future_to_stock):
                    stock = future_to_stock[future]
                    try:
                        df = future.result()
                        if df is not None and not df.empty:
                            batch_results[stock] = df

                            # 使用统一下载工具显示数据预览
                            if self.progress_manager:
                                try:
                                    self.progress_manager.show_data_preview(stock, api_name, df, "Tushare")
                                except Exception as e:
                                    logger.warning(f"统一下载工具数据预览失败: {e}")
                    except Exception as e:
                        logger.error(f"下载 {stock} 失败: {e}")

                results.update(batch_results)

                # 更新进度条
                if batch_progress:
                    try:
                        batch_progress.update(len(batch_stocks))
                    except Exception as e:
                        logger.warning(f"进度条更新失败: {e}")

                # 保存当前批次结果
                if batch_results:
                    combined_df = pd.concat(batch_results.values(), ignore_index=True)
                    suffix = f"_batch_{batch_idx + 1:03d}"
                    self.save_data(combined_df, api_name, suffix)

                # 请求间隔
                if batch_idx < total_batches - 1:
                    time.sleep(self.config.request_delay)

        # 关闭进度条
        if batch_progress:
            try:
                batch_progress.close()
            except Exception as e:
                logger.warning(f"进度条关闭失败: {e}")

        logger.info(f"{api_name} 批量下载完成: {len(results)} 只股票成功")
        return results

    def _download_with_retry(self, api_name: str, max_retries: Optional[int] = None, **kwargs) -> Optional[pd.DataFrame]:
        """带重试的下载方法"""
        if max_retries is None:
            max_retries = self.config.max_retries

        for attempt in range(max_retries + 1):
            try:
                df = self.download_api_data(api_name, **kwargs)
                if df is not None:
                    return df

            except Exception as e:
                if attempt == max_retries:
                    logger.error(f"下载 {api_name} 最终失败: {e}")
                    return None
                else:
                    logger.warning(f"下载 {api_name} 第 {attempt + 1} 次失败，重试中: {e}")
                    time.sleep(self.config.retry_delay * (attempt + 1))

        return None

    def _download_single_api_with_preview(self, api_name: str, api_info: Dict) -> Optional[Tuple[pd.DataFrame, int, int]]:
        """下载单个API数据并返回用于进度显示的信息"""
        frequency = api_info.get("frequency", "daily")
        points_cost = api_info.get("points", 1)

        # 检查积分限制
        if self.points_used + points_cost > self.config.daily_points_limit:
            logger.warning(f"积分不足，跳过 {api_name} (需要 {points_cost} 积分)")
            return None

        total_records = 0
        total_points = 0
        result_df = None

        try:
            if api_name in ["stock_basic", "index_basic", "concept", "industry", "trade_cal"]:
                # 一次性数据
                df = self._download_with_retry(api_name)
                if df is not None and not df.empty:
                    result_df = df
                    total_records = len(df)
                    total_points = points_cost
                    self.save_data(df, api_name)

            elif api_name.startswith("index") and not api_name.endswith("basic"):
                # 指数数据 - 采样下载以获取预览
                if self.index_list:
                    date_range = self.calculate_date_range(api_name)
                    sample_index = self.index_list[0]  # 只取第一个作为预览
                    df = self._download_with_retry(
                        api_name,
                        ts_code=sample_index,
                        start_date=date_range[0],
                        end_date=date_range[1]
                    )
                    if df is not None and not df.empty:
                        result_df = df
                        total_records = len(df)
                        total_points = points_cost
                        # 这里只保存预览数据，实际批量下载在原方法中进行
                        self.save_data(df, f"{api_name}_preview")

            elif frequency in ["daily", "weekly", "monthly"]:
                # 股票行情数据 - 采样下载
                if self.stock_list:
                    date_range = self.calculate_date_range(api_name)
                    sample_stock = self.stock_list[0]  # 只取第一只股票作为预览
                    df = self._download_with_retry(
                        api_name,
                        ts_code=sample_stock,
                        start_date=date_range[0],
                        end_date=date_range[1]
                    )
                    if df is not None and not df.empty:
                        result_df = df
                        total_records = len(df)
                        total_points = points_cost
                        self.save_data(df, f"{api_name}_preview")

            elif frequency == "minute":
                # 分钟数据 - 采样下载
                if self.stock_list:
                    date_range = self.calculate_date_range(api_name)
                    sample_stock = self.stock_list[0]
                    df = self._download_with_retry(
                        api_name,
                        ts_code=sample_stock,
                        start_date=date_range[0],
                        end_date=date_range[1],
                        freq='1min'
                    )
                    if df is not None and not df.empty:
                        result_df = df
                        total_records = len(df)
                        total_points = points_cost
                        self.save_data(df, f"{api_name}_preview")

            elif frequency in ["quarterly", "event"]:
                # 财务数据 - 采样下载
                if self.stock_list:
                    date_range = self.calculate_date_range(api_name)
                    sample_stock = self.stock_list[0]
                    df = self._download_with_retry(
                        api_name,
                        ts_code=sample_stock,
                        start_date=date_range[0],
                        end_date=date_range[1]
                    )
                    if df is not None and not df.empty:
                        result_df = df
                        total_records = len(df)
                        total_points = points_cost
                        self.save_data(df, f"{api_name}_preview")

            else:
                # 其他类型的API
                df = self._download_with_retry(api_name)
                if df is not None and not df.empty:
                    result_df = df
                    total_records = len(df)
                    total_points = points_cost
                    self.save_data(df, api_name)

            # 更新积分使用量
            self.points_used += total_points
            # 更新统一下载工具统计
            if self.progress_manager:
                self.progress_manager.update_stats(data_points=total_records)
            else:
                # 兼容旧版本统计方式
                if not hasattr(self, '_total_records'):
                    self._total_records = 0
                self._total_records += total_records

            return result_df, total_records, total_points

        except Exception as e:
            logger.error(f"下载API {api_name} 预览数据失败: {e}")
            raise

    def download_all_data(self, priority_range: Tuple[int, int] = (1, 5)):
        """下载所有数据"""
        logger.info("开始全能数据下载...")

        # 加载基础信息
        try:
            self.load_basic_info()
        except Exception as e:
            logger.error(f"加载基础信息失败，继续执行其他下载: {e}")

        # 获取指定优先级的API列表
        apis_to_download = TushareAPIDefinition.get_apis_by_priority(*priority_range)
        # 初始化统计信息
        if not hasattr(self, '_successful_apis'):
            self._successful_apis = 0
            self._failed_apis = 0
            self._total_records = 0

        # 更新统一下载工具目标总数
        if self.progress_manager:
            self.progress_manager.stats.total_stocks = len(apis_to_download)

        logger.info(f"准备下载 {len(apis_to_download)} 个API接口")

        # 初始化进度显示
        if self.progress_manager:
            # 使用新的统一下载工具进度显示
            logger.info(f"开始下载 {len(apis_to_download)} 个API接口")
        # 旧版本progress_display已移除，使用新的统一下载工具

        # 按优先级分组下载
        for priority in sorted(set(api.get('priority', 5) for api in apis_to_download.values())):
            priority_apis = {k: v for k, v in apis_to_download.items() if v.get('priority', 5) == priority}

            logger.info(f"开始下载优先级 {priority} 的API: {list(priority_apis.keys())}")

            for api_name, api_info in priority_apis.items():
                success = False
                records_count = 0
                points_used = 0
                error_msg = None
                data_preview = None

                try:
                    # 尝试下载数据并获取预览
                    result = self._download_single_api_with_preview(api_name, api_info)
                    if result:
                        df, records_count, points_used = result
                        success = True
                        if df is not None and len(df) > 0 and self.config.show_data_preview:
                            data_preview = df.head(self.config.preview_rows)

                    # 更新成功统计
                    if self.progress_manager:
                        self.progress_manager.update_stats(successful=1)
                    else:
                        self._successful_apis += 1

                except Exception as e:
                    logger.error(f"下载API {api_name} 失败: {e}")
                    # 更新失败统计
                    if self.progress_manager:
                        self.progress_manager.update_stats(failed=1)
                    else:
                        self._failed_apis += 1
                    error_msg = str(e)

                # 更新进度显示 - 使用新的统一下载工具
                if self.progress_manager:
                    # 新的统一下载工具已经自动处理进度显示
                    if data_preview is not None:
                        logger.info(f"📊 {api_name} 数据预览:\n{data_preview.to_string()}")

                # API间间隔
                time.sleep(self.config.request_delay)

        # 完成进度显示
        if self.progress_manager:
            logger.info("统一下载工具统计:")
            final_stats = self.progress_manager.get_stats()
            logger.info(f"成功: {final_stats['successful_downloads']}, 失败: {final_stats['failed_downloads']}")
            logger.info(f"数据点: {final_stats['total_data_points']}, API积分: {final_stats['total_api_points']}")

        # 生成下载报告
        self._generate_download_report()

        logger.info("全能数据下载完成!")

    def _download_single_api(self, api_name: str, api_info: Dict):
        """下载单个API数据"""
        frequency = api_info.get("frequency", "daily")
        logger.info(f"下载 {api_name}: {api_info['name']}")

        if api_name in ["stock_basic", "index_basic", "concept", "industry", "trade_cal"]:
            # 一次性数据
            df = self._download_with_retry(api_name)
            if df is not None and not df.empty:
                self.save_data(df, api_name)

        elif api_name.startswith("index") and not api_name.endswith("basic"):
            # 指数数据 - 下载所有指数
            if self.index_list:
                date_range = self.calculate_date_range(api_name)
                results = {}
                logger.info(f"开始下载指数数据: {len(self.index_list)} 个指数")

                for index_code in self.index_list:
                    df = self._download_with_retry(
                        api_name,
                        ts_code=index_code,
                        start_date=date_range[0],
                        end_date=date_range[1]
                    )
                    if df is not None and not df.empty:
                        results[index_code] = df

                if results:
                    combined_df = pd.concat(results.values(), ignore_index=True)
                    self.save_data(combined_df, api_name)

        elif frequency in ["daily", "weekly", "monthly"]:
            # 股票行情数据 - 下载所有筛选后的股票
            if self.stock_list:
                date_range = self.calculate_date_range(api_name)
                logger.info(f"开始下载 {api_name} 数据: {len(self.stock_list)} 只股票")
                self.batch_download_stock_data(api_name, self.stock_list, date_range)

        elif frequency == "minute":
            # 分钟数据 - 下载所有筛选后的股票
            if self.stock_list:
                date_range = self.calculate_date_range(api_name)
                logger.info(f"开始下载 {api_name} 分钟数据: {len(self.stock_list)} 只股票")
                self.batch_download_stock_data(api_name, self.stock_list, date_range)

        elif frequency in ["quarterly", "event"]:
            # 财务数据和事件数据 - 下载所有筛选后的股票
            if self.stock_list:
                date_range = self.calculate_date_range(api_name)
                logger.info(f"开始下载 {api_name} 财务数据: {len(self.stock_list)} 只股票")

                for stock in self.stock_list:
                    df = self._download_with_retry(
                        api_name,
                        ts_code=stock,
                        start_date=date_range[0],
                        end_date=date_range[1]
                    )
                    if df is not None and not df.empty:
                        self.save_data(df, f"{api_name}_{stock}")

                    time.sleep(self.config.request_delay)

        logger.info(f"完成下载 {api_name}")

    def _get_legacy_download_stats(self) -> Dict[str, Any]:
        """获取兼容旧版本的下载统计信息"""
        if self.progress_manager:
            # 使用新的统一下载工具统计
            stats = self.progress_manager.get_stats()
            # 兼容旧字段名映射
            return {
                'start_time': datetime.fromtimestamp(stats['start_time']).isoformat(),
                'successful_apis': stats['api_calls'],
                'failed_apis': stats['failed_downloads'],
                'total_apis': stats['api_calls'] + stats['failed_downloads'],
                'total_records': stats['total_data_points'],
                'total_points_used': stats['total_api_points'],
                'total_files': stats['successful_downloads']
            }
        else:
            # 如果没有进度管理器，使用基本的统计
            end_time = time.time()
            return {
                'start_time': datetime.fromtimestamp(self.start_time).isoformat(),
                'successful_apis': getattr(self, '_successful_apis', 0),
                'failed_apis': getattr(self, '_failed_apis', 0),
                'total_apis': getattr(self, '_successful_apis', 0) + getattr(self, '_failed_apis', 0),
                'total_records': getattr(self, '_total_records', 0),
                'total_points_used': self.points_used,
                'total_files': getattr(self, '_successful_apis', 0)
            }

    def _generate_download_report(self):
        """生成下载报告"""
        end_time = datetime.now()
        download_stats = self._get_legacy_download_stats()

        # 解析开始时间
        try:
            if isinstance(download_stats['start_time'], str):
                start_time = datetime.fromisoformat(download_stats['start_time'])
            else:
                start_time = datetime.fromtimestamp(download_stats['start_time'])
        except:
            start_time = datetime.fromtimestamp(self.start_time)

        duration = end_time - start_time

        report = {
            "download_summary": download_stats,
            "configuration": {
                "save_directory": str(self.save_dir),
                "data_format": self.config.save_format,
                "compression_enabled": self.config.compress_data,
                "max_workers": self.config.max_workers,
                "batch_size": self.config.batch_size
            },
            "performance": {
                "total_duration_minutes": duration.total_seconds() / 60,
                "apis_per_minute": download_stats['successful_apis'] / (duration.total_seconds() / 60) if duration.total_seconds() > 0 else 0,
                "records_per_minute": download_stats['total_records'] / (duration.total_seconds() / 60) if duration.total_seconds() > 0 else 0,
                "points_efficiency": download_stats['total_points_used'] / download_stats['total_records'] if download_stats['total_records'] > 0 else 0
            },
            "data_quality": {
                "successful_apis": download_stats['successful_apis'],
                "failed_apis": download_stats['failed_apis'],
                "success_rate": download_stats['successful_apis'] / download_stats['total_apis'] if download_stats['total_apis'] > 0 else 0
            },
            "generated_at": end_time.isoformat()
        }

        # 保存报告
        report_file = self.save_dir / "quality_reports" / f"download_report_{end_time.strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        # 打印摘要
        logger.info("=" * 60)
        logger.info("数据下载报告")
        logger.info("=" * 60)
        logger.info(f"总耗时: {duration}")
        logger.info(f"成功API: {download_stats['successful_apis']}/{download_stats['total_apis']}")
        logger.info(f"总记录数: {download_stats['total_records']:,}")
        logger.info(f"总积分消耗: {self.points_used:,}")
        logger.info(f"数据保存位置: {self.save_dir}")
        logger.info(f"报告文件: {report_file}")
        logger.info("=" * 60)


def main():
    """主函数"""
    # 配置下载参数
    config = DataDownloadConfig(
        save_dir="tushare_full_data",
        token=None,  # 将从环境变量读取
        max_workers=3,
        request_delay=0.3,
        batch_size=30,
        daily_points_limit=20000,
        save_format="parquet",
        compress_data=True,
        log_level="INFO"
    )

    try:
        # 创建下载器
        downloader = TushareFullDataDownloader(config)

        # 开始下载（先下载高优先级数据）
        downloader.download_all_data(priority_range=(1, 3))

        logger.info("数据下载任务完成!")

    except KeyboardInterrupt:
        logger.info("用户中断下载")
    except Exception as e:
        logger.error(f"下载过程中发生错误: {e}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())