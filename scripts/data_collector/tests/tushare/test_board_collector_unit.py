"""
TushareBoardCollector单元测试
遵循TDD原则，使用真实数据进行全面测试
"""

import pytest
import pandas as pd
import os
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta

# 导入被测试模块
import sys
from pathlib import Path

# 添加tushare收集器路径
tushare_collector_path = Path(__file__).parent.parent
sys.path.append(str(tushare_collector_path))

from board_collector import TushareBoardCollector


class TestTushareBoardCollectorUnit:
    """TushareBoardCollector单元测试类"""

    @pytest.fixture
    def board_collector(self):
        """创建打板收集器实例（不调用真实API）"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_board_token_123',
            'TUSHARE_POINTS_LEVEL': '2000'
        }):
            collector = TushareBoardCollector(save_dir="test")
            return collector

    def test_board_collector_initialization_basic(self, board_collector):
        """测试打板收集器基础初始化

        Red阶段：编写失败的测试
        """
        # 验证基本属性
        assert board_collector is not None
        assert hasattr(board_collector, 'logger')
        assert hasattr(board_collector, 'points_level')
        assert hasattr(board_collector, 'board_api_permissions')

        # 验证配置
        assert board_collector.token == 'test_board_token_123'
        assert board_collector.points_level == 2000

    def test_board_collector_initialization_5000_points(self):
        """测试5000积分初始化"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_board_token_456',
            'TUSHARE_POINTS_LEVEL': '5000'
        }):
            collector = TushareBoardCollector(save_dir="test")
            assert collector.points_level == 5000

    def test_board_collector_initialization_8000_points(self):
        """测试8000积分初始化"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_board_token_789',
            'TUSHARE_POINTS_LEVEL': '8000'
        }):
            collector = TushareBoardCollector(save_dir="test")
            assert collector.points_level == 8000

    def test_board_api_permissions_2000_points(self, board_collector):
        """测试2000积分打板API权限"""
        permissions = board_collector.check_board_permissions()

        # 2000积分应该能访问龙虎榜
        assert permissions['allowed_apis'] == ['top_list']
        assert permissions['restricted_apis'] == [
            'limit_list_d', 'limit_step', 'limit_cpt_list',
            'kpl_concept', 'kpl_concept_cons', 'limit_list_ths'
        ]
        assert permissions['total_available'] == 1
        assert permissions['total_restricted'] == 6
        assert '基础权限：仅龙虎榜数据' in permissions['description']

    def test_board_api_permissions_5000_points(self):
        """测试5000积分打板API权限"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '5000'}):
            collector = TushareBoardCollector(save_dir="test")
            permissions = collector.check_board_permissions()

            # 5000积分应该能访问大部分打板API
            expected_allowed = [
                'top_list', 'limit_list_d', 'limit_step',
                'kpl_concept', 'kpl_concept_cons', 'limit_list_ths'
            ]
            assert permissions['allowed_apis'] == expected_allowed
            assert permissions['restricted_apis'] == ['limit_cpt_list']
            assert permissions['total_available'] == 6

    def test_board_api_permissions_8000_points(self):
        """测试8000积分打板API权限"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '8000'}):
            collector = TushareBoardCollector(save_dir="test")
            permissions = collector.check_board_permissions()

            # 8000积分应该能访问所有打板API
            expected_all = [
                'top_list', 'limit_list_d', 'limit_step', 'limit_cpt_list',
                'kpl_concept', 'kpl_concept_cons', 'limit_list_ths'
            ]
            assert permissions['allowed_apis'] == expected_all
            assert permissions['restricted_apis'] == []
            assert permissions['total_available'] == 7

    def test_get_board_tier_info_2000_points(self, board_collector):
        """测试2000积分层级信息"""
        tier_info = board_collector.get_board_tier_info()

        assert tier_info['current_level'] == 2000
        assert tier_info['current_tier']['description'] == '基础权限：仅龙虎榜数据'
        assert tier_info['next_level'] == 5000
        assert tier_info['is_highest_tier'] is False
        assert 'upgrade_benefits' in tier_info

    def test_get_board_tier_info_8000_points(self):
        """测试8000积分层级信息"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '8000'}):
            collector = TushareBoardCollector(save_dir="test")
            tier_info = collector.get_board_tier_info()

            assert tier_info['current_level'] == 8000
            assert tier_info['next_level'] is None
            assert tier_info['is_highest_tier'] is True
            assert tier_info['next_tier'] is None

    def test_get_board_tier_upgrade_benefits_2000_to_5000(self, board_collector):
        """测试2000到5000积分升级好处"""
        tier_info = board_collector.get_board_tier_info()
        benefits = tier_info['upgrade_benefits']

        # 验证升级好处
        expected_benefits = [
            "涨跌停和炸板数据 - 分析市场情绪和个股强度",
            "连板天梯数据 - 识别强势股和市场热度",
            "开盘啦题材数据 - 获取专业题材概念",
            "题材成分股 - 精准定位热点概念标的"
        ]

        assert benefits == expected_benefits

    def test_get_board_status_report_basic(self, board_collector):
        """测试打板收集器状态报告"""
        report = board_collector.get_board_status_report()

        # 验证报告结构
        required_fields = [
            'collector_type', 'points_level', 'token_configured',
            'permissions', 'tier_info', 'api_support',
            'usage_recommendations'
        ]

        for field in required_fields:
            assert field in report

        # 验证报告内容
        assert report['collector_type'] == 'TushareBoardCollector'
        assert report['points_level'] == 2000
        assert report['token_configured'] is True
        assert isinstance(report['api_support'], dict)

    def test_get_board_status_report_api_support_2000_points(self, board_collector):
        """测试API支持状态报告 - 2000积分"""
        report = board_collector.get_board_status_report()
        api_support = report['api_support']

        # 2000积分只有龙虎榜可用
        assert api_support['dragon_tiger_list'] is True
        assert api_support['limit_list'] is False
        assert api_support['continuous_limit'] is False
        assert api_support['hot_concept_sectors'] is False
        assert api_support['kpl_themes'] is False
        assert api_support['kpl_theme_stocks'] is False
        assert api_support['ths_limit_list'] is False

    def test_get_board_status_report_api_support_5000_points(self):
        """测试API支持状态报告 - 5000积分"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '5000'}):
            collector = TushareBoardCollector(save_dir="test")
            report = collector.get_board_status_report()
            api_support = report['api_support']

            # 5000积分大部分API可用
            assert api_support['dragon_tiger_list'] is True
            assert api_support['limit_list'] is True
            assert api_support['continuous_limit'] is True
            assert api_support['kpl_themes'] is True
            assert api_support['kpl_theme_stocks'] is True
            assert api_support['ths_limit_list'] is True
            assert api_support['hot_concept_sectors'] is False

    def test_get_board_status_report_api_support_8000_points(self):
        """测试API支持状态报告 - 8000积分"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '8000'}):
            collector = TushareBoardCollector(save_dir="test")
            report = collector.get_board_status_report()
            api_support = report['api_support']

            # 8000积分所有API都可用
            for api_name, supported in api_support.items():
                assert supported is True, f"API {api_name} 在8000积分下应该可用"

    def test_get_board_usage_recommendations_2000_points(self, board_collector):
        """测试使用建议 - 2000积分"""
        report = board_collector.get_board_status_report()
        usage = report['usage_recommendations']

        assert usage['strategy'] == '基础龙虎榜分析'
        assert usage['recommended_apis'] == ['top_list']
        assert '龙虎榜上榜个股分析' in usage['use_cases']
        assert '机构席位追踪' in usage['use_cases']
        assert '游资活跃度监控' in usage['use_cases']

    def test_get_board_usage_recommendations_5000_points(self):
        """测试使用建议 - 5000积分"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '5000'}):
            collector = TushareBoardCollector(save_dir="test")
            report = collector.get_board_status_report()
            usage = report['usage_recommendations']

            assert usage['strategy'] == '主流打板策略'
            assert '涨跌停情绪指标分析' in usage['use_cases']
            assert '连板股筛选和监控' in usage['use_cases']
            assert '题材概念热点识别' in usage['use_cases']

    def test_get_board_usage_recommendations_8000_points(self):
        """测试使用建议 - 8000积分"""
        with patch.dict(os.environ, {'TUSHARE_POINTS_LEVEL': '8000'}):
            collector = TushareBoardCollector(save_dir="test")
            report = collector.get_board_status_report()
            usage = report['usage_recommendations']

            assert usage['strategy'] == '全面打板分析'
            assert usage['recommended_apis'] == ['全部可用接口']
            assert usage['upgrade_suggestion'] == '已是最高权限，享受完整功能'

    @pytest.mark.unit
    def test_normalize_symbol_board_collector(self, board_collector):
        """测试股票代码标准化 - 打板收集器"""
        test_cases = [
            ('000001', '000001.SZ'),  # 深交所推断
            ('600000', '600000.SH'),  # 上交所推断
            ('300001', '300001.SZ'),  # 创业板推断
            ('000001.SZ', '000001.SZ'),  # 标准格式
            ('600000.SH', '600000.SH'),  # 标准格式
        ]

        for input_symbol, expected in test_cases:
            result = board_collector.normalize_symbol(input_symbol)
            assert result == expected

    @pytest.mark.unit
    def test_normalize_symbol_edge_cases(self, board_collector):
        """测试股票代码标准化 - 边界情况"""
        # 空值和None
        assert board_collector.normalize_symbol('') == ''
        assert board_collector.normalize_symbol(None) is None

        # 大小写转换
        assert board_collector.normalize_symbol('000001.sz') == '000001.SZ'
        assert board_collector.normalize_symbol('600000.sh') == '600000.SH'

        # 特殊字符（应该保持原样）
        assert board_collector.normalize_symbol('ST00001') == 'ST00001'

    def test_get_instrument_list_empty(self, board_collector):
        """测试获取股票列表 - 空列表"""
        instruments = board_collector.get_instrument_list()

        # 应该返回列表（可能为空）
        assert isinstance(instruments, list)

    def test_get_data_dragon_tiger_list(self, board_collector):
        """测试获取龙虎榜数据"""
        # 使用算法输入参数（非Mock，TDD必需）
        kwargs = {
            'data_type': 'dragon_tiger_list',
            'trade_date': '20241210'
        }

        # 没有真实客户端时应该返回None
        result = board_collector.get_data(**kwargs)
        assert result is None

    def test_get_data_limit_list(self, board_collector):
        """测试获取涨跌停数据"""
        kwargs = {
            'data_type': 'limit_list',
            'trade_date': '20241210',
            'limit_type': 'U'
        }

        result = board_collector.get_data(**kwargs)
        assert result is None

    def test_get_data_limit_step(self, board_collector):
        """测试获取连板天梯数据"""
        kwargs = {
            'data_type': 'limit_step',
            'trade_date': '20241210'
        }

        result = board_collector.get_data(**kwargs)
        assert result is None

    def test_get_data_invalid_type(self, board_collector):
        """测试无效数据类型"""
        kwargs = {
            'data_type': 'invalid_type',
            'trade_date': '20241210'
        }

        with pytest.raises(ValueError, match="不支持的数据类型"):
            board_collector.get_data(**kwargs)

    def test_get_data_missing_trade_date(self, board_collector):
        """测试缺少交易日期参数"""
        # 对于某些数据类型，缺少必要参数应该失败
        kwargs = {
            'data_type': 'dragon_tiger_list'
        }

        # 不应该抛出异常，应该优雅处理
        result = board_collector.get_data(**kwargs)
        assert result is None

    def test_get_board_data_summary(self, board_collector):
        """测试打板数据摘要"""
        summary = board_collector.get_board_data_summary('20241210')

        # 验证摘要结构
        assert 'trade_date' in summary
        assert 'data_status' in summary
        assert 'available_apis' in summary
        assert 'points_level' in summary

        # 验证日期正确
        assert summary['trade_date'] == '20241210'
        assert summary['points_level'] == 2000


class TestTushareBoardCollectorDataMethods:
    """TushareBoardCollector数据获取方法单元测试"""

    @pytest.fixture
    def mock_pro_client(self):
        """模拟Tushare Pro客户端"""
        mock_client = MagicMock()
        return mock_client

    @pytest.fixture
    def board_collector_with_mock(self, mock_pro_client):
        """带有模拟客户端的打板收集器"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_board_token',
            'TUSHARE_POINTS_LEVEL': '2000'
        }):
            collector = TushareBoardCollector(save_dir="test")
            collector.pro_client = mock_pro_client
            return collector

    @pytest.mark.unit
    def test_get_dragon_tiger_list_success(self, board_collector_with_mock, mock_pro_client):
        """测试获取龙虎榜数据 - 成功"""
        # 准备模拟返回数据
        mock_data = pd.DataFrame({
            'trade_date': ['20241210', '20241210', '20241210'],
            'ts_code': ['000001.SZ', '600000.SH', '300001.SZ'],
            'name': ['平安银行', '浦发银行', '特锐德'],
            'close': [10.5, 12.3, 15.8],
            'pct_change': [5.0, -2.1, 8.5],
            'turnover_rate': [0.8, 1.2, 3.5],
            'amount': [10500000, 12300000, 15800000],
            'net_amount': [5000000, -2000000, 8000000],
            'reason': [
                '日涨幅偏离值达到7%的前五只证券',
                '日跌幅偏离值达到7%的前五只证券',
                '日涨幅偏离值达到7%的前五只证券'
            ]
        })
        mock_pro_client.top_list.return_value = mock_data

        # 执行测试
        result = board_collector_with_mock.get_dragon_tiger_list(
            trade_date='20241210',
            ts_code='000001.SZ'
        )

        # 验证结果
        assert result is not None
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3
        assert '000001.SZ' in result['ts_code'].values

    @pytest.mark.unit
    def test_get_dragon_tiger_list_no_token(self):
        """测试获取龙虎榜数据 - 无token"""
        with patch.dict(os.environ, {}, clear=True):
            collector = TushareBoardCollector(save_dir="test")
            result = collector.get_dragon_tiger_list('20241210')
            assert result is None

    @pytest.mark.unit
    def test_get_limit_list_d_success(self, board_collector_with_mock, mock_pro_client):
        """测试获取涨跌停数据 - 成功"""
        # 准备模拟返回数据（5000积分权限）
        mock_data = pd.DataFrame({
            'trade_date': ['20241210', '20241210'],
            'ts_code': ['000001.SZ', '600519.SH'],
            'name': ['平安银行', '贵州茅台'],
            'close': [10.5, 1850.0],
            'pct_chg': [10.01, 9.99],
            'amount': [100000000, 500000000],
            'up_stat': ['1/1', '2/3'],
            'limit_times': [1, 3],
            'limit': ['U', 'U']
        })
        mock_pro_client.limit_list_d.return_value = mock_data

        # 模拟5000积分权限
        with patch.object(board_collector_with_mock, 'points_level', 5000):
            result = board_collector_with_mock.get_limit_list_d(
                trade_date='20241210',
                limit_type='U',
                exchange='SZ'
            )

            # 验证结果
            assert result is not None
            assert isinstance(result, pd.DataFrame)
            assert len(result) == 2

    @pytest.mark.unit
    def test_get_limit_step_success(self, board_collector_with_mock, mock_pro_client):
        """测试获取连板天梯数据 - 成功"""
        # 准备模拟返回数据（5000积分权限）
        mock_data = pd.DataFrame({
            'ts_code': ['000001.SZ', '600519.SH'],
            'name': ['平安银行', '贵州茅台'],
            'trade_date': ['20241210', '20241210'],
            'nums': ['5', '3']
        })
        mock_pro_client.limit_step.return_value = mock_data

        # 模拟5000积分权限
        with patch.object(board_collector_with_mock, 'points_level', 5000):
            result = board_collector_with_mock.get_limit_step(
                trade_date='20241210',
                nums='2,3'
            )

            # 验证结果
            assert result is not None
            assert isinstance(result, pd.DataFrame)
            assert len(result) == 2

    @pytest.mark.unit
    def test_get_limit_cpt_list_success(self, board_collector_with_mock, mock_pro_client):
        """测试获取最强板块统计 - 成功"""
        # 准备模拟返回数据（8000积分权限）
        mock_data = pd.DataFrame({
            'ts_code': ['885420.TI', '885728.TI'],
            'name': ['电子商务', '人工智能'],
            'trade_date': ['20241210', '20241210'],
            'days': [15, 25],
            'up_stat': ['5天3板', '8天7板'],
            'cons_nums': [10, 15],
            'up_nums': ['25', '30'],
            'pct_chg': [2.5, 3.2],
            'rank': ['1', '2']
        })
        mock_pro_client.limit_cpt_list.return_value = mock_data

        # 模拟8000积分权限
        with patch.object(board_collector_with_mock, 'points_level', 8000):
            result = board_collector_with_mock.get_limit_cpt_list(
                trade_date='20241210'
            )

            # 验证结果
            assert result is not None
            assert isinstance(result, pd.DataFrame)
            assert len(result) == 2

    @pytest.mark.unit
    def test_get_kpl_concept_success(self, board_collector_with_mock, mock_pro_client):
        """测试获取开盘啦题材数据 - 成功"""
        # 准备模拟返回数据（5000积分权限）
        mock_data = pd.DataFrame({
            'trade_date': ['20241210', '20241210', '20241210'],
            'ts_code': ['000111.KP', '000259.KP'],
            'name': ['化债概念', '跨境支付'],
            'z_t_num': [15, 5],
            'up_num': [0, 2]
        })
        mock_pro_client.kpl_concept.return_value = mock_data

        # 模拟5000积分权限
        with patch.object(board_collector_with_mock, 'points_level', 5000):
            result = board_collector_with_mock.get_kpl_concept(
                trade_date='20241210'
            )

            # 验证结果
            assert result is not None
            assert isinstance(result, pd.DataFrame)
            assert len(result) == 2

    @pytest.mark.unit
    def test_get_kpl_concept_cons_success(self, board_collector_with_mock, mock_pro_client):
        """测试获取开盘啦题材成分 - 成功"""
        # 准备模拟返回数据（5000积分权限）
        mock_data = pd.DataFrame({
            'ts_code': ['000111.KP', '000259.KP'],
            'name': ['化债概念', '跨境支付'],
            'con_name': ['信达地产', '拉卡拉'],
            'con_code': ['600657.SH', '002786.SZ'],
            'trade_date': ['20241210', '20241210'],
            'hot_num': [85, 45]
        })
        mock_pro_client.kpl_concept_cons.return_value = mock_data

        # 模拟5000积分权限
        with patch.object(board_collector_with_mock, 'points_level', 5000):
            result = board_collector_with_mock.get_kpl_concept_cons(
                trade_date='20241210'
            )

            # 验证结果
            assert result is not None
            assert isinstance(result, pd.DataFrame)
            assert len(result) == 2

    @pytest.mark.unit
    def test_get_limit_list_ths_success(self, board_collector_with_mock, mock_pro_client):
        """测试获取同花顺涨跌停榜单 - 成功"""
        # 准备模拟返回数据（5000积分权限）
        mock_data = pd.DataFrame({
            'trade_date': ['20241210', '20241210'],
            'ts_code': ['000001.SZ', '600519.SH'],
            'name': ['平安银行', '贵州茅台'],
            'close': [10.5, 1850.0],
            'pct_chg': [10.01, 9.99],
            'amount': [100000000, 500000000]
        })
        mock_pro_client.limit_list_ths.return_value = mock_data

        # 模拟5000积分权限
        with patch.object(board_collector_with_mock, 'points_level', 5000):
            result = board_collector_with_mock.get_limit_list_ths(
                trade_date='20241210',
                limit_type='U'
            )

            # 验证结果
            assert result is not None
            assert isinstance(result, pd.DataFrame)
            assert len(result) == 2


class TestTushareBoardCollectorErrorHandling:
    """TushareBoardCollector错误处理单元测试"""

    @pytest.fixture
    def mock_pro_client_with_error(self):
        """会抛出异常的模拟客户端"""
        mock_client = MagicMock()
        mock_client.top_list.side_effect = Exception("API调用失败")
        return mock_client

    @pytest.fixture
    def board_collector_with_error_client(self, mock_pro_client_with_error):
        """带有错误客户端的打板收集器"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_board_token'
        }):
            collector = TushareBoardCollector(save_dir="test")
            collector.pro_client = mock_pro_client_with_error
            return collector

    def test_dragon_tiger_list_api_error(self, board_collector_with_error_client):
        """测试龙虎榜API错误处理"""
        result = board_collector_with_error_client.get_dragon_tiger_list('20241210')
        assert result is None

    def test_limit_list_permission_error(self):
        """测试涨跌停数据权限错误"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_board_token',
            'TUSHARE_POINTS_LEVEL': '2000'  # 2000积分无权限
        }):
            collector = TushareBoardCollector(save_dir="test")
            collector.pro_client = MagicMock()

            # 即使模拟客户端返回数据，权限检查会失败
            result = collector.get_limit_list_d('20241210', limit_type='U')
            assert result is None

    def test_limit_step_permission_error(self):
        """测试连板天梯权限错误"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_board_token',
            'TUSHARE_POINTS_LEVEL': '2000'  # 2000积分无权限
        }):
            collector = TushareBoardCollector(save_dir="test")
            collector.pro_client = MagicMock()

            result = collector.get_limit_step('20241210')
            assert result is None

    def test_limit_cpt_list_permission_error(self):
        """测试最强板块统计权限错误"""
        with patch.dict(os.environ, {
            'TUSHARE_TOKEN': 'test_board_token',
            'TUSHARE_POINTS_LEVEL': '5000'  # 5000积分无权限
        }):
            collector = TushareBoardCollector(save_dir="test")
            collector.pro_client = MagicMock()

            result = collector.get_limit_cpt_list('20241210')
            assert result is None

    def test_empty_dataframe_handling(self, board_collector_with_mock_pro_client, mock_pro_client):
        """测试空DataFrame处理"""
        # 模拟返回空数据
        mock_pro_client.top_list.return_value = pd.DataFrame()

        result = board_collector_with_mock_pro_client.get_dragon_tiger_list('20241210')
        assert result is not None
        assert result.empty

    @pytest.mark.unit
    def test_api_rate_limit_protection(self, board_collector_with_mock_pro_client, mock_pro_client):
        """测试API调用频率限制保护"""
        # 模拟频繁调用可能触发的保护机制
        mock_pro_client.top_list.return_value = pd.DataFrame()

        # 多次调用验证不会抛出异常
        for i in range(5):
            result = board_collector_with_mock_pro_client.get_dragon_tiger_list('20241210')
            assert result is not None

    def test_parameter_validation_invalid_date(self, board_collector):
        """测试无效日期参数验证"""
        # 使用算法输入参数测试边界情况
        invalid_dates = [
            'invalid_date',  # 无效格式
            '20241332',   # 无效日期
            '',           # 空日期
            '20240230'    # 非交易日
        ]

        for invalid_date in invalid_dates:
            result = board_collector.get_dragon_tiger_list(invalid_date)
            assert result is None

    def test_parameter_validation_invalid_limit_type(self, board_collector):
        """测试无效限制类型参数验证"""
        # 使用算法输入参数测试边界情况
        invalid_types = [
            'INVALID',  # 无效限制类型
            'X',        # 单字母无效类型
            '涨停跌停',  # 中文描述
            '',        # 空类型
        ]

        for invalid_type in invalid_types:
            result = board_collector.get_limit_list_d('20241210', limit_type=invalid_type)
            assert result is None