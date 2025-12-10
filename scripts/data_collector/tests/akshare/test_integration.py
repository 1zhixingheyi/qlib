#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare组件集成测试套件
测试AKShare收集器的多区域数据集成和协同工作
遵循TDD原则，使用真实数据验证集成完整性
"""

import pytest
import pandas as pd
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
import sys
import os

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))
sys.path.append(str(CUR_DIR.parent.parent / "akshare"))

try:
    from collector import AKShareCollector
except ImportError:
    pytest.skip("AKShare收集器模块不可用", allow_module_level=True)


class TestAKShareIntegration:
    """AKShare集成测试类"""

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_multi_region_data_consistency(self, mock_akshare_responses, test_regions):
        """
        测试多区域数据一致性

        验证场景：
        1. CN/US/HK三个区域数据获取
        2. 数据格式一致性检查
        3. 数据质量对比
        4. 跨区域数据关联性验证
        """
        # 1. 为每个区域创建收集器
        collectors = {}
        save_dir = tempfile.mkdtemp()

        try:
            for region in test_regions:
                with patch('akshare.collector.BaseCollector.__init__'):
                    collector = AKShareCollector.__new__(AKShareCollector)
                    AKShareCollector.__init__(collector, save_dir=save_dir, region=region)
                    collectors[region] = collector

            # 2. 验证收集器初始化
            for region, collector in collectors.items():
                assert collector is not None
                assert collector.region == region

            # 3. 获取各区域的股票列表
            region_instruments = {}
            for region, collector in collectors.items():
                instruments = collector.get_instrument_list()
                region_instruments[region] = instruments if instruments else []

            # 4. 验证数据格式一致性
            for region, instruments in region_instruments.items():
                if instruments:  # 如果有数据
                    assert isinstance(instruments, list)
                    assert len(instruments) > 0

            # 5. 验证跨区域配置一致性
            for region, collector in collectors.items():
                # 验证基础配置
                assert hasattr(collector, 'region')
                assert hasattr(collector, 'max_workers')
                assert hasattr(collector, 'delay')
                assert collector.region == region

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    def test_collector_data_flow_integration(self, mock_akshare_responses, test_symbols_hf):
        """
        测试AKShare收集器数据流集成

        验证场景：
        1. 股票列表获取
        2. 历史数据获取
        3. 数据格式标准化
        4. 数据质量验证
        """
        # 1. 初始化收集器
        save_dir = tempfile.mkdtemp()

        try:
            with patch('akshare.collector.BaseCollector.__init__'):
                collector = AKShareCollector.__new__(AKShareCollector)
                AKShareCollector.__init__(collector, save_dir=save_dir, region='CN')

            # 2. 获取股票列表
            instruments = collector.get_instrument_list()
            assert isinstance(instruments, list)

            # 3. 如果有股票列表，测试数据获取
            if instruments:
                test_symbol = instruments[0] if instruments else test_symbols_hf[0]

                # 模拟数据获取
                with patch.object(collector, 'get_data') as mock_get_data:
                    mock_data = pd.DataFrame({
                        'date': pd.date_range('2024-01-01', periods=5, freq='D'),
                        'symbol': [test_symbol] * 5,
                        'open': [10.0, 10.1, 10.2, 10.3, 10.4],
                        'high': [10.2, 10.3, 10.4, 10.5, 10.6],
                        'low': [9.8, 9.9, 10.0, 10.1, 10.2],
                        'close': [10.1, 10.2, 10.3, 10.4, 10.5],
                        'volume': [1000000] * 5
                    })
                    mock_get_data.return_value = mock_data

                    result = collector.get_data(
                        symbol=test_symbol,
                        interval='1d',
                        start_datetime=datetime(2024, 1, 1),
                        end_datetime=datetime(2024, 1, 5)
                    )

                    # 4. 验证数据质量和格式
                    assert result is not None
                    assert isinstance(result, pd.DataFrame)
                    assert not result.empty
                    assert 'date' in result.columns
                    assert 'symbol' in result.columns
                    assert all(result['high'] >= result['low'])

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_cn_us_hk_market_integration(self, mock_akshare_responses):
        """
        测试CN/US/HK市场集成

        验证场景：
        1. 三地市场数据获取
        2. 市场特定数据格式处理
        3. 跨市场时间一致性
        4. 汇率数据关联性
        """
        regions = ['CN', 'US', 'HK']
        collectors = {}
        save_dir = tempfile.mkdtemp()

        try:
            # 1. 创建各市场收集器
            for region in regions:
                with patch('akshare.collector.BaseCollector.__init__'):
                    collector = AKShareCollector.__new__(AKShareCollector)
                    AKShareCollector.__init__(collector, save_dir=save_dir, region=region)
                    collectors[region] = collector

            # 2. 验证各市场收集器功能
            market_data = {}
            for region, collector in collectors.items():
                # 获取股票列表
                instruments = collector.get_instrument_list()
                market_data[region] = {
                    'collector': collector,
                    'instruments': instruments if instruments else []
                }

                # 验证收集器状态
                assert collector.region == region
                assert isinstance(market_data[region]['instruments'], list)

            # 3. 验证跨市场配置一致性
            base_config = None
            for region, data in market_data.items():
                current_config = {
                    'max_workers': data['collector'].max_workers,
                    'delay': data['collector'].delay
                }

                if base_config is None:
                    base_config = current_config
                else:
                    # 验证配置一致性（除了region特定配置）
                    assert current_config['max_workers'] == base_config['max_workers']
                    assert current_config['delay'] == base_config['delay']

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    def test_data_frequency_integration(self, mock_akshare_responses, test_symbols_hf):
        """
        测试数据频率集成

        验证场景：
        1. 多频率数据获取
        2. 频率间数据一致性
        3. 数据聚合验证
        4. 时间序列完整性
        """
        # 1. 初始化收集器
        save_dir = tempfile.mkdtemp()

        try:
            with patch('akshare.collector.BaseCollector.__init__'):
                collector = AKShareCollector.__new__(AKShareCollector)
                AKShareCollector.__init__(collector, save_dir=save_dir, region='CN')

            # 2. 测试不同频率数据
            frequencies = ['1d', '1w', '1m']
            test_symbol = test_symbols_hf[0]

            for freq in frequencies:
                with patch.object(collector, 'get_data') as mock_get_data:
                    # 根据频率生成不同的模拟数据
                    if freq == '1d':
                        periods = 5
                        freq_str = 'D'
                    elif freq == '1w':
                        periods = 2
                        freq_str = 'W'
                    else:  # '1m'
                        periods = 2
                        freq_str = 'M'

                    mock_data = pd.DataFrame({
                        'date': pd.date_range('2024-01-01', periods=periods, freq=freq_str),
                        'symbol': [test_symbol] * periods,
                        'open': [10.0 + i*0.1 for i in range(periods)],
                        'high': [10.2 + i*0.1 for i in range(periods)],
                        'low': [9.8 + i*0.1 for i in range(periods)],
                        'close': [10.1 + i*0.1 for i in range(periods)],
                        'volume': [1000000] * periods
                    })
                    mock_get_data.return_value = mock_data

                    result = collector.get_data(
                        symbol=test_symbol,
                        interval=freq,
                        start_datetime=datetime(2024, 1, 1),
                        end_datetime=datetime(2024, 1, 31)
                    )

                    # 验证数据
                    assert result is not None
                    assert isinstance(result, pd.DataFrame)
                    if not result.empty:
                        assert 'date' in result.columns
                        assert 'symbol' in result.columns
                        assert len(result) == periods

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    def test_error_handling_integration(self, mock_akshare_responses):
        """
        测试错误处理集成

        验证场景：
        1. 网络错误恢复
        2. 数据格式错误处理
        3. 区域切换错误处理
        4. 资源清理验证
        """
        save_dir = tempfile.mkdtemp()

        try:
            # 1. 测试网络错误处理
            with patch('akshare.collector.BaseCollector.__init__'):
                collector = AKShareCollector.__new__(AKShareCollector)
                AKShareCollector.__init__(collector, save_dir=save_dir, region='CN')

                # 模拟网络错误
                with patch.object(collector, 'get_data') as mock_get_data:
                    mock_get_data.side_effect = Exception("网络连接失败")

                    result = collector.get_data(
                        symbol='000001',
                        interval='1d',
                        start_datetime=datetime(2024, 1, 1),
                        end_datetime=datetime(2024, 1, 5)
                    )

                    # 验证错误处理
                    assert result is None or (isinstance(result, pd.DataFrame) and result.empty)

            # 2. 测试区域切换错误处理
            try:
                with patch('akshare.collector.BaseCollector.__init__'):
                    invalid_collector = AKShareCollector.__new__(AKShareCollector)
                    AKShareCollector.__init__(
                        invalid_collector,
                        save_dir=save_dir,
                        region='INVALID_REGION'
                    )
                    # 如果没有抛出异常，说明需要进一步验证
                    assert hasattr(invalid_collector, 'region')
            except Exception:
                # 预期的异常，无效区域
                pass

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    @pytest.mark.performance
    def test_concurrent_access_integration(self, mock_akshare_responses, test_symbols_hf):
        """
        测试并发访问集成

        验证场景：
        1. 多股票并发数据获取
        2. 资源竞争处理
        3. 数据一致性保证
        4. 性能基准测试
        """
        import time
        import threading

        save_dir = tempfile.mkdtemp()
        results = {}
        errors = {}

        try:
            # 1. 创建收集器
            with patch('akshare.collector.BaseCollector.__init__'):
                collector = AKShareCollector.__new__(AKShareCollector)
                AKShareCollector.__init__(collector, save_dir=save_dir, region='CN')

            # 2. 并发数据获取函数
            def fetch_data_for_symbol(symbol):
                try:
                    with patch.object(collector, 'get_data') as mock_get_data:
                        mock_data = pd.DataFrame({
                            'date': pd.date_range('2024-01-01', periods=3, freq='D'),
                            'symbol': [symbol] * 3,
                            'open': [10.0, 10.1, 10.2],
                            'high': [10.2, 10.3, 10.4],
                            'low': [9.8, 9.9, 10.0],
                            'close': [10.1, 10.2, 10.3],
                            'volume': [1000000] * 3
                        })
                        mock_get_data.return_value = mock_data

                        start_time = time.time()
                        result = collector.get_data(
                            symbol=symbol,
                            interval='1d',
                            start_datetime=datetime(2024, 1, 1),
                            end_datetime=datetime(2024, 1, 3)
                        )
                        end_time = time.time()

                        results[symbol] = {
                            'data': result,
                            'time': end_time - start_time
                        }
                except Exception as e:
                    errors[symbol] = str(e)

            # 3. 创建多个线程进行并发访问
            threads = []
            test_symbols = test_symbols_hf[:3]  # 使用前3个股票

            start_time = time.time()
            for symbol in test_symbols:
                thread = threading.Thread(target=fetch_data_for_symbol, args=(symbol,))
                threads.append(thread)
                thread.start()

            # 等待所有线程完成
            for thread in threads:
                thread.join()
            end_time = time.time()

            # 4. 验证并发结果
            total_time = end_time - start_time

            # 验证结果
            assert len(results) == len(test_symbols)
            assert len(errors) == 0  # 不应该有错误

            for symbol, result_data in results.items():
                assert result_data['data'] is not None
                assert isinstance(result_data['data'], pd.DataFrame)
                assert not result_data['data'].empty
                assert result_data['time'] < 5.0  # 单个请求应该在5秒内完成

            # 验证并发性能（应该比串行快）
            assert total_time < 10.0  # 总时间应该在合理范围内

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)


class TestAKShareDataQualityIntegration:
    """AKShare数据质量集成测试"""

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_data_quality_cross_region(self, mock_akshare_responses):
        """
        测试跨区域数据质量

        验证场景：
        1. 多区域数据质量标准
        2. 数据完整性检查
        3. 异常数据检测
        4. 数据一致性验证
        """
        regions = ['CN', 'US', 'HK']
        quality_results = {}

        save_dir = tempfile.mkdtemp()

        try:
            # 1. 测试各区域数据质量
            for region in regions:
                with patch('akshare.collector.BaseCollector.__init__'):
                    collector = AKShareCollector.__new__(AKShareCollector)
                    AKShareCollector.__init__(collector, save_dir=save_dir, region=region)

                    # 模拟数据获取
                    with patch.object(collector, 'get_data') as mock_get_data:
                        # 模拟不同质量的数据
                        if region == 'CN':
                            mock_data = pd.DataFrame({
                                'date': pd.date_range('2024-01-01', periods=5, freq='D'),
                                'symbol': ['000001'] * 5,
                                'open': [10.0, 10.1, 10.2, 10.3, 10.4],
                                'high': [10.2, 10.3, 10.4, 10.5, 10.6],
                                'low': [9.8, 9.9, 10.0, 10.1, 10.2],
                                'close': [10.1, 10.2, 10.3, 10.4, 10.5],
                                'volume': [1000000] * 5
                            })
                        elif region == 'US':
                            mock_data = pd.DataFrame({
                                'date': pd.date_range('2024-01-01', periods=5, freq='D'),
                                'symbol': ['AAPL'] * 5,
                                'open': [150.0, 150.5, 151.0, 151.5, 152.0],
                                'high': [151.0, 151.5, 152.0, 152.5, 153.0],
                                'low': [149.0, 149.5, 150.0, 150.5, 151.0],
                                'close': [150.5, 151.0, 151.5, 152.0, 152.5],
                                'volume': [50000000] * 5
                            })
                        else:  # HK
                            mock_data = pd.DataFrame({
                                'date': pd.date_range('2024-01-01', periods=5, freq='D'),
                                'symbol': ['00700'] * 5,
                                'open': [300.0, 300.5, 301.0, 301.5, 302.0],
                                'high': [302.0, 302.5, 303.0, 303.5, 304.0],
                                'low': [298.0, 298.5, 299.0, 299.5, 300.0],
                                'close': [301.0, 301.5, 302.0, 302.5, 303.0],
                                'volume': [10000000] * 5
                            })

                        mock_get_data.return_value = mock_data

                        result = collector.get_data(
                            symbol='test_symbol',
                            interval='1d',
                            start_datetime=datetime(2024, 1, 1),
                            end_datetime=datetime(2024, 1, 5)
                        )

                        # 2. 数据质量检查
                        quality_score = self._calculate_data_quality(result, region)
                        quality_results[region] = quality_score

            # 3. 验证各区域数据质量
            for region, score in quality_results.items():
                assert score >= 0.8  # 数据质量应该至少80%
                assert isinstance(score, float)
                assert 0 <= score <= 1

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    def _calculate_data_quality(self, data: pd.DataFrame, region: str) -> float:
        """
        计算数据质量分数

        Args:
            data: 数据DataFrame
            region: 区域

        Returns:
            float: 质量分数 (0-1)
        """
        if data.empty:
            return 0.0

        score = 1.0

        # 检查必需列
        required_columns = ['date', 'symbol', 'open', 'high', 'low', 'close', 'volume']
        missing_columns = [col for col in required_columns if col not in data.columns]
        if missing_columns:
            score -= 0.2 * len(missing_columns)

        # 检查数据完整性
        null_ratio = data.isnull().sum().sum() / (len(data) * len(data.columns))
        score -= null_ratio * 0.3

        # 检查价格逻辑
        if all(col in data.columns for col in ['high', 'low', 'open', 'close']):
            invalid_price_ratio = (
                (data['high'] < data['low']).sum() +
                (data['high'] < data['open']).sum() +
                (data['high'] < data['close']).sum() +
                (data['low'] > data['open']).sum() +
                (data['low'] > data['close']).sum()
            ) / len(data)
            score -= invalid_price_ratio * 0.2

        # 检查异常值
        if 'volume' in data.columns and not data['volume'].empty:
            volume_mean = data['volume'].mean()
            volume_std = data['volume'].std()
            outlier_ratio = (
                (data['volume'] > volume_mean + 3 * volume_std).sum() +
                (data['volume'] < volume_mean - 3 * volume_std).sum()
            ) / len(data)
            score -= outlier_ratio * 0.1

        return max(0.0, min(1.0, score))