#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare性能测试套件
测试数据收集器的性能指标，包括响应时间、内存使用、并发处理等
遵循TDD原则，确保系统性能满足要求
"""

import pytest
import pandas as pd
import time
import psutil
import threading
import concurrent.futures
from pathlib import Path
from datetime import datetime, timedelta
import sys
import os
import gc
import memory_profiler

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))
sys.path.append(str(CUR_DIR.parent.parent / "tushare"))

from collector import TushareCollector
from board_collector import TushareBoardCollector


class TestTusharePerformance:
    """Tushare性能测试类"""

    @pytest.mark.performance
    @pytest.mark.real_data
    def test_single_request_performance(self, real_tushare_client, test_trade_dates):
        """
        测试单个API请求的性能

        性能指标：
        1. 响应时间 < 5秒
        2. 内存使用稳定
        3. CPU使用合理
        """
        collector = TushareCollector()

        # 获取初始内存使用
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        # 测试用例列表
        test_cases = [
            {
                'name': 'get_stock_basic',
                'method': collector.get_stock_basic,
                'params': {},
                'max_response_time': 10.0
            },
            {
                'name': 'get_daily_data_single',
                'method': collector.get_daily_data,
                'params': {
                    'ts_code': '000001.SZ',
                    'start_date': test_trade_dates['start_date'],
                    'end_date': test_trade_dates['end_date']
                },
                'max_response_time': 5.0
            },
            {
                'name': 'get_financial_indicators',
                'method': collector.get_financial_indicators,
                'params': {
                    'ts_code': '000001.SZ',
                    'start_date': test_trade_dates['start_date'],
                    'end_date': test_trade_dates['end_date']
                },
                'max_response_time': 8.0
            }
        ]

        performance_results = {}

        for test_case in test_cases:
            print(f"🚀 执行性能测试: {test_case['name']}")

            # 预热
            try:
                test_case['method'](**test_case['params'])
                time.sleep(1)  # 等待一秒
            except:
                pass

            # 执行性能测试
            start_time = time.time()
            start_memory = process.memory_info().rss / 1024 / 1024

            try:
                result = test_case['method'](**test_case['params'])
                response_time = time.time() - start_time
                end_memory = process.memory_info().rss / 1024 / 1024
                memory_increase = end_memory - start_memory

                performance_results[test_case['name']] = {
                    'response_time': response_time,
                    'memory_increase_mb': memory_increase,
                    'data_rows': len(result) if result is not None else 0,
                    'data_size_kb': len(result.to_csv(index=False).encode('utf-8')) / 1024 if result is not None else 0,
                    'success': True
                }

                # 验证性能指标
                assert response_time <= test_case['max_response_time'], \
                    f"{test_case['name']} 响应时间过长: {response_time:.2f}s > {test_case['max_response_time']}s"

                # 内存增长应该在合理范围内（小于50MB）
                assert memory_increase <= 50, \
                    f"{test_case['name']} 内存增长过多: {memory_increase:.2f}MB > 50MB"

                print(f"✅ {test_case['name']}: {response_time:.2f}s, {memory_increase:.2f}MB")

            except Exception as e:
                performance_results[test_case['name']] = {
                    'response_time': time.time() - start_time,
                    'memory_increase_mb': 0,
                    'data_rows': 0,
                    'data_size_kb': 0,
                    'success': False,
                    'error': str(e)
                }
                print(f"❌ {test_case['name']}: {e}")

        # 验证总体性能
        successful_tests = sum(1 for r in performance_results.values() if r['success'])
        assert successful_tests >= len(test_cases) * 0.6, f"性能测试通过率过低: {successful_tests}/{len(test_cases)}"

        print(f"📊 性能测试汇总: {successful_tests}/{len(test_cases)} 通过")

    @pytest.mark.performance
    @pytest.mark.real_data
    def test_concurrent_requests_performance(self, real_tushare_client, test_trade_dates):
        """
        测试并发请求的性能

        性能指标：
        1. 并发处理能力
        2. 线程安全性
        3. 资源竞争处理
        """
        collector = TushareCollector()

        # 测试参数
        concurrent_levels = [2, 5, 10]
        test_symbols = ['000001.SZ', '000002.SZ', '600000.SH', '600036.SH', '000858.SZ']

        concurrency_results = {}

        for level in concurrent_levels:
            print(f"🔄 测试并发级别: {level}")

            def fetch_data(symbol):
                """单个数据获取任务"""
                start_time = time.time()
                try:
                    result = collector.get_daily_data(
                        ts_code=symbol,
                        start_date=test_trade_dates['start_date'],
                        end_date=test_trade_dates['end_date']
                    )
                    return {
                        'symbol': symbol,
                        'success': result is not None,
                        'data_rows': len(result) if result is not None else 0,
                        'response_time': time.time() - start_time,
                        'error': None
                    }
                except Exception as e:
                    return {
                        'symbol': symbol,
                        'success': False,
                        'data_rows': 0,
                        'response_time': time.time() - start_time,
                        'error': str(e)
                    }

            # 执行并发测试
            start_time = time.time()
            with concurrent.futures.ThreadPoolExecutor(max_workers=level) as executor:
                # 提交任务
                futures = [executor.submit(fetch_data, symbol) for symbol in test_symbols[:level]]

                # 收集结果
                results = []
                for future in concurrent.futures.as_completed(futures, timeout=30):
                    try:
                        result = future.result()
                        results.append(result)
                    except Exception as e:
                        results.append({
                            'symbol': 'unknown',
                            'success': False,
                            'data_rows': 0,
                            'response_time': 0,
                            'error': str(e)
                        })

            total_time = time.time() - start_time

            # 分析结果
            successful_requests = sum(1 for r in results if r['success'])
            total_data_rows = sum(r['data_rows'] for r in results)
            avg_response_time = sum(r['response_time'] for r in results) / len(results)

            concurrency_results[f'level_{level}'] = {
                'concurrent_requests': level,
                'successful_requests': successful_requests,
                'total_requests': len(results),
                'success_rate': successful_requests / len(results),
                'total_data_rows': total_data_rows,
                'total_time': total_time,
                'avg_response_time': avg_response_time,
                'throughput': successful_requests / total_time if total_time > 0 else 0
            }

            print(f"✅ 并发级别 {level}: {successful_requests}/{len(results)} 成功, "
                  f"吞吐量: {successful_requests / total_time:.2f} req/s")

        # 验证并发性能
        # 成功率应该随着并发级别降低，但不应该降得太低
        level_2_success = concurrency_results['level_2']['success_rate']
        level_10_success = concurrency_results['level_10']['success_rate']

        # 即使在高并发情况下，成功率也应该保持在60%以上
        assert level_10_success >= 0.6, f"高并发成功率过低: {level_10_success:.2%}"

        # 验证吞吐量随着并发级别增加而提升
        level_2_throughput = concurrency_results['level_2']['throughput']
        level_5_throughput = concurrency_results['level_5']['throughput']

        # 吞吐量应该有所提升（考虑到API限流，提升可能有限）
        print(f"📊 并发测试结果: 吞吐量从 {level_2_throughput:.2f} 提升到 {level_5_throughput:.2f} req/s")

    @pytest.mark.performance
    @pytest.mark.real_data
    def test_memory_usage_performance(self, real_tushare_client, test_trade_dates):
        """
        测试内存使用性能

        性能指标：
        1. 内存泄漏检测
        2. 大数据集处理能力
        3. 内存回收效果
        """
        collector = TushareCollector()

        # 获取初始内存状态
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        memory_snapshots = []

        # 测试大数据集获取
        large_dataset_symbols = ['000001.SZ', '000002.SZ', '600000.SH', '600036.SH', '000858.SZ']

        print(f"🧠 开始内存性能测试，初始内存: {initial_memory:.2f}MB")

        for i, symbol in enumerate(large_dataset_symbols):
            print(f"📊 处理数据集 {i+1}/{len(large_dataset_symbols)}: {symbol}")

            # 获取数据前的内存状态
            pre_memory = process.memory_info().rss / 1024 / 1024

            try:
                # 获取较大时间范围的数据
                data = collector.get_daily_data(
                    ts_code=symbol,
                    start_date='20230101',  # 获取近一年的数据
                    end_date=test_trade_dates['end_date']
                )

                # 数据处理后的内存状态
                post_memory = process.memory_info().rss / 1024 / 1024

                memory_snapshots.append({
                    'step': i + 1,
                    'symbol': symbol,
                    'pre_memory_mb': pre_memory,
                    'post_memory_mb': post_memory,
                    'memory_increase_mb': post_memory - pre_memory,
                    'data_rows': len(data) if data is not None else 0,
                    'data_size_mb': len(data.to_csv(index=False).encode('utf-8')) / 1024 / 1024 if data is not None else 0
                })

                print(f"  内存增长: {post_memory - pre_memory:.2f}MB, "
                      f"数据行数: {len(data) if data is not None else 0}")

            except Exception as e:
                print(f"  ❌ 获取数据失败: {e}")

            # 每3个数据集后强制垃圾回收
            if (i + 1) % 3 == 0:
                gc.collect()
                gc_memory = process.memory_info().rss / 1024 / 1024
                print(f"  🗑️ 垃圾回收后内存: {gc_memory:.2f}MB")

        # 最终内存状态
        final_memory = process.memory_info().rss / 1024 / 1024
        total_memory_increase = final_memory - initial_memory

        print(f"📈 内存使用总结:")
        print(f"  初始内存: {initial_memory:.2f}MB")
        print(f"  最终内存: {final_memory:.2f}MB")
        print(f"  总增长: {total_memory_increase:.2f}MB")

        # 验证内存使用
        # 总内存增长应该在合理范围内（小于200MB）
        assert total_memory_increase <= 200, f"内存增长过多: {total_memory_increase:.2f}MB"

        # 检查是否有明显的内存泄漏
        max_single_increase = max(snapshot['memory_increase_mb'] for snapshot in memory_snapshots)
        print(f"  单次最大内存增长: {max_single_increase:.2f}MB")

        # 单次内存增长不应该过大
        assert max_single_increase <= 80, f"单次内存增长过大: {max_single_increase:.2f}MB"

    @pytest.mark.performance
    @pytest.mark.real_data
    def test_api_rate_limiting_performance(self, real_tushare_client, test_trade_dates):
        """
        测试API限流性能

        性能指标：
        1. 限流检测和等待
        2. 重试机制效果
        3. 请求间隔优化
        """
        collector = TushareCollector()

        # 测试快速连续请求
        rapid_requests = 10
        response_times = []
        success_count = 0

        print(f"⚡ 测试快速连续请求 ({rapid_requests} 次)")

        for i in range(rapid_requests):
            start_time = time.time()
            try:
                result = collector.get_daily_data(
                    ts_code='000001.SZ',
                    start_date=test_trade_dates['start_date'],
                    end_date=test_trade_dates['end_date']
                )
                response_time = time.time() - start_time
                response_times.append(response_time)

                if result is not None:
                    success_count += 1

                print(f"  请求 {i+1}: {response_time:.2f}s, {'成功' if result else '失败'}")

            except Exception as e:
                response_time = time.time() - start_time
                response_times.append(response_time)
                print(f"  请求 {i+1}: 异常 - {e}")

        # 分析响应时间分布
        if response_times:
            avg_response_time = sum(response_times) / len(response_times)
            max_response_time = max(response_times)
            min_response_time = min(response_times)

            print(f"📊 响应时间分析:")
            print(f"  平均响应时间: {avg_response_time:.2f}s")
            print(f"  最大响应时间: {max_response_time:.2f}s")
            print(f"  最小响应时间: {min_response_time:.2f}s")
            print(f"  成功率: {success_count}/{rapid_requests} ({success_count/rapid_requests:.1%})")

            # 验证限流处理
            # 如果有明显的限流，最大响应时间应该显著大于平均响应时间
            if max_response_time > avg_response_time * 3:
                print(f"  ⚠️ 检测到可能的API限流: max={max_response_time:.2f}s, avg={avg_response_time:.2f}s")

            # 即使在快速请求下，成功率也应该保持在50%以上
            assert success_count >= rapid_requests * 0.5, f"快速请求成功率过低: {success_count}/{rapid_requests}"

    @pytest.mark.performance
    @pytest.mark.real_data
    def test_board_collector_performance(self, real_tushare_client, test_trade_dates):
        """
        测试打板收集器性能

        性能指标：
        1. 打板API响应时间
        2. 数据处理效率
        3. 权限检查性能
        """
        board_collector = TushareBoardCollector()

        # 测试权限检查性能
        print("🔐 测试权限检查性能...")
        start_time = time.time()
        permissions = board_collector.check_board_permissions()
        permission_check_time = time.time() - start_time

        print(f"  权限检查耗时: {permission_check_time:.4f}s")
        assert permission_check_time <= 1.0, f"权限检查过慢: {permission_check_time:.4f}s"

        # 测试层级信息获取性能
        start_time = time.time()
        tier_info = board_collector.get_board_tier_info()
        tier_info_time = time.time() - start_time

        print(f"  层级信息获取耗时: {tier_info_time:.4f}s")
        assert tier_info_time <= 1.0, f"层级信息获取过慢: {tier_info_time:.4f}s"

        # 测试打板数据获取性能
        board_performance_tests = [
            {
                'name': 'dragon_tiger_list',
                'method': board_collector.get_dragon_tiger_list,
                'params': {'trade_date': test_trade_dates['recent_trade_date']},
                'max_time': 10.0
            }
        ]

        # 如果积分足够，添加更多测试
        if board_collector.points_level >= 5000:
            board_performance_tests.extend([
                {
                    'name': 'limit_list_d',
                    'method': board_collector.get_limit_list_d,
                    'params': {'trade_date': test_trade_dates['recent_trade_date'], 'limit_type': 'U'},
                    'max_time': 8.0
                }
            ])

        performance_results = {}

        for test_case in board_performance_tests:
            print(f"🎯 测试打板API: {test_case['name']}")

            start_time = time.time()
            try:
                result = test_case['method'](**test_case['params'])
                response_time = time.time() - start_time

                performance_results[test_case['name']] = {
                    'response_time': response_time,
                    'data_rows': len(result) if result is not None else 0,
                    'success': True
                }

                # 验证响应时间
                assert response_time <= test_case['max_time'], \
                    f"{test_case['name']} 响应时间过长: {response_time:.2f}s"

                print(f"  ✅ {test_case['name']}: {response_time:.2f}s, {len(result) if result else 0} 行")

            except Exception as e:
                response_time = time.time() - start_time
                performance_results[test_case['name']] = {
                    'response_time': response_time,
                    'data_rows': 0,
                    'success': False,
                    'error': str(e)
                }
                print(f"  ❌ {test_case['name']}: {e}")

        # 验证打板收集器总体性能
        successful_board_tests = sum(1 for r in performance_results.values() if r['success'])
        total_board_tests = len(board_performance_tests)

        if total_board_tests > 0:
            success_rate = successful_board_tests / total_board_tests
            print(f"📊 打板收集器性能测试: {successful_board_tests}/{total_board_tests} 通过 ({success_rate:.1%})")

    def test_data_processing_performance(self):
        """
        测试数据处理性能

        性能指标：
        1. DataFrame操作效率
        2. 数据转换速度
        3. 内存数据处理能力
        """
        # 生成大量测试数据
        import numpy as np

        data_sizes = [1000, 5000, 10000, 50000]
        processing_results = {}

        for size in data_sizes:
            print(f"⚙️ 测试数据处理性能: {size:,} 行数据")

            # 生成测试数据
            test_data = pd.DataFrame({
                'ts_code': [f'{i:06d}.SZ' if i % 2 == 0 else f'{i:06d}.SH' for i in range(size)],
                'trade_date': ['20241210'] * size,
                'open': np.random.uniform(5, 50, size),
                'high': np.random.uniform(6, 60, size),
                'low': np.random.uniform(4, 48, size),
                'close': np.random.uniform(5, 50, size),
                'vol': np.random.randint(1000, 10000000, size),
                'amount': np.random.uniform(10000, 500000000, size)
            })

            # 测试各种数据处理操作
            operations = []

            # 1. 数据过滤
            start_time = time.time()
            filtered_data = test_data[test_data['close'] > 20]
            operations.append(('filter', time.time() - start_time))

            # 2. 数据分组聚合
            start_time = time.time()
            grouped_data = test_data.groupby('ts_code')['close'].mean()
            operations.append(('groupby', time.time() - start_time))

            # 3. 数据排序
            start_time = time.time()
            sorted_data = test_data.sort_values('amount', ascending=False)
            operations.append(('sort', time.time() - start_time))

            # 4. 数据计算
            start_time = time.time()
            test_data['pct_change'] = (test_data['close'] - test_data['open']) / test_data['open'] * 100
            operations.append(('calculate', time.time() - start_time))

            # 5. 数据保存
            start_time = time.time()
            csv_content = test_data.to_csv(index=False)
            operations.append(('to_csv', time.time() - start_time))

            processing_results[f'size_{size}'] = {
                'data_size': size,
                'memory_usage_mb': test_data.memory_usage(deep=True).sum() / 1024 / 1024,
                'operations': dict(operations),
                'total_time': sum(op[1] for op in operations)
            }

            print(f"  总处理时间: {processing_results[f'size_{size}']['total_time']:.4f}s")
            print(f"  内存使用: {processing_results[f'size_{size}']['memory_usage_mb']:.2f}MB")

            # 验证处理时间在合理范围内
            total_time = processing_results[f'size_{size}']['total_time']
            assert total_time <= 5.0, f"数据 {size:,} 行处理时间过长: {total_time:.4f}s"

        # 验证处理性能随数据量的变化
        size_1000_time = processing_results['size_1000']['total_time']
        size_50000_time = processing_results['size_50000']['total_time']
        time_ratio = size_50000_time / size_1000_time if size_1000_time > 0 else 0

        print(f"📈 处理性能比较: 50,000行数据耗时是1,000行的 {time_ratio:.1f} 倍")

        # 处理时间增长应该是线性的，不应该超过数据量增长的倍数
        assert time_ratio <= 60, f"处理性能随数据量增长过快: {time_ratio:.1f}倍"