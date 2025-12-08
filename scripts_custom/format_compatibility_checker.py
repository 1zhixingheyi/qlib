#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
格式兼容性检查器

检查QMT数据下载器生成的数据格式是否与qlib标准兼容。

作者: Claude Code Assistant
创建时间: 2024-12-09
"""

import os
import pandas as pd
from pathlib import Path
import argparse
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FormatCompatibilityChecker:
    """格式兼容性检查器"""

    def __init__(self, data_dir: str = "qlib_data"):
        """
        初始化检查器

        Args:
            data_dir: 数据目录
        """
        self.data_dir = Path(data_dir)
        self.compatibility_issues = []

        # qlib标准格式要求
        self.qlib_standards = {
            'date_field': 'date',  # 日期字段必须是date
            'index_in_csv': False,  # CSV文件不应该包含索引
            'required_columns': {
                'daily': ['date', 'open', 'high', 'low', 'close', 'volume', 'instrument'],
                '1min': ['date', 'open', 'high', 'low', 'close', 'volume', 'instrument'],
                '5min': ['date', 'open', 'high', 'low', 'close', 'volume', 'instrument'],
                'tick': ['date', 'price', 'volume', 'amount', 'instrument']
            }
        }

    def check_csv_files(self) -> dict:
        """
        检查CSV文件的格式兼容性

        Returns:
            检查结果
        """
        results = {
            'total_files': 0,
            'compatible_files': 0,
            'incompatible_files': 0,
            'issues': {},
            'period_stats': {}
        }

        # 检查各个周期的数据目录
        periods = ['daily', '1min', '5min', 'tick']

        for period in periods:
            period_dir = self.data_dir / "features" / period
            if not period_dir.exists():
                continue

            period_stats = {
                'total_files': 0,
                'compatible_files': 0,
                'incompatible_files': 0,
                'issues': []
            }

            csv_files = list(period_dir.glob("*.csv"))

            for csv_file in csv_files[:10]:  # 只检查前10个文件作为样本
                try:
                    file_result = self._check_single_csv(csv_file, period)
                    period_stats['total_files'] += 1

                    if file_result['compatible']:
                        period_stats['compatible_files'] += 1
                    else:
                        period_stats['incompatible_files'] += 1
                        period_stats['issues'].extend(file_result['issues'])

                except Exception as e:
                    logger.error(f"检查文件{csv_file}失败: {e}")
                    period_stats['total_files'] += 1
                    period_stats['incompatible_files'] += 1
                    period_stats['issues'].append(f"{csv_file.name}: 检查失败 - {e}")

            results['total_files'] += period_stats['total_files']
            results['compatible_files'] += period_stats['compatible_files']
            results['incompatible_files'] += period_stats['incompatible_files']
            results['period_stats'][period] = period_stats

        return results

    def _check_single_csv(self, csv_file: Path, period: str) -> dict:
        """
        检查单个CSV文件的兼容性

        Args:
            csv_file: CSV文件路径
            period: 数据周期

        Returns:
            文件检查结果
        """
        result = {
            'compatible': True,
            'issues': []
        }

        try:
            # 读取CSV文件
            df = pd.read_csv(csv_file)

            # 检查1: 日期字段名必须是date
            if 'date' not in df.columns:
                if 'datetime' in df.columns:
                    result['issues'].append(f"{csv_file.name}: 使用了'datetime'字段，应该是'date'")
                else:
                    result['issues'].append(f"{csv_file.name}: 缺少'date'字段")
                result['compatible'] = False

            # 检查2: 必需列是否存在
            required_columns = self.qlib_standards['required_columns'].get(period, [])
            missing_columns = set(required_columns) - set(df.columns)

            if missing_columns:
                result['issues'].append(f"{csv_file.name}: 缺少必需列 {missing_columns}")
                result['compatible'] = False

            # 检查3: 日期格式
            if 'date' in df.columns:
                try:
                    pd.to_datetime(df['date'])
                except Exception as e:
                    result['issues'].append(f"{csv_file.name}: date字段格式错误 - {e}")
                    result['compatible'] = False

            # 检查4: 数据类型合理性
            numeric_columns = ['open', 'high', 'low', 'close', 'price', 'volume', 'amount']
            for col in numeric_columns:
                if col in df.columns:
                    if not pd.api.types.is_numeric_dtype(df[col]):
                        try:
                            pd.to_numeric(df[col], errors='coerce')
                        except Exception:
                            result['issues'].append(f"{csv_file.name}: {col}列不是数值类型")
                            result['compatible'] = False

        except Exception as e:
            result['issues'].append(f"{csv_file.name}: 文件读取失败 - {e}")
            result['compatible'] = False

        return result

    def check_downloaders_format(self) -> dict:
        """
        检查下载器代码中的格式设置

        Returns:
            检查结果
        """
        results = {
            'checked_files': [],
            'format_issues': [],
            'recommendations': []
        }

        downloaders = [
            'qlib_compatible_downloader.py',
            'qmt_data_downloader.py',
            'fixed_downloader.py',
            'quick_download.py'
        ]

        for downloader in downloaders:
            if os.path.exists(downloader):
                file_result = self._check_downloader_format(downloader)
                results['checked_files'].append(downloader)
                results['format_issues'].extend(file_result['issues'])
                results['recommendations'].extend(file_result['recommendations'])

        return results

    def _check_downloader_format(self, downloader_file: str) -> dict:
        """
        检查单个下载器文件的格式设置

        Args:
            downloader_file: 下载器文件名

        Returns:
            检查结果
        """
        result = {
            'issues': [],
            'recommendations': []
        }

        try:
            with open(downloader_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # 检查是否使用正确的日期字段名
            if "'datetime'" in content and "'date'" not in content:
                result['issues'].append(f"{downloader_file}: 使用了'datetime'字段名")
                result['recommendations'].append(f"{downloader_file}: 将'datetime'改为'date'")

            # 检查CSV保存时是否包含索引
            if "index=True" in content:
                result['issues'].append(f"{downloader_file}: CSV保存时包含了索引")
                result['recommendations'].append(f"{downloader_file}: 使用index=False保存CSV")

            # 检查是否使用正确的格式标准
            if "date_field_name" in content:
                result['recommendations'].append(f"{downloader_file}: 确保date_field_name='date'")

        except Exception as e:
            result['issues'].append(f"{downloader_file}: 检查失败 - {e}")

        return result

    def generate_compatibility_report(self) -> str:
        """
        生成兼容性报告

        Returns:
            报告文本
        """
        logger.info("开始格式兼容性检查...")

        # 检查CSV文件
        csv_results = self.check_csv_files()

        # 检查下载器代码
        downloader_results = self.check_downloaders_format()

        # 生成报告
        report = []
        report.append("="*80)
        report.append("QMT数据下载器格式兼容性报告")
        report.append("="*80)
        report.append("")

        # CSV文件检查结果
        report.append("📊 CSV文件格式检查结果:")
        report.append(f"  总文件数: {csv_results['total_files']}")
        report.append(f"  兼容文件: {csv_results['compatible_files']}")
        report.append(f"  不兼容文件: {csv_results['incompatible_files']}")

        if csv_results['total_files'] > 0:
            compatibility_rate = csv_results['compatible_files'] / csv_results['total_files'] * 100
            report.append(f"  兼容率: {compatibility_rate:.1f}%")
        report.append("")

        # 各周期统计
        for period, stats in csv_results['period_stats'].items():
            if stats['total_files'] > 0:
                report.append(f"  {period}周期:")
                report.append(f"    检查文件: {stats['total_files']}")
                report.append(f"    兼容文件: {stats['compatible_files']}")
                report.append(f"    不兼容文件: {stats['incompatible_files']}")

                if stats['issues']:
                    report.append("    主要问题:")
                    for issue in stats['issues'][:3]:  # 只显示前3个问题
                        report.append(f"      - {issue}")
                    if len(stats['issues']) > 3:
                        report.append(f"      - ... 还有{len(stats['issues'])-3}个问题")
                report.append("")

        # 下载器代码检查结果
        report.append("🔧 下载器代码格式检查:")

        if downloader_results['format_issues']:
            report.append("  发现的问题:")
            for issue in downloader_results['format_issues']:
                report.append(f"    ❌ {issue}")
        else:
            report.append("  ✅ 未发现格式问题")

        if downloader_results['recommendations']:
            report.append("")
            report.append("  建议的修改:")
            for rec in downloader_results['recommendations']:
                report.append(f"    💡 {rec}")

        report.append("")

        # 总结
        report.append("📋 总结:")

        if csv_results['incompatible_files'] == 0 and not downloader_results['format_issues']:
            report.append("  ✅ 所有格式检查通过，数据格式与qlib完全兼容")
        else:
            report.append("  ⚠️  发现格式兼容性问题，需要修复以确保qlib正常工作")
            report.append("")
            report.append("  📝 修复建议:")
            report.append("    1. 确保日期字段名为'date'而不是'datetime'")
            report.append("    2. CSV文件保存时使用index=False")
            report.append("    3. 确保所有必需列都存在")
            report.append("    4. 验证日期格式和数值类型正确")

        report.append("")
        report.append("="*80)

        return "\n".join(report)

    def save_report(self, report: str, output_file: str = "format_compatibility_report.txt"):
        """
        保存报告到文件

        Args:
            report: 报告内容
            output_file: 输出文件名
        """
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(report)
            logger.info(f"格式兼容性报告已保存到: {output_file}")
        except Exception as e:
            logger.error(f"保存报告失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='格式兼容性检查器')
    parser.add_argument('--data-dir', type=str, default='qlib_data',
                       help='数据目录路径 (默认: qlib_data)')
    parser.add_argument('--output', type=str, default='format_compatibility_report.txt',
                       help='报告输出文件 (默认: format_compatibility_report.txt)')
    parser.add_argument('--print-report', action='store_true',
                       help='在控制台打印报告')

    args = parser.parse_args()

    # 创建检查器
    checker = FormatCompatibilityChecker(args.data_dir)

    # 生成报告
    report = checker.generate_compatibility_report()

    # 保存报告
    checker.save_report(report, args.output)

    # 打印报告
    if args.print_report:
        print(report)


if __name__ == "__main__":
    main()