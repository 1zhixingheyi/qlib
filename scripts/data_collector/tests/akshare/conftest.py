"""
AKShare测试配置和共享fixture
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
akshare_collector_path = Path(__file__).parent.parent.parent
sys.path.append(str(akshare_collector_path))

# AKShare测试环境配置
AKSHARE_TEST_CONFIG = {
    'timeout': 30,
    'max_retries': 3,
    'request_delay': 1.0,  # AKShare建议的请求延迟
}

# 真实测试股票代码（确保这些股票有充足的历史数据）
AKSHARE_TEST_SYMBOLS = {
    'CN': ['000001', '600000', '000002', '300001', '600036'],  # A股
    'US': ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'NVDA'],          # 美股
    'HK': ['00700', '00941', '03690', '01810', '00005'],  # 港股
}

# 测试时间范围（使用最近的历史数据）
AKSHARE_TEST_DATES = {
    'recent_date': '2024-01-01',      # 最近日期
    'start_date': '2023-01-01',      # 今年开始
    'end_date': '2024-01-01',        # 最近日期
    'month_range': '2023-12',         # 单月测试
}


@pytest.fixture(scope="session")
def akshare_test_config() -> Dict[str, Any]:
    """AKShare测试配置

    Returns:
        测试配置字典，包含超时、重试等配置
    """
    return AKSHARE_TEST_CONFIG


@pytest.fixture(scope="session")
def mock_akshare_responses():
    """AKShare响应模拟数据（用于算法输入测试，非Mock）

    注意：这是算法输入参数，不是外部系统Mock
    用于测试函数逻辑，符合TDD原则

    Returns:
        模拟AKShare响应数据
    """
    return {
        'daily_data_cn': pd.DataFrame({
            '日期': ['2024-01-01', '2024-01-02', '2024-01-03'],
            '股票代码': ['000001', '000001', '000001'],
            '开盘': [10.0, 10.5, 11.0],
            '最高': [10.8, 11.2, 11.5],
            '最低': [9.8, 10.3, 10.8],
            '收盘': [10.5, 11.0, 11.2],
            '成交量': [1000000, 1200000, 900000],
            '成交额': [10500000, 13200000, 10080000]
        }),
        'daily_data_us': pd.DataFrame({
            'Date': ['2024-01-01', '2024-01-02', '2024-01-03'],
            'Open': [150.0, 152.0, 155.0],
            'High': [155.0, 158.0, 160.0],
            'Low': [148.0, 151.0, 153.0],
            'Close': [154.0, 157.0, 159.0],
            'Volume': [50000000, 60000000, 45000000]
        }),
        'minute_data': pd.DataFrame({
            'datetime': pd.date_range('2024-01-01 09:30:00', periods=10, freq='1min'),
            'symbol': ['000001'] * 10,
            'open': [10.0] * 10,
            'high': [10.2] * 10,
            'low': [9.9] * 10,
            'close': [10.1] * 10,
            'volume': [100000] * 10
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
        'single_row_data': pd.DataFrame({
            '日期': ['2024-01-01'],
            '股票代码': ['000001'],
            '收盘': [0.0],  # 零价格边界
            '成交量': [1],      # 最小成交量
            '成交额': [0.0]  # 零成交额
        }),
        'extreme_values': pd.DataFrame({
            '日期': ['2024-01-01'],
            '股票代码': ['000001'],
            '收盘': [999999.0],  # 极高价格
            '成交量': [999999999999],  # 极高成交量
            '成交额': [999999999999999]  # 极高成交额
        }),
        'null_values': pd.DataFrame({
            '日期': ['2024-01-01'],
            '股票代码': ['000001'],
            '收盘': [None],  # 空值边界
            '成交量': [0],    # 零值边界
            '成交额': [float('inf')]  # 无穷大边界
        })
    }


@pytest.fixture
def performance_test_data():
    """性能测试数据集

    Returns:
        大量测试数据用于性能测试
    """
    import numpy as np

    # 生成大量测试数据（模拟真实数据结构）
    num_records = 5000

    return pd.DataFrame({
        '日期': pd.date_range('2023-01-01', periods=num_records, freq='D'),
        '股票代码': [f"{i:06d}.{'SZ' if i % 2 == 0 else 'SH'}"
                    for i in range(600000, 600000 + num_records)],
        '开盘': np.random.uniform(5, 50, num_records),
        '最高': np.random.uniform(6, 60, num_records),
        '最低': np.random.uniform(4, 48, num_records),
        '收盘': np.random.uniform(5, 50, num_records),
        '成交量': np.random.randint(1000, 10000000, num_records),
        '成交额': np.random.uniform(10000, 500000000, num_records)
    })


@pytest.fixture
def test_cn_symbols():
    """提供测试用的A股代码

    Returns:
        A股测试股票代码列表
    """
    return AKSHARE_TEST_SYMBOLS['CN'][:3]  # 返回前3只用于快速测试


@pytest.fixture
def test_us_symbols():
    """提供测试用的美股代码

    Returns:
        美股测试股票代码列表
    """
    return AKSHARE_TEST_SYMBOLS['US'][:3]  # 返回前3只用于快速测试


@pytest.fixture
def test_hk_symbols():
    """提供测试用的港股代码

    Returns:
        港股测试股票代码列表
    """
    return AKSHARE_TEST_SYMBOLS['HK'][:3]  # 返回前3只用于快速测试


@pytest.fixture
def test_dates():
    """提供测试用的交易日期

    Returns:
        交易日期字典
    """
    return AKSHARE_TEST_DATES


# 测试标记定义
pytest_markers = {
    "unit": "单元测试 - 测试单个函数/类",
    "integration": "集成测试 - 测试多个组件协同",
    "e2e": "端到端测试 - 测试完整流程",
    "slow": "慢速测试 - 需要较长执行时间",
    "region_cn": "中国A股测试",
    "region_us": "美股测试",
    "region_hk": "港股测试",
    "daily_data": "日线数据测试",
    "minute_data": "分钟数据测试",
    "performance": "性能测试 - 测试执行性能"
}


def pytest_configure(config):
    """配置pytest标记"""
    for marker, description in pytest_markers.items():
        config.addinivalue_line("markers", f"{marker}: {description}")