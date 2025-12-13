#!/usr/bin/env python3
"""
QMT接口调用方式分析和记录系统

全面测试每个接口的不同调用方式，记录：
1. 参数组合效果
2. 返回数据结构
3. 性能表现
4. 最佳实践建议
"""

import time
import json
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import traceback

class QMTInterfaceUsageAnalyzer:
    """QMT接口调用方式分析器"""

    def __init__(self):
        self.xtdata = None
        self.test_results = {}
        self.start_time = datetime.now()
        self.output_dir = Path("qmt_interface_usage_analysis")
        self.output_dir.mkdir(exist_ok=True)

    def init_qmt(self):
        """初始化QMT连接"""
        try:
            from xtquant import xtdata
            self.xtdata = xtdata
            result = xtdata.connect()
            if 'IPythonApiClient' in str(result):
                print("✅ QMT连接成功")
                return True
            else:
                print("❌ QMT连接失败")
                return False
        except Exception as e:
            print(f"❌ QMT初始化失败: {e}")
            return False

    def test_market_data_interface(self):
        """测试行情数据接口的不同调用方式"""
        print("\n📊 测试行情数据接口调用方式...")

        interface_name = "get_market_data"
        test_cases = [
            {
                'name': '基础单股票日线',
                'params': {
                    'stock_list': ['000001.SZ'],
                    'period': '1d',
                    'start_time': '20241201',
                    'end_time': '20241210'
                },
                'expected': '单个股票OHLCV数据'
            },
            {
                'name': '多股票日线',
                'params': {
                    'stock_list': ['000001.SZ', '600000.SH', '000002.SZ'],
                    'period': '1d',
                    'start_time': '20241201',
                    'end_time': '20241210'
                },
                'expected': '多个股票OHLCV数据'
            },
            {
                'name': '单股票分钟线',
                'params': {
                    'stock_list': ['000001.SZ'],
                    'period': '1m',
                    'start_time': '20241201',
                    'end_time': '20241202'
                },
                'expected': '分钟级OHLCV数据'
            },
            {
                'name': '5分钟K线',
                'params': {
                    'stock_list': ['000001.SZ'],
                    'period': '5m',
                    'start_time': '20241201',
                    'end_time': '20241202'
                },
                'expected': '5分钟K线数据'
            },
            {
                'name': 'tick数据',
                'params': {
                    'stock_list': ['000001.SZ'],
                    'period': 'tick',
                    'start_time': '20241201',
                    'end_time': '20241201'
                },
                'expected': 'tick级分笔数据'
            },
            {
                'name': '指定数量获取',
                'params': {
                    'stock_list': ['000001.SZ'],
                    'period': '1d',
                    'count': 10
                },
                'expected': '最近10条日线数据'
            },
            {
                'name': '复权类型前复权',
                'params': {
                    'stock_list': ['000001.SZ'],
                    'period': '1d',
                    'start_time': '20241101',
                    'end_time': '20241210',
                    'dividend_type': 'front'
                },
                'expected': '前复权日线数据'
            }
        ]

        results = []
        for test_case in test_cases:
            result = self._execute_test_case(interface_name, test_case)
            results.append(result)

        return {interface_name: results}

    def test_market_data_ex_interface(self):
        """测试扩展行情数据接口的不同调用方式"""
        print("\n📊 测试扩展行情数据接口调用方式...")

        interface_name = "get_market_data_ex"
        test_cases = [
            {
                'name': '指定字段获取',
                'params': {
                    'field_list': ['open', 'high', 'low', 'close', 'volume'],
                    'stock_list': ['000001.SZ'],
                    'period': '1d',
                    'start_time': '20241201',
                    'end_time': '20241210'
                },
                'expected': '指定字段的日线数据'
            },
            {
                'name': '获取所有字段',
                'params': {
                    'field_list': [],
                    'stock_list': ['000001.SZ'],
                    'period': '1d',
                    'start_time': '20241201',
                    'end_time': '20241210'
                },
                'expected': '所有可用字段的数据'
            },
            {
                'name': '多股票指定字段',
                'params': {
                    'field_list': ['close', 'volume', 'amount'],
                    'stock_list': ['000001.SZ', '600000.SH'],
                    'period': '1d',
                    'start_time': '20241201',
                    'end_time': '20241210'
                },
                'expected': '多股票指定字段数据'
            },
            {
                'name': '填充缺失数据',
                'params': {
                    'field_list': ['open', 'close'],
                    'stock_list': ['000001.SZ'],
                    'period': '1m',
                    'start_time': '20241201',
                    'end_time': '20241202',
                    'fill_data': True
                },
                'expected': '填充缺失的分钟数据'
            },
            {
                'name': '分钟数据指定数量',
                'params': {
                    'field_list': ['close', 'volume'],
                    'stock_list': ['000001.SZ'],
                    'period': '1m',
                    'count': 100
                },
                'expected': '最近100条分钟数据'
            }
        ]

        results = []
        for test_case in test_cases:
            result = self._execute_test_case(interface_name, test_case)
            results.append(result)

        return {interface_name: results}

    def test_sector_interfaces(self):
        """测试板块相关接口的不同调用方式"""
        print("\n🏢 测试板块接口调用方式...")

        results = {}

        # 测试get_sector_list
        interface_name = "get_sector_list"
        test_cases = [
            {
                'name': '获取所有板块',
                'params': {},
                'expected': '返回所有可用板块列表'
            }
        ]

        sector_results = []
        for test_case in test_cases:
            result = self._execute_test_case(interface_name, test_case)
            sector_results.append(result)

        results[interface_name] = sector_results

        # 测试get_stock_list_in_sector
        interface_name = "get_stock_list_in_sector"
        test_cases = [
            {
                'name': '沪深A股板块',
                'params': {'sector_name': '沪深A股'},
                'expected': '返回沪深A股所有股票代码'
            },
            {
                'name': '创业板板块',
                'params': {'sector_name': '创业板'},
                'expected': '返回创业板所有股票代码'
            },
            {
                'name': '科创板板块',
                'params': {'sector_name': '科创板'},
                'expected': '返回科创板所有股票代码'
            },
            {
                'name': 'ETF板块',
                'params': {'sector_name': 'ETF'},
                'expected': '返回所有ETF代码'
            }
        ]

        stock_results = []
        for test_case in test_cases:
            result = self._execute_test_case(interface_name, test_case)
            stock_results.append(result)

        results[interface_name] = stock_results

        return results

    def test_basic_info_interfaces(self):
        """测试基础信息接口的不同调用方式"""
        print("\nℹ️ 测试基础信息接口调用方式...")

        results = {}

        # 测试get_instrument_detail
        interface_name = "get_instrument_detail"
        test_cases = [
            {
                'name': '深交所股票详情',
                'params': {'stock_code': '000001.SZ'},
                'expected': '返回深交所股票详细基础信息'
            },
            {
                'name': '上交所股票详情',
                'params': {'stock_code': '600000.SH'},
                'expected': '返回上交所股票详细基础信息'
            },
            {
                'name': '创业板股票详情',
                'params': {'stock_code': '300001.SZ'},
                'expected': '返回创业板股票详细基础信息'
            }
        ]

        detail_results = []
        for test_case in test_cases:
            result = self._execute_test_case(interface_name, test_case)
            detail_results.append(result)

        results[interface_name] = detail_results

        # 测试get_trading_dates
        interface_name = "get_trading_dates"
        test_cases = [
            {
                'name': '上交所交易日历',
                'params': {
                    'market': 'SH',
                    'start_time': '20241201',
                    'end_time': '20241231'
                },
                'expected': '返回上交所指定日期范围交易日'
            },
            {
                'name': '深交所交易日历',
                'params': {
                    'market': 'SZ',
                    'start_time': '20241201',
                    'end_time': '20241231'
                },
                'expected': '返回深交所指定日期范围交易日'
            },
            {
                'name': '指定数量交易日',
                'params': {
                    'market': 'SH',
                    'count': 20
                },
                'expected': '返回上交所最近20个交易日'
            },
            {
                'name': '期货交易日历',
                'params': {
                    'market': 'SF',
                    'start_time': '20241201',
                    'end_time': '20241231'
                },
                'expected': '返回上期所交易日历'
            }
        ]

        trading_results = []
        for test_case in test_cases:
            result = self._execute_test_case(interface_name, test_case)
            trading_results.append(result)

        results[interface_name] = trading_results

        return results

    def test_download_interfaces(self):
        """测试数据下载接口的不同调用方式"""
        print("\n⬇️ 测试数据下载接口调用方式...")

        results = {}

        # 测试download_history_data
        interface_name = "download_history_data"
        test_cases = [
            {
                'name': '单股票日线下载',
                'params': {
                    'stock_list': '000001.SZ',
                    'period': '1d',
                    'incrementally': True
                },
                'expected': '增量下载单股票日线历史数据'
            },
            {
                'name': '多股票日线下载',
                'params': {
                    'stock_list': ['000001.SZ', '600000.SH'],
                    'period': '1d',
                    'incrementally': True
                },
                'expected': '增量下载多股票日线历史数据'
            },
            {
                'name': '分钟数据下载',
                'params': {
                    'stock_list': '000001.SZ',
                    'period': '1m',
                    'incrementally': False
                },
                'expected': '全量下载分钟线历史数据'
            },
            {
                'name': '5分钟数据下载',
                'params': {
                    'stock_list': '000001.SZ',
                    'period': '5m',
                    'incrementally': True
                },
                'expected': '增量下载5分钟线历史数据'
            }
        ]

        download_results = []
        for test_case in test_cases:
            result = self._execute_test_case(interface_name, test_case)
            download_results.append(result)

        results[interface_name] = download_results

        return results

    def _execute_test_case(self, interface_name: str, test_case: Dict) -> Dict:
        """执行单个测试用例"""
        print(f"  测试: {test_case['name']}")

        start_time = time.time()

        try:
            # 获取接口函数
            func = getattr(self.xtdata, interface_name)

            # 执行接口调用
            result = func(**test_case['params'])

            execution_time = time.time() - start_time

            # 分析返回结果
            analysis = self._analyze_result(result, test_case['expected'])

            test_result = {
                'test_name': test_case['name'],
                'parameters': test_case['params'],
                'expected': test_case['expected'],
                'success': True,
                'execution_time': execution_time,
                'result_analysis': analysis,
                'timestamp': datetime.now().isoformat()
            }

            print(f"    ✅ 成功 ({execution_time:.3f}s) - {analysis['summary']}")

        except Exception as e:
            execution_time = time.time() - start_time
            test_result = {
                'test_name': test_case['name'],
                'parameters': test_case['params'],
                'expected': test_case['expected'],
                'success': False,
                'execution_time': execution_time,
                'error_message': str(e),
                'error_traceback': traceback.format_exc(),
                'timestamp': datetime.now().isoformat()
            }

            print(f"    ❌ 失败 ({execution_time:.3f}s) - {str(e)[:100]}")

        return test_result

    def _analyze_result(self, result: Any, expected: str) -> Dict:
        """分析接口返回结果"""
        analysis = {
            'return_type': type(result).__name__,
            'summary': '',
            'data_structure': {},
            'sample_data': None
        }

        if result is None:
            analysis['summary'] = '返回None，通常表示操作成功但无数据返回'
        elif isinstance(result, dict):
            if not result:
                analysis['summary'] = '返回空字典'
            else:
                analysis['summary'] = f'返回字典，包含{len(result)}个键'
                analysis['data_structure'] = {
                    'keys': list(result.keys()),
                    'sample_keys': list(result.keys())[:5],
                    'key_count': len(result)
                }

                # 分析数据内容
                sample_data = {}
                for key, value in list(result.items())[:3]:
                    if hasattr(value, 'shape'):
                        sample_data[key] = f"{type(value).__name__} {value.shape}"
                    elif isinstance(value, (list, dict)):
                        sample_data[key] = f"{type(value).__name__} ({len(value)} items)"
                    else:
                        sample_data[key] = str(value)[:50]

                analysis['sample_data'] = sample_data

        elif isinstance(result, list):
            if not result:
                analysis['summary'] = '返回空列表'
            else:
                analysis['summary'] = f'返回列表，包含{len(result)}个元素'
                analysis['data_structure'] = {
                    'length': len(result),
                    'first_item_type': type(result[0]).__name__ if result else None
                }

                if result and len(result) > 0:
                    first_item = result[0]
                    if isinstance(first_item, str):
                        analysis['sample_data'] = {
                            'first_items': result[:5]
                        }
                    else:
                        analysis['sample_data'] = {
                            'first_item_type': type(first_item).__name__,
                            'first_item_preview': str(first_item)[:100]
                        }

        elif hasattr(result, 'shape'):  # pandas DataFrame 或 numpy array
            analysis['summary'] = f'返回{type(result).__name__}，形状{result.shape}'
            analysis['data_structure'] = {
                'shape': result.shape,
                'columns': list(result.columns) if hasattr(result, 'columns') else None,
                'dtypes': str(result.dtypes.to_dict()) if hasattr(result, 'dtypes') else None
            }

            if hasattr(result, 'head'):
                analysis['sample_data'] = {
                    'head_data': result.head(3).to_dict('records') if not result.empty else []
                }

        else:
            analysis['summary'] = f'返回{type(result).__name__}对象'
            analysis['sample_data'] = str(result)[:200]

        return analysis

    def run_comprehensive_analysis(self):
        """运行全面的接口调用方式分析"""
        print("🚀 开始QMT接口调用方式全面分析...")

        if not self.init_qmt():
            print("❌ QMT初始化失败，停止分析")
            return

        # 运行各类接口分析
        all_results = {}

        # 1. 行情数据接口
        all_results.update(self.test_market_data_interface())
        time.sleep(1)  # 避免请求过于频繁

        # 2. 扩展行情数据接口
        all_results.update(self.test_market_data_ex_interface())
        time.sleep(1)

        # 3. 板块接口
        all_results.update(self.test_sector_interfaces())
        time.sleep(1)

        # 4. 基础信息接口
        all_results.update(self.test_basic_info_interfaces())
        time.sleep(1)

        # 5. 下载接口
        all_results.update(self.test_download_interfaces())

        # 生成分析报告
        self._generate_usage_report(all_results)

        return all_results

    def _generate_usage_report(self, results: Dict):
        """生成接口使用方式报告"""
        print("\n📊 生成接口使用方式报告...")

        # 生成详细的JSON报告
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        json_file = self.output_dir / f"qmt_interface_usage_analysis_{timestamp}.json"

        report_data = {
            'analysis_info': {
                'start_time': self.start_time.isoformat(),
                'end_time': datetime.now().isoformat(),
                'total_duration': (datetime.now() - self.start_time).total_seconds()
            },
            'interface_analysis': results,
            'recommendations': self._generate_recommendations(results)
        }

        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False, default=str)

        # 生成Markdown使用指南
        md_file = self.output_dir / f"QMT接口使用指南_{timestamp}.md"
        self._generate_usage_guide(results, md_file)

        # 生成最佳实践文档
        best_practices_file = self.output_dir / f"QMT接口最佳实践_{timestamp}.md"
        self._generate_best_practices(results, best_practices_file)

        print(f"✅ 报告已生成:")
        print(f"  详细分析: {json_file}")
        print(f"  使用指南: {md_file}")
        print(f"  最佳实践: {best_practices_file}")

    def _generate_recommendations(self, results: Dict) -> Dict:
        """生成接口使用建议"""
        recommendations = {
            'performance': [],
            'usage_patterns': [],
            'best_practices': []
        }

        for interface_name, test_results in results.items():
            if not test_results:
                continue

            # 分析性能
            successful_tests = [t for t in test_results if t['success']]
            if successful_tests:
                avg_time = sum(t['execution_time'] for t in successful_tests) / len(successful_tests)
                min_time = min(t['execution_time'] for t in successful_tests)

                if avg_time > 1.0:
                    recommendations['performance'].append(
                        f"{interface_name}: 平均响应时间{avg_time:.3f}s，建议批量调用或缓存结果"
                    )
                elif min_time < 0.1:
                    recommendations['performance'].append(
                        f"{interface_name}: 响应速度快，适合频繁调用"
                    )

        return recommendations

    def _generate_usage_guide(self, results: Dict, output_file: Path):
        """生成接口使用指南"""
        content = []

        content.append("# QMT接口使用指南")
        content.append(f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        content.append("\n本文档基于实际接口测试结果，提供最佳调用方式和参数建议。")

        for interface_name, test_results in results.items():
            if not test_results:
                continue

            content.append(f"\n## {interface_name}")
            content.append(f"\n### 接口说明")

            successful_tests = [t for t in test_results if t['success']]

            if successful_tests:
                content.append(f"✅ 测试成功率: {len(successful_tests)}/{len(test_results)} ({len(successful_tests)/len(test_results)*100:.1f}%)")

                # 性能统计
                avg_time = sum(t['execution_time'] for t in successful_tests) / len(successful_tests)
                max_time = max(t['execution_time'] for t in successful_tests)
                min_time = min(t['execution_time'] for t in successful_tests)

                content.append(f"\n**性能统计**:")
                content.append(f"- 平均响应时间: {avg_time:.3f}s")
                content.append(f"- 最快响应时间: {min_time:.3f}s")
                content.append(f"- 最慢响应时间: {max_time:.3f}s")

                content.append(f"\n### 推荐调用方式")

                # 找出最佳实践
                for test in successful_tests:
                    if test['execution_time'] <= avg_time * 1.2:  # 性能较好的调用方式
                        content.append(f"\n#### {test['test_name']} ⭐推荐")
                        content.append(f"```python")
                        content.append(f"# 参数说明")
                        for param, value in test['parameters'].items():
                            content.append(f"{param} = {repr(value)}")

                        content.append(f"\n# 调用示例")
                        content.append(f"result = xtdata.{interface_name}(")

                        param_lines = []
                        for param, value in test['parameters'].items():
                            param_lines.append(f"    {param}={repr(value)}")

                        content.append(",\n".join(param_lines))
                        content.append(")")
                        content.append("```")

                        content.append(f"**结果**: {test['result_analysis']['summary']}")

                        if test['result_analysis'].get('sample_data'):
                            content.append(f"**数据示例**: {test['result_analysis']['sample_data']}")

                # 不推荐的调用方式
                slow_tests = [t for t in successful_tests if t['execution_time'] > avg_time * 1.5]
                if slow_tests:
                    content.append(f"\n### 不推荐的调用方式")
                    for test in slow_tests:
                        content.append(f"\n#### {test['test_name']} ⚠️较慢")
                        content.append(f"响应时间: {test['execution_time']:.3f}s (比平均慢{((test['execution_time']/avg_time-1)*100):.1f}%)")

            # 失败的测试
            failed_tests = [t for t in test_results if not t['success']]
            if failed_tests:
                content.append(f"\n### 已知问题")
                for test in failed_tests:
                    content.append(f"\n**{test['test_name']}**:")
                    content.append(f"- 错误: {test['error_message']}")

        content.append(f"\n---")
        content.append(f"*本指南基于实际接口测试生成，建议结合具体使用场景选择最佳调用方式*")

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))

    def _generate_best_practices(self, results: Dict, output_file: Path):
        """生成最佳实践文档"""
        content = []

        content.append("# QMT接口最佳实践")
        content.append(f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        content.append("\n基于接口测试结果总结的最佳使用建议。")

        content.append("\n## 🚀 性能优化建议")
        content.append("\n### 1. 数据获取优化")
        content.append("```python")
        content.append("# ✅ 推荐: 批量获取多只股票数据")
        content.append("data = xtdata.get_market_data_ex(")
        content.append("    field_list=['open', 'high', 'low', 'close', 'volume'],")
        content.append("    stock_list=['000001.SZ', '600000.SH', '000002.SZ'],  # 批量获取")
        content.append("    period='1d',")
        content.append("    start_time='20241201',")
        content.append("    end_time='20241210'")
        content.append(")")
        content.append("")
        content.append("# ❌ 不推荐: 循环单只获取")
        content.append("# for stock in ['000001.SZ', '600000.SH', '000002.SZ']:")
        content.append("#     data = xtdata.get_market_data([stock], '1d', ...)")
        content.append("```")

        content.append("\n### 2. 参数选择建议")
        content.append("```python")
        content.append("# ✅ 使用扩展接口获取指定字段")
        content.append("data = xtdata.get_market_data_ex(")
        content.append("    field_list=['close', 'volume'],  # 只获取需要的字段")
        content.append("    stock_list=stock_list,")
        content.append("    period='1d'")
        content.append(")")
        content.append("")
        content.append("# ✅ 使用增量下载")
        content.append("xtdata.download_history_data('000001.SZ', period='1d', incrementally=True)")
        content.append("```")

        content.append("\n## 📊 数据结构建议")
        content.append("\n### 1. 返回数据类型")
        content.append("- `get_market_data()`: 返回字典，键为股票代码")
        content.append("- `get_market_data_ex()`: 返回字典，键为股票代码")
        content.append("- `get_trading_dates()`: 返回时间戳列表")
        content.append("- `get_stock_list_in_sector()`: 返回股票代码字符串列表")

        content.append("\n### 2. 数据处理建议")
        content.append("```python")
        content.append("# 将时间戳转换为可读格式")
        content.append("import pandas as pd")
        content.append("")
        content.append("trading_dates = xtdata.get_trading_dates('SH', count=10)")
        content.append("date_strings = pd.to_datetime(trading_dates, unit='ms').strftime('%Y-%m-%d')")
        content.append("print(date_strings)  # ['2024-12-01', '2024-12-02', ...]")
        content.append("```")

        content.append("\n## 🏗️ 项目集成建议")
        content.append("\n### 1. 连接管理")
        content.append("```python")
        content.append("class QMTDataLoader:")
        content.append("    def __init__(self):")
        content.append("        self.xtdata = None")
        content.append("        self.connected = False")
        content.append("    ")
        content.append("    def connect(self):")
        content.append("        if not self.connected:")
        content.append("            from xtquant import xtdata")
        content.append("            self.xtdata = xtdata")
        content.append("            result = self.xtdata.connect()")
        content.append("            self.connected = 'IPythonApiClient' in str(result)")
        content.append("        return self.connected")
        content.append("    ")
        content.append("    def get_stock_data(self, stock_list, period='1d', **kwargs):")
        content.append("        if not self.connect():")
        content.append("            raise ConnectionError('QMT连接失败')")
        content.append("        ")
        content.append("        return self.xtdata.get_market_data_ex(")
        content.append("            field_list=['open', 'high', 'low', 'close', 'volume'],")
        content.append("            stock_list=stock_list,")
        content.append("            period=period,")
        content.append("            **kwargs")
        content.append("        )")
        content.append("```")

        content.append("\n### 2. 错误处理")
        content.append("```python")
        content.append("def safe_qmt_call(func, *args, max_retries=3, **kwargs):")
        content.append("    for attempt in range(max_retries):")
        content.append("        try:")
        content.append("            result = func(*args, **kwargs)")
        content.append("            return result, None")
        content.append("        except Exception as e:")
        content.append("            if attempt == max_retries - 1:")
        content.append("                return None, str(e)")
        content.append("            time.sleep(0.5 * (attempt + 1))  # 指数退避")
        content.append("```")

        content.append("\n## 📋 接口选择指南")

        # 基于测试结果生成选择指南
        content.append("\n### 获取股票数据")
        content.append("- **单只股票基础数据**: `get_market_data()`")
        content.append("- **多只股票指定字段**: `get_market_data_ex()` ⭐推荐")
        content.append("- **历史数据下载**: `download_history_data()`")

        content.append("\n### 获取基础信息")
        content.append("- **股票详情**: `get_instrument_detail()`")
        content.append("- **交易日历**: `get_trading_dates()`")
        content.append("- **板块列表**: `get_sector_list()`")
        content.append("- **板块成分股**: `get_stock_list_in_sector()`")

        content.append("\n---")
        content.append("*本文档基于实际接口测试生成，建议结合具体使用场景选择合适的接口和参数*")

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))


def main():
    """主函数"""
    print("🚀 启动QMT接口调用方式分析系统")
    print("="*60)

    analyzer = QMTInterfaceUsageAnalyzer()

    try:
        results = analyzer.run_comprehensive_analysis()
        print(f"\n🎉 分析完成！")
        print(f"📊 共分析了{len(results)}个接口")

        # 统计信息
        total_tests = sum(len(test_results) for test_results in results.values())
        successful_tests = sum(
            len([t for t in test_results if t['success']])
            for test_results in results.values()
        )

        print(f"✅ 成功测试: {successful_tests}/{total_tests} ({successful_tests/total_tests*100:.1f}%)")

    except KeyboardInterrupt:
        print("\n⚠️ 用户中断分析")
    except Exception as e:
        print(f"\n❌ 分析执行失败: {e}")
        traceback.print_exc()


if __name__ == "__main__":
    main()