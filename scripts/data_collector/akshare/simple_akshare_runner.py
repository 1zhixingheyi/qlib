#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
简化版AKShare数据收集器
不依赖Qlib的完整编译环境，直接使用AKShare API
"""

import sys
import time
import datetime
import argparse
from pathlib import Path

import pandas as pd
import fire
from loguru import logger

# 导入AKShare
try:
    import akshare as ak
    logger.info("AKShare模块导入成功")
except ImportError:
    logger.error("AKShare模块未安装，请运行: pip install akshare")
    sys.exit(1)


class SimpleAKShareCollector:
    """简化版AKShare数据收集器"""

    def __init__(self, save_dir="./data", delay=1.0, max_workers=1):
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.delay = delay
        self.max_workers = max_workers

    def get_hs300_stocks(self):
        """获取沪深300成分股"""
        try:
            logger.info("获取沪深300成分股...")
            df = ak.index_stock_cons(index_code="000300")
            if df is not None and not df.empty:
                stocks = df['品种代码'].tolist()
                logger.info(f"获取到 {len(stocks)} 只沪深300成分股")
                return stocks[:20]  # 返回前20只用于测试
            else:
                logger.warning("未能获取到沪深300成分股")
                return []
        except Exception as e:
            logger.error(f"获取沪深300成分股失败: {e}")
            return self._get_fallback_stocks()

    def _get_fallback_stocks(self):
        """获取备用股票列表"""
        return [
            "000001.SZ",  # 平安银行
            "000002.SZ",  # 万科A
            "000858.SZ",  # 五粮液
            "002415.SZ",  # 海康威视
            "300750.SZ",  # 宁德时代
            "600000.SH",  # 浦发银行
            "600036.SH",  # 招商银行
            "600519.SH",  # 贵州茅台
            "600887.SH",  # 伊利股份
            "601318.SH",  # 中国平安
        ]

    def download_stock_data(self, symbols, start_date, end_date):
        """下载股票数据"""
        if not symbols:
            logger.warning("股票列表为空")
            return False

        total_count = 0
        error_count = 0
        success_stocks = []

        logger.info(f"开始下载 {len(symbols)} 只股票数据...")
        logger.info(f"时间范围: {start_date} 至 {end_date}")

        for i, symbol in enumerate(symbols):
            try:
                logger.info(f"[{i+1}/{len(symbols)}] 下载 {symbol} 数据...")

                # 转换日期格式
                start_date_formatted = start_date.replace('-', '') if start_date else "20240101"
                end_date_formatted = end_date.replace('-', '') if end_date else datetime.datetime.now().strftime("%Y%m%d")

                # 尝试不同的AKShare接口
                df = None

                # 方法1: 使用A股历史数据
                try:
                    df = ak.stock_zh_a_hist(
                        symbol=symbol,
                        start_date=start_date_formatted,
                        end_date=end_date_formatted
                    )
                except Exception as e1:
                    logger.debug(f"方法1失败: {e1}")

                    # 方法2: 使用后复权数据
                    try:
                        df = ak.stock_zh_a_hist(
                            symbol=symbol,
                            start_date=start_date_formatted,
                            end_date=end_date_formatted,
                            adjust="hfq"  # 后复权
                        )
                    except Exception as e2:
                        logger.debug(f"方法2失败: {e2}")
                        raise e1

                if df is not None and not df.empty:
                    # 标准化列名
                    column_mapping = {
                        '日期': 'date',
                        '开盘': 'open',
                        '收盘': 'close',
                        '最高': 'high',
                        '最低': 'low',
                        '成交量': 'volume',
                        '成交额': 'amount',
                        '振幅': 'amplitude',
                        '涨跌幅': 'pct_change',
                        '涨跌额': 'change',
                        '换手率': 'turnover'
                    }

                    # 重命名存在的列
                    df_renamed = df.copy()
                    for chinese_col, english_col in column_mapping.items():
                        if chinese_col in df_renamed.columns:
                            df_renamed = df_renamed.rename(columns={chinese_col: english_col})

                    # 确保必要的列存在
                    required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
                    missing_columns = [col for col in required_columns if col not in df_renamed.columns]

                    if missing_columns:
                        logger.warning(f"{symbol} 缺少必要列: {missing_columns}")
                        continue

                    # 保存数据
                    filename = f"{symbol}.csv"
                    filepath = self.save_dir / filename
                    df_renamed.to_csv(filepath, index=False, encoding='utf-8-sig')

                    logger.info(f"✅ {symbol} 保存成功: {filepath} ({len(df_renamed)} 行)")
                    total_count += len(df_renamed)
                    success_stocks.append(symbol)
                else:
                    logger.warning(f"❌ {symbol} 没有数据")

                # 延迟避免请求过快
                if self.delay > 0:
                    time.sleep(self.delay)

            except Exception as e:
                logger.error(f"❌ 下载 {symbol} 失败: {e}")
                error_count += 1

        # 输出总结
        logger.info("=" * 60)
        logger.info("数据下载完成!")
        logger.info(f"成功股票: {len(success_stocks)} 只")
        logger.info(f"总数据量: {total_count} 行")
        logger.info(f"失败股票: {error_count} 只")
        logger.info(f"数据保存目录: {self.save_dir.absolute()}")
        logger.info("=" * 60)

        return len(success_stocks) > 0

    def download_index_data(self, start_date, end_date):
        """下载指数数据"""
        logger.info("开始下载指数数据...")

        indices = [
            ("000001.SH", "上证指数"),
            ("399001.SZ", "深证成指"),
            ("000300.SH", "沪深300")
        ]

        success_count = 0

        for code, name in indices:
            try:
                logger.info(f"下载 {name} ({code})...")

                start_date_formatted = start_date.replace('-', '') if start_date else "20240101"
                end_date_formatted = end_date.replace('-', '') if end_date else datetime.datetime.now().strftime("%Y%m%d")

                # 获取指数数据
                df = ak.stock_zh_index_daily(symbol=code)

                if df is not None and not df.empty:
                    # 过滤日期范围
                    df['date'] = pd.to_datetime(df['date'])
                    start_dt = pd.to_datetime(start_date)
                    end_dt = pd.to_datetime(end_date)
                    df_filtered = df[(df['date'] >= start_dt) & (df['date'] <= end_dt)]

                    if not df_filtered.empty:
                        # 重命名列
                        df_filtered = df_filtered.rename(columns={
                            'date': 'date',
                            'open': 'open',
                            'high': 'high',
                            'low': 'low',
                            'close': 'close',
                            'volume': 'volume'
                        })

                        filename = f"index_{code.replace('.', '_')}.csv"
                        filepath = self.save_dir / filename
                        df_filtered.to_csv(filepath, index=False, encoding='utf-8-sig')
                        logger.info(f"✅ {name} 保存成功: {filepath} ({len(df_filtered)} 行)")
                        success_count += 1
                    else:
                        logger.warning(f"{name} 在指定日期范围内没有数据")
                else:
                    logger.warning(f"{name} 没有数据")

                time.sleep(self.delay)

            except Exception as e:
                logger.error(f"下载 {name} 失败: {e}")

        logger.info(f"指数数据下载完成: {success_count}/{len(indices)} 个指数")
        return success_count > 0

    def test_connection(self):
        """测试AKShare连接"""
        logger.info("测试AKShare连接...")

        try:
            # 获取一只股票的数据测试连接
            test_stock = "000001.SZ"
            df = ak.stock_zh_a_hist(symbol=test_stock, start_date="20241201", end_date="20241205")

            if df is not None and not df.empty:
                logger.info(f"✅ AKShare连接成功! 测试股票 {test_stock} 数据量: {len(df)} 行")
                logger.info(f"列名: {list(df.columns)}")
                return True
            else:
                logger.error("❌ AKShare连接失败: 无法获取测试数据")
                return False

        except Exception as e:
            logger.error(f"❌ AKShare连接失败: {e}")
            return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='简化版AKShare数据收集器')
    parser.add_argument('--save_dir', default='./data', help='数据保存目录')
    parser.add_argument('--start_date', default='2024-12-01', help='开始日期 (YYYY-MM-DD)')
    parser.add_argument('--end_date', default='2024-12-10', help='结束日期 (YYYY-MM-DD)')
    parser.add_argument('--delay', type=float, default=1.0, help='请求延迟(秒)')
    parser.add_argument('--limit', type=int, default=5, help='限制下载数量')
    parser.add_argument('--include_index', action='store_true', help='是否包含指数数据')
    parser.add_argument('--test', action='store_true', help='仅测试连接，不下载')

    args = parser.parse_args()

    # 创建收集器
    collector = SimpleAKShareCollector(
        save_dir=args.save_dir,
        delay=args.delay
    )

    # 测试连接
    if not collector.test_connection():
        logger.error("连接测试失败，退出程序")
        return

    if args.test:
        logger.info("连接测试完成")
        return

    # 获取股票列表
    stocks = collector.get_hs300_stocks()
    if args.limit > 0:
        stocks = stocks[:args.limit]

    logger.info(f"将下载 {len(stocks)} 只股票数据")

    # 下载股票数据
    success = collector.download_stock_data(stocks, args.start_date, args.end_date)

    # 下载指数数据
    if args.include_index:
        collector.download_index_data(args.start_date, args.end_date)

    # 输出最终结果
    if success:
        logger.info("🎉 数据收集任务完成!")
    else:
        logger.error("❌ 数据收集任务失败!")


if __name__ == "__main__":
    # 支持Fire CLI和argparse两种方式
    if len(sys.argv) == 1:
        # 使用Fire CLI
        fire.Fire({
            "download": lambda save_dir="./data", start_date="2024-12-01", end_date="2024-12-10", delay=1.0, limit=5, include_index=False:
                SimpleAKShareCollector(save_dir).download_stock_data(
                    SimpleAKShareCollector(save_dir).get_hs300_stocks()[:limit], start_date, end_date
                ),
            "test": lambda: SimpleAKShareCollector().test_connection(),
            "get_stocks": lambda: SimpleAKShareCollector().get_hs300_stocks()
        })
    else:
        # 使用argparse
        main()