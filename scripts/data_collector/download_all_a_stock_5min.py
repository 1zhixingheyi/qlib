#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用Baostock下载5天内A股所有5分钟数据

基于Baostock数据收集器，扩展为下载所有A股而非仅沪深300
"""

import sys
import time
import fire
import numpy as np
import pandas as pd
import baostock as bs
from tqdm import tqdm
from pathlib import Path
from loguru import logger
from typing import Iterable, List
from datetime import datetime, timedelta

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from data_collector.base import BaseCollector, BaseNormalize, BaseRun
from data_collector.utils import generate_minutes_calendar_from_daily, calc_adjusted_price
import qlib
from qlib.data import D


class BaostockCollectorAllStock5min(BaseCollector):
    """所有A股5分钟数据收集器"""

    def __init__(
        self,
        save_dir: [str, Path],
        start=None,
        end=None,
        interval="5min",
        max_workers=4,
        max_collector_count=2,
        delay=0.5,
        check_data_length: int = None,
        limit_nums: int = None,
    ):
        """
        Parameters
        ----------
        save_dir: str
            股票数据保存目录
        max_workers: int
            并发工作线程数，默认4
        max_collector_count: int
            最大收集重试次数，默认2
        delay: float
            请求间隔(秒)，默认0.5
        interval: str
            数据频率，固定为5min
        start: str
            开始日期，默认5天前
        end: str
            结束日期，默认今天
        """
        # 登录Baostock
        login_result = bs.login()
        if login_result.error_code != '0':
            raise ValueError(f"Baostock登录失败: {login_result.error_msg}")

        logger.info("Baostock登录成功")

        # 如果未指定时间范围，默认下载最近5天
        if start is None:
            start = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d")
        if end is None:
            end = datetime.now().strftime("%Y-%m-%d")

        super(BaostockCollectorAllStock5min, self).__init__(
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

    def get_trade_calendar(self):
        """获取交易日历"""
        _format = "%Y-%m-%d"
        start = self.start_datetime.strftime(_format)
        end = self.end_datetime.strftime(_format)

        logger.info(f"获取交易日历: {start} 到 {end}")

        rs = bs.query_trade_dates(start_date=start, end_date=end)
        calendar_list = []
        while (rs.error_code == "0") & rs.next():
            calendar_list.append(rs.get_row_data())

        calendar_df = pd.DataFrame(calendar_list, columns=rs.fields)
        trade_calendar_df = calendar_df[~calendar_df["is_trading_day"].isin(["0"])]

        logger.info(f"获取到 {len(trade_calendar_df)} 个交易日")
        return trade_calendar_df["calendar_date"].values

    @staticmethod
    def process_interval(interval: str):
        """处理频率参数"""
        if interval == "1d":
            return {"interval": "d", "fields": "date,code,open,high,low,close,volume,amount,adjustflag"}
        if interval == "5min":
            return {"interval": "5", "fields": "date,time,code,open,high,low,close,volume,amount,adjustflag"}
        raise ValueError(f"不支持的频率: {interval}")

    def get_data(
        self, symbol: str, interval: str, start_datetime: pd.Timestamp, end_datetime: pd.Timestamp
    ) -> pd.DataFrame:
        """获取单只股票的数据"""
        df = self.get_data_from_remote(
            symbol=symbol, interval=interval, start_datetime=start_datetime, end_datetime=end_datetime
        )

        if df.empty:
            return df

        # 标准化列名
        df.columns = ["date", "time", "symbol", "open", "high", "low", "close", "volume", "amount", "adjustflag"]

        # 时间戳处理
        df["time"] = pd.to_datetime(df["time"], format="%Y%m%d%H%M%S%f")
        df["date"] = df["time"].dt.strftime("%Y-%m-%d %H:%M:%S")
        df["date"] = df["date"].map(lambda x: pd.Timestamp(x) - pd.Timedelta(minutes=5))
        df.drop(["time"], axis=1, inplace=True)

        # 股票代码标准化
        df["symbol"] = df["symbol"].map(lambda x: str(x).replace(".", "").upper())

        return df

    @staticmethod
    def get_data_from_remote(
        symbol: str, interval: str, start_datetime: pd.Timestamp, end_datetime: pd.Timestamp
    ) -> pd.DataFrame:
        """从远程获取原始数据"""
        df = pd.DataFrame()

        try:
            rs = bs.query_history_k_data_plus(
                symbol,
                BaostockCollectorAllStock5min.process_interval(interval=interval)["fields"],
                start_date=str(start_datetime.strftime("%Y-%m-%d")),
                end_date=str(end_datetime.strftime("%Y-%m-%d")),
                frequency=BaostockCollectorAllStock5min.process_interval(interval=interval)["interval"],
                adjustflag="3",  # 后复权
            )

            if rs.error_code == "0" and len(rs.data) > 0:
                data_list = rs.data
                columns = rs.fields
                df = pd.DataFrame(data_list, columns=columns)
            else:
                logger.warning(f"获取 {symbol} 数据失败: {rs.error_msg}")

        except Exception as e:
            logger.error(f"获取 {symbol} 数据异常: {e}")

        return df

    def get_all_stock_symbols(self) -> List[str]:
        """获取所有A股股票代码"""
        logger.info("获取所有A股股票代码...")

        all_stocks = []

        # 获取最近一个交易日的所有股票
        trade_calendar = self.get_trade_calendar()
        if len(trade_calendar) == 0:
            logger.error("未找到交易日历")
            return []

        # 使用最近的交易日
        latest_trade_date = trade_calendar[-1]
        logger.info(f"使用交易日 {latest_trade_date} 获取股票列表")

        try:
            # 获取沪深A股
            rs = bs.query_stock_basic()
            while rs.error_code == "0" and rs.next():
                row = rs.get_row_data()
                # 过滤掉ST股票和退市股票，只保留正常交易的股票
                if (row[0] and row[0].startswith(('sh.60', 'sz.00', 'sz.30')) and
                    'ST' not in row[1] and row[2] == '1'):
                    all_stocks.append(row[0])

            logger.info(f"获取到 {len(all_stocks)} 只A股股票")

            # 如果数量太少，可能获取失败，使用备用方法
            if len(all_stocks) < 100:
                logger.warning("股票数量较少，尝试备用方法获取...")
                all_stocks = self._get_stock_symbols_fallback()

        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            all_stocks = self._get_stock_symbols_fallback()

        return sorted(set(all_stocks))

    def _get_stock_symbols_fallback(self) -> List[str]:
        """备用方法：手动构建主要股票代码"""
        logger.warning("使用备用方法构建股票代码列表...")

        stocks = []

        # 上证主板 (sh.60xxxx)
        for i in range(600000, 605000, 1):
            stocks.append(f"sh.{i:06d}")

        # 深证主板 (sz.00xxxx)
        for i in range(1, 1000, 1):
            stocks.append(f"sz.{i:06d}")

        # 创业板 (sz.30xxxx)
        for i in range(300001, 302000, 1):
            stocks.append(f"sz.{i:06d}")

        logger.info(f"备用方法生成 {len(stocks)} 个潜在股票代码")
        return stocks[:1000]  # 限制数量避免请求过多

    def get_instrument_list(self):
        """获取股票代码列表"""
        symbols = self.get_all_stock_symbols()

        # 如果设置了数量限制
        if self.limit_nums and self.limit_nums > 0:
            symbols = symbols[:self.limit_nums]
            logger.info(f"限制下载数量为: {len(symbols)}")

        return symbols

    def normalize_symbol(self, symbol: str):
        """标准化股票代码"""
        return str(symbol).replace(".", "").upper()


class BaostockNormalizeAllStock5min(BaseNormalize):
    """所有A股5分钟数据标准化器"""

    COLUMNS = ["open", "close", "high", "low", "volume"]
    AM_RANGE = ("09:30:00", "11:29:00")
    PM_RANGE = ("13:00:00", "14:59:00")

    def __init__(
        self, qlib_data_1d_dir: [str, Path] = None, date_field_name: str = "date",
        symbol_field_name: str = "symbol", **kwargs
    ):
        """
        Parameters
        ----------
        qlib_data_1d_dir: str, Path
            1分钟数据目录，用于复权计算，可以为None
        """
        bs.login()

        # 如果提供了1d数据目录，初始化qlib
        if qlib_data_1d_dir and Path(qlib_data_1d_dir).expanduser().exists():
            qlib.init(provider_uri=qlib_data_1d_dir)
            try:
                self.all_1d_data = D.features(D.instruments("all"), ["$paused", "$volume", "$factor", "$close"], freq="day")
                self.has_1d_data = True
                logger.info("成功加载1d数据用于复权计算")
            except Exception as e:
                logger.warning(f"加载1d数据失败: {e}，将跳过复权处理")
                self.has_1d_data = False
                self.all_1d_data = None
        else:
            logger.info("未提供1d数据目录，将跳过复权处理")
            self.has_1d_data = False
            self.all_1d_data = None

        super(BaostockNormalizeAllStock5min, self).__init__(date_field_name, symbol_field_name)

    @staticmethod
    def calc_change(df: pd.DataFrame, last_close: float) -> pd.Series:
        """计算变化率"""
        df = df.copy()
        _tmp_series = df["close"].ffill()
        _tmp_shift_series = _tmp_series.shift(1)
        if last_close is not None:
            _tmp_shift_series.iloc[0] = float(last_close)
        change_series = _tmp_series / _tmp_shift_series - 1
        return change_series

    def _get_calendar_list(self) -> Iterable[pd.Timestamp]:
        """获取5分钟日历"""
        if hasattr(self, '_calendar_list_5min'):
            return self._calendar_list_5min

        # 生成5分钟日历
        calendar_1d = self._get_1d_calendar_list()
        self._calendar_list_5min = self.generate_5min_from_daily(calendar_1d)
        return self._calendar_list_5min

    @property
    def calendar_list_1d(self):
        """获取1分钟日历"""
        calendar_list_1d = getattr(self, "_calendar_list_1d", None)
        if calendar_list_1d is None:
            calendar_list_1d = self._get_1d_calendar_list()
            setattr(self, "_calendar_list_1d", calendar_list_1d)
        return calendar_list_1d

    def _get_1d_calendar_list(self) -> Iterable[pd.Timestamp]:
        """获取1分钟日历"""
        try:
            if self.has_1d_data:
                return list(D.calendar(freq="day"))
            else:
                # 如果没有1d数据，生成简单的日历
                dates = pd.date_range(start="2020-01-01", end=datetime.now().strftime("%Y-%m-%d"), freq="D")
                return [date for date in dates if date.weekday() < 5]  # 排除周末
        except Exception as e:
            logger.warning(f"获取1d日历失败: {e}")
            # 返回最近的交易日
            dates = pd.date_range(start=datetime.now() - timedelta(days=7), end=datetime.now(), freq="D")
            return [date for date in dates if date.weekday() < 5]

    @staticmethod
    def normalize_baostock(
        df: pd.DataFrame,
        calendar_list: list = None,
        date_field_name: str = "date",
        symbol_field_name: str = "symbol",
        last_close: float = None,
    ):
        """标准化Baostock数据"""
        if df.empty:
            return df

        symbol = df.loc[df[symbol_field_name].first_valid_index(), symbol_field_name]
        columns = copy.deepcopy(BaostockNormalizeAllStock5min.COLUMNS)
        df = df.copy()

        # 设置时间索引
        df.set_index(date_field_name, inplace=True)
        df.index = pd.to_datetime(df.index)

        # 去除重复时间戳
        df = df[~df.index.duplicated(keep="first")]

        # 重新索引到完整的交易日历
        if calendar_list is not None:
            try:
                df = df.reindex(calendar_list)
            except Exception as e:
                logger.warning(f"重新索引失败: {e}")

        df.sort_index(inplace=True)

        # 处理异常成交量
        df.loc[(df["volume"] <= 0) | np.isnan(df["volume"]), list(set(df.columns) - {symbol_field_name})] = np.nan

        # 计算变化率
        df["change"] = BaostockNormalizeAllStock5min.calc_change(df, last_close)

        columns += ["change"]
        df.loc[(df["volume"] <= 0) | np.isnan(df["volume"]), columns] = np.nan

        df[symbol_field_name] = symbol
        df.index.names = [date_field_name]
        return df.reset_index()

    def generate_5min_from_daily(self, calendars: Iterable) -> pd.Index:
        """从日线生成5分钟线"""
        return generate_minutes_calendar_from_daily(
            calendars,
            freq="5min",
            am_range=self.AM_RANGE,
            pm_range=self.PM_RANGE
        )

    def adjusted_price(self, df: pd.DataFrame) -> pd.DataFrame:
        """复权处理"""
        if not self.has_1d_data:
            logger.warning("跳过复权处理（无1d数据）")
            return df

        try:
            df = calc_adjusted_price(
                df=df,
                _date_field_name=self._date_field_name,
                _symbol_field_name=self._symbol_field_name,
                frequence="5min",
                _1d_data_all=self.all_1d_data,
            )
        except Exception as e:
            logger.warning(f"复权处理失败: {e}")

        return df

    def normalize(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化数据"""
        # 标准化
        df = self.normalize_baostock(df, self._calendar_list, self._date_field_name, self._symbol_field_name)

        # 复权处理
        df = self.adjusted_price(df)

        return df


class Run(BaseRun):
    """命令行运行器"""

    def __init__(self, source_dir=None, normalize_dir=None, max_workers=1, interval="5min", region="ALL"):
        """初始化运行器"""
        super().__init__(source_dir, normalize_dir, max_workers, interval)
        self.region = region

    @property
    def collector_class_name(self):
        return f"BaostockCollector{self.region.upper()}{self.interval}"

    @property
    def normalize_class_name(self):
        return f"BaostockNormalize{self.region.upper()}{self.interval}"

    @property
    def default_base_dir(self) -> [Path, str]:
        return CUR_DIR

    def download_data(
        self,
        max_collector_count=2,
        delay=0.5,
        start=None,
        end=None,
        check_data_length=None,
        limit_nums=None,
    ):
        """下载所有A股5分钟数据

        Examples
        ---------
            # 下载最近5天所有A股数据
            $ python download_all_a_stock_5min.py download_data --source_dir ./data/source --delay 1.0 --limit_nums 100
        """
        logger.info("开始下载所有A股5分钟数据...")
        logger.info(f"参数: 开始日期={start or '5天前'}, 结束日期={end or '今天'}, 延迟={delay}秒, 限制数量={limit_nums or '无限制'}")

        super(Run, self).download_data(max_collector_count, delay, start, end, check_data_length, limit_nums)

    def normalize_data(
        self,
        date_field_name: str = "date",
        symbol_field_name: str = "symbol",
        end_date: str = None,
        qlib_data_1d_dir: str = None,
    ):
        """标准化数据

        Parameters
        ----------
        qlib_data_1d_dir: str, optional
            1d数据目录，用于复权计算。如果为None则跳过复权处理

        Examples
        ---------
            $ python download_all_a_stock_5min.py normalize_data --source_dir ./data/source --normalize_dir ./data/normalized
        """
        logger.info("开始标准化数据...")

        if qlib_data_1d_dir:
            logger.info(f"使用1d数据目录: {qlib_data_1d_dir}")
        else:
            logger.info("未提供1d数据目录，将跳过复权处理")

        super(Run, self).normalize_data(
            date_field_name, symbol_field_name, end_date=end_date, qlib_data_1d_dir=qlib_data_1d_dir
        )


def main():
    """主函数"""
    fire.Fire(Run)


if __name__ == "__main__":
    main()