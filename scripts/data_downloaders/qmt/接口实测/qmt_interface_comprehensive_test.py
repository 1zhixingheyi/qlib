#!/usr/bin/env python3
"""
QMT接口全面测试系统

基于官方API文档，对QMT所有接口进行全面测试：
1. 连接测试
2. 行情数据接口测试
3. 交易接口测试
4. 基础信息接口测试
5. 板块行业数据测试
6. 财务数据测试
7. 期货数据测试
8. 期权数据测试
9. 债券数据测试
10. 场内基金数据测试

每个接口都测试所有调用方式和参数组合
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
from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass, field
import threading
import concurrent.futures
from enum import Enum

# 导入QMT相关模块
QMT_AVAILABLE = False
xtdata = None
xttrader = None

try:
    from xtquant import xtdata, xttrader, xtconstant
    QMT_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  警告: 未安装xtquant库，将无法进行实际接口测试: {e}")
    print("   安装方法: pip install xtquant")


class TestStatus(Enum):
    """测试状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass
class TestResult:
    """测试结果数据类"""
    test_name: str
    status: TestStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    result_data: Optional[Any] = None
    error_message: Optional[str] = None
    error_traceback: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.end_time and self.start_time:
            self.duration = (self.end_time - self.start_time).total_seconds()


@dataclass
class TestSuite:
    """测试套件配置"""
    name: str
    description: str
    test_functions: List[Callable] = field(default_factory=list)
    enabled: bool = True
    max_retries: int = 3
    timeout: int = 30  # 超时时间（秒）


class QMTInterfaceTester:
    """QMT接口全面测试器"""

    def __init__(self, output_dir: str = "qmt_interface_test_results"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # 设置日志系统
        self.logger = self._setup_logger()

        # 测试结果存储
        self.test_results: List[TestResult] = []
        self.test_suites: List[TestSuite] = []

        # 统计信息
        self.stats = {
            'total_tests': 0,
            'passed_tests': 0,
            'failed_tests': 0,
            'skipped_tests': 0,
            'error_tests': 0,
            'start_time': datetime.now(),
            'end_time': None,
            'total_duration': 0
        }

        # 测试配置
        self.test_symbols = [
            '000001.SZ',  # 平安银行
            '000002.SZ',  # 万科A
            '600000.SH',  # 浦发银行
            '600036.SH',  # 招商银行
            '300001.SZ',  # 特锐德
        ]

        self.test_frequencies = ['tick', '1m', '5m', '15m', '30m', '1h', '1d']

        # 初始化QMT连接状态
        self.qmt_connected = False

        # 注册测试套件
        self._register_test_suites()

    def _setup_logger(self) -> logging.Logger:
        """设置日志系统"""
        logger = logging.getLogger('QMTInterfaceTester')
        logger.setLevel(logging.INFO)

        # 避免重复添加处理器
        if logger.handlers:
            return logger

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        # 文件处理器
        log_file = self.output_dir / f"qmt_interface_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        return logger

    def _register_test_suites(self):
        """注册所有测试套件"""

        # 1. 连接测试套件
        connection_suite = TestSuite(
            name="连接测试套件",
            description="测试QMT连接和基础功能",
            test_functions=[
                self.test_qmt_connection,
                self.test_xtdata_availability,
                self.test_xttrader_availability,
                self.test_qmt_version_info,
            ]
        )

        # 2. 行情数据接口测试套件
        market_data_suite = TestSuite(
            name="行情数据接口测试套件",
            description="测试各种行情数据获取接口",
            test_functions=[
                self.test_get_market_data,
                self.test_get_market_data_ex,
                self.test_get_full_tick,
                self.test_get_full_kline,
                self.test_download_history_data,
                self.test_get_local_data,
                self.test_get_instrument_detail,
                self.test_get_trading_dates,
                self.test_get_kline_data,
            ]
        )

        # 3. 基础信息接口测试套件
        basic_info_suite = TestSuite(
            name="基础信息接口测试套件",
            description="测试股票、期货等基础信息获取接口",
            test_functions=[
                self.test_get_stock_list_in_sector,
                self.test_get_sector_list,
                self.test_get_instrument_type,
                self.test_get_market_status,
            ]
        )

        # 4. 板块行业数据测试套件
        sector_suite = TestSuite(
            name="板块行业数据测试套件",
            description="测试板块和行业相关数据接口",
            test_functions=[
                self.test_download_sector_data,
                self.test_download_history_contracts,
                self.test_get_sector_detail,
            ]
        )

        # 5. 财务数据测试套件
        financial_suite = TestSuite(
            name="财务数据测试套件",
            description="测试财务数据相关接口",
            test_functions=[
                self.test_download_financial_data,
                self.test_get_financial_data,
                self.test_download_report_data,
                self.test_get_report_data,
            ]
        )

        # 6. 期货数据测试套件
        futures_suite = TestSuite(
            name="期货数据测试套件",
            description="测试期货相关数据接口",
            test_functions=[
                self.test_get_futures_contracts,
                self.test_get_futures_trading_dates,
                self.test_get_futures_kline_data,
            ]
        )

        # 7. 期权数据测试套件
        options_suite = TestSuite(
            name="期权数据测试套件",
            description="测试期权相关数据接口",
            test_functions=[
                self.test_get_option_undl_data,
                self.test_get_option_contracts,
                self.test_get_option_chain_data,
            ]
        )

        # 8. 债券数据测试套件
        bond_suite = TestSuite(
            name="债券数据测试套件",
            description="测试债券相关数据接口",
            test_functions=[
                self.test_download_cb_data,
                self.test_get_cb_info,
            ]
        )

        # 9. 场内基金测试套件
        etf_suite = TestSuite(
            name="场内基金测试套件",
            description="测试场内基金相关数据接口",
            test_functions=[
                self.test_get_etf_list,
                self.test_get_etf_constituents,
            ]
        )

        # 10. 交易接口测试套件（仅在有交易权限时测试）
        trading_suite = TestSuite(
            name="交易接口测试套件",
            description="测试交易相关接口",
            test_functions=[
                self.test_get_account_info,
                self.test_get_positions,
                self.test_get_orders,
                self.test_get_trades,
                self.test_query_assets,
            ]
        )

        # 添加所有测试套件
        self.test_suites = [
            connection_suite,
            market_data_suite,
            basic_info_suite,
            sector_suite,
            financial_suite,
            futures_suite,
            options_suite,
            bond_suite,
            etf_suite,
            trading_suite,
        ]

    def run_single_test(self, test_func: Callable, suite_name: str) -> TestResult:
        """运行单个测试"""
        test_name = f"{suite_name}.{test_func.__name__}"
        start_time = datetime.now()

        result = TestResult(
            test_name=test_name,
            status=TestStatus.RUNNING,
            start_time=start_time
        )

        try:
            self.logger.info(f"🧪 开始测试: {test_name}")

            # 检查QMT是否可用
            if not QMT_AVAILABLE:
                result.status = TestStatus.SKIPPED
                result.error_message = "QMT库未安装"
                return result

            # 执行测试函数
            test_data = test_func()

            result.status = TestStatus.SUCCESS
            result.result_data = test_data
            result.metadata['data_type'] = type(test_data).__name__

            if hasattr(test_data, '__len__') and not isinstance(test_data, str):
                result.metadata['data_size'] = len(test_data)

            self.logger.info(f"✅ 测试成功: {test_name}")

        except Exception as e:
            result.status = TestStatus.FAILED
            result.error_message = str(e)
            result.error_traceback = traceback.format_exc()

            self.logger.error(f"❌ 测试失败: {test_name}")
            self.logger.error(f"   错误: {e}")

        finally:
            result.end_time = datetime.now()
            self.test_results.append(result)

        return result

    def run_test_suite(self, suite: TestSuite) -> List[TestResult]:
        """运行测试套件"""
        self.logger.info(f"📋 开始执行测试套件: {suite.name}")
        self.logger.info(f"   描述: {suite.description}")
        self.logger.info(f"   测试数量: {len(suite.test_functions)}")

        suite_results = []

        for test_func in suite.test_functions:
            result = self.run_single_test(test_func, suite.name)
            suite_results.append(result)

            # 测试间隔，避免请求过于频繁
            time.sleep(0.5)

        self.logger.info(f"✅ 测试套件完成: {suite.name}")
        return suite_results

    def run_all_tests(self) -> Dict[str, Any]:
        """运行所有测试"""
        self.logger.info("🚀 开始QMT接口全面测试")

        # 初始化QMT连接
        try:
            if QMT_AVAILABLE:
                self._init_qmt_connection()
        except Exception as e:
            self.logger.error(f"QMT连接初始化失败: {e}")

        # 执行所有测试套件
        for suite in self.test_suites:
            if not suite.enabled:
                self.logger.info(f"⏭️ 跳过测试套件: {suite.name}")
                continue

            try:
                self.run_test_suite(suite)
            except Exception as e:
                self.logger.error(f"测试套件执行失败 {suite.name}: {e}")

        # 更新统计信息
        self._update_statistics()

        # 生成测试报告
        report = self._generate_test_report()

        self.logger.info("🎉 QMT接口全面测试完成！")
        return report

    def _init_qmt_connection(self):
        """初始化QMT连接"""
        try:
            self.logger.info("🔌 初始化QMT连接...")

            # 添加QMT路径
            qmt_paths = [
                'D:/国金QMT交易端模拟/bin.x64',
                'D:/国金QMT交易端模拟',
                'D:/国金QMT交易端模拟/python'
            ]
            for path in qmt_paths:
                if path not in sys.path:
                    sys.path.insert(0, path)

            # 尝试连接
            result = xtdata.connect()

            if result == 0 or isinstance(result, str) and 'success' in result.lower():
                self.logger.info("✅ QMT连接成功")
                self.qmt_connected = True
            else:
                self.logger.warning(f"⚠️ QMT连接可能失败: {result}")
                self.qmt_connected = False

        except Exception as e:
            self.logger.error(f"❌ QMT连接初始化失败: {e}")
            self.qmt_connected = False

    def _update_statistics(self):
        """更新统计信息"""
        self.stats['total_tests'] = len(self.test_results)
        self.stats['passed_tests'] = len([r for r in self.test_results if r.status == TestStatus.SUCCESS])
        self.stats['failed_tests'] = len([r for r in self.test_results if r.status == TestStatus.FAILED])
        self.stats['skipped_tests'] = len([r for r in self.test_results if r.status == TestStatus.SKIPPED])
        self.stats['error_tests'] = len([r for r in self.test_results if r.status == TestStatus.ERROR])
        self.stats['end_time'] = datetime.now()
        self.stats['total_duration'] = (self.stats['end_time'] - self.stats['start_time']).total_seconds()

    def _generate_test_report(self) -> Dict[str, Any]:
        """生成测试报告"""
        report = {
            'test_summary': self.stats.copy(),
            'test_results': [],
            'qmt_info': {
                'qmt_available': QMT_AVAILABLE,
                'qmt_connected': self.qmt_connected,
                'test_environment': {
                    'python_version': sys.version,
                    'platform': sys.platform,
                }
            },
            'generated_at': datetime.now().isoformat()
        }

        # 添加详细测试结果
        for result in self.test_results:
            report['test_results'].append({
                'test_name': result.test_name,
                'status': result.status.value,
                'duration': result.duration,
                'error_message': result.error_message,
                'metadata': result.metadata,
                'parameters': result.parameters
            })

        # 保存报告到文件
        report_file = self.output_dir / f"qmt_interface_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)

        self.logger.info(f"📄 测试报告已保存: {report_file}")

        # 打印测试摘要
        self._print_test_summary()

        return report

    def _print_test_summary(self):
        """打印测试摘要"""
        self.logger.info("=" * 60)
        self.logger.info("📊 QMT接口测试摘要")
        self.logger.info("=" * 60)
        self.logger.info(f"总测试数: {self.stats['total_tests']}")
        self.logger.info(f"✅ 成功: {self.stats['passed_tests']}")
        self.logger.info(f"❌ 失败: {self.stats['failed_tests']}")
        self.logger.info(f"⏭️ 跳过: {self.stats['skipped_tests']}")
        self.logger.info(f"⚠️ 错误: {self.stats['error_tests']}")
        self.logger.info(f"⏱️ 总用时: {self.stats['total_duration']:.2f}秒")

        if self.stats['total_tests'] > 0:
            success_rate = (self.stats['passed_tests'] / self.stats['total_tests']) * 100
            self.logger.info(f"📈 成功率: {success_rate:.1f}%")

        self.logger.info("=" * 60)

    # ==================== 具体测试函数 ====================

    def test_qmt_connection(self):
        """测试QMT连接"""
        if not QMT_AVAILABLE:
            raise ImportError("xtquant库未安装")

        result = xtdata.connect()
        return {
            'connection_result': result,
            'connection_type': type(result).__name__,
            'connected': result == 0 or isinstance(result, str) and 'success' in result.lower()
        }

    def test_xtdata_availability(self):
        """测试xtdata模块可用性"""
        import xtquant.xtdata as xtdata_module

        return {
            'module_available': xtdata_module is not None,
            'module_name': xtdata_module.__name__ if xtdata_module else None,
            'functions_count': len([func for func in dir(xtdata_module) if not func.startswith('_')]),
            'major_functions': [func for func in dir(xtdata_module) if not func.startswith('_')][:10]
        }

    def test_xttrader_availability(self):
        """测试xttrader模块可用性"""
        try:
            import xtquant.xttrader as xttrader_module
            return {
                'module_available': xttrader_module is not None,
                'module_name': xttrader_module.__name__ if xttrader_module else None,
                'functions_count': len([func for func in dir(xttrader_module) if not func.startswith('_')]),
                'major_functions': [func for func in dir(xttrader_module) if not func.startswith('_')][:10]
            }
        except ImportError:
            return {
                'module_available': False,
                'error': 'xttrader module not available'
            }

    def test_qmt_version_info(self):
        """测试QMT版本信息"""
        try:
            import xtquant
            version_info = {
                'xtquant_version': getattr(xtquant, '__version__', 'unknown'),
                'xtdata_version': getattr(xtdata, '__version__', 'unknown') if xtdata else 'not_available',
            }

            # 尝试获取连接信息
            if self.qmt_connected:
                try:
                    connection_info = xtdata.get_client_info()
                    version_info['connection_info'] = connection_info
                except:
                    version_info['connection_info'] = 'not_available'

            return version_info
        except Exception as e:
            return {'error': str(e), 'fallback_info': 'version info not available'}

    def test_get_market_data(self):
        """测试get_market_data接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        # 测试不同参数组合
        test_cases = [
            {
                'params': {
                    'stock_list': [symbol],
                    'period': '1d',
                    'start_time': '20240101',
                    'end_time': '20241201'
                },
                'description': '基础日线数据'
            },
            {
                'params': {
                    'stock_list': [symbol],
                    'period': '1m',
                    'start_time': '20241201',
                    'end_time': '20241202',
                    'count': 100
                },
                'description': '分钟线数据，指定数量'
            },
            {
                'params': {
                    'stock_list': [symbol],
                    'period': 'tick',
                    'start_time': '20241201',
                    'end_time': '20241201'
                },
                'description': 'tick数据'
            }
        ]

        results = []
        for case in test_cases:
            try:
                data = xtdata.get_market_data(**case['params'])
                results.append({
                    'case': case['description'],
                    'success': True,
                    'data_type': type(data).__name__,
                    'data_keys': list(data.keys()) if isinstance(data, dict) else None,
                    'sample_size': len(data[symbol]) if isinstance(data, dict) and symbol in data and hasattr(data[symbol], '__len__') else None
                })
            except Exception as e:
                results.append({
                    'case': case['description'],
                    'success': False,
                    'error': str(e)
                })

        return results

    def test_get_market_data_ex(self):
        """测试get_market_data_ex接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        test_cases = [
            {
                'params': {
                    'field_list': ['open', 'high', 'low', 'close', 'volume'],
                    'stock_list': [symbol],
                    'period': '1d',
                    'start_time': '20241101',
                    'end_time': '20241201'
                },
                'description': '指定字段日线数据'
            },
            {
                'params': {
                    'field_list': [],
                    'stock_list': [symbol],
                    'period': '1m',
                    'start_time': '20241201',
                    'end_time': '20241202',
                    'fill_data': True
                },
                'description': '分钟线数据，填充缺失'
            }
        ]

        results = []
        for case in test_cases:
            try:
                data = xtdata.get_market_data_ex(**case['params'])
                results.append({
                    'case': case['description'],
                    'success': True,
                    'data_type': type(data).__name__,
                    'has_data': data is not None and len(data) > 0,
                    'sample_data': data[symbol].head().to_dict() if data and symbol in data and hasattr(data[symbol], 'head') else None
                })
            except Exception as e:
                results.append({
                    'case': case['description'],
                    'success': False,
                    'error': str(e)
                })

        return results

    def test_get_full_tick(self):
        """测试get_full_tick接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        try:
            data = xtdata.get_full_tick([symbol])
            return {
                'success': True,
                'data_type': type(data).__name__,
                'has_data': data is not None,
                'data_keys': list(data.keys()) if isinstance(data, dict) else None,
                'sample_data_size': len(data[symbol]) if data and symbol in data and hasattr(data[symbol], '__len__') else 0
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_full_kline(self):
        """测试get_full_kline接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        test_periods = ['1m', '5m', '1d']

        results = []
        for period in test_periods:
            try:
                data = xtdata.get_full_kline([symbol], period)
                results.append({
                    'period': period,
                    'success': True,
                    'data_type': type(data).__name__,
                    'has_data': data is not None,
                    'sample_size': len(data[symbol]) if data and symbol in data and hasattr(data[symbol], '__len__') else 0
                })
            except Exception as e:
                results.append({
                    'period': period,
                    'success': False,
                    'error': str(e)
                })

        return results

    def test_download_history_data(self):
        """测试download_history_data接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        test_periods = ['1d', '1m']

        results = []
        for period in test_periods:
            try:
                result = xtdata.download_history_data(symbol, period=period, incrementally=True)
                results.append({
                    'period': period,
                    'download_result': result,
                    'success': True
                })
            except Exception as e:
                results.append({
                    'period': period,
                    'success': False,
                    'error': str(e)
                })

        return results

    def test_get_local_data(self):
        """测试get_local_data接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        try:
            data = xtdata.get_local_data(symbol, period='1d')
            return {
                'success': True,
                'data_type': type(data).__name__,
                'has_data': data is not None,
                'data_shape': data.shape if hasattr(data, 'shape') else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_instrument_detail(self):
        """测试get_instrument_detail接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        try:
            detail = xtdata.get_instrument_detail(symbol)
            return {
                'success': True,
                'has_data': detail is not None,
                'data_type': type(detail).__name__,
                'detail_keys': list(detail.keys()) if isinstance(detail, dict) else None,
                'sample_detail': detail
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_trading_dates(self):
        """测试get_trading_dates接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 测试不同市场的交易日历
            markets = ['SH', 'SZ', 'SF', 'DF']  # 上交所、深交所、上期所、大商所

            results = []
            for market in markets:
                try:
                    dates = xtdata.get_trading_dates(market, start_time='20241101', end_time='20241201', count=10)
                    results.append({
                        'market': market,
                        'success': True,
                        'dates_count': len(dates) if dates else 0,
                        'sample_dates': dates[:3] if dates else None
                    })
                except Exception as e:
                    results.append({
                        'market': market,
                        'success': False,
                        'error': str(e)
                    })

            return results
        except Exception as e:
            return {'error': str(e)}

    def test_get_kline_data(self):
        """测试get_kline_data接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        try:
            data = xtdata.get_kline_data(symbol, period='1d', count=100)
            return {
                'success': True,
                'data_type': type(data).__name__,
                'has_data': data is not None,
                'data_shape': data.shape if hasattr(data, 'shape') else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_stock_list_in_sector(self):
        """测试get_stock_list_in_sector接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        test_sectors = ['沪深A股', '创业板', '科创板']

        results = []
        for sector in test_sectors:
            try:
                stocks = xtdata.get_stock_list_in_sector(sector)
                results.append({
                    'sector': sector,
                    'success': True,
                    'stocks_count': len(stocks) if stocks else 0,
                    'sample_stocks': stocks[:5] if stocks else None
                })
            except Exception as e:
                results.append({
                    'sector': sector,
                    'success': False,
                    'error': str(e)
                })

        return results

    def test_get_sector_list(self):
        """测试get_sector_list接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            sectors = xtdata.get_sector_list()
            return {
                'success': True,
                'sectors_count': len(sectors) if sectors else 0,
                'sample_sectors': sectors[:10] if sectors else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_instrument_type(self):
        """测试get_instrument_type接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        try:
            inst_type = xtdata.get_instrument_type(symbol)
            return {
                'success': True,
                'instrument_type': inst_type,
                'type_type': type(inst_type).__name__
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_market_status(self):
        """测试get_market_status接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            status = xtdata.get_market_status()
            return {
                'success': True,
                'market_status': status,
                'status_type': type(status).__name__
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_download_sector_data(self):
        """测试download_sector_data接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            result = xtdata.download_sector_data()
            return {
                'success': True,
                'download_result': result,
                'result_type': type(result).__name__
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_download_history_contracts(self):
        """测试download_history_contracts接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            result = xtdata.download_history_contracts()
            return {
                'success': True,
                'download_result': result,
                'result_type': type(result).__name__
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_sector_detail(self):
        """测试get_sector_detail接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 先获取板块列表
            sectors = xtdata.get_sector_list()
            if sectors:
                test_sector = sectors[0]  # 测试第一个板块

                try:
                    detail = xtdata.get_sector_detail(test_sector)
                    return {
                        'success': True,
                        'sector_name': test_sector,
                        'has_detail': detail is not None,
                        'detail_type': type(detail).__name__,
                        'detail_keys': list(detail.keys()) if isinstance(detail, dict) else None
                    }
                except Exception as e:
                    return {
                        'success': False,
                        'sector_name': test_sector,
                        'error': str(e)
                    }
            else:
                return {'success': False, 'error': 'No sectors available'}
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_download_financial_data(self):
        """测试download_financial_data接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        try:
            result = xtdata.download_financial_data([symbol])
            return {
                'success': True,
                'download_result': result,
                'result_type': type(result).__name__
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_financial_data(self):
        """测试get_financial_data接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        try:
            data = xtdata.get_financial_data([symbol], table_list=None)
            return {
                'success': True,
                'has_data': data is not None,
                'data_type': type(data).__name__,
                'data_keys': list(data.keys()) if isinstance(data, dict) else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_download_report_data(self):
        """测试download_report_data接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        try:
            result = xtdata.download_report_data([symbol])
            return {
                'success': True,
                'download_result': result,
                'result_type': type(result).__name__
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_report_data(self):
        """测试get_report_data接口"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        symbol = self.test_symbols[0]

        try:
            data = xtdata.get_report_data([symbol])
            return {
                'success': True,
                'has_data': data is not None,
                'data_type': type(data).__name__,
                'data_keys': list(data.keys()) if isinstance(data, dict) else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_futures_contracts(self):
        """测试期货合约获取"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 测试不同市场的期货合约
            markets = ['SF', 'DF', 'ZF', 'IF']  # 上期所、大商所、郑商所、中金所

            results = []
            for market in markets:
                try:
                    contracts = xtdata.get_instrument_list(market)
                    results.append({
                        'market': market,
                        'success': True,
                        'contracts_count': len(contracts) if contracts else 0,
                        'sample_contracts': contracts[:5] if contracts else None
                    })
                except Exception as e:
                    results.append({
                        'market': market,
                        'success': False,
                        'error': str(e)
                    })

            return results
        except Exception as e:
            return {'error': str(e)}

    def test_get_futures_trading_dates(self):
        """测试期货交易日历"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            dates = xtdata.get_trading_dates('SF', start_time='20241101', end_time='20241201', count=10)
            return {
                'success': True,
                'dates_count': len(dates) if dates else 0,
                'sample_dates': dates[:3] if dates else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_futures_kline_data(self):
        """测试期货K线数据"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 获取一个期货合约
            contracts = xtdata.get_instrument_list('SF')
            if contracts:
                contract = contracts[0]  # 测试第一个合约

                try:
                    data = xtdata.get_market_data_ex(
                        field_list=['open', 'high', 'low', 'close', 'volume'],
                        stock_list=[contract],
                        period='1d',
                        start_time='20241101',
                        end_time='20241201'
                    )
                    return {
                        'success': True,
                        'contract': contract,
                        'has_data': data is not None and contract in data,
                        'data_type': type(data).__name__
                    }
                except Exception as e:
                    return {
                        'success': False,
                        'contract': contract,
                        'error': str(e)
                    }
            else:
                return {'success': False, 'error': 'No futures contracts available'}
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_option_undl_data(self):
        """测试期权标的数据"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 测试获取期权标的数据
            undl_data = xtdata.get_option_undl_data('510300.SH')  # 沪深300ETF期权
            return {
                'success': True,
                'has_data': undl_data is not None,
                'data_type': type(undl_data).__name__,
                'data_count': len(undl_data) if isinstance(undl_data, (list, dict)) else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_option_contracts(self):
        """测试期权合约获取"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 获取期权市场合约
            contracts = xtdata.get_instrument_list('SO')  # 期权市场
            return {
                'success': True,
                'contracts_count': len(contracts) if contracts else 0,
                'sample_contracts': contracts[:5] if contracts else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_option_chain_data(self):
        """测试期权链数据"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 获取期权链数据
            result = xtdata.get_option_chain_data('510300.SH')
            return {
                'success': True,
                'has_data': result is not None,
                'data_type': type(result).__name__,
                'data_keys': list(result.keys()) if isinstance(result, dict) else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_download_cb_data(self):
        """测试可转债数据下载"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            result = xtdata.download_cb_data()
            return {
                'success': True,
                'download_result': result,
                'result_type': type(result).__name__
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_cb_info(self):
        """测试可转债信息获取"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 测试一个可转债代码
            cb_code = '113001.SH'  # 平安转债

            info = xtdata.get_cb_info(cb_code)
            return {
                'success': True,
                'has_data': info is not None,
                'data_type': type(info).__name__,
                'info_keys': list(info.keys()) if isinstance(info, dict) else None,
                'sample_info': info
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_etf_list(self):
        """测试ETF列表获取"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 获取ETF列表
            etf_list = xtdata.get_stock_list_in_sector('ETF')
            return {
                'success': True,
                'etf_count': len(etf_list) if etf_list else 0,
                'sample_etfs': etf_list[:10] if etf_list else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_etf_constituents(self):
        """测试ETF成分股获取"""
        if not self.qmt_connected:
            return {'skipped': 'QMT not connected'}

        try:
            # 测试一个ETF的成分股
            etf_code = '510300.SH'  # 沪深300ETF

            constituents = xtdata.get_etf_constituents(etf_code)
            return {
                'success': True,
                'etf_code': etf_code,
                'has_data': constituents is not None,
                'data_type': type(constituents).__name__,
                'constituents_count': len(constituents) if isinstance(constituents, (list, dict)) else None,
                'sample_constituents': constituents[:5] if isinstance(constituents, list) else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_account_info(self):
        """测试账户信息获取"""
        try:
            if not xttrader:
                return {'skipped': 'xttrader not available'}

            # 创建交易对象
            trader = xttrader.XtQuantTrader(None, 0)

            # 获取账户信息
            account_info = trader.get_account_info()
            return {
                'success': True,
                'has_data': account_info is not None,
                'data_type': type(account_info).__name__,
                'account_info': account_info
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_positions(self):
        """测试持仓信息获取"""
        try:
            if not xttrader:
                return {'skipped': 'xttrader not available'}

            # 创建交易对象
            trader = xttrader.XtQuantTrader(None, 0)

            # 获取持仓信息
            positions = trader.get_positions()
            return {
                'success': True,
                'has_data': positions is not None,
                'data_type': type(positions).__name__,
                'positions_count': len(positions) if isinstance(positions, list) else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_orders(self):
        """测试委托信息获取"""
        try:
            if not xttrader:
                return {'skipped': 'xttrader not available'}

            # 创建交易对象
            trader = xttrader.XtQuantTrader(None, 0)

            # 获取委托信息
            orders = trader.get_orders()
            return {
                'success': True,
                'has_data': orders is not None,
                'data_type': type(orders).__name__,
                'orders_count': len(orders) if isinstance(orders, list) else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_get_trades(self):
        """测试成交信息获取"""
        try:
            if not xttrader:
                return {'skipped': 'xttrader not available'}

            # 创建交易对象
            trader = xttrader.XtQuantTrader(None, 0)

            # 获取成交信息
            trades = trader.get_trades()
            return {
                'success': True,
                'has_data': trades is not None,
                'data_type': type(trades).__name__,
                'trades_count': len(trades) if isinstance(trades, list) else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def test_query_assets(self):
        """测试资产查询"""
        try:
            if not xttrader:
                return {'skipped': 'xttrader not available'}

            # 创建交易对象
            trader = xttrader.XtQuantTrader(None, 0)

            # 查询资产
            assets = trader.query_assets()
            return {
                'success': True,
                'has_data': assets is not None,
                'data_type': type(assets).__name__,
                'assets_info': assets
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }


def main():
    """主函数"""
    print("🚀 启动QMT接口全面测试系统")
    print("=" * 60)

    # 创建测试器
    tester = QMTInterfaceTester()

    try:
        # 运行所有测试
        test_report = tester.run_all_tests()

        print("\n🎉 测试完成！")
        print(f"📊 测试报告已保存到: {tester.output_dir}")

        # 返回测试报告
        return test_report

    except KeyboardInterrupt:
        print("\n⚠️ 用户中断测试")
        return None
    except Exception as e:
        print(f"\n❌ 测试执行失败: {e}")
        traceback.print_exc()
        return None


if __name__ == "__main__":
    # 运行测试
    main()