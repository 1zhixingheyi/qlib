#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据格式验证器

验证下载的QMT数据是否符合qlib标准格式，提供格式检查、结构验证和示例生成功能。

作者: Claude Code Assistant
创建时间: 2024-12-09
"""

import os
import json
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
import argparse
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataFormatValidator:
    """数据格式验证器"""

    def __init__(self, data_dir: str = "qlib_data"):
        """
        初始化验证器

        Args:
            data_dir: 数据目录路径
        """
        self.data_dir = Path(data_dir)
        self.validation_results = {
            'directory_structure': {},
            'data_format': {},
            'file_integrity': {},
            'summary': {}
        }

        # qlib标准格式定义
        self.qlib_format_standards = {
            'daily': {
                'required_columns': ['date', 'open', 'high', 'low', 'close', 'volume', 'instrument'],
                'date_format': 'YYYY-MM-DD',
                'data_types': {
                    'date': 'datetime64[ns]',
                    'open': 'float64',
                    'high': 'float64',
                    'low': 'float64',
                    'close': 'float64',
                    'volume': 'int64',
                    'instrument': 'object'
                }
            },
            'minute': {
                'required_columns': ['date', 'open', 'high', 'low', 'close', 'volume', 'instrument'],
                'date_format': 'YYYY-MM-DD HH:MM:SS',
                'data_types': {
                    'date': 'datetime64[ns]',
                    'open': 'float64',
                    'high': 'float64',
                    'low': 'float64',
                    'close': 'float64',
                    'volume': 'int64',
                    'instrument': 'object'
                }
            },
            'tick': {
                'required_columns': ['date', 'price', 'volume', 'amount', 'instrument'],
                'date_format': 'YYYY-MM-DD HH:MM:SS',
                'data_types': {
                    'date': 'datetime64[ns]',
                    'price': 'float64',
                    'volume': 'int64',
                    'amount': 'float64',
                    'instrument': 'object'
                }
            }
        }

        logger.info(f"数据格式验证器初始化完成，数据目录: {self.data_dir}")

    def validate_directory_structure(self) -> dict:
        """验证qlib标准目录结构"""
        logger.info("开始验证目录结构...")

        expected_structure = {
            'instruments': '股票列表目录',
            'calendars': '交易日历目录',
            'features': '特征数据目录',
            'features/daily': '日线数据目录',
            'features/1min': '1分钟数据目录',
            'features/5min': '5分钟数据目录',
            'features/tick': 'tick数据目录',
            'format_examples': '格式示例目录'
        }

        structure_results = {
            'expected': expected_structure,
            'existing': {},
            'missing': [],
            'status': 'PASS'
        }

        for path, description in expected_structure.items():
            full_path = self.data_dir / path
            exists = full_path.exists() and full_path.is_dir()

            structure_results['existing'][path] = {
                'exists': exists,
                'description': description,
                'path': str(full_path)
            }

            if not exists:
                structure_results['missing'].append(path)
                structure_results['status'] = 'FAIL'

        self.validation_results['directory_structure'] = structure_results

        missing_count = len(structure_results['missing'])
        if missing_count == 0:
            logger.info("目录结构验证通过 ✓")
        else:
            logger.warning(f"目录结构验证失败，缺少 {missing_count} 个目录: {structure_results['missing']}")

        return structure_results

    def validate_data_format(self, period: str) -> dict:
        """
        验证特定周期的数据格式

        Args:
            period: 数据周期 (daily/1min/5min/tick)

        Returns:
            验证结果字典
        """
        logger.info(f"开始验证{period}数据格式...")

        period_dir = self.data_dir / "features" / period
        if not period_dir.exists():
            logger.warning(f"{period}数据目录不存在: {period_dir}")
            return {'status': 'FAIL', 'error': f'目录不存在: {period_dir}'}

        # 获取所有CSV文件
        csv_files = list(period_dir.glob("*.csv"))
        if not csv_files:
            logger.warning(f"{period}目录下没有找到CSV文件")
            return {'status': 'FAIL', 'error': '没有找到CSV文件'}

        # 选择文件进行验证（最多验证5个文件）
        files_to_validate = csv_files[:min(5, len(csv_files))]

        format_results = {
            'period': period,
            'total_files': len(csv_files),
            'validated_files': len(files_to_validate),
            'file_results': {},
            'format_standard': self.qlib_format_standards.get('minute' if period in ['1min', '5min'] else period),
            'status': 'PASS'
        }

        # 确定格式标准
        if period in ['1min', '5min']:
            standard_key = 'minute'
        elif period == 'daily':
            standard_key = 'daily'
        elif period == 'tick':
            standard_key = 'tick'
        else:
            standard_key = 'minute'

        standard = self.qlib_format_standards[standard_key]

        for csv_file in files_to_validate:
            file_result = self._validate_csv_file(csv_file, standard)
            format_results['file_results'][csv_file.name] = file_result

            if file_result['status'] == 'FAIL':
                format_results['status'] = 'FAIL'

        # 统计验证结果
        passed_files = sum(1 for result in format_results['file_results'].values() if result['status'] == 'PASS')
        logger.info(f"{period}数据格式验证完成: {passed_files}/{len(files_to_validate)} 文件通过验证")

        self.validation_results['data_format'][period] = format_results
        return format_results

    def _validate_csv_file(self, csv_file: Path, standard: dict) -> dict:
        """
        验证单个CSV文件格式

        Args:
            csv_file: CSV文件路径
            standard: 格式标准

        Returns:
            文件验证结果
        """
        try:
            # 读取CSV文件
            df = pd.read_csv(csv_file)

            file_result = {
                'status': 'PASS',
                'errors': [],
                'warnings': [],
                'info': {
                    'rows': len(df),
                    'columns': len(df.columns),
                    'column_names': list(df.columns)
                }
            }

            # 检查必需列
            required_columns = standard['required_columns']
            missing_columns = set(required_columns) - set(df.columns)

            if missing_columns:
                file_result['status'] = 'FAIL'
                file_result['errors'].append(f"缺少必需列: {missing_columns}")

            # 检查数据类型
            for col, expected_type in standard['data_types'].items():
                if col in df.columns:
                    try:
                        if expected_type == 'datetime64[ns]':
                            df[col] = pd.to_datetime(df[col])
                        elif expected_type in ['int64', 'float64']:
                            df[col] = pd.to_numeric(df[col], errors='coerce')

                        # 检查空值
                        null_count = df[col].isnull().sum()
                        if null_count > 0:
                            file_result['warnings'].append(f"{col}列包含 {null_count} 个空值")

                    except Exception as e:
                        file_result['warnings'].append(f"{col}列类型转换失败: {e}")

            # 检查数据逻辑
            if file_result['status'] == 'PASS':
                file_result = self._validate_data_logic(df, standard['required_columns'], file_result)

        except Exception as e:
            file_result = {
                'status': 'FAIL',
                'errors': [f"文件读取或处理失败: {e}"],
                'warnings': [],
                'info': {}
            }

        return file_result

    def _validate_data_logic(self, df: pd.DataFrame, required_columns: list, file_result: dict) -> dict:
        """
        验证数据逻辑性

        Args:
            df: 数据DataFrame
            required_columns: 必需列列表
            file_result: 当前验证结果

        Returns:
            更新后的验证结果
        """
        try:
            # 验证OHLC逻辑（适用于K线数据）
            ohlc_columns = ['open', 'high', 'low', 'close']
            available_ohlc = [col for col in ohlc_columns if col in df.columns]

            if len(available_ohlc) >= 4:
                # 检查high >= max(open, close) 和 low <= min(open, close)
                invalid_high = df['high'] < df[['open', 'close']].max(axis=1)
                invalid_low = df['low'] > df[['open', 'close']].min(axis=1)

                if invalid_high.any():
                    file_result['warnings'].append(f"发现 {invalid_high.sum()} 行high价格异常")

                if invalid_low.any():
                    file_result['warnings'].append(f"发现 {invalid_low.sum()} 行low价格异常")

            # 检查价格和成交量的合理性
            if 'volume' in df.columns and 'close' in df.columns:
                zero_volume = df['volume'] == 0
                if zero_volume.any():
                    file_result['warnings'].append(f"发现 {zero_volume.sum()} 行成交量为0")

            # 检查时间顺序
            if 'date' in df.columns:
                time_series = pd.to_datetime(df['date'])
                if not time_series.is_monotonic_increasing:
                    file_result['warnings'].append("时间序列不是严格递增的")

        except Exception as e:
            file_result['warnings'].append(f"数据逻辑验证失败: {e}")

        return file_result

    def generate_format_examples(self):
        """生成qlib标准格式示例"""
        logger.info("开始生成格式示例...")

        examples_dir = self.data_dir / "format_examples"
        examples_dir.mkdir(parents=True, exist_ok=True)

        # 生成日线数据示例
        self._generate_daily_example(examples_dir)

        # 生成分钟数据示例
        self._generate_minute_example(examples_dir)

        # 生成tick数据示例
        self._generate_tick_example(examples_dir)

        logger.info(f"格式示例生成完成，保存在: {examples_dir}")

    def _generate_daily_example(self, examples_dir: Path):
        """生成日线数据示例"""
        dates = pd.date_range('2024-01-01', '2024-01-10', freq='D')

        # 过滤交易日
        dates = dates[~dates.weekday.isin([5, 6])]  # 排除周末

        example_data = []
        for i, date in enumerate(dates):
            open_price = 10.0 + i * 0.1
            high_price = open_price + np.random.uniform(0, 0.5)
            low_price = open_price - np.random.uniform(0, 0.3)
            close_price = open_price + np.random.uniform(-0.2, 0.3)
            volume = np.random.randint(1000000, 5000000)

            example_data.append({
                'date': date.strftime('%Y-%m-%d'),
                'open': round(open_price, 2),
                'high': round(high_price, 2),
                'low': round(low_price, 2),
                'close': round(close_price, 2),
                'volume': volume,
                'instrument': '000001.SZ'
            })

        df = pd.DataFrame(example_data)
        df.to_csv(examples_dir / 'daily_example.csv', index=False, encoding='utf-8')

        logger.info("日线数据示例生成完成: daily_example.csv")

    def _generate_minute_example(self, examples_dir: Path):
        """生成分钟数据示例"""
        dates = pd.date_range('2024-01-02 09:30:00', '2024-01-02 15:00:00', freq='1min')

        # 过滤非交易时间
        dates = dates[
            (dates.time >= pd.Timestamp('09:30:00').time()) &
            (dates.time <= pd.Timestamp('11:30:00').time()) |
            (dates.time >= pd.Timestamp('13:00:00').time()) &
            (dates.time <= pd.Timestamp('15:00:00').time())
        ]

        example_data = []
        base_price = 10.0

        for date in dates:
            base_price += np.random.uniform(-0.01, 0.01)
            high_price = base_price + np.random.uniform(0, 0.02)
            low_price = base_price - np.random.uniform(0, 0.02)
            close_price = base_price + np.random.uniform(-0.01, 0.01)
            volume = np.random.randint(10000, 50000)

            example_data.append({
                'date': date.strftime('%Y-%m-%d %H:%M:%S'),
                'open': round(base_price, 2),
                'high': round(high_price, 2),
                'low': round(low_price, 2),
                'close': round(close_price, 2),
                'volume': volume,
                'instrument': '000001.SZ'
            })

        df = pd.DataFrame(example_data)
        df.to_csv(examples_dir / 'minute_example.csv', index=False, encoding='utf-8')

        logger.info("分钟数据示例生成完成: minute_example.csv")

    def _generate_tick_example(self, examples_dir: Path):
        """生成tick数据示例"""
        date = '2024-01-02'
        times = pd.date_range(f'{date} 09:30:00', f'{date} 09:31:00', freq='1s')

        example_data = []
        base_price = 10.0

        for time in times:
            base_price += np.random.uniform(-0.001, 0.001)
            volume = np.random.randint(100, 1000)
            amount = base_price * volume

            example_data.append({
                'date': time.strftime('%Y-%m-%d %H:%M:%S'),
                'price': round(base_price, 2),
                'volume': volume,
                'amount': round(amount, 2),
                'instrument': '000001.SZ'
            })

        df = pd.DataFrame(example_data)
        df.to_csv(examples_dir / 'tick_example.csv', index=False, encoding='utf-8')

        logger.info("tick数据示例生成完成: tick_example.csv")

    def run_full_validation(self) -> dict:
        """运行完整的格式验证"""
        logger.info("开始完整数据格式验证...")

        # 验证目录结构
        structure_result = self.validate_directory_structure()

        # 验证各种周期的数据格式
        periods = ['daily', '1min', '5min', 'tick']
        format_results = {}

        for period in periods:
            try:
                result = self.validate_data_format(period)
                format_results[period] = result
            except Exception as e:
                logger.error(f"验证{period}数据格式失败: {e}")
                format_results[period] = {'status': 'FAIL', 'error': str(e)}

        # 生成验证摘要
        summary = {
            'validation_time': datetime.now().isoformat(),
            'data_directory': str(self.data_dir),
            'structure_status': structure_result['status'],
            'format_status': {},
            'overall_status': 'PASS'
        }

        for period, result in format_results.items():
            summary['format_status'][period] = result['status']
            if result['status'] == 'FAIL':
                summary['overall_status'] = 'FAIL'

        if structure_result['status'] == 'FAIL':
            summary['overall_status'] = 'FAIL'

        self.validation_results['summary'] = summary

        # 输出验证结果
        self._print_validation_summary()

        return self.validation_results

    def _print_validation_summary(self):
        """打印验证摘要"""
        print("\n" + "="*60)
        print("数据格式验证报告")
        print("="*60)

        # 目录结构验证
        structure = self.validation_results['directory_structure']
        print(f"\n📁 目录结构验证: {'✓ 通过' if structure['status'] == 'PASS' else '✗ 失败'}")

        if structure['missing']:
            print(f"   缺少目录: {', '.join(structure['missing'])}")

        # 数据格式验证
        print("\n📊 数据格式验证:")

        format_results = self.validation_results['data_format']
        for period, result in format_results.items():
            status_icon = '✓' if result['status'] == 'PASS' else '✗'
            print(f"   {period:5s}: {status_icon} {'通过' if result['status'] == 'PASS' else '失败'}")

            if 'total_files' in result:
                print(f"          文件总数: {result['total_files']}")
                print(f"          验证文件: {result['validated_files']}")

        # 整体状态
        summary = self.validation_results['summary']
        print(f"\n🎯 整体状态: {'✓ 通过' if summary['overall_status'] == 'PASS' else '✗ 失败'}")
        print(f"   验证时间: {summary['validation_time']}")
        print(f"   数据目录: {summary['data_directory']}")

        print("\n" + "="*60)

    def save_validation_report(self, report_file: str = None):
        """
        保存验证报告到JSON文件

        Args:
            report_file: 报告文件路径，默认保存到数据目录
        """
        if report_file is None:
            report_file = self.data_dir / "validation_report.json"

        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(self.validation_results, f, ensure_ascii=False, indent=2, default=str)

            logger.info(f"验证报告保存完成: {report_file}")

        except Exception as e:
            logger.error(f"保存验证报告失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='数据格式验证器')
    parser.add_argument('--data-dir', type=str, default='qlib_data',
                       help='数据目录路径 (默认: qlib_data)')
    parser.add_argument('--period', type=str, default='all',
                       choices=['daily', '1min', '5min', 'tick', 'all'],
                       help='验证的数据周期 (默认: all)')
    parser.add_argument('--generate-examples', action='store_true',
                       help='生成格式示例文件')
    parser.add_argument('--save-report', action='store_true',
                       help='保存验证报告到文件')
    parser.add_argument('--report-file', type=str, default=None,
                       help='验证报告文件路径')

    args = parser.parse_args()

    # 创建验证器
    validator = DataFormatValidator(args.data_dir)

    # 生成格式示例
    if args.generate_examples:
        validator.generate_format_examples()
        print("格式示例生成完成！")

    # 运行验证
    if args.period == 'all':
        results = validator.run_full_validation()
    else:
        results = validator.validate_data_format(args.period)

    # 保存验证报告
    if args.save_report:
        validator.save_validation_report(args.report_file)


if __name__ == "__main__":
    main()