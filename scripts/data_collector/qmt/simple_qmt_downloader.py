#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT数据下载简化示例

直接使用QMT API下载多频率股票数据
支持tick、1分钟、5分钟、15分钟数据
"""

import sys
import time
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from tqdm import tqdm
from typing import List, Dict, Optional
import threading

try:
    from xtquant import xtdata, xtconstant
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False
    print("❌ QMT xtquant module not found. Please install QMT first.")

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent))


class SimpleQMTDownloader:
    """简化版QMT数据下载器"""

    def __init__(self, qmt_path: str = None, session_id: int = 0):
        """
        初始化下载器

        Parameters
        ----------
        qmt_path : str, optional
            QMT安装路径
        session_id : int, default 0
            QMT会话ID
        """
        if not QMT_AVAILABLE:
            raise ImportError("QMT is not available")

        self.qmt_path = qmt_path
        self.session_id = session_id
        self.connected = False

        # 支持的频率
        self.frequencies = {
            'tick': 'tick',
            '1m': '1m',
            '5m': '5m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '1d': '1d'
        }

        # 初始化连接
        self._connect()

    def _connect(self):
        """连接QMT"""
        try:
            if hasattr(xtdata, 'connect'):
                result = xtdata.connect(path=self.qmt_path, session_id=self.session_id)
                self.connected = (result == 0)
            else:
                self.connected = True

            if self.connected:
                print("✅ QMT连接成功")
            else:
                print(f"❌ QMT连接失败，错误码: {result}")

        except Exception as e:
            print(f"❌ QMT连接异常: {e}")
            self.connected = False

    def get_stock_list(self, limit: int = None) -> List[str]:
        """获取股票列表"""
        if not self.connected:
            print("❌ QMT未连接")
            return []

        try:
            print("📋 获取A股股票列表...")
            stocks = xtdata.get_stock_list_in_sector('沪深A股')

            if not stocks:
                print("⚠️  未获取到股票列表，使用默认列表")
                stocks = [
                    '000001.SZ', '000002.SZ', '000858.SZ',  # 平安、万科
                    '600000.SH', '600036.SH', '600519.SH',  # 浦发、招行、茅台
                    '300001.SZ', '300750.SZ'  # 特锐德、宁德时代
                ]

            # 过滤有效股票代码
            valid_stocks = []
            for stock in stocks:
                if isinstance(stock, str) and '.' in stock:
                    code = stock.split('.')[1]
                    if (len(code) == 6 and code.isdigit() and
                        code.startswith(('00', '30', '60'))):
                        valid_stocks.append(stock)

            if limit and limit > 0:
                valid_stocks = valid_stocks[:limit]

            print(f"✅ 获取到 {len(valid_stocks)} 只股票")
            return valid_stocks

        except Exception as e:
            print(f"❌ 获取股票列表失败: {e}")
            return []

    def download_data(
        self,
        symbols: List[str],
        frequency: str = '1m',
        start_date: str = None,
        end_date: str = None,
        save_dir: str = './qmt_data'
    ) -> Dict[str, pd.DataFrame]:
        """
        下载数据

        Parameters
        ----------
        symbols : List[str]
            股票代码列表
        frequency : str, default '1m'
            数据频率
        start_date : str, optional
            开始日期，格式：YYYY-MM-DD
        end_date : str, optional
            结束日期，格式：YYYY-MM-DD
        save_dir : str, default './qmt_data'
            保存目录

        Returns
        -------
        Dict[str, pd.DataFrame]
            下载的数据字典
        """

        if frequency not in self.frequencies:
            print(f"❌ 不支持的频率: {frequency}")
            return {}

        if not self.connected:
            print("❌ QMT未连接")
            return {}

        # 设置默认时间范围
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')

        # 创建保存目录
        save_path = Path(save_dir) / frequency
        save_path.mkdir(parents=True, exist_ok=True)

        print(f"🚀 开始下载 {frequency} 数据")
        print(f"📅 时间范围: {start_date} 到 {end_date}")
        print(f"📁 保存目录: {save_path.absolute()}")

        data_dict = {}
        successful_downloads = 0
        failed_downloads = 0

        # 下载进度条
        with tqdm(symbols, desc=f"下载{frequency}数据") as pbar:
            for symbol in pbar:
                pbar.set_description(f"正在下载 {symbol}")

                try:
                    # 下载数据
                    df = self._download_single_symbol(
                        symbol,
                        frequency,
                        start_date,
                        end_date
                    )

                    if df is not None and not df.empty:
                        data_dict[symbol] = df

                        # 保存到文件
                        filename = f"{symbol.split('.')[0]}.csv"
                        filepath = save_path / filename
                        df.to_csv(filepath, index=False)

                        successful_downloads += 1
                    else:
                        failed_downloads += 1

                except Exception as e:
                    print(f"❌ 下载 {symbol} 失败: {e}")
                    failed_downloads += 1

                # 避免请求过于频繁
                time.sleep(0.1)

        print(f"\n📊 下载结果:")
        print(f"  成功: {successful_downloads} 只")
        print(f"  失败: {failed_downloads} 只")
        print(f"  总计: {len(symbols)} 只")

        return data_dict

    def _download_single_symbol(
        self,
        symbol: str,
        frequency: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        """下载单只股票数据"""
        try:
            # 获取QMT格式的时间
            if frequency == 'tick':
                # Tick数据需要时间戳
                start_time = int(datetime.strptime(start_date, '%Y-%m-%d').timestamp())
                end_time = int(datetime.strptime(end_date, '%Y-%m-%d').timestamp())

                data = xtdata.get_market_data(
                    stock_list=[symbol],
                    period='tick',
                    start_time=start_time,
                    end_time=end_time,
                    dividend_type='front'
                )
            else:
                # K线数据
                data = xtdata.get_market_data(
                    stock_list=[symbol],
                    period=self.frequencies[frequency],
                    start_time=start_date.replace('-', ''),
                    end_time=end_date.replace('-', ''),
                    dividend_type='front'
                )

            if not data or symbol not in data:
                return pd.DataFrame()

            df = data[symbol]

            # 标准化数据格式
            df = self._normalize_dataframe(df, symbol, frequency)

            return df

        except Exception as e:
            logger.error(f"下载 {symbol} {frequency} 数据失败: {e}")
            return pd.DataFrame()

    def _normalize_dataframe(
        self,
        df: pd.DataFrame,
        symbol: str,
        frequency: str
    ) -> pd.DataFrame:
        """标准化DataFrame格式"""
        if df.empty:
            return df

        df_norm = df.copy()

        # 添加股票代码
        df_norm['symbol'] = symbol.split('.')[0]

        # 时间列处理
        if 'time' in df_norm.columns:
            df_norm['datetime'] = pd.to_datetime(df_norm['time'])
            df_norm = df_norm.drop('time', axis=1)
        elif 'date' in df_norm.columns:
            df_norm['datetime'] = pd.to_datetime(df_norm['date'])
            df_norm = df_norm.drop('date', axis=1)

        # 重新排列列顺序
        if frequency == 'tick':
            # Tick数据的列顺序
            tick_columns = [
                'datetime', 'symbol', 'price', 'volume', 'amount',
                'ask_price_1', 'ask_volume_1', 'bid_price_1', 'bid_volume_1'
            ]
            available_columns = [col for col in tick_columns if col in df_norm.columns]
            other_columns = [col for col in df_norm.columns if col not in tick_columns]
            final_columns = available_columns + other_columns
        else:
            # K线数据的列顺序
            kline_columns = [
                'datetime', 'symbol', 'open', 'high', 'low', 'close', 'volume', 'amount'
            ]
            available_columns = [col for col in kline_columns if col in df_norm.columns]
            other_columns = [col for col in df_norm.columns if col not in kline_columns]
            final_columns = available_columns + other_columns

        df_norm = df_norm[final_columns]

        return df_norm

    def download_all_frequencies(
        self,
        symbols: List[str],
        start_date: str = None,
        end_date: str = None,
        save_dir: str = './qmt_data',
        frequencies: List[str] = None
    ):
        """下载所有频率的数据"""
        if frequencies is None:
            frequencies = ['1m', '5m', '15m']  # 默认下载分钟级数据

        print(f"🚀 开始下载多频率数据: {frequencies}")

        for freq in frequencies:
            print(f"\n{'='*50}")
            print(f"下载 {freq} 数据")
            print(f"{'='*50}")

            self.download_data(
                symbols=symbols,
                frequency=freq,
                start_date=start_date,
                end_date=end_date,
                save_dir=save_dir
            )

        print(f"\n🎉 所有频率数据下载完成！")


def main():
    """主函数"""
    if not QMT_AVAILABLE:
        print("❌ QMT未安装，请先安装QMT量化交易终端")
        return

    print("🚀 QMT数据下载器")
    print("=" * 50)

    # 创建下载器
    downloader = SimpleQMTDownloader()

    if not downloader.connected:
        print("❌ QMT连接失败，请检查QMT是否正常运行")
        return

    # 配置参数
    end_date = datetime.now().strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")  # 下载最近3天数据
    save_dir = "./downloaded_qmt_data"
    stock_limit = 20  # 限制下载20只股票用于测试

    print(f"📅 时间范围: {start_date} 到 {end_date}")
    print(f"📁 保存目录: {save_dir}")
    print(f"📊 股票限制: {stock_limit} 只")

    try:
        # 获取股票列表
        stocks = downloader.get_stock_list(limit=stock_limit)

        if not stocks:
            print("❌ 未获取到股票列表")
            return

        print(f"\n📈 获取到股票: {', '.join(stocks[:5])}{'...' if len(stocks) > 5 else ''}")

        # 下载多频率数据
        frequencies = ['1m', '5m', '15m']  # 分钟级数据
        # frequencies = ['tick']  # tick数据（数据量大，谨慎下载）

        downloader.download_all_frequencies(
            symbols=stocks,
            start_date=start_date,
            end_date=end_date,
            save_dir=save_dir,
            frequencies=frequencies
        )

        # 显示下载的文件
        save_path = Path(save_dir)
        if save_path.exists():
            print(f"\n📁 下载的文件:")
            for freq_dir in save_path.iterdir():
                if freq_dir.is_dir():
                    files = list(freq_dir.glob("*.csv"))
                    print(f"  {freq_dir.name}/: {len(files)} 个文件")
                    total_size = sum(f.stat().st_size for f in files)
                    print(f"    总大小: {total_size:,} bytes")

    except KeyboardInterrupt:
        print("\n⏹️  下载被用户中断")
    except Exception as e:
        print(f"❌ 下载过程异常: {e}")
    finally:
        print("✅ 任务完成")


if __name__ == "__main__":
    main()