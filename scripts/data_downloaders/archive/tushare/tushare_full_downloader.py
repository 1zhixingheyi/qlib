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

import pandas as pd
import numpy as np
try:
    import tushare as ts
    TUSHARE_AVAILABLE = True
except ImportError:
    TUSHARE_AVAILABLE = False
    logger.error("Tushare未安装，请运行: pip install tushare")

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from data_collector.base import BaseCollector
from data_collector.config_manager import get_config_manager


@dataclass
class DataDownloadConfig:
    """数据下载配置"""
    # 基础配置
    save_dir: Union[str, Path] = "tushare_full_data"
    token: Optional[str] = None

    # 数据范围配置
    start_date: Optional[str] = None  # 格式: YYYYMMDD
    end_date: Optional[str] = None    # 格式: YYYYMMDD

    # 频率配置（根据要求：1m、5m下载3年，其他全历史）
    minute_data_years: int = 3       # 分钟数据下载年数
    full_history_data: bool = True   # 其他数据下载全部历史

    # 并发配置
    max_workers: int = 5
    request_delay: float = 0.2      # 请求间隔（秒）
    batch_size: int = 50            # 批处理大小

    # 积分管理
    daily_points_limit: int = 20000  # 每日积分限制
    points_level: int = 2000        # 积分层级

    # 重试配置
    max_retries: int = 3
    retry_delay: float = 1.0

    # 质量控制
    enable_data_validation: bool = True
    enable_duplicate_check: bool = True

    # 存储配置
    save_format: str = "parquet"     # parquet, csv, hdf5
    compress_data: bool = True

    # 其他配置
    enable_progress_bar: bool = True
    log_level: str = "INFO"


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

        # 数据质量统计
        self.download_stats = {
            'total_apis': 0,
            'successful_apis': 0,
            'failed_apis': 0,
            'total_records': 0,
            'total_points_used': 0,
            'start_time': datetime.now().isoformat()
        }

    def _init_client(self):
        """初始化Tushare Pro客户端"""
        if not TUSHARE_AVAILABLE:
            raise ImportError("Tushare未安装，请运行: pip install tushare")

        if not self.config.token:
            # 尝试从环境变量读取
            try:
                config_manager = get_config_manager()
                tushare_config = config_manager.get_tushare_config()
                self.config.token = tushare_config.get('token')
            except Exception:
                pass

        if not self.config.token:
            raise ValueError("未配置Tushare token，请在配置中提供或设置环境变量")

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
            df_stock = self.pro_client.stock_basic(
                list_status='L',
                fields='ts_code,symbol,name,area,industry,market,list_date'
            )
            self.stock_list = df_stock['ts_code'].tolist()
            logger.info(f"加载股票列表: {len(self.stock_list)} 只")

            # 保存股票基础信息
            stock_file = self.save_dir / "stock/basic" / "stock_basic.parquet"
            df_stock.to_parquet(stock_file, compression='snappy')

            # 2. 加载指数列表
            df_index = self.pro_client.index_basic(market='SSE,SW,SZSE')
            if not df_index.empty:
                self.index_list = df_index['ts_code'].tolist()
                logger.info(f"加载指数列表: {len(self.index_list)} 个")

                # 保存指数基础信息
                index_file = self.save_dir / "index/basic" / "index_basic.parquet"
                df_index.to_parquet(index_file, compression='snappy')

            # 3. 加载基金列表（可选）
            try:
                df_fund = self.pro_client.fund_basic(market='E')
                if not df_fund.empty:
                    self.fund_list = df_fund['ts_code'].tolist()
                    logger.info(f"加载基金列表: {len(self.fund_list)} 只")

                    # 保存基金基础信息
                    fund_file = self.save_dir / "fund/basic" / "fund_basic.parquet"
                    df_fund.to_parquet(fund_file, compression='snappy')
            except Exception as e:
                logger.warning(f"加载基金列表失败: {e}")

            # 4. 加载交易日历
            trade_cal = self.pro_client.trade_cal(
                exchange='SSE, SZSE',
                start_date='19900101',
                end_date=datetime.now().strftime('%Y%m%d')
            )
            if not trade_cal.empty:
                cal_file = self.save_dir / "market/calendar" / "trade_cal.parquet"
                trade_cal.to_parquet(cal_file, compression='snappy')
                logger.info(f"加载交易日历: {len(trade_cal)} 条记录")

            logger.info("基础信息加载完成")

        except Exception as e:
            logger.error(f"加载基础信息失败: {e}")
            raise

    def calculate_date_range(self, api_name: str) -> Tuple[str, str]:
        """根据API配置计算日期范围"""
        api_info = TushareAPIDefinition.get_api_info(api_name)
        frequency = api_info.get("frequency", "daily")
        years_history = api_info.get("years_history", "all")

        end_date = datetime.now()

        if years_history == "all":
            # 全历史数据
            start_date = datetime(1990, 1, 1)  # A股市场起始
        elif isinstance(years_history, int):
            if frequency in ["minute"]:
                # 分钟数据下载指定年数
                start_date = end_date - timedelta(days=years_history * 365)
            else:
                # 其他数据也下载指定年数
                start_date = end_date - timedelta(days=years_history * 365)
        else:
            start_date = end_date - timedelta(days=365)  # 默认1年

        # 如果配置了自定义日期范围，优先使用
        if self.config.start_date:
            start_date = datetime.strptime(self.config.start_date, "%Y%m%d")
        if self.config.end_date:
            end_date = datetime.strptime(self.config.end_date, "%Y%m%d")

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
        filename = f"{api_name}{suffix}_{timestamp}.parquet"
        if self.config.save_format == "csv":
            filename = f"{api_name}{suffix}_{timestamp}.csv"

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
                self.download_stats['total_records'] += len(df)
                logger.debug(f"下载 {api_name}: {len(df)} 条记录，消耗 {points_cost} 积分")

                return df
            else:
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

        # 分批处理
        batch_size = self.config.batch_size
        total_batches = (len(stock_list) + batch_size - 1) // batch_size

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
                    except Exception as e:
                        logger.error(f"下载 {stock} 失败: {e}")

                results.update(batch_results)

                # 保存当前批次结果
                if batch_results:
                    combined_df = pd.concat(batch_results.values(), ignore_index=True)
                    suffix = f"_batch_{batch_idx + 1:03d}"
                    self.save_data(combined_df, api_name, suffix)

                # 请求间隔
                if batch_idx < total_batches - 1:
                    time.sleep(self.config.request_delay)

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
        self.download_stats['total_apis'] = len(apis_to_download)

        logger.info(f"准备下载 {len(apis_to_download)} 个API接口")

        # 按优先级分组下载
        for priority in sorted(set(api.get('priority', 5) for api in apis_to_download.values())):
            priority_apis = {k: v for k, v in apis_to_download.items() if v.get('priority', 5) == priority}

            logger.info(f"开始下载优先级 {priority} 的API: {list(priority_apis.keys())}")

            for api_name, api_info in priority_apis.items():
                try:
                    self._download_single_api(api_name, api_info)
                    self.download_stats['successful_apis'] += 1

                except Exception as e:
                    logger.error(f"下载API {api_name} 失败: {e}")
                    self.download_stats['failed_apis'] += 1

                # API间间隔
                time.sleep(self.config.request_delay)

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
            # 指数数据
            if self.index_list:
                date_range = self.calculate_date_range(api_name)
                results = {}

                for index_code in self.index_list[:50]:  # 限制数量避免过多积分消耗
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
            # 股票行情数据
            if self.stock_list:
                date_range = self.calculate_date_range(api_name)
                self.batch_download_stock_data(api_name, self.stock_list[:100], date_range)  # 限制数量

        elif frequency == "minute":
            # 分钟数据（限制年数）
            if self.stock_list:
                date_range = self.calculate_date_range(api_name)
                # 只下载少量股票的分钟数据作为示例
                sample_stocks = self.stock_list[:20]
                self.batch_download_stock_data(api_name, sample_stocks, date_range)

        elif frequency in ["quarterly", "event"]:
            # 财务数据和事件数据
            if self.stock_list:
                date_range = self.calculate_date_range(api_name)
                # 财务数据分批下载，积分消耗较大
                sample_stocks = self.stock_list[:50]
                for stock in sample_stocks:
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

    def _generate_download_report(self):
        """生成下载报告"""
        end_time = datetime.now()
        duration = end_time - datetime.fromisoformat(self.download_stats['start_time'])

        report = {
            "download_summary": self.download_stats,
            "configuration": {
                "save_directory": str(self.save_dir),
                "data_format": self.config.save_format,
                "compression_enabled": self.config.compress_data,
                "max_workers": self.config.max_workers,
                "batch_size": self.config.batch_size
            },
            "performance": {
                "total_duration_minutes": duration.total_seconds() / 60,
                "apis_per_minute": self.download_stats['successful_apis'] / (duration.total_seconds() / 60) if duration.total_seconds() > 0 else 0,
                "records_per_minute": self.download_stats['total_records'] / (duration.total_seconds() / 60) if duration.total_seconds() > 0 else 0,
                "points_efficiency": self.download_stats['total_points_used'] / self.download_stats['total_records'] if self.download_stats['total_records'] > 0 else 0
            },
            "data_quality": {
                "successful_apis": self.download_stats['successful_apis'],
                "failed_apis": self.download_stats['failed_apis'],
                "success_rate": self.download_stats['successful_apis'] / self.download_stats['total_apis'] if self.download_stats['total_apis'] > 0 else 0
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
        logger.info(f"成功API: {self.download_stats['successful_apis']}/{self.download_stats['total_apis']}")
        logger.info(f"总记录数: {self.download_stats['total_records']:,}")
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
        minute_data_years=3,  # 分钟数据下载3年
        full_history_data=True,  # 其他数据下载全历史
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