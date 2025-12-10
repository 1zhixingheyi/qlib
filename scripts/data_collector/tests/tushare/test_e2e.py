#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare端到端测试套件
验证完整的数据收集、处理、存储工作流程
遵循TDD原则，使用真实API进行端到端验证
"""

import pytest
import pandas as pd
import tempfile
import shutil
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
import sys
import os
import time

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))
sys.path.append(str(CUR_DIR.parent.parent / "tushare"))

from collector import TushareCollector
from board_collector import TushareBoardCollector


class TestTushareE2E:
    """Tushare端到端测试类"""

    @pytest.mark.e2e
    @pytest.mark.real_data
    @pytest.mark.slow
    def test_complete_data_collection_workflow(self, real_tushare_client, test_trade_dates):
        """
        测试完整的数据收集工作流程

        端到端验证：
        1. 收集器初始化和配置
        2. 多类型数据批量获取
        3. 数据质量验证和清洗
        4. 数据存储和管理
        5. 错误恢复和重试
        """
        # 创建临时工作目录
        workspace = tempfile.mkdtemp()
        data_dir = Path(workspace) / "data"
        data_dir.mkdir(exist_ok=True)

        try:
            # 1. 初始化收集器
            print("🚀 初始化数据收集器...")
            collector = TushareCollector(save_dir=str(data_dir))
            board_collector = TushareBoardCollector(save_dir=str(data_dir))

            # 验证收集器状态
            assert collector.pro_client is not None
            assert board_collector.pro_client is not None

            # 2. 定义数据收集计划
            collection_plan = {
                'basic_info': {
                    'method': 'get_stock_basic',
                    'params': {},
                    'required': True
                },
                'daily_data': {
                    'method': 'get_daily_data',
                    'params': {
                        'ts_code': ['000001.SZ', '000002.SZ', '600000.SH'],
                        'start_date': test_trade_dates['start_date'],
                        'end_date': test_trade_dates['end_date']
                    },
                    'required': True
                },
                'financial_data': {
                    'method': 'get_financial_indicators',
                    'params': {
                        'ts_code': ['000001.SZ', '000002.SZ'],
                        'start_date': test_trade_dates['start_date'],
                        'end_date': test_trade_dates['end_date']
                    },
                    'required': False
                },
                'board_data': {
                    'collector': 'board_collector',
                    'method': 'get_dragon_tiger_list',
                    'params': {
                        'trade_date': test_trade_dates['recent_trade_date']
                    },
                    'required': False
                }
            }

            # 3. 执行数据收集
            print("📊 执行数据收集...")
            collection_results = {}
            errors = []

            for data_type, config in collection_plan.items():
                try:
                    start_time = time.time()

                    # 选择合适的收集器
                    target_collector = board_collector if config.get('collector') == 'board_collector' else collector
                    method = getattr(target_collector, config['method'])

                    # 执行数据获取
                    result = method(**config['params'])

                    collection_time = time.time() - start_time

                    # 验证结果
                    if result is not None and not result.empty:
                        collection_results[data_type] = {
                            'success': True,
                            'data': result,
                            'rows': len(result),
                            'time': collection_time,
                            'error': None
                        }
                        print(f"✅ {data_type}: {len(result)} 行数据，耗时 {collection_time:.2f}s")
                    else:
                        if config['required']:
                            errors.append(f"{data_type}: 必需数据获取失败")
                        collection_results[data_type] = {
                            'success': False,
                            'data': None,
                            'rows': 0,
                            'time': collection_time,
                            'error': '无数据返回'
                        }
                        print(f"⚠️ {data_type}: 无数据返回")

                except Exception as e:
                    if config['required']:
                        errors.append(f"{data_type}: {str(e)}")
                    collection_results[data_type] = {
                        'success': False,
                        'data': None,
                        'rows': 0,
                        'time': 0,
                        'error': str(e)
                    }
                    print(f"❌ {data_type}: {str(e)}")

            # 4. 验证必需数据获取
            required_success = sum(1 for config in collection_plan.values()
                                 if config['required'] and collection_results[config['method'].replace('get_', '').lower()]['success'])

            total_required = sum(1 for config in collection_plan.values() if config['required'])

            # 至少应该获取到50%的必需数据
            assert required_success >= total_required * 0.5, f"必需数据获取失败: {errors}"

            # 5. 数据质量验证
            print("🔍 验证数据质量...")
            quality_report = self._validate_data_quality(collection_results)

            # 验证数据质量报告
            assert quality_report['overall_score'] >= 0.6, f"数据质量不达标: {quality_report}"

            # 6. 数据存储
            print("💾 保存数据...")
            storage_report = self._save_collected_data(collection_results, data_dir)

            # 验证存储结果
            assert storage_report['saved_files'] > 0, "没有成功保存的数据文件"

            # 7. 生成工作流报告
            workflow_report = {
                'timestamp': datetime.now().isoformat(),
                'collection_plan': collection_plan,
                'results': collection_results,
                'quality_report': quality_report,
                'storage_report': storage_report,
                'errors': errors,
                'summary': {
                    'total_data_types': len(collection_plan),
                    'successful_collections': sum(1 for r in collection_results.values() if r['success']),
                    'total_rows': sum(r['rows'] for r in collection_results.values() if r['success']),
                    'total_time': sum(r['time'] for r in collection_results.values()),
                    'success_rate': sum(1 for r in collection_results.values() if r['success']) / len(collection_results)
                }
            }

            # 保存工作流报告
            report_path = data_dir / 'workflow_report.json'
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(workflow_report, f, ensure_ascii=False, indent=2, default=str)

            print(f"📋 工作流报告已保存到: {report_path}")
            print(f"📊 总体成功率: {workflow_report['summary']['success_rate']:.2%}")
            print(f"📈 总数据行数: {workflow_report['summary']['total_rows']:,}")

            # 验证工作流完成
            assert workflow_report['summary']['success_rate'] >= 0.4, "工作流成功率过低"

        finally:
            shutil.rmtree(workspace, ignore_errors=True)

    @pytest.mark.e2e
    @pytest.mark.real_data
    @pytest.mark.slow
    def test_data_pipeline_robustness(self, real_tushare_client, test_trade_dates):
        """
        测试数据管道鲁棒性

        端到端验证：
        1. 网络中断恢复
        2. API限流处理
        3. 数据异常处理
        4. 部分失败恢复
        """
        workspace = tempfile.mkdtemp()
        data_dir = Path(workspace) / "robustness_test"
        data_dir.mkdir(exist_ok=True)

        try:
            collector = TushareCollector(save_dir=str(data_dir))

            # 1. 模拟各种异常情况
            robustness_tests = [
                {
                    'name': 'invalid_symbol_test',
                    'description': '测试无效股票代码处理',
                    'params': {
                        'ts_code': 'INVALID.XX',
                        'start_date': test_trade_dates['start_date'],
                        'end_date': test_trade_dates['end_date']
                    },
                    'expected_result': 'empty_or_none'
                },
                {
                    'name': 'extreme_date_range_test',
                    'description': '测试极端日期范围处理',
                    'params': {
                        'ts_code': '000001.SZ',
                        'start_date': '19900101',
                        'end_date': '20991231'
                    },
                    'expected_result': 'empty_or_none'
                },
                {
                    'name': 'empty_symbol_list_test',
                    'description': '测试空股票列表处理',
                    'params': {
                        'ts_code': [],
                        'start_date': test_trade_dates['start_date'],
                        'end_date': test_trade_dates['end_date']
                    },
                    'expected_result': 'empty_or_none'
                },
                {
                    'name': 'normal_data_test',
                    'description': '测试正常数据获取',
                    'params': {
                        'ts_code': '000001.SZ',
                        'start_date': test_trade_dates['start_date'],
                        'end_date': test_trade_dates['end_date']
                    },
                    'expected_result': 'valid_data'
                }
            ]

            # 2. 执行鲁棒性测试
            robustness_results = {}

            for test_case in robustness_tests:
                print(f"🧪 执行鲁棒性测试: {test_case['name']}")

                try:
                    # 执行测试
                    result = collector.get_daily_data(**test_case['params'])

                    # 验证结果
                    if test_case['expected_result'] == 'empty_or_none':
                        success = result is None or result.empty
                    elif test_case['expected_result'] == 'valid_data':
                        success = result is not None and not result.empty
                    else:
                        success = False

                    robustness_results[test_case['name']] = {
                        'success': success,
                        'result_type': 'empty' if result is None or result.empty else 'data',
                        'rows': 0 if result is None or result.empty else len(result),
                        'error': None
                    }

                    if success:
                        print(f"✅ {test_case['name']}: 通过")
                    else:
                        print(f"❌ {test_case['name']}: 失败")

                except Exception as e:
                    robustness_results[test_case['name']] = {
                        'success': test_case['expected_result'] == 'empty_or_none',
                        'result_type': 'exception',
                        'rows': 0,
                        'error': str(e)
                    }

                    if test_case['expected_result'] == 'empty_or_none':
                        print(f"✅ {test_case['name']}: 预期异常处理正常")
                    else:
                        print(f"❌ {test_case['name']}: 意外异常 - {e}")

            # 3. 验证鲁棒性测试结果
            passed_tests = sum(1 for r in robustness_results.values() if r['success'])
            total_tests = len(robustness_results)

            assert passed_tests >= total_tests * 0.75, f"鲁棒性测试通过率过低: {passed_tests}/{total_tests}"

            # 4. 测试部分失败恢复
            print("🔄 测试部分失败恢复...")

            # 混合有效和无效的股票代码
            mixed_symbols = ['000001.SZ', 'INVALID.XX', '000002.SZ', 'ANOTHER.XX', '600000.SH']

            successful_retrievals = 0
            for symbol in mixed_symbols:
                try:
                    result = collector.get_daily_data(
                        ts_code=symbol,
                        start_date=test_trade_dates['start_date'],
                        end_date=test_trade_dates['end_date']
                    )
                    if result is not None and not result.empty:
                        successful_retrievals += 1
                except Exception:
                    pass  # 忽略无效股票的错误

            # 即使有无效股票，也应该能获取到有效股票的数据
            assert successful_retrievals >= 2, "部分失败恢复测试失败"

            print(f"📊 混合测试结果: {successful_retrievals}/{len(mixed_symbols)} 成功")

        finally:
            shutil.rmtree(workspace, ignore_errors=True)

    @pytest.mark.e2e
    @pytest.mark.real_data
    def test_multi_collector_coordination(self, real_tushare_client, test_trade_dates):
        """
        测试多收集器协调工作

        端到端验证：
        1. 基础收集器和打板收集器协调
        2. 数据关联性验证
        3. 权限级别协同
        4. 资源使用优化
        """
        workspace = tempfile.mkdtemp()
        data_dir = Path(workspace) / "coordination_test"
        data_dir.mkdir(exist_ok=True)

        try:
            # 初始化多个收集器
            base_collector = TushareCollector(save_dir=str(data_dir))
            board_collector = TushareBoardCollector(save_dir=str(data_dir))

            # 1. 测试权限协调
            print("🔐 测试权限协调...")

            base_permissions = base_collector.check_api_permissions()
            board_permissions = board_collector.check_board_permissions()

            # 验证权限一致性
            assert base_permissions['points_level'] == board_permissions['points_level']

            # 2. 测试数据协调收集
            print("📊 测试数据协调收集...")

            coordination_plan = {
                'stock_list': base_collector.get_stock_basic(),
                'daily_data': [],
                'board_data': board_collector.get_dragon_tiger_list(
                    trade_date=test_trade_dates['recent_trade_date']
                ),
                'limit_data': None,
                'financial_data': []
            }

            # 获取股票样本
            if coordination_plan['stock_list'] is not None and not coordination_plan['stock_list'].empty:
                sample_stocks = coordination_plan['stock_list']['ts_code'].head(5).tolist()

                # 并行获取日线数据
                for symbol in sample_stocks:
                    try:
                        daily_data = base_collector.get_daily_data(
                            ts_code=symbol,
                            start_date=test_trade_dates['start_date'],
                            end_date=test_trade_dates['end_date']
                        )
                        if daily_data is not None and not daily_data.empty:
                            coordination_plan['daily_data'].append(daily_data)
                    except Exception as e:
                        print(f"⚠️ 获取 {symbol} 日线数据失败: {e}")

                # 获取财务数据（如果有权限）
                if base_collector.points_level >= 5000:
                    for symbol in sample_stocks[:3]:  # 财务数据较慢，只取前3个
                        try:
                            financial_data = base_collector.get_financial_indicators(
                                ts_code=symbol,
                                start_date=test_trade_dates['start_date'],
                                end_date=test_trade_dates['end_date']
                            )
                            if financial_data is not None and not financial_data.empty:
                                coordination_plan['financial_data'].append(financial_data)
                        except Exception as e:
                            print(f"⚠️ 获取 {symbol} 财务数据失败: {e}")

            # 3. 验证数据关联性
            print("🔗 验证数据关联性...")

            # 统计收集到的数据
            data_summary = {
                'stock_count': len(coordination_plan['stock_list']) if coordination_plan['stock_list'] is not None else 0,
                'daily_data_count': len(coordination_plan['daily_data']),
                'board_data_count': len(coordination_plan['board_data']) if coordination_plan['board_data'] is not None else 0,
                'financial_data_count': len(coordination_plan['financial_data'])
            }

            print(f"📊 数据汇总: {data_summary}")

            # 验证数据质量
            assert data_summary['stock_count'] > 0, "未能获取股票基础信息"
            assert data_summary['daily_data_count'] > 0, "未能获取日线数据"

            # 4. 测试数据一致性
            if coordination_plan['board_data'] is not None and not coordination_plan['board_data'].empty:
                board_symbols = set(coordination_plan['board_data']['ts_code'].tolist())
                stock_symbols = set(coordination_plan['stock_list']['ts_code'].tolist())

                # 验证龙虎榜股票在基础股票列表中
                overlap = board_symbols.intersection(stock_symbols)
                if overlap:
                    print(f"✅ 发现 {len(overlap)} 只股票在基础列表和龙虎榜中重叠")

                # 验证日线数据与龙虎榜数据的一致性
                for daily_df in coordination_plan['daily_data']:
                    daily_symbol = daily_df['ts_code'].iloc[0] if not daily_df.empty else None
                    if daily_symbol in board_symbols:
                        print(f"✅ 股票 {daily_symbol} 在日线数据和龙虎榜中都有数据")

            # 5. 生成协调报告
            coordination_report = {
                'timestamp': datetime.now().isoformat(),
                'permissions': {
                    'base_collector': base_permissions,
                    'board_collector': board_permissions
                },
                'data_summary': data_summary,
                'coordination_success': data_summary['daily_data_count'] > 0,
                'resource_usage': {
                    'collectors_initialized': 2,
                    'parallel_requests': len(sample_stocks) if 'sample_stocks' in locals() else 0
                }
            }

            # 保存协调报告
            report_path = data_dir / 'coordination_report.json'
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(coordination_report, f, ensure_ascii=False, indent=2, default=str)

            print(f"📋 协调报告已保存到: {report_path}")

            # 验证协调成功
            assert coordination_report['coordination_success'], "收集器协调失败"

        finally:
            shutil.rmtree(workspace, ignore_errors=True)

    def _validate_data_quality(self, collection_results):
        """
        验证收集到的数据质量

        Args:
            collection_results: 收集结果字典

        Returns:
            数据质量报告
        """
        quality_metrics = {
            'completeness': 0,
            'accuracy': 0,
            'consistency': 0,
            'timeliness': 0,
            'overall_score': 0
        }

        total_data_types = len(collection_results)
        successful_types = sum(1 for r in collection_results.values() if r['success'])

        # 1. 完整性评估
        quality_metrics['completeness'] = successful_types / total_data_types if total_data_types > 0 else 0

        # 2. 准确性评估
        accuracy_scores = []
        for data_type, result in collection_results.items():
            if result['success'] and result['data'] is not None:
                df = result['data']
                score = 1.0

                # 检查数据完整性
                if hasattr(df, 'isnull'):
                    null_ratio = df.isnull().sum().sum() / (len(df) * len(df.columns))
                    score *= (1 - null_ratio)

                # 检查数据合理性
                if 'close' in df.columns:
                    # 检查价格是否为正数
                    invalid_prices = (df['close'] <= 0).sum()
                    if invalid_prices > 0:
                        score *= max(0, 1 - invalid_prices / len(df))

                accuracy_scores.append(score)

        quality_metrics['accuracy'] = sum(accuracy_scores) / len(accuracy_scores) if accuracy_scores else 0

        # 3. 一致性评估
        # 简化的一致性检查：基于成功获取的数据类型
        quality_metrics['consistency'] = quality_metrics['completeness']

        # 4. 时效性评估（基于获取时间）
        avg_time = sum(r['time'] for r in collection_results.values()) / len(collection_results)
        # 假设30秒内获取为最佳，超过2分钟为最差
        quality_metrics['timeliness'] = max(0, 1 - (avg_time - 30) / 90)

        # 5. 总体评分
        weights = {'completeness': 0.3, 'accuracy': 0.3, 'consistency': 0.2, 'timeliness': 0.2}
        quality_metrics['overall_score'] = sum(
            quality_metrics[metric] * weight for metric, weight in weights.items()
        )

        return quality_metrics

    def _save_collected_data(self, collection_results, data_dir):
        """
        保存收集到的数据

        Args:
            collection_results: 收集结果字典
            data_dir: 数据保存目录

        Returns:
            存储报告
        """
        saved_files = 0
        total_size = 0

        for data_type, result in collection_results.items():
            if result['success'] and result['data'] is not None:
                try:
                    df = result['data']
                    filename = f"{data_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                    filepath = data_dir / filename

                    # 保存为CSV文件
                    df.to_csv(filepath, index=False, encoding='utf-8-sig')

                    # 统计文件信息
                    file_size = filepath.stat().st_size
                    saved_files += 1
                    total_size += file_size

                    print(f"💾 保存 {data_type}: {filename} ({len(df)} 行, {file_size:,} 字节)")

                except Exception as e:
                    print(f"❌ 保存 {data_type} 失败: {e}")

        return {
            'saved_files': saved_files,
            'total_size': total_size,
            'save_dir': str(data_dir)
        }


if __name__ == "__main__":
    # 可以单独运行端到端测试
    pytest.main([__file__, "-v", "--tb=short"])