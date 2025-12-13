# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
Tushare数据提供者

提供Tushare Pro的股票行情数据接口，包括：
1. 日线/周线/月线行情
2. 分钟线行情
3. 复权因子
4. 基础股票信息
"""

import pandas as pd
import numpy as np
import time
import requests
import json
import logging
from typing import List, Dict, Optional, Union, Any
from datetime import datetime, timedelta
from pathlib import Path

from qlib.data.data import BaseProvider
from qlib.data.storage import FeatureStorage
from qlib.log import get_module_logger
from qlib.utils import init_instance_by_config

from .config import config

logger = get_module_logger(__name__)


class TushareDataProvider(BaseProvider):
    """Tushare数据提供者"""

    def __init__(self, **kwargs):
        """
        初始化Tushare数据提供者

        Parameters
        ----------
        kwargs : dict
            额外的配置参数
        """
        super().__init__(**kwargs)

        # 配置信息
        self.config = config
        self.api_params = config.get_api_params()

        # 支持的频率
        self.supported_frequencies = ['1d', '1w', '1m', '5m', '15m', '30m', '60m']

        # 请求计数和限制
        self.request_count = 0
        self.last_request_time = 0

        logger.info("TushareDataProvider初始化完成")

    def _make_api_request(self, api_name: str, params: dict = None) -> dict:
        """
        发起Tushare API请求

        Parameters
        ----------
        api_name : str
            API接口名称
        params : dict
            请求参数

        Returns
        -------
        dict
            API响应数据
        """
        if params is None:
            params = {}

        # 添加token
        params['token'] = self.api_params['token']

        # 速率限制
        self._rate_limit()

        url = f"{self.api_params['api_url']}/{api_name}"

        for attempt in range(self.api_params['max_retries']):
            try:
                response = requests.post(
                    url,
                    json=params,
                    timeout=self.api_params['timeout']
                )

                if response.status_code == 200:
                    data = response.json()

                    if data.get('code') == 0:
                        logger.debug(f"API请求成功: {api_name}")
                        return data
                    else:
                        error_msg = data.get('msg', '未知错误')
                        logger.error(f"API请求失败: {api_name}, 错误: {error_msg}")

                else:
                    logger.error(f"HTTP请求失败: {api_name}, 状态码: {response.status_code}")

            except Exception as e:
                logger.error(f"API请求异常: {api_name}, 尝试 {attempt + 1}/{self.api_params['max_retries']}, 错误: {e}")

                if attempt < self.api_params['max_retries'] - 1:
                    time.sleep(2 ** attempt)  # 指数退避

        raise Exception(f"API请求最终失败: {api_name}")

    def _rate_limit(self):
        """实施速率限制"""
        current_time = time.time()
        time_diff = current_time - self.last_request_time

        if time_diff < self.api_params['request_delay']:
            sleep_time = self.api_params['request_delay'] - time_diff
            time.sleep(sleep_time)

        self.last_request_time = time.time()

    def get_stock_list(self, exchange: str = '') -> List[str]:
        """
        获取股票列表

        Parameters
        ----------
        exchange : str
            交易所代码，SSE/SZSE，空表示全部

        Returns
        -------
        List[str]
            股票代码列表
        """
        try:
            params = {}
            if exchange:
                params['exchange'] = exchange

            result = self._make_api_request('stock_basic', params)

            if result.get('data') and result['data'].get('fields') and result['data'].get('items'):
                df = pd.DataFrame(
                    result['data']['items'],
                    columns=result['data']['fields']
                )

                # 转换为qlib格式: 代码.交易所
                stock_codes = []
                for _, row in df.iterrows():
                    if row['list_status'] == 'L':  # 上市状态
                        exchange_suffix = '.SH' if row['market'] in ['主板', '科创板'] else '.SZ'
                        stock_codes.append(f"{row['ts_code']}")

                logger.info(f"获取股票列表成功，共{len(stock_codes)}只")
                return stock_codes
            else:
                logger.warning("股票列表数据为空")
                return []

        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            return []

    def get_market_data(self,
                       instruments: List[str],
                       fields: List[str] = None,
                       frequency: str = '1d',
                       start_time: str = None,
                       end_time: str = None,
                       **kwargs) -> Dict[str, pd.DataFrame]:
        """
        获取市场数据

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        fields : List[str]
            数据字段列表
        frequency : str
            数据频率
        start_time : str
            开始时间
        end_time : str
            结束时间

        Returns
        -------
        Dict[str, pd.DataFrame]
            股票数据字典
        """
        if frequency not in self.supported_frequencies:
            raise ValueError(f"不支持的数据频率: {frequency}")

        if not fields:
            fields = ['open', 'high', 'low', 'close', 'volume', 'amount']

        # 确定API接口
        if frequency == '1d':
            api_name = 'daily'
        elif frequency == '1w':
            api_name = 'weekly'
        elif frequency == '1m':
            api_name = 'daily'  # 分钟线需要特殊处理
        else:
            raise ValueError(f"暂不支持的数据频率: {frequency}")

        results = {}

        for i, instrument in enumerate(instruments):
            try:
                logger.debug(f"获取 {instrument} 数据 ({i+1}/{len(instruments)})")

                # 构建请求参数
                params = {
                    'ts_code': instrument,
                    'start_date': self._format_date(start_time) if start_time else '',
                    'end_date': self._format_date(end_time) if end_time else ''
                }

                # 发起API请求
                result = self._make_api_request(api_name, params)

                if result.get('data') and result['data'].get('items'):
                    df = pd.DataFrame(
                        result['data']['items'],
                        columns=result['data']['fields']
                    )

                    if not df.empty:
                        # 数据预处理
                        df = self._preprocess_market_data(df, fields)
                        results[instrument] = df
                        logger.debug(f"获取 {instrument} 数据成功: {df.shape}")
                    else:
                        logger.warning(f"{instrument} 数据为空")

                else:
                    logger.warning(f"{instrument} 无数据返回")

            except Exception as e:
                logger.error(f"获取 {instrument} 数据失败: {e}")
                continue

        return results

    def get_financial_data(self,
                          instruments: List[str],
                          report_type: str = 'income',
                          start_time: str = None,
                          end_time: str = None) -> Dict[str, pd.DataFrame]:
        """
        获取财务数据

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        report_type : str
            报表类型: income/balance/cashflow
        start_time : str
            开始时间
        end_time : str
            结束时间

        Returns
        -------
        Dict[str, pd.DataFrame]
            财务数据字典
        """
        api_mapping = {
            'income': 'income',
            'balance': 'balancesheet',
            'cashflow': 'cashflow'
        }

        if report_type not in api_mapping:
            raise ValueError(f"不支持的报表类型: {report_type}")

        api_name = api_mapping[report_type]
        results = {}

        for instrument in instruments:
            try:
                params = {
                    'ts_code': instrument,
                    'start_date': self._format_date(start_time) if start_time else '',
                    'end_date': self._format_date(end_time) if end_time else ''
                }

                result = self._make_api_request(api_name, params)

                if result.get('data') and result['data'].get('items'):
                    df = pd.DataFrame(
                        result['data']['items'],
                        columns=result['data']['fields']
                    )

                    if not df.empty:
                        results[instrument] = df
                        logger.debug(f"获取 {instrument} {report_type} 数据成功: {df.shape}")

            except Exception as e:
                logger.error(f"获取 {instrument} {report_type} 数据失败: {e}")
                continue

        return results

    def _format_date(self, date_str: str) -> str:
        """
        格式化日期字符串

        Parameters
        ----------
        date_str : str
            日期字符串

        Returns
        -------
        str
            格式化后的日期字符串 (YYYYMMDD)
        """
        if not date_str:
            return ''

        # 移除分隔符
        date_str = date_str.replace('-', '').replace('/', '')

        # 确保长度为8
        if len(date_str) == 8:
            return date_str
        elif len(date_str) == 6:  # YYMMDD
            return f'20{date_str}'
        else:
            logger.warning(f"日期格式不正确: {date_str}")
            return date_str

    def _preprocess_market_data(self, df: pd.DataFrame, fields: List[str]) -> pd.DataFrame:
        """
        预处理市场数据

        Parameters
        ----------
        df : pd.DataFrame
            原始数据
        fields : List[str]
            需要的字段

        Returns
        -------
        pd.DataFrame
            处理后的数据
        """
        # 确保日期字段
        if 'trade_date' in df.columns:
            df['date'] = pd.to_datetime(df['trade_date'], format='%Y%m%d')
            df = df.set_index('date')
            df = df.sort_index()

        # 确保数值字段
        numeric_fields = ['open', 'high', 'low', 'close', 'vol', 'amount', 'pre_close', 'change', 'pct_chg']
        for field in numeric_fields:
            if field in df.columns:
                df[field] = pd.to_numeric(df[field], errors='coerce')

        # 字段映射
        field_mapping = {
            'vol': 'volume',
            'pct_chg': 'pct_change'
        }

        df = df.rename(columns=field_mapping)

        # 选择需要的字段
        available_fields = [f for f in fields if f in df.columns]
        if available_fields:
            df = df[available_fields]

        return df

    def get_trading_days(self, exchange: str = 'SSE', start_date: str = None, end_date: str = None) -> List[str]:
        """
        获取交易日历

        Parameters
        ----------
        exchange : str
            交易所代码
        start_date : str
            开始日期
        end_date : str
            结束日期

        Returns
        -------
        List[str]
            交易日列表
        """
        try:
            params = {
                'exchange': exchange,
                'start_date': self._format_date(start_date),
                'end_date': self._format_date(end_date)
            }

            result = self._make_api_request('trade_cal', params)

            if result.get('data') and result['data'].get('items'):
                df = pd.DataFrame(
                    result['data']['items'],
                    columns=result['data']['fields']
                )

                # 只返回交易日
                trading_days = df[df['is_open'] == 1]['cal_date'].tolist()
                return trading_days
            else:
                return []

        except Exception as e:
            logger.error(f"获取交易日历失败: {e}")
            return []