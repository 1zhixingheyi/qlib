#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
通用数据收集器
支持AKShare、Yahoo Finance等多种数据源
智能检测Qlib环境，自动适应简化模式或完整模式
"""

import abc
import sys
import time
import datetime
from pathlib import Path
from typing import List, Dict, Optional

import fire
import pandas as pd
from loguru import logger

# 数据源模块
try:
    import akshare as ak
    logger.info("AKShare模块导入成功")
except ImportError:
    logger.warning("AKShare模块未安装，请运行: pip install akshare")
    ak = None

try:
    import yfinance as yf
    logger.info("yfinance模块导入成功")
except ImportError:
    logger.warning("yfinance模块未安装，请运行: pip install yfinance")
    yf = None

# Qlib环境检测
QLIB_AVAILABLE = False
try:
    # 确保能找到Qlib模块
    try:
        from qlib.constant import REG_CN as REGION_CN
        from qlib.data import D
        QLIB_AVAILABLE = True
        logger.info("完整Qlib环境检测成功")
    except ImportError:
        logger.warning("Qlib环境不完整，将使用简化模式")
        QLIB_AVAILABLE = False
except Exception as e:
    logger.warning(f"Qlib环境检测失败: {e}")
    QLIB_AVAILABLE = False


class UniversalDataCollector:
    """通用数据收集器"""

    def __init__(self, save_dir="./data", delay=1.0, max_workers=1):
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.delay = delay
        self.max_workers = max_workers

    def collect_akshare_data(self, symbols: List[str], start_date: str = None, end_date: str = None):
        """使用AKShare收集A股数据"""
        if not ak:
            logger.error("AKShare模块未安装")
            return False

        logger.info(f"开始使用AKShare收集数据: {symbols}")

        success_count = 0
        error_count = 0

        for symbol in symbols:
            try:
                logger.info(f"下载 {symbol} 数据...")

                # 转换日期格式
                start_date_formatted = start_date.replace('-', '') if start_date else "20240101"
                end_date_formatted = end_date.replace('-', '') if end_date else "20241231"

                # 下载股票数据
                df = ak.stock_zh_a_hist(
                    symbol=symbol,
                    start_date=start_date_formatted,
                    end_date=end_date_formatted
                )

                if df is not None and not df.empty:
                    # 标准化列名
                    column_mapping = {
                        '日期': 'date',
                        '开盘': 'open',
                        '收盘': 'close',
                        '最高': 'high',
                        '最低': 'low',
                        '成交量': 'volume',
                        '成交额': 'amount',
                        '振幅': 'amplitude',
                        '涨跌幅': 'pct_change',
                        '涨跌额': 'change',
                        '换手率': 'turnover'
                    }

                    # 只保留存在的列
                    available_columns = {k: v for k, v in column_mapping.items() if k in df.columns}
                    df = df.rename(columns=available_columns)

                    # 保存数据
                    filename = f"{symbol}_akshare.csv"
                    filepath = self.save_dir / filename
                    df.to_csv(filepath, index=False, encoding='utf-8-sig')
                    logger.info(f"保存成功: {filepath} ({len(df)} 行)")
                    success_count += 1
                else:
                    logger.warning(f"股票 {symbol} 没有数据")

                # 延迟
                if self.delay > 0:
                    time.sleep(self.delay)

            except Exception as e:
                logger.error(f"下载 {symbol} 失败: {e}")
                error_count += 1

        logger.info(f"AKShare数据收集完成: 成功 {success_count}, 失败 {error_count}")
        return success_count > 0

    def collect_yahoo_data(self, symbols: List[str], start_date: str = None, end_date: str = None):
        """使用Yahoo Finance收集数据"""
        if not yf:
            logger.error("yfinance模块未安装")
            return False

        logger.info(f"开始使用Yahoo Finance收集数据: {symbols}")

        success_count = 0
        error_count = 0

        for symbol in symbols:
            try:
                logger.info(f"下载 {symbol} 数据...")

                # 使用yfinance下载股票数据
                ticker = yf.Ticker(symbol)
                start_date_formatted = start_date or "2020-01-01"
                end_date_formatted = end_date or datetime.datetime.now().strftime("%Y-%m-%d")

                # 下载历史数据
                df = ticker.history(start=start_date_formatted, end=end_date_formatted, interval="1d")

                if df is not None and not df.empty:
                    # 重置索引，使日期成为列
                    df = df.reset_index()

                    # 标准化列名
                    column_mapping = {
                        'Date': 'date',
                        'Open': 'open',
                        'High': 'high',
                        'Low': 'low',
                        'Close': 'close',
                        'Volume': 'volume',
                        'Adj Close': 'adj_close'
                    }
                    df = df.rename(columns=column_mapping)

                    # 保存数据
                    filename = f"{symbol}_yahoo.csv"
                    filepath = self.save_dir / filename
                    df.to_csv(filepath, index=False, encoding='utf-8-sig')
                    logger.info(f"保存成功: {filepath} ({len(df)} 行)")
                    success_count += 1
                else:
                    logger.warning(f"股票 {symbol} 没有数据")

                # 延迟
                if self.delay > 0:
                    time.sleep(self.delay)

            except Exception as e:
                logger.error(f"下载 {symbol} 失败: {e}")
                error_count += 1

        logger.info(f"Yahoo Finance数据收集完成: 成功 {success_count}, 失败 {error_count}")
        return success_count > 0


class DataCollectionManager:
    """数据收集管理器"""

    def __init__(self, save_dir="./data", delay=1.0):
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.delay = delay

        # 创建不同类型的子目录
        (self.save_dir / "akshare").mkdir(exist_ok=True)
        (self.save_dir / "yahoo").mkdir(exist_ok=True)
        (self.save_dir / "processed").mkdir(exist_ok=True)

    def get_cn_stocks(self) -> List[str]:
        """获取A股主要股票列表"""
        return [
            "000001.SZ",  # 平安银行
            "000002.SZ",  # 万科A
            "600000.SH",  # 浦发银行
            "600036.SH",  # 招商银行
            "600519.SH",  # 贵州茅台
            "000858.SZ",  # 五粮液
            "002415.SZ",  # 海康威视
            "300750.SZ"   # 宁德时代
        ]

    def get_us_stocks(self) -> List[str]:
        """获取美股主要股票列表"""
        return [
            "AAPL",   # Apple
            "MSFT",   # Microsoft
            "GOOGL",  # Alphabet
            "AMZN",   # Amazon
            "TSLA",   # Tesla
            "META",   # Meta
            "NVDA",   # NVIDIA
            "JPM",    # JPMorgan Chase
            "JNJ",    # Johnson & Johnson
            "V"       # Visa
        ]

    def get_indices(self) -> Dict[str, List[str]]:
        """获取指数列表"""
        return {
            "cn": ["000001.SH", "399001.SZ"],  # 上证指数、深证成指
            "us": ["^GSPC", "^DJI", "^IXIC"]   # S&P 500, Dow Jones, NASDAQ
        }

    def collect_all_data(self, start_date: str = None, end_date: str = None,
                         include_cn: bool = True, include_us: bool = True):
        """收集所有类型的数据"""
        logger.info("开始全面数据收集...")

        results = {}

        # 收集A股数据
        if include_cn:
            logger.info("=== 收集A股数据 ===")
            cn_collector = UniversalDataCollector(
                save_dir=self.save_dir / "akshare",
                delay=self.delay
            )
            cn_stocks = self.get_cn_stocks()[:5]  # 限制数量避免过多请求
            results['cn_stocks'] = cn_collector.collect_akshare_data(
                cn_stocks, start_date, end_date
            )

        # 收集美股数据
        if include_us:
            logger.info("=== 收集美股数据 ===")
            us_collector = UniversalDataCollector(
                save_dir=self.save_dir / "yahoo",
                delay=self.delay
            )
            us_stocks = self.get_us_stocks()[:5]  # 限制数量
            results['us_stocks'] = us_collector.collect_yahoo_data(
                us_stocks, start_date, end_date
            )

        # 收集指数数据
        logger.info("=== 收集指数数据 ===")
        indices = self.get_indices()
        if include_cn and 'cn' in indices:
            cn_indices = indices['cn']
            cn_collector = UniversalDataCollector(
                save_dir=self.save_dir / "akshare",
                delay=self.delay
            )
            results['cn_indices'] = cn_collector.collect_akshare_data(
                cn_indices, start_date, end_date
            )

        if include_us and 'us' in indices:
            us_indices = indices['us']
            us_collector = UniversalDataCollector(
                save_dir=self.save_dir / "yahoo",
                delay=self.delay
            )
            results['us_indices'] = us_collector.collect_yahoo_data(
                us_indices, start_date, end_date
            )

        # 输出总结
        logger.info("=== 数据收集总结 ===")
        for key, success in results.items():
            status = "成功" if success else "失败"
            logger.info(f"{key}: {status}")

        return results

    def show_environment_info(self):
        """显示环境信息"""
        print("=" * 60)
        print("通用数据收集器环境信息")
        print("=" * 60)
        print(f"Python版本: {sys.version}")
        print(f"工作目录: {Path.cwd()}")
        print(f"数据保存目录: {self.save_dir.absolute()}")
        print(f"Qlib环境: {'完整' if QLIB_AVAILABLE else '简化模式'}")
        print(f"AKShare模块: {'可用' if ak else '未安装'}")
        print(f"yfinance模块: {'可用' if yf else '未安装'}")
        print("=" * 60)


if __name__ == "__main__":
    # 创建管理器
    manager = DataCollectionManager()

    # 使用Fire CLI
    fire.Fire({
        "collect_all": manager.collect_all_data,
        "show_env": manager.show_environment_info,
        "get_cn_stocks": lambda: manager.get_cn_stocks(),
        "get_us_stocks": lambda: manager.get_us_stocks(),
    })