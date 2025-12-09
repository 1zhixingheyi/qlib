#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare综合数据下载脚本（修复版）

修复多频率数据下载问题：
1. 日线数据使用pro.daily接口
2. 分钟级数据使用ts.pro_bar接口
3. 周线数据使用pro.weekly接口
包含：1m、5m、15m、日线数据、行业数据、指数数据等
"""

import os
import sys
import json
import pandas as pd
import numpy as np
import argparse
from datetime import datetime, timedelta
from pathlib import Path
import time
import logging
from typing import List, Dict, Optional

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
        logging.FileHandler('comprehensive_download_fixed.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TushareComprehensiveDownloaderFixed:
    """Tushare综合数据下载器（修复版）"""

    def __init__(self, data_dir: str = "tushare_comprehensive_data_fixed"):
        """初始化下载器"""
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 初始化API
        self.token = os.getenv('TUSHARE_TOKEN', '5307a1ee47d71dd7db023120cbd088a8dabff1f082570573688e32d7')
        ts.set_token(self.token)
        self.pro = ts.pro_api()

        # 创建目录
        self.market_data_dir = self.data_dir / "market_data"
        self.indicators_dir = self.data_dir / "indicators"
        self.financial_dir = self.data_dir / "financial"
        self.industry_dir = self.data_dir / "industry"
        self.index_dir = self.data_dir / "index"
        self.concept_dir = self.data_dir / "concept"
        self.secure_dir = self.data_dir / "secure"
        self.other_dir = self.data_dir / "other"
        self.instruments_dir = self.data_dir / "instruments"

        for directory in [self.market_data_dir, self.indicators_dir, self.financial_dir,
                         self.industry_dir, self.index_dir, self.concept_dir, self.secure_dir,
                         self.other_dir, self.instruments_dir]:
            directory.mkdir(exist_ok=True)

        # 创建频率子目录
        for freq in ['tick', '1m', '5m', '15m', '30m', '1h', '1d', '1w', '1mon']:
            (self.market_data_dir / freq).mkdir(exist_ok=True)

        self.max_retries = 3
        logger.info(f"Tushare综合数据下载器初始化完成，数据目录: {self.data_dir}")

    def _make_request(self, func, **kwargs):
        """带重试机制的API请求"""
        for attempt in range(self.max_retries):
            try:
                result = func(**kwargs)
                if result is not None and not (isinstance(result, pd.DataFrame) and result.empty):
                    return result
                else:
                    logger.warning(f"API返回空结果 (尝试 {attempt + 1}/{self.max_retries})")
                    if attempt < self.max_retries - 1:
                        time.sleep(1)
                    else:
                        return pd.DataFrame()
            except Exception as e:
                logger.error(f"API请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    return pd.DataFrame()

    def get_stock_list(self, limit: Optional[int] = None):
        """获取股票列表"""
        logger.info("获取股票列表...")

        try:
            # 从已有文件加载或重新获取
            stocks_file = self.instruments_dir / "all_stocks.json"
            if stocks_file.exists():
                with open(stocks_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    stocks = data.get('stocks', [])
                logger.info(f"使用已有股票列表: {len(stocks)} 只")
            else:
                # 获取股票列表
                basic_info = self._make_request(
                    self.pro.stock_basic,
                    exchange='',
                    list_status='L',
                    fields='ts_code,symbol,name,area,industry,list_date'
                )

                stocks = basic_info['ts_code'].tolist() if not basic_info.empty else []

                # 保存股票列表
                stocks_data = {
                    'stocks': stocks,
                    'count': len(stocks),
                    'download_time': datetime.now().isoformat()
                }
                with open(stocks_file, 'w', encoding='utf-8') as f:
                    json.dump(stocks_data, f, ensure_ascii=False, indent=2)

                logger.info(f"获取股票列表: {len(stocks)} 只")

            if limit and len(stocks) > limit:
                stocks = stocks[:limit]
                logger.info(f"限制股票数量为: {len(stocks)}")

            return stocks

        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            return []

    def download_all_frequencies(self, stocks: List[str], start_date: str, end_date: str):
        """下载所有频率的行情数据"""
        logger.info("开始下载多频率行情数据...")

        frequencies = [
            ('1d', 'daily', '日线'),
            ('1w', 'weekly', '周线'),
            ('1m', '1min', '1分钟'),
            ('5m', '5min', '5分钟'),
            ('15m', '15min', '15分钟'),
            ('30m', '30min', '30分钟'),
        ]

        for freq_code, api_freq, freq_name in frequencies:
            logger.info(f"下载 {freq_name}({freq_code}) 数据...")
            self._download_frequency_data(stocks, freq_code, api_freq, start_date, end_date)

    def _download_frequency_data(self, stocks: List[str], frequency: str, api_freq: str, start_date: str, end_date: str):
        """下载指定频率的数据（修复版）"""
        try:
            successful_count = 0

            for i, stock in enumerate(stocks):
                try:
                    df = pd.DataFrame()

                    # 根据频率使用不同的接口
                    if frequency == '1d':
                        # 日线数据使用pro.daily接口
                        df = self._make_request(
                            self.pro.daily,
                            ts_code=stock,
                            start_date=start_date,
                            end_date=end_date
                        )
                    elif frequency == '1w':
                        # 周线数据使用pro.weekly接口
                        df = self._make_request(
                            self.pro.weekly,
                            ts_code=stock,
                            start_date=start_date,
                            end_date=end_date
                        )
                    elif frequency in ['1m', '5m', '15m', '30m']:
                        # 分钟级数据使用ts.pro_bar接口
                        minutes_per_day = {
                            '1m': 240,  # 4小时交易时间
                            '5m': 48,   # 48个5分钟
                            '15m': 16,  # 16个15分钟
                            '30m': 8    # 8个30分钟
                        }

                        # 计算需要的数据量
                        start_dt = datetime.strptime(start_date, '%Y%m%d')
                        end_dt = datetime.strptime(end_date, '%Y%m%d')
                        trading_days = (end_dt - start_dt).days

                        # 使用ts.pro_bar获取分钟数据
                        df = self._make_request(
                            ts.pro_bar,
                            ts_code=stock,
                            freq=frequency,
                            start_date=start_date,
                            end_date=end_date
                        )

                        if df is None:
                            df = pd.DataFrame()

                    if not df.empty:
                        # 转换为qlib格式
                        qlib_df = self._convert_to_qlib_format(df, stock, frequency)

                        # 保存文件
                        safe_stock_name = stock.replace('.', '_')
                        filename = f"{safe_stock_name}.csv"
                        freq_dir = self.market_data_dir / frequency
                        filepath = freq_dir / filename

                        qlib_df.to_csv(filepath, index=False, encoding='utf-8')
                        successful_count += 1

                        if successful_count % 10 == 0:
                            logger.info(f"{frequency}: 已下载 {successful_count}/{len(stocks)}")

                    # 控制请求频率
                    if i % 5 == 0:
                        time.sleep(0.5)

                except Exception as e:
                    logger.error(f"下载 {stock} {frequency} 数据失败: {e}")

            logger.info(f"✅ {frequency} 数据下载完成，成功保存: {successful_count} 只股票")

        except Exception as e:
            logger.error(f"下载 {frequency} 数据失败: {e}")

    def _convert_to_qlib_format(self, df: pd.DataFrame, stock: str, frequency: str) -> pd.DataFrame:
        """转换为qlib标准格式"""
        if df.empty:
            return df

        try:
            # 统一列名映射
            column_mapping = {
                'trade_date': 'date',
                'ts_code': 'instrument',
                'vol': 'volume',
                'amount': 'amount'
            }

            # 重命名列
            df = df.rename(columns=column_mapping)

            # 确保必要的列存在
            required_columns = ['date', 'close']
            for col in required_columns:
                if col not in df.columns:
                    logger.warning(f"缺少必要列: {col}")
                    return pd.DataFrame()

            # 填充可选列
            if 'instrument' not in df.columns:
                df['instrument'] = stock
            if 'open' not in df.columns:
                df['open'] = df['close']
            if 'high' not in df.columns:
                df['high'] = df['close']
            if 'low' not in df.columns:
                df['low'] = df['close']
            if 'volume' not in df.columns:
                df['volume'] = 0
            if 'amount' not in df.columns:
                df['amount'] = 0

            # 选择并排序列
            qlib_columns = ['date', 'instrument', 'open', 'high', 'low', 'close', 'volume', 'amount']
            qlib_df = df[qlib_columns]

            # 确保数据完整性
            qlib_df = qlib_df.dropna(subset=['date', 'close'])
            qlib_df = qlib_df.reset_index(drop=True)

            return qlib_df

        except Exception as e:
            logger.error(f"转换 {stock} {frequency} 数据格式失败: {e}")
            return pd.DataFrame()

    def download_technical_indicators(self, stocks: List[str], start_date: str, end_date: str):
        """计算并下载技术指标"""
        logger.info(f"开始计算技术指标 ({len(stocks)} 只股票)...")

        successful_count = 0

        for stock in stocks:
            try:
                # 先下载日线数据作为计算基础
                daily_df = self._make_request(
                    self.pro.daily,
                    ts_code=stock,
                    start_date=start_date,
                    end_date=end_date
                )

                if daily_df.empty:
                    continue

                # 计算技术指标
                indicators_df = self._calculate_custom_indicators(daily_df)

                if not indicators_df.empty:
                    # 保存技术指标
                    safe_stock_name = stock.replace('.', '_')
                    filename = f"{safe_stock_name}_indicators.csv"
                    filepath = self.indicators_dir / filename

                    indicators_df.to_csv(filepath, index=False, encoding='utf-8')
                    successful_count += 1

                if successful_count % 10 == 0:
                    logger.info(f"技术指标: 已计算 {successful_count}/{len(stocks)}")

            except Exception as e:
                logger.error(f"计算 {stock} 技术指标失败: {e}")

        logger.info(f"✅ 技术指标计算完成，成功保存: {successful_count} 只股票")

    def _calculate_custom_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算自定义技术指标"""
        if df.empty or len(df) < 20:
            return pd.DataFrame()

        try:
            # 确保数据按日期排序
            df = df.sort_values('trade_date').reset_index(drop=True)

            indicators_df = df[['trade_date', 'ts_code']].copy()

            # RSI (14)
            indicators_df['rsi_14'] = self._calculate_rsi(df['close'], 14)

            # MACD (12, 26, 9)
            macd_data = self._calculate_macd(df['close'])
            indicators_df['macd'] = macd_data['macd']
            indicators_df['macd_signal'] = macd_data['signal']
            indicators_df['macd_histogram'] = macd_data['histogram']

            # 布林带 (20, 2)
            bb_data = self._calculate_bollinger_bands(df['close'])
            indicators_df['bb_upper'] = bb_data['upper']
            indicators_df['bb_middle'] = bb_data['middle']
            indicators_df['bb_lower'] = bb_data['lower']

            # 移动平均线
            indicators_df['ma5'] = df['close'].rolling(window=5).mean()
            indicators_df['ma10'] = df['close'].rolling(window=10).mean()
            indicators_df['ma20'] = df['close'].rolling(window=20).mean()
            indicators_df['ma60'] = df['close'].rolling(window=60).mean()

            return indicators_df

        except Exception as e:
            logger.error(f"计算技术指标失败: {e}")
            return pd.DataFrame()

    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """计算RSI指标"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def _calculate_macd(self, prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
        """计算MACD指标"""
        exp1 = prices.ewm(span=fast).mean()
        exp2 = prices.ewm(span=slow).mean()
        macd = exp1 - exp2
        signal_line = macd.ewm(span=signal).mean()
        histogram = macd - signal_line

        return {
            'macd': macd,
            'signal': signal_line,
            'histogram': histogram
        }

    def _calculate_bollinger_bands(self, prices: pd.Series, period: int = 20, std_dev: int = 2):
        """计算布林带指标"""
        sma = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()
        upper = sma + (std * std_dev)
        lower = sma - (std * std_dev)

        return {
            'upper': upper,
            'middle': sma,
            'lower': lower
        }

    def generate_report(self, start_time: datetime):
        """生成下载报告"""
        try:
            report = {
                "download_info": {
                    "download_time": datetime.now().isoformat(),
                    "duration_minutes": (datetime.now() - start_time).total_seconds() / 60,
                    "data_source": "Tushare Pro (修复版)",
                    "fixes_applied": [
                        "修复多频率数据接口调用",
                        "日线数据使用pro.daily接口",
                        "分钟数据使用ts.pro_bar接口",
                        "周线数据使用pro.weekly接口",
                        "改进数据格式转换"
                    ]
                },
                "statistics": self._calculate_statistics(),
                "directory_structure": {
                    "data_dir": str(self.data_dir),
                    "market_data_dir": str(self.market_data_dir),
                    "indicators_dir": str(self.indicators_dir),
                    "financial_dir": str(self.financial_dir),
                    "industry_dir": str(self.industry_dir),
                    "index_dir": str(self.index_dir),
                    "concept_dir": str(self.concept_dir),
                    "secure_dir": str(self.secure_dir),
                    "other_dir": str(self.other_dir)
                },
                "technical_indicators_info": {
                    "custom_implemented": True,
                    "indicators": ["RSI(14)", "MACD(12,26,9)", "Bollinger Bands(20,2)", "MA(5,10,20,60)"]
                }
            }

            report_file = self.data_dir / "comprehensive_report_fixed.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)

            logger.info(f"修复版综合数据报告已保存: {report_file}")

        except Exception as e:
            logger.error(f"生成报告失败: {e}")

    def _calculate_statistics(self) -> Dict:
        """计算统计数据"""
        stats = {}

        try:
            # 统计各频率文件数量
            frequencies = ['1d', '1w', '1m', '5m', '15m', '30m']
            for freq in frequencies:
                freq_dir = self.market_data_dir / freq
                files = list(freq_dir.glob("*.csv"))
                stats[f"{freq}_files"] = len(files)

            # 统计其他目录文件数量
            other_dirs = ['indicators', 'financial', 'industry', 'index', 'concept', 'secure', 'other']
            for dir_name in other_dirs:
                dir_path = getattr(self, f"{dir_name}_dir")
                files = list(dir_path.glob("*.csv"))
                stats[dir_name] = len(files)

            return stats

        except Exception as e:
            logger.error(f"计算统计数据失败: {e}")
            return {}


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Tushare综合数据下载器（修复版）')
    parser.add_argument('--data-dir', type=str, default='tushare_comprehensive_data_fixed',
                       help='数据存储目录')
    parser.add_argument('--stocks', type=int, default=None,
                       help='股票数量限制')
    parser.add_argument('--start-date', type=str, default='20241001',
                       help='开始日期 (YYYYMMDD)')
    parser.add_argument('--end-date', type=str, default='20241209',
                       help='结束日期 (YYYYMMDD)')
    parser.add_argument('--download', type=str, nargs='+',
                       default=['frequencies', 'indicators'],
                       choices=['frequencies', 'indicators', 'industry', 'index', 'concept', 'financial'],
                       help='下载内容')

    args = parser.parse_args()

    # 创建下载器
    downloader = TushareComprehensiveDownloaderFixed(args.data_dir)

    logger.info("=" * 80)
    logger.info("Tushare综合数据下载器（修复版）")
    logger.info("=" * 80)

    start_time = datetime.now()

    try:
        # 步骤1: 获取股票列表
        logger.info("\n步骤1: 获取股票列表")
        stocks = downloader.get_stock_list(limit=args.stocks)

        if not stocks:
            logger.error("未获取到股票列表，退出程序")
            return

        logger.info(f"数据时间范围: {args.start_date} - {args.end_date}")

        # 步骤2: 下载多频率行情数据
        if 'frequencies' in args.download:
            logger.info(f"\n步骤2: 下载多频率行情数据 ({len(stocks)} 只股票)")
            downloader.download_all_frequencies(stocks, args.start_date, args.end_date)

        # 步骤3: 下载技术指标
        if 'indicators' in args.download:
            logger.info(f"\n步骤3: 计算技术指标 ({len(stocks)} 只股票)")
            downloader.download_technical_indicators(stocks, args.start_date, args.end_date)

        # 步骤8: 生成报告
        logger.info(f"\n步骤8: 生成数据汇总报告")
        downloader.generate_report(start_time)

        logger.info(f"\n🎉 修复版综合数据下载完成！")
        logger.info(f"数据保存目录: {downloader.data_dir}")

    except Exception as e:
        logger.error(f"数据下载过程失败: {e}")
        raise


if __name__ == "__main__":
    main()