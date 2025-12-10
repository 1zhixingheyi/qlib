"""
Tushare数据收集器测试套件
遵循TDD原则，使用真实数据进行全面测试
"""

import os
import sys
from pathlib import Path

# 添加项目路径
TEST_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TEST_DIR.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "scripts" / "data_collector"))

# 测试环境配置
TUSHARE_TEST_TOKEN = os.getenv('TUSHARE_TEST_TOKEN')
TUSHARE_TEST_POINTS_LEVEL = os.getenv('TUSHARE_TEST_POINTS_LEVEL', '2000')