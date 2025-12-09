#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
下载最近1个月的Tushare数据

独立脚本，不依赖qlib模块
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import time
import logging
from typing import List

# 加载环境变量
from dotenv import load_dotenv
load_dotenv('../.env')

try:
    import tushare as ts
except ImportError:
    print("❌ 请先安装tushare: pip install tushare")
    sys.exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('monthly_download.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TushareMonthlyDownloader:
    """Tushare月度数据下载器"""

    def __init__(self, data_dir: str = "tushare_monthly_data"):
        """
        初始化下载器

        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 创建子目录
        self.instruments_dir = self.data_dir / "instruments"
        self.daily_dir = self.data_dir / "daily"
        self.financial_dir = self.data_dir / "financial"
        self.indicators_dir = self.data_dir / "indicators"

        for directory in [self.instruments_dir, self.daily_dir, self.financial_dir, self.indicators_dir]:
            directory.mkdir(exist_ok=True)

        # 初始化Tushare
        token = os.getenv('TUSHARE_TOKEN')
        if not token:
            raise ValueError("TUSHARE_TOKEN环境变量未设置")

        ts.set_token(token)
        self.pro = ts.pro_api()

        # 设置请求参数
        self.request_delay = 0.2  # 200ms间隔
        self.max_retries = 3

        logger.info(f"Tushare月度数据下载器初始化完成，数据目录: {self.data_dir}")

    def _rate_limit(self):
        """实施速率限制"""
        time.sleep(self.request_delay)

    def _make_request(self, func, *args, **kwargs):
        """发起API请求，带重试机制"""
        for attempt in range(self.max_retries):
            try:
                self._rate_limit()
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"API请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                else:
                    raise

    def download_stock_list(self):
        """下载股票列表"""
        logger.info("开始下载股票列表...")

        try:
            # 获取股票基本信息
            stock_basic = self._make_request(
                self.pro.stock_basic,
                exchange='',
                list_status='L',
                fields='ts_code,symbol,name,area,industry,list_date'
            )

            logger.info(f"✅ 获取到 {len(stock_basic)} 只股票")

            # 保存股票列表
            stocks_file = self.instruments_dir / "stock_list.json"

            stock_data = {
                'total_count': len(stock_basic),
                'stocks': stock_basic.to_dict('records'),
                'download_time': datetime.now().isoformat()
            }

            with open(stocks_file, 'w', encoding='utf-8') as f:
                json.dump(stock_data, f, ensure_ascii=False, indent=2)

            # 同时保存CSV格式便于查看
            csv_file = self.instruments_dir / "stock_list.csv"
            stock_basic.to_csv(csv_file, index=False, encoding='utf-8')

            logger.info(f"✅ 股票列表保存完成")
            return stock_basic['ts_code'].tolist()

        except Exception as e:
            logger.error(f"下载股票列表失败: {e}")
            return []

    def download_daily_data(self, stocks: List[str], start_date: str, end_date: str):
        """
        下载日线数据

        Args:
            stocks: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
        """
        logger.info(f"开始下载日线数据...")
        logger.info(f"股票数量: {len(stocks)}")
        logger.info(f"时间范围: {start_date} - {end_date}")

        successful_count = 0
        batch_size = 50

        for i in range(0, len(stocks), batch_size):
            batch_stocks = stocks[i:i + batch_size]
            batch_num = i // batch_size + 1
            total_batches = (len(stocks) + batch_size - 1) // batch_size

            logger.info(f"处理第 {batch_num}/{total_batches} 批，股票数: {len(batch_stocks)}")

            for stock in batch_stocks:
                try:
                    # 获取日线数据
                    df = self._make_request(
                        self.pro.daily,
                        ts_code=stock,
                        start_date=start_date,
                        end_date=end_date
                    )

                    if not df.empty:
                        # 转换为qlib格式
                        qlib_df = self._convert_to_qlib_format(df, stock)

                        # 保存文件
                        safe_stock_name = stock.replace('.', '_')
                        filename = f"{safe_stock_name}.csv"
                        filepath = self.daily_dir / filename

                        qlib_df.to_csv(filepath, index=False, encoding='utf-8')
                        successful_count += 1

                        if successful_count % 10 == 0:
                            logger.info(f"已下载: {successful_count}/{len(stocks)}")

                except Exception as e:
                    logger.error(f"下载 {stock} 日线数据失败: {e}")

        logger.info(f"✅ 日线数据下载完成，成功保存: {successful_count} 只股票")

    def download_financial_data(self, stocks: List[str], start_date: str, end_date: str):
        """
        下载财务数据

        Args:
            stocks: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
        """
        logger.info(f"开始下载财务指标数据...")
        logger.info(f"股票数量: {len(stocks)}")

        successful_count = 0
        batch_size = 30  # 财务数据下载较慢，减小批次大小

        for i in range(0, len(stocks), batch_size):
            batch_stocks = stocks[i:i + batch_size]
            batch_num = i // batch_size + 1
            total_batches = (len(stocks) + batch_size - 1) // batch_size

            logger.info(f"处理第 {batch_num}/{total_batches} 批财务数据，股票数: {len(batch_stocks)}")

            for stock in batch_stocks:
                try:
                    # 获取最新财务指标（使用较宽松的时间范围）
                    df = self._make_request(
                        self.pro.fina_indicator,
                        ts_code=stock,
                        start_date='20230101',  # 获取最近几年的数据
                        end_date=end_date
                    )

                    if not df.empty:
                        # 只保留最近的数据
                        df = df.sort_values('end_date', ascending=False).head(8)  # 保留最近8个季度

                        # 保存文件
                        safe_stock_name = stock.replace('.', '_')
                        filename = f"{safe_stock_name}_financial.csv"
                        filepath = self.financial_dir / filename

                        df.to_csv(filepath, index=False, encoding='utf-8')
                        successful_count += 1

                        if successful_count % 5 == 0:
                            logger.info(f"已下载财务数据: {successful_count}/{len(stocks)}")

                except Exception as e:
                    logger.error(f"下载 {stock} 财务数据失败: {e}")

        logger.info(f"✅ 财务数据下载完成，成功保存: {successful_count} 只股票")

    def download_basic_indicators(self, stocks: List[str]):
        """
        下载基础技术指标

        Args:
            stocks: 股票代码列表
        """
        logger.info(f"开始计算基础技术指标...")
        logger.info(f"股票数量: {len(stocks)}")

        successful_count = 0

        # 计算日期范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=60)  # 获取60天数据用于计算指标

        start_str = start_date.strftime('%Y%m%d')
        end_str = end_date.strftime('%Y%m%d')

        for stock in stocks:
            try:
                # 获取日线数据
                df = self._make_request(
                    self.pro.daily,
                    ts_code=stock,
                    start_date=start_str,
                    end_date=end_str
                )

                if len(df) >= 20:  # 至少需要20天数据计算指标
                    # 计算技术指标
                    df = self._calculate_indicators(df)

                    # 只保存最近的数据
                    df = df.tail(30)  # 保存最近30天

                    # 保存文件
                    safe_stock_name = stock.replace('.', '_')
                    filename = f"{safe_stock_name}_indicators.csv"
                    filepath = self.indicators_dir / filename

                    df.to_csv(filepath, index=False, encoding='utf-8')
                    successful_count += 1

                    if successful_count % 20 == 0:
                        logger.info(f"已计算指标: {successful_count}/{len(stocks)}")

            except Exception as e:
                logger.error(f"计算 {stock} 技术指标失败: {e}")

        logger.info(f"✅ 技术指标计算完成，成功保存: {successful_count} 只股票")

    def _calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算技术指标

        Args:
            df: 日线数据

        Returns:
            包含技术指标的数据
        """
        df = df.sort_values('trade_date')
        df = df.reset_index(drop=True)

        # 移动平均线
        df['ma5'] = df['close'].rolling(window=5).mean()
        df['ma10'] = df['close'].rolling(window=10).mean()
        df['ma20'] = df['close'].rolling(window=20).mean()

        # RSI
        df['rsi'] = self._calculate_rsi(df['close'])

        # MACD
        macd_data = self._calculate_macd(df['close'])
        df = pd.concat([df, macd_data], axis=1)

        # 布林带
        bb_data = self._calculate_bollinger_bands(df['close'])
        df = pd.concat([df, bb_data], axis=1)

        return df

    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """计算RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def _calculate_macd(self, prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
        """计算MACD"""
        exp1 = prices.ewm(span=fast).mean()
        exp2 = prices.ewm(span=slow).mean()
        macd = exp1 - exp2
        signal_line = macd.ewm(span=signal).mean()
        histogram = macd - signal_line

        return pd.DataFrame({
            'macd': macd,
            'macd_signal': signal_line,
            'macd_histogram': histogram
        })

    def _calculate_bollinger_bands(self, prices: pd.Series, period: int = 20, std_dev: float = 2.0) -> pd.DataFrame:
        """计算布林带"""
        middle = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)

        return pd.DataFrame({
            'bb_upper': upper,
            'bb_middle': middle,
            'bb_lower': lower,
            'bb_width': (upper - lower) / middle
        })

    def _convert_to_qlib_format(self, df: pd.DataFrame, stock: str) -> pd.DataFrame:
        """
        转换为qlib标准格式

        Args:
            df: 原始数据
            stock: 股票代码

        Returns:
            qlib格式数据
        """
        qlib_df = pd.DataFrame({
            'date': pd.to_datetime(df['trade_date'], format='%Y%m%d'),
            'instrument': stock,
            'open': df['open'],
            'high': df['high'],
            'low': df['low'],
            'close': df['close'],
            'volume': df['vol'],
            'amount': df.get('amount', 0)
        })

        # 确保数据完整性
        qlib_df = qlib_df.dropna(subset=['date', 'close'])
        qlib_df = qlib_df.reset_index(drop=True)

        return qlib_df

    def generate_report(self):
        """生成下载报告"""
        try:
            report = {
                'download_info': {
                    'download_time': datetime.now().isoformat(),
                    'data_source': 'Tushare Pro',
                    'data_period': '最近1个月',
                    'description': '包含日线数据、财务指标和技术指标'
                },
                'directory_structure': {
                    'data_dir': str(self.data_dir),
                    'instruments_dir': str(self.instruments_dir),
                    'daily_dir': str(self.daily_dir),
                    'financial_dir': str(self.financial_dir),
                    'indicators_dir': str(self.indicators_dir)
                },
                'statistics': self._get_statistics()
            }

            report_file = self.data_dir / "download_report.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)

            logger.info(f"下载报告已保存: {report_file}")

        except Exception as e:
            logger.error(f"生成下载报告失败: {e}")

    def _get_statistics(self) -> dict:
        """获取下载统计信息"""
        stats = {}

        # 统计日线数据
        daily_files = list(self.daily_dir.glob("*.csv"))
        stats['daily_files_count'] = len(daily_files)

        # 统计财务数据
        financial_files = list(self.financial_dir.glob("*_financial.csv"))
        stats['financial_files_count'] = len(financial_files)

        # 统计技术指标
        indicator_files = list(self.indicators_dir.glob("*_indicators.csv"))
        stats['indicator_files_count'] = len(indicator_files)

        return stats


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("Tushare最近1个月数据下载")
    logger.info("=" * 80)

    # 创建下载器
    downloader = TushareMonthlyDownloader()

    try:
        # 计算日期范围（最近1个月）
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)

        start_str = start_date.strftime('%Y%m%d')
        end_str = end_date.strftime('%Y%m%d')

        logger.info(f"数据时间范围: {start_str} - {end_str}")

        # 1. 下载股票列表
        logger.info("\n步骤1: 下载股票列表")
        stocks = downloader.download_stock_list()

        if not stocks:
            logger.error("❌ 未获取到股票列表，无法继续")
            return

        # 限制股票数量以节省时间和积分
        max_stocks = 200  # 可以根据需要调整
        if len(stocks) > max_stocks:
            stocks = stocks[:max_stocks]
            logger.info(f"限制股票数量为: {max_stocks}")

        # 2. 下载日线数据
        logger.info(f"\n步骤2: 下载日线数据 ({len(stocks)}只股票)")
        downloader.download_daily_data(stocks, start_str, end_str)

        # 3. 下载财务数据
        logger.info(f"\n步骤3: 下载财务数据 ({len(stocks)}只股票)")
        downloader.download_financial_data(stocks, start_str, end_str)

        # 4. 计算技术指标
        logger.info(f"\n步骤4: 计算技术指标 ({len(stocks)}只股票)")
        downloader.download_basic_indicators(stocks)

        # 5. 生成报告
        logger.info("\n步骤5: 生成下载报告")
        downloader.generate_report()

        logger.info("\n🎉 最近1个月数据下载完成！")
        logger.info(f"数据保存目录: {downloader.data_dir}")

    except Exception as e:
        logger.error(f"数据下载过程失败: {e}")
        raise


if __name__ == "__main__":
    main()