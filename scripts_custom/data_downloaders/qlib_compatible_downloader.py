#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
qlib兼容数据下载器

基于QMT接口下载符合qlib标准格式的A股历史数据，支持tick、分钟级和日线数据。
按照指定时间范围下载：
- Tick数据：6个月
- 1分钟数据：3年
- 5分钟数据：3年
- 日线数据：2019年后

作者: Claude Code Assistant
创建时间: 2024-12-09
"""

import os
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Union
import argparse
import logging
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
        logging.FileHandler('qlib_data/download.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class QlibCompatibleDownloader:
    """qlib兼容数据下载器"""

    def __init__(self, data_dir: str = "qlib_data", config_file: str = "qlib_download_config.json"):
        """
        初始化下载器

        Args:
            data_dir: 数据存储目录
            config_file: 配置文件路径
        """
        self.data_dir = Path(data_dir)
        self.config_file = config_file
        self.config = self._load_config()

        # 创建必要的目录结构
        self._create_directories()

        # 时间范围配置
        self.time_ranges = {
            'tick': {
                'start_date': self.config.get('download_time_ranges', {}).get('tick', {}).get('start_date', '20240601'),
                'end_date': self.config.get('download_time_ranges', {}).get('tick', {}).get('end_date', '20241209'),
                'description': 'Tick数据（最近6个月）'
            },
            '1m': {
                'start_date': self.config.get('download_time_ranges', {}).get('1m', {}).get('start_date', '20211209'),
                'end_date': self.config.get('download_time_ranges', {}).get('1m', {}).get('end_date', '20241209'),
                'description': '1分钟数据（最近3年）'
            },
            '5m': {
                'start_date': self.config.get('download_time_ranges', {}).get('5m', {}).get('start_date', '20211209'),
                'end_date': self.config.get('download_time_ranges', {}).get('5m', {}).get('end_date', '20241209'),
                'description': '5分钟数据（最近3年）'
            },
            '1d': {
                'start_date': self.config.get('download_time_ranges', {}).get('1d', {}).get('start_date', '20190101'),
                'end_date': self.config.get('download_time_ranges', {}).get('1d', {}).get('end_date', '20241209'),
                'description': '日线数据（2019年后）'
            }
        }

        logger.info(f"Qlib兼容数据下载器初始化完成，数据目录: {self.data_dir}")

    def _load_config(self) -> Dict:
        """加载配置文件"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                # 使用默认配置
                return self._get_default_config()
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return self._get_default_config()

    def _get_default_config(self) -> Dict:
        """获取默认配置"""
        return {
            "download_time_ranges": {
                "tick": {
                    "start_date": "20240601",
                    "end_date": "20241209",
                    "description": "Tick数据（最近6个月）"
                },
                "1m": {
                    "start_date": "20211209",
                    "end_date": "20241209",
                    "description": "1分钟数据（最近3年）"
                },
                "5m": {
                    "start_date": "20211209",
                    "end_date": "20241209",
                    "description": "5分钟数据（最近3年）"
                },
                "1d": {
                    "start_date": "20190101",
                    "end_date": "20241209",
                    "description": "日线数据（2019年后）"
                }
            },
            "stock_pools": {
                "csi300": "沪深300",
                "csi500": "中证500",
                "all": "全部A股"
            },
            "batch_size": 50,
            "retry_times": 3,
            "download_delay": 0.5
        }

    def _create_directories(self):
        """创建qlib标准目录结构"""
        directories = [
            self.data_dir,
            self.data_dir / "instruments",
            self.data_dir / "calendars",
            self.data_dir / "features" / "daily",
            self.data_dir / "features" / "1min",
            self.data_dir / "features" / "5min",
            self.data_dir / "features" / "tick",
            self.data_dir / "format_examples"
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.debug(f"确保目录存在: {directory}")

    def get_stock_list(self, market: str = "csi300", limit: Optional[int] = None) -> List[str]:
        """
        获取股票列表

        Args:
            market: 股票池类型 (csi300/csi500/all/上证A股/深证A股/沪深A股)
            limit: 股票数量限制

        Returns:
            股票代码列表
        """
        try:
            if market == "csi300":
                stocks = xtdata.get_stock_list_in_sector("沪深300")
            elif market == "csi500":
                stocks = xtdata.get_stock_list_in_sector("中证500")
            elif market == "上证A股":
                stocks = xtdata.get_stock_list_in_sector("上证A股")
            elif market == "深证A股":
                stocks = xtdata.get_stock_list_in_sector("深证A股")
            elif market == "沪深A股":
                stocks = xtdata.get_stock_list_in_sector("沪深A股")
            elif market == "all":
                # 获取全部A股
                stocks = []
                sh_stocks = xtdata.get_stock_list_in_sector("上证A股")
                sz_stocks = xtdata.get_stock_list_in_sector("深证A股")
                if sh_stocks:
                    stocks.extend(sh_stocks)
                if sz_stocks:
                    stocks.extend(sz_stocks)
            else:
                raise ValueError(f"不支持的股票池类型: {market}")

            if not stocks:
                logger.warning(f"未获取到{market}股票列表")
                return []

            # 应用数量限制
            if limit and len(stocks) > limit:
                stocks = stocks[:limit]

            logger.info(f"获取{market}股票列表成功，共{len(stocks)}只股票")
            return stocks

        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            return []

    def download_market_data(self, stocks: List[str], period: str, start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
        """
        下载市场数据

        Args:
            stocks: 股票代码列表
            period: 数据周期
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            股票数据字典 {股票代码: DataFrame}
        """
        stock_data = {}

        logger.info(f"开始下载{period}数据，时间范围: {start_date} - {end_date}")

        for i, stock in enumerate(stocks):
            try:
                logger.debug(f"正在下载 {stock} {period}数据 ({i+1}/{len(stocks)})")

                # 下载数据
                if period == 'tick':
                    data = xtdata.get_market_data(stock_list=[stock], period='tick',
                                                start_time=start_date, end_time=end_date)
                else:
                    data = xtdata.get_market_data(stock_list=[stock], period=period,
                                                start_time=start_date, end_time=end_date)

                if data and stock in data and data[stock] is not None:
                    df = data[stock]
                    if not df.empty:
                        stock_data[stock] = df
                        logger.debug(f"{stock} {period}数据下载成功，数据量: {len(df)}")
                    else:
                        logger.warning(f"{stock} {period}数据为空")
                else:
                    logger.warning(f"{stock} {period}数据获取失败")

                # 添加延迟避免请求过频
                if i % 10 == 9:
                    import time
                    time.sleep(0.5)

            except Exception as e:
                logger.error(f"下载{stock} {period}数据失败: {e}")
                continue

        logger.info(f"{period}数据下载完成，成功下载{len(stock_data)}只股票数据")
        return stock_data

    def convert_qmt_to_qlib_format(self, qmt_data: Dict[str, pd.DataFrame], period: str) -> Dict[str, pd.DataFrame]:
        """
        将QMT数据转换为qlib标准格式

        Args:
            qmt_data: QMT原始数据
            period: 数据周期

        Returns:
            qlib格式数据
        """
        qlib_data = {}

        for stock, df in qmt_data.items():
            try:
                if df.empty:
                    continue

                # 创建qlib标准格式的DataFrame
                if period == 'tick':
                    # Tick数据格式: date, price, volume, amount, instrument
                    qlib_df = pd.DataFrame({
                        'date': df.index,
                        'price': df['close'] if 'close' in df.columns else df.iloc[:, 0],
                        'volume': df['volume'] if 'volume' in df.columns else 0,
                        'amount': df['amount'] if 'amount' in df.columns else 0,
                        'instrument': stock
                    })
                else:
                    # K线数据格式: date, open, high, low, close, volume, instrument
                    required_columns = ['open', 'high', 'low', 'close', 'volume']
                    available_columns = {}

                    for col in required_columns:
                        if col in df.columns:
                            available_columns[col] = df[col]
                        else:
                            # 如果缺少列，用close填充
                            available_columns[col] = df['close'] if 'close' in df.columns else df.iloc[:, 0]

                    qlib_df = pd.DataFrame({
                        'date': df.index,
                        'open': available_columns['open'],
                        'high': available_columns['high'],
                        'low': available_columns['low'],
                        'close': available_columns['close'],
                        'volume': available_columns['volume'],
                        'instrument': stock
                    })

                # 确保date格式正确
                qlib_df['date'] = pd.to_datetime(qlib_df['date'])

                # 重置索引
                qlib_df = qlib_df.reset_index(drop=True)

                qlib_data[stock] = qlib_df

            except Exception as e:
                logger.error(f"转换{stock} {period}数据格式失败: {e}")
                continue

        return qlib_data

    def save_qlib_data(self, qlib_data: Dict[str, pd.DataFrame], period: str):
        """
        保存qlib格式数据到文件

        Args:
            qlib_data: qlib格式数据
            period: 数据周期
        """
        if not qlib_data:
            logger.warning(f"没有{period}数据可保存")
            return

        period_dir = {
            '1d': 'daily',
            '1m': '1min',
            '5m': '5min',
            'tick': 'tick'
        }

        save_dir = self.data_dir / "features" / period_dir.get(period, period)
        save_dir.mkdir(parents=True, exist_ok=True)

        saved_count = 0

        for stock, df in qlib_data.items():
            try:
                # 构造文件名
                safe_stock_name = stock.replace('.', '_')
                filename = f"{safe_stock_name}.csv"
                filepath = save_dir / filename

                # 保存为CSV文件（qlib标准格式：index=False, 日期字段为date）
                df.to_csv(filepath, index=False, encoding='utf-8')
                saved_count += 1

                logger.debug(f"保存{stock} {period}数据到: {filepath}")

            except Exception as e:
                logger.error(f"保存{stock} {period}数据失败: {e}")
                continue

        logger.info(f"{period}数据保存完成，成功保存{saved_count}个文件到: {save_dir}")

    def save_instruments_list(self, stocks: List[str]):
        """保存股票列表信息"""
        try:
            instruments_file = self.data_dir / "instruments" / "all_stocks.json"

            instruments_data = []
            for stock in stocks:
                # 提取交易所信息
                exchange = 'SH' if stock.endswith('.SH') else 'SZ'
                symbol = stock.split('.')[0]

                instruments_data.append({
                    'instrument': stock,
                    'symbol': symbol,
                    'exchange': exchange,
                    'name': stock,  # QMT不直接提供股票名称
                    'sector': 'A-share',
                    'market': exchange.lower()
                })

            with open(instruments_file, 'w', encoding='utf-8') as f:
                json.dump(instruments_data, f, ensure_ascii=False, indent=2)

            logger.info(f"股票列表保存完成: {instruments_file}")

        except Exception as e:
            logger.error(f"保存股票列表失败: {e}")

    def download_data(self, market: str = "csi300", period: str = "all", stocks_limit: Optional[int] = None):
        """
        下载数据主函数

        Args:
            market: 股票池 (csi300/csi500/all)
            period: 数据周期 (tick/1m/5m/1d/all)
            stocks_limit: 股票数量限制
        """
        logger.info(f"开始下载数据 - 市场池: {market}, 周期: {period}")

        # 获取股票列表
        stocks = self.get_stock_list(market, stocks_limit)
        if not stocks:
            logger.error("未获取到股票列表，下载失败")
            return

        # 保存股票列表
        self.save_instruments_list(stocks)

        # 确定要下载的周期
        periods_to_download = []
        if period == "all":
            periods_to_download = ['1d', '1m', '5m', 'tick']
        else:
            periods_to_download = [period]

        # 下载各周期数据
        download_stats = {}

        for period in periods_to_download:
            if period not in self.time_ranges:
                logger.warning(f"不支持的数据周期: {period}")
                continue

            time_range = self.time_ranges[period]
            logger.info(f"开始下载{time_range['description']}: {time_range['start_date']} - {time_range['end_date']}")

            # 分批下载
            batch_size = self.config.get('batch_size', 50)
            total_downloaded = 0

            for i in range(0, len(stocks), batch_size):
                batch_stocks = stocks[i:i+batch_size]

                logger.info(f"下载第{i//batch_size + 1}批次，股票数量: {len(batch_stocks)}")

                # 下载QMT数据
                qmt_data = self.download_market_data(
                    batch_stocks, period,
                    time_range['start_date'], time_range['end_date']
                )

                # 转换为qlib格式
                qlib_data = self.convert_qmt_to_qlib_format(qmt_data, period)

                # 保存数据
                self.save_qlib_data(qlib_data, period)

                total_downloaded += len(qlib_data)

                # 批次间延迟
                if i + batch_size < len(stocks):
                    import time
                    time.sleep(self.config.get('download_delay', 0.5))

            download_stats[period] = {
                'time_range': f"{time_range['start_date']} - {time_range['end_date']}",
                'description': time_range['description'],
                'downloaded_stocks': total_downloaded
            }

        # 保存下载报告
        self._save_download_report(market, period, download_stats, len(stocks))

        logger.info("数据下载任务完成！")

    def _save_download_report(self, market: str, period: str, stats: Dict, total_stocks: int):
        """保存下载报告"""
        try:
            report = {
                'download_time': datetime.now().isoformat(),
                'market': market,
                'period': period,
                'total_stocks': total_stocks,
                'download_stats': stats,
                'data_directory': str(self.data_dir),
                'config_file': self.config_file
            }

            report_file = self.data_dir / "download_report.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)

            logger.info(f"下载报告保存完成: {report_file}")

        except Exception as e:
            logger.error(f"保存下载报告失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='qlib兼容数据下载器')
    parser.add_argument('--market', type=str, default='csi300',
                       choices=['csi300', 'csi500', 'all', '上证A股', '深证A股', '沪深A股'],
                       help='股票池选择 (默认: csi300)')
    parser.add_argument('--period', type=str, default='all',
                       choices=['tick', '1m', '5m', '1d', 'all'],
                       help='数据周期 (默认: all)')
    parser.add_argument('--stocks', type=int, default=None,
                       help='股票数量限制')
    parser.add_argument('--data-dir', type=str, default='qlib_data',
                       help='数据存储目录 (默认: qlib_data)')
    parser.add_argument('--config', type=str, default='qlib_download_config.json',
                       help='配置文件路径 (默认: qlib_download_config.json)')

    args = parser.parse_args()

    # 创建下载器
    downloader = QlibCompatibleDownloader(args.data_dir, args.config)

    # 开始下载
    downloader.download_data(args.market, args.period, args.stocks)


if __name__ == "__main__":
    main()