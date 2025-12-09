# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
Tushare基本面数据提供者

提供Tushare Pro的基本面数据接口，包括：
1. 财务指标数据
2. 主营业务构成
3. 盈利能力数据
4. 成长性数据
5. 偿债能力数据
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


class TushareFinDataProvider:
    """Tushare基本面数据提供者"""

    def __init__(self):
        """初始化基本面数据提供者"""
        self.data_provider = TushareDataProvider()
        logger.info("TushareFinDataProvider初始化完成")

    def get_fina_indicator(self,
                          instruments: List[str],
                          start_date: str = None,
                          end_date: str = None) -> Dict[str, pd.DataFrame]:
        """
        获取财务指标数据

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
            财务指标数据
        """
        results = {}

        for instrument in instruments:
            try:
                logger.debug(f"获取 {instrument} 财务指标数据")

                params = {
                    'ts_code': instrument,
                    'start_date': self._format_date(start_date) if start_date else '',
                    'end_date': self._format_date(end_date) if end_date else ''
                }

                result = self.data_provider._make_api_request('fina_indicator', params)

                if result.get('data') and result['data'].get('items'):
                    df = pd.DataFrame(
                        result['data']['items'],
                        columns=result['data']['fields']
                    )

                    if not df.empty:
                        # 数据预处理
                        df = self._preprocess_fina_indicator(df, instrument)
                        results[instrument] = df
                        logger.debug(f"获取 {instrument} 财务指标成功: {df.shape}")

            except Exception as e:
                logger.error(f"获取 {instrument} 财务指标失败: {e}")
                continue

        return results

    def get_main_business(self,
                         instruments: List[str],
                         start_date: str = None,
                         end_date: str = None) -> Dict[str, pd.DataFrame]:
        """
        获取主营业务构成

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
            主营业务数据
        """
        results = {}

        for instrument in instruments:
            try:
                logger.debug(f"获取 {instrument} 主营业务数据")

                params = {
                    'ts_code': instrument,
                    'start_date': self._format_date(start_date) if start_date else '',
                    'end_date': self._format_date(end_date) if end_date else ''
                }

                result = self.data_provider._make_api_request('main_business', params)

                if result.get('data') and result['data'].get('items'):
                    df = pd.DataFrame(
                        result['data']['items'],
                        columns=result['data']['fields']
                    )

                    if not df.empty:
                        # 数据预处理
                        df = self._preprocess_main_business(df, instrument)
                        results[instrument] = df
                        logger.debug(f"获取 {instrument} 主营业务成功: {df.shape}")

            except Exception as e:
                logger.error(f"获取 {instrument} 主营业务失败: {e}")
                continue

        return results

    def get_profitability_indicators(self, instruments: List[str], periods: int = 4) -> Dict[str, pd.DataFrame]:
        """
        获取盈利能力指标

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        periods : int
            获取期数

        Returns
        -------
        Dict[str, pd.DataFrame]
            盈利能力指标
        """
        profitability_fields = [
            'roe',  # 净资产收益率
            'roa',  # 总资产收益率
            'gross_profit_margin',  # 毛利率
            'net_profit_margin',  # 净利率
            'ebit_margin',  # 息税前利润率
            'operating_profit_margin',  # 营业利润率
        ]

        results = {}
        for instrument in instruments:
            try:
                # 获取财务指标数据
                fin_data = self.get_fina_indicator([instrument])

                if instrument in fin_data:
                    df = fin_data[instrument]

                    # 选择盈利能力相关字段
                    available_fields = [f for f in profitability_fields if f in df.columns]

                    if available_fields:
                        df = df[available_fields + ['end_date']]
                        df = df.tail(periods)  # 获取最近N期数据
                        results[instrument] = df

            except Exception as e:
                logger.error(f"获取 {instrument} 盈利能力指标失败: {e}")
                continue

        return results

    def get_growth_indicators(self, instruments: List[str], periods: int = 4) -> Dict[str, pd.DataFrame]:
        """
        获取成长性指标

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        periods : int
            获取期数

        Returns
        -------
        Dict[str, pd.DataFrame]
            成长性指标
        """
        growth_fields = [
            'or_yoy',  # 营业收入同比增长率
            'profit_yoy',  # 净利润同比增长率
            'profit_ato_yoy',  # 归母净利润同比增长率
            'assets_yoy',  # 总资产同比增长率
            'nca_yoy',  # 净资产同比增长率
        ]

        results = {}
        for instrument in instruments:
            try:
                # 获取财务指标数据
                fin_data = self.get_fina_indicator([instrument])

                if instrument in fin_data:
                    df = fin_data[instrument]

                    # 选择成长性相关字段
                    available_fields = [f for f in growth_fields if f in df.columns]

                    if available_fields:
                        df = df[available_fields + ['end_date']]
                        df = df.tail(periods)  # 获取最近N期数据
                        results[instrument] = df

            except Exception as e:
                logger.error(f"获取 {instrument} 成长性指标失败: {e}")
                continue

        return results

    def get_solvency_indicators(self, instruments: List[str], periods: int = 4) -> Dict[str, pd.DataFrame]:
        """
        获取偿债能力指标

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        periods : int
            获取期数

        Returns
        -------
        Dict[str, pd.DataFrame]
            偿债能力指标
        """
        solvency_fields = [
            'debt_to_assets',  # 资产负债率
            'debt_to_eqt',  # 产权比率
            'current_ratio',  # 流动比率
            'quick_ratio',  # 速动比率
            'cash_ratio',  # 现金比率
            'ebit_to_interest',  # 利息保障倍数
        ]

        results = {}
        for instrument in instruments:
            try:
                # 获取财务指标数据
                fin_data = self.get_fina_indicator([instrument])

                if instrument in fin_data:
                    df = fin_data[instrument]

                    # 选择偿债能力相关字段
                    available_fields = [f for f in solvency_fields if f in df.columns]

                    if available_fields:
                        df = df[available_fields + ['end_date']]
                        df = df.tail(periods)  # 获取最近N期数据
                        results[instrument] = df

            except Exception as e:
                logger.error(f"获取 {instrument} 偿债能力指标失败: {e}")
                continue

        return results

    def get_comprehensive_fina_data(self, instruments: List[str], periods: int = 4) -> Dict[str, pd.DataFrame]:
        """
        获取综合基本面数据

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        periods : int
            获取期数

        Returns
        -------
        Dict[str, pd.DataFrame]
            综合基本面数据
        """
        all_results = {}

        for instrument in instruments:
            try:
                # 获取各类指标
                profitability = self.get_profitability_indicators([instrument], periods)
                growth = self.get_growth_indicators([instrument], periods)
                solvency = self.get_solvency_indicators([instrument], periods)

                # 合并数据
                dfs = []
                if instrument in profitability:
                    dfs.append(profitability[instrument])
                if instrument in growth:
                    dfs.append(growth[instrument])
                if instrument in solvency:
                    dfs.append(solvency[instrument])

                if dfs:
                    # 按end_date合并
                    merged_df = dfs[0]
                    for df in dfs[1:]:
                        merged_df = pd.merge(
                            merged_df, df,
                            on='end_date',
                            how='outer',
                            suffixes=('', '_dup')
                        )

                    # 去除重复列
                    merged_df = merged_df.loc[:, ~merged_df.columns.duplicated()]

                    # 设置日期索引
                    merged_df['date'] = pd.to_datetime(merged_df['end_date'], format='%Y%m%d')
                    merged_df = merged_df.set_index('date')
                    merged_df = merged_df.drop('end_date', axis=1)

                    all_results[instrument] = merged_df
                    logger.debug(f"获取 {instrument} 综合基本面数据成功: {merged_df.shape}")

            except Exception as e:
                logger.error(f"获取 {instrument} 综合基本面数据失败: {e}")
                continue

        return all_results

    def _format_date(self, date_str: str) -> str:
        """格式化日期字符串"""
        return self.data_provider._format_date(date_str)

    def _preprocess_fina_indicator(self, df: pd.DataFrame, instrument: str) -> pd.DataFrame:
        """预处理财务指标数据"""
        # 确保数值字段
        numeric_fields = df.select_dtypes(include=['object']).columns
        for field in numeric_fields:
            if field not in ['ts_code', 'ann_date', 'end_date']:
                df[field] = pd.to_numeric(df[field], errors='coerce')

        # 添加股票代码
        df['instrument'] = instrument

        return df

    def _preprocess_main_business(self, df: pd.DataFrame, instrument: str) -> pd.DataFrame:
        """预处理主营业务数据"""
        # 确保数值字段
        numeric_fields = ['b_income', 'b_income_ratio', 'b_cost', 'b_cost_ratio', 'b_gross_profit', 'b_gp_ratio']
        for field in numeric_fields:
            if field in df.columns:
                df[field] = pd.to_numeric(df[field], errors='coerce')

        # 添加股票代码
        df['instrument'] = instrument

        return df