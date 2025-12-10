# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.


"""
QMT数据标准化器

实现QMT数据到qlib标准格式的转换：
1. 时间戳标准化和时区处理
2. 股票代码规范化
3. 数据质量检查和清洗
4. 异常值检测和处理
5. 复权数据处理
"""

import sys
import copy
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Union, Any, Iterable
from datetime import datetime, timedelta
import pytz
from loguru import logger

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from data_collector.base import BaseNormalize


class QMTNormalize(BaseNormalize):
    """QMT数据标准化器基类"""

    # 交易时间范围
    TRADING_HOURS = {
        'morning': ('09:30:00', '11:30:00'),
        'afternoon': ('13:00:00', '15:00:00')
    }

    # 数据质量阈值
    QUALITY_THRESHOLDS = {
        'price_change_max': 0.20,  # 单次最大涨跌幅20%
        'volume_change_max': 10.0,  # 单次最大成交量变化10倍
        'min_price': 0.01,  # 最小价格
        'max_price': 10000.0,  # 最大价格
        'min_volume': 0,  # 最小成交量
        'zero_volume_ratio': 0.1,  # 零成交量容忍度
    }

    def __init__(
        self,
        qlib_data_1d_dir: Optional[Union[str, Path]] = None,
        date_field_name: str = "datetime",
        symbol_field_name: str = "symbol",
        **kwargs
    ):
        """
        Parameters
        ----------
        qlib_data_1d_dir : str or Path, optional
            1d数据目录，用于复权计算
        date_field_name : str, default "datetime"
            日期字段名
        symbol_field_name : str, default "symbol"
            股票代码字段名
        **kwargs : dict
            其他配置参数
        """
        self.qlib_data_1d_dir = qlib_data_1d_dir
        self.timezone = pytz.timezone('Asia/Shanghai')

        # 质量检查开关
        self.enable_quality_check = kwargs.get('enable_quality_check', True)
        self.enable_outlier_detection = kwargs.get('enable_outlier_detection', True)

        super(QMTNormalize, self).__init__(date_field_name, symbol_field_name)

        logger.info(f"QMT Normalize initialized with quality_check={self.enable_quality_check}")

    def _get_calendar_list(self) -> Iterable[pd.Timestamp]:
        """获取交易日历列表"""
        if hasattr(self, '_calendar_list'):
            return self._calendar_list

        try:
            # 如果提供了1d数据目录，尝试从qlib获取交易日历
            if self.qlib_data_1d_dir and Path(self.qlib_data_1d_dir).expanduser().exists():
                import qlib
                from qlib.data import D

                qlib.init(provider_uri=str(self.qlib_data_1d_dir))
                calendar = list(D.calendar(freq="day"))
                self._calendar_list = calendar
                logger.info(f"从qlib加载交易日历: {len(calendar)} 个交易日")
            else:
                # 生成简单的交易日历（排除周末）
                start_date = datetime(2020, 1, 1)
                end_date = datetime.now()
                dates = pd.date_range(start=start_date, end=end_date, freq='D')
                calendar = [date for date in dates if date.weekday() < 5]
                self._calendar_list = calendar
                logger.info(f"生成简单交易日历: {len(calendar)} 个交易日")

        except Exception as e:
            logger.warning(f"获取交易日历失败: {e}，使用最近30天")
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
            dates = pd.date_range(start=start_date, end=end_date, freq='D')
            calendar = [date for date in dates if date.weekday() < 5]
            self._calendar_list = calendar

        return self._calendar_list

    def normalize(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化QMT数据"""

        if df.empty:
            logger.warning("输入数据为空")
            return df

        try:
            logger.debug(f"开始标准化数据: {len(df)} 行")

            # 1. 基础数据清理
            df = self._basic_cleaning(df)

            # 2. 时间戳标准化
            df = self._normalize_timestamp(df)

            # 3. 数据类型转换
            df = self._convert_data_types(df)

            # 4. 数据质量检查
            if self.enable_quality_check:
                df = self._quality_check(df)

            # 5. 异常值检测和处理
            if self.enable_outlier_detection:
                df = self._handle_outliers(df)

            # 6. 交易时间过滤
            df = self._filter_trading_hours(df)

            # 7. 计算技术指标
            df = self._calculate_technical_indicators(df)

            # 8. 最终数据验证
            df = self._final_validation(df)

            logger.debug(f"数据标准化完成: {len(df)} 行")
            return df

        except Exception as e:
            logger.error(f"数据标准化失败: {e}")
            return pd.DataFrame()

    def _basic_cleaning(self, df: pd.DataFrame) -> pd.DataFrame:
        """基础数据清理"""
        df_clean = df.copy()

        # 删除完全重复的行
        original_count = len(df_clean)
        df_clean = df_clean.drop_duplicates()
        if len(df_clean) < original_count:
            logger.debug(f"删除重复数据: {original_count - len(df_clean)} 行")

        # 确保必要列存在
        required_columns = [self._symbol_field_name]
        for col in required_columns:
            if col not in df_clean.columns:
                logger.error(f"缺少必要列: {col}")
                return pd.DataFrame()

        return df_clean

    def _normalize_timestamp(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化时间戳"""
        df_norm = df.copy()

        if self._date_field_name not in df_norm.columns:
            logger.error(f"缺少时间戳列: {self._date_field_name}")
            return pd.DataFrame()

        try:
            # 转换为datetime对象
            df_norm[self._date_field_name] = pd.to_datetime(df_norm[self._date_field_name])

            # 设置时区（如果需要）
            if df_norm[self._date_field_name].dt.tz is None:
                df_norm[self._date_field_name] = df_norm[self._date_field_name].dt.tz_localize(self.timezone)

            # 按时间排序
            df_norm = df_norm.sort_values(self._date_field_name)

            # 重置索引
            df_norm = df_norm.reset_index(drop=True)

        except Exception as e:
            logger.error(f"时间戳标准化失败: {e}")
            return pd.DataFrame()

        return df_norm

    def _convert_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """转换数据类型"""
        df_converted = df.copy()

        # 数值型列
        numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
        for col in numeric_columns:
            if col in df_converted.columns:
                df_converted[col] = pd.to_numeric(df_converted[col], errors='coerce')

        # 字符串列
        string_columns = [self._symbol_field_name]
        for col in string_columns:
            if col in df_converted.columns:
                df_converted[col] = df_converted[col].astype(str)

        return df_converted

    def _quality_check(self, df: pd.DataFrame) -> pd.DataFrame:
        """数据质量检查"""
        df_qc = df.copy()

        price_columns = ['open', 'high', 'low', 'close']
        if all(col in df_qc.columns for col in price_columns):
            # 检查价格逻辑
            invalid_prices = (
                (df_qc['high'] < df_qc['low']) |
                (df_qc['high'] < df_qc['open']) |
                (df_qc['high'] < df_qc['close']) |
                (df_qc['low'] > df_qc['open']) |
                (df_qc['low'] > df_qc['close'])
            )

            if invalid_prices.any():
                logger.warning(f"发现 {invalid_prices.sum()} 条价格逻辑错误的数据")
                # 将无效价格设为NaN
                df_qc.loc[invalid_prices, price_columns] = np.nan

        # 检查价格范围
        for col in price_columns:
            if col in df_qc.columns:
                out_of_range = (
                    (df_qc[col] < self.QUALITY_THRESHOLDS['min_price']) |
                    (df_qc[col] > self.QUALITY_THRESHOLDS['max_price'])
                )
                if out_of_range.any():
                    logger.warning(f"{col} 列发现 {out_of_range.sum()} 条超出合理范围的数据")
                    df_qc.loc[out_of_range, col] = np.nan

        # 检查成交量
        if 'volume' in df_qc.columns:
            negative_volume = df_qc['volume'] < 0
            if negative_volume.any():
                logger.warning(f"发现 {negative_volume.sum()} 条负成交量的数据")
                df_qc.loc[negative_volume, 'volume'] = 0

        return df_qc

    def _handle_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理异常值"""
        df_clean = df.copy()

        price_columns = ['open', 'high', 'low', 'close']
        for col in price_columns:
            if col in df_clean.columns:
                # 计算价格变化率
                price_change = df_clean[col].pct_change()

                # 检测异常变化
                outlier_mask = abs(price_change) > self.QUALITY_THRESHOLDS['price_change_max']

                if outlier_mask.any():
                    logger.warning(f"{col} 列发现 {outlier_mask.sum()} 个异常价格变化")
                    # 将异常值设为NaN
                    df_clean.loc[outlier_mask, col] = np.nan

        # 处理成交量异常
        if 'volume' in df_clean.columns:
            volume_change = df_clean['volume'].pct_change()
            volume_outlier = abs(volume_change) > self.QUALITY_THRESHOLDS['volume_change_max']

            if volume_outlier.any():
                logger.warning(f"成交量列发现 {volume_outlier.sum()} 个异常变化")
                df_clean.loc[volume_outlier, 'volume'] = np.nan

        return df_clean

    def _filter_trading_hours(self, df: pd.DataFrame) -> pd.DataFrame:
        """过滤交易时间"""
        df_filtered = df.copy()

        if self._date_field_name not in df_filtered.columns:
            return df_filtered

        # 提取时间
        df_filtered['time_only'] = df_filtered[self._date_field_name].dt.time

        # 交易时间段
        morning_start = pd.Timestamp(self.TRADING_HOURS['morning'][0]).time()
        morning_end = pd.Timestamp(self.TRADING_HOURS['morning'][1]).time()
        afternoon_start = pd.Timestamp(self.TRADING_HOURS['afternoon'][0]).time()
        afternoon_end = pd.Timestamp(self.TRADING_HOURS['afternoon'][1]).time()

        # 过滤交易时间
        trading_time_mask = (
            ((df_filtered['time_only'] >= morning_start) & (df_filtered['time_only'] <= morning_end)) |
            ((df_filtered['time_only'] >= afternoon_start) & (df_filtered['time_only'] <= afternoon_end))
        )

        non_trading_count = len(df_filtered) - trading_time_mask.sum()
        if non_trading_count > 0:
            logger.debug(f"过滤掉 {non_trading_count} 条非交易时间数据")

        df_filtered = df_filtered[trading_time_mask].copy()
        df_filtered = df_filtered.drop('time_only', axis=1)

        return df_filtered

    def _calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标"""
        df_indicators = df.copy()

        price_columns = ['open', 'high', 'low', 'close']
        if all(col in df_indicators.columns for col in price_columns):

            # 计算收益率
            df_indicators['returns'] = df_indicators['close'].pct_change()

            # 计算振幅
            df_indicators['amplitude'] = (df_indicators['high'] - df_indicators['low']) / df_indicators['close'].shift(1)

            # 计算成交量变化率
            if 'volume' in df_indicators.columns:
                df_indicators['volume_ratio'] = df_indicators['volume'] / df_indicators['volume'].rolling(window=20).mean()

        return df_indicators

    def _final_validation(self, df: pd.DataFrame) -> pd.DataFrame:
        """最终数据验证"""
        if df.empty:
            return df

        # 检查是否有有效数据
        if len(df) == 0:
            logger.warning("标准化后无有效数据")
            return pd.DataFrame()

        # 统计数据质量
        total_records = len(df)
        valid_records = total_records

        # 检查必要列的数据完整性
        price_columns = ['open', 'high', 'low', 'close']
        for col in price_columns:
            if col in df.columns:
                null_count = df[col].isnull().sum()
                if null_count > 0:
                    logger.debug(f"{col} 列有 {null_count} 个空值")

        logger.debug(f"最终数据验证完成: {total_records} 条记录")
        return df


class QMTNormalizeTick(QMTNormalize):
    """Tick数据标准化器"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算tick数据特定的技术指标"""
        df_indicators = df.copy()

        # tick数据特有的指标
        if 'price' in df_indicators.columns:
            # 价格变化
            df_indicators['price_change'] = df_indicators['price'].diff()
            df_indicators['price_change_pct'] = df_indicators['price'].pct_change()

        # 买卖盘指标
        if all(col in df_indicators.columns for col in ['ask_price_1', 'bid_price_1']):
            df_indicators['spread'] = df_indicators['ask_price_1'] - df_indicators['bid_price_1']
            df_indicators['spread_pct'] = df_indicators['spread'] / df_indicators['bid_price_1']

        if all(col in df_indicators.columns for col in ['ask_volume_1', 'bid_volume_1']):
            df_indicators['volume_imbalance'] = df_indicators['ask_volume_1'] - df_indicators['bid_volume_1']
            total_volume = df_indicators['ask_volume_1'] + df_indicators['bid_volume_1']
            df_indicators['volume_imbalance_ratio'] = np.where(
                total_volume > 0,
                df_indicators['volume_imbalance'] / total_volume,
                0
            )

        return df_indicators


class QMTNormalize1m(QMTNormalize):
    """1分钟数据标准化器"""
    pass


class QMTNormalize5m(QMTNormalize):
    """5分钟数据标准化器"""
    pass


class QMTNormalize15m(QMTNormalize):
    """15分钟数据标准化器"""
    pass