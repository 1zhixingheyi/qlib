# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.


"""
QMT (迅投MiniQMT) 数据收集器

基于Qlib数据收集架构，实现多频率A股数据下载：
1. tick级逐笔成交数据
2. 1分钟K线数据
3. 5分钟K线数据
4. 15分钟K线数据

支持实时数据订阅和历史数据批量下载
"""

import sys
import copy
import time
import fire
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Union, Any
from datetime import datetime, timedelta
from tqdm import tqdm
from loguru import logger
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import xtquant.xtdata as xtdata
    import xtquant.xtconstant as xtconstant
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False
    logger.warning("QMT xtquant module not found. Please install QMT to use this collector.")
    logger.info("安装方式: pip install xtquant")

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from data_collector.base import BaseCollector, BaseNormalize, BaseRun
from data_collector.utils import generate_minutes_calendar_from_daily
from data_collector.config_manager import get_config_manager
from qlib.utils import code_to_fname
import importlib
import time


class QMTCollector(BaseCollector):
    """QMT数据收集器基类"""

    # QMT频率映射 (基于官方文档)
    FREQUENCY_MAP = {
        'tick': 'tick',
        '1m': '1m',
        '5m': '5m',
        '15m': '15m',
        '30m': '30m',
        '1h': '1h',
        '1d': '1d'
    }

    # QMT复权类型映射 (基于官方文档)
    DIVIDEND_MAP = {
        'front': 'front',      # 前复权
        'back': 'back',        # 后复权
        'none': 'none'         # 不复权
    }

    def __init__(
        self,
        save_dir: [str, Path] = "default",
        start=None,
        end=None,
        interval="1m",
        max_workers=4,
        max_collector_count=2,
        delay=None,
        check_data_length: int = None,
        limit_nums: int = None,
        qmt_path=None,
        session_id=None,
        subscribe_realtime: bool = False,
        reconnect_attempts: int = 3,
        connection_timeout: int = 30,
        **kwargs
    ):
        """
        Parameters
        ----------
        save_dir : str or Path, default "default"
            数据保存目录，如果为"default"则从环境变量读取
        start : str, optional
            开始日期，格式：YYYY-MM-DD
        end : str, optional
            结束日期，格式：YYYY-MM-DD
        interval : str, default "1m"
            数据频率，支持：tick, 1m, 5m, 15m, 30m, 1h, 1d
        max_workers : int, default 4
            并发工作线程数 (官方建议不超过16)
        max_collector_count : int, default 2
            最大重试次数
        delay : float, optional
            请求间隔时间(秒)，如果为None则从环境变量读取(官方建议0.1-0.5秒)
        check_data_length : int, optional
            检查数据长度阈值
        limit_nums : int, optional
            限制下载数量(调试用)
        qmt_path : str, optional
            QMT安装路径，如果为None则从环境变量读取
        session_id : int, optional
            QMT会话ID，如果为None则从环境变量读取
        subscribe_realtime : bool, default False
            是否订阅实时数据
        reconnect_attempts : int, default 3
            重连尝试次数
        connection_timeout : int, default 30
            连接超时时间(秒)
        **kwargs : dict
            其他配置参数
        """

        # 环境检查
        if not QMT_AVAILABLE:
            raise ImportError(
                "QMT xtquant module is required. Please install QMT first.\n"
                "安装方式: pip install xtquant\n"
                "或者访问: https://www.xtquant.com/"
            )

        # 加载环境变量配置
        try:
            config_manager = get_config_manager()
            qmt_config = config_manager.get_qmt_config()
            global_config = config_manager.get_global_settings()

            # 如果使用默认目录，从环境变量读取
            if save_dir == "default":
                save_dir = qmt_config.get('data_dir') or config_manager.get_path('QLIB_DATA_DIR')
                logger.info(f"使用环境变量配置的数据目录: {save_dir}")

            # 如果参数未提供，则从环境变量读取
            if qmt_path is None:
                qmt_path = str(qmt_config.get('executable_path', ''))
                logger.info(f"从环境变量读取QMT路径: {qmt_path}")

            if session_id is None:
                session_id = qmt_config.get('session_id', 6689)
                logger.info(f"从环境变量读取会话ID: {session_id}")

            if delay is None:
                delay = global_config.get('request_delay', 0.2)
                logger.info(f"从环境变量读取请求延迟: {delay}秒")

            # 保存QMT配置
            self.qmt_install_path = qmt_config.get('install_path')
            self.qmt_connection_mode = qmt_config.get('connection_mode', 'standard')
            self.qmt_port = qmt_config.get('port', 58610)
            self.qmt_token = qmt_config.get('token')

        except Exception as e:
            logger.warning(f"加载环境变量配置失败: {e}")
            # 使用默认值
            if save_dir == "default":
                save_dir = Path.cwd()
            if delay is None:
                delay = 0.2
            if session_id is None:
                session_id = 6689

        # 参数验证
        if interval not in self.FREQUENCY_MAP:
            supported = list(self.FREQUENCY_MAP.keys())
            raise ValueError(f"Unsupported interval: {interval}. Supported: {supported}")

        # 官方推荐的参数限制
        if max_workers > 16:
            logger.warning(f"max_workers({max_workers}) > 16, 官方建议不超过16")
            max_workers = 16

        if delay is not None and delay < 0.1:
            logger.warning(f"delay({delay}) < 0.1, 官方建议最小0.1秒避免被限制")
            delay = 0.1

        # 保存参数
        self.qmt_path = qmt_path
        self.session_id = session_id
        self.subscribe_realtime = subscribe_realtime
        self.interval = interval
        self.qmt_interval = self.FREQUENCY_MAP[interval]
        self.reconnect_attempts = reconnect_attempts
        self.connection_timeout = connection_timeout
        self._connection_lost = False

        # 初始化QMT连接
        try:
            self._init_qmt_connection()
        except Exception as e:
            logger.error(f"QMT连接初始化失败: {e}")
            raise

        # 保存limit_nums属性（用于get_instrument_list方法）
        self.limit_nums = limit_nums

        # 初始化父类
        super(QMTCollector, self).__init__(
            save_dir=save_dir,
            start=start,
            end=end,
            interval=interval,
            max_workers=max_workers,
            max_collector_count=max_collector_count,
            delay=float(delay if delay is not None else 0.2),
            check_data_length=check_data_length,
            limit_nums=limit_nums,
        )

        logger.info(f"✅ QMT Collector initialized for {interval} data")
        logger.info(f"   - Session ID: {self.session_id}")
        logger.info(f"   - Max Workers: {max_workers}")
        logger.info(f"   - Delay: {delay}s")
        if self.limit_nums:
            logger.info(f"   - Limit Nums: {self.limit_nums}")

    def _init_qmt_connection(self):
        """初始化QMT连接 (基于官方推荐用法)"""
        try:
            # 方式1: 默认连接 (官方推荐)
            logger.info("正在连接QMT服务器...")
            result = xtdata.connect()

            # 方式2: 指定路径连接 (如果需要)
            # if self.qmt_path:
            #     result = xtdata.connect(path=self.qmt_path, session_id=self.session_id)

            # 检查连接结果 (修改后的逻辑)
            # 根据实际测试，连接成功时可能返回对象而非0
            if result == 0 or hasattr(result, '__dict__'):
                self._connected = True
                logger.info(f"✅ QMT连接成功 (session_id: {self.session_id})")

                # 测试连接 - 获取系统时间
                try:
                    server_time = xtdata.get_trading_date('SH')
                    logger.info(f"📅 QMT服务器时间: {server_time}")
                except Exception as e:
                    logger.warning(f"获取服务器时间失败: {e}")

            else:
                self._connected = False
                logger.error(f"❌ QMT连接失败，错误码: {result}")
                logger.info("请确保:")
                logger.info("1. QMT客户端已启动并登录")
                logger.info("2. 网络连接正常")
                logger.info("3. 账户有相应数据权限")

        except Exception as e:
            self._connected = False
            logger.error(f"❌ QMT连接异常: {e}")
            raise

    def get_stock_list(self) -> List[str]:
        """获取A股股票列表 (基于测试发现的可用方法)"""
        try:
            # 基于测试结果，使用有效的方法获取股票列表
            logger.info("正在获取A股股票列表...")

            all_stocks = []

            # 方法1: 获取沪深A股 (测试证明有效，返回5173只股票)
            try:
                hushen_stocks = xtdata.get_stock_list_in_sector('沪深A股')
                if hushen_stocks:
                    all_stocks.extend(hushen_stocks)
                    logger.info(f"✅ 沪深A股: {len(hushen_stocks)} 只")
            except Exception as e:
                logger.warning(f"获取沪深A股失败: {e}")

            # 方法2: 获取创业板 (测试证明有效，返回1391只股票)
            try:
                cy_stocks = xtdata.get_stock_list_in_sector('创业板')
                if cy_stocks:
                    all_stocks.extend(cy_stocks)
                    logger.info(f"✅ 创业板: {len(cy_stocks)} 只")
            except Exception as e:
                logger.warning(f"获取创业板失败: {e}")

            # 方法3: 获取科创板 (测试证明有效，返回594只股票)
            try:
                kc_stocks = xtdata.get_stock_list_in_sector('科创板')
                if kc_stocks:
                    all_stocks.extend(kc_stocks)
                    logger.info(f"✅ 科创板: {len(kc_stocks)} 只")
            except Exception as e:
                logger.warning(f"获取科创板失败: {e}")

            # 过滤和标准化
            filtered_stocks = []
            seen_stocks = set()  # 用于去重

            for stock in all_stocks:
                if not isinstance(stock, str) or not stock:
                    continue

                # 确保股票代码格式正确 (已有交易所后缀)
                if '.' not in stock:
                    continue  # 跳过格式不正确的股票

                # 去重
                if stock in seen_stocks:
                    continue
                seen_stocks.add(stock)

                # 排除ST股票和特殊股票
                code = stock.split('.')[0]  # 获取股票代码部分
                if (not code.startswith(('ST', '*ST', 'PT')) and
                    len(code) == 6 and code.isdigit()):
                    filtered_stocks.append(stock)

            # 排序
            filtered_stocks = sorted(filtered_stocks)

            # 统计各板块数量
            sz_main = len([s for s in filtered_stocks if s.endswith('.SZ') and s.split('.')[0].startswith(('000', '001', '002'))])
            sh_main = len([s for s in filtered_stocks if s.endswith('.SH') and s.split('.')[0].startswith(('600', '601', '603', '605'))])
            cy_count = len([s for s in filtered_stocks if s.endswith('.SZ') and s.split('.')[0].startswith('3')])
            kc_count = len([s for s in filtered_stocks if s.endswith('.SH') and s.split('.')[0].startswith('688')])

            logger.info(f"✅ 获取到 {len(filtered_stocks)} 只A股股票")
            logger.info(f"   - 深证主板: {sz_main} 只")
            logger.info(f"   - 上证主板: {sh_main} 只")
            logger.info(f"   - 创业板: {cy_count} 只")
            logger.info(f"   - 科创板: {kc_count} 只")

            return filtered_stocks

        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            # 返回一些常见股票作为fallback
            fallback_stocks = [
                '000001.SZ', '000002.SZ', '000858.SZ',  # 平安、万科
                '600000.SH', '600036.SH', '600519.SH',  # 浦发、招行、茅台
                '300001.SZ', '300750.SZ', '688001.SH'  # 特锐德、宁德时代、科创板
            ]
            logger.warning(f"使用fallback股票列表: {len(fallback_stocks)} 只")
            return fallback_stocks

    def get_instrument_list(self) -> List[str]:
        """获取股票代码列表"""
        symbols = self.get_stock_list()

        # 如果设置了数量限制
        if self.limit_nums and self.limit_nums > 0:
            symbols = symbols[:self.limit_nums]
            logger.info(f"限制下载数量为: {len(symbols)}")

        return symbols

    def normalize_symbol(self, symbol: str) -> str:
        """标准化股票代码格式"""
        # QMT格式：000001.SZ -> 000001
        if '.' in symbol:
            return symbol.split('.')[0]
        return symbol

    def get_data(
        self,
        symbol: str,
        interval: str,
        start_datetime: pd.Timestamp,
        end_datetime: pd.Timestamp
    ) -> pd.DataFrame:
        """获取单只股票数据"""

        try:
            if interval == 'tick':
                return self._get_tick_data(symbol, start_datetime, end_datetime)
            else:
                return self._get_kline_data(symbol, interval, start_datetime, end_datetime)

        except Exception as e:
            logger.error(f"获取 {symbol} 数据失败: {e}")
            return pd.DataFrame()

    def _get_tick_data(
        self,
        symbol: str,
        start_datetime: pd.Timestamp,
        end_datetime: pd.Timestamp
    ) -> pd.DataFrame:
        """获取tick级数据 (基于官方推荐用法)"""
        try:
            # Tick数据获取方式1: 使用get_market_data (官方推荐)
            start_str = start_datetime.strftime('%Y%m%d')
            end_str = end_datetime.strftime('%Y%m%d')

            logger.debug(f"获取 {symbol} tick 数据: {start_str} - {end_str}")

            # 方式1: 获取tick数据 (推荐用于历史数据)
            tick_data = xtdata.get_market_data(
                stock_list=[symbol],
                period='tick',
                start_time=start_str,
                end_time=end_str,
                count=-1,
                dividend_type='front'
            )

            # 检查数据返回
            if not tick_data or symbol not in tick_data:
                logger.warning(f"未获取到 {symbol} 的tick数据")

                # 方式2: 尝试使用get_full_tick (基于测试验证的正确方法)
                try:
                    logger.debug(f"尝试使用get_full_tick获取 {symbol} tick数据")
                    # 修正：使用正确的参数格式 code_list=[symbol]
                    tick_data = xtdata.get_full_tick(code_list=[symbol])
                except Exception as e2:
                    logger.debug(f"get_full_tick也失败: {e2}")
                    return pd.DataFrame()

            # get_full_tick返回的是字典数据，需要转换为DataFrame
            tick_dict = tick_data[symbol]

            # 检查数据是否为空
            if not tick_dict:
                logger.warning(f"{symbol} 返回空tick数据")
                return pd.DataFrame()

            # 将tick字典数据转换为单行DataFrame
            df = pd.DataFrame([tick_dict])

            # 处理列表字段（askPrice, bidPrice等）
            list_columns = ['askPrice', 'bidPrice', 'askVol', 'bidVol']
            for col in list_columns:
                if col in df.columns:
                    # 将列表字段转换为字符串，便于存储
                    df[col] = df[col].astype(str)

            # 标准化tick数据列名 (基于QMT实际返回的18个字段)
            column_mapping = {
                'time': 'datetime',
                'timetag': 'time_tag',
                'lastPrice': 'price',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'lastClose': 'pre_close',
                'amount': 'amount',
                'volume': 'volume',
                'pvolume': 'pvolume',
                'stockStatus': 'stock_status',
                'openInt': 'open_interest',
                'settlementPrice': 'settlement_price',
                'lastSettlementPrice': 'last_settlement_price',
                'askPrice': 'ask_prices',        # 5档卖价列表
                'bidPrice': 'bid_prices',        # 5档买价列表
                'askVol': 'ask_volumes',         # 5档卖量列表
                'bidVol': 'bid_volumes'          # 5档买量列表
            }

            # 选择存在的列并重命名
            available_columns = [col for col in column_mapping.keys() if col in df.columns]
            df = df[available_columns].copy()
            df = df.rename(columns=column_mapping)

            # 添加股票代码
            df['symbol'] = self.normalize_symbol(symbol)

            # 时间处理 (tick数据时间戳格式处理)
            if 'datetime' in df.columns:
                # 处理不同的时间戳格式
                if df['datetime'].dtype == 'object':
                    # 字符串格式
                    try:
                        df['datetime'] = pd.to_datetime(df['datetime'])
                    except:
                        # 如果是Unix时间戳字符串
                        df['datetime'] = pd.to_numeric(df['datetime'], errors='coerce')
                        df['datetime'] = pd.to_datetime(df['datetime'], unit='ms')
                elif df['datetime'].dtype in ['int64', 'float64']:
                    # 数值型时间戳
                    df['datetime'] = pd.to_datetime(df['datetime'], unit='ms')

                df.set_index('datetime', inplace=True)

            logger.debug(f"成功获取 {symbol} tick数据: {len(df)} 行")
            return df.reset_index()

        except Exception as e:
            logger.error(f"获取 {symbol} tick数据异常: {e}")
            return pd.DataFrame()

    def _get_kline_data(
        self,
        symbol: str,
        interval: str,
        start_datetime: pd.Timestamp,
        end_datetime: pd.Timestamp
    ) -> pd.DataFrame:
        """获取K线数据 (基于QMT官方示例)"""
        try:
            logger.debug(f"获取 {symbol} {interval} 数据: {start_datetime.date()} - {end_datetime.date()}")

            # 步骤1: 先下载历史数据到本地 (基于官方示例)
            try:
                logger.debug(f"下载 {symbol} 历史数据到本地...")
                xtdata.download_history_data(symbol, period=self.qmt_interval, incrementally=True)
            except Exception as e:
                logger.debug(f"下载历史数据失败或已存在: {e}")

            # 步骤2: 使用get_market_data_ex获取数据 (基于官方示例)
            try:
                # 官方示例中使用的方法
                kline_data = xtdata.get_market_data_ex(
                    field_list=[],  # 空列表表示获取所有字段
                    stock_list=[symbol],
                    period=self.qmt_interval,
                    start_time=start_datetime.strftime('%Y%m%d'),
                    end_time=end_datetime.strftime('%Y%m%d'),
                    count=-1,
                    dividend_type='front'
                )

                # 检查数据返回
                if not kline_data or symbol not in kline_data:
                    logger.warning(f"未获取到 {symbol} 的K线数据 (方法1)")

                    # 尝试备用方法: get_market_data
                    kline_data = xtdata.get_market_data(
                        stock_list=[symbol],
                        period=self.qmt_interval,
                        start_time=start_datetime.strftime('%Y%m%d'),
                        end_time=end_datetime.strftime('%Y%m%d'),
                        count=-1,
                        dividend_type='front'
                    )

                    if not kline_data or symbol not in kline_data:
                        logger.warning(f"未获取到 {symbol} 的K线数据 (方法2)")
                        return pd.DataFrame()

            except Exception as e:
                logger.warning(f"获取数据失败 (get_market_data_ex): {e}")
                return pd.DataFrame()

            df = kline_data[symbol]

            # 检查数据是否为空
            if df.empty:
                logger.warning(f"{symbol} 返回空数据")
                return pd.DataFrame()

            # 标准化列名 (基于官方数据格式)
            column_mapping = {
                'time': 'datetime',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume',
                'amount': 'amount',
                'preclose': 'pre_close',  # 昨收价
                'change': 'change',       # 涨跌额
                'pctChg': 'pct_change'   # 涨跌幅
            }

            # 选择存在的列并重命名
            available_columns = [col for col in column_mapping.keys() if col in df.columns]
            df = df[available_columns].copy()
            df = df.rename(columns=column_mapping)

            # 添加股票代码
            df['symbol'] = self.normalize_symbol(symbol)

            # 时间处理
            if df.index.name == 'time' or 'time' in df.index.names:
                df.reset_index(inplace=True)
                if 'time' in df.columns:
                    df.rename(columns={'time': 'datetime'}, inplace=True)

            if 'datetime' in df.columns:
                # 如果是时间戳格式
                if df['datetime'].dtype in ['int64', 'float64']:
                    df['datetime'] = pd.to_datetime(df['datetime'], unit='ms')
                else:
                    df['datetime'] = pd.to_datetime(df['datetime'])

            logger.debug(f"成功获取 {symbol} {interval} 数据: {len(df)} 行")
            return df

        except Exception as e:
            logger.error(f"获取 {symbol} K线数据异常: {e}")
            return pd.DataFrame()

    def save_instrument(self, symbol: str, df: pd.DataFrame):
        """保存股票数据 (统一格式版本)"""
        if df is None or df.empty:
            logger.warning(f"{symbol} 数据为空，跳过保存")
            return

        # 格式统一化处理
        df_formatted = self._format_dataframe(df)

        if df_formatted.empty:
            logger.error(f"{symbol} 数据格式化失败，跳过保存")
            return

        # 创建频率特定的子目录
        freq_dir = self.save_dir / self.interval
        freq_dir.mkdir(parents=True, exist_ok=True)

        # 使用项目的code_to_fname进行文件名标准化
        try:
            from .base import Normalize
            symbol_fname = Normalize.code_to_fname(symbol)
        except ImportError:
            # 如果相对导入失败，直接使用qlib的code_to_fname
            from qlib.utils import code_to_fname
            symbol_fname = code_to_fname(symbol)

        # 保存文件
        instrument_path = freq_dir / f"{symbol_fname}.csv"

        try:
            # 增量更新逻辑
            if instrument_path.exists():
                # 读取现有数据
                existing_df = pd.read_csv(instrument_path)

                # 如果现有数据不为空，进行合并
                if not existing_df.empty:
                    df_formatted = self._merge_data(existing_df, df_formatted)

            # 保存数据
            df_formatted.to_csv(instrument_path, index=False)
            logger.debug(f"保存 {symbol_fname} 数据到 {instrument_path}: {len(df_formatted)} 行")

        except Exception as e:
            logger.error(f"保存 {symbol} 数据失败: {e}")

    def _format_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        统一数据格式 (解决不同收集器格式不一致问题)

        这个方法确保QMT收集器的数据格式与项目其他收集器保持一致：
        1. 统一列名和字段顺序
        2. 确保必要字段存在
        3. 标准化数据类型
        4. 处理缺失值
        """
        if df.empty:
            return df

        df_formatted = df.copy()

        # 根据数据类型进行格式化
        if self.interval == 'tick':
            df_formatted = self._format_tick_dataframe(df_formatted)
        else:
            df_formatted = self._format_kline_dataframe(df_formatted)

        return df_formatted

    def _format_tick_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """格式化tick数据为项目标准格式"""
        # 项目标准tick数据字段
        standard_columns = [
            'datetime',    # 时间戳
            'symbol',      # 股票代码
            'price',       # 成交价
            'volume',      # 成交量
            'amount',      # 成交额
            'ask_price_1', # 卖一价
            'ask_volume_1',# 卖一量
            'bid_price_1', # 买一价
            'bid_volume_1' # 买一量
        ]

        # 字段映射 (QMT -> 项目标准)
        field_mapping = {
            'time': 'datetime',
            'code': 'symbol',
            'cprice': 'price',
            'vol': 'volume',
            'amount': 'amount'
        }

        # 应用字段映射
        df_mapped = df.rename(columns=field_mapping)

        # 确保所有标准列都存在
        for col in standard_columns:
            if col not in df_mapped.columns:
                if col == 'datetime' and 'time' in df.columns:
                    df_mapped[col] = df['time']
                elif col == 'symbol' and 'code' in df.columns:
                    df_mapped[col] = df['code']
                else:
                    df_mapped[col] = np.nan  # 不存在的字段设为NaN

        # 选择标准列顺序
        existing_columns = [col for col in standard_columns if col in df_mapped.columns]
        df_formatted = df_mapped[existing_columns]

        # 添加其他非标准列
        other_columns = [col for col in df_mapped.columns if col not in standard_columns]
        if other_columns:
            df_formatted = pd.concat([df_formatted, df_mapped[other_columns]], axis=1)

        # 数据类型标准化
        if 'datetime' in df_formatted.columns:
            df_formatted['datetime'] = pd.to_datetime(df_formatted['datetime'])
        if 'symbol' in df_formatted.columns:
            df_formatted['symbol'] = df_formatted['symbol'].astype(str)

        # 数值型字段
        numeric_fields = ['price', 'volume', 'amount', 'ask_price_1', 'ask_volume_1', 'bid_price_1', 'bid_volume_1']
        for field in numeric_fields:
            if field in df_formatted.columns:
                df_formatted[field] = pd.to_numeric(df_formatted[field], errors='coerce')

        return df_formatted

    def _format_kline_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """格式化K线数据为项目标准格式"""
        # 项目标准K线数据字段
        standard_columns = [
            'datetime',    # 时间戳
            'symbol',      # 股票代码
            'open',        # 开盘价
            'high',        # 最高价
            'low',         # 最低价
            'close',       # 收盘价
            'volume',      # 成交量
            'amount',      # 成交额
            'pre_close',   # 昨收价
            'change',      # 涨跌额
            'pct_change'   # 涨跌幅
        ]

        # 字段映射 (QMT -> 项目标准)
        field_mapping = {
            'time': 'datetime',
            'code': 'symbol',
            'preclose': 'pre_close',
            'pctChg': 'pct_change'
        }

        # 应用字段映射
        df_mapped = df.rename(columns=field_mapping)

        # 确保所有标准列都存在
        for col in standard_columns:
            if col not in df_mapped.columns:
                if col == 'pre_close' and 'close' in df_mapped.columns:
                    # 如果没有昨收价，用前一日收盘价估算
                    df_mapped[col] = df_mapped['close'].shift(1)
                elif col == 'change' and 'close' in df_mapped.columns and 'pre_close' in df_mapped.columns:
                    df_mapped[col] = df_mapped['close'] - df_mapped['pre_close']
                elif col == 'pct_change' and 'close' in df_mapped.columns and 'pre_close' in df_mapped.columns:
                    df_mapped[col] = (df_mapped['close'] - df_mapped['pre_close']) / df_mapped['pre_close'] * 100
                else:
                    df_mapped[col] = np.nan  # 不存在的字段设为NaN

        # 选择标准列顺序
        existing_columns = [col for col in standard_columns if col in df_mapped.columns]
        df_formatted = df_mapped[existing_columns]

        # 添加其他非标准列
        other_columns = [col for col in df_mapped.columns if col not in standard_columns]
        if other_columns:
            df_formatted = pd.concat([df_formatted, df_mapped[other_columns]], axis=1)

        # 数据类型标准化
        if 'datetime' in df_formatted.columns:
            df_formatted['datetime'] = pd.to_datetime(df_formatted['datetime'])
        if 'symbol' in df_formatted.columns:
            df_formatted['symbol'] = df_formatted['symbol'].astype(str)

        # 数值型字段
        numeric_fields = ['open', 'high', 'low', 'close', 'volume', 'amount', 'pre_close', 'change', 'pct_change']
        for field in numeric_fields:
            if field in df_formatted.columns:
                df_formatted[field] = pd.to_numeric(df_formatted[field], errors='coerce')

        return df_formatted

    def _merge_data(self, existing_df: pd.DataFrame, new_df: pd.DataFrame) -> pd.DataFrame:
        """
        合并现有数据和新数据 (增量更新逻辑)

        这个方法实现：
        1. 基于datetime和symbol去重
        2. 保留最新的数据
        3. 按时间排序
        """
        if existing_df.empty:
            return new_df
        if new_df.empty:
            return existing_df

        # 确保datetime列格式一致
        if 'datetime' in existing_df.columns:
            existing_df['datetime'] = pd.to_datetime(existing_df['datetime'])
        if 'datetime' in new_df.columns:
            new_df['datetime'] = pd.to_datetime(new_df['datetime'])

        # 合并数据
        merged_df = pd.concat([existing_df, new_df], ignore_index=True)

        # 基于datetime和symbol去重，保留最新的数据
        if 'datetime' in merged_df.columns and 'symbol' in merged_df.columns:
            merged_df = merged_df.drop_duplicates(subset=['datetime', 'symbol'], keep='last')
            # 按时间排序
            merged_df = merged_df.sort_values('datetime')
        elif 'datetime' in merged_df.columns:
            merged_df = merged_df.drop_duplicates(subset=['datetime'], keep='last')
            merged_df = merged_df.sort_values('datetime')

        return merged_df.reset_index(drop=True)


class QMTCollectorTick(QMTCollector):
    """Tick数据收集器"""

    def __init__(self, save_dir: str, **kwargs):
        super().__init__(save_dir, interval='tick', **kwargs)


class QMTCollector1m(QMTCollector):
    """1分钟K线数据收集器"""

    def __init__(self, save_dir: str, **kwargs):
        super().__init__(save_dir, interval='1m', **kwargs)


class QMTCollector5m(QMTCollector):
    """5分钟K线数据收集器"""

    def __init__(self, save_dir: str, **kwargs):
        super().__init__(save_dir, interval='5m', **kwargs)


class QMTCollector15m(QMTCollector):
    """15分钟K线数据收集器"""

    def __init__(self, save_dir: str, **kwargs):
        super().__init__(save_dir, interval='15m', **kwargs)


class QMTCollector1D(QMTCollector):
    """日线数据收集器"""

    def __init__(self, save_dir: str, **kwargs):
        # 从kwargs中移除interval，避免重复传递
        kwargs.pop('interval', None)
        super().__init__(save_dir, interval='1d', **kwargs)


class Run(BaseRun):
    """QMT数据收集器运行器"""

    def __init__(
        self,
        source_dir=None,
        normalize_dir=None,
        max_workers=4,
        interval="1m",
        region="QMT"
    ):
        """
        Parameters
        ----------
        source_dir : str, optional
            原始数据保存目录
        normalize_dir : str, optional
            标准化数据保存目录
        max_workers : int, default 4
            并发工作线程数
        interval : str, default "1m"
            数据频率：tick, 1m, 5m, 15m, 30m, 1h, 1d
        region : str, default "QMT"
            数据区域标识
        """
        super().__init__(source_dir, normalize_dir, max_workers, interval)
        self.region = region

    @property
    def collector_class_name(self):
        """获取收集器类名"""
        return f"QMTCollector{self.interval.upper()}"

    @property
    def normalize_class_name(self):
        """获取标准化器类名"""
        return f"QMTNormalize{self.interval.upper()}"

    @property
    def default_base_dir(self) -> Path:
        """默认基础目录"""
        return CUR_DIR

    def download_data(
        self,
        max_collector_count=2,
        delay=0.1,
        start=None,
        end=None,
        check_data_length=None,
        limit_nums=None,
        qmt_path=None,
        session_id=0,
        subscribe_realtime=False,
    ):
        """下载QMT数据

        Parameters
        ----------
        max_collector_count : int, default 2
            最大重试次数
        delay : float, default 0.1
            请求间隔(秒)
        start : str, optional
            开始日期，格式：YYYY-MM-DD
        end : str, optional
            结束日期，格式：YYYY-MM-DD
        check_data_length : int, optional
            数据长度检查阈值
        limit_nums : int, optional
            限制下载数量
        qmt_path : str, optional
            QMT安装路径
        session_id : int, default 0
            QMT会话ID
        subscribe_realtime : bool, default False
            是否订阅实时数据

        Examples
        ---------
        # 下载1分钟数据
        python collector.py download_data --interval 1m --source_dir ./data/source --start 2024-01-01 --end 2024-01-31 --limit_nums 100

        # 下载tick数据
        python collector.py download_data --interval tick --source_dir ./data/source --start 2024-01-01 --end 2024-01-02 --limit_nums 10

        # 下载5分钟数据
        python collector.py download_data --interval 5m --source_dir ./data/source --start 2024-01-01 --end 2024-01-31
        """

        logger.info(f"开始下载QMT {self.interval} 数据...")
        logger.info(f"参数: 开始日期={start}, 结束日期={end}, 延迟={delay}秒, 限制数量={limit_nums}")

        # 获取收集器类
        collector_module = importlib.import_module("collector")
        collector_class = getattr(collector_module, self.collector_class_name)

        # 创建并运行收集器
        collector = collector_class(
            self.source_dir,
            max_workers=self.max_workers,
            max_collector_count=max_collector_count,
            delay=delay,
            start=start,
            end=end,
            interval=self.interval,
            check_data_length=check_data_length,
            limit_nums=limit_nums,
            qmt_path=qmt_path,
            session_id=session_id,
            subscribe_realtime=subscribe_realtime,
        )

        collector.collector_data()
        logger.info("QMT数据下载完成")

    def _check_connection(self) -> bool:
        """检查QMT连接状态 (基于官方推荐)"""
        try:
            if not self._connected:
                return False

            # 官方推荐: 通过获取交易日历检查连接
            trading_date = xtdata.get_trading_date('SH')

            if trading_date:
                return True
            else:
                self._connection_lost = True
                return False

        except Exception as e:
            logger.debug(f"连接检查失败: {e}")
            self._connection_lost = True
            return False

    def _reconnect(self) -> bool:
        """重新连接QMT (基于官方推荐用法)"""
        for attempt in range(self.reconnect_attempts):
            try:
                logger.info(f"重新连接尝试 {attempt + 1}/{self.reconnect_attempts}")

                # 官方推荐: 先断开再连接
                try:
                    xtdata.disconnect()
                except:
                    pass  # 忽略断开错误

                # 重新连接
                result = xtdata.connect()
                if result == 0:
                    self._connected = True
                    self._connection_lost = False
                    logger.info("✅ 重新连接成功")

                    # 验证连接
                    if self._check_connection():
                        return True

                # 等待后重试
                time.sleep(2 ** attempt)  # 指数退避

            except Exception as e:
                logger.error(f"重新连接尝试 {attempt + 1} 失败: {e}")
                time.sleep(2 ** attempt)

        logger.error("所有重新连接尝试均失败")
        return False

    def __del__(self):
        """析构函数 - 确保连接正确关闭"""
        try:
            if hasattr(self, '_connected') and self._connected:
                xtdata.disconnect()
                logger.debug("QMT连接已关闭")
        except:
            pass


if __name__ == "__main__":
    fire.Fire(Run)