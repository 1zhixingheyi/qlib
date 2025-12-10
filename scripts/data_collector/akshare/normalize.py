# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

import abc
import copy
import datetime
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from loguru import logger

from data_collector.base import BaseNormalize
from data_collector.utils import get_calendar_list, generate_minutes_calendar_from_daily, calc_adjusted_price


class AKShareNormalize(BaseNormalize):
    """
    AKShare数据标准化处理基类

    将AKShare收集的原始数据标准化为Qlib格式，包括：
    - 时间格式标准化
    - 字段名称标准化
    - 数据类型转换
    - 缺失值处理
    - 异常值检测和处理
    """
    COLUMNS = ["open", "close", "high", "low", "volume"]
    DAILY_FORMAT = "%Y-%m-%d"

    @staticmethod
    def calc_change(df: pd.DataFrame, last_close: float = None) -> pd.Series:
        """
        计算价格变化率

        Parameters
        ----------
        df: pd.DataFrame
            包含close列的数据框
        last_close: float
            前一日收盘价，用于计算第一天的变化率

        Returns
        -------
        pd.Series
            变化率序列
        """
        df = df.copy()
        _tmp_series = df["close"].ffill()
        _tmp_shift_series = _tmp_series.shift(1)
        if last_close is not None:
            _tmp_shift_series.iloc[0] = float(last_close)
        change_series = _tmp_series / _tmp_shift_series - 1
        return change_series

    @staticmethod
    def normalize_akshare_data(
        df: pd.DataFrame,
        calendar_list: list = None,
        date_field_name: str = "date",
        symbol_field_name: str = "symbol",
        last_close: float = None,
    ):
        """
        标准化AKShare数据

        Parameters
        ----------
        df: pd.DataFrame
            原始数据
        calendar_list: list
            交易日历列表
        date_field_name: str
            日期字段名称
        symbol_field_name: str
            代码字段名称
        last_close: float
            前一日收盘价

        Returns
        -------
        pd.DataFrame
            标准化后的数据
        """
        if df.empty:
            return df

        symbol = df.loc[df[symbol_field_name].first_valid_index(), symbol_field_name]
        columns = copy.deepcopy(AKShareNormalize.COLUMNS)
        df = df.copy()

        # 标准化时间索引
        df.set_index(date_field_name, inplace=True)
        df.index = pd.to_datetime(df.index)
        df.index = df.index.tz_localize(None)  # 移除时区信息
        df = df[~df.index.duplicated(keep="first")]

        # 使用交易日历重新索引
        if calendar_list is not None:
            df = df.reindex(
                pd.DataFrame(index=calendar_list)
                .loc[
                    pd.Timestamp(df.index.min()).date() : pd.Timestamp(df.index.max()).date()
                    + pd.Timedelta(hours=23, minutes=59)
                ]
                .index
            )

        df.sort_index(inplace=True)

        # 处理异常成交量
        df.loc[(df["volume"] <= 0) | np.isnan(df["volume"]), list(set(df.columns) - {symbol_field_name})] = np.nan

        # 计算价格变化
        change_series = AKShareNormalize.calc_change(df, last_close)

        # 异常价格检测和处理
        # AKShare偶尔会出现价格异常的情况（比如除权除息处理不当）
        _count = 0
        while True:
            change_series = AKShareNormalize.calc_change(df, last_close)
            _mask = (change_series >= 10) & (change_series <= 50)  # 检测10%-50%的异常涨跌
            if not _mask.any():
                break
            _tmp_cols = ["high", "close", "low", "open"]
            df.loc[_mask, _tmp_cols] = df.loc[_mask, _tmp_cols] / 10  # 假设是除权错误，除以10
            _count += 1
            if _count >= 5:  # 最多调整5次
                logger.warning(
                    f"{symbol} price is abnormal for {_count} consecutive days, please check the specific data file carefully"
                )

        df["change"] = change_series
        columns += ["change"]
        df.loc[(df["volume"] <= 0) | np.isnan(df["volume"]), columns] = np.nan

        df[symbol_field_name] = symbol
        df.index.names = [date_field_name]
        return df.reset_index()

    def normalize(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        主要标准化方法

        Parameters
        ----------
        df: pd.DataFrame
            原始数据

        Returns
        -------
        pd.DataFrame
            标准化后的数据
        """
        # 基础标准化
        df = self.normalize_akshare_data(df, self._calendar_list, self._date_field_name, self._symbol_field_name)
        # 价格调整
        df = self.adjusted_price(df)
        return df

    @abc.abstractmethod
    def adjusted_price(self, df: pd.DataFrame) -> pd.DataFrame:
        """价格调整方法"""
        raise NotImplementedError("rewrite adjusted_price")


class AKShareNormalize1d(AKShareNormalize):
    """日线数据标准化处理器"""

    def adjusted_price(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        日线数据价格调整

        Parameters
        ----------
        df: pd.DataFrame
            标准化后的数据

        Returns
        -------
        pd.DataFrame
            价格调整后的数据
        """
        if df.empty:
            return df

        df = df.copy()
        df.set_index(self._date_field_name, inplace=True)

        # 如果有复权因子列，使用复权因子调整
        if "adj_factor" in df.columns:
            df["factor"] = df["adj_factor"]
            df["factor"] = df["factor"].ffill()
        else:
            # AKShare日线数据通常是前复权，factor设为1
            df["factor"] = 1

        # 调整价格和成交量
        for _col in self.COLUMNS:
            if _col not in df.columns:
                continue
            if _col == "volume":
                df[_col] = df[_col] / df["factor"]
            else:
                df[_col] = df[_col] * df["factor"]

        df.index.names = [self._date_field_name]
        return df.reset_index()

    def _manual_adj_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        手动调整数据：将所有字段（除change外）根据第一天的收盘价进行标准化

        Parameters
        ----------
        df: pd.DataFrame
            标准化后的数据

        Returns
        -------
        pd.DataFrame
            调整后的数据
        """
        if df.empty:
            return df

        df = df.copy()
        df.sort_values(self._date_field_name, inplace=True)
        df = df.set_index(self._date_field_name)

        # 获取第一个有效收盘价
        _close = df["close"].iloc[0]

        for _col in df.columns:
            # 保留原始字段
            if _col in [self._symbol_field_name, "change"]:
                continue
            if _col == "volume":
                df[_col] = df[_col] * _close
            else:
                df[_col] = df[_col] / _close

        return df.reset_index()

    def normalize(self, df: pd.DataFrame) -> pd.DataFrame:
        """完整的标准化流程"""
        df = super(AKShareNormalize1d, self).normalize(df)
        df = self._manual_adj_data(df)
        return df


class AKShareNormalize1min(AKShareNormalize):
    """
    分钟级数据标准化处理器

    使用本地日线数据标准化分钟级数据
    """
    AM_RANGE = None  # 上午交易时间范围，如: ("09:30:00", "11:30:00")
    PM_RANGE = None  # 下午交易时间范围，如: ("13:00:00", "15:00:00")
    CONSISTENT_1d = True  # 分钟级数据交易日是否与日线一致
    CALC_PAUSED_NUM = True  # 是否计算停牌数量

    def __init__(
        self, qlib_data_1d_dir: [str, Path], date_field_name: str = "date", symbol_field_name: str = "symbol", **kwargs
    ):
        """
        初始化分钟级数据标准化处理器

        Parameters
        ----------
        qlib_data_1d_dir: str, Path
            qlib 1d数据目录
        date_field_name: str
            日期字段名称
        symbol_field_name: str
            代码字段名称
        """
        super(AKShareNormalize1min, self).__init__(date_field_name, symbol_field_name)

        # 初始化qlib以获取1d数据
        import qlib
        qlib.init(provider_uri=qlib_data_1d_dir)
        self.all_1d_data = qlib.data.D.features(
            qlib.data.D.instruments("all"),
            ["$paused", "$volume", "$factor", "$close"],
            freq="day"
        )

    def _get_1d_calendar_list(self) -> Iterable[pd.Timestamp]:
        """获取日线交易日历"""
        return list(qlib.data.D.calendar(freq="day"))

    @property
    def calendar_list_1d(self):
        """获取日线交易日历缓存"""
        calendar_list_1d = getattr(self, "_calendar_list_1d", None)
        if calendar_list_1d is None:
            calendar_list_1d = self._get_1d_calendar_list()
            setattr(self, "_calendar_list_1d", calendar_list_1d)
        return calendar_list_1d

    def generate_1min_from_daily(self, calendars: Iterable) -> pd.Index:
        """
        从日线交易日历生成分钟级交易日历

        Parameters
        ----------
        calendars: Iterable
            日线交易日历

        Returns
        -------
        pd.Index
            分钟级交易日历
        """
        return generate_minutes_calendar_from_daily(
            calendars, freq="1min", am_range=self.AM_RANGE, pm_range=self.PM_RANGE
        )

    def adjusted_price(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        调整分钟级价格数据

        Parameters
        ----------
        df: pd.DataFrame
            分钟级数据

        Returns
        -------
        pd.DataFrame
            调整后的数据
        """
        df = calc_adjusted_price(
            df=df,
            _date_field_name=self._date_field_name,
            _symbol_field_name=self._symbol_field_name,
            frequence="1min",
            consistent_1d=self.CONSISTENT_1d,
            calc_paused=self.CALC_PAUSED_NUM,
            _1d_data_all=self.all_1d_data,
        )
        return df

    @abc.abstractmethod
    def symbol_to_akshare(self, symbol):
        """将Qlib符号转换为AKShare符号"""
        raise NotImplementedError("rewrite symbol_to_akshare")


class AKShareNormalizeCN1d(AKShareNormalize1d):
    """中国A股日线数据标准化处理器"""

    def _get_calendar_list(self) -> Iterable[pd.Timestamp]:
        """获取中国A股交易日历"""
        return get_calendar_list("ALL")


class AKShareNormalizeCN1min(AKShareNormalize1min):
    """中国A股分钟级数据标准化处理器"""
    AM_RANGE = ("09:30:00", "11:30:00")
    PM_RANGE = ("13:00:00", "15:00:00")

    def _get_calendar_list(self) -> Iterable[pd.Timestamp]:
        """从日线交易日历生成分钟级交易日历"""
        return self.generate_1min_from_daily(self.calendar_list_1d)

    def symbol_to_akshare(self, symbol):
        """将Qlib符号转换为AKShare符号"""
        if "." not in symbol:
            # 转换AKShare符号格式
            _exchange = symbol[:2]
            if _exchange.lower() == "sh":
                symbol = symbol[2:] + ".SH"
            elif _exchange.lower() == "sz":
                symbol = symbol[2:] + ".SZ"
        return symbol

    def _get_1d_calendar_list(self):
        """获取中国A股日线交易日历"""
        return get_calendar_list("ALL")


class AKShareNormalizeUS1d(AKShareNormalize1d):
    """美股日线数据标准化处理器"""

    def _get_calendar_list(self) -> Iterable[pd.Timestamp]:
        """获取美股交易日历"""
        return get_calendar_list("US_ALL")


class AKShareNormalizeUS1min(AKShareNormalize1min):
    """美股分钟级数据标准化处理器"""
    CALC_PAUSED_NUM = False  # 美股不停牌

    def _get_calendar_list(self) -> Iterable[pd.Timestamp]:
        """美股分钟级数据支持有限"""
        raise ValueError("US 1min data normalization not fully supported")

    def _get_1d_calendar_list(self):
        """获取美股日线交易日历"""
        return get_calendar_list("US_ALL")

    def symbol_to_akshare(self, symbol):
        """将Qlib符号转换为AKShare符号"""
        return fname_to_code(symbol)