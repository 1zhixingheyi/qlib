#!/usr/bin/env python3
"""
QMT数据下载器 - 用户友好的QMT数据收集工具

基于修复后的QMT收集器，提供简单易用的命令行界面。
支持多频率、多股票的批量数据下载。

使用示例:
    python qmt_downloader.py --symbols 000001.SZ 600036.SH --frequency 1m --days 30
    python qmt_downloader.py --config config.json --auto
    python qmt_downloader.py --list-stocks
"""

import argparse
import json
import time
import logging
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

from collector import QMTCollector


@dataclass
class DownloadTask:
    """下载任务配置"""
    symbols: List[str]
    frequency: str
    start_date: str
    end_date: str
    output_dir: str
    max_workers: int = 4
    delay: float = 0.2
    validate_data: bool = True


class QMTDownloader:
    """QMT数据下载器主类"""

    def __init__(self):
        self.logger = self._setup_logger()
        self.collector = None
        self._init_collector()

    def _setup_logger(self):
        """设置日志"""
        logger = logging.getLogger('QMTDownloader')
        logger.setLevel(logging.INFO)

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        return logger

    def _init_collector(self):
        """初始化QMT收集器"""
        try:
            self.collector = QMTCollector(
                save_dir="downloads",
                interval="1d",
                max_workers=4,
                delay=0.2
            )
            self.logger.info("✅ QMT收集器初始化成功")
        except Exception as e:
            self.logger.error(f"❌ QMT收集器初始化失败: {e}")
            raise

    def download_data(self, task: DownloadTask) -> Dict[str, Any]:
        """执行下载任务"""
        self.logger.info(f"🚀 开始下载任务:")
        self.logger.info(f"   - 股票: {task.symbols}")
        self.logger.info(f"   - 频率: {task.frequency}")
        self.logger.info(f"   - 时间范围: {task.start_date} 到 {task.end_date}")
        self.logger.info(f"   - 输出目录: {task.output_dir}")

        results = {
            'success_count': 0,
            'failed_symbols': [],
            'data_frames': {},
            'total_records': 0,
            'errors': []
        }

        # 创建输出目录
        output_path = Path(task.output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # 解析时间范围
        start_time = pd.Timestamp(task.start_date)
        end_time = pd.Timestamp(task.end_date)

        # 下载数据
        for symbol in task.symbols:
            try:
                self.logger.info(f"   📥 下载 {symbol} {task.frequency} 数据...")

                # 获取数据
                df = self.collector.get_data(
                    symbol=symbol,
                    interval=task.frequency,
                    start_datetime=start_time,
                    end_datetime=end_time
                )

                if df is not None and not df.empty:
                    # 数据质量验证
                    if task.validate_data:
                        self._validate_data_quality(df, symbol, task.frequency)

                    # 保存数据
                    # 格式化日期，移除不允许的字符
                    start_date_clean = task.start_date.replace(':', '').replace(' ', '_')
                    end_date_clean = task.end_date.replace(':', '').replace(' ', '_')
                    filename = f"{symbol}_{task.frequency}_{start_date_clean}_{end_date_clean}.csv"
                    output_file = output_path / filename
                    df.to_csv(output_file, index=False, encoding='utf-8')

                    results['data_frames'][symbol] = df
                    results['total_records'] += len(df)
                    results['success_count'] += 1

                    self.logger.info(f"   ✅ {symbol}: {len(df)} 条记录 → {output_file}")
                else:
                    self.logger.warning(f"   ⚠️ {symbol}: 无数据")
                    results['failed_symbols'].append(symbol)

                # 请求延迟
                time.sleep(task.delay)

            except Exception as e:
                self.logger.error(f"   ❌ {symbol}: 下载失败 - {e}")
                results['failed_symbols'].append(symbol)
                results['errors'].append(f"{symbol}: {e}")

        return results

    def download_batch_parallel(self, tasks: List[DownloadTask]) -> Dict[str, Any]:
        """并行执行多个下载任务"""
        self.logger.info(f"🔄 并行执行 {len(tasks)} 个下载任务...")

        all_results = {}
        total_success = 0
        total_records = 0

        with ThreadPoolExecutor(max_workers=2) as executor:
            future_to_task = {
                executor.submit(self.download_data, task): task
                for task in tasks
            }

            for future in as_completed(future_to_task):
                task = future_to_task[future]
                task_name = f"Task({task.symbols[:3]}..._{task.frequency})"

                try:
                    result = future.result()
                    all_results[task_name] = result
                    total_success += result['success_count']
                    total_records += result['total_records']

                except Exception as e:
                    self.logger.error(f"❌ {task_name}: 执行失败 - {e}")
                    all_results[task_name] = {'errors': [str(e)]}

        # 汇总结果
        self.logger.info(f"📊 并行下载完成:")
        self.logger.info(f"   - 成功任务: {sum(1 for r in all_results.values() if r.get('success_count', 0) > 0)}")
        self.logger.info(f"   - 成功股票: {total_success} 个")
        self.logger.info(f"   - 总记录数: {total_records:,}")

        return all_results

    def _validate_data_quality(self, df: pd.DataFrame, symbol: str, frequency: str):
        """验证数据质量"""
        try:
            # 基础检查
            required_cols = ['open', 'high', 'low', 'close']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                self.logger.warning(f"   ⚠️ {symbol} 缺少列: {missing_cols}")
                return

            # 价格逻辑检查
            price_issues = 0
            for idx, row in df.iterrows():
                if not (row['low'] <= row['open'] <= row['high']):
                    price_issues += 1
                if not (row['low'] <= row['close'] <= row['high']):
                    price_issues += 1

            if price_issues > 0:
                self.logger.warning(f"   ⚠️ {symbol} 发现 {price_issues} 个价格逻辑问题")

            # 成交量检查
            zero_volume_count = (df['volume'] == 0).sum()
            if zero_volume_count > len(df) * 0.5:
                self.logger.warning(f"   ⚠️ {symbol} {zero_volume_count}/{len(df)} 条记录成交量为0")

            self.logger.debug(f"   ✅ {symbol} 数据质量验证通过")

        except Exception as e:
            self.logger.error(f"   ❌ {symbol} 数据质量验证失败: {e}")

    def list_available_stocks(self):
        """列出可用的股票列表"""
        self.logger.info("🔍 获取A股股票列表...")

        try:
            stocks = []

            # 主板股票
            main_board = ['000001', '000002', '000858', '600000', '600036', '600519']
            for code in main_board:
                stocks.append(f"{code}.SZ" if code.startswith('00') else f"{code}.SH")

            # 创业板股票
            growth = ['300001', '300002', '300003', '300750']
            for code in growth:
                stocks.append(f"{code}.SZ")

            # 科创板股票
            star = ['688001', '688598', '688363']
            for code in star:
                stocks.append(f"{code}.SH")

            self.logger.info(f"📋 可用股票列表 ({len(stocks)} 只):")
            for i, stock in enumerate(stocks[:20], 1):
                self.logger.info(f"   {i:2d}. {stock}")

            if len(stocks) > 20:
                self.logger.info(f"   ... 还有 {len(stocks) - 20} 只股票")

            return stocks

        except Exception as e:
            self.logger.error(f"❌ 获取股票列表失败: {e}")
            return []

    def get_market_status(self):
        """获取市场状态"""
        self.logger.info("📊 获取市场状态...")

        try:
            # 获取市场概况
            tick_data = self.collector.get_data("000001", "tick",
                                           pd.Timestamp.now() - timedelta(minutes=5),
                                           pd.Timestamp.now())

            if tick_data is not None and not tick_data.empty:
                latest = tick_data.iloc[-1]
                self.logger.info(f"📈 市场状态:")
                self.logger.info(f"   最新价: {latest.get('price', 'N/A')}")
                self.logger.info(f"   成交量: {latest.get('volume', 'N/A'):,}")
                self.logger.info(f"   成交额: {latest.get('amount', 'N/A'):,}")
            else:
                self.logger.info("   ⚠️ 市场数据获取失败")

        except Exception as e:
            self.logger.error(f"❌ 获取市场状态失败: {e}")

    def save_download_summary(self, results: Dict[str, Any], output_file: str):
        """保存下载摘要"""
        summary = {
            'timestamp': datetime.now().isoformat(),
            'total_tasks': len(results),
            'success_tasks': sum(1 for r in results.values() if r.get('success_count', 0) > 0),
            'total_symbols': sum(r.get('success_count', 0) for r in results.values()),
            'total_records': sum(r.get('total_records', 0) for r in results.values()),
            'results': results
        }

        summary_path = Path(output_file)
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False, default=str)

        self.logger.info(f"📄 下载摘要已保存: {summary_path}")


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="QMT数据下载器 - 用户友好的QMT数据收集工具",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # 基本参数
    parser.add_argument(
        '--symbols',
        nargs='+',
        help='股票代码列表 (例如: 000001.SZ 600036.SH)'
    )

    parser.add_argument(
        '--frequency',
        choices=['tick', '1m', '5m', '15m', '30m', '1h', '1d'],
        default='1d',
        help='数据频率 (默认: 1d)'
    )

    parser.add_argument(
        '--days',
        type=int,
        default=30,
        help='下载天数 (默认: 30)'
    )

    parser.add_argument(
        '--start-date',
        type=str,
        help='开始日期 (YYYY-MM-DD)'
    )

    parser.add_argument(
        '--end-date',
        type=str,
        help='结束日期 (YYYY-MM-DD)'
    )

    parser.add_argument(
        '--output-dir',
        default='downloads',
        help='输出目录 (默认: downloads)'
    )

    # 控制参数
    parser.add_argument(
        '--max-workers',
        type=int,
        default=4,
        help='最大并发数 (默认: 4)'
    )

    parser.add_argument(
        '--delay',
        type=float,
        default=0.2,
        help='请求间隔秒数 (默认: 0.2)'
    )

    parser.add_argument(
        '--no-validate',
        action='store_true',
        help='跳过数据质量验证'
    )

    # 功能参数
    parser.add_argument(
        '--config',
        type=str,
        help='配置文件路径 (JSON格式)'
    )

    parser.add_argument(
        '--auto',
        action='store_true',
        help='自动模式：使用预设配置下载热门股票'
    )

    parser.add_argument(
        '--list-stocks',
        action='store_true',
        help='列出可用的股票列表'
    )

    parser.add_argument(
        '--market-status',
        action='store_true',
        help='显示市场状态'
    )

    parser.add_argument(
        '--summary',
        type=str,
        help='保存下载摘要到文件'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='显示详细日志'
    )

    parser.add_argument(
        '--version',
        action='version',
        version='QMT Downloader v1.0.0'
    )

    return parser.parse_args()


def create_auto_tasks() -> List[DownloadTask]:
    """创建自动模式任务"""
    return [
        # 热门大盘股 - 日线数据
        DownloadTask(
            symbols=['000001.SZ', '000002.SZ', '600000.SH', '600036.SH', '600519.SH'],
            frequency='1d',
            start_date='2024-01-01',
            end_date=datetime.now().strftime('%Y-%m-%d'),
            output_dir='downloads/popular_stocks/daily',
            validate_data=True
        ),
        # 活跃股票 - 小时数据
        DownloadTask(
            symbols=['000001.SZ', '600036.SH', '300001.SZ', '002415.SZ', '000858.SZ'],
            frequency='1h',
            start_date=datetime.now() - timedelta(days=7),
            end_date=datetime.now().strftime('%Y-%m-%d'),
            output_dir='downloads/active_stocks/hourly',
            validate_data=True
        ),
        # 高频关注股 - 分钟数据
        DownloadTask(
            symbols=['000001.SZ', '600036.SH'],
            frequency='1m',
            start_date=datetime.now() - timedelta(days=3),
            end_date=datetime.now().strftime('%Y-%m-%d'),
            output_dir='downloads/high_frequency/minute',
            validate_data=True
        ),
        # 实时股票 - tick数据
        DownloadTask(
            symbols=['000001.SZ', '600036.SH'],
            frequency='tick',
            start_date=datetime.now().strftime('%Y-%m-%d'),
            end_date=datetime.now().strftime('%Y-%m-%d'),
            output_dir='downloads/real_time/tick',
            validate_data=False
        )
    ]


def load_config(config_file: str) -> List[DownloadTask]:
    """从配置文件加载任务"""
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)

        tasks = []
        for task_config in config.get('tasks', []):
            task = DownloadTask(**task_config)
            tasks.append(task)

        return tasks
    except Exception as e:
        raise ValueError(f"配置文件加载失败: {e}")


def main():
    """主函数"""
    args = parse_arguments()

    # 设置日志级别
    if args.verbose:
        logging.getLogger('QMTDownloader').setLevel(logging.DEBUG)

    # 创建下载器
    downloader = QMTDownloader()

    try:
        # 处理特殊命令
        if args.list_stocks:
            downloader.list_available_stocks()
            return

        if args.market_status:
            downloader.get_market_status()
            return

        # 创建下载任务
        tasks = []

        if args.auto:
            # 自动模式
            tasks = create_auto_tasks()
            downloader.logger.info(f"🤖️ 自动模式：创建 {len(tasks)} 个任务")

        elif args.config:
            # 配置文件模式
            tasks = load_config(args.config)
            downloader.logger.info(f"📄 配置文件模式：加载 {len(tasks)} 个任务")

        else:
            # 命令行模式
            if not args.symbols:
                downloader.logger.error("❌ 请指定股票代码或使用 --auto 模式")
                return

            # 确定日期范围
            end_date = args.end_date or datetime.now().strftime('%Y-%m-%d')
            start_date = args.start_date or (datetime.now() - timedelta(days=args.days)).strftime('%Y-%m-%d')

            task = DownloadTask(
                symbols=args.symbols,
                frequency=args.frequency,
                start_date=start_date,
                end_date=end_date,
                output_dir=args.output_dir,
                max_workers=args.max_workers,
                delay=args.delay,
                validate_data=not args.no_validate
            )
            tasks.append(task)

        # 执行下载
        if len(tasks) == 1:
            # 单任务执行
            results = downloader.download_data(tasks[0])
            success_count = results['success_count']
            total_records = results['total_records']

            downloader.logger.info(f"🎯 下载完成:")
            downloader.logger.info(f"   - 成功股票: {success_count}/{len(tasks[0].symbols)}")
            downloader.logger.info(f"   - 总记录数: {total_records:,}")

            if results['failed_symbols']:
                downloader.logger.warning(f"   - 失败股票: {results['failed_symbols']}")

        else:
            # 并行执行
            results = downloader.download_batch_parallel(tasks)

            success_count = sum(r.get('success_count', 0) for r in results.values())
            total_records = sum(r.get('total_records', 0) for r in results.values())

            downloader.logger.info(f"🎯 批量下载完成:")
            downloader.logger.info(f"   - 成功任务: {sum(1 for r in results.values() if r.get('success_count', 0) > 0)}/{len(tasks)}")
            downloader.logger.info(f"   - 成功股票: {success_count}")
            downloader.logger.info(f"   - 总记录数: {total_records:,}")

        # 保存摘要
        if args.summary:
            downloader.save_download_summary(results, args.summary)

        downloader.logger.info("🎉 所有下载任务完成！")

    except KeyboardInterrupt:
        downloader.logger.info("⚠️ 用户中断下载")

    except Exception as e:
        downloader.logger.error(f"❌ 下载失败: {e}")
        raise

    finally:
        downloader.logger.info("📝 程序结束")


if __name__ == "__main__":
    main()