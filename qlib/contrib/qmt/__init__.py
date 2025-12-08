# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT (迅投MiniQMT) 数据源和交易接口集成模块

本模块提供了QMT量化交易平台与qlib的完整集成，包括：
1. QMT数据提供者 - 高频行情数据获取
2. QMT交易接口 - 实盘交易执行
3. 数据转换器 - QMT格式到qlib格式的转换
4. 策略适配器 - qlib策略到QMT交易的适配
"""

from .data_provider import QMTDataProvider
from .trader import QMTTrader
from .adapter import QMTStrategyAdapter

__all__ = [
    "QMTDataProvider",
    "QMTTrader",
    "QMTStrategyAdapter"
]