#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare数据下载系统启动脚本
便捷的命令行入口点

Author: Claude Code Assistant
Date: 2025-01-11
Version: 2.0
"""

import sys
from pathlib import Path

# 添加tushare目录到路径
tushare_dir = Path(__file__).parent / "tushare"
sys.path.insert(0, str(tushare_dir))

# 导入并运行主程序
from tushare_main import main

if __name__ == "__main__":
    sys.exit(main())