# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
Tushare技术指标提供者

提供Tushare Pro的技术指标数据接口，包括：
1. 股票技术面因子
2. 大盘指数技术面因子
3. 基金技术面因子
4. 期货技术面因子
"""

import pandas as pd
import numpy as np
import time
import logging
from typing import List, Dict, Optional, Union
from datetime import datetime, timedelta

from qlib.log import get_module_logger
from .data_provider import TushareDataProvider

logger = get_module_logger(__name__)


class TushareIndicatorProvider:
    """Tushare技术指标提供者"""

    def __init__(self):
        """初始化技术指标提供者"""
        self.data_provider = TushareDataProvider()
        logger.info("TushareIndicatorProvider初始化完成")

    def get_stock_technical_factors(self,
                                   instruments: List[str],
                                   start_date: str = None,
                                   end_date: str = None) -> Dict[str, pd.DataFrame]:
        """
        获取股票技术面因子

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        start_date : str
            开始日期
        end_date : str
            结束日期

        Returns
        -------
        Dict[str, pd.DataFrame]
            技术面因子数据
        """
        results = {}

        for instrument in instruments:
            try:
                logger.debug(f"获取 {instrument} 技术面因子")

                params = {
                    'ts_code': instrument,
                    'start_date': self._format_date(start_date) if start_date else '',
                    'end_date': self._format_date(end_date) if end_date else ''
                }

                result = self.data_provider._make_api_request('stock_technical_factor', params)

                if result.get('data') and result['data'].get('items'):
                    df = pd.DataFrame(
                        result['data']['items'],
                        columns=result['data']['fields']
                    )

                    if not df.empty:
                        # 数据预处理
                        df = self._preprocess_technical_factors(df, instrument)
                        results[instrument] = df
                        logger.debug(f"获取 {instrument} 技术面因子成功: {df.shape}")

            except Exception as e:
                logger.error(f"获取 {instrument} 技术面因子失败: {e}")
                continue

        return results

    def get_ma_signals(self,
                      instruments: List[str],
                      ma_short: int = 5,
                      ma_long: int = 20,
                      start_date: str = None,
                      end_date: str = None) -> Dict[str, pd.DataFrame]:
        """
        获取移动平均线信号

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        ma_short : int
            短期均线周期
        ma_long : int
            长期均线周期
        start_date : str
            开始日期
        end_date : str
            结束日期

        Returns
        -------
        Dict[str, pd.DataFrame]
            MA信号数据
        """
        results = {}

        for instrument in instruments:
            try:
                # 获取历史行情数据
                market_data = self.data_provider.get_market_data(
                    [instrument],
                    ['close'],
                    '1d',
                    start_date,
                    end_date
                )

                if instrument in market_data:
                    df = market_data[instrument]

                    if not df.empty:
                        # 计算移动平均线
                        df[f'ma_{ma_short}'] = df['close'].rolling(window=ma_short).mean()
                        df[f'ma_{ma_long}'] = df['close'].rolling(window=ma_long).mean()

                        # 计算信号
                        df['ma_signal'] = 0
                        df.loc[df[f'ma_{ma_short}'] > df[f'ma_{ma_long}'], 'ma_signal'] = 1
                        df.loc[df[f'ma_{ma_short}'] < df[f'ma_{ma_long}'], 'ma_signal'] = -1

                        # 计算金叉死叉
                        df['ma_cross'] = 0
                        ma_cross_signal = (df[f'ma_{ma_short}'] > df[f'ma_{ma_long}']) & (
                            df[f'ma_{ma_short}'].shift(1) <= df[f'ma_{ma_long}'].shift(1)
                        )
                        df.loc[ma_cross_signal, 'ma_cross'] = 1  # 金叉

                        death_cross_signal = (df[f'ma_{ma_short}'] < df[f'ma_{ma_long}']) & (
                            df[f'ma_{ma_short}'].shift(1) >= df[f'ma_{ma_long}'].shift(1)
                        )
                        df.loc[death_cross_signal, 'ma_cross'] = -1  # 死叉

                        results[instrument] = df
                        logger.debug(f"计算 {instrument} MA信号成功")

            except Exception as e:
                logger.error(f"计算 {instrument} MA信号失败: {e}")
                continue

        return results

    def get_rsi_signals(self,
                       instruments: List[str],
                       period: int = 14,
                       start_date: str = None,
                       end_date: str = None) -> Dict[str, pd.DataFrame]:
        """
        获取RSI信号

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        period : int
            RSI周期
        start_date : str
            开始日期
        end_date : str
            结束日期

        Returns
        -------
        Dict[str, pd.DataFrame]
            RSI信号数据
        """
        results = {}

        for instrument in instruments:
            try:
                # 获取历史行情数据
                market_data = self.data_provider.get_market_data(
                    [instrument],
                    ['close'],
                    '1d',
                    start_date,
                    end_date
                )

                if instrument in market_data:
                    df = market_data[instrument]

                    if len(df) >= period:
                        # 计算RSI
                        df['rsi'] = self._calculate_rsi(df['close'], period)

                        # 计算信号
                        df['rsi_signal'] = 0
                        df.loc[df['rsi'] > 70, 'rsi_signal'] = -1  # 超买
                        df.loc[df['rsi'] < 30, 'rsi_signal'] = 1   # 超卖

                        results[instrument] = df
                        logger.debug(f"计算 {instrument} RSI信号成功")

            except Exception as e:
                logger.error(f"计算 {instrument} RSI信号失败: {e}")
                continue

        return results

    def get_macd_signals(self,
                        instruments: List[str],
                        fast_period: int = 12,
                        slow_period: int = 26,
                        signal_period: int = 9,
                        start_date: str = None,
                        end_date: str = None) -> Dict[str, pd.DataFrame]:
        """
        获取MACD信号

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        fast_period : int
            快线周期
        slow_period : int
            慢线周期
        signal_period : int
            信号线周期
        start_date : str
            开始日期
        end_date : str
            结束日期

        Returns
        -------
        Dict[str, pd.DataFrame]
            MACD信号数据
        """
        results = {}

        for instrument in instruments:
            try:
                # 获取历史行情数据
                market_data = self.data_provider.get_market_data(
                    [instrument],
                    ['close'],
                    '1d',
                    start_date,
                    end_date
                )

                if instrument in market_data:
                    df = market_data[instrument]

                    if len(df) >= slow_period + signal_period:
                        # 计算MACD
                        macd_df = self._calculate_macd(
                            df['close'], fast_period, slow_period, signal_period
                        )

                        # 合并数据
                        df = pd.concat([df, macd_df], axis=1)

                        # 计算信号
                        df['macd_signal'] = 0
                        df.loc[df['macd'] > df['macd_signal_line'], 'macd_signal'] = 1
                        df.loc[df['macd'] < df['macd_signal_line'], 'macd_signal'] = -1

                        # 计算金叉死叉
                        df['macd_cross'] = 0
                        macd_cross_signal = (df['macd'] > df['macd_signal_line']) & (
                            df['macd'].shift(1) <= df['macd_signal_line'].shift(1)
                        )
                        df.loc[macd_cross_signal, 'macd_cross'] = 1  # 金叉

                        death_cross_signal = (df['macd'] < df['macd_signal_line']) & (
                            df['macd'].shift(1) >= df['macd_signal_line'].shift(1)
                        )
                        df.loc[death_cross_signal, 'macd_cross'] = -1  # 死叉

                        results[instrument] = df
                        logger.debug(f"计算 {instrument} MACD信号成功")

            except Exception as e:
                logger.error(f"计算 {instrument} MACD信号失败: {e}")
                continue

        return results

    def get_bollinger_bands(self,
                           instruments: List[str],
                           period: int = 20,
                           std_dev: float = 2.0,
                           start_date: str = None,
                           end_date: str = None) -> Dict[str, pd.DataFrame]:
        """
        获取布林带指标

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        period : int
            周期
        std_dev : float
            标准差倍数
        start_date : str
            开始日期
        end_date : str
            结束日期

        Returns
        -------
        Dict[str, pd.DataFrame]
            布林带数据
        """
        results = {}

        for instrument in instruments:
            try:
                # 获取历史行情数据
                market_data = self.data_provider.get_market_data(
                    [instrument],
                    ['close'],
                    '1d',
                    start_date,
                    end_date
                )

                if instrument in market_data:
                    df = market_data[instrument]

                    if len(df) >= period:
                        # 计算布林带
                        df['bb_middle'] = df['close'].rolling(window=period).mean()
                        bb_std = df['close'].rolling(window=period).std()
                        df['bb_upper'] = df['bb_middle'] + (bb_std * std_dev)
                        df['bb_lower'] = df['bb_middle'] - (bb_std * std_dev)
                        df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']
                        df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])

                        # 计算信号
                        df['bb_signal'] = 0
                        df.loc[df['bb_position'] > 0.8, 'bb_signal'] = -1  # 接近上轨
                        df.loc[df['bb_position'] < 0.2, 'bb_signal'] = 1   # 接近下轨

                        results[instrument] = df
                        logger.debug(f"计算 {instrument} 布林带成功")

            except Exception as e:
                logger.error(f"计算 {instrument} 布林带失败: {e}")
                continue

        return results

    def get_all_technical_signals(self,
                                 instruments: List[str],
                                 start_date: str = None,
                                 end_date: str = None) -> Dict[str, pd.DataFrame]:
        """
        获取所有技术信号

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        start_date : str
            开始日期
        end_date : str
            结束日期

        Returns
        -------
        Dict[str, pd.DataFrame]
            综合技术信号数据
        """
        all_results = {}

        for instrument in instruments:
            try:
                # 获取各类信号
                ma_signals = self.get_ma_signals([instrument], start_date=start_date, end_date=end_date)
                rsi_signals = self.get_rsi_signals([instrument], start_date=start_date, end_date=end_date)
                macd_signals = self.get_macd_signals([instrument], start_date=start_date, end_date=end_date)
                bb_signals = self.get_bollinger_bands([instrument], start_date=start_date, end_date=end_date)

                # 合并信号
                dfs = []
                if instrument in ma_signals:
                    dfs.append(ma_signals[instrument][['ma_signal', 'ma_cross']])
                if instrument in rsi_signals:
                    dfs.append(rsi_signals[instrument][['rsi_signal']])
                if instrument in macd_signals:
                    dfs.append(macd_signals[instrument][['macd_signal', 'macd_cross']])
                if instrument in bb_signals:
                    dfs.append(bb_signals[instrument][['bb_signal']])

                if dfs:
                    # 合并所有信号
                    merged_df = dfs[0]
                    for df in dfs[1:]:
                        merged_df = pd.merge(merged_df, df, left_index=True, right_index=True, how='outer')

                    # 综合信号
                    signal_columns = [col for col in merged_df.columns if 'signal' in col]
                    merged_df['combined_signal'] = merged_df[signal_columns].sum(axis=1)
                    merged_df['combined_signal'] = merged_df['combined_signal'].clip(-1, 1)

                    all_results[instrument] = merged_df
                    logger.debug(f"获取 {instrument} 综合技术信号成功")

            except Exception as e:
                logger.error(f"获取 {instrument} 综合技术信号失败: {e}")
                continue

        return all_results

    def _format_date(self, date_str: str) -> str:
        """格式化日期字符串"""
        return self.data_provider._format_date(date_str)

    def _preprocess_technical_factors(self, df: pd.DataFrame, instrument: str) -> pd.DataFrame:
        """预处理技术面因子数据"""
        # 确保数值字段
        numeric_fields = df.select_dtypes(include=['object']).columns
        for field in numeric_fields:
            if field not in ['ts_code', 'trade_date']:
                df[field] = pd.to_numeric(df[field], errors='coerce')

        # 添加股票代码
        df['instrument'] = instrument

        # 设置日期索引
        if 'trade_date' in df.columns:
            df['date'] = pd.to_datetime(df['trade_date'], format='%Y%m%d')
            df = df.set_index('date')

        return df

    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """计算RSI指标"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def _calculate_macd(self,
                       prices: pd.Series,
                       fast_period: int = 12,
                       slow_period: int = 26,
                       signal_period: int = 9) -> pd.DataFrame:
        """计算MACD指标"""
        exp1 = prices.ewm(span=fast_period).mean()
        exp2 = prices.ewm(span=slow_period).mean()
        macd = exp1 - exp2
        signal_line = macd.ewm(span=signal_period).mean()
        histogram = macd - signal_line

        return pd.DataFrame({
            'macd': macd,
            'macd_signal_line': signal_line,
            'macd_histogram': histogram
        })