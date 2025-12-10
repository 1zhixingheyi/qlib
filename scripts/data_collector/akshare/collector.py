# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

import abc
import sys
import time
import datetime
import importlib
from abc import ABC
from pathlib import Path
from typing import Iterable, List, Optional

import fire
import numpy as np
import pandas as pd
from loguru import logger
from dateutil.tz import tzlocal

import qlib
from qlib.data import D
from qlib.utils import code_to_fname, fname_to_code, exists_qlib_data
from qlib.constant import REG_CN as REGION_CN

# 尝试导入AKShare,如果失败则给出警告
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    logger.warning("AKShare not installed. Please install with: pip install akshare")
    AKSHARE_AVAILABLE = False

CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))
from data_collector.base import BaseCollector, BaseNormalize, BaseRun, Normalize
from data_collector.config_manager import get_config_manager
from data_collector.utils import (
    deco_retry,
    get_calendar_list,
    get_hs_stock_symbols,
    get_us_stock_symbols,
    get_in_stock_symbols,
    get_br_stock_symbols,
    generate_minutes_calendar_from_daily,
    calc_adjusted_price,
)


class AKShareCollector(BaseCollector):
    """
    AKShare数据收集器基类

    AKShare是一个开源的金融数据接口库,提供A股、港股、美股、期货、基金、宏观经济等多种数据
    官网文档: https://akshare.akfamily.xyz/data/stock/stock.html

    Features:
    - 完全免费开源
    - 接口丰富,数据类型多样
    - 支持A股、港股、美股、期货等
    - 实时和历史数据支持
    - 中文文档完善
    - 统一配置管理(ConfigManager)
    """

    def __init__(
        self,
        save_dir: [str, Path],
        start=None,
        end=None,
        interval="1d",
        max_workers=None,
        max_collector_count=None,
        delay=None,
        check_data_length: int = None,
        limit_nums: int = None,
        region="CN",
    ):
        """
        AKShare数据收集器初始化

        Parameters
        ----------
        save_dir: str
            数据保存目录(如果为"default"则从环境变量读取)
        max_workers: int, optional
            并发工作线程数(如果为None则从环境变量读取)
        max_collector_count: int, optional
            最大收集重试次数(如果为None则从环境变量读取)
        delay: float, optional
            请求延迟(如果为None则从环境变量读取)
        interval: str
            数据频率,支持[1min, 1d],默认1d
        start: str
            开始日期,默认None
        end: str
            结束日期,默认None
        check_data_length: int
            检查数据长度,默认None
        limit_nums: int
            调试用限制数量,默认None
        region: str
            数据区域,支持[CN, US, HK],默认CN
        """
        # 获取配置管理器
        self.config_manager = get_config_manager()
        akshare_config = self.config_manager.get_akshare_config()

        # 如果save_dir为"default",使用配置中的目录
        if save_dir == "default":
            save_dir = akshare_config['save_dir']

        # 应用配置管理器中的配置
        if max_workers is None:
            max_workers = akshare_config['max_workers']
        if max_collector_count is None:
            max_collector_count = akshare_config['max_collector_count']
        if delay is None:
            delay = akshare_config['delay']
        if check_data_length is None:
            check_data_length = akshare_config['check_data_length']
        if limit_nums is None:
            limit_nums = akshare_config['limit_nums']
        if region == "CN":
            region = akshare_config['default_region']

        # 存储配置供其他方法使用
        self.akshare_config = akshare_config
        self.region = region

        # 调用父类初始化
        super(AKShareCollector, self).__init__(
            save_dir=save_dir,
            start=start,
            end=end,
            interval=interval,
            max_workers=max_workers,
            max_collector_count=max_collector_count,
            delay=delay,
            check_data_length=check_data_length,
            limit_nums=limit_nums,
        )
        
        if not AKSHARE_AVAILABLE:
            raise ImportError("AKShare is required. Please install with: pip install akshare")

        # 先设置region,确保在父类初始化前可用
        self.region = region.upper()

        # 延迟初始化时间设置,等到父类初始化完成后再调用
        self._timezone_cached = None

        super(AKShareCollector, self).__init__(
            save_dir=save_dir,
            start=start,
            end=end,
            interval=interval,
            max_workers=max_workers,
            max_collector_count=max_collector_count,
            delay=delay,
            check_data_length=check_data_length,
            limit_nums=limit_nums,
        )

        self.init_datetime()

    def init_datetime(self):
        """初始化时间设置
        """        
        if self.interval == self.INTERVAL_1min:
            self.start_datetime = max(self.start_datetime, self.DEFAULT_START_DATETIME_1MIN)
        elif self.interval == self.INTERVAL_1d:
            pass
        else:
            raise ValueError(f"interval error: {self.interval}")

        self.start_datetime = self.convert_datetime(self.start_datetime, self._timezone)
        self.end_datetime = self.convert_datetime(self.end_datetime, self._timezone)

    @staticmethod
    def convert_datetime(dt: [pd.Timestamp, datetime.date, str], timezone):
        """转换时间到指定时区"""
        try:
            dt = pd.Timestamp(dt, tz=timezone).timestamp()
            dt = pd.Timestamp(dt, tz=tzlocal(), unit="s")
        except ValueError as e:
            logger.warning(f"Time conversion error: {e}")
        return dt

    @property
    @abc.abstractmethod
    def _timezone(self):
        """获取时区信息"""
        raise NotImplementedError("rewrite _timezone")

    def get_stock_symbols(self) -> List[str]:
        """获取股票代码列表"""
        if self.region == "CN":
            # 使用配置化的延迟参数
            page_delay = self.akshare_config.get('symbol_page_delay', 1.0)  # 默认1秒
            retry_delay = self.akshare_config.get('symbol_retry_delay', 3.0)  # 默认3秒
            logger.info(f"Using page delay: {page_delay}s, retry delay: {retry_delay}s for CN symbols")
            return get_hs_stock_symbols(page_delay=page_delay, retry_delay=retry_delay)
        elif self.region == "US":
            return get_us_stock_symbols()
        elif self.region == "HK":
            # AKShare港股代码,需要获取港股代码列表
            try:
                hk_stock_df = ak.stock_hk_spot_em()
                return hk_stock_df['代码'].tolist()
            except Exception as e:
                logger.warning(f"Failed to get HK stock symbols: {e}")
                return []
        else:
            raise ValueError(f"Unsupported region: {self.region}")

    def get_data_from_remote(
        self,
        symbol: str,
        interval: str,
        start_datetime: pd.Timestamp,
        end_datetime: pd.Timestamp,
        data_type: str = "stock"
    ) -> pd.DataFrame:
        """
        从AKShare获取远程数据

        Parameters
        ----------
        symbol: str
            股票代码
        interval: str
            数据频率
        start_datetime: pd.Timestamp
            开始时间
        end_datetime: pd.Timestamp
            结束时间
        data_type: str
            数据类型, 支持[stock, index, fund]
        """
        error_msg = f"{symbol}-{interval}-{start_datetime}-{end_datetime}-{data_type}"

        # 格式化日期
        start_date = start_datetime.strftime("%Y%m%d")
        end_date = end_datetime.strftime("%Y%m%d")

        try:
            if data_type == "stock":
                if self.region == "CN":
                    return self._get_cn_stock_data(symbol, interval, start_date, end_date)
                elif self.region == "US":
                    return self._get_us_stock_data(symbol, interval, start_date, end_date)
                elif self.region == "HK":
                    return self._get_hk_stock_data(symbol, interval, start_date, end_date)
            elif data_type == "index":
                return self._get_index_data(symbol, interval, start_date, end_date)
            elif data_type == "fund":
                return self._get_fund_data(symbol, interval, start_date, end_date)
            else:
                raise ValueError(f"Unsupported data_type: {data_type}")

        except Exception as e:
            logger.warning(f"get data error: {error_msg}:{e}")
            return pd.DataFrame()

    def _get_cn_stock_data(self, symbol: str, interval: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取A股数据"""
        # 移除代码中的交易所后缀
        ak_symbol = symbol.split('.')[0] if '.' in symbol else symbol

        if interval == self.INTERVAL_1d:
            # 日线数据
            df = ak.stock_zh_a_hist(
                symbol=ak_symbol,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"  # 前复权
            )
        elif interval == self.INTERVAL_1min:
            # 分钟级数据
            df = ak.stock_zh_a_hist_min_em(
                symbol=ak_symbol,
                start_date=start_date,
                end_date=end_date,
                period="1",
                adjust="qfq"
            )
        else:
            raise ValueError(f"Unsupported interval: {interval}")

        if df is not None and not df.empty:
            df = self._normalize_cn_stock_columns(df, interval)
            df['symbol'] = symbol

        return df

    def _get_us_stock_data(self, symbol: str, interval: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取美股数据"""
        if interval == self.INTERVAL_1d:
            # 美股日线数据
            df = ak.stock_us_hist(
                symbol=symbol,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"
            )
        elif interval == self.INTERVAL_1min:
            # 美股分钟数据(可能需要不同的接口)
            logger.warning(f"US 1min data may not be fully supported by AKShare for {symbol}")
            return pd.DataFrame()
        else:
            raise ValueError(f"Unsupported interval: {interval}")

        if df is not None and not df.empty:
            df = self._normalize_us_stock_columns(df, interval)
            df['symbol'] = symbol

        return df

    def _get_hk_stock_data(self, symbol: str, interval: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取港股数据"""
        if interval == self.INTERVAL_1d:
            df = ak.stock_hk_hist(
                symbol=symbol,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"
            )
        elif interval == self.INTERVAL_1min:
            # 港股分钟数据
            logger.warning(f"HK 1min data may not be fully supported by AKShare for {symbol}")
            return pd.DataFrame()
        else:
            raise ValueError(f"Unsupported interval: {interval}")

        if df is not None and not df.empty:
            df = self._normalize_hk_stock_columns(df, interval)
            df['symbol'] = symbol

        return df

    def _get_index_data(self, symbol: str, interval: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取指数数据"""
        if self.region == "CN":
            # A股指数数据
            df = ak.stock_zh_index_daily(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date
            )
        elif self.region == "US":
            # 美股指数数据
            df = ak.stock_us_index_daily(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date
            )
        else:
            raise ValueError(f"Index data not supported for region: {self.region}")

        if df is not None and not df.empty:
            df = self._normalize_index_columns(df, interval)
            df['symbol'] = symbol

        return df

    def _get_fund_data(self, symbol: str, interval: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取基金数据"""
        if interval == self.INTERVAL_1d:
            # 基金净值数据
            df = ak.fund_etf_hist_em(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date
            )
        else:
            raise ValueError(f"Fund data only supports daily interval")

        if df is not None and not df.empty:
            df = self._normalize_fund_columns(df, interval)
            df['symbol'] = symbol

        return df

    def _normalize_cn_stock_columns(self, df: pd.DataFrame, interval: str) -> pd.DataFrame:
        """标准化A股数据列名"""
        if df.empty:
            return df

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
            '换手率': 'turnover',
            '时间': 'date'  # 分钟数据的日期列
        }

        df = df.rename(columns=column_mapping)

        # 确保必要列存在
        required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        for col in required_columns:
            if col not in df.columns:
                if col == 'volume' and '成交量' in df.columns:
                    df[col] = df['成交量']
                else:
                    logger.warning(f"Missing column {col} in CN stock data")

        return df

    def _normalize_us_stock_columns(self, df: pd.DataFrame, interval: str) -> pd.DataFrame:
        """标准化美股数据列名"""
        if df.empty:
            return df

        column_mapping = {
            'date': 'date',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'volume': 'volume',
            'adj_close': 'adj_close'
        }

        df = df.rename(columns=column_mapping)

        # 确保必要列存在
        required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        for col in required_columns:
            if col not in df.columns:
                logger.warning(f"Missing column {col} in US stock data")

        return df

    def _normalize_hk_stock_columns(self, df: pd.DataFrame, interval: str) -> pd.DataFrame:
        """标准化港股数据列名"""
        if df.empty:
            return df

        # 港股数据列名映射
        column_mapping = {
            '日期': 'date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume',
            '成交额': 'amount',
            '涨跌幅': 'pct_change'
        }

        df = df.rename(columns=column_mapping)

        # 确保必要列存在
        required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        for col in required_columns:
            if col not in df.columns:
                logger.warning(f"Missing column {col} in HK stock data")

        return df

    def _normalize_index_columns(self, df: pd.DataFrame, interval: str) -> pd.DataFrame:
        """标准化指数数据列名"""
        if df.empty:
            return df

        column_mapping = {
            'date': 'date',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'volume': 'volume',
            'amount': 'amount'
        }

        df = df.rename(columns=column_mapping)

        # 确保必要列存在
        required_columns = ['date', 'open', 'high', 'low', 'close']
        for col in required_columns:
            if col not in df.columns:
                logger.warning(f"Missing column {col} in index data")

        return df

    def _normalize_fund_columns(self, df: pd.DataFrame, interval: str) -> pd.DataFrame:
        """标准化基金数据列名"""
        if df.empty:
            return df

        column_mapping = {
            '日期': 'date',
            '净值': 'close',
            '累计净值': 'cumulative_net_value',
            '涨跌幅': 'pct_change'
        }

        df = df.rename(columns=column_mapping)

        # 对于基金,只有净值数据,其他列设为净值
        if 'open' not in df.columns:
            df['open'] = df.get('close', df.get('净值'))
        if 'high' not in df.columns:
            df['high'] = df.get('close', df.get('净值'))
        if 'low' not in df.columns:
            df['low'] = df.get('close', df.get('净值'))
        if 'volume' not in df.columns:
            df['volume'] = 0  # 基金没有成交量

        return df

    def get_data(
        self, symbol: str, interval: str, start_datetime: pd.Timestamp, end_datetime: pd.Timestamp
    ) -> pd.DataFrame:
        """
        获取数据的主要方法

        Parameters
        ----------
        symbol: str
            股票代码
        interval: str
            数据频率
        start_datetime: pd.Timestamp
            开始时间
        end_datetime: pd.Timestamp
            结束时间

        Returns
        -------
        pd.DataFrame
            标准化的数据格式
        """
        @deco_retry(retry_sleep=self.akshare_config['delay'], retry=self.akshare_config['max_retries'])
        def _get_simple_data(start_dt, end_dt):
            self.sleep()
            return self.get_data_from_remote(symbol, interval, start_dt, end_dt, "stock")

        if interval == self.INTERVAL_1d:
            try:
                df = _get_simple_data(start_datetime, end_datetime)
            except Exception as e:
                logger.warning(f"Failed to get daily data for {symbol}: {e}")
                df = pd.DataFrame()
        elif interval == self.INTERVAL_1min:
            # 分钟级数据需要分段获取以避免数据量过大
            _res = []
            _start = start_datetime
            while _start < end_datetime:
                _tmp_end = min(_start + pd.Timedelta(days=7), end_datetime)
                try:
                    _resp = _get_simple_data(_start, _tmp_end)
                    if not _resp.empty:
                        _res.append(_resp)
                except Exception as e:
                    logger.warning(f"Failed to get minute data for {symbol} from {_start} to {_tmp_end}: {e}")
                _start = _tmp_end

            if _res:
                df = pd.concat(_res, sort=False).sort_values(["symbol", "date"])
            else:
                df = pd.DataFrame()
        else:
            raise ValueError(f"cannot support {self.interval}")

        return df


class AKShareCollectorCN(AKShareCollector, ABC):
    """中国A股数据收集器"""

    def get_instrument_list(self):
        """获取A股股票代码列表"""
        logger.info("get CN stock symbols from AKShare...")
        try:
            symbols = self.get_stock_symbols()
            # 添加一些主要指数
            index_symbols = ['sh000001', 'sz399001', 'sz399006', 'sh000300']  # 上证指数、深证成指、创业板指、沪深300
            all_symbols = symbols + index_symbols
            logger.info(f"get {len(all_symbols)} symbols (including {len(index_symbols)} indexes).")
            return all_symbols
        except Exception as e:
            logger.error(f"Failed to get CN stock symbols: {e}")
            # 如果获取股票列表失败,返回一些主要的股票代码作为备用
            logger.info("Using fallback stock symbols...")
            fallback_symbols = [
                # 主要银行股
                '000001.SZ', '000002.SZ', '600036.SH', '600000.SH',
                # 主要科技股
                '000858.SZ', '002415.SZ', '300059.SZ', '300750.SZ',
                # 主要消费股
                '600519.SH', '000858.SZ', '002594.SZ', '600276.SH',
                # 主要指数
                'sh000001', 'sz399001', 'sz399006', 'sh000300'
            ]
            logger.info(f"Using {len(fallback_symbols)} fallback symbols.")
            return fallback_symbols

    def normalize_symbol(self, symbol):
        """标准化股票代码格式"""
        if '.' in symbol:
            # 已经有交易所后缀,直接返回
            return symbol
        elif symbol.startswith(('sh', 'sz')):
            # 转换为AKShare格式
            if symbol.startswith('sh'):
                return symbol[2:] + '.SH'
            elif symbol.startswith('sz'):
                return symbol[2:] + '.SZ'
        else:
            # 假设是数字代码,需要确定交易所
            if symbol.startswith('6'):
                return symbol + '.SH'  # 6开头通常是上交所
            elif symbol.startswith(('0', '3')):
                return symbol + '.SZ'  # 0,3开头通常是深交所
            else:
                return symbol  # 保持原样
        return symbol

    @property
    def _timezone(self):
        return "Asia/Shanghai"


class AKShareCollectorCN1d(AKShareCollectorCN):
    """中国A股日线数据收集器"""

    def download_index_data(self):
        """下载主要指数数据"""
        logger.info("Downloading CN index data...")
        index_list = {
            '000001.SH': '上证指数',
            '399001.SZ': '深证成指',
            '399006.SZ': '创业板指',
            '000300.SH': '沪深300'
        }

        for index_code, index_name in index_list.items():
            try:
                logger.info(f"Downloading {index_name} ({index_code})...")
                df = self.get_data_from_remote(
                    index_code,
                    self.INTERVAL_1d,
                    self.start_datetime,
                    self.end_datetime,
                    "index"
                )

                if not df.empty:
                    symbol = self.normalize_symbol(index_code)
                    symbol = code_to_fname(symbol)
                    file_path = self.save_dir.joinpath(f"{symbol}.csv")

                    if file_path.exists():
                        old_df = pd.read_csv(file_path)
                        df = pd.concat([old_df, df], sort=False)

                    df.to_csv(file_path, index=False)
                    logger.info(f"Successfully saved {index_name} data")
                else:
                    logger.warning(f"No data retrieved for {index_name}")

                time.sleep(self.delay * 2)  # 避免请求过快

            except Exception as e:
                logger.warning(f"Failed to download {index_name}: {e}")


class AKShareCollectorCN1min(AKShareCollectorCN):
    """中国A股分钟级数据收集器"""

    def get_instrument_list(self):
        """获取分钟级数据的股票列表(只获取主要股票以控制数据量)"""
        symbols = super().get_instrument_list()
        # 分钟级数据只获取主要指数和部分代表性股票
        index_symbols = ['000001.SH', '399001.SZ', '399006.SZ', '000300.SH']
        # 选择一些活跃的股票(这里可以按需求调整)
        active_stocks = [
            '000001.SZ', '000002.SZ', '600036.SH', '600519.SH',  # 平安银行、万科A、招商银行、贵州茅台
            '000858.SZ', '002594.SZ', '600276.SH', '002415.SZ'  # 五粮液、比亚迪、恒瑞医药、海康威视
        ]

        selected_symbols = index_symbols + active_stocks
        logger.info(f"Selected {len(selected_symbols)} symbols for 1min data collection.")
        return selected_symbols

    def download_index_data(self):
        """分钟级数据不单独下载指数"""
        pass


class AKShareCollectorUS(AKShareCollector, ABC):
    """美股数据收集器"""

    def get_instrument_list(self):
        """获取美股股票代码列表"""
        logger.info("get US stock symbols from AKShare...")
        try:
            symbols = self.get_stock_symbols()
            # 添加主要指数
            index_symbols = ['^GSPC', '^IXIC', '^DJI']  # S&P 500, NASDAQ, DJIA
            all_symbols = symbols + index_symbols
            logger.info(f"get {len(all_symbols)} symbols (including {len(index_symbols)} indexes).")
            return all_symbols
        except Exception as e:
            logger.error(f"Failed to get US stock symbols: {e}")
            return []

    def normalize_symbol(self, symbol):
        """标准化美股代码"""
        return code_to_fname(symbol).upper()

    @property
    def _timezone(self):
        return "America/New_York"


class AKShareCollectorUS1d(AKShareCollectorUS):
    """美股日线数据收集器"""

    def download_index_data(self):
        """下载美股指数数据"""
        logger.info("Downloading US index data...")
        pass


class AKShareCollectorUS1min(AKShareCollectorUS):
    """美股分钟级数据收集器"""

    def get_instrument_list(self):
        """分钟级数据只获取主要指数和少量活跃股票"""
        symbols = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', '^GSPC', '^IXIC']
        logger.info(f"Selected {len(symbols)} symbols for US 1min data collection.")
        return symbols

    def download_index_data(self):
        """分钟级数据不单独下载指数"""
        pass


if __name__ == "__main__":
    # 提供简单的命令行接口用于测试
    fire.Fire({
        "cn": AKShareCollectorCN1d,
        "cn_1min": AKShareCollectorCN1min,
        "us": AKShareCollectorUS1d,
        "us_1min": AKShareCollectorUS1min,
    })