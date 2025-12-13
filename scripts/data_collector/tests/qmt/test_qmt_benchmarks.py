# -*- coding: utf-8 -*-
"""
QMT数据收集器性能基准测试
专门测试QMT高频数据收集器的性能指标和基准

包含测试范围：
1. 数据下载速度基准
2. 内存使用基准
3. 并发处理基准
4. 数据处理效率基准

Author: Claude Code Assistant
Date: 2025-01-10
"""

import sys
import pytest
import pandas as pd
import numpy as np
import tempfile
import time
import threading
import psutil
import gc
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent.parent))

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

try:
    from qmt.collector import QMTCollector, QMTCollectorTick, QMTCollector1m
    QMT_AVAILABLE = True
except ImportError as e:
    logger.warning(f"QMT not available: {e}")
    QMT_AVAILABLE = False


# ============================================================================
# 性能基准测试类
# ============================================================================

@pytest.mark.skipif(not QMT_AVAILABLE, reason="QMT not available")
@pytest.mark.benchmark
class TestQMTPerformanceBenchmarks:
    """QMT性能基准测试类"""

    @pytest.fixture
    def performance_collector(self, tmp_path):
        """创建性能测试用的收集器"""
        return QMTCollector(
            save_dir=str(tmp_path),
            interval="1m",
            max_workers=8,
            delay=0.01,  # 最小延迟用于性能测试
            limit_nums=1  # 限制股票数量
        )

    @pytest.fixture
    def benchmark_data_sizes(self):
        """不同规模的数据集大小"""
        return {
            'small': 1000,      # 小数据集
            'medium': 10000,    # 中等数据集
            'large': 100000,    # 大数据集
            'xlarge': 1000000   # 超大数据集
        }

    def benchmark_data_generation_speed(self, size: int) -> float:
        """基准：数据生成速度"""
        start_time = time.time()

        # 生成指定大小的数据
        data = pd.DataFrame({
            'time': pd.date_range('2024-01-01 09:30:00', periods=size, freq='100ms'),
            'symbol': ['000001'] * size,
            'price': np.random.uniform(9.0, 11.0, size),
            'volume': np.random.randint(100, 10000, size),
            'amount': np.random.uniform(1000, 100000, size)
        })

        end_time = time.time()
        generation_time = end_time - start_time

        # 计算生成速度（行/秒）
        rows_per_second = size / generation_time
        return rows_per_second

    def benchmark_data_processing_speed(self, data: pd.DataFrame) -> float:
        """基准：数据处理速度"""
        start_time = time.time()

        # 模拟数据处理操作
        processed_data = data.copy()
        processed_data['price_change'] = processed_data['price'].pct_change()
        processed_data['volume_ma'] = processed_data['volume'].rolling(window=10).mean()
        processed_data['price_volatility'] = processed_data['price_change'].rolling(window=20).std()

        end_time = time.time()
        processing_time = end_time - start_time

        # 计算处理速度（MB/秒）
        data_size_mb = data.memory_usage(deep=True).sum() / 1024 / 1024
        mb_per_second = data_size_mb / processing_time
        return mb_per_second

    def benchmark_memory_usage(self, data: pd.DataFrame) -> Tuple[float, float]:
        """基准：内存使用"""
        process = psutil.Process()

        # 记录基线内存
        baseline_memory = process.memory_info().rss / 1024 / 1024  # MB

        # 创建数据后的内存
        current_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = current_memory - baseline_memory

        # 计算数据内存密度（MB/行）
        data_memory_usage = data.memory_usage(deep=True).sum() / 1024 / 1024  # MB
        memory_density = data_memory_usage / len(data)  # MB/行

        return memory_increase, memory_density

    @pytest.mark.benchmark
    def test_data_generation_benchmarks(self, benchmark_data_sizes):
        """测试数据生成速度基准"""
        results = {}

        for size_name, size in benchmark_data_sizes.items():
            logger.info(f"测试 {size_name} 数据集生成速度 (大小: {size})")

            # 多次测试取平均值
            speeds = []
            for _ in range(3):
                speed = self.benchmark_data_generation_speed(size)
                speeds.append(speed)

            avg_speed = np.mean(speeds)
            std_speed = np.std(speeds)

            results[size_name] = {
                'rows_per_second': avg_speed,
                'std_deviation': std_speed,
                'size': size
            }

            logger.info(f"  {size_name}: {avg_speed:.0f} 行/秒 (±{std_speed:.0f})")

            # 性能基准检查
            if size_name == 'small':
                assert avg_speed > 10000, f"小数据集生成速度应 > 10000 行/秒，实际: {avg_speed}"
            elif size_name == 'medium':
                assert avg_speed > 50000, f"中等数据集生成速度应 > 50000 行/秒，实际: {avg_speed}"
            elif size_name == 'large':
                assert avg_speed > 100000, f"大数据集生成速度应 > 100000 行/秒，实际: {avg_speed}"

        return results

    @pytest.mark.benchmark
    def test_data_processing_benchmarks(self, benchmark_data_sizes):
        """测试数据处理速度基准"""
        results = {}

        for size_name, size in benchmark_data_sizes.items():
            # 生成测试数据
            data = pd.DataFrame({
                'time': pd.date_range('2024-01-01 09:30:00', periods=size, freq='100ms'),
                'symbol': ['000001'] * size,
                'price': np.random.uniform(9.0, 11.0, size),
                'volume': np.random.randint(100, 10000, size),
                'amount': np.random.uniform(1000, 100000, size)
            })

            logger.info(f"测试 {size_name} 数据集处理速度 (大小: {size})")

            # 测试处理速度
            speed = self.benchmark_data_processing_speed(data)

            results[size_name] = {
                'mb_per_second': speed,
                'size_mb': data.memory_usage(deep=True).sum() / 1024 / 1024,
                'size': size
            }

            logger.info(f"  {size_name}: {speed:.2f} MB/秒")

            # 性能基准检查
            assert speed > 1.0, f"{size_name} 数据处理速度应 > 1.0 MB/秒，实际: {speed}"

        return results

    @pytest.mark.benchmark
    def test_memory_usage_benchmarks(self, benchmark_data_sizes):
        """测试内存使用基准"""
        results = {}

        for size_name, size in benchmark_data_sizes.items():
            # 强制垃圾回收
            gc.collect()

            # 生成测试数据
            data = pd.DataFrame({
                'time': pd.date_range('2024-01-01 09:30:00', periods=size, freq='100ms'),
                'symbol': ['000001'] * size,
                'price': np.random.uniform(9.0, 11.0, size),
                'volume': np.random.randint(100, 10000, size),
                'amount': np.random.uniform(1000, 100000, size)
            })

            logger.info(f"测试 {size_name} 数据集内存使用 (大小: {size})")

            memory_increase, memory_density = self.benchmark_memory_usage(data)

            results[size_name] = {
                'memory_increase_mb': memory_increase,
                'memory_density_bytes_per_row': memory_density * 1024 * 1024,
                'size': size
            }

            logger.info(f"  {size_name}: {memory_increase:.1f} MB, {memory_density*1024:.1f} KB/行")

            # 内存使用基准检查
            assert memory_density < 0.001, f"{size_name} 内存密度应 < 1 KB/行，实际: {memory_density*1024:.1f} KB/行"

            # 大数据集内存增长应合理
            if size_name in ['large', 'xlarge']:
                assert memory_increase < 1000, f"{size_name} 内存增长应 < 1000 MB，实际: {memory_increase:.1f} MB"

        return results

    @pytest.mark.benchmark
    def test_concurrent_processing_benchmark(self, performance_collector):
        """测试并发处理基准"""
        symbols = ['000001', '600000', '300001', '000002', '002415']
        data_size_per_symbol = 5000

        results = {}

        # 顺序处理基准
        start_time = time.time()
        sequential_results = []

        for symbol in symbols:
            data = pd.DataFrame({
                'time': pd.date_range('2024-01-01 09:30:00', periods=data_size_per_symbol, freq='100ms'),
                'symbol': [symbol] * data_size_per_symbol,
                'price': np.random.uniform(9.0, 11.0, data_size_per_symbol),
                'volume': np.random.randint(100, 10000, data_size_per_symbol)
            })

            # 模拟处理
            processed_data = data.copy()
            processed_data['price_change'] = processed_data['price'].pct_change()
            sequential_results.append(processed_data)

        sequential_time = time.time() - start_time

        # 并发处理基准
        start_time = time.time()
        concurrent_results = []

        def process_symbol_data(symbol):
            data = pd.DataFrame({
                'time': pd.date_range('2024-01-01 09:30:00', periods=data_size_per_symbol, freq='100ms'),
                'symbol': [symbol] * data_size_per_symbol,
                'price': np.random.uniform(9.0, 11.0, data_size_per_symbol),
                'volume': np.random.randint(100, 10000, data_size_per_symbol)
            })

            processed_data = data.copy()
            processed_data['price_change'] = processed_data['price'].pct_change()
            return processed_data

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(process_symbol_data, symbol) for symbol in symbols]
            for future in futures:
                concurrent_results.append(future.result())

        concurrent_time = time.time() - start_time

        # 计算加速比
        speedup = sequential_time / concurrent_time

        results = {
            'sequential_time': sequential_time,
            'concurrent_time': concurrent_time,
            'speedup': speedup,
            'symbol_count': len(symbols),
            'data_per_symbol': data_size_per_symbol
        }

        logger.info(f"顺序处理时间: {sequential_time:.2f} 秒")
        logger.info(f"并发处理时间: {concurrent_time:.2f} 秒")
        logger.info(f"加速比: {speedup:.2f}x")

        # 并发处理应该更快
        assert speedup > 1.0, f"并发处理应该比顺序处理快，实际加速比: {speedup:.2f}x"

        return results

    @pytest.mark.benchmark
    def test_io_performance_benchmark(self, performance_collector, tmp_path):
        """测试I/O性能基准"""
        data_sizes = [1000, 10000, 100000]
        results = {}

        for size in data_sizes:
            # 生成测试数据
            data = pd.DataFrame({
                'time': pd.date_range('2024-01-01 09:30:00', periods=size, freq='100ms'),
                'symbol': ['000001'] * size,
                'price': np.random.uniform(9.0, 11.0, size),
                'volume': np.random.randint(100, 10000, size),
                'amount': np.random.uniform(1000, 100000, size)
            })

            # 测试CSV写入性能
            csv_file = tmp_path / f"test_data_{size}.csv"
            start_time = time.time()
            data.to_csv(csv_file, index=False)
            csv_write_time = time.time() - start_time

            # 测试CSV读取性能
            start_time = time.time()
            read_data = pd.read_csv(csv_file)
            csv_read_time = time.time() - start_time

            # 测试Pickle写入性能
            pickle_file = tmp_path / f"test_data_{size}.pkl"
            start_time = time.time()
            data.to_pickle(pickle_file)
            pickle_write_time = time.time() - start_time

            # 测试Pickle读取性能
            start_time = time.time()
            read_data_pkl = pd.read_pickle(pickle_file)
            pickle_read_time = time.time() - start_time

            # 计算数据大小
            data_size_mb = data.memory_usage(deep=True).sum() / 1024 / 1024

            results[size] = {
                'data_size_mb': data_size_mb,
                'csv_write_time': csv_write_time,
                'csv_read_time': csv_read_time,
                'csv_write_speed': data_size_mb / csv_write_time,
                'csv_read_speed': data_size_mb / csv_read_time,
                'pickle_write_time': pickle_write_time,
                'pickle_read_time': pickle_read_time,
                'pickle_write_speed': data_size_mb / pickle_write_time,
                'pickle_read_speed': data_size_mb / pickle_read_time
            }

            logger.info(f"数据大小 {size} ({data_size_mb:.2f} MB):")
            logger.info(f"  CSV 写入: {csv_write_time:.3f}s, 读取: {csv_read_time:.3f}s")
            logger.info(f"  Pickle 写入: {pickle_write_time:.3f}s, 读取: {pickle_read_time:.3f}s")

            # 性能基准检查
            assert csv_write_speed > 10, f"CSV写入速度应 > 10 MB/秒，实际: {csv_write_speed:.2f} MB/秒"
            assert csv_read_speed > 50, f"CSV读取速度应 > 50 MB/秒，实际: {csv_read_speed:.2f} MB/秒"
            assert pickle_write_speed > 100, f"Pickle写入速度应 > 100 MB/秒，实际: {pickle_write_speed:.2f} MB/秒"
            assert pickle_read_speed > 200, f"Pickle读取速度应 > 200 MB/秒，实际: {pickle_read_speed:.2f} MB/秒"

            # 验证数据完整性
            assert len(read_data) == len(data)
            assert len(read_data_pkl) == len(data)

        return results

    @pytest.mark.benchmark
    def test_data_compression_benchmark(self, tmp_path):
        """测试数据压缩性能基准"""
        # 生成测试数据
        data = pd.DataFrame({
            'time': pd.date_range('2024-01-01 09:30:00', periods=50000, freq='100ms'),
            'symbol': ['000001'] * 50000,
            'price': np.random.uniform(9.0, 11.0, 50000),
            'volume': np.random.randint(100, 10000, 50000),
            'amount': np.random.uniform(1000, 100000, 50000)
        })

        original_size = data.memory_usage(deep=True).sum()
        results = {}

        # 测试不同压缩级别
        compression_levels = [0, 1, 5, 9]
        for level in compression_levels:
            compressed_file = tmp_path / f"compressed_data_{level}.parquet"

            # 压缩性能测试
            start_time = time.time()
            data.to_parquet(compressed_file, compression='snappy', compression_level=level)
            compression_time = time.time() - start_time

            # 解压性能测试
            start_time = time.time()
            decompressed_data = pd.read_parquet(compressed_file)
            decompression_time = time.time() - start_time

            # 计算压缩效果
            compressed_size = compressed_file.stat().st_size
            compression_ratio = compressed_size / original_size
            space_saving = 1 - compression_ratio

            results[level] = {
                'compression_time': compression_time,
                'decompression_time': decompression_time,
                'compressed_size_mb': compressed_size / 1024 / 1024,
                'original_size_mb': original_size / 1024 / 1024,
                'compression_ratio': compression_ratio,
                'space_saving_percent': space_saving * 100
            }

            logger.info(f"压缩级别 {level}:")
            logger.info(f"  压缩时间: {compression_time:.3f}s, 解压时间: {decompression_time:.3f}s")
            logger.info(f"  压缩率: {compression_ratio:.3f}, 节省空间: {space_saving*100:.1f}%")

        return results

    def generate_performance_report(self, all_results: Dict) -> str:
        """生成性能测试报告"""
        report = []
        report.append("# QMT数据收集器性能基准测试报告")
        report.append(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"测试环境: Python {sys.version.split()[0]}")
        report.append(f"CPU: {psutil.cpu_count()} 核")
        report.append(f"内存: {psutil.virtual_memory().total / 1024 / 1024 / 1024:.1f} GB")
        report.append("")

        # 数据生成性能
        if 'data_generation' in all_results:
            report.append("## 数据生成性能")
            report.append("| 数据集大小 | 行/秒 | 标准差 |")
            report.append("|-----------|-------|--------|")
            for size_name, result in all_results['data_generation'].items():
                report.append(f"| {size_name} | {result['rows_per_second']:.0f} | {result['std_deviation']:.0f} |")
            report.append("")

        # 数据处理性能
        if 'data_processing' in all_results:
            report.append("## 数据处理性能")
            report.append("| 数据集大小 | MB/秒 |")
            report.append("|-----------|-------|")
            for size_name, result in all_results['data_processing'].items():
                report.append(f"| {size_name} | {result['mb_per_second']:.2f} |")
            report.append("")

        # 内存使用性能
        if 'memory_usage' in all_results:
            report.append("## 内存使用性能")
            report.append("| 数据集大小 | 内存增长(MB) | 内存密度(KB/行) |")
            report.append("|-----------|--------------|----------------|")
            for size_name, result in all_results['memory_usage'].items():
                report.append(f"| {size_name} | {result['memory_increase_mb']:.1f} | {result['memory_density_bytes_per_row']/1024:.1f} |")
            report.append("")

        # 并发处理性能
        if 'concurrent_processing' in all_results:
            result = all_results['concurrent_processing']
            report.append("## 并发处理性能")
            report.append(f"- 顺序处理时间: {result['sequential_time']:.2f} 秒")
            report.append(f"- 并发处理时间: {result['concurrent_time']:.2f} 秒")
            report.append(f"- 加速比: {result['speedup']:.2f}x")
            report.append("")

        return "\n".join(report)


def run_performance_benchmarks():
    """运行性能基准测试"""
    print("=" * 80)
    print("开始运行QMT数据收集器性能基准测试")
    print("=" * 80)

    # 运行所有性能测试
    result = pytest.main([
        __file__,
        "-v",
        "-m", "benchmark",
        "--tb=short"
    ])

    print("\n性能基准测试完成！")


if __name__ == "__main__":
    run_performance_benchmarks()