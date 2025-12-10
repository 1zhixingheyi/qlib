# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

import abc
import sys
import datetime
import importlib
from pathlib import Path

import fire
import pandas as pd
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
    from collector import AKShareCollector
    from normalize import (
        AKShareNormalizeCN1d, AKShareNormalizeCN1min,
        AKShareNormalizeUS1d, AKShareNormalizeUS1min
    )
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

    # 创建简化版本的AKShare收集器
    class SimpleAKShareCollector:
        def __init__(self, save_dir="./data", max_workers=1, max_collector_count=2, delay=1.0,
                     start=None, end=None, interval="1d", check_data_length=None,
                     limit_nums=None, region="CN"):
            self.save_dir = Path(save_dir)
            self.save_dir.mkdir(parents=True, exist_ok=True)
            self.delay = delay
            self.start = start
            self.end = end
            self.interval = interval
            self.limit_nums = limit_nums
            self.region = region.upper()

        def get_instrument_list(self):
            logger.info("使用简化的股票列表")
            # 返回一些主要股票用于测试
            return ["000001.SZ", "600036.SH", "600519.SH", "000858.SZ"]

        def collector_data(self):
            """简化的数据收集功能"""
            logger.info("开始收集数据...")
            import akshare as ak
            import time

            instruments = self.get_instrument_list()
            if self.limit_nums:
                instruments = instruments[:self.limit_nums]

            total_count = 0
            error_count = 0

            for symbol in instruments:
                try:
                    logger.info(f"下载 {symbol} 数据...")

                    # 转换日期格式
                    start_date = self.start.replace('-', '') if self.start else "20240101"
                    end_date = self.end.replace('-', '') if self.end else "20241231"

                    # 下载股票数据
                    df = ak.stock_zh_a_hist(symbol=symbol, start_date=start_date, end_date=end_date)

                    if df is not None and not df.empty:
                        # 保存数据
                        filename = f"{symbol}.csv"
                        filepath = self.save_dir / filename
                        df.to_csv(filepath, index=False, encoding='utf-8-sig')
                        logger.info(f"保存成功: {filepath} ({len(df)} 行)")
                        total_count += len(df)
                    else:
                        logger.warning(f"股票 {symbol} 没有数据")

                    # 延迟
                    if self.delay > 0:
                        time.sleep(self.delay)

                except Exception as e:
                    logger.error(f"下载 {symbol} 失败: {e}")
                    error_count += 1

            logger.info(f"数据收集完成: total {total_count}, error {error_count}")

    # 使用简化版本
    BaseRun = SimpleBaseRun
    Normalize = SimpleNormalize
    AKShareCollectorCN1d = SimpleAKShareCollector
    AKShareNormalizeCN1d = None
    AKShareNormalizeCN1min = None
    AKShareNormalizeUS1d = None
    AKShareNormalizeUS1min = None


class Run(BaseRun):
    """
    AKShare数据收集运行器

    支持的功能:
    - 多区域数据收集（中国A股、美股）
    - 多频率数据（日线、分钟级）
    - 数据标准化处理
    - 增量更新支持
    """

    def __init__(
        self,
        source_dir=None,
        normalize_dir=None,
        max_workers=1,
        interval="1d",
        region="CN"  # 使用字符串而不是REGION_CN变量
    ):
        """
        初始化AKShare数据收集运行器

        Parameters
        ----------
        source_dir: str
            原始数据保存目录
        normalize_dir: str
            标准化数据保存目录
        max_workers: int
            并发工作线程数，默认1（AKShare建议较低并发）
        interval: str
            数据频率，支持[1min, 1d]，默认1d
        region: str
            数据区域，支持[CN, US]，默认CN
        """
        super().__init__(source_dir, normalize_dir, max_workers, interval)
        self.region = region.upper()

    @property
    def collector_class_name(self):
        """获取收集器类名"""
        return f"AKShareCollector{self.region.upper()}{self.interval}"

    @property
    def normalize_class_name(self):
        """获取标准化处理器类名"""
        return f"AKShareNormalize{self.region.upper()}{self.interval}"

    @property
    def default_base_dir(self) -> [Path, str]:
        """默认基础目录"""
        return CUR_DIR

    def download_data(
        self,
        max_collector_count=2,
        delay=1.0,
        start=None,
        end=None,
        check_data_length=None,
        limit_nums=None,
        data_types=None,
        **kwargs
    ):
        """
        下载数据

        Parameters
        ----------
        max_collector_count: int
            最大收集重试次数，默认2
        delay: float
            请求延迟，默认1.0秒（AKShare建议较高延迟避免被限制）
        start: str
            开始日期，格式YYYY-MM-DD
        end: str
            结束日期，格式YYYY-MM-DD
        check_data_length: int
            检查数据长度
        limit_nums: int
            调试用限制数量
        data_types: list
            数据类型列表，支持['stock', 'index', 'fund']，默认['stock']

        Notes
        -----
        AKShare使用建议：
        - delay建议设置>=1.0秒，避免请求过快被限制
        - max_workers建议设置为1，保证稳定性
        - 数据类型说明：
            stock: 股票数据
            index: 指数数据
            fund: 基金数据

        Examples
        ---------
        # 下载A股日线数据
        $ python run.py download_data --region CN --interval 1d --delay 1.0 --start 2023-01-01 --end 2023-12-31

        # 下载美股日线数据
        $ python run.py download_data --region US --interval 1d --delay 1.0 --start 2023-01-01 --end 2023-12-31

        # 下载A股分钟数据（注意数据量较大）
        $ python run.py download_data --region CN --interval 1min --delay 2.0 --start 2023-12-01 --end 2023-12-31 --limit_nums 10
        """
        logger.info(f"Starting AKShare data download for {self.region} {self.interval} data...")
        logger.info(f"Delay: {delay}s, Max workers: {self.max_workers}")

        # 设置默认数据类型
        if data_types is None:
            data_types = ['stock']

        # 验证数据类型
        valid_types = ['stock', 'index', 'fund']
        data_types = [dt for dt in data_types if dt in valid_types]

        if not data_types:
            logger.warning("No valid data types specified, using 'stock' as default")
            data_types = ['stock']

        logger.info(f"Data types to download: {data_types}")

        try:
            # 导入收集器类
            self._cur_module = importlib.import_module("collector")
            collector_class = getattr(self._cur_module, self.collector_class_name)

            # 创建收集器实例
            collector = collector_class(
                self.source_dir,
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

            # 下载不同类型的数据
            for data_type in data_types:
                logger.info(f"Downloading {data_type} data...")
                if data_type == 'stock':
                    collector.collector_data()
                elif data_type == 'index':
                    collector.download_index_data()
                elif data_type == 'fund':
                    # 基金数据需要特殊处理
                    collector.download_fund_data()

                logger.info(f"Finished downloading {data_type} data")

            logger.info("AKShare data download completed successfully")

        except Exception as e:
            logger.error(f"Failed to download data: {e}")
            raise

    def normalize_data(
        self,
        date_field_name: str = "date",
        symbol_field_name: str = "symbol",
        end_date: str = None,
        qlib_data_1d_dir: str = None,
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
        qlib_data_1d_dir: str
            1d qlib数据目录（分钟级数据必需）

        Examples
        ---------
        # 标准化A股日线数据
        $ python run.py normalize_data --region CN --interval 1d

        # 标准化A股分钟数据
        $ python run.py normalize_data --region CN --interval 1min --qlib_data_1d_dir /path/to/1d/data
        """
        logger.info(f"Starting AKShare data normalization for {self.region} {self.interval} data...")

        if self.interval.lower() == "1min":
            if qlib_data_1d_dir is None or not Path(qlib_data_1d_dir).expanduser().exists():
                raise ValueError(
                    "For 1min data normalization, qlib_data_1d_dir parameter must be provided"
                )

        try:
            # 导入标准化类
            self._cur_module = importlib.import_module("normalize")
            normalize_class = getattr(self._cur_module, self.normalize_class_name)

            # 设置标准化参数
            normalize_kwargs = {
                'date_field_name': date_field_name,
                'symbol_field_name': symbol_field_name,
                **kwargs
            }

            if self.interval.lower() == "1min":
                normalize_kwargs['qlib_data_1d_dir'] = qlib_data_1d_dir

            # 创建标准化处理器
            yc = Normalize(
                source_dir=self.source_dir,
                target_dir=self.normalize_dir,
                normalize_class=normalize_class,
                max_workers=self.max_workers,
                **normalize_kwargs
            )

            # 执行标准化
            yc.normalize()

            logger.info("AKShare data normalization completed successfully")

        except Exception as e:
            logger.error(f"Failed to normalize data: {e}")
            raise

    def download_today_data(
        self,
        max_collector_count=2,
        delay=1.0,
        check_data_length=None,
        limit_nums=None,
        data_types=None,
    ):
        """
        下载今日数据

        Parameters
        ----------
        max_collector_count: int
            最大收集重试次数，默认2
        delay: float
            请求延迟，默认1.0秒
        check_data_length: int
            检查数据长度
        limit_nums: int
            调试用限制数量
        data_types: list
            数据类型列表

        Examples
        ---------
        # 下载今日A股数据
        $ python run.py download_today_data --region CN --interval 1d --delay 1.0
        """
        start = datetime.datetime.now().date()
        end = pd.Timestamp(start + pd.Timedelta(days=1)).date()

        logger.info(f"Downloading today's data: {start} to {end}")

        self.download_data(
            max_collector_count=max_collector_count,
            delay=delay,
            start=start.strftime("%Y-%m-%d"),
            end=end.strftime("%Y-%m-%d"),
            check_data_length=check_data_length,
            limit_nums=limit_nums,
            data_types=data_types
        )

    def download_multiple_data_types(
        self,
        max_collector_count=2,
        delay=1.0,
        start=None,
        end=None,
        check_data_length=None,
        limit_nums=None,
    ):
        """
        下载多种类型的数据（股票、指数、基金）

        Parameters
        ----------
        max_collector_count: int
            最大收集重试次数
        delay: float
            请求延迟
        start: str
            开始日期
        end: str
            结束日期
        check_data_length: int
            检查数据长度
        limit_nums: int
            调试用限制数量

        Examples
        ---------
        # 下载所有类型的数据
        $ python run.py download_multiple_data_types --region CN --start 2023-01-01 --end 2023-01-31
        """
        data_types = ['stock', 'index', 'fund']
        self.download_data(
            max_collector_count=max_collector_count,
            delay=delay,
            start=start,
            end=end,
            check_data_length=check_data_length,
            limit_nums=limit_nums,
            data_types=data_types
        )

    def update_data(
        self,
        days_back: int = 7,
        max_collector_count=2,
        delay=1.0,
        check_data_length=None,
    ):
        """
        增量更新数据（下载最近N天的数据）

        Parameters
        ----------
        days_back: int
            回溯天数，默认7天
        max_collector_count: int
            最大收集重试次数
        delay: float
            请求延迟
        check_data_length: int
            检查数据长度

        Examples
        ---------
        # 更新最近7天的数据
        $ python run.py update_data --region CN --days_back 7

        # 更新最近30天的数据
        $ python run.py update_data --region CN --days_back 30
        """
        end_date = datetime.datetime.now().date()
        start_date = end_date - datetime.timedelta(days=days_back)

        logger.info(f"Updating data from {start_date} to {end_date}")

        self.download_data(
            max_collector_count=max_collector_count,
            delay=delay,
            start=start_date.strftime("%Y-%m-%d"),
            end=end_date.strftime("%Y-%m-%d"),
            check_data_length=check_data_length
        )


if __name__ == "__main__":
    fire.Fire(Run)