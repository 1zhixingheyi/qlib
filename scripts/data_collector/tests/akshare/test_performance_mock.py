"""
AKShare性能测试 - 使用模拟数据，不依赖网络
"""

import pytest
import pandas as pd
import time
import psutil
import os
from datetime import datetime
from unittest.mock import patch, MagicMock


@pytest.mark.performance
class TestAKSharePerformance:
    """AKShare性能测试类 - 使用模拟数据"""

    def setup_method(self):
        """设置测试环境"""
        self.test_data = pd.DataFrame({
            '日期': pd.date_range('2024-01-01', periods=100, freq='D'),
            '开盘': [100.0 + i * 0.1 for i in range(100)],
            '收盘': [101.0 + i * 0.1 for i in range(100)],
            '最高': [102.0 + i * 0.1 for i in range(100)],
            '最低': [99.0 + i * 0.1 for i in range(100)],
            '成交量': [1000000 + i * 1000 for i in range(100)],
            '成交额': [100000000 + i * 10000 for i in range(100)]
        })

    def test_dataframe_processing_performance(self):
        """测试DataFrame处理性能"""
        start_time = time.time()
        start_memory = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024

        # 执行数据处理操作
        processed_data = []
        for i in range(100):
            # 模拟数据处理
            df = self.test_data.copy()
            df['价格区间'] = df['最高'] - df['最低']
            df['涨跌幅'] = (df['收盘'] - df['开盘']) / df['开盘'] * 100
            processed_data.append(df)

        # 合并数据
        result = pd.concat(processed_data, ignore_index=True)

        end_time = time.time()
        end_memory = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024

        # 性能断言
        processing_time = end_time - start_time
        memory_used = end_memory - start_memory

        print(f"处理时间: {processing_time:.2f}秒")
        print(f"内存使用: {memory_used:.2f}MB")
        print(f"数据行数: {len(result)}")

        assert processing_time < 5.0, f"处理时间过长: {processing_time:.2f}秒"
        assert memory_used < 100.0, f"内存使用过多: {memory_used:.2f}MB"
        assert len(result) == 100 * 100, f"数据行数不正确: {len(result)}"

    def test_single_stock_simulation_performance(self):
        """测试单只股票模拟数据下载性能"""
        symbol = "000001"

        with patch('pandas.DataFrame') as mock_df:
            mock_df.return_value = self.test_data

            start_time = time.time()

            # 模拟下载过程
            time.sleep(0.1)  # 模拟网络延迟
            mock_df(self.test_data.to_dict())

            end_time = time.time()

        download_time = end_time - start_time
        print(f"模拟下载时间: {download_time:.2f}秒")

        assert download_time < 2.0, f"模拟下载时间过长: {download_time:.2f}秒"

    def test_batch_processing_performance(self):
        """测试批量处理性能"""
        symbols = ["000001", "000002", "000003", "000004", "000005"]
        results = []

        start_time = time.time()
        start_memory = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024

        for symbol in symbols:
            # 模拟处理每只股票
            df = self.test_data.copy()
            df['symbol'] = symbol
            results.append(df)
            time.sleep(0.01)  # 模拟处理时间

        # 合并结果
        final_result = pd.concat(results, ignore_index=True)

        end_time = time.time()
        end_memory = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024

        batch_time = end_time - start_time
        memory_used = end_memory - start_memory

        print(f"批量处理时间: {batch_time:.2f}秒")
        print(f"批量处理内存: {memory_used:.2f}MB")
        print(f"处理股票数: {len(symbols)}")

        assert batch_time < 3.0, f"批量处理时间过长: {batch_time:.2f}秒"
        assert memory_used < 50.0, f"批量处理内存使用过多: {memory_used:.2f}MB"
        assert len(final_result) == len(symbols) * len(self.test_data)

    def test_data_validation_performance(self):
        """测试数据验证性能"""
        large_dataset = pd.concat([self.test_data] * 10, ignore_index=True)

        start_time = time.time()

        # 执行数据验证
        validations = 0
        for idx, row in large_dataset.iterrows():
            # 验证价格逻辑
            assert row['最高'] >= row['最低']
            assert row['最高'] >= row['收盘']
            assert row['最高'] >= row['开盘']
            assert row['最低'] <= row['收盘']
            assert row['最低'] <= row['开盘']
            assert row['成交量'] >= 0
            assert row['成交额'] >= 0
            validations += 1

        end_time = time.time()

        validation_time = end_time - start_time
        rows_per_second = validations / validation_time

        print(f"数据验证时间: {validation_time:.2f}秒")
        print(f"验证行数: {validations}")
        print(f"验证速度: {rows_per_second:.0f}行/秒")

        assert validation_time < 10.0, f"数据验证时间过长: {validation_time:.2f}秒"
        assert rows_per_second > 100, f"验证速度过慢: {rows_per_second:.0f}行/秒"

    def test_memory_efficiency(self):
        """测试内存效率"""
        initial_memory = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024

        # 创建大量DataFrame
        dataframes = []
        for i in range(10):
            df = self.test_data.copy()
            df['batch'] = i
            dataframes.append(df)

        peak_memory = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024
        memory_increase = peak_memory - initial_memory

        print(f"初始内存: {initial_memory:.2f}MB")
        print(f"峰值内存: {peak_memory:.2f}MB")
        print(f"内存增长: {memory_increase:.2f}MB")
        print(f"DataFrame数量: {len(dataframes)}")

        # 清理
        del dataframes

        final_memory = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024
        memory_recovered = peak_memory - final_memory

        print(f"内存回收: {memory_recovered:.2f}MB")

        assert memory_increase < 200.0, f"内存增长过多: {memory_increase:.2f}MB"
        # 内存回收可能需要时间，允许一定的容错
        if memory_increase > 1.0:  # 只有当内存增长显著时才检查回收
            assert memory_recovered > memory_increase * 0.3, f"内存回收不足: {memory_recovered:.2f}MB (增长: {memory_increase:.2f}MB)"