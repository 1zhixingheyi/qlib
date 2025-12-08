#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
快速测试下载器

用于快速测试QMT数据下载功能，适合开发测试和小规模数据验证。

作者: Claude Code Assistant
创建时间: 2024-12-09
"""

import os
import sys
import json
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import argparse
import logging

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

try:
    from xtquant import xtdata
except ImportError:
    print("错误：无法导入xtquant模块，请确保QMT客户端已启动并正确配置Python环境")
    exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class QuickDownloader:
    """快速测试下载器"""

    def __init__(self, data_dir: str = "quick_test_data"):
        """
        初始化快速下载器

        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)

        logger.info(f"快速测试下载器初始化完成，数据目录: {self.data_dir}")

    def test_qmt_connection(self) -> bool:
        """测试QMT连接"""
        try:
            logger.info("测试QMT连接...")
            result = xtdata.connect()

            if result:
                logger.info("✓ QMT连接成功")
                return True
            else:
                logger.error("✗ QMT连接失败")
                return False

        except Exception as e:
            logger.error(f"✗ QMT连接测试失败: {e}")
            return False

    def get_sample_stocks(self, count: int = 10) -> List[str]:
        """
        获取样本股票列表

        Args:
            count: 股票数量

        Returns:
            股票代码列表
        """
        try:
            logger.info(f"获取{count}只样本股票...")

            # 优先获取沪深300成分股
            stocks = xtdata.get_stock_list_in_sector("沪深300")

            if not stocks or len(stocks) == 0:
                # 如果沪深300为空，尝试获取上证A股
                stocks = xtdata.get_stock_list_in_sector("上证A股")

            if not stocks or len(stocks) == 0:
                # 如果上证A股为空，使用固定样本
                stocks = [
                    "000001.SZ",  # 平安银行
                    "000002.SZ",  # 万科A
                    "600000.SH",  # 浦发银行
                    "600036.SH",  # 招商银行
                    "000858.SZ",  # 五粮液
                    "002415.SZ",  # 海康威视
                    "300059.SZ",  # 东方财富
                    "601318.SH",  # 中国平安
                    "000568.SZ",  # 泸州老窖
                    "002594.SZ"   # 比亚迪
                ]

            # 限制数量
            sample_stocks = stocks[:count]

            logger.info(f"✓ 获取样本股票成功，共{len(sample_stocks)}只")
            return sample_stocks

        except Exception as e:
            logger.error(f"✗ 获取样本股票失败: {e}")
            return []

    def download_sample_data(self, stocks: List[str], periods: List[str] = None, days: int = 7) -> Dict[str, Dict]:
        """
        下载样本数据

        Args:
            stocks: 股票列表
            periods: 数据周期列表，默认为['1d']
            days: 历史天数，默认7天

        Returns:
            下载数据结果
        """
        if periods is None:
            periods = ['1d']

        logger.info(f"开始下载样本数据，股票数量: {len(stocks)}, 周期: {periods}, 天数: {days}")

        # 计算时间范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        start_str = start_date.strftime('%Y%m%d')
        end_str = end_date.strftime('%Y%m%d')

        results = {
            'download_info': {
                'start_date': start_str,
                'end_date': end_str,
                'stocks_count': len(stocks),
                'periods': periods,
                'download_time': datetime.now().isoformat()
            },
            'data': {}
        }

        for period in periods:
            logger.info(f"下载{period}数据...")
            period_data = {}

            for i, stock in enumerate(stocks):
                try:
                    logger.debug(f"正在下载 {stock} {period}数据 ({i+1}/{len(stocks)})")

                    # 下载数据
                    data = xtdata.get_market_data(
                        stock_list=[stock],
                        period=period,
                        start_time=start_str,
                        end_time=end_str
                    )

                    if data and stock in data and data[stock] is not None:
                        df = data[stock]
                        if not df.empty:
                            period_data[stock] = {
                                'success': True,
                                'data_points': len(df),
                                'columns': list(df.columns),
                                'date_range': {
                                    'start': str(df.index.min()) if len(df) > 0 else None,
                                    'end': str(df.index.max()) if len(df) > 0 else None
                                },
                                'sample_data': df.head(3).to_dict() if len(df) > 0 else {}
                            }
                            logger.debug(f"✓ {stock} {period}数据下载成功，数据量: {len(df)}")
                        else:
                            period_data[stock] = {
                                'success': False,
                                'error': '数据为空',
                                'data_points': 0
                            }
                            logger.warning(f"✗ {stock} {period}数据为空")
                    else:
                        period_data[stock] = {
                            'success': False,
                            'error': '无法获取数据',
                            'data_points': 0
                        }
                        logger.warning(f"✗ {stock} {period}数据获取失败")

                except Exception as e:
                    period_data[stock] = {
                        'success': False,
                        'error': str(e),
                        'data_points': 0
                    }
                    logger.error(f"✗ {stock} {period}数据下载失败: {e}")

            results['data'][period] = period_data

        # 统计结果
        self._summarize_results(results)

        # 保存结果
        self._save_results(results)

        return results

    def _summarize_results(self, results: Dict):
        """汇总下载结果"""
        logger.info("下载结果汇总:")

        for period, period_data in results['data'].items():
            success_count = sum(1 for stock_data in period_data.values() if stock_data['success'])
            total_count = len(period_data)
            success_rate = success_count / total_count * 100 if total_count > 0 else 0

            logger.info(f"  {period}数据: {success_count}/{total_count} 成功 ({success_rate:.1f}%)")

    def _save_results(self, results: Dict):
        """保存下载结果"""
        try:
            result_file = os.path.join(self.data_dir, "quick_download_result.json")

            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2, default=str)

            logger.info(f"下载结果已保存到: {result_file}")

        except Exception as e:
            logger.error(f"保存下载结果失败: {e}")

    def test_data_quality(self, results: Dict) -> Dict:
        """
        测试数据质量

        Args:
            results: 下载结果

        Returns:
            质量测试结果
        """
        logger.info("开始数据质量测试...")

        quality_results = {
            'test_time': datetime.now().isoformat(),
            'period_tests': {}
        }

        for period, period_data in results['data'].items():
            period_tests = {
                'total_stocks': len(period_data),
                'successful_downloads': 0,
                'data_quality_issues': [],
                'average_data_points': 0,
                'completeness_rate': 0
            }

            total_data_points = 0
            successful_stocks = []

            for stock, stock_data in period_data.items():
                if stock_data['success']:
                    successful_stocks.append(stock)
                    total_data_points += stock_data['data_points']

                    # 检查数据质量
                    if stock_data['data_points'] == 0:
                        period_tests['data_quality_issues'].append({
                            'stock': stock,
                            'issue': '数据点数量为0'
                        })

                    if 'sample_data' in stock_data and stock_data['sample_data']:
                        # 检查样本数据完整性
                        sample_df = pd.DataFrame(stock_data['sample_data'])
                        if sample_df.empty:
                            period_tests['data_quality_issues'].append({
                                'stock': stock,
                                'issue': '样本数据为空'
                            })

            period_tests['successful_downloads'] = len(successful_stocks)
            period_tests['average_data_points'] = total_data_points / len(successful_stocks) if successful_stocks else 0
            period_tests['completeness_rate'] = len(successful_stocks) / len(period_data) * 100 if period_data else 0

            quality_results['period_tests'][period] = period_tests

            logger.info(f"{period}数据质量: 成功下载 {period_tests['successful_downloads']}/{period_tests['total_stocks']}")
            logger.info(f"{period}平均数据点: {period_tests['average_data_points']:.1f}")

        # 保存质量测试结果
        try:
            quality_file = os.path.join(self.data_dir, "data_quality_test.json")

            with open(quality_file, 'w', encoding='utf-8') as f:
                json.dump(quality_results, f, ensure_ascii=False, indent=2, default=str)

            logger.info(f"数据质量测试结果已保存到: {quality_file}")

        except Exception as e:
            logger.error(f"保存质量测试结果失败: {e}")

        return quality_results

    def run_quick_test(self, stocks: int = 10, periods: List[str] = None, days: int = 7) -> Dict:
        """
        运行快速测试

        Args:
            stocks: 测试股票数量
            periods: 测试数据周期
            days: 历史天数

        Returns:
            测试结果
        """
        logger.info("="*50)
        logger.info("开始QMT数据快速测试")
        logger.info("="*50)

        test_results = {
            'test_info': {
                'stocks_count': stocks,
                'periods': periods or ['1d'],
                'days': days,
                'start_time': datetime.now().isoformat()
            },
            'connection_test': False,
            'download_results': {},
            'quality_test': {}
        }

        # 1. 测试QMT连接
        logger.info("步骤1: 测试QMT连接")
        test_results['connection_test'] = self.test_qmt_connection()

        if not test_results['connection_test']:
            logger.error("QMT连接失败，测试终止")
            return test_results

        # 2. 获取样本股票
        logger.info("步骤2: 获取样本股票")
        sample_stocks = self.get_sample_stocks(stocks)

        if not sample_stocks:
            logger.error("无法获取样本股票，测试终止")
            return test_results

        # 3. 下载样本数据
        logger.info("步骤3: 下载样本数据")
        download_results = self.download_sample_data(sample_stocks, periods, days)
        test_results['download_results'] = download_results

        # 4. 测试数据质量
        logger.info("步骤4: 测试数据质量")
        quality_results = self.test_data_quality(download_results)
        test_results['quality_test'] = quality_results

        # 5. 输出测试总结
        self._print_test_summary(test_results)

        test_results['test_info']['end_time'] = datetime.now().isoformat()

        return test_results

    def _print_test_summary(self, test_results: Dict):
        """打印测试总结"""
        print("\n" + "="*60)
        print("QMT数据快速测试报告")
        print("="*60)

        # 连接测试
        connection_status = "✓ 成功" if test_results['connection_test'] else "✗ 失败"
        print(f"\n🔗 QMT连接测试: {connection_status}")

        if not test_results['connection_test']:
            print("   建议: 检查QMT客户端是否启动，确认Python环境配置正确")
            return

        # 下载结果
        download_info = test_results['download_results']['download_info']
        print(f"\n📊 下载测试:")
        print(f"   测试股票数量: {download_info['stocks_count']}")
        print(f"   测试数据周期: {', '.join(download_info['periods'])}")
        print(f"   测试时间范围: {download_info['start_date']} - {download_info['end_date']}")

        for period, period_data in test_results['download_results']['data'].items():
            success_count = sum(1 for stock_data in period_data.values() if stock_data['success'])
            total_count = len(period_data)
            success_rate = success_count / total_count * 100 if total_count > 0 else 0

            print(f"   {period}数据下载: {success_count}/{total_count} 成功 ({success_rate:.1f}%)")

        # 质量测试
        print(f"\n🎯 数据质量测试:")

        for period, period_test in test_results['quality_test']['period_tests'].items():
            completeness = period_test['completeness_rate']
            avg_points = period_test['average_data_points']

            print(f"   {period}数据完整性: {completeness:.1f}%")
            print(f"   {period}平均数据点: {avg_points:.1f}")

            if period_test['data_quality_issues']:
                print(f"   {period}发现问题: {len(period_test['data_quality_issues'])}个")

        # 整体评估
        print(f"\n🎉 整体评估:")

        all_success = True
        for period_test in test_results['quality_test']['period_tests'].values():
            if period_test['completeness_rate'] < 80:
                all_success = False
                break

        if all_success:
            print("   ✓ 测试通过，QMT数据下载功能正常")
        else:
            print("   ⚠ 测试部分通过，建议检查数据获取条件")

        print("\n" + "="*60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='快速测试下载器')
    parser.add_argument('--stocks', type=int, default=10,
                       help='测试股票数量 (默认: 10)')
    parser.add_argument('--periods', type=str, nargs='+', default=['1d'],
                       choices=['1d', '1m', '5m', 'tick'],
                       help='测试数据周期 (默认: 1d)')
    parser.add_argument('--days', type=int, default=7,
                       help='历史天数 (默认: 7)')
    parser.add_argument('--data-dir', type=str, default='quick_test_data',
                       help='测试数据存储目录 (默认: quick_test_data)')

    args = parser.parse_args()

    # 创建快速下载器
    downloader = QuickDownloader(args.data_dir)

    # 运行快速测试
    results = downloader.run_quick_test(
        stocks=args.stocks,
        periods=args.periods,
        days=args.days
    )


if __name__ == "__main__":
    main()