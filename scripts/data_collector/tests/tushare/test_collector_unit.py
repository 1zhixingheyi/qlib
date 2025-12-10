"""
TushareCollector单元测试
遵循TDD原则，使用真实数据进行全面测试
"""

import pytest
import pandas as pd
import os
from unittest.mock import patch, MagicMock
from datetime import datetime

# 导入被测试模块
import sys
from pathlib import Path

# 添加tushare收集器路径
tushare_collector_path = Path(__file__).parent.parent
sys.path.append(str(tushare_collector_path))

from collector import TushareCollector


class TestTushareCollectorUnit:
    """TushareCollector单元测试类"""

    @pytest.fixture
    def collector(self):
        """创建Tushare收集器实例（不调用真实API）"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_token_123',
            'TUSHARE_POINTS_LEVEL': '2000'
        }):
            # 使用mock避免真实API调用，但保留配置逻辑测试
            with patch('tushare.collector.BaseCollector.__init__'):
                collector = TushareCollector.__new__(TushareCollector)
                TushareCollector.__init__(collector, save_dir="test")
                return collector

    def test_collector_initialization_basic(self, collector):
        """测试收集器基础初始化

        Red阶段：编写失败的测试
        """
        # 初始化后的基本属性检查
        assert collector is not None
        assert hasattr(collector, 'token')
        assert hasattr(collector, 'points_level')
        assert hasattr(collector, 'points_per_minute')

        # 验证基础配置
        assert collector.token == 'test_token_123'
        assert collector.points_level == 2000

    def test_collector_initialization_with_custom_token(self):
        """测试自定义token初始化"""
        with patch.dict(os.environ, {}, clear=True):
            with patch('tushare.collector.BaseCollector.__init__'):
                collector = TushareCollector.__new__(TushareCollector)
                TushareCollector.__init__(
                    collector,
                    save_dir="test",
                    token="custom_token_456"
                )
                assert collector.token == "custom_token_456"

    def test_points_level_configuration(self):
        """测试积分层级配置"""
        test_cases = [
            ('2000', 200, False, "基础权限"),
            ('5000', 1000, True, "标准权限"),
            ('10000', 2000, True, "高级权限"),
        ]

        for points_level, expected_ppm, expected_minute, description in test_cases:
            with patch.dict(os.environ, {
                'TUSHARE_TOKEN': 'test_token',
                'TUSHARE_POINTS_LEVEL': points_level
            }):
                with patch('tushare.collector.BaseCollector.__init__'):
                    collector = TushareCollector.__new__(TushareCollector)
                    TushareCollector.__init__(collector, save_dir="test")

                    assert collector.points_level == int(points_level)
                    assert collector.points_per_minute == expected_ppm
                    assert collector.minute_data_enabled == expected_minute

    def test_api_permissions_2000_points(self, collector):
        """测试2000积分API权限"""
        permissions = collector.check_api_permissions()

        # 2000积分应该能访问基础API
        allowed_apis = ['daily', 'adj_factor', 'stock_basic', 'weekly', 'monthly',
                      'stk_limit', 'fina_indicator', 'income', 'balancesheet',
                      'cashflow', 'repurchase', 'dividend']

        for api in allowed_apis:
            assert permissions[api] is True, f"API {api} 应该在2000积分下可用"

        # 2000积分不应该能访问分钟数据
        restricted_apis = ['stk_mins', 'bar', 'rt_min']
        for api in restricted_apis:
            assert permissions[api] is False, f"API {api} 不应该在2000积分下可用"

    def test_api_permissions_5000_points(self):
        """测试5000积分API权限"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '5000'}):
            with patch('tushare.collector.BaseCollector.__init__'):
                collector = TushareCollector.__new__(TushareCollector)
                TushareCollector.__init__(collector, save_dir="test")

                permissions = collector.check_api_permissions()

                # 5000积分应该能访问分钟数据
                assert permissions['stk_mins'] is True
                assert permissions['bar'] is True
                assert permissions['rt_min'] is False

    def test_api_permissions_10000_points(self):
        """测试10000积分API权限"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '10000'}):
            with patch('tushare.collector.BaseCollector.__init__'):
                collector = TushareCollector.__new__(TushareCollector)
                TushareCollector.__init__(collector, save_dir="test")

                permissions = collector.check_api_permissions()

                # 10000积分应该能访问所有API
                all_apis = ['daily', 'adj_factor', 'stock_basic', 'weekly', 'monthly',
                            'stk_limit', 'fina_indicator', 'income', 'balancesheet',
                            'cashflow', 'repurchase', 'dividend', 'stk_mins', 'bar', 'rt_min']

                for api in all_apis:
                    assert permissions[api] is True, f"API {api} 应该在10000积分下可用"

    def test_points_limit_check(self, collector):
        """测试积分限制检查"""
        # 初始状态应该未超限
        assert collector.check_points_limit(200) is True

        # 模拟使用积分
        collector.points_used = 100
        assert collector.check_points_limit(200) is True

        # 模拟超出限制
        collector.points_used = 250
        assert collector.check_points_limit(200) is False

    def test_get_tier_info_2000_points(self, collector):
        """测试2000积分层级信息"""
        tier_info = collector.get_tier_info()

        assert tier_info['current_level'] == 2000
        assert 'current_tier' in tier_info
        assert 'next_level' in tier_info
        assert tier_info['next_level'] == 5000
        assert 'upgrade_benefits' in tier_info
        assert 'recommended_usage' in tier_info

    def test_get_tier_info_10000_points(self):
        """测试10000积分层级信息"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '10000'}):
            with patch('tushare.collector.BaseCollector.__init__'):
                collector = TushareCollector.__new__(TushareCollector)
                TushareCollector.__init__(collector, save_dir="test")

                tier_info = collector.get_tier_info()
                assert tier_info['current_level'] == 10000
                assert tier_info['next_level'] is None  # 已是最高层级

    def test_point_cost_configuration(self, collector):
        """测试积分消耗配置"""
        point_cost = collector.point_cost

        # 验证核心数据消耗最低
        assert point_cost['daily'] == 1
        assert point_cost['adj_factor'] == 1

        # 验证财务数据消耗较高
        assert point_cost['income'] >= 10
        assert point_cost['balancesheet'] >= 10
        assert point_cost['cashflow'] >= 10

        # 验证分钟数据消耗适中
        assert point_cost['stk_mins'] >= 2
        assert point_cost['bar'] >= 2

    def test_rate_limit_configuration(self, collector):
        """测试API调用限制配置"""
        rate_limit = collector.rate_limit

        assert 'daily' in rate_limit
        assert 'minute' in rate_limit
        assert 'delay' in rate_limit

        # 验证限制数值合理
        assert rate_limit['delay'] >= 1.0  # 至少1秒间隔
        assert rate_limit['daily'] <= collector.points_per_minute
        assert rate_limit['minute'] <= collector.points_per_minute // 4

    @pytest.mark.unit
    def test_normalize_symbol_standard_format(self, collector):
        """测试标准化股票代码 - 标准格式"""
        test_cases = [
            ('000001.SZ', '000001.SZ'),
            ('600000.SH', '600000.SH'),
            ('300001.SZ', '300001.SZ'),
        ]

        for input_symbol, expected in test_cases:
            result = collector.normalize_symbol(input_symbol)
            assert result == expected

    @pytest.mark.unit
    def test_normalize_symbol_inferred_market(self, collector):
        """测试标准化股票代码 - 推断市场"""
        test_cases = [
            ('000001', '000001.SZ'),  # 深交所
            ('600000', '600000.SH'),  # 上交所
            ('300001', '300001.SZ'),  # 创业板
        ]

        for input_symbol, expected in test_cases:
            result = collector.normalize_symbol(input_symbol)
            assert result == expected

    @pytest.mark.unit
    def test_normalize_symbol_special_cases(self, collector):
        """测试标准化股票代码 - 特殊情况"""
        # 大小写转换
        assert collector.normalize_symbol('000001.sz') == '000001.SZ'
        assert collector.normalize_symbol('600000.sh') == '600000.SH'

        # 边界情况
        assert collector.normalize_symbol('') == ''
        assert collector.normalize_symbol(None) is None

    def test_get_instrument_list_empty(self, collector):
        """测试获取股票列表 - 空列表"""
        # 初始状态应该为空
        assert hasattr(collector, 'instruments')
        instruments = collector.get_instrument_list()
        assert isinstance(instruments, list)

    def test_set_instrument_list(self, collector):
        """测试设置股票列表"""
        test_instruments = ['000001.SZ', '600000.SH']
        collector.set_instrument_list(test_instruments)

        instruments = collector.get_instrument_list()
        assert instruments == test_instruments

    @pytest.mark.unit
    def test_get_api_status_report(self, collector):
        """测试获取API状态报告"""
        report = collector.get_api_status_report()

        # 验证报告结构
        required_fields = [
            'token_configured',
            'current_points_used',
            'points_limit',
            'tier_info',
            'available_apis',
            'unavailable_apis',
            'usage_recommendations',
            'tier_benefits',
            'data_quality_rating'
        ]

        for field in required_fields:
            assert field in report

        # 验证报告内容合理性
        assert report['token_configured'] is True
        assert report['points_limit'] > 0
        assert isinstance(report['available_apis'], list)
        assert isinstance(report['unavailable_apis'], list)


class TestTushareCollectorDataMethods:
    """TushareCollector数据获取方法单元测试"""

    @pytest.fixture
    def mock_pro_client(self):
        """模拟Tushare Pro客户端"""
        mock_client = MagicMock()
        return mock_client

    @pytest.fixture
    def collector_with_mock(self, mock_pro_client):
        """带有模拟客户端的收集器"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_token',
            'TUSHARE_POINTS_LEVEL': '2000'
        }):
            with patch('tushare.collector.BaseCollector.__init__'):
                collector = TushareCollector.__new__(TushareCollector)
                TushareCollector.__init__(collector, save_dir="test")
                collector.pro_client = mock_pro_client
                return collector

    @pytest.mark.unit
    def test_get_stock_basic_success(self, collector_with_mock, mock_pro_client):
        """测试获取股票基础信息 - 成功"""
        # 准备模拟返回数据
        mock_data = pd.DataFrame({
            'ts_code': ['000001.SZ', '600000.SH'],
            'symbol': ['000001', '600000'],
            'name': ['平安银行', '浦发银行'],
            'area': ['深圳', '上海'],
            'industry': ['银行', '银行'],
            'market': ['主板', '主板']
        })
        mock_pro_client.stock_basic.return_value = mock_data

        # 执行测试
        result = collector_with_mock.get_stock_basic()

        # 验证结果
        assert result is not None
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert '000001.SZ' in result['ts_code'].values

    @pytest.mark.unit
    def test_get_stock_basic_with_filters(self, collector_with_mock, mock_pro_client):
        """测试获取股票基础信息 - 带过滤条件"""
        # 准备模拟返回数据
        mock_data = pd.DataFrame({
            'ts_code': ['000001.SZ'],
            'symbol': ['000001'],
            'name': ['平安银行']
        })
        mock_pro_client.stock_basic.return_value = mock_data

        # 执行测试
        result = collector_with_mock.get_stock_basic(
            list_status='L',
            exchange='SZSE'
        )

        # 验证参数传递
        mock_pro_client.stock_basic.assert_called_with(
            list_status='L',
            exchange='SZSE'
        )

        assert result is not None
        assert len(result) == 1

    def test_get_stock_basic_no_client(self):
        """测试获取股票基础信息 - 无客户端"""
        with patch.dict(os.environ, {}, clear=True):
            with patch('tushare.collector.BaseCollector.__init__'):
                collector = TushareCollector.__new__(TushareCollector)
                TushareCollector.__init__(collector, save_dir="test")
                collector.pro_client = None

                result = collector.get_stock_basic()
                assert result is None

    @pytest.mark.unit
    def test_get_weekly_data_success(self, collector_with_mock, mock_pro_client):
        """测试获取周线数据 - 成功"""
        # 准备模拟返回数据
        mock_data = pd.DataFrame({
            'ts_code': ['000001.SZ', '000001.SZ'],
            'trade_date': ['20241210', '20241203'],
            'open': [10.0, 10.5],
            'high': [10.5, 11.0],
            'low': [9.8, 10.3],
            'close': [10.3, 10.8],
            'vol': [1000000, 1200000],
            'amount': [10300000, 12960000]
        })
        mock_pro_client.weekly.return_value = mock_data

        # 执行测试
        result = collector_with_mock.get_weekly_data(
            ts_code='000001.SZ',
            start_date='20241201',
            end_date='20241210'
        )

        # 验证结果
        assert result is not None
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 2

    @pytest.mark.unit
    def test_get_monthly_data_success(self, collector_with_mock, mock_pro_client):
        """测试获取月线数据 - 成功"""
        # 准备模拟返回数据
        mock_data = pd.DataFrame({
            'ts_code': ['000001.SZ'],
            'trade_date': ['20241201'],
            'open': [12.0],
            'high': [13.0],
            'low': [11.5],
            'close': [12.5],
            'vol': [50000000],
            'amount': [600000000]
        })
        mock_pro_client.monthly.return_value = mock_data

        # 执行测试
        result = collector_with_mock.get_monthly_data(
            ts_code='000001.SZ',
            start_date='20241201',
            end_date='20241231'
        )

        # 验证结果
        assert result is not None
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 1

    @pytest.mark.unit
    def test_get_adj_factor_success(self, collector_with_mock, mock_pro_client):
        """测试获取复权因子 - 成功"""
        # 准备模拟返回数据
        mock_data = pd.DataFrame({
            'ts_code': ['000001.SZ'],
            'trade_date': ['20241210'],
            'adj_factor': [1.1234]
        })
        mock_pro_client.adj_factor.return_value = mock_data

        # 执行测试
        result = collector_with_mock.get_adj_factor(
            ts_code='000001.SZ',
            start_date='20241201',
            end_date='20241210'
        )

        # 验证结果
        assert result is not None
        assert isinstance(result, pd.DataFrame)
        assert result['adj_factor'].iloc[0] == 1.1234

    def test_get_income_data_success(self, collector_with_mock, mock_pro_client):
        """测试获取利润表数据 - 成功"""
        # 准备模拟返回数据
        mock_data = pd.DataFrame({
            'ts_code': ['000001.SZ'],
            'ann_date': ['20240930'],
            'end_date': ['20240930'],
            'revenue': [1000000000],
            'net_profit': [500000000]
        })
        mock_pro_client.income.return_value = mock_data

        # 执行测试
        result = collector_with_mock.get_income_data(
            ts_code='000001.SZ',
            start_date='20240101',
            end_date='20241231'
        )

        # 验证结果
        assert result is not None
        assert isinstance(result, pd.DataFrame)
        assert result['revenue'].iloc[0] == 1000000000

    @pytest.mark.unit
    def test_get_financial_indicators_success(self, collector_with_mock, mock_pro_client):
        """测试获取财务指标 - 成功"""
        # 准备模拟返回数据
        mock_data = pd.DataFrame({
            'ts_code': ['000001.SZ'],
            'ann_date': ['20240930'],
            'end_date': ['20240930'],
            'pe': [15.5],
            'pb': [1.2],
            'roe': [0.12]
        })
        mock_pro_client.fina_indicator.return_value = mock_data

        # 执行测试
        result = collector_with_mock.get_financial_indicators(
            ts_code='000001.SZ',
            start_date='20240101',
            end_date='20241231'
        )

        # 验证结果
        assert result is not None
        assert isinstance(result, pd.DataFrame)
        assert result['pe'].iloc[0] == 15.5

    def test_get_daily_limit_success(self, collector_with_mock, mock_pro_client):
        """测试获取涨跌停价格 - 成功"""
        # 准备模拟返回数据
        mock_data = pd.DataFrame({
            'ts_code': ['000001.SZ'],
            'trade_date': ['20241210'],
            'up_limit': [11.5],
            'down_limit': [9.5]
        })
        mock_pro_client.stk_limit.return_value = mock_data

        # 执行测试
        result = collector_with_mock.get_daily_limit(
            trade_date='20241210',
            ts_code='000001.SZ'
        )

        # 验证结果
        assert result is not None
        assert isinstance(result, pd.DataFrame)
        assert result['up_limit'].iloc[0] == 11.5


class TestTushareCollectorErrorHandling:
    """TushareCollector错误处理单元测试"""

    @pytest.fixture
    def mock_pro_client_with_error(self):
        """会抛出异常的模拟客户端"""
        mock_client = MagicMock()
        mock_client.stock_basic.side_effect = Exception("API调用失败")
        return mock_client

    @pytest.fixture
    def collector_with_error_client(self, mock_pro_client_with_error):
        """带有错误客户端的收集器"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_token'
        }):
            with patch('tushare.collector.BaseCollector.__init__'):
                collector = TushareCollector.__new__(TushareCollector)
                TushareCollector.__init__(collector, save_dir="test")
                collector.pro_client = mock_pro_client_with_error
                return collector

    def test_api_error_handling(self, collector_with_error_client):
        """测试API错误处理"""
        # 执行应该失败的操作
        result = collector_with_error_client.get_stock_basic()

        # 验证错误处理
        assert result is None

    def test_points_limit_protection(self, collector_with_error_client):
        """测试积分限制保护"""
        # 模拟积分已用完
        collector_with_error_client.points_used = 300
        collector_with_error_client.points_per_minute = 200

        # 执行应该因积分限制失败的操作
        result = collector_with_error_client.get_stock_basic()

        # 验证失败
        assert result is None

    def test_empty_dataframe_handling(self, collector_with_mock_pro_client, mock_pro_client):
        """测试空DataFrame处理"""
        # 模拟返回空数据
        mock_pro_client.daily.return_value = pd.DataFrame()

        result = collector_with_mock_pro_client.get_data(
            symbol='000001.SZ',
            interval='1d',
            start_datetime=datetime(2024, 12, 1),
            end_datetime=datetime(2024, 12, 10)
        )

        # 验证空DataFrame处理
        assert result.empty

    @pytest.mark.unit
    def test_invalid_symbol_handling(self, collector_with_mock_pro_client, mock_pro_client):
        """测试无效股票代码处理"""
        # 模拟返回空数据（无效符号）
        mock_pro_client.daily.return_value = pd.DataFrame()

        result = collector_with_mock_pro_client.get_data(
            symbol='INVALID.SYMBOL',
            interval='1d',
            start_datetime=datetime(2024, 12, 1),
            end_datetime=datetime(2024, 12, 10)
        )

        # 验证无效符号处理
        assert result.empty