#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多数据源聚合收集器
支持AKShare、Tushare、Baostock等数据源的智能切换和回退机制

Date: 2025-12-10
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union, Tuple
from pathlib import Path
import time
import json
from abc import ABC, abstractmethod
from loguru import logger

# 尝试导入各个数据源
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    logger.warning("AKShare not available")

try:
    import tushare as ts
    TUSHARE_AVAILABLE = True
except ImportError:
    TUSHARE_AVAILABLE = False
    logger.warning("Tushare not available")

try:
    import baostock as bs
    BAOSTOCK_AVAILABLE = True
except ImportError:
    BAOSTOCK_AVAILABLE = False
    logger.warning("Baostock not available")

from ..config.data_sources import (
    DATA_SOURCE_PRIORITY,
    TUSHARE_CONFIG,
    BAOSTOCK_CONFIG,
    AKSHARE_CONFIG,
    FALLBACK_STRATEGY,
    LOCAL_CACHE_CONFIG
)


class DataSourceAdapter(ABC):
    """数据源适配器基类"""

    def __init__(self, config: Dict):
        self.config = config
        self.name = self.__class__.__name__.replace('Adapter', '').lower()

    @abstractmethod
    def get_stock_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取股票数据"""
        pass

    @abstractmethod
    def get_stock_list(self) -> List[str]:
        """获取股票列表"""
        pass

    def is_available(self) -> bool:
        """检查数据源是否可用"""
        return True


class TushareAdapter(DataSourceAdapter):
    """Tushare数据源适配器"""

    def __init__(self, config: Dict):
        super().__init__(config)
        if TUSHARE_AVAILABLE and config.get('token'):
            ts.set_token(config['token'])
            self.pro = ts.pro_api()
            self.available = True
        else:
            self.available = False
            logger.error("Tushare not available or missing token")

    def get_stock_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取股票日线数据"""
        if not self.available:
            raise ValueError("Tushare not available")

        # 转换股票代码格式
        ts_code = self._convert_symbol(symbol)

        # 格式化日期
        start_str = start_date.replace('-', '')
        end_str = end_date.replace('-', '')

        try:
            df = self.pro.daily(ts_code=ts_code, start_date=start_str, end_date=end_str)
            if df.empty:
                logger.warning(f"Tushare returned empty data for {symbol}")
                return pd.DataFrame()

            # 标准化列名
            df = self._standardize_columns(df, source='tushare')
            return df
        except Exception as e:
            logger.error(f"Tushare data fetch failed for {symbol}: {e}")
            raise

    def get_stock_list(self) -> List[str]:
        """获取股票列表"""
        if not self.available:
            return []

        try:
            # 获取A股列表
            df = self.pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name')
            if not df.empty:
                return df['ts_code'].tolist()[:100]  # 限制数量避免过多请求
            return []
        except Exception as e:
            logger.error(f"Tushare stock list fetch failed: {e}")
            return []

    def _convert_symbol(self, symbol: str) -> str:
        """转换股票代码格式"""
        if '.' in symbol:
            return symbol  # 已经是tushare格式
        elif symbol.startswith('6'):
            return f"{symbol}.SH"
        elif symbol.startswith(('0', '3')):
            return f"{symbol}.SZ"
        return symbol

    def _standardize_columns(self, df: pd.DataFrame, source: str) -> pd.DataFrame:
        """标准化列名"""
        if source == 'tushare':
            column_mapping = {
                'ts_code': 'symbol',
                'trade_date': 'date',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'vol': 'volume',
                'amount': 'amount'
            }
            df = df.rename(columns=column_mapping)
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)
        return df

    def is_available(self) -> bool:
        return self.available and TUSHARE_AVAILABLE


class BaostockAdapter(DataSourceAdapter):
    """Baostock数据源适配器"""

    def __init__(self, config: Dict):
        super().__init__(config)
        if BAOSTOCK_AVAILABLE:
            try:
                login_result = bs.login()
                self.available = login_result.error_code == '0'
                if not self.available:
                    logger.error(f"Baostock login failed: {login_result.error_msg}")
            except Exception as e:
                logger.error(f"Baostock login error: {e}")
                self.available = False
        else:
            self.available = False

    def get_stock_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取股票数据"""
        if not self.available:
            raise ValueError("Baostock not available")

        # 转换股票代码格式
        code = self._convert_symbol(symbol)

        try:
            rs = bs.query_history_k_data_plus(
                code,
                "date,open,high,low,close,volume,amount",
                start_date=start_date,
                end_date=end_date,
                frequency="d"
            )

            data_list = []
            while (rs.error_code == '0') & rs.next():
                data_list.append(rs.get_row_data())

            if not data_list:
                logger.warning(f"Baostock returned empty data for {symbol}")
                return pd.DataFrame()

            df = pd.DataFrame(data_list, columns=['date', 'open', 'high', 'low', 'close', 'volume', 'amount'])
            df = self._standardize_columns(df, source='baostock')
            df['symbol'] = symbol
            return df
        except Exception as e:
            logger.error(f"Baostock data fetch failed for {symbol}: {e}")
            raise

    def get_stock_list(self) -> List[str]:
        """获取股票列表"""
        if not self.available:
            return []

        try:
            rs = bs.query_stock_basic()
            data_list = []
            while (rs.error_code == '0') & rs.next():
                data_list.append(rs.get_row_data())

            if data_list:
                df = pd.DataFrame(data_list, columns=rs.fields)
                # 转换为标准格式，限制数量
                symbols = []
                for code in df['code'].head(50):  # 限制数量
                    if code.startswith('sh.6'):
                        symbols.append(code[3:] + '.SH')
                    elif code.startswith('sz.0') or code.startswith('sz.3'):
                        symbols.append(code[3:] + '.SZ')
                return symbols
            return []
        except Exception as e:
            logger.error(f"Baostock stock list fetch failed: {e}")
            return []

    def _convert_symbol(self, symbol: str) -> str:
        """转换股票代码格式"""
        if '.' in symbol:
            code, market = symbol.split('.')
            if market == 'SH':
                return f"sh.{code}"
            elif market == 'SZ':
                return f"sz.{code}"
        return symbol

    def _standardize_columns(self, df: pd.DataFrame, source: str) -> pd.DataFrame:
        """标准化列名和数据类型"""
        # 转换数据类型
        numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        df['date'] = pd.to_datetime(df['date'])
        return df.sort_values('date').reset_index(drop=True)

    def is_available(self) -> bool:
        return self.available and BAOSTOCK_AVAILABLE


class OptimizedAKShareAdapter(DataSourceAdapter):
    """优化的AKShare适配器，避开东方财富网问题"""

    def __init__(self, config: Dict):
        super().__init__(config)
        self.available = AKSHARE_AVAILABLE
        self.avoid_eastmoney = config.get('avoid_eastmoney', False)

    def get_stock_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取股票数据"""
        if not self.available:
            raise ValueError("AKShare not available")

        try:
            # 尝试使用非东方财富网的API
            if self.avoid_eastmoney:
                return self._get_data_alternative(symbol, start_date, end_date)
            else:
                return self._get_data_default(symbol, start_date, end_date)
        except Exception as e:
            logger.error(f"AKShare data fetch failed for {symbol}: {e}")
            raise

    def _get_data_default(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """默认方式获取数据（可能使用东方财富网）"""
        try:
            # 尝试不同的API
            methods = [
                lambda: ak.stock_zh_a_hist(symbol=symbol, period="daily",
                                        start_date=start_date, end_date=end_date, adjust=""),
                lambda: ak.stock_zh_a_daily(symbol=symbol, start_date=start_date, end_date=end_date, adjust=""),
            ]

            for method in methods:
                try:
                    df = method()
                    if df is not None and not df.empty:
                        return self._standardize_akshare_data(df, symbol)
                except Exception as e:
                    logger.debug(f"AKShare method failed: {e}")
                    continue

            return pd.DataFrame()
        except Exception as e:
            logger.error(f"All AKShare methods failed: {e}")
            raise

    def _get_data_alternative(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """使用备用方法获取数据"""
        # 这里可以添加避开东方财富网的备用方法
        logger.warning("Eastmoney avoidance enabled, limited data available")
        return pd.DataFrame()

    def get_stock_list(self) -> List[str]:
        """获取股票列表"""
        if not self.available:
            return []

        try:
            # 使用备用的股票列表
            fallback_stocks = [
                "000001.SZ", "000002.SZ", "000858.SZ", "002415.SZ", "300059.SZ",
                "600000.SH", "600036.SH", "600519.SH", "600276.SH", "000001.SH"
            ]
            return fallback_stocks
        except Exception as e:
            logger.error(f"AKShare stock list fetch failed: {e}")
            return []

    def _standardize_akshare_data(self, df: pd.DataFrame, symbol: str) -> pd.DataFrame:
        """标准化AKShare数据格式"""
        # 根据AKShare返回的列名进行标准化
        column_mapping = {
            '日期': 'date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume',
            '成交额': 'amount'
        }

        # 应用列名映射
        df = df.rename(columns=column_mapping)

        # 确保有必要的列
        required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        missing_columns = set(required_columns) - set(df.columns)
        if missing_columns:
            logger.warning(f"Missing columns: {missing_columns}")
            return pd.DataFrame()

        # 添加symbol列
        df['symbol'] = symbol

        # 转换数据类型
        df['date'] = pd.to_datetime(df['date'])
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        if 'amount' in df.columns:
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')

        return df.sort_values('date').reset_index(drop=True)


class MultiSourceCollector:
    """多数据源聚合收集器"""

    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.adapters = self._initialize_adapters()
        self.cache = {} if FALLBACK_STRATEGY.get('cache_enabled', True) else None

    def _initialize_adapters(self) -> Dict[str, DataSourceAdapter]:
        """初始化数据源适配器"""
        adapters = {}

        # 初始化Tushare适配器
        if TUSHARE_CONFIG.get('enabled') and TUSHARE_AVAILABLE:
            adapters['tushare'] = TushareAdapter(TUSHARE_CONFIG)

        # 初始化Baostock适配器
        if BAOSTOCK_CONFIG.get('enabled') and BAOSTOCK_AVAILABLE:
            adapters['baostock'] = BaostockAdapter(BAOSTOCK_CONFIG)

        # 初始化优化的AKShare适配器
        if AKSHARE_CONFIG.get('enabled') and AKSHARE_AVAILABLE:
            adapters['akshare'] = OptimizedAKShareAdapter(AKSHARE_CONFIG)

        logger.info(f"Initialized adapters: {list(adapters.keys())}")
        return adapters

    def get_stock_data(self, symbol: str, start_date: str, end_date: str,
                      data_type: str = 'stock_daily') -> pd.DataFrame:
        """获取股票数据，支持自动回退"""

        # 检查缓存
        cache_key = f"{symbol}_{start_date}_{end_date}"
        if self.cache and cache_key in self.cache:
            logger.debug(f"Using cached data for {symbol}")
            return self.cache[cache_key]

        # 获取数据源优先级
        sources = DATA_SOURCE_PRIORITY.get(data_type, ['tushare', 'akshare', 'baostock'])

        # 按优先级尝试数据源
        last_error = None
        for source_name in sources:
            if source_name not in self.adapters:
                logger.debug(f"Source {source_name} not available")
                continue

            adapter = self.adapters[source_name]
            if not adapter.is_available():
                logger.debug(f"Source {source_name} adapter not available")
                continue

            try:
                logger.info(f"Trying {source_name} for {symbol}")
                df = adapter.get_stock_data(symbol, start_date, end_date)

                if df is not None and not df.empty:
                    logger.success(f"Successfully got data from {source_name} for {symbol}")
                    # 缓存结果
                    if self.cache is not None:
                        self.cache[cache_key] = df

                    return df
                else:
                    logger.warning(f"Empty data from {source_name} for {symbol}")

            except Exception as e:
                last_error = e
                logger.warning(f"Source {source_name} failed for {symbol}: {e}")
                continue

        # 所有数据源都失败
        error_msg = f"All data sources failed for {symbol}"
        if last_error:
            error_msg += f". Last error: {last_error}"
        logger.error(error_msg)
        return pd.DataFrame()

    def get_stock_list(self, data_type: str = 'stock_daily') -> List[str]:
        """获取股票列表"""
        sources = DATA_SOURCE_PRIORITY.get(data_type, ['tushare', 'akshare', 'baostock'])

        for source_name in sources:
            if source_name not in self.adapters:
                continue

            adapter = self.adapters[source_name]
            if not adapter.is_available():
                continue

            try:
                symbols = adapter.get_stock_list()
                if symbols:
                    logger.info(f"Got {len(symbols)} symbols from {source_name}")
                    return symbols
            except Exception as e:
                logger.warning(f"Failed to get stock list from {source_name}: {e}")
                continue

        # 返回默认股票列表
        return ["000001.SZ", "600000.SH", "000001.SZ"]

    def get_available_sources(self) -> Dict[str, bool]:
        """获取数据源可用性状态"""
        status = {}
        for name, adapter in self.adapters.items():
            status[name] = adapter.is_available()
        return status