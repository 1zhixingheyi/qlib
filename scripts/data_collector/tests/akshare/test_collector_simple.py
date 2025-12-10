"""
简单的AKShare测试 - 用于验证测试框架
"""

import pytest
import pandas as pd
import os
from unittest.mock import patch, MagicMock
from datetime import datetime

# 导入被测试模块
import sys
from pathlib import Path

# 添加akshare收集器路径
akshare_collector_path = Path(__file__).parent.parent
sys.path.append(str(akshare_collector_path))

# 使用临时的测试模块
try:
    from collector_test import SimpleCollector
    COLLECTOR_AVAILABLE = True
except ImportError:
    COLLECTOR_AVAILABLE = False
    pytest.skip("测试收集器模块不可用", allow_module_level=True)


class TestSimpleCollector:
    """简单收集器测试类"""

    @pytest.fixture
    def collector(self):
        """创建简单收集器实例"""
        return SimpleCollector(save_dir="test")

    def test_collector_initialization(self, collector):
        """测试收集器初始化"""
        assert collector is not None
        assert collector.save_dir == "test"
        assert collector.region == "CN"
        assert collector.max_workers == 4
        assert collector.delay == 0.1

    def test_download_data(self, collector):
        """测试下载数据"""
        instruments = ["000001.SZ", "000002.SZ"]
        start_date = "2024-01-01"
        end_date = "2024-01-02"

        result = collector.download_data(instruments, start_date, end_date)

        # 验证返回的是DataFrame
        assert isinstance(result, pd.DataFrame)

    def test_different_instruments(self, collector):
        """测试不同的股票代码"""
        test_cases = [
            ["000001.SZ"],
            ["000001.SZ", "000002.SZ"],
            []
        ]

        for instruments in test_cases:
            result = collector.download_data(instruments, "2024-01-01", "2024-01-02")
            assert isinstance(result, pd.DataFrame)

    def test_date_parameters(self, collector):
        """测试不同的日期参数"""
        test_dates = [
            ("2024-01-01", "2024-01-02"),
            ("2023-12-01", "2023-12-31"),
            ("2024-01-01", "2024-01-01"),
        ]

        for start_date, end_date in test_dates:
            result = collector.download_data(["000001.SZ"], start_date, end_date)
            assert isinstance(result, pd.DataFrame)