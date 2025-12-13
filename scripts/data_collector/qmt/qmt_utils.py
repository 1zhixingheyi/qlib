#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT数据下载工具集

提供各种实用的QMT数据下载和管理工具
"""

import os
import sys
import json
import shutil
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Union
import logging
from tqdm import tqdm

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR))

from simple_qmt_downloader import SimpleQMTDownloader


class QMTDataTools:
    """QMT数据工具集"""

    def __init__(self, qmt_path: str = None, session_id: int = 0):
        """
        初始化工具集

        Parameters
        ----------
        qmt_path : str, optional
            QMT安装路径
        session_id : int, default 0
            QMT会话ID
        """
        self.downloader = SimpleQMTDownloader(qmt_path, session_id)
        self.logger = self._setup_logger()

    def _setup_logger(self):
        """设置日志"""
        logger = logging.getLogger("QMTDataTools")
        logger.setLevel(logging.INFO)

        # 文件处理器
        log_file = Path("./logs/qmt_download.log")
        log_file.parent.mkdir(exist_ok=True)

        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        return logger

    def download_full_day_data(
        self,
        symbols: List[str],
        date: str = None,
        frequencies: List[str] = None,
        save_dir: str = "./daily_data"
    ):
        """
        下载指定日期的全频率数据

        Parameters
        ----------
        symbols : List[str]
            股票代码列表
        date : str, optional
            日期，格式：YYYY-MM-DD，默认为今天
        frequencies : List[str], optional
            频率列表，默认：['tick', '1m', '5m', '15m', '30m']
        save_dir : str, default "./daily_data"
            保存目录
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        if frequencies is None:
            frequencies = ['1m', '5m', '15m', '30m']  # 排除tick避免数据过大

        self.logger.info(f"开始下载 {date} 全频率数据: {frequencies}")

        save_path = Path(save_dir) / date.replace('-', '')
        save_path.mkdir(parents=True, exist_ok=True)

        for freq in frequencies:
            self.logger.info(f"下载 {freq} 数据...")
            try:
                data = self.downloader.download_data(
                    symbols=symbols,
                    frequency=freq,
                    start_date=date,
                    end_date=date,
                    save_dir=str(save_path)
                )
                self.logger.info(f"{freq} 数据下载完成: {len(data)} 只股票")
            except Exception as e:
                self.logger.error(f"{freq} 数据下载失败: {e}")

    def batch_download_days(
        self,
        symbols: List[str],
        start_date: str,
        end_date: str,
        frequencies: List[str] = None,
        save_dir: str = "./batch_data"
    ):
        """
        批量下载多日数据

        Parameters
        ----------
        symbols : List[str]
            股票代码列表
        start_date : str
            开始日期，格式：YYYY-MM-DD
        end_date : str
            结束日期，格式：YYYY-MM-DD
        frequencies : List[str], optional
            频率列表
        save_dir : str, default "./batch_data"
            保存目录
        """
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')

        date_list = []
        current_dt = start_dt
        while current_dt <= end_dt:
            # 跳过周末
            if current_dt.weekday() < 5:
                date_list.append(current_dt.strftime('%Y-%m-%d'))
            current_dt += timedelta(days=1)

        self.logger.info(f"批量下载 {len(date_list)} 个交易日的数据")

        for i, date in enumerate(date_list, 1):
            self.logger.info(f"第 {i}/{len(date_list)} 天: {date}")
            try:
                self.download_full_day_data(
                    symbols=symbols,
                    date=date,
                    frequencies=frequencies,
                    save_dir=save_dir
                )
            except Exception as e:
                self.logger.error(f"下载 {date} 数据失败: {e}")

    def check_data_quality(self, data_dir: str) -> Dict:
        """
        检查数据质量

        Parameters
        ----------
        data_dir : str
            数据目录

        Returns
        -------
        Dict
            质量检查报告
        """
        data_path = Path(data_dir)
        if not data_path.exists():
            self.logger.error(f"数据目录不存在: {data_dir}")
            return {}

        report = {
            'total_files': 0,
            'total_size_mb': 0,
            'frequencies': {},
            'issues': []
        }

        # 遍历频率目录
        for freq_dir in data_path.iterdir():
            if not freq_dir.is_dir():
                continue

            freq = freq_dir.name
            freq_report = {
                'file_count': 0,
                'total_size_mb': 0,
                'data_points': 0,
                'date_range': {},
                'null_values': 0,
                'issues': []
            }

            # 遍历文件
            for file_path in freq_dir.glob("*.csv"):
                try:
                    file_size = file_path.stat().st_size / 1024 / 1024  # MB
                    df = pd.read_csv(file_path)

                    freq_report['file_count'] += 1
                    freq_report['total_size_mb'] += file_size
                    freq_report['data_points'] += len(df)

                    # 检查数据质量
                    if df.empty:
                        freq_report['issues'].append(f"{file_path.name}: 空文件")
                        continue

                    # 检查空值
                    null_count = df.isnull().sum().sum()
                    freq_report['null_values'] += null_count

                    # 时间范围
                    if 'datetime' in df.columns:
                        df['datetime'] = pd.to_datetime(df['datetime'])
                        min_date = df['datetime'].min()
                        max_date = df['datetime'].max()
                        freq_report['date_range'][file_path.name] = {
                            'start': str(min_date),
                            'end': str(max_date)
                        }

                    # 价格逻辑检查
                    if all(col in df.columns for col in ['open', 'high', 'low', 'close']):
                        invalid_prices = (
                            (df['high'] < df['low']) |
                            (df['high'] < df['open']) |
                            (df['high'] < df['close'])
                        ).sum()
                        if invalid_prices > 0:
                            freq_report['issues'].append(
                                f"{file_path.name}: {invalid_prices} 个价格逻辑错误"
                            )

                except Exception as e:
                    freq_report['issues'].append(f"{file_path.name}: 读取失败 - {e}")

            report['frequencies'][freq] = freq_report
            report['total_files'] += freq_report['file_count']
            report['total_size_mb'] += freq_report['total_size_mb']

        # 生成质量报告
        self._generate_quality_report(report, data_path)

        return report

    def _generate_quality_report(self, report: Dict, data_path: Path):
        """生成质量报告文件"""
        report_file = data_path / "quality_report.json"

        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False, default=str)

            self.logger.info(f"质量报告已保存到: {report_file}")

            # 打印摘要
            print("\n📊 数据质量报告摘要:")
            print(f"总文件数: {report['total_files']}")
            print(f"总大小: {report['total_size_mb']:.2f} MB")

            for freq, freq_report in report['frequencies'].items():
                print(f"\n{freq}:")
                print(f"  文件数: {freq_report['file_count']}")
                print(f"  数据点: {freq_report['data_points']:,}")
                print(f"  空值: {freq_report['null_values']}")
                if freq_report['issues']:
                    print(f"  问题数: {len(freq_report['issues'])}")

        except Exception as e:
            self.logger.error(f"保存质量报告失败: {e}")

    def merge_data_files(
        self,
        data_dir: str,
        frequency: str,
        output_file: str = None
    ):
        """
        合并同一频率的所有数据文件

        Parameters
        ----------
        data_dir : str
            数据目录
        frequency : str
            数据频率
        output_file : str, optional
            输出文件路径
        """
        freq_dir = Path(data_dir) / frequency
        if not freq_dir.exists():
            self.logger.error(f"频率目录不存在: {freq_dir}")
            return

        if output_file is None:
            output_file = freq_dir / f"merged_{frequency}.csv"

        self.logger.info(f"开始合并 {frequency} 数据...")

        all_data = []
        file_count = 0

        for file_path in tqdm(list(freq_dir.glob("*.csv")), desc="合并文件"):
            try:
                df = pd.read_csv(file_path)
                if not df.empty:
                    all_data.append(df)
                    file_count += 1
            except Exception as e:
                self.logger.warning(f"读取文件失败 {file_path}: {e}")

        if all_data:
            merged_df = pd.concat(all_data, ignore_index=True)

            # 按时间排序
            if 'datetime' in merged_df.columns:
                merged_df['datetime'] = pd.to_datetime(merged_df['datetime'])
                merged_df = merged_df.sort_values(['symbol', 'datetime'])

            merged_df.to_csv(output_file, index=False)
            self.logger.info(f"合并完成: {len(merged_df)} 行数据，保存到 {output_file}")
        else:
            self.logger.warning("没有可合并的数据")

    def create_symbol_list(
        self,
        sectors: List[str] = None,
        save_path: str = "./symbol_lists"
    ):
        """
        创建各种板块的股票列表

        Parameters
        ----------
        sectors : List[str], optional
            板块列表，默认：['沪深A股', '上证主板', '深证主板', '创业板']
        save_path : str, default "./symbol_lists"
            保存路径
        """
        if sectors is None:
            sectors = ['沪深A股', '上证主板', '深证主板', '创业板']

        save_dir = Path(save_path)
        save_dir.mkdir(parents=True, exist_ok=True)

        for sector in sectors:
            try:
                self.logger.info(f"获取 {sector} 股票列表...")
                stocks = self.downloader.get_stock_list()

                # 根据板块过滤
                if sector == '上证主板':
                    filtered = [s for s in stocks if s.endswith('.SH') and s.split('.')[1].startswith('6')]
                elif sector == '深证主板':
                    filtered = [s for s in stocks if s.endswith('.SZ') and s.split('.')[1].startswith('0')]
                elif sector == '创业板':
                    filtered = [s for s in stocks if s.endswith('.SZ') and s.split('.')[1].startswith('3')]
                else:
                    filtered = stocks

                # 保存股票列表
                sector_file = save_dir / f"{sector}.txt"
                with open(sector_file, 'w', encoding='utf-8') as f:
                    for stock in sorted(filtered):
                        f.write(f"{stock}\n")

                self.logger.info(f"{sector}: {len(filtered)} 只股票 -> {sector_file}")

            except Exception as e:
                self.logger.error(f"获取 {sector} 股票列表失败: {e}")

    def backup_data(self, source_dir: str, backup_dir: str = "./backups"):
        """
        备份数据

        Parameters
        ----------
        source_dir : str
            源数据目录
        backup_dir : str, default "./backups"
            备份目录
        """
        source_path = Path(source_dir)
        if not source_path.exists():
            self.logger.error(f"源目录不存在: {source_dir}")
            return

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f"qmt_backup_{timestamp}"
        backup_path = Path(backup_dir) / backup_name

        try:
            self.logger.info(f"开始备份数据到 {backup_path}")
            shutil.copytree(source_path, backup_path)
            self.logger.info("备份完成")

            # 压缩备份
            backup_zip = Path(backup_dir) / f"{backup_name}.zip"
            shutil.make_archive(str(backup_path), 'zip', str(backup_path))
            shutil.rmtree(backup_path)  # 删除未压缩的备份

            self.logger.info(f"压缩备份完成: {backup_zip}")

        except Exception as e:
            self.logger.error(f"备份失败: {e}")

    def cleanup_old_data(
        self,
        data_dir: str,
        days: int = 30,
        dry_run: bool = True
    ):
        """
        清理旧数据

        Parameters
        ----------
        data_dir : str
            数据目录
        days : int, default 30
            保留天数
        dry_run : bool, default True
            是否只演示不实际删除
        """
        data_path = Path(data_dir)
        if not data_path.exists():
            self.logger.error(f"数据目录不存在: {data_dir}")
            return

        cutoff_date = datetime.now() - timedelta(days=days)
        deleted_files = []
        deleted_size = 0

        for file_path in data_path.rglob("*.csv"):
            try:
                file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                if file_time < cutoff_date:
                    file_size = file_path.stat().st_size
                    deleted_files.append(file_path)
                    deleted_size += file_size

                    if not dry_run:
                        file_path.unlink()

            except Exception as e:
                self.logger.warning(f"处理文件失败 {file_path}: {e}")

        if deleted_files:
            action = "将删除" if dry_run else "已删除"
            self.logger.info(f"{action} {len(deleted_files)} 个文件，释放 {deleted_size/1024/1024:.2f} MB 空间")

            if dry_run:
                self.logger.info("这是演示模式，实际未删除文件。使用 dry_run=False 执行实际删除。")


def main():
    """主函数示例"""
    tools = QMTDataTools()

    # 1. 创建股票列表
    print("🔍 创建股票列表...")
    tools.create_symbol_list()

    # 2. 下载一日数据
    print("\n📥 下载今日数据...")
    stocks = ['000001.SZ', '600036.SH', '600519.SH']
    tools.download_full_day_data(
        symbols=stocks,
        date=datetime.now().strftime('%Y-%m-%d'),
        frequencies=['1m', '5m', '15m']
    )

    # 3. 检查数据质量
    print("\n✅ 检查数据质量...")
    tools.check_data_quality("./daily_data")

    # 4. 合并数据
    print("\n🔀 合并数据文件...")
    tools.merge_data_files("./daily_data", "1m")


if __name__ == "__main__":
    main()