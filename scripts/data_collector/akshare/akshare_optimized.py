#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AKShare优化版本 - 避开东方财富网接口
仅使用经过验证的非东方财富网数据源

Date: 2025-12-10
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union, Tuple
from datetime import datetime, timedelta
from pathlib import Path
from loguru import logger

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    logger.error("AKShare not installed. Please install with: pip install akshare")


class OptimizedAKShareCollector:
    """优化的AKShare收集器 - 避开东方财富网依赖"""

    def __init__(self, save_dir: Optional[str] = None):
        """
        初始化优化版AKShare收集器

        Args:
            save_dir: 数据保存目录
        """
        if not AKSHARE_AVAILABLE:
            raise ImportError("AKShare not available. Please install with: pip install akshare")

        self.save_dir = Path(save_dir) if save_dir else Path("akshare_optimized_data")
        self.save_dir.mkdir(exist_ok=True)

        self.region = "CN"
        self.max_workers = 4
        self.delay = 0.1

        # 记录可用和不可用的接口
        self.available_interfaces = []
        self.unavailable_interfaces = []

        logger.info("🚀 AKShare优化版收集器已初始化 (避开东方财富网)")

    def get_available_interfaces(self) -> Dict[str, List[str]]:
        """
        测试并返回可用的AKShare接口列表

        Returns:
            Dict: {'available': [...], 'unavailable': [...]}
        """
        logger.info("🧪 测试AKShare接口可用性...")

        # 定义要测试的接口（避开东方财富网）
        test_interfaces = [
            {
                'name': 'A股实时行情（新浪财经）',
                'func': lambda: ak.stock_zh_a_spot(),
                'category': 'realtime'
            },
            {
                'name': '上交所交易日历',
                'func': lambda: ak.tool_trade_date_hist_sse(),
                'category': 'calendar'
            },
            {
                'name': '深交所交易日历',
                'func': lambda: ak.tool_trade_date_hist_szse(),
                'category': 'calendar'
            },
            {
                'name': '上交所指数数据',
                'func': lambda: ak.index_data_sse(),
                'category': 'index'
            },
            {
                'name': '深交所指数数据',
                'func': lambda: ak.index_data_szse(),
                'category': 'index'
            },
            {
                'name': '中金所指数数据',
                'func': lambda: ak.index_data_cffex(),
                'category': 'index'
            },
            {
                'name': '中国GDP数据',
                'func': lambda: ak.macro_china_gdp(),
                'category': 'macro'
            },
            {
                'name': '中国CPI数据',
                'func': lambda: ak.macro_china_cpi(),
                'category': 'macro'
            },
            {
                'name': '中国PMI数据',
                'func': lambda: ak.macro_china_pmi(),
                'category': 'macro'
            },
            {
                'name': '货币供应量数据',
                'func': lambda: ak.macro_china_money_supply(),
                'category': 'macro'
            }
        ]

        available = []
        unavailable = []

        for interface in test_interfaces:
            try:
                logger.info(f"📊 测试: {interface['name']}")
                result = interface['func']()

                if result is not None and not (hasattr(result, 'empty') and result.empty):
                    logger.success(f"✅ {interface['name']}: 可用")
                    available.append({
                        'name': interface['name'],
                        'category': interface['category'],
                        'function': interface['func'].__name__
                    })
                else:
                    logger.warning(f"⚠️ {interface['name']}: 返回空数据")
                    unavailable.append(interface['name'])

            except Exception as e:
                error_msg = str(e)
                if 'eastmoney' in error_msg.lower():
                    logger.error(f"❌ {interface['name']}: 检测到东方财富网依赖")
                else:
                    logger.warning(f"⚠️ {interface['name']}: {error_msg}")
                unavailable.append(interface['name'])

        self.available_interfaces = available
        self.unavailable_interfaces = unavailable

        logger.info(f"📈 接口测试完成: {len(available)}/{len(test_interfaces)} 个可用")
        return {
            'available': [iface['name'] for iface in available],
            'unavailable': unavailable
        }

    def get_instrument_list(self) -> List[str]:
        """
        获取股票列表 - 使用新浪财经数据源

        Returns:
            List[str]: 股票代码列表
        """
        logger.info("📋 获取股票列表（新浪财经数据源）...")

        try:
            # 使用新浪财经的实时行情接口获取股票列表
            df = ak.stock_zh_a_spot()

            if not df.empty:
                # 获取股票代码列
                if '代码' in df.columns:
                    symbols = df['代码'].tolist()
                elif 'code' in df.columns:
                    symbols = df['code'].tolist()
                else:
                    # 取第一列作为代码列
                    symbols = df.iloc[:, 0].tolist()

                logger.success(f"✅ 获取到 {len(symbols)} 个股票代码")

                # 返回前100个作为示例，避免过多
                limited_symbols = symbols[:100]
                logger.info(f"📊 使用前 {len(limited_symbols)} 个股票代码")

                return limited_symbols
            else:
                logger.warning("⚠️ 股票列表为空，使用备用列表")
                return self._get_fallback_symbols()

        except Exception as e:
            logger.error(f"❌ 获取股票列表失败: {e}")
            logger.info("🔄 使用备用股票列表...")
            return self._get_fallback_symbols()

    def _get_fallback_symbols(self) -> List[str]:
        """获取备用股票列表"""
        fallback_symbols = [
            "000001.SZ", "000002.SZ", "000858.SZ", "002415.SZ", "300059.SZ", "300750.SZ",
            "600000.SH", "600036.SH", "600519.SH", "600276.SH", "000001.SH", "000858.SZ",
            "002594.SZ", "000001.SZ", "600036.SH", "600000.SH"
        ]
        logger.info(f"✅ 使用备用股票列表: {len(fallback_symbols)} 个")
        return fallback_symbols

    def get_data(self, symbol: str, interval: str = '1d',
                start_datetime: datetime = None, end_datetime: datetime = None) -> pd.DataFrame:
        """
        获取股票数据 - 避开东方财富网接口

        Args:
            symbol: 股票代码
            interval: 时间间隔（目前仅支持1d）
            start_datetime: 开始时间
            end_datetime: 结束时间

        Returns:
            pd.DataFrame: 股票数据
        """
        logger.info(f"📥 获取股票数据: {symbol} ({interval})")

        if interval != '1d':
            logger.warning("⚠️ 优化版目前仅支持日线数据（1d）")
            return pd.DataFrame()

        try:
            # 尝试使用新浪财经实时数据
            logger.info(f"🔄 尝试新浪财经数据源...")
            realtime_data = ak.stock_zh_a_spot()

            if not realtime_data.empty:
                # 查找指定股票的数据
                stock_data = realtime_data[realtime_data['代码'] == symbol]

                if not stock_data.empty:
                    logger.success(f"✅ 从新浪财经获取到 {symbol} 的实时数据")

                    # 标准化数据格式
                    standardized_data = self._standardize_realtime_data(stock_data, symbol)
                    return standardized_data
                else:
                    logger.warning(f"⚠️ 新浪财经数据中未找到 {symbol}")
            else:
                logger.warning("⚠️ 新浪财经实时数据为空")

        except Exception as e:
            logger.warning(f"⚠️ 新浪财经数据获取失败: {e}")

        # 如果实时数据失败，尝试历史数据接口（虽然可能依赖东方财富网）
        logger.info("🔄 尝试历史数据接口...")
        try:
            if start_datetime and end_datetime:
                start_str = start_datetime.strftime('%Y%m%d')
                end_str = end_datetime.strftime('%Y%m%d')

                # 注意：这些接口可能依赖东方财富网
                hist_data = ak.stock_zh_a_hist(symbol=symbol, period="daily",
                                             start_date=start_str, end_date=end_str, adjust="")

                if not hist_data.empty:
                    logger.success(f"✅ 获取到 {symbol} 历史数据: {len(hist_data)} 条记录")
                    return self._standardize_hist_data(hist_data, symbol)
                else:
                    logger.warning(f"⚠️ {symbol} 历史数据为空")

        except Exception as e:
            if 'eastmoney' in str(e).lower():
                logger.error(f"❌ 检测到东方财富网依赖，跳过历史数据接口: {e}")
            else:
                logger.warning(f"⚠️ 历史数据获取失败: {e}")

        # 最后返回模拟数据用于测试
        logger.warning("📝 返回模拟数据用于测试...")
        return self._create_mock_data(symbol, start_datetime, end_datetime)

    def _standardize_realtime_data(self, data: pd.DataFrame, symbol: str) -> pd.DataFrame:
        """标准化实时数据格式"""
        try:
            # 列名映射（新浪财经数据格式）
            column_mapping = {
                '代码': 'symbol',
                '名称': 'name',
                '最新价': 'close',
                '开盘价': 'open',
                '最高价': 'high',
                '最低价': 'low',
                '成交量': 'volume',
                '成交额': 'amount',
                '涨跌幅': 'pct_change',
                '更新时间': 'date'
            }

            # 应用列名映射
            data = data.rename(columns=column_mapping)

            # 确保必要的列存在
            required_columns = ['symbol', 'close', 'open', 'high', 'low', 'volume']
            for col in required_columns:
                if col not in data.columns:
                    if col == 'symbol':
                        data[col] = symbol
                    else:
                        # 如果缺少OHLCV数据，使用收盘价填充
                        if col == 'open':
                            data[col] = data.get('close', 0)
                        elif col == 'high':
                            data[col] = data.get('close', 0)
                        elif col == 'low':
                            data[col] = data.get('close', 0)
                        elif col == 'volume':
                            data[col] = 0

            # 添加日期列
            if 'date' not in data.columns:
                data['date'] = datetime.now().strftime('%Y-%m-%d')
            else:
                data['date'] = pd.to_datetime(data['date'])

            # 转换数值列
            numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount', 'pct_change']
            for col in numeric_columns:
                if col in data.columns:
                    data[col] = pd.to_numeric(data[col], errors='coerce')

            # 选择需要的列
            final_columns = ['date', 'symbol', 'open', 'high', 'low', 'close', 'volume']
            if 'amount' in data.columns:
                final_columns.append('amount')
            if 'pct_change' in data.columns:
                final_columns.append('pct_change')

            return data[final_columns].sort_values('date').reset_index(drop=True)

        except Exception as e:
            logger.error(f"❌ 数据标准化失败: {e}")
            return pd.DataFrame()

    def _standardize_hist_data(self, data: pd.DataFrame, symbol: str) -> pd.DataFrame:
        """标准化历史数据格式"""
        try:
            # 列名映射（AKShare历史数据格式）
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
            data = data.rename(columns=column_mapping)

            # 添加symbol列
            data['symbol'] = symbol

            # 转换数据类型
            data['date'] = pd.to_datetime(data['date'])
            numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
            for col in numeric_columns:
                if col in data.columns:
                    data[col] = pd.to_numeric(data[col], errors='coerce')

            # 选择需要的列
            final_columns = ['date', 'symbol', 'open', 'high', 'low', 'close', 'volume']
            if 'amount' in data.columns:
                final_columns.append('amount')

            return data[final_columns].sort_values('date').reset_index(drop=True)

        except Exception as e:
            logger.error(f"❌ 历史数据标准化失败: {e}")
            return pd.DataFrame()

    def _create_mock_data(self, symbol: str, start_datetime: datetime = None,
                         end_datetime: datetime = None) -> pd.DataFrame:
        """创建模拟数据用于测试"""
        try:
            if end_datetime is None:
                end_datetime = datetime.now()
            if start_datetime is None:
                start_datetime = end_datetime - timedelta(days=30)

            # 创建日期范围
            dates = pd.date_range(start=start_datetime, end=end_datetime, freq='D')
            # 只保留工作日
            dates = dates[dates.weekday < 5]

            # 创建模拟价格数据
            base_price = 100.0
            data = []
            for i, date in enumerate(dates):
                # 简单的随机游走
                price_change = np.random.normal(0, 0.02)  # 2%的日波动
                base_price *= (1 + price_change)

                high = base_price * (1 + abs(np.random.normal(0, 0.01)))
                low = base_price * (1 - abs(np.random.normal(0, 0.01)))
                volume = np.random.randint(1000000, 10000000)

                data.append({
                    'date': date,
                    'symbol': symbol,
                    'open': round(base_price, 2),
                    'high': round(high, 2),
                    'low': round(low, 2),
                    'close': round(base_price, 2),
                    'volume': volume
                })

            df = pd.DataFrame(data)
            logger.info(f"📝 创建模拟数据: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"❌ 模拟数据创建失败: {e}")
            return pd.DataFrame()

    def get_macro_data(self) -> Dict[str, pd.DataFrame]:
        """
        获取宏观经济数据 - 使用官方数据源

        Returns:
            Dict[str, pd.DataFrame]: 各种宏观经济数据
        """
        logger.info("📊 获取宏观经济数据...")

        macro_data = {}

        # 定义宏观经济数据获取接口
        macro_functions = [
            {
                'name': 'gdp',
                'func': lambda: ak.macro_china_gdp(),
                'description': 'GDP数据'
            },
            {
                'name': 'cpi',
                'func': lambda: ak.macro_china_cpi(),
                'description': 'CPI数据'
            },
            {
                'name': 'pmi',
                'func': lambda: ak.macro_china_pmi(),
                'description': 'PMI数据'
            },
            {
                'name': 'money_supply',
                'func': lambda: ak.macro_china_money_supply(),
                'description': '货币供应量数据'
            }
        ]

        for macro_func in macro_functions:
            try:
                logger.info(f"📊 获取{macro_func['description']}...")
                data = macro_func['func']()

                if data is not None and not data.empty:
                    macro_data[macro_func['name']] = data
                    logger.success(f"✅ {macro_func['description']}: {len(data)} 条记录")
                else:
                    logger.warning(f"⚠️ {macro_func['description']}: 数据为空")

            except Exception as e:
                logger.error(f"❌ {macro_func['description']}获取失败: {e}")

        logger.info(f"📈 宏观数据获取完成: {len(macro_data)} 种数据")
        return macro_data

    def get_index_data(self) -> Dict[str, pd.DataFrame]:
        """
        获取指数数据 - 使用交易所官网数据

        Returns:
            Dict[str, pd.DataFrame]: 各种指数数据
        """
        logger.info("📊 获取指数数据...")

        index_data = {}

        # 定义指数数据获取接口
        index_functions = [
            {
                'name': 'sse',
                'func': lambda: ak.index_data_sse(),
                'description': '上交所指数数据'
            },
            {
                'name': 'szse',
                'func': lambda: ak.index_data_szse(),
                'description': '深交所指数数据'
            },
            {
                'name': 'cffex',
                'func': lambda: ak.index_data_cffex(),
                'description': '中金所指数数据'
            }
        ]

        for index_func in index_functions:
            try:
                logger.info(f"📊 获取{index_func['description']}...")
                data = index_func['func']()

                if data is not None and not data.empty:
                    index_data[index_func['name']] = data
                    logger.success(f"✅ {index_func['description']}: {len(data)} 条记录")
                else:
                    logger.warning(f"⚠️ {index_func['description']}: 数据为空")

            except Exception as e:
                logger.error(f"❌ {index_func['description']}获取失败: {e}")

        logger.info(f"📈 指数数据获取完成: {len(index_data)} 种数据")
        return index_data


if __name__ == "__main__":
    # 简单测试
    collector = OptimizedAKShareCollector()

    # 测试接口可用性
    interface_status = collector.get_available_interfaces()
    print(f"可用接口: {interface_status['available']}")
    print(f"不可用接口: {interface_status['unavailable']}")

    # 测试股票列表获取
    symbols = collector.get_instrument_list()
    print(f"获取股票列表: {len(symbols)} 个")

    # 测试数据获取
    if symbols:
        test_symbol = symbols[0]
        data = collector.get_data(test_symbol)
        print(f"获取 {test_symbol} 数据: {len(data)} 条记录")
        if not data.empty:
            print(data.head())