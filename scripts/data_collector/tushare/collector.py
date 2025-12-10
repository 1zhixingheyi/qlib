# -*- coding: utf-8 -*-
"""
Tushare数据收集器
基于tushare Pro接口实现A股数据下载

Author: Claude Code Assistant
Date: 2024-12-10
"""

import sys
import copy
import time
from pathlib import Path
from typing import List, Optional, Union, Dict, Any
from loguru import logger

import pandas as pd
try:
    import tushare as ts
    TUSHARE_AVAILABLE = True
except ImportError:
    TUSHARE_AVAILABLE = False
    logger.warning("Tushare未安装，请运行: pip install tushare")

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from data_collector.base import BaseCollector
from data_collector.config_manager import get_config_manager


class TushareCollector(BaseCollector):
    """Tushare Pro数据收集器"""

    def __init__(
        self,
        save_dir: Union[str, Path] = "default",
        start: Optional[str] = None,
        end: Optional[str] = None,
        interval: str = "1d",
        max_workers: int = 1,
        max_collector_count: int = 2,
        delay: Optional[float] = None,
        check_data_length: Optional[int] = None,
        limit_nums: Optional[int] = None,
        token: Optional[str] = None,
        **kwargs
    ):
        """
        初始化Tushare收集器

        Args:
            save_dir: 保存目录，如果为"default"则从环境变量读取
            start: 开始日期
            end: 结束日期
            interval: 数据周期 (1d, 1min, 5min)
            max_workers: 最大工作线程数
            max_collector_count: 最大收集器数量
            delay: 请求间隔延迟，如果为None则从环境变量读取
            check_data_length: 检查数据长度
            limit_nums: 限制数量
            token: Tushare Pro API token，如果为None则从环境变量读取
        """
        # 如果使用默认目录，从环境变量读取
        if save_dir == "default":
            try:
                config_manager = get_config_manager()
                save_dir = config_manager.get_path('TUSHARE_DATA_DIR')
                logger.info(f"使用环境变量配置的数据目录: {save_dir}")
            except Exception as e:
                logger.warning(f"无法读取环境变量配置，使用当前目录: {e}")
                save_dir = Path.cwd()

        super().__init__(
            save_dir=save_dir,
            start=start,
            end=end,
            interval=interval,
            max_workers=max_workers,
            max_collector_count=max_collector_count,
            delay=delay,
            check_data_length=check_data_length,
            limit_nums=limit_nums
        )

        if not TUSHARE_AVAILABLE:
            raise ImportError("Tushare未安装，请运行: pip install tushare")

        # 加载环境变量配置
        try:
            config_manager = get_config_manager()
            tushare_config = config_manager.get_tushare_config()
            global_config = config_manager.get_global_settings()

            # 如果参数未提供，则从环境变量读取
            if token is None:
                token = tushare_config.get('token')
                if token:
                    logger.info("从环境变量读取Tushare token")

            if delay is None:
                delay = global_config.get('request_delay', 0.2)
                logger.info(f"从环境变量读取请求延迟: {delay}秒")

            # 积分层级配置
            self.points_level = tushare_config.get('points_level', 2000)  # 2000/5000/10000
            self.enable_minute_data = tushare_config.get('enable_minute_data', False)
            self.minute_request_limit = tushare_config.get('minute_request_limit', 200)

            # 根据积分层级设置权限
            if self.points_level >= 5000:
                self.points_per_minute = 1000  # 5000积分用户
                self.minute_data_enabled = True
                logger.info("检测到5000+积分，启用分钟数据权限")
            elif self.points_level >= 10000:
                self.points_per_minute = 2000  # 10000积分用户
                self.minute_data_enabled = True
                logger.info("检测到10000+积分，启用高级权限")
            else:
                self.points_per_minute = 200  # 2000积分基础用户
                self.minute_data_enabled = False
                logger.info("检测到2000积分，启用基础权限")

            self.tushare_data_dir = tushare_config.get('data_dir')

        except Exception as e:
            logger.warning(f"加载环境变量配置失败: {e}")
            # 使用默认值
            if delay is None:
                delay = 0.2
            self.points_per_minute = 200
            self.points_level = 2000
            self.minute_data_enabled = False

        self.token = token
        self.pro_client = None
        self._init_client()

        # API调用限制配置（基于环境变量配置）
        self.rate_limit = {
            'daily': min(self.points_per_minute, 60),  # 每分钟调用次数
            'minute': min(self.points_per_minute // 4, 50),  # 分钟数据限制更严格
            'delay': max(delay if delay is not None else 1.0, 1.0)  # 调用间隔（秒），确保至少1秒
        }

        # 积分消耗配置（基于接口重要性和质量权重）
        self.point_cost = {
            # === 核心行情数据（最高优先级） ===
            'daily': 1,              # 日线行情：基础数据，质量高，必用
            'adj_factor': 1,         # 复权因子：历史回测必需，质量极高

            # === 基础信息数据（高优先级） ===
            'stock_basic': 5,        # 股票基础信息：一次性获取，长期使用
            'weekly': 1,             # 周线行情：中期分析重要
            'monthly': 1,            # 月线行情：长期分析重要
            'stk_limit': 1,          # 涨跌停价格：风险管理必需

            # === 财务数据（中高优先级） ===
            'fina_indicator': 10,     # 财务指标：量化分析核心，性价比高
            'income': 15,            # 利润表：基本面分析重要，但消耗大
            'balancesheet': 15,      # 资产负债表：基本面分析重要，但消耗大
            'cashflow': 15,          # 现金流量表：基本面分析重要，但消耗大

            # === 分钟级数据（中优先级，5000积分起） ===
            'stk_mins': 3,           # 历史分钟行情：高频交易需要，5000积分
            'bar': 3,                # 分钟线数据：技术分析需要，5000积分
            'rt_min': 5,             # 实时分钟数据：实时策略需要，积分消耗大

            # === 辅助数据（低优先级） ===
            'repurchase': 2,         # 股票回购：事件驱动策略用
            'dividend': 2,           # 分红送股：长期投资分析用
        }

        # 基于积分层级的权限控制
        self.api_permissions = {
            2000: {
                'allowed': ['daily', 'adj_factor', 'stock_basic', 'weekly', 'monthly',
                          'stk_limit', 'fina_indicator', 'income', 'balancesheet', 'cashflow',
                          'repurchase', 'dividend'],
                'restricted': ['stk_mins', 'bar', 'rt_min'],
                'description': '基础权限：日线、财务数据、基础信息'
            },
            5000: {
                'allowed': ['daily', 'adj_factor', 'stock_basic', 'weekly', 'monthly',
                          'stk_limit', 'fina_indicator', 'income', 'balancesheet', 'cashflow',
                          'stk_mins', 'bar', 'repurchase', 'dividend'],
                'restricted': ['rt_min'],
                'description': '标准权限：包含历史分钟数据'
            },
            10000: {
                'allowed': ['daily', 'adj_factor', 'stock_basic', 'weekly', 'monthly',
                           'stk_limit', 'fina_indicator', 'income', 'balancesheet', 'cashflow',
                           'stk_mins', 'bar', 'rt_min', 'repurchase', 'dividend'],
                'restricted': [],
                'description': '高级权限：全功能访问'
            }
        }

        # 已使用积分计数
        self.points_used = 0

    def _init_client(self):
        """初始化Tushare客户端"""
        if self.token:
            try:
                self.pro_client = ts.pro_api(self.token)
                logger.info("Tushare Pro客户端初始化成功")
            except Exception as e:
                logger.error(f"Tushare Pro客户端初始化失败: {e}")
                raise
        else:
            logger.warning("未提供Tushare token，部分功能可能受限")
            # 使用基础API
            self.pro_client = None

    def download(
        self,
        instruments: List[str],
        interval: str = "1d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        """
        下载股票数据

        Args:
            instruments: 股票代码列表，格式如 ["000001.SZ", "600000.SH"]
            interval: 数据周期
            start_date: 开始日期，格式：YYYY-MM-DD
            end_date: 结束日期，格式：YYYY-MM-DD
        """
        if not TUSHARE_AVAILABLE:
            raise ImportError("Tushare未安装，无法下载数据")

        logger.info(f"开始使用Tushare下载 {len(instruments)} 只股票的 {interval} 数据")

        # 设置默认日期范围
        if start_date is None:
            start_date = self.start or self.DEFAULT_START_DATETIME_1D.strftime("%Y%m%d")
        if end_date is None:
            end_date = self.end or self.DEFAULT_END_DATETIME_1D.strftime("%Y%m%d")

        # 日期格式转换
        if isinstance(start_date, str) and len(start_date) == 10:  # YYYY-MM-DD
            start_date = start_date.replace("-", "")
        if isinstance(end_date, str) and len(end_date) == 10:  # YYYY-MM-DD
            end_date = end_date.replace("-", "")

        failed_instruments = []
        successful_count = 0

        for i, instrument in enumerate(instruments, 1):
            try:
                logger.info(f"下载进度: {i}/{len(instruments)} - {instrument}")

                if self._download_single_stock(instrument, interval, start_date, end_date):
                    successful_count += 1
                    logger.info(f"成功下载 {instrument} 的 {interval} 数据")
                else:
                    failed_instruments.append(instrument)
                    logger.warning(f"下载 {instrument} 的 {interval} 数据失败")

                # 请求间隔限制
                if self.delay > 0 and i < len(instruments):
                    time.sleep(self.delay)

            except KeyboardInterrupt:
                logger.warning("用户中断下载")
                break
            except Exception as e:
                failed_instruments.append(instrument)
                logger.error(f"下载 {instrument} 时发生异常: {e}")

        logger.info(f"Tushare下载完成: 成功 {successful_count} 只，失败 {len(failed_instruments)} 只")

        if failed_instruments:
            logger.warning(f"以下股票下载失败: {failed_instruments}")

    def _download_single_stock(self, instrument: str, interval: str, start_date: str, end_date: str) -> bool:
        """下载单只股票数据"""
        try:
            # 根据数据周期选择API
            if interval == "1d":
                df = self._download_daily_data(instrument, start_date, end_date)
            elif interval in ["1min", "5min", "15min", "30min"]:
                df = self._download_minute_data(instrument, interval, start_date, end_date)
            else:
                logger.error(f"不支持的数据周期: {interval}")
                return False

            if df is None or df.empty:
                logger.warning(f"获取到空数据: {instrument}")
                return False

            # 数据标准化
            df = self._normalize_dataframe(df, instrument, interval)

            # 保存数据
            self.save_instrument(df, instrument, interval)
            return True

        except Exception as e:
            logger.error(f"下载 {instrument} 数据时发生错误: {e}")
            return False

    def _download_daily_data(self, instrument: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """下载日线数据"""
        if self.pro_client:
            # 使用Pro API
            try:
                df = self.pro_client.daily(
                    ts_code=instrument,
                    start_date=start_date,
                    end_date=end_date
                )
                # 更新积分使用量
                self.points_used += self.point_cost.get('daily', 1)
                logger.debug(f"已使用积分: {self.points_used}")
                return df
            except Exception as e:
                logger.error(f"Pro API调用失败: {e}")
                # 回退到基础API
                pass

        # 使用基础API（功能有限）
        try:
            # 转换股票代码格式
            symbol = self._convert_to_basic_format(instrument)
            df = ts.get_hist_data(
                symbol,
                start=start_date,
                end=end_date
            )
            return df
        except Exception as e:
            logger.error(f"基础API调用失败: {e}")
            return None

    def _download_minute_data(self, instrument: str, interval: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """下载分钟线数据"""
        if not self.pro_client:
            logger.error("分钟数据需要Pro API，请配置token")
            return None

        try:
            # 转换周期格式
            freq_map = {
                "1min": "1min",
                "5min": "5min",
                "15min": "15min",
                "30min": "30min"
            }
            freq = freq_map.get(interval, "1min")

            df = self.pro_client.bar(
                ts_code=instrument,
                start_date=start_date,
                end_date=end_date,
                freq=freq
            )
            # 更新积分使用量
            self.points_used += self.point_cost.get('bar', 2)
            logger.debug(f"已使用积分: {self.points_used}")
            return df

        except Exception as e:
            logger.error(f"分钟数据下载失败: {e}")
            return None

    def _convert_to_basic_format(self, instrument: str) -> str:
        """将股票代码转换为基础API格式"""
        # "000001.SZ" -> "000001"
        return instrument.split('.')[0]

    def _normalize_dataframe(self, df: pd.DataFrame, instrument: str, interval: str) -> pd.DataFrame:
        """标准化数据框格式"""
        if df.empty:
            return df

        # 确保有股票代码列
        if 'ts_code' not in df.columns:
            df['ts_code'] = instrument

        # 标准化列名
        column_mapping = {
            'trade_date': 'date',
            'ts_code': 'symbol',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'vol': 'volume',
            'amount': 'amount',
            'pct_chg': 'pct_change',
            'pre_close': 'pre_close'
        }

        # 重命名列
        df = df.rename(columns=column_mapping)

        # 确保日期格式正确
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'], format='%Y%m%d')

        # 确保数值类型正确
        numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount', 'pct_change', 'pre_close']
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        return df

    def get_points_usage(self) -> Dict[str, Any]:
        """获取积分使用情况"""
        return {
            "points_used": self.points_used,
            "point_costs": self.point_cost,
            "token_configured": bool(self.token)
        }

    def check_points_limit(self, daily_limit: int = 200) -> bool:
        """检查积分限制"""
        return self.points_used < daily_limit

    # 实现BaseCollector的抽象方法
    def get_instrument_list(self) -> List[str]:
        """获取股票列表"""
        if hasattr(self, 'instruments') and self.instruments:
            return self.instruments

        # 默认返回空列表，需要在子类中重写
        logger.warning("未设置股票列表，请使用set_instrument_list方法或继承子类")
        return []

    def set_instrument_list(self, instruments: List[str]):
        """设置股票列表"""
        self.instruments = instruments

    def normalize_symbol(self, symbol: str) -> str:
        """标准化股票代码"""
        # 确保股票代码格式正确
        if '.' not in symbol:
            # 根据代码推断市场
            if symbol.startswith('6'):
                return f"{symbol}.SH"
            elif symbol.startswith(('0', '3')):
                return f"{symbol}.SZ"
        return symbol

    def get_data(
        self,
        symbol: str,
        interval: str,
        start_datetime,
        end_datetime
    ) -> pd.DataFrame:
        """获取单个股票的数据"""
        # 转换日期格式
        start_date = start_datetime.strftime('%Y%m%d')
        end_date = end_datetime.strftime('%Y%m%d')

        try:
            if interval == "1d":
                return self._download_daily_data(symbol, start_date, end_date)
            elif interval in ["1min", "5min", "15min", "30min"]:
                return self._download_minute_data(symbol, interval, start_date, end_date)
            else:
                logger.error(f"不支持的数据周期: {interval}")
                return pd.DataFrame()
        except Exception as e:
            logger.error(f"获取 {symbol} 数据失败: {e}")
            return pd.DataFrame()

    @property
    def collector_class_name(self) -> str:
        """收集器类名"""
        return "TushareCollector"

    def get_stock_basic(self, list_status: str = 'L', exchange: str = '', fields: Optional[str] = None) -> Optional[pd.DataFrame]:
        """获取股票基础信息

        Args:
            list_status: 上市状态 L上市 D退市 P暂停上市
            exchange: 交易所 SSE上交所 SZSE深交所 BSE北交所
            fields: 需要返回的字段，默认None返回所有字段

        Returns:
            股票基础信息DataFrame
        """
        if not self.pro_client:
            logger.error("股票基础信息需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('stock_basic', 10)

            if not self.check_points_limit(2000):
                logger.warning("积分不足，无法获取股票基础信息（需要2000积分）")
                return None

            if fields:
                df = self.pro_client.stock_basic(list_status=list_status, exchange=exchange, fields=fields)
            else:
                df = self.pro_client.stock_basic(list_status=list_status, exchange=exchange)

            logger.debug(f"获取到 {len(df)} 只股票基础信息")
            return df

        except Exception as e:
            logger.error(f"获取股票基础信息失败: {e}")
            return None

    def get_daily_data(self, ts_code: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Optional[pd.DataFrame]:
        """获取日线数据

        Args:
            ts_code: 股票代码
            start_date: 开始日期 YYYYMMDD
            end_date: 结束日期 YYYYMMDD

        Returns:
            日线数据DataFrame
        """
        if not self.pro_client:
            logger.error("日线数据需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('daily', 1)

            if ts_code:
                df = self.pro_client.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
            else:
                # 获取所有股票的日线数据（不建议，消耗大量积分）
                logger.warning("获取所有股票日线数据将消耗大量积分")
                return None

            logger.debug(f"获取日线数据: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"获取日线数据失败: {e}")
            return None

    def get_weekly_data(self, ts_code: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Optional[pd.DataFrame]:
        """获取周线数据

        Args:
            ts_code: 股票代码
            start_date: 开始日期 YYYYMMDD
            end_date: 结束日期 YYYYMMDD

        Returns:
            周线数据DataFrame
        """
        if not self.pro_client:
            logger.error("周线数据需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('weekly', 1)

            if ts_code:
                df = self.pro_client.weekly(ts_code=ts_code, start_date=start_date, end_date=end_date)
            else:
                # 获取所有股票的周线数据（不建议，消耗大量积分）
                logger.warning("获取所有股票周线数据将消耗大量积分")
                return None

            logger.debug(f"获取周线数据: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"获取周线数据失败: {e}")
            return None

    def get_monthly_data(self, ts_code: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Optional[pd.DataFrame]:
        """获取月线数据

        Args:
            ts_code: 股票代码
            start_date: 开始日期 YYYYMMDD
            end_date: 结束日期 YYYYMMDD

        Returns:
            月线数据DataFrame
        """
        if not self.pro_client:
            logger.error("月线数据需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('monthly', 1)

            if ts_code:
                df = self.pro_client.monthly(ts_code=ts_code, start_date=start_date, end_date=end_date)
            else:
                # 通过交易日期获取所有股票月线数据
                trade_date = end_date or start_date
                if trade_date:
                    df = self.pro_client.monthly(trade_date=trade_date)
                else:
                    logger.error("获取月线数据需要指定ts_code或trade_date")
                    return None

            logger.debug(f"获取月线数据: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"获取月线数据失败: {e}")
            return None

    def get_adj_factor(self, ts_code: str = None, trade_date: str = None,
                      start_date: str = None, end_date: str = None) -> Optional[pd.DataFrame]:
        """获取复权因子数据

        Args:
            ts_code: 股票代码
            trade_date: 交易日期 YYYYMMDD
            start_date: 开始日期 YYYYMMDD
            end_date: 结束日期 YYYYMMDD

        Returns:
            复权因子DataFrame
        """
        if not self.pro_client:
            logger.error("复权因子需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('adj_factor', 1)

            if not self.check_points_limit(2000):
                logger.warning("积分不足，无法获取复权因子（需要2000积分）")
                return None

            df = self.pro_client.adj_factor(
                ts_code=ts_code,
                trade_date=trade_date,
                start_date=start_date,
                end_date=end_date
            )

            logger.debug(f"获取复权因子: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"获取复权因子失败: {e}")
            return None

    def get_income_data(self, ts_code: str, start_date: str = None, end_date: str = None,
                       period: str = None, report_type: str = '1') -> Optional[pd.DataFrame]:
        """获取利润表数据

        Args:
            ts_code: 股票代码（必选）
            start_date: 公告开始日期 YYYYMMDD
            end_date: 公告结束日期 YYYYMMDD
            period: 报告期（如20171231年报）
            report_type: 报告类型，默认1（合并报表）

        Returns:
            利润表数据DataFrame
        """
        if not self.pro_client:
            logger.error("利润表数据需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('income', 20)

            if not self.check_points_limit(2000):
                logger.warning("积分不足，无法获取利润表数据（需要2000积分）")
                return None

            df = self.pro_client.income(
                ts_code=ts_code,
                start_date=start_date,
                end_date=end_date,
                period=period,
                report_type=report_type
            )

            logger.debug(f"获取利润表数据: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"获取利润表数据失败: {e}")
            return None

    def get_balancesheet_data(self, ts_code: str, start_date: str = None, end_date: str = None,
                            period: str = None, report_type: str = '1') -> Optional[pd.DataFrame]:
        """获取资产负债表数据

        Args:
            ts_code: 股票代码（必选）
            start_date: 公告开始日期 YYYYMMDD
            end_date: 公告结束日期 YYYYMMDD
            period: 报告期（如20171231年报）
            report_type: 报告类型，默认1（合并报表）

        Returns:
            资产负债表数据DataFrame
        """
        if not self.pro_client:
            logger.error("资产负债表数据需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('balancesheet', 20)

            if not self.check_points_limit(2000):
                logger.warning("积分不足，无法获取资产负债表数据（需要2000积分）")
                return None

            df = self.pro_client.balancesheet(
                ts_code=ts_code,
                start_date=start_date,
                end_date=end_date,
                period=period,
                report_type=report_type
            )

            logger.debug(f"获取资产负债表数据: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"获取资产负债表数据失败: {e}")
            return None

    def get_cashflow_data(self, ts_code: str, start_date: str = None, end_date: str = None,
                         period: str = None, report_type: str = '1') -> Optional[pd.DataFrame]:
        """获取现金流量表数据

        Args:
            ts_code: 股票代码（必选）
            start_date: 公告开始日期 YYYYMMDD
            end_date: 公告结束日期 YYYYMMDD
            period: 报告期（如20171231年报）
            report_type: 报告类型，默认1（合并报表）

        Returns:
            现金流量表数据DataFrame
        """
        if not self.pro_client:
            logger.error("现金流量表数据需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('cashflow', 20)

            if not self.check_points_limit(2000):
                logger.warning("积分不足，无法获取现金流量表数据（需要2000积分）")
                return None

            df = self.pro_client.cashflow(
                ts_code=ts_code,
                start_date=start_date,
                end_date=end_date,
                period=period,
                report_type=report_type
            )

            logger.debug(f"获取现金流量表数据: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"获取现金流量表数据失败: {e}")
            return None

    def get_financial_indicators(self, ts_code: str, start_date: str = None, end_date: str = None,
                                period: str = None) -> Optional[pd.DataFrame]:
        """获取财务指标数据

        Args:
            ts_code: 股票代码（必选）
            start_date: 公告开始日期 YYYYMMDD
            end_date: 公告结束日期 YYYYMMDD
            period: 报告期（如20171231年报）

        Returns:
            财务指标数据DataFrame
        """
        if not self.pro_client:
            logger.error("财务指标数据需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('fina_indicator', 10)

            if not self.check_points_limit(2000):
                logger.warning("积分不足，无法获取财务指标数据（需要2000积分）")
                return None

            df = self.pro_client.fina_indicator(
                ts_code=ts_code,
                start_date=start_date,
                end_date=end_date,
                period=period
            )

            logger.debug(f"获取财务指标数据: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"获取财务指标数据失败: {e}")
            return None

    def get_daily_limit(self, trade_date: str = None, ts_code: str = None) -> Optional[pd.DataFrame]:
        """获取每日涨跌停价格

        Args:
            trade_date: 交易日期 YYYYMMDD
            ts_code: 股票代码

        Returns:
            涨跌停价格DataFrame
        """
        if not self.pro_client:
            logger.error("涨跌停价格需要Pro API，请配置token")
            return None

        try:
            # 更新积分使用量
            self.points_used += self.point_cost.get('stk_limit', 1)

            df = self.pro_client.stk_limit(trade_date=trade_date, ts_code=ts_code)

            logger.debug(f"获取涨跌停价格: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"获取涨跌停价格失败: {e}")
            return None

    def check_api_permissions(self) -> Dict[str, bool]:
        """检查当前积分支持哪些API接口

        Returns:
            API权限状态字典
        """
        if not self.token:
            return {api: False for api in self.point_cost.keys()}

        # 获取当前积分层级的权限配置
        current_level_permissions = self.api_permissions.get(self.points_level, self.api_permissions[2000])
        allowed_apis = current_level_permissions['allowed']

        # 生成权限字典
        permissions = {}
        for api in self.point_cost.keys():
            permissions[api] = api in allowed_apis

        return permissions

    def get_tier_info(self) -> Dict[str, Any]:
        """获取当前积分层级信息

        Returns:
            积分层级信息
        """
        current_tier = self.api_permissions.get(self.points_level, self.api_permissions[2000])

        return {
            'current_level': self.points_level,
            'current_tier': current_tier,
            'next_level': self._get_next_level(),
            'upgrade_benefits': self._get_upgrade_benefits(),
            'recommended_usage': self._get_recommended_usage()
        }

    def _get_next_level(self) -> Optional[int]:
        """获取下一个积分层级"""
        levels = [2000, 5000, 10000]
        current_index = levels.index(self.points_level) if self.points_level in levels else 0
        return levels[current_index + 1] if current_index < len(levels) - 1 else None

    def _get_upgrade_benefits(self) -> Dict[str, str]:
        """获取升级权益"""
        return {
            '2000_to_5000': '解锁历史分钟数据(stk_mins, bar)，量化策略分析能力大幅提升',
            '5000_to_10000': '解锁实时分钟数据(rt_min)，高频交易和实时策略支持',
            '10000_plus': '全功能访问，无限制高频调用，专业量化研究支持'
        }

    def _get_recommended_usage(self) -> Dict[str, str]:
        """获取基于当前积分的建议使用方式"""
        if self.points_level >= 10000:
            return {
                'strategy': '全功能量化研究',
                'data_frequency': '实时+分钟+日线+财务',
                'recommended_apis': '全接口使用',
                'cost_control': '无需严格控制积分消耗'
            }
        elif self.points_level >= 5000:
            return {
                'strategy': '技术分析+基本面量化',
                'data_frequency': '分钟+日线+财务',
                'recommended_apis': 'stk_mins, daily, fina_indicator',
                'cost_control': '适度控制分钟数据调用频率'
            }
        else:
            return {
                'strategy': '基本面量化+长期投资',
                'data_frequency': '日线+财务数据',
                'recommended_apis': 'daily, adj_factor, fina_indicator, stock_basic',
                'cost_control': '严格控制财务数据调用，优先使用fina_indicator'
            }

    def get_api_status_report(self) -> Dict[str, Any]:
        """获取API状态报告

        Returns:
            API状态报告
        """
        permissions = self.check_api_permissions()
        tier_info = self.get_tier_info()

        report = {
            # 基础信息
            'token_configured': bool(self.token),
            'current_points_used': self.points_used,
            'points_limit': self.points_per_minute,

            # 积分层级信息
            'tier_info': tier_info,

            # API权限状态
            'available_apis': [api for api, available in permissions.items() if available],
            'unavailable_apis': [api for api, available in permissions.items() if not available],

            # 使用建议
            'usage_recommendations': {
                'current_level': f"当前积分层级：{self.points_level}",
                'recommended_strategy': tier_info['recommended_usage']['strategy'],
                'recommended_data_frequency': tier_info['recommended_usage']['data_frequency'],
                'recommended_apis': tier_info['recommended_usage']['recommended_apis'],
                'cost_control_advice': tier_info['recommended_usage']['cost_control']
            },

            # 权益说明
            'tier_benefits': {
                'current_tier': tier_info['current_tier']['description'],
                'upgrade_benefits': tier_info['upgrade_benefits'],
                'next_level': f"升级到{tier_info['next_level']}积分" if tier_info['next_level'] else "已达最高层级"
            },

            # 质量评估
            'data_quality_rating': {
                'daily_data': '⭐⭐⭐⭐⭐ 官方数据，质量极高',
                'minute_data': '⭐⭐⭐⭐⭐ 官方分钟数据，需要权限',
                'financial_data': '⭐⭐⭐⭐⭐ 标准化财务数据',
                'basic_info': '⭐⭐⭐⭐⭐ 实时维护的基础信息'
            }
        }

        return report

    @property
    def normalize_class_name(self) -> str:
        """标准化类名"""
        return "TushareNormalize"


class TushareCollectorHS300(TushareCollector):
    """Tushare沪深300专用收集器"""

    def __init__(self, save_dir: Union[str, Path], **kwargs):
        # 获取沪深300股票列表
        hs300_stocks = self._get_hs300_stocks()
        super().__init__(save_dir, **kwargs)
        self.set_instrument_list(hs300_stocks)

    def _get_hs300_stocks(self) -> List[str]:
        """获取沪深300股票列表"""
        try:
            if TUSHARE_AVAILABLE and hasattr(ts, 'get_hs300_stocks'):
                df = ts.get_hs300_stocks()
                if not df.empty:
                    # 转换为标准格式
                    stocks = []
                    for _, row in df.iterrows():
                        code = row['code']
                        if code.startswith('6'):
                            stocks.append(f"{code}.SH")
                        elif code.startswith('0') or code.startswith('3'):
                            stocks.append(f"{code}.SZ")
                    return stocks
            return []
        except Exception as e:
            logger.error(f"获取沪深300股票列表失败: {e}")
            return []

    def download_hs300(self, interval: str = "1d", start_date: Optional[str] = None, end_date: Optional[str] = None):
        """下载沪深300数据"""
        if not self.instruments:
            logger.error("未获取到沪深300股票列表")
            return

        logger.info(f"开始下载沪深300 ({len(self.instruments)}只股票) 的 {interval} 数据")
        self.download(self.instruments, interval, start_date, end_date)


# 便捷函数
def create_tushare_collector(save_dir: str, token: Optional[str] = None, **kwargs) -> TushareCollector:
    """创建Tushare收集器"""
    return TushareCollector(
        save_dir=save_dir,
        token=token,
        **kwargs
    )


def download_with_tushare(
    instruments: List[str],
    save_dir: str,
    token: Optional[str] = None,
    interval: str = "1d",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    **kwargs
) -> bool:
    """使用Tushare下载数据的便捷函数"""
    try:
        collector = TushareCollector(
            save_dir=save_dir,
            token=token,
            interval=interval,
            **kwargs
        )
        collector.download(instruments, interval, start_date, end_date)
        return True
    except Exception as e:
        logger.error(f"Tushare下载失败: {e}")
        return False


if __name__ == "__main__":
    # 示例用法
    if TUSHARE_AVAILABLE:
        # 需要配置自己的token
        token = "your_tushare_token_here"  # 替换为实际的token

        # 创建收集器
        collector = TushareCollector(
            save_dir="tushare_data",
            token=token,
            delay=1.0  # 请求间隔1秒
        )

        # 下载示例
        instruments = ["000001.SZ", "600000.SH"]
        collector.download(
            instruments=instruments,
            interval="1d",
            start_date="2024-01-01",
            end_date="2024-12-31"
        )

        # 查看积分使用情况
        points_info = collector.get_points_usage()
        print(f"积分使用情况: {points_info}")
    else:
        print("请先安装tushare: pip install tushare")