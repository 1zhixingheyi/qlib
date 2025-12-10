# 临时的collector修复版本 - 用于测试
# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

import abc
import sys
import time
import datetime
import importlib
from abc import ABC
from pathlib import Path
from typing import Iterable, List, Optional

import fire
import numpy as np
import pandas as pd
from loguru import logger
from dateutil.tz import tzlocal

import qlib
from qlib.data import D
from qlib.utils import code_to_fname, fname_to_code, exists_qlib_data
from qlib.constant import REG_CN as REGION_CN

# 尝试导入AKShare,如果失败则给出警告
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    logger.warning("AKShare not installed. Please install with: pip install akshare")
    AKSHARE_AVAILABLE = False

# 导入基础收集器
from ..base_collector import BaseCollector

# 为了测试，创建一个简单的版本
class AKShareCollectorCN1d(BaseCollector):
    """AKShare中国A股日线数据收集器"""

    def __init__(self, save_dir=None):
        super().__init__(save_dir=save_dir)
        self.region = "CN"
        self.max_workers = 4
        self.delay = 0.1

    def download_index_data(self):
        """下载指数数据"""
        pass

    def get_instrument_list(self):
        """获取股票列表"""
        return ["000001.SZ", "000002.SZ"]

    def download_data(self, instruments, start_date, end_date):
        """下载数据"""
        return pd.DataFrame()


# 简单的测试版本
class SimpleCollector:
    """简单的测试收集器"""

    def __init__(self, save_dir=None):
        self.save_dir = save_dir or "test"
        self.region = "CN"
        self.max_workers = 4
        self.delay = 0.1

    def download_data(self, instruments, start_date, end_date):
        """下载数据"""
        return pd.DataFrame()


if __name__ == "__main__":
    fire.Fire({
        "cn": SimpleCollector,
    })