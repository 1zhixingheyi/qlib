#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Data Collector测试配置文件
统一的pytest fixtures和配置
"""

import sys
import os
from pathlib import Path
import pytest
from dotenv import load_dotenv

# 项目路径配置
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
DATA_COLLECTOR_DIR = SCRIPTS_DIR / "data_collector"

def pytest_configure(config):
    """pytest初始化时的配置"""
    # 加载环境变量
    env_files = [
        PROJECT_ROOT / ".env.data",
        PROJECT_ROOT / ".env.test",
        PROJECT_ROOT / ".env"
    ]

    for env_file in env_files:
        if env_file.exists():
            load_dotenv(env_file)
            break

@pytest.fixture(scope="session")
def project_paths():
    """提供项目路径信息"""
    return {
        'project_root': PROJECT_ROOT,
        'scripts_dir': SCRIPTS_DIR,
        'data_collector_dir': DATA_COLLECTOR_DIR
    }

@pytest.fixture(scope="session")
def environment_config():
    """环境配置fixture"""
    return {
        'tushare_token': os.getenv('TUSHARE_TOKEN'),
        'tushare_points_level': int(os.getenv('TUSHARE_POINTS_LEVEL', '2000')),
        'akshare_save_dir': os.getenv('AKSHARE_SAVE_DIR'),
        'qmt_path': os.getenv('QMT_PATH')
    }

@pytest.fixture(scope="session")
def clean_import_environment():
    """提供干净的导入环境，避免第三方库冲突"""
    original_path = sys.path.copy()

    yield

    # 恢复原始路径
    sys.path[:] = original_path

@pytest.fixture(scope="session")
def isolated_tushare_import():
    """为Tushare测试提供隔离的导入环境"""
    import sys
    import importlib

    # 备份原始状态
    original_path = sys.path.copy()
    original_modules = sys.modules.copy()

    # 清理冲突路径
    conflicting_paths = [
        path for path in sys.path[:]
        if 'data_collector' in str(path) or 'scripts' in str(path)
    ]

    for path in conflicting_paths:
        if path in sys.path:
            sys.path.remove(path)

    # 清理模块缓存
    tushare_modules = [
        name for name in sys.modules.keys()
        if name.startswith('tushare') or name == 'tests.tushare'
    ]

    for module_name in tushare_modules:
        if module_name in sys.modules:
            del sys.modules[module_name]

    try:
        # 现在可以安全导入
        import tushare as ts
        yield ts
    finally:
        # 恢复原始环境
        sys.path[:] = original_path
        sys.modules.clear()
        sys.modules.update(original_modules)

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

@pytest.fixture
def sample_symbols():
    """提供测试用股票代码"""
    return list(TEST_SYMBOLS.keys())[:3]

@pytest.fixture
def all_test_symbols():
    """提供所有测试股票代码"""
    return list(TEST_SYMBOLS.keys())

@pytest.fixture
def test_date_range():
    """提供测试日期范围"""
    return TEST_DATES