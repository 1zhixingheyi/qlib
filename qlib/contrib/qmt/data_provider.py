# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT数据提供者模块

实现基于QMT的实时和高频数据获取功能，支持：
1. tick级数据获取
2. 分钟级K线数据
3. 实时行情推送
4. 历史数据查询
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Union, Any
from datetime import datetime, timedelta
import time
import threading
from collections import defaultdict

try:
    from xtquant import xtdata, xtconstant
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False
    print("Warning: QMT xtquant module not found. Please install QMT to use this provider.")

from qlib.data.data import BaseProvider
from qlib.data.storage import FeatureStorage
from qlib.log import get_module_logger
from qlib.utils import init_instance_by_config


class QMTDataProvider(BaseProvider):
    """
    QMT数据提供者类

    提供基于QMT的实时和高频数据访问功能，继承qlib的BaseProvider接口
    """

    def __init__(self, qmt_path: str = None, qmt_exe_path: str = None, session_id: int = 0, **kwargs):
        """
        初始化QMT数据提供者

        Parameters
        ----------
        qmt_path : str, optional
            QMT安装路径，如果未指定则尝试自动检测
        qmt_exe_path : str, optional
            QMT可执行文件路径
        session_id : int, default 0
            QMT会话ID
        **kwargs : dict
            其他配置参数
        """
        if not QMT_AVAILABLE:
            raise ImportError("QMT xtquant module is required. Please install QMT first.")

        self.logger = get_module_logger("QMTDataProvider")
        self.qmt_path = qmt_path
        self.qmt_exe_path = qmt_exe_path
        self.session_id = session_id
        self.kwargs = kwargs

        # 数据缓存
        self._data_cache = defaultdict(dict)
        self._cache_lock = threading.Lock()
        self._cache_timeout = kwargs.get('cache_timeout', 60)  # 缓存超时时间(秒)

        # 连接状态
        self._connected = False
        self._connect_lock = threading.Lock()

        # 支持的频率
        self.supported_frequencies = [
            'tick', '1m', '5m', '15m', '30m', '1h', '1d'
        ]

        # 初始化QMT连接
        self._init_connection()

    def _init_connection(self):
        """初始化QMT连接"""
        try:
            # 连接QMT数据服务
            if hasattr(xtdata, 'connect'):
                result = xtdata.connect(path=self.qmt_path, session_id=self.session_id)
                self._connected = (result == 0)
            else:
                # 旧版本QMT可能不需要显式连接
                self._connected = True

            if self._connected:
                self.logger.info(f"Successfully connected to QMT (session_id: {self.session_id})")
            else:
                self.logger.error("Failed to connect to QMT")

        except Exception as e:
            self.logger.error(f"Error connecting to QMT: {e}")
            self._connected = False

    def is_connected(self) -> bool:
        """检查QMT连接状态"""
        return self._connected

    def get_instruments(self, market: str = 'all') -> List[str]:
        """
        获取股票列表

        Parameters
        ----------
        market : str, default 'all'
            市场类型，可选：'all', 'sz', 'sh'

        Returns
        -------
        List[str]
            股票代码列表
        """
        if not self._connected:
            self._init_connection()

        try:
            # 获取A股列表
            stock_list = xtdata.get_stock_list_in_sector('沪深A股')

            if market.lower() == 'sz':
                stock_list = [s for s in stock_list if s.endswith('.SZ')]
            elif market.lower() == 'sh':
                stock_list = [s for s in stock_list if s.endswith('.SH')]

            return sorted(stock_list)

        except Exception as e:
            self.logger.error(f"Error getting instruments: {e}")
            return []

    def get_market_data(
        self,
        instruments: Union[str, List[str]],
        fields: Union[str, List[str]] = ['open', 'high', 'low', 'close', 'volume'],
        frequency: str = '1d',
        start_date: str = None,
        end_date: str = None,
        count: int = None
    ) -> pd.DataFrame:
        """
        获取市场数据

        Parameters
        ----------
        instruments : str or List[str]
            股票代码或代码列表
        fields : str or List[str], default ['open', 'high', 'low', 'close', 'volume']
            数据字段
        frequency : str, default '1d'
            数据频率，支持：'tick', '1m', '5m', '15m', '30m', '1h', '1d'
        start_date : str, optional
            开始日期 (YYYY-MM-DD)
        end_date : str, optional
            结束日期 (YYYY-MM-DD)
        count : int, optional
            数据条数，如果指定则优先使用

        Returns
        -------
        pd.DataFrame
            市场数据，MultiIndex格式：(instrument, datetime)
        """
        if not self._connected:
            self._init_connection()

        # 参数标准化
        if isinstance(instruments, str):
            instruments = [instruments]
        if isinstance(fields, str):
            fields = [fields]

        # 检查频率支持
        if frequency not in self.supported_frequencies:
            raise ValueError(f"Unsupported frequency: {frequency}")

        try:
            # QMT数据获取
            data_dict = {}

            for instrument in instruments:
                try:
                    # 获取数据
                    data = xtdata.get_market_data(
                        stock_list=[instrument],
                        period=frequency,
                        start_time=start_date,
                        end_time=end_date,
                        count=count,
                        dividend_type='front'  # 前复权
                    )

                    if data and instrument in data:
                        instrument_data = data[instrument]

                        # 转换字段名
                        field_mapping = {
                            'open': 'open',
                            'high': 'high',
                            'low': 'low',
                            'close': 'close',
                            'volume': 'volume',
                            'amount': 'amount',
                            'preClose': 'preClose',
                            'settle': 'settle'
                        }

                        # 筛选请求的字段
                        available_fields = [f for f in fields if f in instrument_data.columns]
                        if available_fields:
                            data_dict[instrument] = instrument_data[available_fields]

                except Exception as e:
                    self.logger.warning(f"Error getting data for {instrument}: {e}")
                    continue

            # 合并数据为MultiIndex DataFrame
            if data_dict:
                result_df = pd.concat(data_dict, axis=1, keys=data_dict.keys())
                return result_df
            else:
                return pd.DataFrame()

        except Exception as e:
            self.logger.error(f"Error getting market data: {e}")
            return pd.DataFrame()

    def get_tick_data(
        self,
        instruments: Union[str, List[str]],
        count: int = 1000
    ) -> Dict[str, pd.DataFrame]:
        """
        获取tick级数据

        Parameters
        ----------
        instruments : str or List[str]
            股票代码或代码列表
        count : int, default 1000
            获取tick数量

        Returns
        -------
        Dict[str, pd.DataFrame]
            每个股票的tick数据
        """
        if not self._connected:
            self._init_connection()

        if isinstance(instruments, str):
            instruments = [instruments]

        tick_data = {}

        try:
            for instrument in instruments:
                # 获取tick数据
                data = xtdata.get_full_tick([instrument])

                if data and instrument in data:
                    df = data[instrument]

                    # 只返回最近的count条数据
                    if len(df) > count:
                        df = df.tail(count)

                    tick_data[instrument] = df

        except Exception as e:
            self.logger.error(f"Error getting tick data: {e}")

        return tick_data

    def get_order_book(self, instruments: Union[str, List[str]]) -> Dict[str, pd.DataFrame]:
        """
        获取买卖盘数据（深度数据）

        Parameters
        ----------
        instruments : str or List[str]
            股票代码或代码列表

        Returns
        -------
        Dict[str, pd.DataFrame]
            每个股票的盘口数据
        """
        if not self._connected:
            self._init_connection()

        if isinstance(instruments, str):
            instruments = [instruments]

        order_book = {}

        try:
            for instrument in instruments:
                # 获取深度数据
                # 注意：QMT的深度数据获取可能需要特定权限
                data = xtdata.get_market_data(
                    stock_list=[instrument],
                    period='tick'
                )

                if data and instrument in data:
                    df = data[instrument]
                    # 这里可以进一步处理深度数据格式
                    order_book[instrument] = df

        except Exception as e:
            self.logger.error(f"Error getting order book: {e}")

        return order_book

    def subscribe_realtime(
        self,
        instruments: List[str],
        frequency: str = '1d',
        callback=None
    ) -> bool:
        """
        订阅实时行情

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        frequency : str, default '1d'
            订阅频率
        callback : callable, optional
            回调函数，接收(instrument, data)参数

        Returns
        -------
        bool
            订阅是否成功
        """
        if not self._connected:
            self._init_connection()

        try:
            # 定义回调函数
            def on_data(data):
                if callback:
                    callback(data)
                # 可以在这里添加缓存逻辑

            # 订阅行情
            for instrument in instruments:
                xtdata.subscribe_quote(instrument, period=frequency, callback=on_data)

            self.logger.info(f"Subscribed to {len(instruments)} instruments")
            return True

        except Exception as e:
            self.logger.error(f"Error subscribing to realtime data: {e}")
            return False

    def unsubscribe_realtime(self, instruments: List[str], frequency: str = '1d') -> bool:
        """
        取消订阅实时行情

        Parameters
        ----------
        instruments : List[str]
            股票代码列表
        frequency : str, default '1d'
            订阅频率

        Returns
        -------
        bool
            取消订阅是否成功
        """
        try:
            for instrument in instruments:
                xtdata.unsubscribe_quote(instrument, period=frequency)

            self.logger.info(f"Unsubscribed from {len(instruments)} instruments")
            return True

        except Exception as e:
            self.logger.error(f"Error unsubscribing from realtime data: {e}")
            return False

    def get_trading_calendar(self, start_date: str = None, end_date: str = None) -> List[str]:
        """
        获取交易日历

        Parameters
        ----------
        start_date : str, optional
            开始日期
        end_date : str, optional
            结束日期

        Returns
        -------
        List[str]
            交易日历列表
        """
        try:
            # QMT获取交易日历
            trading_days = xtdata.get_trading_date('SH', start_date, end_date)
            return trading_days.tolist()

        except Exception as e:
            self.logger.error(f"Error getting trading calendar: {e}")
            return []

    def get_stock_info(self, instrument: str) -> Dict[str, Any]:
        """
        获取股票基本信息

        Parameters
        ----------
        instrument : str
            股票代码

        Returns
        -------
        Dict[str, Any]
            股票基本信息
        """
        try:
            # 获取股票信息
            info = {
                'code': instrument,
                'name': xtdata.get_instrument_detail(instrument).get('InstrumentName', ''),
                'market': 'SZ' if instrument.endswith('.SZ') else 'SH',
                'status': 'active'
            }
            return info

        except Exception as e:
            self.logger.error(f"Error getting stock info for {instrument}: {e}")
            return {}

    def format_for_qlib(self, data: pd.DataFrame, frequency: str = '1d') -> pd.DataFrame:
        """
        将QMT数据格式转换为qlib格式

        Parameters
        ----------
        data : pd.DataFrame
            QMT原始数据
        frequency : str, default '1d'
            数据频率

        Returns
        -------
        pd.DataFrame
            qlib格式数据
        """
        if data.empty:
            return data

        # 转换时间索引
        if not isinstance(data.index, pd.DatetimeIndex):
            data.index = pd.to_datetime(data.index)

        # 重命名列以符合qlib约定
        column_mapping = {
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'volume': 'volume',
            'amount': 'amount'
        }

        data = data.rename(columns=column_mapping)

        # 确保数据类型正确
        numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
        for col in numeric_columns:
            if col in data.columns:
                data[col] = pd.to_numeric(data[col], errors='coerce')

        return data

    def close(self):
        """关闭连接"""
        try:
            if hasattr(xtdata, 'disconnect'):
                xtdata.disconnect()
            self._connected = False
            self.logger.info("QMT connection closed")
        except Exception as e:
            self.logger.error(f"Error closing QMT connection: {e}")