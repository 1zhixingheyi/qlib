#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare数据下载脚本

用于批量下载Tushare数据并保存为qlib兼容格式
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
from pathlib import Path

# 添加qlib路径
sys.path.append(str(Path(__file__).parent.parent))

try:
    from qlib.contrib.tushare import TushareDataProvider, TushareFinDataProvider, TushareIndicatorProvider
except ImportError as e:
    print(f"错误：无法导入Tushare模块: {e}")
    print("请确保qlib已正确安装并配置")
    sys.exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tushare_downloader.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TushareDataDownloader:
    """Tushare数据下载器"""

    def __init__(self, data_dir: str = "tushare_qlib_data"):
        """
        初始化下载器

        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 创建子目录
        self.instruments_dir = self.data_dir / "instruments"
        self.features_dir = self.data_dir / "features"
        self.calendars_dir = self.data_dir / "calendars"

        for directory in [self.instruments_dir, self.features_dir, self.calendars_dir]:
            directory.mkdir(exist_ok=True)

        # 创建周期目录
        for freq in ['daily', 'weekly', 'monthly']:
            (self.features_dir / freq).mkdir(exist_ok=True)

        # 初始化提供者
        self.market_provider = TushareDataProvider()
        self.fin_provider = TushareFinDataProvider()
        self.indicator_provider = TushareIndicatorProvider()

        logger.info(f"Tushare数据下载器初始化完成，数据目录: {self.data_dir}")

    def download_stock_list(self, markets: List[str] = None):
        """
        下载股票列表

        Args:
            markets: 市场列表，如 ['SSE', 'SZSE']
        """
        logger.info("开始下载股票列表...")

        if markets is None:
            markets = ['SSE', 'SZSE']

        all_stocks = []
        market_info = {}

        for market in markets:
            try:
                logger.info(f"获取 {market} 市场股票列表...")
                stocks = self.market_provider.get_stock_list(market)
                logger.info(f"✅ {market} 市场股票: {len(stocks)} 只")

                all_stocks.extend(stocks)
                market_info[market] = {
                    'count': len(stocks),
                    'stocks': stocks[:10]  # 只保存前10只作为示例
                }

            except Exception as e:
                logger.error(f"获取 {market} 市场股票列表失败: {e}")

        # 保存股票列表
        instruments_file = self.instruments_dir / "all_stocks.json"

        instruments_data = {
            'total_count': len(all_stocks),
            'markets': market_info,
            'stocks': all_stocks,
            'download_time': datetime.now().isoformat()
        }

        with open(instruments_file, 'w', encoding='utf-8') as f:
            json.dump(instruments_data, f, ensure_ascii=False, indent=2)

        logger.info(f"✅ 股票列表保存完成，共 {len(all_stocks)} 只股票")
        return all_stocks

    def download_market_data(self,
                             stocks: List[str],
                             frequencies: List[str] = None,
                             start_date: str = None,
                             end_date: str = None,
                             batch_size: int = 50):
        """
        下载行情数据

        Args:
            stocks: 股票代码列表
            frequencies: 数据频率列表
            start_date: 开始日期
            end_date: 结束日期
            batch_size: 批量大小
        """
        if frequencies is None:
            frequencies = ['1d']

        if start_date is None:
            # 默认下载最近一年的数据
            end_date = datetime.now()
            start_date = end_date - timedelta(days=365)

        start_str = start_date.strftime('%Y%m%d') if isinstance(start_date, datetime) else start_date
        end_str = end_date.strftime('%Y%m%d') if isinstance(end_date, datetime) else end_date

        logger.info(f"开始下载行情数据...")
        logger.info(f"股票数量: {len(stocks)}")
        logger.info(f"数据频率: {frequencies}")
        logger.info(f"时间范围: {start_str} - {end_str}")

        for freq in frequencies:
            logger.info(f"\n下载 {freq} 数据...")

            freq_mapping = {
                '1d': 'daily',
                '1w': 'weekly',
                '1m': 'monthly'
            }

            output_dir = self.features_dir / freq_mapping.get(freq, freq)

            # 分批下载
            total_batches = (len(stocks) + batch_size - 1) // batch_size
            successful_downloads = 0

            for i in range(0, len(stocks), batch_size):
                batch_stocks = stocks[i:i + batch_size]
                batch_num = i // batch_size + 1

                logger.info(f"处理第 {batch_num}/{total_batches} 批，股票数: {len(batch_stocks)}")

                try:
                    # 获取市场数据
                    market_data = self.market_provider.get_market_data(
                        instruments=batch_stocks,
                        frequency=freq,
                        start_time=start_str,
                        end_time=end_str
                    )

                    # 保存数据
                    batch_saved = self._save_market_data(market_data, output_dir, freq)
                    successful_downloads += batch_saved

                    # 短暂休息避免API限制
                    time.sleep(0.5)

                except Exception as e:
                    logger.error(f"第 {batch_num} 批下载失败: {e}")

            logger.info(f"✅ {freq} 数据下载完成，成功保存: {successful_downloads} 只股票")

    def download_financial_data(self,
                               stocks: List[str],
                               start_date: str = None,
                               end_date: str = None,
                               batch_size: int = 50):
        """
        下载财务数据

        Args:
            stocks: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            batch_size: 批量大小
        """
        if start_date is None:
            # 默认下载最近2年的财务数据
            end_date = datetime.now()
            start_date = end_date - timedelta(days=730)

        start_str = start_date.strftime('%Y%m%d') if isinstance(start_date, datetime) else start_date
        end_str = end_date.strftime('%Y%m%d') if isinstance(end_date, datetime) else end_date

        logger.info(f"\n开始下载财务数据...")
        logger.info(f"股票数量: {len(stocks)}")
        logger.info(f"时间范围: {start_str} - {end_str}")

        # 创建财务数据目录
        fin_dir = self.features_dir / "financial"
        fin_dir.mkdir(exist_ok=True)

        # 分批下载
        total_batches = (len(stocks) + batch_size - 1) // batch_size

        for i in range(0, len(stocks), batch_size):
            batch_stocks = stocks[i:i + batch_size]
            batch_num = i // batch_size + 1

            logger.info(f"处理第 {batch_num}/{total_batches} 批，股票数: {len(batch_stocks)}")

            try:
                # 获取财务指标数据
                fin_data = self.fin_provider.get_comprehensive_fina_data(
                    batch_stocks, periods=4
                )

                # 保存数据
                batch_saved = self._save_financial_data(fin_data, fin_dir)

                # 短暂休息
                time.sleep(1.0)

            except Exception as e:
                logger.error(f"第 {batch_num} 批财务数据下载失败: {e}")

    def download_technical_indicators(self,
                                     stocks: List[str],
                                     start_date: str = None,
                                     end_date: str = None,
                                     batch_size: int = 50):
        """
        下载技术指标数据

        Args:
            stocks: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            batch_size: 批量大小
        """
        if start_date is None:
            # 默认下载最近60天的技术指标
            end_date = datetime.now()
            start_date = end_date - timedelta(days=60)

        start_str = start_date.strftime('%Y%m%d') if isinstance(start_date, datetime) else start_date
        end_str = end_date.strftime('%Y%m%d') if isinstance(end_date, datetime) else end_date

        logger.info(f"\n开始下载技术指标数据...")
        logger.info(f"股票数量: {len(stocks)}")
        logger.info(f"时间范围: {start_str} - {end_str}")

        # 创建技术指标目录
        indicator_dir = self.features_dir / "indicators"
        indicator_dir.mkdir(exist_ok=True)

        # 分批下载
        total_batches = (len(stocks) + batch_size - 1) // batch_size

        for i in range(0, len(stocks), batch_size):
            batch_stocks = stocks[i:i + batch_size]
            batch_num = i // batch_size + 1

            logger.info(f"处理第 {batch_num}/{total_batches} 批，股票数: {len(batch_stocks)}")

            try:
                # 获取技术指标
                indicator_data = self.indicator_provider.get_all_technical_signals(
                    batch_stocks, start_str, end_str
                )

                # 保存数据
                batch_saved = self._save_indicator_data(indicator_data, indicator_dir)

                # 短暂休息
                time.sleep(0.5)

            except Exception as e:
                logger.error(f"第 {batch_num} 批技术指标下载失败: {e}")

    def download_trading_calendar(self):
        """下载交易日历"""
        logger.info("开始下载交易日历...")

        try:
            # 获取最近一年的交易日历
            end_date = datetime.now()
            start_date = end_date - timedelta(days=365)

            start_str = start_date.strftime('%Y%m%d')
            end_str = end_date.strftime('%Y%m%d')

            # 获取交易日历
            trading_days = self.market_provider.get_trading_days('SSE', start_str, end_str)

            if trading_days:
                # 保存交易日历
                calendar_file = self.calendars_dir / "trading_days_sse.json"

                calendar_data = {
                    'exchange': 'SSE',
                    'start_date': start_str,
                    'end_date': end_str,
                    'trading_days': trading_days,
                    'count': len(trading_days),
                    'download_time': datetime.now().isoformat()
                }

                with open(calendar_file, 'w', encoding='utf-8') as f:
                    json.dump(calendar_data, f, ensure_ascii=False, indent=2)

                logger.info(f"✅ 交易日历下载完成，共 {len(trading_days)} 个交易日")

        except Exception as e:
            logger.error(f"下载交易日历失败: {e}")

    def _save_market_data(self, data: Dict[str, pd.DataFrame], output_dir: Path, frequency: str) -> int:
        """
        保存市场数据

        Args:
            data: 市场数据字典
            output_dir: 输出目录
            frequency: 数据频率

        Returns:
            保存的文件数量
        """
        saved_count = 0

        for stock, df in data.items():
            try:
                if df.empty:
                    continue

                # 转换为qlib标准格式
                qlib_df = self._convert_to_qlib_format(df, stock, frequency)

                # 构造文件名
                safe_stock_name = stock.replace('.', '_')
                filename = f"{safe_stock_name}.csv"
                filepath = output_dir / filename

                # 保存文件
                qlib_df.to_csv(filepath, index=False, encoding='utf-8')
                saved_count += 1

            except Exception as e:
                logger.error(f"保存 {stock} 数据失败: {e}")

        return saved_count

    def _save_financial_data(self, data: Dict[str, pd.DataFrame], output_dir: Path) -> int:
        """保存财务数据"""
        saved_count = 0

        for stock, df in data.items():
            try:
                if df.empty:
                    continue

                # 构造文件名
                safe_stock_name = stock.replace('.', '_')
                filename = f"{safe_stock_name}_financial.csv"
                filepath = output_dir / filename

                # 保存文件
                df.to_csv(filepath, encoding='utf-8')
                saved_count += 1

            except Exception as e:
                logger.error(f"保存 {stock} 财务数据失败: {e}")

        return saved_count

    def _save_indicator_data(self, data: Dict[str, pd.DataFrame], output_dir: Path) -> int:
        """保存技术指标数据"""
        saved_count = 0

        for stock, df in data.items():
            try:
                if df.empty:
                    continue

                # 构造文件名
                safe_stock_name = stock.replace('.', '_')
                filename = f"{safe_stock_name}_indicators.csv"
                filepath = output_dir / filename

                # 保存文件
                df.to_csv(filepath, encoding='utf-8')
                saved_count += 1

            except Exception as e:
                logger.error(f"保存 {stock} 技术指标失败: {e}")

        return saved_count

    def _convert_to_qlib_format(self, df: pd.DataFrame, stock: str, frequency: str) -> pd.DataFrame:
        """
        转换为qlib标准格式

        Args:
            df: 原始数据
            stock: 股票代码
            frequency: 数据频率

        Returns:
            qlib格式数据
        """
        # 确保有必要的列
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        available_columns = [col for col in required_columns if col in df.columns]

        if not available_columns:
            raise ValueError(f"数据中缺少必要的价格列: {df.columns}")

        # 构造qlib格式DataFrame
        qlib_df = pd.DataFrame({
            'date': df.index,
            'instrument': stock,
            'open': df['open'] if 'open' in df.columns else df['close'],
            'high': df['high'] if 'high' in df.columns else df['close'],
            'low': df['low'] if 'low' in df.columns else df['close'],
            'close': df['close'],
            'volume': df.get('volume', 0),
            'amount': df.get('amount', 0)
        })

        # 确保数据完整性
        qlib_df = qlib_df.dropna(subset=['date', 'close'])
        qlib_df = qlib_df.reset_index(drop=True)

        return qlib_df

    def generate_download_report(self):
        """生成下载报告"""
        try:
            report = {
                'download_info': {
                    'download_time': datetime.now().isoformat(),
                    'data_source': 'Tushare Pro',
                    'data_format': 'qlib_standard',
                    'api_version': 'tushare-python'
                },
                'directory_structure': {
                    'data_dir': str(self.data_dir),
                    'instruments_dir': str(self.instruments_dir),
                    'features_dir': str(self.features_dir),
                    'calendars_dir': str(self.calendars_dir)
                },
                'configuration': {
                    'market_provider': 'TushareDataProvider',
                    'financial_provider': 'TushareFinDataProvider',
                    'indicator_provider': 'TushareIndicatorProvider'
                }
            }

            report_file = self.data_dir / "download_report.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)

            logger.info(f"下载报告已保存: {report_file}")

        except Exception as e:
            logger.error(f"生成下载报告失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Tushare数据下载器')
    parser.add_argument('--data-dir', type=str, default='tushare_qlib_data',
                       help='数据存储目录 (默认: tushare_qlib_data)')
    parser.add_argument('--stocks', type=int, default=None,
                       help='股票数量限制 (默认: 无限制)')
    parser.add_argument('--frequencies', type=str, nargs='+',
                       default=['1d'],
                       choices=['1d', '1w', '1m'],
                       help='数据频率 (默认: 1d)')
    parser.add_argument('--start-date', type=str,
                       help='开始日期 (YYYYMMDD)')
    parser.add_argument('--end-date', type=str,
                       help='结束日期 (YYYYMMDD)')
    parser.add_argument('--batch-size', type=int, default=50,
                       help='批量大小 (默认: 50)')
    parser.add_argument('--download', type=str, nargs='+',
                       default=['stocks', 'market', 'financial'],
                       choices=['stocks', 'market', 'financial', 'indicators', 'calendar'],
                       help='下载内容 (默认: stocks market financial)')

    args = parser.parse_args()

    # 创建下载器
    downloader = TushareDataDownloader(args.data_dir)

    logger.info("=" * 80)
    logger.info("Tushare数据下载器")
    logger.info("=" * 80)

    try:
        # 1. 下载股票列表
        if 'stocks' in args.download:
            stocks = downloader.download_stock_list()
        else:
            # 加载已有股票列表
            instruments_file = downloader.instruments_dir / "all_stocks.json"
            if instruments_file.exists():
                with open(instruments_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    stocks = data['stocks']
                logger.info(f"加载已有股票列表: {len(stocks)} 只")
            else:
                logger.error("未找到股票列表，请先下载股票列表")
                return

        # 应用股票数量限制
        if args.stocks and len(stocks) > args.stocks:
            stocks = stocks[:args.stocks]
            logger.info(f"限制股票数量: {len(stocks)}")

        # 2. 下载行情数据
        if 'market' in args.download:
            downloader.download_market_data(
                stocks=stocks,
                frequencies=args.frequencies,
                start_date=args.start_date,
                end_date=args.end_date,
                batch_size=args.batch_size
            )

        # 3. 下载财务数据
        if 'financial' in args.download:
            downloader.download_financial_data(
                stocks=stocks,
                start_date=args.start_date,
                end_date=args.end_date,
                batch_size=args.batch_size
            )

        # 4. 下载技术指标
        if 'indicators' in args.download:
            downloader.download_technical_indicators(
                stocks=stocks,
                start_date=args.start_date,
                end_date=args.end_date,
                batch_size=args.batch_size
            )

        # 5. 下载交易日历
        if 'calendar' in args.download:
            downloader.download_trading_calendar()

        # 6. 生成报告
        downloader.generate_download_report()

        logger.info("🎉 数据下载任务完成！")

    except Exception as e:
        logger.error(f"数据下载过程失败: {e}")
        raise


if __name__ == "__main__":
    main()