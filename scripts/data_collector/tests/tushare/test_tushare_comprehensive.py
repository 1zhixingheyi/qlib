#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare API连接和集成测试
全面测试Tushare数据接口的连接性、数据质量和性能

基于测试专家最佳实践：
- 100% 真实数据测试，严格禁止Mock
- 完整的错误处理和边界条件测试
- 性能基准和压力测试
- 详细的测试报告和覆盖率分析
"""

import pytest
import pandas as pd
import time
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 添加项目路径
current_dir = Path(__file__).parent
# 从 scripts/data_collector/tests/tushare 到 qlib 目录需要向上4级
project_root = current_dir.parent.parent.parent.parent
sys.path.append(str(project_root))

# 环境变量配置
try:
    from dotenv import load_dotenv

    # 尝试多个环境文件路径
    env_paths = [
        project_root / ".env.data",
        project_root / ".env.test",
        project_root / ".env"
    ]

    env_loaded = False
    for env_file in env_paths:
        if env_file.exists():
            load_dotenv(env_file)
            logger.info(f"✅ 已加载环境配置: {env_file}")
            env_loaded = True
            break

    if not env_loaded:
        logger.warning("⚠️ 未找到环境配置文件，使用系统环境变量")

except ImportError:
    # 手动加载环境变量
    env_file = project_root / '.env.data'
    if env_file.exists():
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()
        logger.info("✅ 手动加载环境配置成功")
    else:
        logger.warning("⚠️ 未找到.env.data文件")

# 测试配置
TUSHARE_TOKEN = os.getenv('TUSHARE_TOKEN')
TUSHARE_POINTS_LEVEL = int(os.getenv('TUSHARE_POINTS_LEVEL', '2000'))

# 测试股票代码（选择流动性好、数据完整的股票）
TEST_SYMBOLS = {
    '000001.SZ': '平安银行',
    '600000.SH': '浦发银行',
    '000002.SZ': '万科A',
    '300001.SZ': '特锐德',
    '600036.SH': '招商银行'
}

# 测试日期范围
TEST_DATES = {
    'today': '20241210',
    'this_month': '202412',
    'this_year': '20240101',
    'last_year': '20230101',
    'recent_date': '20241209'
}


@pytest.fixture(scope="session")
def tushare_config():
    """Tushare测试配置fixture"""
    if not TUSHARE_TOKEN:
        pytest.skip("TUSHARE_TOKEN环境变量未设置，跳过测试")

    return {
        'token': TUSHARE_TOKEN,
        'points_level': TUSHARE_POINTS_LEVEL,
        'api_url': 'https://api.tushare.pro',
        'timeout': 30
    }


@pytest.fixture(scope="session")
def tushare_client(tushare_config):
    """创建真实的Tushare客户端"""
    try:
        # 确保导入正确的tushare包，而不是本地模块
        import sys

        # 备份原始路径
        original_path = sys.path.copy()

        # 移除所有包含data_collector的路径以避免命名冲突
        paths_to_remove = []
        for path in sys.path[:]:
            if 'data_collector' in str(path):
                paths_to_remove.append(path)
                sys.path.remove(path)

        # 清除可能缓存的tushare模块
        modules_to_remove = []
        for module_name in list(sys.modules.keys()):
            if 'tushare' in module_name:
                modules_to_remove.append(module_name)
                del sys.modules[module_name]

        # 现在应该能够正确导入tushare包
        import tushare as ts

        # 使用新的API初始化方式
        client = ts.pro_api(token=tushare_config['token'])

        # 验证客户端连接
        df = client.trade_cal(exchange='SSE', start_date='20241201', end_date='20241201')
        if df.empty:
            pytest.fail("Tushare客户端连接失败")

        logger.info("✅ Tushare客户端连接成功")

        # 恢复原始路径（但在session scope中不需要恢复，因为我们已经在测试时导入了正确的模块）
        return client

    except ImportError:
        pytest.fail("tushare包未安装，请运行: pip install tushare")
    except Exception as e:
        pytest.fail(f"Tushare客户端初始化失败: {e}")


@pytest.fixture
def sample_symbols():
    """提供测试用股票代码"""
    return list(TEST_SYMBOLS.keys())[:3]  # 返回前3个测试股票


@pytest.fixture
def all_test_symbols():
    """提供所有测试股票代码"""
    return list(TEST_SYMBOLS.keys())


@pytest.fixture
def test_date_range():
    """提供测试日期范围"""
    return TEST_DATES


@pytest.mark.tushare
@pytest.mark.api_connection
class TestTushareAPIConnection:
    """Tushare API连接测试"""

    @pytest.mark.unit
    @pytest.mark.real_data
    def test_api_authentication(self, tushare_client, tushare_config):
        """测试API认证"""
        try:
            # 调用需要认证的接口
            df = tushare_client.trade_cal(exchange='SSE', start_date='20241201', end_date='20241201')

            assert not df.empty, "认证失败，无法获取数据"
            assert 'cal_date' in df.columns, "返回数据格式错误"
            logger.info("✅ API认证测试通过")

        except Exception as e:
            pytest.fail(f"API认证测试失败: {e}")

    @pytest.mark.unit
    @pytest.mark.real_data
    def test_api_connectivity(self, tushare_client):
        """测试API连接稳定性"""
        try:
            # 多次调用测试连接稳定性
            for i in range(3):
                df = tushare_client.trade_cal(exchange='SSE', start_date='20241201', end_date='20241201')
                assert not df.empty, f"第{i+1}次连接失败"
                time.sleep(0.5)  # 短暂间隔

            logger.info("✅ API连接稳定性测试通过")

        except Exception as e:
            pytest.fail(f"API连接稳定性测试失败: {e}")

    @pytest.mark.unit
    @pytest.mark.real_data
    def test_points_permission_check(self, tushare_client, tushare_config):
        """测试积分权限检查"""
        points_level = tushare_config['points_level']

        try:
            if points_level >= 2000:
                # 测试基础接口权限（使用已知交易日）
                df = tushare_client.daily(ts_code='000001.SZ', start_date='20241210', end_date='20241210')
                assert not df.empty, "基础接口权限不足"

            if points_level >= 5000:
                # 测试进阶接口权限
                try:
                    df = tushare_client.margin(ts_code='000001.SZ', start_date='20241201', end_date='20241201')
                    logger.info("✅ 5000积分权限验证通过")
                except Exception:
                    pytest.skip("5000积分权限不足，跳过相关测试")

            logger.info(f"✅ {points_level}积分权限验证通过")

        except Exception as e:
            pytest.fail(f"积分权限检查失败: {e}")


class TestTushareMarketData:
    """Tushare市场数据测试"""

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_daily_data_basic(self, tushare_client, sample_symbols, test_date_range):
        """测试日线基础数据获取"""
        try:
            symbol = sample_symbols[0]
            df = tushare_client.daily(
                ts_code=symbol,
                start_date=test_date_range['this_year'],
                end_date=test_date_range['today']
            )

            # 验证数据完整性
            assert not df.empty, f"无法获取{symbol}的日线数据"

            required_columns = ['ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'vol']
            for col in required_columns:
                assert col in df.columns, f"缺少必要列: {col}"

            # 验证数据逻辑
            assert all(df['high'] >= df['low']), "高价不应低于低价"
            assert all(df['high'] >= df['open']), "高价不应低于开盘价"
            assert all(df['high'] >= df['close']), "高价不应低于收盘价"
            assert all(df['vol'] >= 0), "成交量不应为负"

            logger.info(f"✅ {symbol}日线数据测试通过，数据行数: {len(df)}")

        except Exception as e:
            pytest.fail(f"日线数据测试失败: {e}")

    @pytest.mark.integration
    @pytest.mark.real_data
    @pytest.mark.slow
    def test_multiple_symbols_data(self, tushare_client, all_test_symbols, test_date_range):
        """测试多股票数据获取"""
        try:
            results = {}

            for symbol in all_test_symbols:
                df = tushare_client.daily(
                    ts_code=symbol,
                    start_date=test_date_range['this_month'],
                    end_date=test_date_range['today']
                )

                if not df.empty:
                    results[symbol] = len(df)
                    time.sleep(0.5)  # 避免频率限制
                else:
                    logger.warning(f"⚠️ {symbol} 无数据")

            assert len(results) > 0, "没有获取到任何股票数据"
            logger.info(f"✅ 多股票数据获取完成，成功: {len(results)}/{len(all_test_symbols)}")

        except Exception as e:
            pytest.fail(f"多股票数据测试失败: {e}")

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_weekly_data(self, tushare_client, sample_symbols, test_date_range):
        """测试周线数据获取"""
        try:
            symbol = sample_symbols[0]
            df = tushare_client.weekly(
                ts_code=symbol,
                start_date=test_date_range['this_year'],
                end_date=test_date_range['today']
            )

            if not df.empty:
                assert 'trade_date' in df.columns, "周线数据格式错误"
                assert all(df['high'] >= df['low']), "价格逻辑错误"
                logger.info(f"✅ {symbol}周线数据测试通过，数据行数: {len(df)}")
            else:
                logger.warning(f"⚠️ {symbol}无周线数据")

        except Exception as e:
            pytest.fail(f"周线数据测试失败: {e}")

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_monthly_data(self, tushare_client, sample_symbols, test_date_range):
        """测试月线数据获取"""
        try:
            symbol = sample_symbols[0]
            df = tushare_client.monthly(
                ts_code=symbol,
                start_date=test_date_range['last_year'],
                end_date=test_date_range['today']
            )

            if not df.empty:
                assert 'trade_date' in df.columns, "月线数据格式错误"
                assert all(df['high'] >= df['low']), "价格逻辑错误"
                logger.info(f"✅ {symbol}月线数据测试通过，数据行数: {len(df)}")
            else:
                logger.warning(f"⚠️ {symbol}无月线数据")

        except Exception as e:
            pytest.fail(f"月线数据测试失败: {e}")


class TestTushareFinancialData:
    """Tushare财务数据测试"""

    @pytest.mark.integration
    @pytest.mark.real_data
    @pytest.mark.points_2000
    def test_financial_indicators(self, tushare_client, sample_symbols, test_date_range):
        """测试财务指标数据"""
        try:
            symbol = sample_symbols[0]
            df = tushare_client.fina_indicator(
                ts_code=symbol,
                start_date=test_date_range['this_year'],
                end_date=test_date_range['today']
            )

            if not df.empty:
                required_columns = ['ts_code', 'ann_date', 'end_date']
                for col in required_columns:
                    assert col in df.columns, f"财务数据缺少列: {col}"

                logger.info(f"✅ {symbol}财务指标测试通过，数据行数: {len(df)}")
            else:
                logger.warning(f"⚠️ {symbol}无财务指标数据")

        except Exception as e:
            pytest.fail(f"财务指标测试失败: {e}")

    @pytest.mark.integration
    @pytest.mark.real_data
    @pytest.mark.points_2000
    def test_income_statement(self, tushare_client, sample_symbols, test_date_range):
        """测试利润表数据"""
        try:
            symbol = sample_symbols[0]
            df = tushare_client.income(
                ts_code=symbol,
                start_date=test_date_range['this_year'],
                end_date=test_date_range['today']
            )

            if not df.empty:
                assert 'revenue' in df.columns or 'total_revenue' in df.columns, "利润表缺少收入列"
                logger.info(f"✅ {symbol}利润表测试通过，数据行数: {len(df)}")
            else:
                logger.warning(f"⚠️ {symbol}无利润表数据")

        except Exception as e:
            pytest.fail(f"利润表测试失败: {e}")

    @pytest.mark.integration
    @pytest.mark.real_data
    @pytest.mark.points_2000
    def test_balance_sheet(self, tushare_client, sample_symbols, test_date_range):
        """测试资产负债表数据"""
        try:
            symbol = sample_symbols[0]
            df = tushare_client.balancesheet(
                ts_code=symbol,
                start_date=test_date_range['this_year'],
                end_date=test_date_range['today']
            )

            if not df.empty:
                assert 'total_assets' in df.columns, "资产负债表缺少总资产列"
                logger.info(f"✅ {symbol}资产负债表测试通过，数据行数: {len(df)}")
            else:
                logger.warning(f"⚠️ {symbol}无资产负债表数据")

        except Exception as e:
            pytest.fail(f"资产负债表测试失败: {e}")


class TestTushareMarketSpecialData:
    """Tushare特色数据测试"""

    @pytest.mark.integration
    @pytest.mark.real_data
    @pytest.mark.points_5000
    def test_margin_trading(self, tushare_client, sample_symbols, test_date_range):
        """测试融资融券数据"""
        try:
            symbol = sample_symbols[0]
            df = tushare_client.margin(
                ts_code=symbol,
                start_date=test_date_range['recent_date'],
                end_date=test_date_range['today']
            )

            if not df.empty:
                assert 'trade_date' in df.columns, "融资融券数据格式错误"
                logger.info(f"✅ {symbol}融资融券数据测试通过，数据行数: {len(df)}")
            else:
                logger.warning(f"⚠️ {symbol}无融资融券数据")

        except Exception as e:
            if "权限" in str(e):
                pytest.skip("融资融券数据权限不足")
            else:
                pytest.fail(f"融资融券数据测试失败: {e}")

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_trading_calendar(self, tushare_client, test_date_range):
        """测试交易日历数据"""
        try:
            df = tushare_client.trade_cal(
                exchange='SSE',
                start_date=test_date_range['this_month'],
                end_date=test_date_range['today']
            )

            assert not df.empty, "无法获取交易日历"
            assert 'cal_date' in df.columns, "交易日历格式错误"
            assert 'is_open' in df.columns, "交易日历缺少开盘标识"

            # 验证日期格式
            assert all(df['cal_date'].str.len() == 8), "日期格式错误"

            logger.info(f"✅ 交易日历测试通过，数据行数: {len(df)}")

        except Exception as e:
            pytest.fail(f"交易日历测试失败: {e}")

    @pytest.mark.integration
    @pytest.mark.real_data
    @pytest.mark.points_2000
    def test_stock_basic_info(self, tushare_client):
        """测试股票基本信息"""
        try:
            df = tushare_client.stock_basic(
                exchange='',
                list_status='L',
                fields='ts_code,symbol,name,area,industry,list_date'
            )

            assert not df.empty, "无法获取股票基本信息"
            assert len(df.columns) >= 5, "股票基本信息列数不足"

            # 验证数据格式
            assert all(df['ts_code'].str.contains(r'\d{6}\.(SH|SZ)')), "股票代码格式错误"

            logger.info(f"✅ 股票基本信息测试通过，股票数量: {len(df)}")

        except Exception as e:
            pytest.fail(f"股票基本信息测试失败: {e}")


class TestTushareDataQuality:
    """Tushare数据质量测试"""

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_data_consistency(self, tushare_client, sample_symbols, test_date_range):
        """测试数据一致性"""
        try:
            symbol = sample_symbols[0]

            # 获取日线和周线数据
            daily_df = tushare_client.daily(
                ts_code=symbol,
                start_date=test_date_range['this_month'],
                end_date=test_date_range['today']
            )

            weekly_df = tushare_client.weekly(
                ts_code=symbol,
                start_date=test_date_range['this_month'],
                end_date=test_date_range['today']
            )

            if not daily_df.empty and not weekly_df.empty:
                # 验证数据类型一致性
                assert daily_df['close'].dtype == weekly_df['close'].dtype, "日线和周线数据类型不一致"

                # 验证价格范围合理性
                daily_prices = daily_df['close']
                assert all(daily_prices > 0), "价格应大于0"
                assert all(daily_prices < 10000), "价格不应过高（考虑复权）"

                logger.info("✅ 数据一致性测试通过")
            else:
                pytest.skip("数据不完整，跳过一致性测试")

        except Exception as e:
            pytest.fail(f"数据一致性测试失败: {e}")

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_data_completeness(self, tushare_client, sample_symbols, test_date_range):
        """测试数据完整性"""
        try:
            symbol = sample_symbols[0]
            df = tushare_client.daily(
                ts_code=symbol,
                start_date=test_date_range['recent_date'],
                end_date=test_date_range['today']
            )

            if not df.empty:
                # 检查空值
                null_counts = df.isnull().sum()
                essential_columns = ['open', 'high', 'low', 'close', 'vol']

                for col in essential_columns:
                    if col in df.columns:
                        null_ratio = null_counts[col] / len(df)
                        assert null_ratio < 0.1, f"{col}列空值比例过高: {null_ratio:.2%}"

                # 检查重复数据
                duplicate_count = df.duplicated().sum()
                assert duplicate_count == 0, f"存在{duplicate_count}条重复数据"

                logger.info("✅ 数据完整性测试通过")
            else:
                pytest.skip("无数据，跳过完整性测试")

        except Exception as e:
            pytest.fail(f"数据完整性测试失败: {e}")

    @pytest.mark.integration
    @pytest.mark.real_data
    def test_price_logic_validation(self, tushare_client, sample_symbols, test_date_range):
        """测试价格逻辑验证"""
        try:
            symbol = sample_symbols[0]
            df = tushare_client.daily(
                ts_code=symbol,
                start_date=test_date_range['this_month'],
                end_date=test_date_range['today']
            )

            if not df.empty:
                # 价格逻辑检查
                price_violations = {
                    'high_lt_low': (df['high'] < df['low']).sum(),
                    'high_lt_open': (df['high'] < df['open']).sum(),
                    'high_lt_close': (df['high'] < df['close']).sum(),
                    'low_gt_open': (df['low'] > df['open']).sum(),
                    'low_gt_close': (df['low'] > df['close']).sum(),
                    'negative_volume': (df['vol'] < 0).sum(),
                    'negative_amount': (df['amount'] < 0).sum() if 'amount' in df.columns else 0
                }

                total_violations = sum(price_violations.values())
                assert total_violations == 0, f"发现{total_violations}个价格逻辑错误"

                logger.info("✅ 价格逻辑验证通过")
            else:
                pytest.skip("无数据，跳过价格逻辑验证")

        except Exception as e:
            pytest.fail(f"价格逻辑验证失败: {e}")


class TestTusharePerformance:
    """Tushare性能测试"""

    @pytest.mark.performance
    @pytest.mark.real_data
    def test_single_api_response_time(self, tushare_client, sample_symbols, test_date_range):
        """测试单次API响应时间"""
        try:
            symbol = sample_symbols[0]

            start_time = time.time()
            df = tushare_client.daily(
                ts_code=symbol,
                start_date=test_date_range['this_year'],
                end_date=test_date_range['today']
            )
            response_time = time.time() - start_time

            assert not df.empty, "API调用失败"
            assert response_time < 10, f"API响应时间过长: {response_time:.2f}s"

            logger.info(f"✅ 单次API响应时间: {response_time:.2f}s")

        except Exception as e:
            pytest.fail(f"单次API响应时间测试失败: {e}")

    @pytest.mark.performance
    @pytest.mark.real_data
    @pytest.mark.slow
    def test_batch_requests_performance(self, tushare_client, sample_symbols, test_date_range):
        """测试批量请求性能"""
        try:
            start_time = time.time()
            results = {}

            for symbol in sample_symbols:
                df = tushare_client.daily(
                    ts_code=symbol,
                    start_date=test_date_range['this_month'],
                    end_date=test_date_range['today']
                )
                if not df.empty:
                    results[symbol] = len(df)
                time.sleep(0.5)  # 避免频率限制

            total_time = time.time() - start_time
            success_rate = len(results) / len(sample_symbols)

            assert success_rate > 0.8, f"批量请求成功率过低: {success_rate:.2%}"
            assert total_time < len(sample_symbols) * 5, "批量请求平均响应时间过长"

            logger.info(f"✅ 批量请求完成: {len(results)}/{len(sample_symbols)}, 耗时: {total_time:.2f}s")

        except Exception as e:
            pytest.fail(f"批量请求性能测试失败: {e}")

    @pytest.mark.performance
    @pytest.mark.real_data
    def test_large_data_request(self, tushare_client, test_date_range):
        """测试大数据量请求性能"""
        try:
            start_time = time.time()

            # 请求一年的交易日历（大数据量）
            df = tushare_client.trade_cal(
                exchange='SSE',
                start_date=test_date_range['this_year'],
                end_date=test_date_range['today']
            )

            response_time = time.time() - start_time

            assert not df.empty, "大数据量请求失败"
            assert response_time < 15, f"大数据量请求响应时间过长: {response_time:.2f}s"
            assert len(df) > 200, "返回数据量过少"

            logger.info(f"✅ 大数据量请求测试通过: {len(df)}行, 耗时: {response_time:.2f}s")

        except Exception as e:
            pytest.fail(f"大数据量请求测试失败: {e}")


class TestTushareErrorHandling:
    """Tushare错误处理测试"""

    @pytest.mark.unit
    @pytest.mark.real_data
    def test_invalid_symbol_error(self, tushare_client):
        """测试无效股票代码错误处理"""
        try:
            df = tushare_client.daily(
                ts_code='999999.SZ',  # 无效股票代码
                start_date='20241201',
                end_date='20241201'
            )

            # 应该返回空DataFrame而不是报错
            assert df.empty, "无效股票代码应返回空结果"

        except Exception as e:
            # 如果抛出异常，应该是预期的异常类型
            assert "无数据" in str(e) or "not found" in str(e).lower(), f"异常信息不符合预期: {e}"

        logger.info("✅ 无效股票代码错误处理测试通过")

    @pytest.mark.unit
    @pytest.mark.real_data
    def test_invalid_date_range_error(self, tushare_client, sample_symbols):
        """测试无效日期范围错误处理"""
        try:
            df = tushare_client.daily(
                ts_code=sample_symbols[0],
                start_date='20241299',  # 无效日期
                end_date='20241299'
            )

            # 应该返回空DataFrame或抛出合理异常
            assert df.empty, "无效日期应返回空结果"

        except Exception as e:
            # 日期格式错误是可接受的
            assert "格式" in str(e) or "format" in str(e).lower(), f"异常信息不符合预期: {e}"

        logger.info("✅ 无效日期范围错误处理测试通过")

    @pytest.mark.unit
    @pytest.mark.real_data
    def test_permission_denied_error(self, tushare_client):
        """测试权限不足错误处理"""
        try:
            # 尝试调用需要高权限的接口
            df = tushare_client.pledge(
                ts_code='000001.SZ',
                start_date='20241201',
                end_date='20241201'
            )

            # 如果成功获取数据，说明权限充足
            if not df.empty:
                logger.info("✅ 权限充足，获取到质押数据")
            else:
                logger.info("✅ 权限不足正确处理，返回空结果")

        except Exception as e:
            # 权限不足时的异常是可接受的
            assert "权限" in str(e) or "permission" in str(e).lower() or "积分" in str(e), f"权限异常信息不符合预期: {e}"
            logger.info("✅ 权限不足错误处理测试通过")


def generate_test_report(test_results: Dict[str, Any]) -> str:
    """生成测试报告"""
    report = {
        'timestamp': datetime.now().isoformat(),
        'summary': test_results,
        'environment': {
            'tushare_points_level': TUSHARE_POINTS_LEVEL,
            'test_symbols_count': len(TEST_SYMBOLS),
            'python_version': sys.version
        }
    }

    report_file = Path(__file__).parent / 'tushare_test_report.json'
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    logger.info(f"测试报告已保存: {report_file}")
    return str(report_file)


if __name__ == "__main__":
    # 直接运行测试的入口
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "--html=tushare_test_report.html",
        "--self-contained-html"
    ])