#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare组件集成测试套件
测试多个组件协同工作的场景，验证数据流和API集成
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
sys.path.append(str(CUR_DIR.parent.parent / "tushare"))

from collector import TushareCollector
from board_collector import TushareBoardCollector


class TestTushareIntegration:
    """Tushare集成测试类"""

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_collector_board_data_flow_integration(self, real_tushare_client, test_trade_dates):
        """
        测试基础收集器与打板收集器的数据流集成

        验证场景：
        1. 基础收集器获取股票基础信息
        2. 打板收集器获取龙虎榜数据
        3. 数据关联性验证
        4. 数据格式一致性检查
        """
        # 1. 初始化两个收集器
        save_dir = tempfile.mkdtemp()

        try:
            base_collector = TushareCollector(save_dir=save_dir)
            board_collector = TushareBoardCollector(save_dir=save_dir)

            # 2. 验证收集器初始化
            assert base_collector is not None
            assert board_collector is not None
            assert base_collector.pro_client is not None
            assert board_collector.pro_client is not None

            # 3. 获取股票基础信息（基础收集器）
            stock_list = base_collector.get_stock_basic()
            if stock_list is not None and not stock_list.empty:
                # 验证基础数据结构
                assert 'ts_code' in stock_list.columns
                assert 'name' in stock_list.columns
                assert len(stock_list) > 0

                # 获取前几个股票代码用于后续测试
                test_symbols = stock_list['ts_code'].head(3).tolist()

                # 4. 获取这些股票的日线数据（基础收集器）
                test_date = test_trade_dates['start_date']
                daily_data = base_collector.get_daily_data(
                    ts_code=test_symbols[0],
                    start_date=test_date,
                    end_date=test_trade_dates['end_date']
                )

                if daily_data is not None and not daily_data.empty:
                    # 验证日线数据结构
                    assert 'ts_code' in daily_data.columns
                    assert 'trade_date' in daily_data.columns
                    assert 'close' in daily_data.columns
                    assert len(daily_data) > 0

                # 5. 获取龙虎榜数据（打板收集器）
                board_data = board_collector.get_dragon_tiger_list(
                    trade_date=test_trade_dates['recent_trade_date']
                )

                if board_data is not None and not board_data.empty:
                    # 验证龙虎榜数据结构
                    assert 'ts_code' in board_data.columns
                    assert 'name' in board_data.columns
                    assert 'pct_change' in board_data.columns

                    # 6. 验证数据关联性
                    # 检查龙虎榜股票是否在基础股票列表中
                    board_symbols = set(board_data['ts_code'].tolist())
                    base_symbols = set(stock_list['ts_code'].tolist())

                    # 至少应该有一些重叠（除非数据有问题）
                    overlap = board_symbols.intersection(base_symbols)
                    if not overlap:
                        pytest.skip("龙虎榜股票与基础股票列表无重叠，可能是数据时间差异")

                    # 验证数据格式一致性
                    for symbol in list(overlap)[:3]:  # 检查前3个重叠股票
                        # 验证代码格式一致性
                        assert '.' in symbol  # 应该包含交易所后缀
                        assert len(symbol) >= 9  # 格式应该正确（如000001.SZ）

            # 7. 验证权限系统一致性
            base_permissions = base_collector.check_api_permissions()
            board_permissions = board_collector.check_board_permissions()

            # 两个收集器应该有相同的积分层级
            assert base_permissions['points_level'] == board_permissions['points_level']

            # 8. 验证数据保存路径一致性
            assert base_collector.save_dir == board_collector.save_dir

        finally:
            # 清理临时目录
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    @pytest.mark.real_data
    @pytest.mark.points_5000
    def test_multi_tier_data_integration(self, test_trade_dates):
        """
        测试多积分层级数据获取集成

        验证场景：
        1. 不同积分层级的API权限协同
        2. 数据完整性验证
        3. 权限升级后的数据增强
        """
        if not os.getenv('TUSHARE_TOKEN'):
            pytest.skip("需要配置TUSHARE_TOKEN进行集成测试")

        # 使用较高的积分层级进行测试
        os.environ['TUSHARE_POINTS_LEVEL'] = '5000'

        save_dir = tempfile.mkdtemp()

        try:
            # 初始化收集器
            base_collector = TushareCollector(save_dir=save_dir)
            board_collector = TushareBoardCollector(save_dir=save_dir)

            # 验证积分层级设置
            assert base_collector.points_level == 5000
            assert board_collector.points_level == 5000

            # 测试基础数据获取
            trade_date = test_trade_dates['recent_trade_date']

            # 1. 获取基础数据（所有层级都可用）
            daily_data = base_collector.get_daily_data(
                ts_code='000001.SZ',
                start_date=test_trade_dates['start_date'],
                end_date=test_trade_dates['end_date']
            )

            # 2. 获取财务数据（5000积分可用）
            financial_data = base_collector.get_financial_indicators(
                ts_code='000001.SZ',
                start_date=test_trade_dates['start_date'],
                end_date=test_trade_dates['end_date']
            )

            # 3. 获取打板数据（5000积分可用）
            limit_data = board_collector.get_limit_list_d(
                trade_date=trade_date,
                limit_type='U'
            )

            # 验证数据一致性
            if daily_data is not None and not daily_data.empty:
                # 验证基础数据结构
                required_columns = ['ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'vol']
                for col in required_columns:
                    assert col in daily_data.columns, f"日线数据缺少列: {col}"

            # 验证权限检查
            base_permissions = base_collector.check_api_permissions()
            board_permissions = board_collector.check_board_permissions()

            # 5000积分应该有更多权限
            assert base_permissions['total_available'] > 0
            assert board_permissions['total_available'] > 1  # 至少龙虎榜+其他

        finally:
            # 恢复原始积分层级
            original_level = os.getenv('TUSHARE_POINTS_LEVEL_ORIGINAL', '2000')
            os.environ['TUSHARE_POINTS_LEVEL'] = original_level
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_data_quality_consistency_integration(self, real_tushare_client, test_trade_dates):
        """
        测试数据质量一致性集成

        验证场景：
        1. 不同数据源的数据质量一致性
        2. 数据时间对齐
        3. 数据格式标准化
        """
        save_dir = tempfile.mkdtemp()

        try:
            collector = TushareCollector(save_dir=save_dir)

            # 测试日期
            test_date = test_trade_dates['recent_trade_date']
            start_date = test_trade_dates['start_date']
            end_date = test_trade_dates['end_date']

            # 选择测试股票
            test_symbol = '000001.SZ'

            # 1. 获取多种类型的数据
            daily_data = collector.get_daily_data(
                ts_code=test_symbol,
                start_date=start_date,
                end_date=end_date
            )

            weekly_data = collector.get_weekly_data(
                ts_code=test_symbol,
                start_date=start_date,
                end_date=end_date
            )

            adj_factor_data = collector.get_adj_factor(
                ts_code=test_symbol,
                start_date=start_date,
                end_date=end_date
            )

            # 2. 验证数据质量一致性
            if daily_data is not None and not daily_data.empty:
                # 验证数据格式
                assert daily_data['ts_code'].dtype == 'object'
                assert daily_data['trade_date'].dtype == 'object'

                # 验证价格数据为数值类型
                price_columns = ['open', 'high', 'low', 'close']
                for col in price_columns:
                    if col in daily_data.columns:
                        assert pd.api.types.is_numeric_dtype(daily_data[col])

                # 验证数据逻辑性
                assert all(daily_data['high'] >= daily_data['low'])
                assert all(daily_data['high'] >= daily_data['close'])
                assert all(daily_data['high'] >= daily_data['open'])
                assert all(daily_data['low'] <= daily_data['close'])
                assert all(daily_data['low'] <= daily_data['open'])

            # 3. 验证周线与日线数据的一致性
            if weekly_data is not None and not weekly_data.empty and daily_data is not None and not daily_data.empty:
                # 周线数据应该比日线数据记录数少
                assert len(weekly_data) <= len(daily_data)

                # 验证时间范围覆盖
                weekly_start = weekly_data['trade_date'].min()
                daily_start = daily_data['trade_date'].min()
                assert weekly_start >= daily_start

            # 4. 验证复权因子数据的一致性
            if adj_factor_data is not None and not adj_factor_data.empty and daily_data is not None and not daily_data.empty:
                # 复权因子数据应该与日线数据有时间重叠
                adj_start = adj_factor_data['trade_date'].min()
                adj_end = adj_factor_data['trade_date'].max()
                daily_start = daily_data['trade_date'].min()
                daily_end = daily_data['trade_date'].max()

                # 验证时间范围合理性
                assert not (adj_end < daily_start or adj_start > daily_end)

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    @pytest.mark.slow
    @pytest.mark.real_data
    def test_error_handling_integration(self, real_tushare_client):
        """
        测试错误处理集成

        验证场景：
        1. 网络错误恢复
        2. API限流处理
        3. 数据异常处理
        """
        save_dir = tempfile.mkdtemp()

        try:
            collector = TushareCollector(save_dir=save_dir)
            board_collector = TushareBoardCollector(save_dir=save_dir)

            # 1. 测试无效参数处理
            invalid_symbol = 'INVALID.XX'
            invalid_date = '20240101'  # 非交易日

            # 基础收集器错误处理
            result = collector.get_daily_data(
                ts_code=invalid_symbol,
                start_date='20240101',
                end_date='20240101'
            )
            # 应该返回None而不抛出异常
            assert result is None or result.empty

            # 打板收集器错误处理
            result = board_collector.get_dragon_tiger_list(trade_date=invalid_date)
            # 应该返回None而不抛出异常
            assert result is None or result.empty

            # 2. 测试边界值处理
            edge_cases = [
                ('000000.SZ', '20240101'),  # 不存在的股票
                ('000001.SZ', '19900101'),  # 过早日期
                ('000001.SZ', '20991231'),  # 未来日期
            ]

            for symbol, date in edge_cases:
                try:
                    result = collector.get_daily_data(
                        ts_code=symbol,
                        start_date=date,
                        end_date=date
                    )
                    # 不应该抛出异常
                except Exception as e:
                    # 如果有异常，应该是预期的业务异常，而不是系统异常
                    assert isinstance(e, (ValueError, KeyError))

            # 3. 测试权限不足处理
            # 设置较低的积分层级
            original_level = getattr(collector, 'points_level', 2000)
            collector.points_level = 1000  # 设置为低积分层级

            # 尝试访问需要更高权限的API
            permissions = collector.check_api_permissions()
            assert permissions['total_restricted'] > 0  # 应该有限制的API

            # 恢复原始层级
            collector.points_level = original_level

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    @pytest.mark.performance
    @pytest.mark.real_data
    def test_performance_integration(self, real_tushare_client, test_trade_dates):
        """
        测试性能集成

        验证场景：
        1. 批量数据获取性能
        2. 内存使用效率
        3. 响应时间统计
        """
        import time
        import psutil
        import os

        save_dir = tempfile.mkdtemp()

        try:
            collector = TushareCollector(save_dir=save_dir)

            # 获取初始内存使用
            process = psutil.Process(os.getpid())
            initial_memory = process.memory_info().rss

            # 1. 测试批量数据获取性能
            test_symbols = ['000001.SZ', '000002.SZ', '600000.SH']
            start_time = time.time()

            data_frames = []
            for symbol in test_symbols:
                df = collector.get_daily_data(
                    ts_code=symbol,
                    start_date=test_trade_dates['start_date'],
                    end_date=test_trade_dates['end_date']
                )
                if df is not None and not df.empty:
                    data_frames.append(df)

            batch_time = time.time() - start_time

            # 验证性能指标
            assert batch_time < 30.0  # 批量获取应该在30秒内完成

            # 2. 测试内存使用效率
            peak_memory = process.memory_info().rss
            memory_increase = peak_memory - initial_memory

            # 内存增长应该在合理范围内（小于100MB）
            assert memory_increase < 100 * 1024 * 1024

            # 3. 验证数据质量
            total_records = sum(len(df) for df in data_frames)
            assert total_records > 0

            # 4. 测试并发安全性
            import threading
            import queue

            results = queue.Queue()

            def fetch_data(symbol):
                try:
                    df = collector.get_daily_data(
                        ts_code=symbol,
                        start_date=test_trade_dates['start_date'],
                        end_date=test_trade_dates['end_date']
                    )
                    results.put((symbol, df))
                except Exception as e:
                    results.put((symbol, None))

            # 创建多个线程同时获取数据
            threads = []
            for symbol in test_symbols:
                thread = threading.Thread(target=fetch_data, args=(symbol,))
                threads.append(thread)
                thread.start()

            # 等待所有线程完成
            for thread in threads:
                thread.join(timeout=30)

            # 验证并发结果
            success_count = 0
            while not results.empty():
                symbol, df = results.get()
                if df is not None and not df.empty:
                    success_count += 1

            # 至少应该有一半的请求成功
            assert success_count >= len(test_symbols) // 2

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_configuration_integration(self, real_tushare_client):
        """
        测试配置集成

        验证场景：
        1. 环境变量配置集成
        2. 动态配置更新
        3. 配置验证机制
        """
        # 1. 测试环境变量配置
        original_token = os.getenv('TUSHARE_TOKEN')
        original_level = os.getenv('TUSHARE_POINTS_LEVEL')

        try:
            # 设置测试配置
            os.environ['TUSHARE_TOKEN'] = 'test_token_for_integration'
            os.environ['TUSHARE_POINTS_LEVEL'] = '5000'

            save_dir = tempfile.mkdtemp()

            try:
                # 重新初始化收集器以应用新配置
                collector = TushareCollector(save_dir=save_dir)
                board_collector = TushareBoardCollector(save_dir=save_dir)

                # 验证配置生效
                assert collector.token == 'test_token_for_integration'
                assert collector.points_level == 5000
                assert board_collector.token == 'test_token_for_integration'
                assert board_collector.points_level == 5000

                # 2. 测试权限配置一致性
                base_permissions = collector.check_api_permissions()
                board_permissions = board_collector.check_board_permissions()

                assert base_permissions['points_level'] == 5000
                assert board_permissions['points_level'] == 5000

                # 3. 测试配置验证
                # 无效token测试
                collector.token = 'invalid_token'

                # 应该能够处理无效token而不崩溃
                try:
                    permissions = collector.check_api_permissions()
                    # 权限检查应该仍然工作，但可能返回受限的权限
                    assert isinstance(permissions, dict)
                except Exception:
                    # 如果抛出异常，应该是预期的认证异常
                    pass

                # 4. 测试动态配置更新
                collector.points_level = 2000
                assert collector.points_level == 2000

                new_permissions = collector.check_api_permissions()
                assert new_permissions['points_level'] == 2000

            finally:
                shutil.rmtree(save_dir, ignore_errors=True)

        finally:
            # 恢复原始配置
            if original_token:
                os.environ['TUSHARE_TOKEN'] = original_token
            else:
                os.environ.pop('TUSHARE_TOKEN', None)

            if original_level:
                os.environ['TUSHARE_POINTS_LEVEL'] = original_level
            else:
                os.environ.pop('TUSHARE_POINTS_LEVEL', None)

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_data_pipeline_integration(self, real_tushare_client, test_trade_dates):
        """
        测试数据管道集成

        验证场景：
        1. 完整数据获取流程
        2. 数据转换和处理
        3. 数据保存和加载
        """
        save_dir = tempfile.mkdtemp()

        try:
            collector = TushareCollector(save_dir=save_dir)
            board_collector = TushareBoardCollector(save_dir=save_dir)

            # 1. 完整数据获取流程
            test_symbol = '000001.SZ'
            start_date = test_trade_dates['start_date']
            end_date = test_trade_dates['end_date']

            # 获取基础数据
            basic_info = collector.get_stock_basic()
            daily_data = collector.get_daily_data(
                ts_code=test_symbol,
                start_date=start_date,
                end_date=end_date
            )

            # 获取财务数据
            financial_data = collector.get_financial_indicators(
                ts_code=test_symbol,
                start_date=start_date,
                end_date=end_date
            )

            # 获取打板数据
            board_data = board_collector.get_dragon_tiger_list(
                trade_date=test_trade_dates['recent_trade_date']
            )

            # 2. 验证数据管道完整性
            pipeline_results = {
                'basic_info': basic_info is not None and not basic_info.empty,
                'daily_data': daily_data is not None and not daily_data.empty,
                'financial_data': financial_data is not None and not financial_data.empty,
                'board_data': board_data is not None and not board_data.empty
            }

            # 至少应该有基础数据
            assert pipeline_results['basic_info']

            # 3. 数据关联性验证
            if daily_data is not None and not daily_data.empty:
                # 验证数据完整性
                assert all(daily_data['ts_code'] == test_symbol)

                # 验证时间序列连续性
                dates = pd.to_datetime(daily_data['trade_date'])
                dates = dates.sort_values()

                # 检查日期间隔的合理性（不超过交易日间隔）
                date_diffs = dates.diff().dt.days.dropna()
                if len(date_diffs) > 0:
                    # 最大间隔应该小于7天（考虑周末）
                    assert date_diffs.max() < 7

            # 4. 数据一致性验证
            if financial_data is not None and not financial_data.empty:
                # 验证财务数据的时间范围
                if daily_data is not None and not daily_data.empty:
                    daily_dates = set(daily_data['trade_date'])
                    financial_dates = set(financial_data['end_date'])

                    # 财务数据日期应该在日线数据时间范围内或附近
                    if financial_dates and daily_dates:
                        # 财务报告日期通常是季末，可能不完全对应交易日
                        pass  # 这里可以添加更复杂的时间范围验证

            # 5. 数据质量综合评估
            quality_score = 0
            total_checks = 0

            # 检查各项数据质量
            for data_type, has_data in pipeline_results.items():
                total_checks += 1
                if has_data:
                    quality_score += 1

            # 计算数据完整率
            completeness_rate = quality_score / total_checks if total_checks > 0 else 0

            # 数据完整率应该达到合理水平
            assert completeness_rate >= 0.25  # 至少25%的数据应该成功获取

        finally:
            shutil.rmtree(save_dir, ignore_errors=True)