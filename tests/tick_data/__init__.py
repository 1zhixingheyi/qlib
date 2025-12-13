"""
A股Tick数据接口测试包

本包包含针对A股Tick数据接口的各种测试脚本和工具。

主要功能:
- AKShare数据接口测试
- Baostock数据接口测试
- Tushare数据接口测试
- 数据质量分析
- 性能对比测试

使用示例:
    from tests.tick_data import test_yesterday_tick
    test_yesterday_tick.main()

作者: Claude Code
创建时间: 2025-12-09
"""

__version__ = "1.0.0"
__author__ = "Claude Code"

# 导入主要测试模块
from . import test_tick_data_apis
from . import test_real_tick_data
from . import test_yesterday_tick

__all__ = [
    'test_tick_data_apis',
    'test_real_tick_data',
    'test_yesterday_tick'
]