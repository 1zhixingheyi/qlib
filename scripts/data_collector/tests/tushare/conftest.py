"""
Tushare测试配置和共享fixture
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
tushare_collector_path = Path(__file__).parent.parent
sys.path.append(str(tushare_collector_path))

# 尝试导入dotenv以加载.env文件
try:
    from dotenv import load_dotenv
    env_file = Path(__file__).parent.parent.parent.parent / '.env'
    if env_file.exists():
        load_dotenv(env_file)
        print(f"✅ 已加载环境配置: {env_file}")
    else:
        print(f"⚠️ 环境配置文件不存在: {env_file}")
except ImportError:
    print("⚠️ python-dotenv未安装，尝试手动加载环境变量")
    # 手动加载.env文件
    env_file = Path(__file__).parent.parent.parent.parent / '.env'
    if env_file.exists():
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()
        print(f"✅ 手动加载环境配置成功")
    else:
        print(f"❌ 环境配置文件不存在: {env_file}")

# Tushare测试环境配置
TUSHARE_TEST_TOKEN = os.getenv('TUSHARE_TEST_TOKEN')
TUSHARE_TEST_POINTS_LEVEL = os.getenv('TUSHARE_TEST_POINTS_LEVEL', '2000')

# 真实测试股票代码（确保这些股票有充足的历史数据）
REAL_TEST_SYMBOLS = {
    '000001.SZ': '平安银行',  # 银行股，历史悠久
    '600000.SH': '浦发银行',  # 银行股，活跃度高
    '000002.SZ': '万科A',     # 地产股，数据完整
    '300001.SZ': '特锐德',     # 创业板龙头
    '600036.SH': '招商银行',  # 银行股，流动性好
}

# 测试时间范围（使用最近的历史数据）
TEST_DATE_RANGE = {
    'recent_trade_date': '20241210',  # 最近交易日
    'start_date': '20240101',          # 今年开始
    'end_date': '20241201',            # 最近一个月
    'month_range': '202411',           # 单月测试
}


@pytest.fixture(scope="session")
def tushare_test_config() -> Dict[str, Any]:
    """Tushare测试配置

    Returns:
        测试配置字典，包含token、积分层级等
    """
    if not TUSHARE_TEST_TOKEN:
        pytest.skip("TUSHARE_TEST_TOKEN环境变量未设置，跳过Tushare测试")

    return {
        'token': TUSHARE_TEST_TOKEN,
        'points_level': int(TUSHARE_TEST_POINTS_LEVEL),
        'api_base_url': 'https://api.tushare.pro',
        'timeout': 30,
        'max_retries': 3,
    }


@pytest.fixture(scope="session")
def real_tushare_client(tushare_test_config):
    """真实的Tushare客户端

    Args:
        tushare_test_config: 测试配置

    Returns:
        已初始化的Tushare客户端
    """
    import tushare as ts

    # 使用真实token初始化客户端
    client = ts.pro_api(tushare_test_config['token'])

    # 验证客户端可用性
    try:
        # 调用基础API验证连接
        df = client.trade_cal(exchange='SSE', start_date='20241201', end_date='20241201')
        if df.empty:
            pytest.fail("无法获取交易日历数据，Tushare客户端不可用")
    except Exception as e:
        pytest.fail(f"Tushare客户端初始化失败: {e}")

    return client


@pytest.fixture
def real_test_symbol():
    """提供真实测试股票代码

    Returns:
        真实股票代码
    """
    return list(REAL_TEST_SYMBOLS.keys())[0]  # 返回第一个测试股票


@pytest.fixture
def real_test_symbols():
    """提供所有真实测试股票代码

    Returns:
        真实测试股票代码列表
    """
    return list(REAL_TEST_SYMBOLS.keys())


@pytest.fixture
def real_market_data(real_tushare_client, real_test_symbol):
    """获取真实市场数据

    Args:
        real_tushare_client: Tushare客户端
        real_test_symbol: 测试股票代码

    Returns:
        真实市场数据DataFrame
    """
    # 获取最近的日线数据
    df = real_tushare_client.daily(
        ts_code=real_test_symbol,
        start_date=TEST_DATE_RANGE['start_date'],
        end_date=TEST_DATE_RANGE['end_date']
    )

    if df.empty:
        pytest.fail(f"无法获取 {real_test_symbol} 的市场数据")

    return df


@pytest.fixture
def real_financial_data(real_tushare_client, real_test_symbol):
    """获取真实财务数据

    Args:
        real_tushare_client: Tushare客户端
        real_test_symbol: 测试股票代码

    Returns:
        真实财务数据DataFrame
    """
    try:
        # 获取最近季度的财务指标
        df = real_tushare_client.fina_indicator(
            ts_code=real_test_symbol,
            start_date=TEST_DATE_RANGE['start_date'],
            end_date=TEST_DATE_RANGE['end_date']
        )

        if df.empty:
            pytest.warning(f"无法获取 {real_test_symbol} 的财务数据")
            return None

        return df
    except Exception as e:
        pytest.warning(f"获取财务数据时出现异常: {e}")
        return None


@pytest.fixture
def real_board_data(real_tushare_client):
    """获取真实打板数据

    Args:
        real_tushare_client: Tushare客户端

    Returns:
        真实龙虎榜数据DataFrame
    """
    try:
        # 获取最近的龙虎榜数据
        df = real_tushare_client.top_list(
            trade_date=TEST_DATE_RANGE['recent_trade_date']
        )

        if df.empty:
            pytest.warning(f"{TEST_DATE_RANGE['recent_trade_date']} 无龙虎榜数据")
            return None

        return df
    except Exception as e:
        pytest.warning(f"获取龙虎榜数据时出现异常: {e}")
        return None


@pytest.fixture
def test_trade_dates():
    """提供测试用的交易日期

    Returns:
        交易日期字典
    """
    return TEST_DATE_RANGE


@pytest.fixture
def mock_api_responses():
    """API响应模拟数据（用于算法输入测试，非Mock）

    注意：这是算法输入参数，不是外部系统Mock
    用于测试函数逻辑，符合TDD原则

    Returns:
        模拟API响应数据
    """
    return {
        'daily_data': pd.DataFrame({
            'ts_code': ['000001.SZ', '000001.SZ', '000001.SZ'],
            'trade_date': ['20241210', '20241209', '20241208'],
            'open': [10.0, 10.5, 11.0],
            'high': [10.8, 11.2, 11.5],
            'low': [9.8, 10.3, 10.8],
            'close': [10.5, 11.0, 11.2],
            'vol': [1000000, 1200000, 900000],
            'amount': [10500000, 13200000, 10080000]
        }),
        'financial_indicators': pd.DataFrame({
            'ts_code': ['000001.SZ'],
            'ann_date': ['20240930'],
            'end_date': ['20240930'],
            'pe': [15.5],
            'pb': [1.2],
            'ps': [3.8],
            'roe': [0.12],
            'debt_to_assets': [0.85]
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
            'ts_code': ['000001.SZ'],
            'close': [0.0],  # 零价格边界
            'vol': [1],      # 最小成交量
            'amount': [0.0]  # 零成交额
        }),
        'extreme_values': pd.DataFrame({
            'ts_code': ['000001.SZ'],
            'close': [999999.0],  # 极高价格
            'vol': [999999999999],  # 极高成交量
            'amount': [999999999999999]  # 极高成交额
        }),
        'null_values': pd.DataFrame({
            'ts_code': ['000001.SZ'],
            'close': [None],  # 空值边界
            'vol': [pd.NaT],  # NaT边界
            'amount': [float('inf')]  # 无穷大边界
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
    num_records = 10000
    symbols = [f"{i:06d}.{'SZ' if i % 2 == 0 else 'SH'}"
               for i in range(600000, 600000 + num_records)]

    return pd.DataFrame({
        'ts_code': symbols,
        'trade_date': ['20241210'] * num_records,
        'open': np.random.uniform(5, 50, num_records),
        'high': np.random.uniform(6, 60, num_records),
        'low': np.random.uniform(4, 48, num_records),
        'close': np.random.uniform(5, 50, num_records),
        'vol': np.random.randint(1000, 10000000, num_records),
        'amount': np.random.uniform(10000, 500000000, num_records)
    })


# 测试标记定义
pytest_markers = {
    "unit": "单元测试 - 测试单个函数/类",
    "integration": "集成测试 - 测试多个组件协同",
    "e2e": "端到端测试 - 测试完整流程",
    "slow": "慢速测试 - 需要较长执行时间",
    "real_data": "真实数据测试 - 必须使用真实API",
    "performance": "性能测试 - 测试执行性能",
    "points_2000": "2000积分权限测试",
    "points_5000": "5000积分权限测试",
    "points_8000": "8000积分权限测试"
}


def pytest_configure(config):
    """配置pytest标记"""
    for marker, description in pytest_markers.items():
        config.addinivalue_line("markers", f"{marker}: {description}")


def pytest_collection_modifyitems(config, items):
    """根据积分层级标记测试"""
    points_level = int(TUSHARE_TEST_POINTS_LEVEL)

    for item in items:
        # 如果测试需要特定积分层级而当前积分不够，跳过测试
        if points_level < 5000 and "points_5000" in item.keywords:
            item.add_marker(pytest.mark.skip("需要5000积分权限"))
        if points_level < 8000 and "points_8000" in item.keywords:
            item.add_marker(pytest.mark.skip("需要8000积分权限"))