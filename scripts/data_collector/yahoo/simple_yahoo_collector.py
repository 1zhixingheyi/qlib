#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
简化版Yahoo数据收集器
支持在没有完整Qlib环境的情况下运行
"""

import abc
import sys
import time
import datetime
from pathlib import Path
from typing import List

import fire
import pandas as pd
import yfinance as yf
from loguru import logger

# 确保能找到Qlib模块
try:
    from qlib.constant import REG_CN as REGION_CN
except ImportError:
    # 如果无法导入，使用默认值
    REGION_CN = "CN"
    logger.warning("无法导入qlib.constant，使用默认值")

CUR_DIR = Path(__file__).resolve().parent
# 添加data_collector目录到Python路径
data_collector_root = CUR_DIR.parent
sys.path.insert(0, str(data_collector_root))

# 确保能找到项目根目录
project_root = CUR_DIR.parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    # 首先尝试导入完整的Qlib依赖模块
    from base import BaseRun, Normalize
    from collector import YahooCollector
    from normalize import YahooNormalizeCN1d, YahooNormalizeUS1d
    logger.info("完整Qlib环境导入成功")
except ImportError as e:
    logger.warning(f"完整Qlib环境不可用: {e}")
    logger.info("使用简化模式（不依赖C++扩展）")

    # 创建简化版本的类，不依赖需要编译的Qlib模块
    class SimpleBaseRun:
        def __init__(self, source_dir=None, normalize_dir=None, max_workers=1, interval="1d"):
            self.source_dir = source_dir or "./source_data"
            self.normalize_dir = normalize_dir or "./normalize_data"
            self.max_workers = max_workers
            self.interval = interval

        @property
        def default_base_dir(self):
            return Path(__file__).resolve().parent

    class SimpleNormalize:
        def __init__(self, source_dir, target_dir, normalize_class, max_workers=1, **kwargs):
            self.source_dir = source_dir
            self.target_dir = target_dir
            self.normalize_class = normalize_class
            self.max_workers = max_workers
            self.kwargs = kwargs

        def normalize(self):
            logger.info("简化模式：数据标准化功能暂不可用")
            logger.info("请手动将数据复制到Qlib格式目录")

    # 创建简化版本的Yahoo收集器
    class SimpleYahooCollector:
        def __init__(self, save_dir="./data", max_workers=1, max_collector_count=3, delay=1.0,
                     start=None, end=None, interval="1d", check_data_length=None,
                     limit_nums=None, region="US"):
            self.save_dir = Path(save_dir)
            self.save_dir.mkdir(parents=True, exist_ok=True)
            self.delay = delay
            self.start = start
            self.end = end
            self.interval = interval
            self.limit_nums = limit_nums
            self.region = region.upper()

        def get_instrument_list(self):
            """获取股票列表"""
            if self.region == "CN":
                # 中国A股主要股票
                return [
                    "000001.SZ", "000002.SZ", "600000.SH", "600036.SH",
                    "600519.SH", "000858.SZ", "002415.SZ", "300750.SZ"
                ]
            elif self.region == "US":
                # 美股主要股票
                return [
                    "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA",
                    "META", "NVDA", "JPM", "JNJ", "V"
                ]
            else:
                logger.warning(f"不支持的区域: {self.region}")
                return []

        def collector_data(self):
            """简化的数据收集功能"""
            logger.info("开始收集Yahoo数据...")

            instruments = self.get_instrument_list()
            if self.limit_nums:
                instruments = instruments[:self.limit_nums]

            total_count = 0
            error_count = 0

            for symbol in instruments:
                try:
                    logger.info(f"下载 {symbol} 数据...")

                    # 使用yfinance下载股票数据
                    ticker = yf.Ticker(symbol)

                    # 转换日期格式
                    start_date = self.start or "2020-01-01"
                    end_date = self.end or datetime.datetime.now().strftime("%Y-%m-%d")

                    # 下载历史数据
                    df = ticker.history(start=start_date, end=end_date, interval=self.interval)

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
                        filename = f"{symbol}.csv"
                        filepath = self.save_dir / filename
                        df.to_csv(filepath, index=False, encoding='utf-8-sig')
                        logger.info(f"保存成功: {filepath} ({len(df)} 行)")
                        total_count += len(df)
                    else:
                        logger.warning(f"股票 {symbol} 没有数据")

                    # 延迟，避免请求过快
                    if self.delay > 0:
                        time.sleep(self.delay)

                except Exception as e:
                    logger.error(f"下载 {symbol} 失败: {e}")
                    error_count += 1

            logger.info(f"数据收集完成: total {total_count}, error {error_count}")

        def download_index_data(self):
            """下载指数数据"""
            logger.info("下载指数数据...")

            if self.region == "CN":
                # 中国指数
                indices = ["^SSEC", "000300.SS", "399001.SZ"]
            elif self.region == "US":
                # 美国指数
                indices = ["^GSPC", "^DJI", "^IXIC"]
            else:
                logger.warning(f"不支持的区域: {self.region}")
                return

            for index in indices:
                try:
                    logger.info(f"下载指数 {index}...")

                    ticker = yf.Ticker(index)
                    start_date = self.start or "2020-01-01"
                    end_date = self.end or datetime.datetime.now().strftime("%Y-%m-%d")

                    df = ticker.history(start=start_date, end=end_date, interval=self.interval)

                    if df is not None and not df.empty:
                        df = df.reset_index()

                        # 重命名列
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
                        filename = f"index_{index.replace('^', '')}.csv"
                        filepath = self.save_dir / filename
                        df.to_csv(filepath, index=False, encoding='utf-8-sig')
                        logger.info(f"指数数据保存成功: {filepath} ({len(df)} 行)")

                    if self.delay > 0:
                        time.sleep(self.delay)

                except Exception as e:
                    logger.error(f"下载指数 {index} 失败: {e}")

    # 使用简化版本
    BaseRun = SimpleBaseRun
    Normalize = SimpleNormalize
    YahooCollectorCN1d = SimpleYahooCollector
    YahooCollectorUS1d = SimpleYahooCollector
    YahooNormalizeCN1d = None
    YahooNormalizeUS1d = None


class Run(BaseRun):
    """
    Yahoo数据收集运行器

    支持的功能:
    - 多区域数据收集（中国A股、美股）
    - 多频率数据（日线、分钟级）
    - 数据标准化处理
    - 指数数据下载
    """

    def __init__(
        self,
        source_dir=None,
        normalize_dir=None,
        max_workers=1,
        interval="1d",
        region="US"  # Yahoo主要提供美股数据
    ):
        """
        初始化Yahoo数据收集运行器

        Parameters
        ----------
        source_dir: str
            原始数据保存目录
        normalize_dir: str
            标准化数据保存目录
        max_workers: int
            并发工作线程数，默认1
        interval: str
            数据频率，支持[1d, 1wk, 1mo]，默认1d
        region: str
            数据区域，支持[CN, US]，默认US
        """
        super().__init__(source_dir, normalize_dir, max_workers, interval)
        self.region = region.upper()

    @property
    def collector_class_name(self):
        """获取收集器类名"""
        return f"YahooCollector{self.region.upper()}{self.interval}"

    @property
    def normalize_class_name(self):
        """获取标准化处理器类名"""
        return f"YahooNormalize{self.region.upper()}{self.interval}"

    @property
    def default_base_dir(self):
        """默认基础目录"""
        return CUR_DIR

    def download_data(
        self,
        max_collector_count=3,
        delay=1.0,
        start=None,
        end=None,
        check_data_length=None,
        limit_nums=None,
        include_index=True,
        **kwargs
    ):
        """
        下载数据

        Parameters
        ----------
        max_collector_count: int
            最大收集重试次数，默认3
        delay: float
            请求延迟，默认1.0秒
        start: str
            开始日期，格式YYYY-MM-DD
        end: str
            结束日期，格式YYYY-MM-DD
        check_data_length: int
            检查数据长度
        limit_nums: int
            调试用限制数量
        include_index: bool
            是否包含指数数据，默认True

        Examples
        ---------
        # 下载美股日线数据
        python simple_yahoo_collector.py download_data --region US --interval 1d --start 2023-01-01 --end 2023-12-31

        # 下载A股数据（Yahoo支持的A股有限）
        python simple_yahoo_collector.py download_data --region CN --interval 1d --delay 1.0
        """
        logger.info(f"Starting Yahoo data download for {self.region} {self.interval} data...")
        logger.info(f"Delay: {delay}s, Max workers: {self.max_workers}")

        try:
            # 创建收集器实例
            collector = YahooCollectorCN1d if self.region == "CN" else YahooCollectorUS1d(
                save_dir=self.source_dir,
                max_workers=self.max_workers,
                max_collector_count=max_collector_count,
                delay=delay,
                start=start,
                end=end,
                interval=self.interval,
                check_data_length=check_data_length,
                limit_nums=limit_nums,
                region=self.region
            )

            # 下载股票数据
            collector.collector_data()

            # 下载指数数据（可选）
            if include_index:
                collector.download_index_data()

            logger.info("Yahoo data download completed successfully")

        except Exception as e:
            logger.error(f"Failed to download data: {e}")
            raise

    def normalize_data(
        self,
        date_field_name: str = "date",
        symbol_field_name: str = "symbol",
        end_date: str = None,
        **kwargs
    ):
        """
        标准化数据

        Parameters
        ----------
        date_field_name: str
            日期字段名称，默认date
        symbol_field_name: str
            代码字段名称，默认symbol
        end_date: str
            结束日期

        Examples
        ---------
        # 标准化美股日线数据
        python simple_yahoo_collector.py normalize_data --region US --interval 1d
        """
        logger.info(f"Starting Yahoo data normalization for {self.region} {self.interval} data...")

        try:
            # 在简化模式下提供提示
            if hasattr(Normalize, '__name__') and Normalize.__name__ == 'SimpleNormalize':
                logger.warning("简化模式：请手动将数据转换为Qlib格式")
                logger.info("可以参考以下步骤：")
                logger.info("1. 确保数据包含字段: date, open, high, low, close, volume")
                logger.info("2. 使用scripts/dump_bin.py转换为Qlib二进制格式")
                return

            # 完整模式的标准化处理
            normalize_class = YahooNormalizeCN1d if self.region == "CN" else YahooNormalizeUS1d

            yc = Normalize(
                source_dir=self.source_dir,
                target_dir=self.normalize_dir,
                normalize_class=normalize_class,
                max_workers=self.max_workers,
                **kwargs
            )

            yc.normalize()
            logger.info("Yahoo data normalization completed successfully")

        except Exception as e:
            logger.error(f"Failed to normalize data: {e}")
            raise


if __name__ == "__main__":
    fire.Fire(Run)