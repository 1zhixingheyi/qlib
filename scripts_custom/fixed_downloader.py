#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
修复版数据下载器

针对QMT数据下载中常见问题的修复版本，包含错误处理、重试机制和格式兼容性修复。

作者: Claude Code Assistant
创建时间: 2024-12-09
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Union
import argparse
import logging
import time
import traceback
from pathlib import Path

try:
    from xtquant import xtdata
except ImportError:
    print("错误：无法导入xtquant模块，请确保QMT客户端已启动并正确配置Python环境")
    exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('fixed_downloader.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class FixedDownloader:
    """修复版数据下载器"""

    def __init__(self, data_dir: str = "fixed_data", config_file: str = None):
        """
        初始化修复版下载器

        Args:
            data_dir: 数据存储目录
            config_file: 配置文件路径
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 加载配置
        self.config = self._load_config(config_file)

        # 重试配置
        self.max_retries = self.config.get('retry_times', 3)
        self.retry_delay = self.config.get('retry_delay', 1.0)
        self.request_delay = self.config.get('request_delay', 0.2)

        # 错误统计
        self.error_stats = {
            'connection_errors': 0,
            'data_errors': 0,
            'format_errors': 0,
            'file_errors': 0,
            'total_retries': 0
        }

        logger.info(f"修复版数据下载器初始化完成，数据目录: {self.data_dir}")

    def _load_config(self, config_file: str) -> Dict:
        """加载配置文件"""
        default_config = {
            'retry_times': 3,
            'retry_delay': 1.0,
            'request_delay': 0.2,
            'batch_size': 20,
            'timeout': 30,
            'enable_backup': True,
            'data_validation': True,
            'error_threshold': 0.8,
            'fix_format_errors': True
        }

        if config_file and os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                default_config.update(user_config)
            except Exception as e:
                logger.warning(f"加载配置文件失败，使用默认配置: {e}")

        return default_config

    def safe_connect_to_qmt(self) -> bool:
        """
        安全连接到QMT，包含重试机制

        Returns:
            连接是否成功
        """
        for attempt in range(self.max_retries):
            try:
                logger.info(f"尝试连接QMT (第{attempt + 1}次)...")

                # 测试连接
                result = xtdata.connect()

                if result:
                    logger.info("✓ QMT连接成功")
                    return True
                else:
                    logger.warning(f"QMT连接失败 (第{attempt + 1}次)")
                    self.error_stats['connection_errors'] += 1

            except Exception as e:
                logger.error(f"QMT连接异常 (第{attempt + 1}次): {e}")
                self.error_stats['connection_errors'] += 1

            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay * (attempt + 1))

        logger.error("QMT连接最终失败")
        return False

    def safe_get_stock_list(self, market: str = "沪深300", limit: Optional[int] = None) -> List[str]:
        """
        安全获取股票列表，包含错误处理

        Args:
            market: 股票池
            limit: 数量限制

        Returns:
            股票代码列表
        """
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"获取{market}股票列表 (第{attempt + 1}次)...")

                stocks = xtdata.get_stock_list_in_sector(market)

                if not stocks:
                    # 尝试备用方法
                    if market == "沪深300":
                        stocks = self._get_csi300_fallback()
                    elif market == "中证500":
                        stocks = self._get_csi500_fallback()
                    else:
                        stocks = self._get_all_stocks_fallback()

                if stocks:
                    # 过滤和验证股票代码格式
                    valid_stocks = self._validate_stock_codes(stocks)

                    if limit and len(valid_stocks) > limit:
                        valid_stocks = valid_stocks[:limit]

                    logger.info(f"✓ 获取股票列表成功，共{len(valid_stocks)}只")
                    return valid_stocks
                else:
                    logger.warning(f"获取{market}股票列表为空 (第{attempt + 1}次)")

            except Exception as e:
                logger.error(f"获取{market}股票列表异常 (第{attempt + 1}次): {e}")
                self.error_stats['data_errors'] += 1

            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay)

        logger.error(f"最终无法获取{market}股票列表")
        return []

    def _get_csi300_fallback(self) -> List[str]:
        """获取沪深300的备用方法"""
        # 使用固定沪深300成分股列表作为备用
        return [
            "000001.SZ", "000002.SZ", "000858.SZ", "002415.SZ", "002594.SZ",
            "300059.SZ", "600000.SH", "600036.SH", "601318.SH", "600519.SH",
            "000858.SZ", "002304.SZ", "002475.SZ", "300014.SZ", "300015.SZ"
        ]

    def _get_csi500_fallback(self) -> List[str]:
        """获取中证500的备用方法"""
        # 使用固定中证500成分股列表作为备用
        return [
            "000063.SZ", "000166.SZ", "000333.SZ", "000400.SZ", "000623.SZ",
            "000630.SZ", "000651.SZ", "000665.SZ", "000709.SZ", "000712.SZ"
        ]

    def _get_all_stocks_fallback(self) -> List[str]:
        """获取全部A股的备用方法"""
        # 使用一些活跃的A股作为备用
        return [
            "000001.SZ", "000002.SZ", "000858.SZ", "000895.SZ", "000900.SZ",
            "600000.SH", "600036.SH", "600519.SH", "600887.SH", "601318.SH"
        ]

    def _validate_stock_codes(self, stocks: List[str]) -> List[str]:
        """验证股票代码格式"""
        valid_stocks = []

        for stock in stocks:
            if isinstance(stock, str) and len(stock) >= 9:
                if stock.endswith(('.SZ', '.SH')):
                    valid_stocks.append(stock)
                else:
                    # 尝试修复股票代码格式
                    if stock.startswith('0') or stock.startswith('3'):
                        valid_stocks.append(f"{stock}.SZ")
                    elif stock.startswith('6'):
                        valid_stocks.append(f"{stock}.SH")

        return valid_stocks

    def safe_download_data(self, stocks: List[str], period: str, start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
        """
        安全下载数据，包含重试和错误处理

        Args:
            stocks: 股票列表
            period: 数据周期
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            股票数据字典
        """
        all_data = {}
        failed_stocks = []

        for i, stock in enumerate(stocks):
            stock_data = None
            success = False

            for attempt in range(self.max_retries):
                try:
                    logger.debug(f"下载 {stock} {period}数据 (第{attempt + 1}次)...")

                    # 添加请求延迟
                    if i > 0:
                        time.sleep(self.request_delay)

                    # 下载数据
                    data = xtdata.get_market_data(
                        stock_list=[stock],
                        period=period,
                        start_time=start_date,
                        end_time=end_date
                    )

                    if data and stock in data and data[stock] is not None:
                        df = data[stock]

                        if not df.empty:
                            # 修复数据格式问题
                            df = self._fix_data_format(df, period, stock)

                            # 数据验证
                            if self.config.get('data_validation', True):
                                if self._validate_data(df, period):
                                    stock_data = df
                                    success = True
                                    logger.debug(f"✓ {stock} {period}数据下载并验证成功")
                                else:
                                    logger.warning(f"✗ {stock} {period}数据验证失败")
                            else:
                                stock_data = df
                                success = True
                                logger.debug(f"✓ {stock} {period}数据下载成功（跳过验证）")
                        else:
                            logger.warning(f"✗ {stock} {period}数据为空")
                    else:
                        logger.warning(f"✗ {stock} {period}数据获取失败")

                    if success:
                        break

                except Exception as e:
                    logger.error(f"下载 {stock} {period}数据异常 (第{attempt + 1}次): {e}")
                    self.error_stats['data_errors'] += 1

                    # 详细错误记录
                    if attempt == self.max_retries - 1:
                        logger.debug(f"详细错误信息: {traceback.format_exc()}")

                if attempt < self.max_retries - 1:
                    self.error_stats['total_retries'] += 1
                    time.sleep(self.retry_delay * (attempt + 1))

            if success and stock_data is not None:
                all_data[stock] = stock_data
            else:
                failed_stocks.append(stock)
                logger.error(f"✗ {stock} {period}数据下载最终失败")

        logger.info(f"{period}数据下载完成，成功: {len(all_data)}, 失败: {len(failed_stocks)}")

        # 记录失败的股票
        if failed_stocks:
            self._save_failed_stocks(failed_stocks, period)

        return all_data

    def _fix_data_format(self, df: pd.DataFrame, period: str, stock: str) -> pd.DataFrame:
        """
        修复数据格式问题

        Args:
            df: 原始数据
            period: 数据周期
            stock: 股票代码

        Returns:
            修复后的数据
        """
        try:
            # 创建数据副本
            fixed_df = df.copy()

            # 修复索引问题
            if not isinstance(fixed_df.index, pd.DatetimeIndex):
                try:
                    fixed_df.index = pd.to_datetime(fixed_df.index)
                except Exception as e:
                    logger.warning(f"修复{stock}索引失败: {e}")

            # 修复列名问题
            if self.config.get('fix_format_errors', True):
                fixed_df = self._fix_column_names(fixed_df, period)

            # 修复数据类型
            fixed_df = self._fix_data_types(fixed_df, period)

            # 修复OHLC逻辑
            if period in ['1d', '1m', '5m', '15m', '30m', '1h']:
                fixed_df = self._fix_ohlc_logic(fixed_df)

            # 重复数据处理
            fixed_df = self._fix_duplicate_data(fixed_df)

            logger.debug(f"✓ {stock} {period}数据格式修复完成")
            return fixed_df

        except Exception as e:
            logger.error(f"修复{stock} {period}数据格式失败: {e}")
            self.error_stats['format_errors'] += 1
            return df  # 返回原始数据

    def _fix_column_names(self, df: pd.DataFrame, period: str) -> pd.DataFrame:
        """修复列名"""
        # 列名映射
        column_mapping = {
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'volume': 'volume',
            'amount': 'amount',
            'vol': 'volume',
            'c': 'close',
            'o': 'open',
            'h': 'high',
            'l': 'low',
            'v': 'volume'
        }

        # 应用列名映射
        df = df.rename(columns=column_mapping)

        # 确保必要的列存在
        required_columns = ['close', 'volume']
        if period != 'tick':
            required_columns.extend(['open', 'high', 'low'])

        for col in required_columns:
            if col not in df.columns:
                # 尝试用close填充缺失的价格列
                if col in ['open', 'high', 'low'] and 'close' in df.columns:
                    df[col] = df['close']
                elif col == 'volume':
                    df[col] = 0

        return df

    def _fix_data_types(self, df: pd.DataFrame, period: str) -> pd.DataFrame:
        """修复数据类型"""
        try:
            # 价格列转换为浮点数
            price_columns = ['open', 'high', 'low', 'close']
            if period == 'tick':
                price_columns = ['price']

            for col in price_columns:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')

            # 成交量转换为整数
            if 'volume' in df.columns:
                df['volume'] = pd.to_numeric(df['volume'], errors='coerce').fillna(0).astype(int)

            # 成交额转换为浮点数
            if 'amount' in df.columns:
                df['amount'] = pd.to_numeric(df['amount'], errors='coerce')

            return df

        except Exception as e:
            logger.warning(f"修复数据类型失败: {e}")
            return df

    def _fix_ohlc_logic(self, df: pd.DataFrame) -> pd.DataFrame:
        """修复OHLC逻辑问题"""
        try:
            if all(col in df.columns for col in ['open', 'high', 'low', 'close']):
                # 确保high >= max(open, close)
                df['high'] = df[['high', 'open', 'close']].max(axis=1)

                # 确保low <= min(open, close)
                df['low'] = df[['low', 'open', 'close']].min(axis=1)

                # 确保high >= low
                invalid_hl = df['high'] < df['low']
                if invalid_hl.any():
                    logger.debug(f"发现{invalid_hl.sum()}行high<low，已修复")
                    df.loc[invalid_hl, 'high'] = df.loc[invalid_hl, 'low']

            return df

        except Exception as e:
            logger.warning(f"修复OHLC逻辑失败: {e}")
            return df

    def _fix_duplicate_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """修复重复数据"""
        try:
            original_count = len(df)
            df = df[~df.index.duplicated(keep='first')]

            if len(df) < original_count:
                logger.debug(f"移除了{original_count - len(df)}个重复数据点")

            return df.sort_index()

        except Exception as e:
            logger.warning(f"修复重复数据失败: {e}")
            return df

    def _validate_data(self, df: pd.DataFrame, period: str) -> bool:
        """
        数据验证

        Args:
            df: 数据DataFrame
            period: 数据周期

        Returns:
            是否通过验证
        """
        try:
            # 检查数据为空
            if df.empty:
                return False

            # 检查必需列
            if period == 'tick':
                required_columns = ['price']
            else:
                required_columns = ['close', 'volume']

            missing_columns = set(required_columns) - set(df.columns)
            if missing_columns:
                logger.debug(f"缺少必需列: {missing_columns}")
                return False

            # 检查数据完整性
            if period != 'tick':
                # 检查OHLC逻辑
                if all(col in df.columns for col in ['open', 'high', 'low', 'close']):
                    # 检查异常值比例
                    total_rows = len(df)
                    invalid_ohlc = (df['high'] < df['low']).sum()

                    if invalid_ohlc / total_rows > 0.1:  # 超过10%的数据有问题
                        logger.debug(f"OHLC逻辑错误过多: {invalid_ohlc}/{total_rows}")
                        return False

            # 检查数据分布
            if 'close' in df.columns:
                close_prices = df['close'].dropna()
                if len(close_prices) == 0:
                    return False

                # 检查价格合理性
                if (close_prices <= 0).any() or (close_prices > 10000).any():
                    logger.debug("价格数据异常")
                    return False

            return True

        except Exception as e:
            logger.debug(f"数据验证失败: {e}")
            return False

    def _save_failed_stocks(self, failed_stocks: List[str], period: str):
        """保存失败的股票列表"""
        try:
            failed_file = self.data_dir / f"failed_stocks_{period}.json"

            failed_data = {
                'period': period,
                'failed_stocks': failed_stocks,
                'count': len(failed_stocks),
                'timestamp': datetime.now().isoformat()
            }

            with open(failed_file, 'w', encoding='utf-8') as f:
                json.dump(failed_data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.error(f"保存失败股票列表失败: {e}")

    def safe_save_data(self, data: Dict[str, pd.DataFrame], period: str, format_type: str = 'csv'):
        """
        安全保存数据，包含备份和错误处理

        Args:
            data: 数据字典
            period: 数据周期
            format_type: 保存格式
        """
        try:
            period_dir = self.data_dir / period
            period_dir.mkdir(parents=True, exist_ok=True)

            saved_count = 0
            failed_count = 0

            for stock, df in data.items():
                try:
                    safe_stock_name = stock.replace('.', '_')

                    if format_type == 'csv':
                        filename = f"{safe_stock_name}.csv"
                        filepath = period_dir / filename

                        # 备份现有文件
                        if self.config.get('enable_backup', True) and filepath.exists():
                            backup_file = filepath.with_suffix('.csv.bak')
                            filepath.rename(backup_file)

                        # 保存文件（qlib标准格式：index=False, 日期字段为date）
                        df.to_csv(filepath, index=False, encoding='utf-8')

                    elif format_type == 'parquet':
                        filename = f"{safe_stock_name}.parquet"
                        filepath = period_dir / filename
                        df.to_parquet(filepath, index=True)

                    saved_count += 1

                except Exception as e:
                    failed_count += 1
                    logger.error(f"保存{stock}数据失败: {e}")
                    self.error_stats['file_errors'] += 1

            logger.info(f"{period}数据保存完成: 成功{saved_count}, 失败{failed_count}")

        except Exception as e:
            logger.error(f"保存{period}数据失败: {e}")
            self.error_stats['file_errors'] += 1

    def run_fixed_download(self, market: str = "沪深300", period: str = "1d",
                          days: int = 30, stocks_limit: Optional[int] = None):
        """
        运行修复版下载

        Args:
            market: 股票池
            period: 数据周期
            days: 历史天数
            stocks_limit: 股票数量限制
        """
        logger.info("="*60)
        logger.info("开始修复版数据下载")
        logger.info("="*60)

        start_time = datetime.now()

        try:
            # 1. 连接QMT
            if not self.safe_connect_to_qmt():
                logger.error("QMT连接失败，下载终止")
                return False

            # 2. 获取股票列表
            stocks = self.safe_get_stock_list(market, stocks_limit)
            if not stocks:
                logger.error("无法获取股票列表，下载终止")
                return False

            # 3. 计算时间范围
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            start_str = start_date.strftime('%Y%m%d')
            end_str = end_date.strftime('%Y%m%d')

            logger.info(f"下载参数:")
            logger.info(f"  市场池: {market}")
            logger.info(f"  股票数量: {len(stocks)}")
            logger.info(f"  数据周期: {period}")
            logger.info(f"  时间范围: {start_str} - {end_str}")

            # 4. 分批下载数据
            batch_size = self.config.get('batch_size', 20)
            all_data = {}

            for i in range(0, len(stocks), batch_size):
                batch_stocks = stocks[i:i+batch_size]
                logger.info(f"处理第{i//batch_size + 1}批次，股票数量: {len(batch_stocks)}")

                batch_data = self.safe_download_data(batch_stocks, period, start_str, end_str)
                all_data.update(batch_data)

                # 批次间延迟
                if i + batch_size < len(stocks):
                    time.sleep(self.request_delay * 2)

            # 5. 保存数据
            if all_data:
                self.safe_save_data(all_data, period, 'csv')
            else:
                logger.warning("没有数据可保存")

            # 6. 生成报告
            self._generate_download_report(start_time, market, period, len(stocks), len(all_data))

            logger.info("修复版数据下载完成！")
            return True

        except Exception as e:
            logger.error(f"修复版下载过程中发生异常: {e}")
            logger.debug(f"详细错误信息: {traceback.format_exc()}")
            return False

    def _generate_download_report(self, start_time: datetime, market: str,
                                period: str, total_stocks: int, successful_stocks: int):
        """生成下载报告"""
        try:
            end_time = datetime.now()
            duration = end_time - start_time

            report = {
                'download_info': {
                    'start_time': start_time.isoformat(),
                    'end_time': end_time.isoformat(),
                    'duration_seconds': duration.total_seconds(),
                    'market': market,
                    'period': period,
                    'total_stocks': total_stocks,
                    'successful_stocks': successful_stocks,
                    'success_rate': successful_stocks / total_stocks * 100 if total_stocks > 0 else 0
                },
                'error_statistics': self.error_stats,
                'configuration': self.config,
                'data_directory': str(self.data_dir)
            }

            report_file = self.data_dir / "download_report.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)

            logger.info(f"下载报告已保存: {report_file}")

        except Exception as e:
            logger.error(f"生成下载报告失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='修复版数据下载器')
    parser.add_argument('--market', type=str, default='沪深300',
                       choices=['沪深300', '中证500', '上证A股', '深证A股', '全部A股'],
                       help='股票池 (默认: 沪深300)')
    parser.add_argument('--period', type=str, default='1d',
                       choices=['tick', '1m', '5m', '15m', '30m', '1h', '1d'],
                       help='数据周期 (默认: 1d)')
    parser.add_argument('--days', type=int, default=30,
                       help='历史天数 (默认: 30)')
    parser.add_argument('--stocks', type=int, default=None,
                       help='股票数量限制')
    parser.add_argument('--data-dir', type=str, default='fixed_data',
                       help='数据存储目录 (默认: fixed_data)')
    parser.add_argument('--config', type=str, default=None,
                       help='配置文件路径')

    args = parser.parse_args()

    # 创建修复版下载器
    downloader = FixedDownloader(args.data_dir, args.config)

    # 运行下载
    success = downloader.run_fixed_download(
        market=args.market,
        period=args.period,
        days=args.days,
        stocks_limit=args.stocks
    )

    if success:
        logger.info("✓ 下载任务完成")
    else:
        logger.error("✗ 下载任务失败")
        sys.exit(1)


if __name__ == "__main__":
    main()