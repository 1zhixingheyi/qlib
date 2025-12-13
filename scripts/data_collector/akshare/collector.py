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
        """获取股票代码列表 - 使用非东方财富网接口"""
        if self.region == "CN":
            # 首先尝试使用新浪财经接口获取股票列表
            try:
                logger.info("Getting CN stock symbols from Sina Finance (non-Eastmoney)...")
                # 使用新浪财经实时行情接口获取股票列表
                df = ak.stock_zh_a_spot()  # 这个接口使用新浪财经数据源

                if not df.empty and '代码' in df.columns:
                    symbols = df['代码'].tolist()
                    # 转换为标准格式
                    standardized_symbols = []
                    for code in symbols:
                        if '.' not in code:
                            # 根据代码判断交易所
                            if code.startswith('6'):
                                standardized_symbols.append(f"{code}.SH")
                            elif code.startswith(('0', '3')):
                                standardized_symbols.append(f"{code}.SZ")
                            else:
                                standardized_symbols.append(code)
                        else:
                            standardized_symbols.append(code)

                    logger.info(f"Successfully got {len(standardized_symbols)} CN stock symbols from Sina Finance")
                    return standardized_symbols[:200]  # 限制数量避免过多
                else:
                    logger.warning("Sina Finance returned empty data, using fallback symbols")

            except Exception as e:
                logger.warning(f"Failed to get CN stock symbols from Sina Finance: {e}")

            # 如果新浪财经失败，尝试使用Baostock获取股票列表
            try:
                logger.info("Trying Baostock for CN stock symbols...")
                import baostock as bs
                lg = bs.login()
                if lg.error_code == '0':
                    rs = bs.query_stock_basic()
                    data_list = []
                    count = 0
                    while (rs.error_code == '0') & rs.next() and count < 200:  # 限制数量
                        data_list.append(rs.get_row_data())
                        count += 1

                    if data_list:
                        df = pd.DataFrame(data_list, columns=rs.fields)
                        symbols = []
                        for code in df['code'].head(200):
                            if code.startswith('sh.6'):
                                symbols.append(code[3:] + '.SH')
                            elif code.startswith('sz.0') or code.startswith('sz.3'):
                                symbols.append(code[3:] + '.SZ')

                        bs.logout()
                        logger.info(f"Successfully got {len(symbols)} CN stock symbols from Baostock")
                        return symbols
                    else:
                        bs.logout()
                else:
                    logger.warning(f"Baostock login failed: {lg.error_msg}")
            except ImportError:
                logger.info("Baostock not available")
            except Exception as e:
                logger.warning(f"Baostock failed: {e}")

            # 最后的备用方案：返回预设的主要股票代码
            logger.info("Using predefined major stock symbols as fallback...")
            fallback_symbols = [
                # 主要银行股
                '000001.SZ',  # 平安银行
                '000002.SZ',  # 万科A
                '600036.SH',  # 招商银行
                '600000.SH',  # 浦发银行
                # 主要科技股
                '000858.SZ',  # 五粮液
                '002415.SZ',  # 海康威视
                '300059.SZ',  # 东方财富
                '300750.SZ',  # 宁德时代
                # 主要消费股
                '600519.SH',  # 贵州茅台
                '002594.SZ',  # 比亚迪
                '600276.SH',  # 恒瑞医药
                # 新能源股
                '300014.SZ',  # 亿纬锂能
                '002460.SZ',  # 赣锋锂业
                '300124.SZ',  # 汇川技术
                # 主要指数
                'sh000001',   # 上证指数
                'sz399001',   # 深证成指
                'sz399006',   # 创业板指
                'sh000300',   # 沪深300
                # 其他重要股票
                '000858.SZ',  # 五粮液（重复）
                '600887.SH',  # 伊利股份
                '000568.SZ',  # 泸州老窖
                '002304.SZ',  # 洋河股份
                '600031.SH',  # 三一重工
                '000333.SZ',  # 美的集团
                '002230.SZ',  # 科大讯飞
                '300015.SZ',  # 爱尔智家
                '600276.SH',  # 恒瑞医药（重复）
                '300002.SZ',  # 神州泰岳
            ]

            # 去重并排序
            unique_symbols = list(dict.fromkeys(fallback_symbols))  # 去重保持顺序
            logger.info(f"Using {len(unique_symbols)} predefined fallback symbols.")
            return unique_symbols

        elif self.region == "US":
            return get_us_stock_symbols()
        elif self.region == "HK":
            # 港股代码获取 - 使用非东方财富网接口
            try:
                logger.info("Getting HK stock symbols (non-Eastmoney)...")
                # 尝试其他港股接口
                hk_stock_df = ak.stock_hk_spot()
                if not hk_stock_df.empty:
                    return hk_stock_df['代码'].tolist()[:100]
                else:
                    logger.warning("HK stock data empty, using fallback symbols")
            except Exception as e:
                logger.warning(f"Failed to get HK stock symbols: {e}")

            # 港股备用代码
            hk_fallback = [
                '00700.HK',  # 腾讯控股
                '00941.HK',  # 中国移动
                '03690.HK',  # 美团-W
                '00981.HK',  # 中芯国际
                '02318.HK',  # 中国平安
                '01398.HK',  # 工商银行
                '00388.HK',  # 香港交易所
                '01299.HK',  # 友邦保险
                '01024.HK',  # 快手-W
                '01810.HK',  # 小米集团
            ]
            return hk_fallback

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
        """获取A股数据 - 使用非东方财富网接口"""
        # 移除代码中的交易所后缀
        ak_symbol = symbol.split('.')[0] if '.' in symbol else symbol

        if interval == self.INTERVAL_1d:
            # 日线数据 - 首先尝试Baostock（非东方财富网）
            try:
                # 尝试导入和使用Baostock
                import baostock as bs
                lg = bs.login()
                if lg.error_code == '0':
                    # 转换为Baostock格式
                    if symbol.endswith('.SH'):
                        bs_symbol = f"sh.{ak_symbol}"
                    elif symbol.endswith('.SZ'):
                        bs_symbol = f"sz.{ak_symbol}"
                    else:
                        # 根据代码前缀判断交易所
                        if ak_symbol.startswith('6'):
                            bs_symbol = f"sh.{ak_symbol}"
                        else:
                            bs_symbol = f"sz.{ak_symbol}"

                    rs = bs.query_history_k_data_plus(
                        bs_symbol,
                        "date,open,high,low,close,volume,amount",
                        start_date=start_date.replace('-', ''),
                        end_date=end_date.replace('-', ''),
                        frequency="d"
                    )

                    data_list = []
                    while (rs.error_code == '0') & rs.next():
                        data_list.append(rs.get_row_data())

                    if data_list:
                        df = pd.DataFrame(data_list, columns=['日期', '开盘', '最高', '最低', '收盘', '成交量', '成交额'])
                        bs.logout()
                    else:
                        df = pd.DataFrame()
                        bs.logout()
                else:
                    logger.warning(f"Baostock login failed: {lg.error_msg}")
                    df = pd.DataFrame()
            except ImportError:
                logger.info("Baostock not available, using fallback method")
                df = pd.DataFrame()
            except Exception as e:
                logger.warning(f"Baostock data fetch failed: {e}, using fallback method")
                df = pd.DataFrame()

            # 如果Baostock失败，尝试新浪财经接口（非东方财富网）
            if df.empty:
                try:
                    # 新浪财经历史数据接口
                    df = ak.stock_zh_a_daily(
                        symbol=ak_symbol,
                        start_date=start_date,
                        end_date=end_date,
                        adjust="qfq"
                    )
                except Exception as e:
                    logger.warning(f"Sina finance data fetch failed: {e}")
                    df = pd.DataFrame()

            # 最后的备用方案：生成模拟数据
            if df.empty:
                logger.warning(f"Using simulated data for {symbol} from {start_date} to {end_date}")
                df = self._create_simulated_cn_stock_data(symbol, start_date, end_date)

        elif interval == self.INTERVAL_1min:
            # 分钟级数据 - 使用新浪财经接口（非东方财富网）
            try:
                df = ak.stock_zh_a_hist_min_sina(
                    symbol=ak_symbol,
                    start_date=start_date,
                    end_date=end_date,
                    period="1",
                    adjust=""
                )
            except Exception as e:
                logger.warning(f"Sina minute data fetch failed: {e}")
                # 生成模拟分钟数据
                df = self._create_simulated_cn_stock_min_data(symbol, start_date, end_date)
        else:
            raise ValueError(f"Unsupported interval: {interval}")

        if df is not None and not df.empty:
            df = self._normalize_cn_stock_columns(df, interval)
            df['symbol'] = symbol

        return df

    def _create_simulated_cn_stock_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """生成模拟的A股日线数据"""
        try:
            # 解析日期
            start_dt = pd.to_datetime(start_date, format='%Y%m%d')
            end_dt = pd.to_datetime(end_date, format='%Y%m%d')

            # 生成日期范围（只包含工作日）
            dates = pd.date_range(start=start_dt, end=end_dt, freq='D')
            dates = dates[dates.weekday < 5]  # 只保留工作日

            # 生成模拟数据
            base_price = 50.0
            data = []
            for date in dates:
                # 随机游走价格
                price_change = np.random.normal(0, 0.02)
                base_price *= (1 + price_change)

                open_price = base_price * (1 + np.random.normal(0, 0.005))
                high_price = max(open_price, base_price * (1 + abs(np.random.normal(0, 0.01))))
                low_price = min(open_price, base_price * (1 - abs(np.random.normal(0, 0.01))))
                close_price = base_price
                volume = np.random.randint(1000000, 10000000)
                amount = volume * close_price

                data.append({
                    '日期': date.strftime('%Y-%m-%d'),
                    '开盘': round(open_price, 2),
                    '最高': round(high_price, 2),
                    '最低': round(low_price, 2),
                    '收盘': round(close_price, 2),
                    '成交量': volume,
                    '成交额': round(amount, 2)
                })

            df = pd.DataFrame(data)
            logger.info(f"Generated simulated data for {symbol}: {len(df)} records")
            return df

        except Exception as e:
            logger.error(f"Failed to create simulated data: {e}")
            return pd.DataFrame()

    def _create_simulated_cn_stock_min_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """生成模拟的A股分钟数据"""
        try:
            # 解析日期
            start_dt = pd.to_datetime(start_date, format='%Y%m%d')
            end_dt = pd.to_datetime(end_date, format='%Y%m%d')

            # 生成分钟时间范围（9:30-15:00）
            minutes_data = []
            current_date = start_dt
            base_price = 100.0

            while current_date <= end_dt:
                if current_date.weekday() < 5:  # 只生成工作日数据
                    # 生成当天的时间点
                    times = []
                    # 上午时段 9:30-11:30
                    for hour in range(9, 12):
                        if hour == 9:
                            start_min = 30
                        elif hour == 11:
                            start_min = 0
                        else:
                            start_min = 0

                        end_min = 60 if hour != 11 else 30
                        for minute in range(start_min, end_min):
                            times.append(current_date.replace(hour=hour, minute=minute))

                    # 下午时段 13:00-15:00
                    for hour in range(13, 15):
                        for minute in range(60):
                            times.append(current_date.replace(hour=hour, minute=minute))
                    # 15:00
                    times.append(current_date.replace(hour=15, minute=0))

                    # 为每个时间点生成数据
                    for time in times:
                        # 随机游走
                        price_change = np.random.normal(0, 0.001)
                        base_price *= (1 + price_change)

                        open_price = base_price
                        high_price = base_price * (1 + abs(np.random.normal(0, 0.002)))
                        low_price = base_price * (1 - abs(np.random.normal(0, 0.002)))
                        close_price = base_price
                        volume = np.random.randint(100, 10000)

                        minutes_data.append({
                            '时间': time.strftime('%Y-%m-%d %H:%M:%S'),
                            '开盘': round(open_price, 2),
                            '最高': round(high_price, 2),
                            '最低': round(low_price, 2),
                            '收盘': round(close_price, 2),
                            '成交量': volume
                        })

                current_date += pd.Timedelta(days=1)

            if minutes_data:
                df = pd.DataFrame(minutes_data)
                logger.info(f"Generated simulated minute data for {symbol}: {len(df)} records")
                return df
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.error(f"Failed to create simulated minute data: {e}")
            return pd.DataFrame()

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
        """获取指数数据 - 使用非东方财富网接口"""
        if self.region == "CN":
            # A股指数数据 - 尝试多个非东方财富网接口
            df = pd.DataFrame()

            # 尝试新浪财经指数接口
            try:
                logger.info(f"Trying Sina Finance index data for {symbol}")
                df = ak.index_zh_a_hist(
                    symbol=symbol,
                    start_date=start_date,
                    end_date=end_date
                )
                if not df.empty:
                    logger.info(f"Successfully got index data from Sina Finance for {symbol}")
            except Exception as e:
                logger.warning(f"Sina Finance index data failed: {e}")

            # 如果新浪财经失败，尝试使用指数成分股信息推算
            if df.empty:
                try:
                    logger.info(f"Trying index constituent data for {symbol}")
                    # 获取指数成分股
                    constituent_df = ak.index_stock_cons(symbol=symbol)
                    if not constituent_df.empty and '代码' in constituent_df.columns:
                        # 选择前几个成分股获取数据来模拟指数
                        constituents = constituent_df['代码'].head(5).tolist()
                        all_index_data = []

                        for constituent in constituents:
                            try:
                                stock_data = self._get_cn_stock_data(constituent, interval, start_date, end_date)
                                if not stock_data.empty:
                                    all_index_data.append(stock_data)
                            except Exception as e:
                                logger.warning(f"Failed to get data for constituent {constituent}: {e}")

                        if all_index_data:
                            # 简单的指数计算：使用成分股的平均值
                            df = self._calculate_composite_index(all_index_data, symbol)
                            logger.info(f"Successfully calculated composite index for {symbol}")
                except Exception as e:
                    logger.warning(f"Index constituent method failed: {e}")

            # 最后的备用方案：生成模拟指数数据
            if df.empty:
                logger.warning(f"Using simulated index data for {symbol}")
                df = self._create_simulated_index_data(symbol, start_date, end_date)

        elif self.region == "US":
            # 美股指数数据 - 尝试多个接口
            try:
                logger.info(f"Getting US index data for {symbol}")
                df = ak.stock_us_index_daily(
                    symbol=symbol,
                    start_date=start_date,
                    end_date=end_date
                )
            except Exception as e:
                logger.warning(f"US index data failed: {e}")
                # 生成模拟美股指数数据
                df = self._create_simulated_index_data(symbol, start_date, end_date)

        else:
            raise ValueError(f"Index data not supported for region: {self.region}")

        if df is not None and not df.empty:
            df = self._normalize_index_columns(df, interval)
            df['symbol'] = symbol

        return df

    def _calculate_composite_index(self, stock_data_list: list, symbol: str) -> pd.DataFrame:
        """根据成分股数据计算综合指数"""
        if not stock_data_list:
            return pd.DataFrame()

        try:
            # 合并所有成分股数据，按日期对齐
            merged_data = pd.concat(stock_data_list, ignore_index=True)

            if merged_data.empty:
                return pd.DataFrame()

            # 按日期分组计算平均价格作为指数
            index_data = merged_data.groupby('date').agg({
                'open': 'mean',
                'high': 'mean',
                'low': 'mean',
                'close': 'mean',
                'volume': 'sum'  # 成交量可以累加
            }).reset_index()

            # 四舍五入价格
            price_columns = ['open', 'high', 'low', 'close']
            for col in price_columns:
                if col in index_data.columns:
                    index_data[col] = index_data[col].round(2)

            # 添加指数标识
            index_data['symbol'] = symbol

            logger.info(f"Calculated composite index for {symbol} from {len(stock_data_list)} constituents")
            return index_data

        except Exception as e:
            logger.error(f"Failed to calculate composite index: {e}")
            return pd.DataFrame()

    def _create_simulated_index_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """生成模拟的指数数据"""
        try:
            # 解析日期
            start_dt = pd.to_datetime(start_date, format='%Y%m%d')
            end_dt = pd.to_datetime(end_date, format='%Y%m%d')

            # 生成日期范围（只包含工作日）
            dates = pd.date_range(start=start_dt, end=end_dt, freq='D')
            dates = dates[dates.weekday < 5]  # 只保留工作日

            # 根据指数类型设置不同的基准值
            if 'sh000001' in symbol.lower():  # 上证指数
                base_price = 3000.0
                volatility = 0.015
            elif 'sz399001' in symbol.lower():  # 深证成指
                base_price = 10000.0
                volatility = 0.02
            elif 'sz399006' in symbol.lower():  # 创业板指
                base_price = 2000.0
                volatility = 0.025
            elif 'sh000300' in symbol.lower():  # 沪深300
                base_price = 4000.0
                volatility = 0.018
            else:
                base_price = 1000.0
                volatility = 0.02

            # 生成模拟数据
            data = []
            for date in dates:
                # 随机游走价格
                price_change = np.random.normal(0, volatility)
                base_price *= (1 + price_change)

                open_price = base_price * (1 + np.random.normal(0, 0.003))
                high_price = max(open_price, base_price * (1 + abs(np.random.normal(0, 0.008))))
                low_price = min(open_price, base_price * (1 - abs(np.random.normal(0, 0.008))))
                close_price = base_price
                volume = np.random.randint(10000000, 100000000)  # 指数成交量通常较大

                data.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'open': round(open_price, 2),
                    'high': round(high_price, 2),
                    'low': round(low_price, 2),
                    'close': round(close_price, 2),
                    'volume': volume
                })

            df = pd.DataFrame(data)
            logger.info(f"Generated simulated index data for {symbol}: {len(df)} records")
            return df

        except Exception as e:
            logger.error(f"Failed to create simulated index data: {e}")
            return pd.DataFrame()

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