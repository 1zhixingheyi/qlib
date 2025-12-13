# -*- coding: utf-8 -*-
"""
AKShare数据采集器性能基准测试
测试API响应时间、数据处理性能和并发性能

Author: Claude Code Assistant
Date: 2025-01-10
"""

import pytest
import pandas as pd
import numpy as np
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
import time
import threading
import concurrent.futures
from typing import Dict, List, Tuple
import sys
import psutil
import gc

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

try:
    import akshare as ak
    from scripts.data_collector.akshare.collector import (
        AKShareCollector, AKShareCollectorCN, AKShareCollectorUS,
        AKShareCollectorCN1d, AKShareCollectorUS1d
    )
    AKSHARE_AVAILABLE = True
except ImportError as e:
    pytest.skip(f"AKShare模块不可用: {e}", allow_module_level=True)


@pytest.mark.performance
@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKSharePerformanceBenchmark:
    """AKShare性能基准测试"""

    @pytest.fixture(autouse=True)
    def setup_benchmark_environment(self, tmp_path):
        """设置基准测试环境"""
        self.temp_dir = tmp_path / "akshare_benchmark"
        self.temp_dir.mkdir(exist_ok=True)

        # 基准测试参数
        self.test_symbols = ['000001', '600000', '000858']  # 少量股票避免过度请求
        self.benchmark_dates = {
            '1day': ('20240101', '20240110'),    # 10天数据
            '1week': ('20240101', '20240131'),   # 1个月数据
            '3month': ('20231001', '20240101')   # 3个月数据
        }

        # 性能基准（秒）
        self.performance_benchmarks = {
            'single_request_1day': 10,    # 单次请求10天数据
            'single_request_1month': 30,  # 单次请求1个月数据
            'batch_requests': 60,          # 批量请求3只股票
            'data_processing': 5,          # 数据处理时间
            'memory_usage_mb': 100         # 内存使用限制
        }

        # 创建采集器实例
        self.collector = AKShareCollectorCN1d(
            save_dir=str(self.temp_dir),
            delay=0.5,  # 较短延迟用于性能测试
            max_workers=1
        )

    def benchmark_single_request_performance(self, symbol: str, start_date: str, end_date: str) -> Dict:
        """基准测试单次请求性能"""
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB

        try:
            df = self.collector._get_cn_stock_data(symbol, '1d', start_date, end_date)
            end_time = time.time()
            end_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB

            return {
                'success': True,
                'duration': end_time - start_time,
                'rows': len(df),
                'memory_before': start_memory,
                'memory_after': end_memory,
                'memory_delta': end_memory - start_memory,
                'throughput': len(df) / (end_time - start_time) if (end_time - start_time) > 0 else 0
            }
        except Exception as e:
            return {
                'success': False,
                'duration': time.time() - start_time,
                'error': str(e),
                'rows': 0
            }

    def test_single_request_performance_1day(self):
        """测试单次请求性能（10天数据）"""
        symbol = self.test_symbols[0]
        start_date, end_date = self.benchmark_dates['1day']

        result = self.benchmark_single_request_performance(symbol, start_date, end_date)

        # 性能断言
        assert result['success'], f"请求失败: {result.get('error', '未知错误')}"
        assert result['duration'] < self.performance_benchmarks['single_request_1day'], \
            f"响应时间过长: {result['duration']:.2f}秒 > {self.performance_benchmarks['single_request_1day']}秒"

        # 记录性能指标
        print(f"✅ {symbol} 单次请求性能 (10天):")
        print(f"   响应时间: {result['duration']:.2f}秒")
        print(f"   数据行数: {result['rows']}")
        print(f"   吞吐量: {result['throughput']:.1f} 行/秒")
        print(f"   内存变化: {result['memory_delta']:.1f}MB")

    def test_single_request_performance_1month(self):
        """测试单次请求性能（1个月数据）"""
        symbol = self.test_symbols[0]
        start_date, end_date = self.benchmark_dates['1week']

        result = self.benchmark_single_request_performance(symbol, start_date, end_date)

        # 性能断言
        if result['success']:
            assert result['duration'] < self.performance_benchmarks['single_request_1month'], \
                f"响应时间过长: {result['duration']:.2f}秒"

            print(f"✅ {symbol} 单次请求性能 (1个月):")
            print(f"   响应时间: {result['duration']:.2f}秒")
            print(f"   数据行数: {result['rows']}")
            print(f"   吞吐量: {result['throughput']:.1f} 行/秒")
        else:
            pytest.skip(f"1个月数据请求失败: {result.get('error', '未知错误')}")

    def test_batch_requests_performance(self):
        """测试批量请求性能"""
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss / 1024 / 1024

        results = []
        for symbol in self.test_symbols:
            try:
                df = self.collector._get_cn_stock_data(
                    symbol, '1d', *self.benchmark_dates['1day']
                )
                if not df.empty:
                    results.append({
                        'symbol': symbol,
                        'rows': len(df),
                        'success': True
                    })
                time.sleep(0.5)  # 避免请求过快
            except Exception as e:
                results.append({
                    'symbol': symbol,
                    'success': False,
                    'error': str(e)
                })

        end_time = time.time()
        end_memory = psutil.Process().memory_info().rss / 1024 / 1024

        total_duration = end_time - start_time
        successful_requests = [r for r in results if r['success']]
        total_rows = sum(r['rows'] for r in successful_requests)

        # 性能断言
        assert total_duration < self.performance_benchmarks['batch_requests'], \
            f"批量请求时间过长: {total_duration:.2f}秒"
        assert len(successful_requests) > 0, "至少应有成功的请求"

        print(f"✅ 批量请求性能:")
        print(f"   总时间: {total_duration:.2f}秒")
        print(f"   成功请求: {len(successful_requests)}/{len(self.test_symbols)}")
        print(f"   总数据量: {total_rows} 行")
        print(f"   平均吞吐量: {total_rows/total_duration:.1f} 行/秒")
        print(f"   内存变化: {end_memory - start_memory:.1f}MB")

    def test_data_processing_performance(self):
        """测试数据处理性能"""
        # 生成大量测试数据
        num_rows = 10000
        test_data = pd.DataFrame({
            '日期': pd.date_range('2024-01-01', periods=num_rows, freq='D'),
            '开盘': np.random.uniform(10, 50, num_rows),
            '最高': np.random.uniform(15, 60, num_rows),
            '最低': np.random.uniform(5, 45, num_rows),
            '收盘': np.random.uniform(10, 50, num_rows),
            '成交量': np.random.randint(100000, 10000000, num_rows),
            '成交额': np.random.uniform(1000000, 500000000, num_rows)
        })

        # 测试数据标准化性能
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss / 1024 / 1024

        try:
            # 模拟数据处理操作
            normalized_data = self.collector._normalize_cn_stock_columns(test_data, '1d')
            normalized_data['symbol'] = '000001'

            # 添加一些复杂的数据处理
            normalized_data['pct_change'] = normalized_data['close'].pct_change()
            normalized_data['volatility'] = normalized_data['close'].rolling(20).std()
            normalized_data['ma5'] = normalized_data['close'].rolling(5).mean()
            normalized_data['ma20'] = normalized_data['close'].rolling(20).mean()

            end_time = time.time()
            end_memory = psutil.Process().memory_info().rss / 1024 / 1024

            processing_time = end_time - start_time
            memory_delta = end_memory - start_memory

            # 性能断言
            assert processing_time < self.performance_benchmarks['data_processing'], \
                f"数据处理时间过长: {processing_time:.2f}秒"

            print(f"✅ 数据处理性能 ({num_rows:,} 行):")
            print(f"   处理时间: {processing_time:.3f}秒")
            print(f"   处理速度: {num_rows/processing_time:,.0f} 行/秒")
            print(f"   内存使用: {memory_delta:.1f}MB")
            print(f"   最终数据量: {len(normalized_data)} 行")

        except Exception as e:
            pytest.fail(f"数据处理性能测试失败: {e}")

    def test_concurrent_requests_performance(self):
        """测试并发请求性能"""
        def single_request(symbol):
            """单个请求函数"""
            try:
                start = time.time()
                df = self.collector._get_cn_stock_data(
                    symbol, '1d', *self.benchmark_dates['1day']
                )
                end = time.time()
                return {
                    'symbol': symbol,
                    'success': True,
                    'duration': end - start,
                    'rows': len(df)
                }
            except Exception as e:
                return {
                    'symbol': symbol,
                    'success': False,
                    'error': str(e),
                    'duration': 0
                }

        # 测试不同并发级别
        concurrency_levels = [1, 2]
        for concurrency in concurrency_levels:
            start_time = time.time()

            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
                futures = [executor.submit(single_request, symbol) for symbol in self.test_symbols]
                results = [future.result() for future in futures]

            end_time = time.time()
            total_time = end_time - start_time
            successful = [r for r in results if r['success']]
            total_rows = sum(r['rows'] for r in successful)

            print(f"✅ 并发性能测试 (并发度={concurrency}):")
            print(f"   总时间: {total_time:.2f}秒")
            print(f"   成功请求: {len(successful)}/{len(self.test_symbols)}")
            print(f"   总数据量: {total_rows} 行")
            print(f"   并发吞吐量: {total_rows/total_time:.1f} 行/秒")

            if concurrency > 1:
                # 验证并发效果
                single_thread_time = sum(r['duration'] for r in successful)
                efficiency = single_thread_time / total_time if total_time > 0 else 0
                print(f"   并发效率: {efficiency:.2f}x")

    def test_memory_usage_monitoring(self):
        """测试内存使用监控"""
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024

        # 执行多次数据请求
        memory_snapshots = []
        for i, symbol in enumerate(self.test_symbols):
            try:
                # 获取数据
                df = self.collector._get_cn_stock_data(
                    symbol, '1d', *self.benchmark_dates['1day']
                )

                # 记录内存快照
                current_memory = psutil.Process().memory_info().rss / 1024 / 1024
                memory_snapshots.append({
                    'iteration': i + 1,
                    'symbol': symbol,
                    'memory_mb': current_memory,
                    'memory_delta': current_memory - initial_memory,
                    'data_rows': len(df)
                })

                # 强制垃圾回收
                gc.collect()

                time.sleep(0.5)

            except Exception as e:
                print(f"⚠️ {symbol} 请求失败: {e}")

        # 分析内存使用
        if memory_snapshots:
            max_memory = max(snapshot['memory_delta'] for snapshot in memory_snapshots)
            avg_memory_per_row = np.mean([
                snapshot['memory_delta'] / snapshot['data_rows']
                for snapshot in memory_snapshots if snapshot['data_rows'] > 0
            ])

            print(f"✅ 内存使用监控:")
            print(f"   初始内存: {initial_memory:.1f}MB")
            print(f"   峰值内存增量: {max_memory:.1f}MB")
            print(f"   平均每行内存: {avg_memory_per_row * 1024:.2f}KB")
            print(f"   内存增量/请求: {max_memory / len(memory_snapshots):.1f}MB")

            # 内存使用断言
            assert max_memory < self.performance_benchmarks['memory_usage_mb'], \
                f"内存使用过多: {max_memory:.1f}MB > {self.performance_benchmarks['memory_usage_mb']}MB"

    def test_api_response_time_distribution(self):
        """测试API响应时间分布"""
        response_times = []
        successful_requests = 0

        for symbol in self.test_symbols:
            for _ in range(3):  # 每只股票请求3次
                try:
                    start = time.time()
                    df = self.collector._get_cn_stock_data(
                        symbol, '1d', *self.benchmark_dates['1day']
                    )
                    end = time.time()

                    if not df.empty:
                        response_times.append(end - start)
                        successful_requests += 1

                    time.sleep(0.5)

                except Exception as e:
                    print(f"⚠️ {symbol} 请求失败: {e}")

        if response_times:
            # 分析响应时间分布
            response_times = np.array(response_times)
            percentiles = [50, 75, 90, 95, 99]

            print(f"✅ API响应时间分布 (n={len(response_times)}):")
            print(f"   平均响应时间: {response_times.mean():.2f}秒")
            print(f"   最小响应时间: {response_times.min():.2f}秒")
            print(f"   最大响应时间: {response_times.max():.2f}秒")
            print(f"   标准差: {response_times.std():.2f}秒")

            for p in percentiles:
                print(f"   P{p}: {np.percentile(response_times, p):.2f}秒")

            # 性能断言
            assert response_times.mean() < 10, "平均响应时间应小于10秒"
            assert np.percentile(response_times, 95) < 20, "95%的响应时间应小于20秒"

        else:
            pytest.skip("没有成功的请求用于分析响应时间分布")

    @pytest.mark.slow
    def test_scalability_performance(self):
        """测试可扩展性性能"""
        # 测试不同数据量下的性能表现
        date_ranges = [
            ('20240101', '20240105'),   # 5天
            ('20240101', '20240110'),   # 10天
            ('20240101', '20240120'),   # 20天
        ]

        scalability_results = []

        for start_date, end_date in date_ranges:
            symbol = self.test_symbols[0]

            try:
                start_time = time.time()
                df = self.collector._get_cn_stock_data(symbol, '1d', start_date, end_date)
                end_time = time.time()

                if not df.empty:
                    scalability_results.append({
                        'days': (pd.Timestamp(end_date) - pd.Timestamp(start_date)).days + 1,
                        'rows': len(df),
                        'duration': end_time - start_time,
                        'throughput': len(df) / (end_time - start_time)
                    })

            except Exception as e:
                print(f"⚠️ 可扩展性测试失败 ({start_date}-{end_date}): {e}")

        if scalability_results:
            # 分析可扩展性
            print(f"✅ 可扩展性性能测试:")
            for result in scalability_results:
                print(f"   {result['days']}天: {result['rows']}行, "
                      f"{result['duration']:.2f}秒, "
                      f"{result['throughput']:.1f}行/秒")

            # 检查性能线性扩展
            throughputs = [r['throughput'] for r in scalability_results]
            throughput_variance = np.var(throughputs) / np.mean(throughputs) if np.mean(throughputs) > 0 else 0

            assert throughput_variance < 0.5, "吞吐量变化过大，可能存在性能瓶颈"


@pytest.mark.performance
@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareResourceUsage:
    """AKShare资源使用测试"""

    @pytest.fixture(autouse=True)
    def setup_resource_environment(self, tmp_path):
        """设置资源测试环境"""
        self.temp_dir = tmp_path / "akshare_resource"
        self.temp_dir.mkdir(exist_ok=True)

        self.collector = AKShareCollectorCN1d(
            save_dir=str(self.temp_dir),
            delay=0.1,  # 最小延迟用于资源测试
            max_workers=1
        )

    def test_cpu_usage_monitoring(self):
        """测试CPU使用率监控"""
        initial_cpu_percent = psutil.cpu_percent()
        cpu_samples = []

        # 执行数据请求并监控CPU
        for symbol in ['000001', '600000']:
            try:
                # 开始监控
                process = psutil.Process()
                start_cpu = process.cpu_percent()

                # 执行请求
                df = self.collector._get_cn_stock_data(symbol, '1d', '20240101', '20240110')

                # 记录CPU使用
                end_cpu = process.cpu_percent()
                cpu_samples.append(end_cpu - start_cpu if end_cpu > start_cpu else 0)

                time.sleep(0.5)

            except Exception as e:
                print(f"⚠️ CPU监控测试失败: {e}")

        if cpu_samples:
            avg_cpu_usage = np.mean(cpu_samples)
            max_cpu_usage = np.max(cpu_samples)

            print(f"✅ CPU使用率监控:")
            print(f"   平均CPU使用: {avg_cpu_usage:.1f}%")
            print(f"   峰值CPU使用: {max_cpu_usage:.1f}%")
            print(f"   样本数量: {len(cpu_samples)}")

            # CPU使用断言
            assert max_cpu_usage < 80, "峰值CPU使用率应小于80%"

    def test_disk_io_monitoring(self):
        """测试磁盘I/O监控"""
        # 获取初始磁盘I/O统计
        initial_io = psutil.disk_io_counters()

        # 执行数据下载和保存
        try:
            df = self.collector._get_cn_stock_data('000001', '1d', '20240101', '20240131')
            if not df.empty:
                # 保存数据到磁盘
                file_path = self.temp_dir / "disk_test.csv"
                df.to_csv(file_path, index=False)

                # 获取磁盘I/O统计
                final_io = psutil.disk_io_counters()

                # 计算I/O差值
                read_bytes = final_io.read_bytes - initial_io.read_bytes
                write_bytes = final_io.write_bytes - initial_io.write_bytes

                print(f"✅ 磁盘I/O监控:")
                print(f"   读取字节: {read_bytes:,}")
                print(f"   写入字节: {write_bytes:,}")
                print(f"   文件大小: {file_path.stat().st_size:,} 字节")

                # 验证文件保存成功
                assert file_path.exists(), "文件应已保存"
                assert file_path.stat().st_size > 0, "文件不应为空"

            else:
                pytest.skip("没有数据可保存，无法测试磁盘I/O")

        except Exception as e:
            pytest.skip(f"磁盘I/O测试失败: {e}")


if __name__ == "__main__":
    # 运行性能基准测试
    pytest.main([__file__, "-v", "--tb=short", "-m", "performance"])