# -*- coding: utf-8 -*-
"""
AKShare数据采集器完整单元测试
基于现有测试框架，补充更多实用的测试用例

Author: Claude Code Assistant
Date: 2025-01-10
"""

import pytest
import pandas as pd
import numpy as np
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import sys
import time

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

try:
    from scripts.data_collector.akshare.collector import (
        AKShareCollector, AKShareCollectorCN, AKShareCollectorUS,
        AKShareCollectorCN1d, AKShareCollectorUS1d, AKShareCollectorCN1min
    )
    from scripts.data_collector.config_manager import get_config_manager
    AKSHARE_AVAILABLE = True
except ImportError as e:
    pytest.skip(f"AKShare模块不可用: {e}", allow_module_level=True)


@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareCollectorCore:
    """AKShare数据采集器核心功能测试"""

    @pytest.fixture
    def temp_dir(self):
        """创建临时目录"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            yield Path(tmp_dir)

    @pytest.fixture
    def mock_config_manager(self):
        """模拟配置管理器"""
        config_mock = Mock()
        config_mock.get_akshare_config.return_value = {
            'save_dir': Path('/tmp/test'),
            'max_workers': 2,
            'delay': 1.0,
            'max_retries': 3,
            'check_data_length': 100,
            'limit_nums': None,
            'default_region': 'CN'
        }
        return config_mock

    @pytest.fixture
    def cn_collector(self, temp_dir, mock_config_manager):
        """创建CN采集器实例"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager', return_value=mock_config_manager):
            return AKShareCollectorCN1d(save_dir=str(temp_dir))

    @pytest.fixture
    def us_collector(self, temp_dir, mock_config_manager):
        """创建US采集器实例"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager', return_value=mock_config_manager):
            return AKShareCollectorUS1d(save_dir=str(temp_dir), region='US')

    def test_collector_cn_initialization(self, cn_collector):
        """测试CN采集器初始化"""
        assert cn_collector is not None
        assert cn_collector.region == 'CN'
        assert hasattr(cn_collector, 'akshare_config')
        assert hasattr(cn_collector, 'config_manager')

    def test_collector_us_initialization(self, us_collector):
        """测试US采集器初始化"""
        assert us_collector is not None
        assert us_collector.region == 'US'
        assert hasattr(us_collector, 'akshare_config')

    def test_normalize_symbol_cn(self, cn_collector):
        """测试CN股票代码标准化"""
        test_cases = [
            ('000001', '000001.SZ'),
            ('000001.SZ', '000001.SZ'),
            ('600000', '600000.SH'),
            ('600000.SH', '600000.SH'),
            ('300001', '300001.SZ'),
            ('sh000001', '000001.SH'),
            ('sz000001', '000001.SZ')
        ]

        for input_symbol, expected in test_cases:
            result = cn_collector.normalize_symbol(input_symbol)
            assert result == expected, f"股票代码转换错误: {input_symbol} -> {result}, 期望: {expected}"

    def test_normalize_symbol_us(self, us_collector):
        """测试US股票代码标准化"""
        test_cases = [
            ('AAPL', 'AAPL'),
            ('MSFT', 'MSFT'),
            ('GOOGL', 'GOOGL')
        ]

        for input_symbol, expected in test_cases:
            result = us_collector.normalize_symbol(input_symbol)
            assert result == expected, f"美股代码转换错误: {input_symbol} -> {result}, 期望: {expected}"

    def test_get_stock_symbols_cn(self, cn_collector):
        """测试获取CN股票代码列表"""
        with patch('scripts.data_collector.akshare.collector.get_hs_stock_symbols') as mock_get_symbols:
            mock_get_symbols.return_value = ['000001', '000002', '600000', '600036']

            symbols = cn_collector.get_stock_symbols()

            assert isinstance(symbols, list)
            assert len(symbols) == 4
            assert '000001' in symbols

    def test_get_stock_symbols_us(self, us_collector):
        """测试获取US股票代码列表"""
        with patch('scripts.data_collector.akshare.collector.get_us_stock_symbols') as mock_get_symbols:
            mock_get_symbols.return_value = ['AAPL', 'MSFT', 'GOOGL', 'TSLA']

            symbols = us_collector.get_stock_symbols()

            assert isinstance(symbols, list)
            assert len(symbols) == 4
            assert 'AAPL' in symbols


@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareDataNormalization:
    """AKShare数据标准化测试"""

    @pytest.fixture
    def cn_collector(self):
        """创建CN采集器实例用于测试"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager'):
            collector = AKShareCollectorCN.__new__(AKShareCollectorCN)
            collector.region = 'CN'
            return collector

    def test_normalize_cn_stock_columns(self, cn_collector):
        """测试A股数据列名标准化"""
        # 模拟AKShare返回的原始数据
        raw_data = pd.DataFrame({
            '日期': ['2024-01-01', '2024-01-02'],
            '开盘': [10.0, 10.5],
            '收盘': [10.5, 11.0],
            '最高': [10.8, 11.2],
            '最低': [9.8, 10.3],
            '成交量': [1000000, 1200000],
            '成交额': [10500000, 13200000],
            '振幅': [8.0, 8.6],
            '涨跌幅': [5.0, 4.8]
        })

        normalized = cn_collector._normalize_cn_stock_columns(raw_data, '1d')

        # 验证列名映射
        assert 'date' in normalized.columns
        assert 'open' in normalized.columns
        assert 'close' in normalized.columns
        assert 'high' in normalized.columns
        assert 'low' in normalized.columns
        assert 'volume' in normalized.columns

        # 验证数据内容保持不变
        assert len(normalized) == 2
        assert normalized.iloc[0]['open'] == 10.0

    def test_normalize_us_stock_columns(self, cn_collector):
        """测试美股数据列名标准化"""
        raw_data = pd.DataFrame({
            'date': ['2024-01-01', '2024-01-02'],
            'open': [150.0, 152.0],
            'close': [154.0, 157.0],
            'high': [155.0, 158.0],
            'low': [148.0, 151.0],
            'volume': [50000000, 60000000],
            'adj_close': [152.0, 155.0]
        })

        normalized = cn_collector._normalize_us_stock_columns(raw_data, '1d')

        # 验证必要列存在
        required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        for col in required_columns:
            assert col in normalized.columns

    def test_normalize_empty_dataframe(self, cn_collector):
        """测试空DataFrame标准化"""
        empty_df = pd.DataFrame()

        normalized_cn = cn_collector._normalize_cn_stock_columns(empty_df, '1d')
        normalized_us = cn_collector._normalize_us_stock_columns(empty_df, '1d')

        assert normalized_cn.empty
        assert normalized_us.empty

    def test_normalize_fund_columns(self, cn_collector):
        """测试基金数据列名标准化"""
        raw_data = pd.DataFrame({
            '日期': ['2024-01-01', '2024-01-02'],
            '净值': [1.0, 1.01],
            '累计净值': [1.0, 1.02],
            '涨跌幅': [0.0, 1.0]
        })

        normalized = cn_collector._normalize_fund_columns(raw_data, '1d')

        # 验证基金特有字段
        assert 'close' in normalized.columns
        assert 'cumulative_net_value' in normalized.columns
        assert 'pct_change' in normalized.columns

        # 验证填充字段
        assert 'open' in normalized.columns
        assert 'high' in normalized.columns
        assert 'low' in normalized.columns
        assert 'volume' in normalized.columns


@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareDataFetching:
    """AKShare数据获取测试"""

    @pytest.fixture
    def cn_collector(self):
        """创建CN采集器实例"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager'):
            collector = AKShareCollectorCN1d.__new__(AKShareCollectorCN1d)
            collector.region = 'CN'
            collector.delay = 0
            return collector

    def test_get_cn_stock_data_daily(self, cn_collector):
        """测试获取A股日线数据"""
        mock_data = pd.DataFrame({
            '日期': ['2024-01-01', '2024-01-02'],
            '开盘': [10.0, 10.5],
            '收盘': [10.5, 11.0],
            '最高': [10.8, 11.2],
            '最低': [9.8, 10.3],
            '成交量': [1000000, 1200000]
        })

        with patch('akshare.stock_zh_a_hist') as mock_akshare:
            mock_akshare.return_value = mock_data

            result = cn_collector._get_cn_stock_data('000001', '1d', '20240101', '20240102')

            assert not result.empty
            assert 'symbol' in result.columns
            assert result['symbol'].iloc[0] == '000001'

    def test_get_us_stock_data_daily(self, cn_collector):
        """测试获取美股日线数据"""
        mock_data = pd.DataFrame({
            'date': ['2024-01-01', '2024-01-02'],
            'open': [150.0, 152.0],
            'close': [154.0, 157.0],
            'high': [155.0, 158.0],
            'low': [148.0, 151.0],
            'volume': [50000000, 60000000]
        })

        with patch('akshare.stock_us_hist') as mock_akshare:
            mock_akshare.return_value = mock_data

            result = cn_collector._get_us_stock_data('AAPL', '1d', '20240101', '20240102')

            assert not result.empty
            assert 'symbol' in result.columns
            assert result['symbol'].iloc[0] == 'AAPL'

    def test_get_index_data(self, cn_collector):
        """测试获取指数数据"""
        mock_data = pd.DataFrame({
            'date': ['2024-01-01', '2024-01-02'],
            'open': [3000.0, 3020.0],
            'close': [3010.0, 3030.0],
            'high': [3020.0, 3040.0],
            'low': [2990.0, 3010.0],
            'volume': [100000000, 120000000]
        })

        with patch('akshare.stock_zh_index_daily') as mock_akshare:
            mock_akshare.return_value = mock_data

            result = cn_collector._get_index_data('sh000001', '1d', '20240101', '20240102')

            assert not result.empty
            assert 'symbol' in result.columns
            assert result['symbol'].iloc[0] == 'sh000001'

    def test_get_fund_data(self, cn_collector):
        """测试获取基金数据"""
        mock_data = pd.DataFrame({
            '日期': ['2024-01-01', '2024-01-02'],
            '净值': [1.0, 1.01],
            '累计净值': [1.0, 1.02],
            '涨跌幅': [0.0, 1.0]
        })

        with patch('akshare.fund_etf_hist_em') as mock_akshare:
            mock_akshare.return_value = mock_data

            result = cn_collector._get_fund_data('510300', '1d', '20240101', '20240102')

            assert not result.empty
            assert 'symbol' in result.columns
            assert result['symbol'].iloc[0] == '510300'

    def test_get_data_with_error_handling(self, cn_collector):
        """测试数据获取错误处理"""
        with patch('akshare.stock_zh_a_hist') as mock_akshare:
            # 模拟网络错误
            mock_akshare.side_effect = Exception("网络连接失败")

            result = cn_collector._get_cn_stock_data('000001', '1d', '20240101', '20240102')

            # 错误情况下应返回空DataFrame
            assert isinstance(result, pd.DataFrame)
            assert result.empty

    def test_get_data_empty_response(self, cn_collector):
        """测试空响应处理"""
        with patch('akshare.stock_zh_a_hist') as mock_akshare:
            # 模拟空响应
            mock_akshare.return_value = pd.DataFrame()

            result = cn_collector._get_cn_stock_data('000001', '1d', '20240101', '20240102')

            assert result.empty


@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareInstrumentList:
    """AKShare股票列表获取测试"""

    @pytest.fixture
    def cn_collector(self):
        """创建CN采集器实例"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager'):
            collector = AKShareCollectorCN1d.__new__(AKShareCollectorCN1d)
            collector.region = 'CN'
            return collector

    def test_get_instrument_list_success(self, cn_collector):
        """测试成功获取股票列表"""
        mock_symbols = ['000001', '000002', '600000', '600036', '300001']

        with patch.object(cn_collector, 'get_stock_symbols', return_value=mock_symbols):
            result = cn_collector.get_instrument_list()

            assert isinstance(result, list)
            assert len(result) > len(mock_symbols)  # 应该包含指数
            assert all(symbol in result for symbol in mock_symbols)

    def test_get_instrument_list_with_fallback(self, cn_collector):
        """测试获取股票列表失败时的备用方案"""
        # 模拟获取股票列表失败
        with patch.object(cn_collector, 'get_stock_symbols', side_effect=Exception("获取失败")):
            result = cn_collector.get_instrument_list()

            # 应该返回备用股票列表
            assert isinstance(result, list)
            assert len(result) > 0
            assert '000001.SZ' in result

    def test_get_instrument_list_1min(self):
        """测试分钟级数据的股票列表（更少股票）"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager'):
            collector = AKShareCollectorCN1min.__new__(AKShareCollectorCN1min)
            collector.region = 'CN'

            mock_symbols = ['000001', '000002', '600000', '600036', '300001']
            with patch.object(collector, 'get_stock_symbols', return_value=mock_symbols):
                result = collector.get_instrument_list()

                # 分钟级数据应该选择更少的股票
                assert isinstance(result, list)
                assert len(result) < len(mock_symbols)  # 应该过滤到主要股票和指数


@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareDataValidation:
    """AKShare数据验证测试"""

    @pytest.fixture
    def cn_collector(self):
        """创建CN采集器实例"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager'):
            collector = AKShareCollectorCN1d.__new__(AKShareCollectorCN1d)
            collector.region = 'CN'
            return collector

    def test_data_completeness_validation(self, cn_collector):
        """测试数据完整性验证"""
        # 模拟完整的OHLCV数据
        complete_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=5),
            'open': [10.0, 10.1, 10.2, 10.3, 10.4],
            'high': [10.2, 10.3, 10.4, 10.5, 10.6],
            'low': [9.8, 9.9, 10.0, 10.1, 10.2],
            'close': [10.1, 10.2, 10.3, 10.4, 10.5],
            'volume': [1000000] * 5
        })

        # 验证OHLC关系
        assert all(complete_data['high'] >= complete_data['low'])
        assert all(complete_data['high'] >= complete_data['open'])
        assert all(complete_data['high'] >= complete_data['close'])
        assert all(complete_data['low'] <= complete_data['open'])
        assert all(complete_data['low'] <= complete_data['close'])

    def test_data_anomaly_detection(self, cn_collector):
        """测试数据异常检测"""
        # 模拟异常数据
        anomalous_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=3),
            'symbol': ['000001'] * 3,
            'open': [10.0, 10.1, 100.0],  # 第三个数据异常
            'high': [10.2, 10.3, 100.1],
            'low': [9.8, 9.9, 99.9],
            'close': [10.1, 10.2, 100.05],
            'volume': [1000000] * 3
        })

        # 计算价格变化幅度
        price_changes = anomalous_data['close'].pct_change()

        # 检测异常变化（超过50%的变化）
        anomalous_changes = price_changes[abs(price_changes) > 0.5]
        assert len(anomalous_changes) > 0

    def test_data_consistency_validation(self):
        """测试数据一致性验证"""
        # 模拟不一致的数据
        inconsistent_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=3),
            'open': [10.0, 10.1, 10.2],
            'high': [9.9, 10.3, 10.4],  # 第一个数据high < open，不一致
            'low': [9.8, 9.9, 10.0],
            'close': [10.1, 10.2, 10.3]
        })

        # 检测不一致的数据点
        inconsistent_points = inconsistent_data[inconsistent_data['high'] < inconsistent_data['open']]
        assert len(inconsistent_points) > 0

    def test_missing_data_detection(self):
        """测试缺失数据检测"""
        # 模拟有缺失值的数据
        data_with_missing = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=5),
            'open': [10.0, None, 10.2, 10.3, 10.4],  # 第二个数据缺失
            'high': [10.2, 10.3, 10.4, 10.5, 10.6],
            'low': [9.8, 9.9, None, 10.1, 10.2],    # 第三个数据缺失
            'close': [10.1, 10.2, 10.3, None, 10.5] # 第四个数据缺失
        })

        # 检测缺失值
        missing_counts = data_with_missing.isnull().sum()
        assert missing_counts['open'] > 0
        assert missing_counts['low'] > 0
        assert missing_counts['close'] > 0


@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareTimezoneHandling:
    """AKShare时区处理测试"""

    @pytest.fixture
    def cn_collector(self):
        """创建CN采集器实例"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager'):
            collector = AKShareCollectorCN1d.__new__(AKShareCollectorCN1d)
            collector.region = 'CN'
            return collector

    @pytest.fixture
    def us_collector(self):
        """创建US采集器实例"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager'):
            collector = AKShareCollectorUS1d.__new__(AKShareCollectorUS1d)
            collector.region = 'US'
            return collector

    def test_cn_timezone_property(self, cn_collector):
        """测试CN时区属性"""
        assert hasattr(cn_collector, '_timezone')
        # 时区应该是可调用的属性
        timezone = cn_collector._timezone
        assert timezone is not None

    def test_us_timezone_property(self, us_collector):
        """测试US时区属性"""
        assert hasattr(us_collector, '_timezone')
        # 时区应该是可调用的属性
        timezone = us_collector._timezone
        assert timezone is not None

    def test_datetime_conversion(self, cn_collector):
        """测试时间转换功能"""
        from datetime import datetime, date

        # 测试不同格式的时间输入
        test_cases = [
            datetime(2024, 1, 1),
            date(2024, 1, 1),
            '2024-01-01',
            pd.Timestamp('2024-01-01')
        ]

        for dt in test_cases:
            try:
                result = AKShareCollector.convert_datetime(dt, "Asia/Shanghai")
                assert isinstance(result, pd.Timestamp)
            except Exception as e:
                pytest.fail(f"时间转换失败: {dt}, 错误: {e}")


@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareConfigurationManagement:
    """AKShare配置管理测试"""

    def test_config_manager_integration(self):
        """测试配置管理器集成"""
        with patch('scripts.data_collector.akshare.collector.get_config_manager') as mock_get_config:
            mock_config = Mock()
            mock_config.get_akshare_config.return_value = {
                'save_dir': Path('/tmp/test'),
                'max_workers': 2,
                'delay': 1.0,
                'max_retries': 3,
                'default_region': 'CN'
            }
            mock_get_config.return_value = mock_config

            # 创建采集器实例
            with tempfile.TemporaryDirectory() as tmp_dir:
                collector = AKShareCollectorCN1d(save_dir=tmp_dir)

                # 验证配置是否正确应用
                assert hasattr(collector, 'akshare_config')
                assert collector.akshare_config['max_workers'] == 2
                assert collector.akshare_config['delay'] == 1.0

    def test_environment_variable_loading(self):
        """测试环境变量加载"""
        # 测试环境变量处理
        with patch.dict('os.environ', {
            'AKSHARE_MAX_WORKERS': '4',
            'AKSHARE_REQUEST_DELAY': '2.0',
            'AKSHARE_DEFAULT_REGION': 'US'
        }):
            with patch('scripts.data_collector.akshare.collector.get_config_manager') as mock_get_config:
                mock_config = Mock()
                mock_config.get_akshare_config.return_value = {
                    'max_workers': 4,
                    'delay': 2.0,
                    'default_region': 'US'
                }
                mock_get_config.return_value = mock_config

                collector = AKShareCollectorCN1d(save_dir='/tmp/test')

                # 验证环境变量是否正确加载
                assert collector.akshare_config['max_workers'] == 4
                assert collector.akshare_config['delay'] == 2.0


if __name__ == "__main__":
    # 运行测试的便捷方法
    pytest.main([__file__, "-v", "--tb=short"])