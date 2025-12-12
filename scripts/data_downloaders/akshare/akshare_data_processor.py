#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare数据处理器和格式转换模块
================================

负责将AKShare下载的数据转换为Qlib标准格式，并提供数据存储、索引和查询功能。

主要功能：
- 数据格式标准化（AKShare -> Qlib）
- 多种存储格式支持（CSV、Parquet、HDF5）
- 数据索引和元数据管理
- 高效数据查询接口
- 数据验证和清洗

作者: Claude Code AI Assistant
版本: v1.0
更新时间: 2025-12-11
"""

import os
import json
import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
import pyarrow as pa
import pyarrow.parquet as pq

# Qlib相关导入
try:
    import qlib
    from qlib.constant import REG_CN
    from qlib.data import D
    from qlib.data.dataset import DatasetH
    from qlib.data.dataset.handler import DataHandlerLP
except ImportError:
    print("⚠️  Qlib未安装，部分功能将受限")

# 日志配置
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ProcessingConfig:
    """数据处理配置"""
    # 存储配置
    base_dir: str = "E:/Database/.qlib/akshare_processed"
    save_format: str = "parquet"  # csv, parquet, hdf5
    compress: bool = True
    chunk_size: int = 10000  # 分块处理大小

    # 格式转换配置
    date_column: str = "date"
    symbol_column: str = "symbol"
    price_columns: List[str] = None
    volume_column: str = "volume"

    # 数据质量配置
    remove_duplicates: bool = True
    fill_missing: bool = True
    validate_prices: bool = True
    min_price: float = 0.01
    max_price_change: float = 0.5  # 最大涨跌幅

    # 索引配置
    create_index: bool = True
    index_db_path: str = "data_index.db"

    def __post_init__(self):
        if self.price_columns is None:
            self.price_columns = ["open", "high", "low", "close"]


class DataIndexManager:
    """数据索引管理器"""

    def __init__(self, index_db_path: str):
        self.index_db_path = index_db_path
        self.connection = None
        self._init_database()

    def _init_database(self):
        """初始化数据库"""
        self.connection = sqlite3.connect(self.index_db_path)
        self._create_tables()

    def _create_tables(self):
        """创建索引表"""
        cursor = self.connection.cursor()

        # 数据文件索引表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS data_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT UNIQUE NOT NULL,
                file_name TEXT NOT NULL,
                category TEXT NOT NULL,
                symbol TEXT,
                frequency TEXT,
                start_date TEXT,
                end_date TEXT,
                rows_count INTEGER,
                file_size_mb REAL,
                created_time TEXT,
                last_modified TEXT,
                format TEXT,
                checksum TEXT
            )
        ''')

        # 股票基本信息表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS instruments (
                symbol TEXT PRIMARY KEY,
                name TEXT,
                market TEXT,
                industry TEXT,
                sector TEXT,
                list_date TEXT,
                status TEXT,
                created_time TEXT
            )
        ''')

        # 数据更新日志表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS update_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operation TEXT NOT NULL,
                category TEXT,
                symbol TEXT,
                file_count INTEGER,
                rows_count INTEGER,
                status TEXT,
                error_message TEXT,
                created_time TEXT
            )
        ''')

        self.connection.commit()

    def add_data_file(self, file_info: Dict[str, Any]):
        """添加数据文件索引"""
        cursor = self.connection.cursor()
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO data_files
                (file_path, file_name, category, symbol, frequency,
                 start_date, end_date, rows_count, file_size_mb,
                 created_time, last_modified, format, checksum)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                file_info.get('file_path'),
                file_info.get('file_name'),
                file_info.get('category'),
                file_info.get('symbol'),
                file_info.get('frequency'),
                file_info.get('start_date'),
                file_info.get('end_date'),
                file_info.get('rows_count'),
                file_info.get('file_size_mb'),
                file_info.get('created_time'),
                file_info.get('last_modified'),
                file_info.get('format'),
                file_info.get('checksum')
            ))
            self.connection.commit()
        except Exception as e:
            logger.error(f"添加文件索引失败: {e}")

    def query_files(self, category: str = None, symbol: str = None,
                    frequency: str = None, start_date: str = None,
                    end_date: str = None) -> List[Dict[str, Any]]:
        """查询数据文件"""
        cursor = self.connection.cursor()
        query = "SELECT * FROM data_files WHERE 1=1"
        params = []

        if category:
            query += " AND category = ?"
            params.append(category)

        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)

        if frequency:
            query += " AND frequency = ?"
            params.append(frequency)

        if start_date:
            query += " AND end_date >= ?"
            params.append(start_date)

        if end_date:
            query += " AND start_date <= ?"
            params.append(end_date)

        cursor.execute(query, params)
        columns = [description[0] for description in cursor.description]
        results = []

        for row in cursor.fetchall():
            results.append(dict(zip(columns, row)))

        return results

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        cursor = self.connection.cursor()

        # 文件统计
        cursor.execute("SELECT category, COUNT(*) FROM data_files GROUP BY category")
        category_stats = dict(cursor.fetchall())

        # 总数据量
        cursor.execute("SELECT SUM(rows_count), SUM(file_size_mb) FROM data_files")
        total_rows, total_size = cursor.fetchone()

        # 时间范围
        cursor.execute("SELECT MIN(start_date), MAX(end_date) FROM data_files WHERE start_date IS NOT NULL")
        date_range = cursor.fetchone()

        return {
            "total_files": sum(category_stats.values()),
            "total_rows": total_rows or 0,
            "total_size_mb": total_size or 0,
            "category_distribution": category_stats,
            "date_range": date_range
        }


class AKShareDataProcessor:
    """AKShare数据处理器"""

    def __init__(self, config: ProcessingConfig = None):
        self.config = config or ProcessingConfig()
        self.index_manager = DataIndexManager(
            os.path.join(self.config.base_dir, self.config.index_db_path)
        )
        self.setup_directories()

        # 列名映射（AKShare -> Qlib）
        self.column_mapping = {
            '日期': 'date',
            '时间': 'date',
            'trade_date': 'date',
            '日期时间': 'date',
            '股票代码': 'symbol',
            '代码': 'symbol',
            'ts_code': 'symbol',
            '名称': 'name',
            '简称': 'name',
            '开盘': 'open',
            '开盘价': 'open',
            'open': 'open',
            '收盘': 'close',
            '收盘价': 'close',
            'close': 'close',
            '最高': 'high',
            '最高价': 'high',
            'high': 'high',
            '最低': 'low',
            '最低价': 'low',
            'low': 'low',
            '成交量': 'volume',
            'volume': 'volume',
            'vol': 'volume',
            '成交额': 'amount',
            'amount': 'amount',
            '成交额(元)': 'amount',
            '涨跌幅': 'change_pct',
            '涨跌额': 'change_amount',
            '振幅': 'amplitude',
            '换手率': 'turnover',
            '换手率(%)': 'turnover'
        }

    def setup_directories(self):
        """设置目录结构"""
        self.base_dir = Path(self.config.base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

        # 创建数据目录
        self.raw_data_dir = self.base_dir / "raw_data"
        self.processed_data_dir = self.base_dir / "processed_data"
        self.instruments_dir = self.base_dir / "instruments"
        self.calendars_dir = self.base_dir / "calendars"

        for directory in [self.raw_data_dir, self.processed_data_dir,
                         self.instruments_dir, self.calendars_dir]:
            directory.mkdir(exist_ok=True)

        # 创建分类子目录
        categories = ["stocks", "futures", "funds", "indices", "macros", "sectors"]
        for category in categories:
            (self.processed_data_dir / category).mkdir(exist_ok=True)

        logger.info(f"数据处理目录创建完成: {self.base_dir}")

    def standardize_dataframe(self, df: pd.DataFrame, category: str = "unknown") -> pd.DataFrame:
        """标准化DataFrame格式"""
        if df.empty:
            return df

        # 复制数据避免修改原数据
        df_std = df.copy()

        # 1. 列名标准化
        df_std = df_std.rename(columns=self.column_mapping)

        # 2. 日期列处理
        date_columns = ['date', 'datetime', 'time']
        for col in date_columns:
            if col in df_std.columns:
                try:
                    df_std['date'] = pd.to_datetime(df_std[col])
                    if col != 'date':
                        df_std = df_std.drop(columns=[col])
                    break
                except:
                    continue

        # 3. 股票代码标准化
        if 'symbol' in df_std.columns:
            df_std['symbol'] = df_std['symbol'].astype(str)
            # 移除后缀，统一格式
            df_std['symbol'] = df_std['symbol'].str.replace('.SH', '.SS')
            df_std['symbol'] = df_std['symbol'].str.replace('.SZ', '.SZ')

        # 4. 价格数据处理
        for col in ['open', 'high', 'low', 'close']:
            if col in df_std.columns:
                df_std[col] = pd.to_numeric(df_std[col], errors='coerce')
                # 移除异常值
                if self.config.validate_prices:
                    df_std[col] = df_std[col].clip(
                        lower=self.config.min_price,
                        upper=df_std[col].quantile(0.999)
                    )

        # 5. 成交量数据处理
        if 'volume' in df_std.columns:
            df_std['volume'] = pd.to_numeric(df_std['volume'], errors='coerce')
            df_std['volume'] = df_std['volume'].fillna(0)

        # 6. 成交额数据处理
        if 'amount' in df_std.columns:
            df_std['amount'] = pd.to_numeric(df_std['amount'], errors='coerce')
            df_std['amount'] = df_std['amount'].fillna(0)

        # 7. 百分比数据处理
        pct_columns = ['change_pct', 'amplitude', 'turnover']
        for col in pct_columns:
            if col in df_std.columns:
                df_std[col] = pd.to_numeric(df_std[col], errors='coerce')
                # 转换为小数形式
                if df_std[col].abs().max() > 1:
                    df_std[col] = df_std[col] / 100

        # 8. 数据清洗
        if self.config.remove_duplicates:
            # 基于日期和股票代码去重
            subset_cols = []
            if 'date' in df_std.columns:
                subset_cols.append('date')
            if 'symbol' in df_std.columns:
                subset_cols.append('symbol')

            if subset_cols:
                df_std = df_std.drop_duplicates(subset=subset_cols, keep='last')

        # 9. 排序
        if 'date' in df_std.columns:
            sort_cols = ['date']
            if 'symbol' in df_std.columns:
                sort_cols.append('symbol')
            df_std = df_std.sort_values(sort_cols).reset_index(drop=True)

        # 10. 添加元数据
        df_std.attrs['category'] = category
        df_std.attrs['processed_time'] = datetime.now().isoformat()
        df_std.attrs['processor_version'] = '1.0'

        return df_std

    def convert_to_qlib_format(self, df: pd.DataFrame,
                              frequency: str = 'daily') -> pd.DataFrame:
        """转换为Qlib标准格式"""
        if df.empty:
            return df

        # Qlib标准列
        qlib_columns = ['date', 'instrument', 'open', 'high', 'low', 'close', 'volume', 'amount']

        # 创建Qlib格式DataFrame
        qlib_df = pd.DataFrame()

        # 日期列
        if 'date' in df.columns:
            qlib_df['date'] = df['date']
        else:
            logger.warning("数据中缺少日期列")
            return pd.DataFrame()

        # 股票代码列
        if 'symbol' in df.columns:
            qlib_df['instrument'] = df['symbol']
        else:
            # 如果没有股票代码，使用默认值
            qlib_df['instrument'] = 'UNKNOWN'

        # OHLCV数据
        price_mapping = {
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close'
        }

        for qlib_col, data_col in price_mapping.items():
            if data_col in df.columns:
                qlib_df[qlib_col] = df[data_col]
            else:
                # 如果缺少某些价格数据，用收盘价填充
                if 'close' in df.columns:
                    qlib_df[qlib_col] = df['close']
                else:
                    logger.warning(f"缺少价格数据: {data_col}")
                    return pd.DataFrame()

        # 成交量
        if 'volume' in df.columns:
            qlib_df['volume'] = df['volume']
        else:
            qlib_df['volume'] = 0

        # 成交额
        if 'amount' in df.columns:
            qlib_df['amount'] = df['amount']
        else:
            # 如果没有成交额，用成交量*收盘价估算
            qlib_df['amount'] = qlib_df['volume'] * qlib_df['close']

        # 确保数据完整性
        qlib_df = qlib_df.dropna(subset=['date', 'instrument', 'close'])
        qlib_df = qlib_df.reset_index(drop=True)

        return qlib_df[qlib_columns]

    def save_dataframe(self, df: pd.DataFrame, file_path: str,
                      category: str = "unknown", symbol: str = None,
                      frequency: str = "daily") -> Dict[str, Any]:
        """保存DataFrame到文件"""
        file_info = {}

        try:
            # 确保目录存在
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)

            # 保存数据
            if self.config.save_format == "csv":
                df.to_csv(file_path, index=False, encoding='utf-8-sig')
            elif self.config.save_format == "parquet":
                df.to_parquet(file_path, index=False, compression='snappy')
            elif self.config.save_format == "hdf5":
                df.to_hdf(file_path, key='data', mode='w', complevel=9)

            # 获取文件信息
            file_stat = Path(file_path).stat()

            # 计算日期范围
            date_range = self._get_date_range(df)

            file_info = {
                'file_path': str(Path(file_path).absolute()),
                'file_name': Path(file_path).name,
                'category': category,
                'symbol': symbol,
                'frequency': frequency,
                'start_date': date_range[0],
                'end_date': date_range[1],
                'rows_count': len(df),
                'file_size_mb': file_stat.st_size / (1024 * 1024),
                'created_time': datetime.now().isoformat(),
                'last_modified': datetime.fromtimestamp(file_stat.st_mtime).isoformat(),
                'format': self.config.save_format,
                'checksum': self._calculate_checksum(df)
            }

            # 添加到索引
            if self.config.create_index:
                self.index_manager.add_data_file(file_info)

            logger.info(f"数据已保存: {file_path} ({file_info['rows_count']} 行, {file_info['file_size_mb']:.2f} MB)")
            return file_info

        except Exception as e:
            logger.error(f"保存数据失败: {e}")
            return file_info

    def _get_date_range(self, df: pd.DataFrame) -> Tuple[str, str]:
        """获取数据日期范围"""
        if 'date' in df.columns and not df.empty:
            min_date = df['date'].min().strftime('%Y-%m-%d')
            max_date = df['date'].max().strftime('%Y-%m-%d')
            return min_date, max_date
        return None, None

    def _calculate_checksum(self, df: pd.DataFrame) -> str:
        """计算数据校验和"""
        try:
            # 使用数据内容的哈希值作为校验和
            data_str = df.to_string()
            return str(hash(data_str))
        except:
            return ""

    def process_file(self, input_file: str, output_dir: str = None,
                    category: str = "unknown") -> Dict[str, Any]:
        """处理单个数据文件"""
        input_path = Path(input_file)
        if not input_path.exists():
            raise FileNotFoundError(f"文件不存在: {input_file}")

        try:
            # 读取原始数据
            if input_path.suffix.lower() == '.csv':
                df = pd.read_csv(input_file, encoding='utf-8-sig')
            elif input_path.suffix.lower() == '.parquet':
                df = pd.read_parquet(input_path)
            elif input_path.suffix.lower() in ['.h5', '.hdf5']:
                df = pd.read_hdf(input_path, key='data')
            else:
                raise ValueError(f"不支持的文件格式: {input_path.suffix}")

            logger.info(f"读取文件: {input_file} ({len(df)} 行)")

            # 数据标准化
            df_std = self.standardize_dataframe(df, category)

            # 转换为Qlib格式（如果是股票数据）
            if category in ['stocks', '股票数据']:
                df_qlib = self.convert_to_qlib_format(df_std)
                output_df = df_qlib
            else:
                output_df = df_std

            # 确定输出路径
            if output_dir is None:
                output_dir = self.processed_data_dir / category

            output_file = Path(output_dir) / f"{input_path.stem}_processed.{self.config.save_format}"

            # 保存处理后的数据
            file_info = self.save_dataframe(output_df, str(output_file), category)

            # 添加原始文件信息
            file_info['original_file'] = str(input_path)
            file_info['original_size_mb'] = input_path.stat().st_size / (1024 * 1024)

            return file_info

        except Exception as e:
            logger.error(f"处理文件失败 {input_file}: {e}")
            raise

    def process_directory(self, input_dir: str, output_dir: str = None,
                         pattern: str = "*.csv") -> List[Dict[str, Any]]:
        """批量处理目录中的文件"""
        input_path = Path(input_dir)
        if not input_path.exists():
            raise FileNotFoundError(f"目录不存在: {input_dir}")

        files = list(input_path.glob(pattern))
        logger.info(f"找到 {len(files)} 个文件需要处理")

        results = []
        for file_path in files:
            try:
                result = self.process_file(str(file_path), output_dir)
                results.append(result)
            except Exception as e:
                logger.error(f"处理文件失败 {file_path}: {e}")
                results.append({
                    'file_path': str(file_path),
                    'status': 'failed',
                    'error': str(e)
                })

        return results

    def create_qlib_instruments(self, stock_list: List[str]):
        """创建Qlib格式的股票列表"""
        instruments_dir = Path(self.instruments_dir)
        instruments_dir.mkdir(exist_ok=True)

        # 分离不同市场的股票
        sh_stocks = [s for s in stock_list if s.endswith('.SH') or s.startswith('6')]
        sz_stocks = [s for s in stock_list if s.endswith('.SZ') or s.startswith(('0', '3'))]

        # 创建沪深A股列表
        all_stocks = pd.DataFrame({
            'instrument': stock_list,
            'market': ['SH' if s.endswith('.SH') or s.startswith('6') else 'SZ' for s in stock_list],
            'name': [f'Stock_{s}' for s in stock_list],
            'sector': '股票',
            'industry': '未知',
            'list_date': '20100101',
            'status': 'Active'
        })

        # 保存为CSV格式
        instruments_file = instruments_dir / "all_stocks.csv"
        all_stocks.to_csv(instruments_file, index=False, encoding='utf-8-sig')

        # 创建Qlib格式
        qlib_instruments = {}
        for stock in stock_list:
            market = 'SH' if stock.endswith('.SH') or stock.startswith('6') else 'SZ'
            qlib_instruments[stock] = {
                'market': market,
                'name': f'Stock_{stock}',
                'sector': '股票'
            }

        # 保存为JSON格式
        qlib_file = instruments_dir / "instruments.json"
        with open(qlib_file, 'w', encoding='utf-8') as f:
            json.dump(qlib_instruments, f, ensure_ascii=False, indent=2)

        logger.info(f"股票列表已创建: {len(stock_list)} 只股票")

    def generate_processing_report(self, results: List[Dict[str, Any]]) -> str:
        """生成处理报告"""
        try:
            total_files = len(results)
            successful_files = sum(1 for r in results if r.get('status') != 'failed')
            total_rows = sum(r.get('rows_count', 0) for r in results)
            total_size_mb = sum(r.get('file_size_mb', 0) for r in results)

            report = {
                "processing_summary": {
                    "total_files": total_files,
                    "successful_files": successful_files,
                    "failed_files": total_files - successful_files,
                    "success_rate": successful_files / total_files * 100 if total_files > 0 else 0,
                    "total_rows": total_rows,
                    "total_size_mb": total_size_mb
                },
                "configuration": asdict(self.config),
                "processing_time": datetime.now().isoformat(),
                "file_details": results
            }

            # 保存报告
            report_path = self.base_dir / f"processing_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)

            logger.info(f"处理报告已保存: {report_path}")
            return str(report_path)

        except Exception as e:
            logger.error(f"生成处理报告失败: {e}")
            return ""

    def get_data_index_info(self) -> Dict[str, Any]:
        """获取数据索引信息"""
        return self.index_manager.get_statistics()


def main():
    """主函数 - 演示数据处理器使用"""
    import argparse

    parser = argparse.ArgumentParser(description='AKShare数据处理器')
    parser.add_argument('--input-dir', type=str, required=True, help='输入数据目录')
    parser.add_argument('--output-dir', type=str, help='输出数据目录')
    parser.add_argument('--category', type=str, default='stocks', help='数据分类')
    parser.add_argument('--pattern', type=str, default='*.csv', help='文件匹配模式')
    parser.add_argument('--format', type=str, choices=['csv', 'parquet'], default='parquet', help='输出格式')

    args = parser.parse_args()

    # 创建处理器配置
    config = ProcessingConfig(
        base_dir=args.output_dir or "processed_data",
        save_format=args.format,
        compress=True,
        create_index=True
    )

    # 创建处理器
    processor = AKShareDataProcessor(config)

    print("AKShare数据处理器")
    print("="*50)
    print(f"输入目录: {args.input_dir}")
    print(f"输出目录: {config.base_dir}")
    print(f"数据分类: {args.category}")
    print(f"保存格式: {config.save_format}")

    try:
        # 批量处理文件
        results = processor.process_directory(
            args.input_dir,
            pattern=args.pattern
        )

        # 生成处理报告
        report_path = processor.generate_processing_report(results)

        # 显示统计信息
        successful = sum(1 for r in results if r.get('status') != 'failed')
        total = len(results)

        print(f"\n处理完成:")
        print(f"总文件数: {total}")
        print(f"成功处理: {successful}")
        print(f"处理失败: {total - successful}")
        print(f"成功率: {successful/total*100:.2f}%")
        print(f"报告文件: {report_path}")

        # 显示索引信息
        index_info = processor.get_data_index_info()
        print(f"\n索引统计:")
        print(f"总文件数: {index_info['total_files']}")
        print(f"总行数: {index_info['total_rows']:,}")
        print(f"总大小: {index_info['total_size_mb']:.2f} MB")

    except Exception as e:
        logger.error(f"数据处理失败: {e}")
        raise


if __name__ == "__main__":
    main()