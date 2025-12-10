# -*- coding: utf-8 -*-
"""
Tushare数据收集器模块
"""

from .collector import TushareCollector, TushareCollectorHS300, create_tushare_collector, download_with_tushare

__all__ = [
    'TushareCollector',
    'TushareCollectorHS300',
    'create_tushare_collector',
    'download_with_tushare'
]