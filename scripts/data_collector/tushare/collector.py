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

            # 设置其他配置
            self.points_per_minute = tushare_config.get('points_per_minute', 200)
            self.tushare_data_dir = tushare_config.get('data_dir')

        except Exception as e:
            logger.warning(f"加载环境变量配置失败: {e}")
            # 使用默认值
            if delay is None:
                delay = 0.2
            self.points_per_minute = 200

        self.token = token
        self.pro_client = None
        self._init_client()

        # API调用限制配置（基于环境变量配置）
        self.rate_limit = {
            'daily': min(self.points_per_minute, 60),  # 每分钟调用次数
            'minute': min(self.points_per_minute // 4, 50),  # 分钟数据限制更严格
            'delay': max(delay if delay is not None else 1.0, 1.0)  # 调用间隔（秒），确保至少1秒
        }

        # 积分消耗配置（根据实际积分情况调整）
        self.point_cost = {
            'daily': 1,       # 日线数据
            'dailybasic': 0.1, # 日线基本信息
            'weekly': 1,      # 周线数据
            'monthly': 1,     # 月线数据
            'bar': 2,         # 分钟线数据
            'adj_factor': 1,  # 复权因子
            'income': 20,     # 利润表
            'balancesheet': 20, # 资产负债表
            'cashflow': 20,   # 现金流量表
            'fina_indicator': 10, # 财务指标
            'stock_basic': 10 # 股票基本信息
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