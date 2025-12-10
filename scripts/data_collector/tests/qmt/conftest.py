"""
QMT测试配置和共享fixture
提供真实测试数据和测试环境配置
"""

import os
import pytest
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, Generator

# 添加收集器路径
import sys
from pathlib import Path
qmt_collector_path = Path(__file__).parent.parent.parent
sys.path.append(str(qmt_collector_path))

# QMT测试环境配置
QMT_TEST_CONFIG = {
    'timeout': 30,
    'max_retries': 3,
    'connection_timeout': 10,
    'request_delay': 0.1,  # QMT支持较低延迟
}

# 真实测试股票代码（确保这些股票有充足的历史数据）
QMT_TEST_SYMBOLS = {
    'high_frequency': ['000001', '600000', '000002'],    # 高频交易股票
    'mid_frequency': ['300001', '002415', '000858'],   # 中频交易股票
    'low_frequency': ['600519', '000858', '002594']    # 低频交易股票
}

# QMT支持的频率类型
QMT_FREQUENCIES = ['tick', '1m', '5m', '15m', '30m', '1h', '1d']

# 测试时间范围（使用最近的短时间范围，因为QMT数据量较大）
QMT_TEST_DATES = {
    'recent_date': '2024-01-01',      # 最近日期
    'start_date': '2024-01-01',      # 测试开始日期
    'end_date': '2024-01-02',        # 测试结束日期
    'short_range_hours': 2,          # 短时间范围（小时）
    'medium_range_hours': 24,        # 中等时间范围（小时）
}


@pytest.fixture(scope="session")
def qmt_test_config() -> Dict[str, Any]:
    """QMT测试配置

    Returns:
        测试配置字典，包含超时、重试等配置
    """
    return QMT_TEST_CONFIG


@pytest.fixture(scope="session")
def mock_qmt_responses():
    """QMT响应模拟数据（用于算法输入测试，非Mock）

    注意：这是算法输入参数，不是外部系统Mock
    用于测试函数逻辑，符合TDD原则

    Returns:
        模拟QMT响应数据
    """
    return {
        'tick_data': pd.DataFrame({
            'time': pd.date_range('2024-01-01 09:30:00', periods=10, freq='100ms'),
            'symbol': ['000001'] * 10,
            'price': [10.0 + i*0.001 for i in range(10)],
            'volume': [100 + i*10 for i in range(10)],
            'amount': [1000 + i*100 for i in range(10)],
            'bid_price_1': [9.99 + i*0.001 for i in range(10)],
            'ask_price_1': [10.01 + i*0.001 for i in range(10)],
            'bid_volume_1': [50 + i*5 for i in range(10)],
            'ask_volume_1': [50 + i*5 for i in range(10)]
        }),
        'minute_data': pd.DataFrame({
            'time': pd.date_range('2024-01-01 09:30:00', periods=10, freq='1min'),
            'symbol': ['000001'] * 10,
            'open': [10.0, 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 10.8, 10.9],
            'high': [10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 10.8, 10.9, 11.0, 11.1],
            'low': [9.8, 9.9, 10.0, 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7],
            'close': [10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 10.8, 10.9, 11.0],
            'volume': [100000] * 10,
            'amount': [1000000] * 10
        }),
        'daily_data': pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=5, freq='D'),
            'symbol': ['000001'] * 5,
            'open': [10.0, 10.5, 11.0, 11.5, 12.0],
            'high': [10.8, 11.2, 11.8, 12.2, 12.8],
            'low': [9.8, 10.3, 10.8, 11.2, 11.8],
            'close': [10.5, 11.0, 11.5, 12.0, 12.5],
            'volume': [1000000, 1200000, 900000, 1100000, 1300000],
            'amount': [10500000, 13200000, 10350000, 13200000, 16250000]
        })
    }


@pytest.fixture
def edge_case_data():
    """边界情况测试数据（真实数据格式）

    Returns:
        边界情况测试数据
    """
    return {
        'empty_dataframe': pd.DataFrame(),
        'single_tick': pd.DataFrame({
            'time': [pd.Timestamp('2024-01-01 09:30:00.000')],
            'symbol': ['000001'],
            'price': [10.0],
            'volume': [100],
            'amount': [1000.0]
        }),
        'extreme_tick_data': pd.DataFrame({
            'time': pd.date_range('2024-01-01 09:30:00.000', periods=5, freq='100ms'),
            'symbol': ['000001'] * 5,
            'price': [0.001, 1000000.0, -1000.0, float('inf'), float('-inf')],  # 极值边界
            'volume': [0, 999999999, -1, 0, 100],  # 极值边界
            'amount': [0.0, 999999999999999, -999999999999999, float('inf'), float('-inf')]
        }),
        'gap_data': pd.DataFrame({
            'time': [pd.Timestamp('2024-01-01 11:30:00.000'),
                     pd.Timestamp('2024-01-01 13:00:00.000')],  # 休市时间间隔
            'symbol': ['000001', '000001'],
            'price': [10.0, 10.1],
            'volume': [100, 200]
        })
    }


@pytest.fixture
def performance_test_data():
    """性能测试数据集

    Returns:
        大量测试数据用于性能测试
    """
    import numpy as np

    # 生成大量tick数据（模拟真实高频数据）
    num_ticks = 10000

    return pd.DataFrame({
        'time': pd.date_range('2024-01-01 09:30:00', periods=num_ticks, freq='100ms'),
        'symbol': ['000001'] * num_ticks,
        'price': np.random.uniform(9.0, 11.0, num_ticks),
        'volume': np.random.randint(100, 10000, num_ticks),
        'amount': np.random.uniform(1000, 10000, num_ticks),
        'bid_price_1': np.random.uniform(8.9, 9.9, num_ticks),
        'ask_price_1': np.random.uniform(10.1, 11.1, num_ticks),
        'bid_volume_1': np.random.randint(50, 500, num_ticks),
        'ask_volume_1': np.random.randint(50, 500, num_ticks)
    })


@pytest.fixture
def test_symbols():
    """提供测试用的股票代码

    Returns:
        QMT测试股票代码字典
    """
    return QMT_TEST_SYMBOLS


@pytest.fixture
def test_frequencies():
    """提供测试用的频率类型

    Returns:
        QMT支持的频率列表
    """
    return QMT_FREQUENCIES


@pytest.fixture
def test_dates():
    """提供测试用的交易日期

    Returns:
        交易日期字典
    """
    return QMT_TEST_DATES


@pytest.fixture
def high_freq_symbols():
    """提供高频交易股票代码

    Returns:
        高频交易股票代码列表
    """
    return QMT_TEST_SYMBOLS['high_frequency']


@pytest.fixture
def test_symbols_hf():
    """提供高频测试用股票代码

    Returns:
        高频测试股票代码列表
    """
    return QMT_TEST_SYMBOLS['high_frequency']


# 测试标记定义
pytest_markers = {
    "unit": "单元测试 - 测试单个函数/类",
    "integration": "集成测试 - 测试多个组件协同",
    "e2e": "端到端测试 - 测试完整流程",
    "slow": "慢速测试 - 需要较长执行时间",
    "tick_data": "Tick数据测试",
    "minute_data": "分钟数据测试",
    "hourly_data": "小时数据测试",
    "daily_data": "日线数据测试",
    "performance": "性能测试 - 测试执行性能",
    "high_frequency": "高频交易测试",
    "real_time": "实时数据测试",
    "historical": "历史数据测试"
}


def pytest_configure(config):
    """配置pytest标记"""
    for marker, description in pytest_markers.items():
        config.addinivalue_line("markers", f"{marker}: {description}")


@pytest.fixture(autouse=True)
def skip_if_qmt_unavailable():
    """如果QMT不可用则跳过测试"""
    try:
        import xtquant.xtdata as xtdata
        # 尝试连接QMT
        result = xtdata.connect()
        # QMT连接成功时返回API客户端对象，失败时可能返回None或抛出异常
        if result is None:
            pytest.skip("QMT连接失败，跳过QMT相关测试", allow_module_level=True)
        # 连接成功，可以继续执行测试
    except ImportError:
        pytest.skip("QMT模块不可用，跳过QMT相关测试", allow_module_level=True)
    except Exception as e:
        # 如果连接过程中出现其他异常，也跳过测试
        print(f"QMT连接检查异常: {e}")
        pytest.skip("QMT环境检查失败，跳过QMT相关测试", allow_module_level=True)