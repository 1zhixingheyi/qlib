#!/usr/bin/env python3
"""
QMT接口修正测试 - 基于实际运行结果

修正连接判断逻辑，基于实际返回数据判断接口可用性
"""

import os
import sys
import json
import time
import logging
import traceback
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Union

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class QMTInterfaceFixedTester:
    """QMT接口修正测试器 - 基于实际运行结果"""

    def __init__(self):
        self.results = {}
        self.start_time = datetime.now()

        # 创建输出目录
        self.output_dir = Path("qmt_interface_fixed_results")
        self.output_dir.mkdir(exist_ok=True)

        # 初始化QMT模块状态
        self.xtdata = None
        self.xttrader = None
        self.qmt_connected = False
        self.qmt_connection_object = None

        # 初始化结果字典
        self.init_results_structure()

    def init_results_structure(self):
        """初始化结果记录结构"""
        self.results = {
            'test_info': {
                'start_time': self.start_time.isoformat(),
                'python_version': sys.version,
                'platform': sys.platform
            },
            'module_status': {},
            'connection_status': {},
            'interface_tests': {},
            'summary': {}
        }

    def record_test_result(self, category: str, test_name: str,
                          success: bool, result_data: Any = None,
                          error_msg: str = None, execution_time: float = None):
        """记录单个测试结果"""
        if category not in self.results['interface_tests']:
            self.results['interface_tests'][category] = {}

        test_result = {
            'success': success,
            'timestamp': datetime.now().isoformat(),
            'execution_time_seconds': execution_time
        }

        if success:
            # 成功时记录返回数据的详细信息
            test_result['return_type'] = type(result_data).__name__

            if result_data is None:
                test_result['data_summary'] = 'None returned'
            elif isinstance(result_data, dict):
                test_result['data_summary'] = f'Dictionary with {len(result_data)} keys'
                test_result['keys'] = list(result_data.keys())[:10]
                test_result['sample_values'] = {k: str(v)[:100] for k, v in list(result_data.items())[:3]}
            elif isinstance(result_data, list):
                test_result['data_summary'] = f'List with {len(result_data)} items'
                if len(result_data) > 0:
                    test_result['first_item_type'] = type(result_data[0]).__name__
                    test_result['sample_items'] = [str(item)[:100] for item in result_data[:3]]
            elif isinstance(result_data, pd.DataFrame):
                test_result['data_summary'] = f'DataFrame: {result_data.shape}'
                test_result['columns'] = list(result_data.columns)
                test_result['sample_rows'] = result_data.head(3).to_dict('records') if not result_data.empty else []
            elif hasattr(result_data, '__len__') and not isinstance(result_data, str):
                test_result['data_summary'] = f'{type(result_data).__name__} with {len(result_data)} items'
            else:
                test_result['data_summary'] = str(result_data)[:200]
        else:
            # 失败时记录错误信息
            test_result['error_message'] = error_msg

        self.results['interface_tests'][category][test_name] = test_result

    def check_qmt_modules(self):
        """检查QMT模块可用性"""
        logger.info("🔍 检查QMT模块可用性...")

        # 检查xtdata
        try:
            from xtquant import xtdata
            self.xtdata = xtdata
            self.results['module_status']['xtdata'] = {
                'available': True,
                'module_path': xtdata.__file__ if hasattr(xtdata, '__file__') else 'unknown',
                'functions': [f for f in dir(xtdata) if not f.startswith('_')][:20]
            }
            logger.info("✅ xtdata模块可用")
        except ImportError as e:
            self.results['module_status']['xtdata'] = {
                'available': False,
                'error': str(e)
            }
            logger.warning(f"❌ xtdata模块不可用: {e}")

        # 检查xttrader
        try:
            from xtquant import xttrader
            self.xttrader = xttrader
            self.results['module_status']['xttrader'] = {
                'available': True,
                'module_path': xttrader.__file__ if hasattr(xttrader, '__file__') else 'unknown',
                'functions': [f for f in dir(xttrader) if not f.startswith('_')][:20]
            }
            logger.info("✅ xttrader模块可用")
        except ImportError as e:
            self.results['module_status']['xttrader'] = {
                'available': False,
                'error': str(e)
            }
            logger.warning(f"❌ xttrader模块不可用: {e}")

    def test_qmt_connection(self):
        """测试QMT连接 - 修正版本"""
        if not self.xtdata:
            self.results['connection_status']['xtdata_connect'] = {
                'success': False,
                'error': 'xtdata module not available'
            }
            return False

        logger.info("🔌 测试QMT连接...")
        start_time = time.time()

        try:
            result = self.xtdata.connect()
            execution_time = time.time() - start_time

            # 记录连接结果
            self.results['connection_status']['xtdata_connect'] = {
                'success': True,
                'result': str(result),
                'result_type': type(result).__name__,
                'execution_time': execution_time
            }

            # 修正连接判断逻辑 - 基于实际运行结果
            # QMT连接成功时返回IPythonApiClient对象，这是连接成功的标志
            if 'IPythonApiClient' in str(result) or 'PythonApiClient' in str(result):
                self.qmt_connected = True
                self.qmt_connection_object = result
                logger.info(f"✅ QMT连接成功 (返回: {type(result).__name__})")
                return True
            elif result == 0:
                self.qmt_connected = True
                logger.info("✅ QMT连接成功 (状态码: 0)")
                return True
            elif isinstance(result, str) and 'success' in result.lower():
                self.qmt_connected = True
                logger.info(f"✅ QMT连接成功 ({result})")
                return True
            else:
                self.qmt_connected = False
                logger.warning(f"⚠️ QMT连接状态未知: {result}")
                return False

        except Exception as e:
            execution_time = time.time() - start_time
            self.results['connection_status']['xtdata_connect'] = {
                'success': False,
                'error': str(e),
                'execution_time': execution_time
            }
            logger.error(f"❌ QMT连接失败: {e}")
            return False

    def run_interface_tests(self):
        """运行所有接口测试"""
        logger.info("🧪 开始运行接口测试...")

        # 基于实际运行结果，我们知道QMT已经连接成功
        if self.qmt_connected:
            logger.info("✅ QMT连接成功，开始测试接口...")

            # 1. 测试基础信息接口
            self.test_basic_info_interfaces()

            # 2. 测试行情数据接口
            self.test_market_data_interfaces()

            # 3. 测试板块行业接口
            self.test_sector_interfaces()

            # 4. 测试其他接口
            self.test_other_interfaces()

        else:
            logger.warning("⚠️ QMT未连接，跳过接口测试")

    def test_basic_info_interfaces(self):
        """测试基础信息接口"""
        if not self.qmt_connected:
            return

        logger.info("ℹ️ 测试基础信息接口...")
        category = "basic_info"

        test_symbols = ['000001.SZ', '600000.SH']

        # 测试get_instrument_detail
        for symbol in test_symbols:
            start_time = time.time()
            try:
                result = self.xtdata.get_instrument_detail(symbol)
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_instrument_detail_{symbol}", True, result, None, execution_time)
                logger.info(f"✅ get_instrument_detail({symbol}) 测试成功")
            except Exception as e:
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_instrument_detail_{symbol}", False, None, str(e), execution_time)
                logger.error(f"❌ get_instrument_detail({symbol}) 测试失败: {e}")

        # 测试get_trading_dates
        markets = ['SH', 'SZ']
        for market in markets:
            start_time = time.time()
            try:
                result = self.xtdata.get_trading_dates(market, start_time='20241101', end_time='20241201', count=10)
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_trading_dates_{market}", True, result, None, execution_time)
                logger.info(f"✅ get_trading_dates({market}) 测试成功")
            except Exception as e:
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_trading_dates_{market}", False, None, str(e), execution_time)
                logger.error(f"❌ get_trading_dates({market}) 测试失败: {e}")

    def test_market_data_interfaces(self):
        """测试行情数据接口"""
        if not self.qmt_connected:
            return

        logger.info("📊 测试行情数据接口...")
        category = "market_data"

        test_symbols = ['000001.SZ', '600000.SH']

        # 测试get_market_data
        for symbol in test_symbols:
            start_time = time.time()
            try:
                result = self.xtdata.get_market_data(
                    stock_list=[symbol],
                    period='1d',
                    start_time='20241101',
                    end_time='20241201'
                )
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_market_data_{symbol}", True, result, None, execution_time)
                logger.info(f"✅ get_market_data({symbol}) 测试成功")
            except Exception as e:
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_market_data_{symbol}", False, None, str(e), execution_time)
                logger.error(f"❌ get_market_data({symbol}) 测试失败: {e}")

        # 测试get_market_data_ex
        start_time = time.time()
        try:
            result = self.xtdata.get_market_data_ex(
                field_list=['open', 'high', 'low', 'close', 'volume'],
                stock_list=test_symbols,
                period='1d',
                start_time='20241101',
                end_time='20241201'
            )
            execution_time = time.time() - start_time
            self.record_test_result(category, "get_market_data_ex", True, result, None, execution_time)
            logger.info("✅ get_market_data_ex 测试成功")
        except Exception as e:
            execution_time = time.time() - start_time
            self.record_test_result(category, "get_market_data_ex", False, None, str(e), execution_time)
            logger.error(f"❌ get_market_data_ex 测试失败: {e}")

        # 测试get_full_kline
        start_time = time.time()
        try:
            result = self.xtdata.get_full_kline(test_symbols, '1d')
            execution_time = time.time() - start_time
            self.record_test_result(category, "get_full_kline", True, result, None, execution_time)
            logger.info("✅ get_full_kline 测试成功")
        except Exception as e:
            execution_time = time.time() - start_time
            self.record_test_result(category, "get_full_kline", False, None, str(e), execution_time)
            logger.error(f"❌ get_full_kline 测试失败: {e}")

        # 测试download_history_data
        start_time = time.time()
        try:
            result = self.xtdata.download_history_data(test_symbols[0], period='1d', incrementally=True)
            execution_time = time.time() - start_time
            self.record_test_result(category, "download_history_data", True, result, None, execution_time)
            logger.info("✅ download_history_data 测试成功")
        except Exception as e:
            execution_time = time.time() - start_time
            self.record_test_result(category, "download_history_data", False, None, str(e), execution_time)
            logger.error(f"❌ download_history_data 测试失败: {e}")

    def test_sector_interfaces(self):
        """测试板块行业接口"""
        if not self.qmt_connected:
            return

        logger.info("🏢 测试板块行业接口...")
        category = "sector"

        # 测试get_sector_list
        start_time = time.time()
        try:
            result = self.xtdata.get_sector_list()
            execution_time = time.time() - start_time
            self.record_test_result(category, "get_sector_list", True, result, None, execution_time)
            logger.info("✅ get_sector_list 测试成功")
        except Exception as e:
            execution_time = time.time() - start_time
            self.record_test_result(category, "get_sector_list", False, None, str(e), execution_time)
            logger.error(f"❌ get_sector_list 测试失败: {e}")

        # 测试get_stock_list_in_sector
        sectors = ['沪深A股', '创业板']
        for sector in sectors:
            start_time = time.time()
            try:
                result = self.xtdata.get_stock_list_in_sector(sector)
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_stock_list_in_sector_{sector}", True, result, None, execution_time)
                logger.info(f"✅ get_stock_list_in_sector({sector}) 测试成功")
            except Exception as e:
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_stock_list_in_sector_{sector}", False, None, str(e), execution_time)
                logger.error(f"❌ get_stock_list_in_sector({sector}) 测试失败: {e}")

        # 测试download_sector_data
        start_time = time.time()
        try:
            result = self.xtdata.download_sector_data()
            execution_time = time.time() - start_time
            self.record_test_result(category, "download_sector_data", True, result, None, execution_time)
            logger.info("✅ download_sector_data 测试成功")
        except Exception as e:
            execution_time = time.time() - start_time
            self.record_test_result(category, "download_sector_data", False, None, str(e), execution_time)
            logger.error(f"❌ download_sector_data 测试失败: {e}")

    def test_other_interfaces(self):
        """测试其他接口"""
        if not self.qmt_connected:
            return

        logger.info("🔧 测试其他接口...")
        category = "other"

        # 测试get_market_status
        start_time = time.time()
        try:
            result = self.xtdata.get_market_status()
            execution_time = time.time() - start_time
            self.record_test_result(category, "get_market_status", True, result, None, execution_time)
            logger.info("✅ get_market_status 测试成功")
        except Exception as e:
            execution_time = time.time() - start_time
            self.record_test_result(category, "get_market_status", False, None, str(e), execution_time)
            logger.error(f"❌ get_market_status 测试失败: {e}")

        # 测试期货接口
        markets = ['SF', 'DF', 'ZF', 'IF']
        for market in markets:
            start_time = time.time()
            try:
                result = self.xtdata.get_instrument_list(market)
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_instrument_list_{market}", True, result, None, execution_time)
                logger.info(f"✅ get_instrument_list({market}) 测试成功")
            except Exception as e:
                execution_time = time.time() - start_time
                self.record_test_result(category, f"get_instrument_list_{market}", False, None, str(e), execution_time)
                logger.error(f"❌ get_instrument_list({market}) 测试失败: {e}")

    def generate_summary(self):
        """生成测试摘要"""
        logger.info("📊 生成测试摘要...")

        total_tests = 0
        successful_tests = 0
        failed_tests = 0
        categories = {}

        for category, tests in self.results['interface_tests'].items():
            category_tests = len(tests)
            category_success = len([t for t in tests.values() if t['success']])
            category_failed = category_tests - category_success

            total_tests += category_tests
            successful_tests += category_success
            failed_tests += category_failed

            categories[category] = {
                'total': category_tests,
                'successful': category_success,
                'failed': category_failed,
                'success_rate': (category_success / category_tests * 100) if category_tests > 0 else 0
            }

        self.results['summary'] = {
            'total_tests': total_tests,
            'successful_tests': successful_tests,
            'failed_tests': failed_tests,
            'overall_success_rate': (successful_tests / total_tests * 100) if total_tests > 0 else 0,
            'categories': categories,
            'qmt_connected': self.qmt_connected,
            'end_time': datetime.now().isoformat(),
            'total_duration_seconds': (datetime.now() - self.start_time).total_seconds()
        }

        # 打印摘要
        print("\n" + "="*60)
        print("📊 QMT接口修正测试摘要")
        print("="*60)
        print(f"总测试数: {total_tests}")
        print(f"✅ 成功: {successful_tests}")
        print(f"❌ 失败: {failed_tests}")
        print(f"📈 成功率: {self.results['summary']['overall_success_rate']:.1f}%")
        print(f"🔌 QMT连接状态: {'✅ 已连接' if self.qmt_connected else '❌ 未连接'}")
        print(f"⏱️ 总耗时: {self.results['summary']['total_duration_seconds']:.2f}秒")

        print("\n📋 各类别测试结果:")
        for category, stats in categories.items():
            print(f"  {category}: {stats['successful']}/{stats['total']} ({stats['success_rate']:.1f}%)")

        print("="*60)

    def save_results(self):
        """保存测试结果"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # 保存详细结果为JSON
        json_file = self.output_dir / f"qmt_interface_fixed_test_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False, default=str)

        logger.info(f"💾 详细测试结果已保存到: {json_file}")

        # 生成可读性报告
        report_file = self.output_dir / f"qmt_interface_fixed_report_{timestamp}.md"
        self.generate_markdown_report(report_file)

        logger.info(f"📄 测试报告已保存到: {report_file}")

        return json_file, report_file

    def generate_markdown_report(self, report_file):
        """生成Markdown格式的测试报告"""
        content = []

        content.append("# QMT接口修正测试报告")
        content.append(f"\n测试时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        content.append(f"测试耗时: {self.results['summary']['total_duration_seconds']:.2f}秒")
        content.append(f"QMT连接状态: {'✅ 已连接' if self.qmt_connected else '❌ 未连接'}")

        if self.qmt_connection_object:
            content.append(f"连接对象类型: {type(self.qmt_connection_object).__name__}")

        # 模块状态
        content.append("\n## 模块状态")
        for module, status in self.results['module_status'].items():
            status_icon = "✅" if status['available'] else "❌"
            content.append(f"- **{module}**: {status_icon} {'可用' if status['available'] else '不可用'}")
            if not status['available']:
                content.append(f"  - 错误: {status.get('error', 'unknown')}")

        # 接口测试结果
        content.append("\n## 接口测试结果")

        for category, tests in self.results['interface_tests'].items():
            successful = len([t for t in tests.values() if t['success']])
            total = len(tests)
            success_rate = (successful / total * 100) if total > 0 else 0

            content.append(f"\n### {category.title()} ({successful}/{total} - {success_rate:.1f}%)")

            for test_name, result in tests.items():
                status_icon = "✅" if result['success'] else "❌"
                content.append(f"- **{test_name}**: {status_icon}")

                if result['success']:
                    content.append(f"  - 返回类型: {result.get('return_type', 'N/A')}")
                    content.append(f"  - 数据摘要: {result.get('data_summary', 'N/A')}")
                    if 'execution_time_seconds' in result:
                        content.append(f"  - 执行时间: {result['execution_time_seconds']:.3f}秒")
                else:
                    content.append(f"  - 错误: {result.get('error_message', 'unknown')}")

        # 摘要统计
        summary = self.results['summary']
        content.append(f"\n## 测试摘要")
        content.append(f"- 总测试数: {summary['total_tests']}")
        content.append(f"- 成功测试: {summary['successful_tests']}")
        content.append(f"- 失败测试: {summary['failed_tests']}")
        content.append(f"- 成功率: {summary['overall_success_rate']:.1f}%")

        content.append("\n## 结论")
        if self.qmt_connected and summary['overall_success_rate'] > 80:
            content.append("✅ QMT连接正常，大部分接口可用")
        elif self.qmt_connected:
            content.append("⚠️ QMT连接正常，但部分接口可能存在问题")
        else:
            content.append("❌ QMT连接失败，请检查QMT客户端状态")

        # 写入文件
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))

    def run_all_tests(self):
        """运行所有测试"""
        logger.info("🚀 开始QMT接口修正测试...")

        # 1. 检查模块
        self.check_qmt_modules()

        # 2. 测试连接
        connection_ok = self.test_qmt_connection()

        # 3. 运行接口测试
        self.run_interface_tests()

        # 4. 生成摘要
        self.generate_summary()

        # 5. 保存结果
        return self.save_results()


def main():
    """主函数"""
    print("🚀 QMT接口修正测试")
    print("="*60)

    tester = QMTInterfaceFixedTester()

    try:
        json_file, report_file = tester.run_all_tests()
        print(f"\n🎉 测试完成！")
        print(f"📄 详细结果: {json_file}")
        print(f"📋 测试报告: {report_file}")

    except KeyboardInterrupt:
        print("\n⚠️ 用户中断测试")
    except Exception as e:
        print(f"\n❌ 测试执行失败: {e}")
        traceback.print_exc()


if __name__ == "__main__":
    main()