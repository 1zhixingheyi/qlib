# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
Tushare配置模块

管理Tushare API的配置信息和环境变量
"""

import os
from typing import Optional
from pathlib import Path


class TushareConfig:
    """Tushare配置类"""

    def __init__(self):
        """初始化配置"""
        self._load_env()
        self._validate_config()

    def _load_env(self):
        """加载环境变量"""
        # 从.env文件加载
        env_file = Path(os.getcwd()) / '.env'
        if env_file.exists():
            with open(env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ[key] = value.strip()

        # 加载配置项
        self.token = os.getenv('TUSHARE_TOKEN')
        self.api_url = os.getenv('TUSHARE_API_URL', 'https://api.tushare.pro')
        self.points_per_minute = int(os.getenv('TUSHARE_POINTS_PER_MINUTE', '200'))

        # 数据存储配置
        self.data_dir = Path(os.getenv('TUSHARE_DATA_DIR', './tushare_data'))
        self.cache_dir = Path(os.getenv('TUSHARE_CACHE_DIR', './tushare_cache'))

        # 请求限制配置
        self.request_delay = float(os.getenv('REQUEST_DELAY', '0.2'))
        self.max_retries = int(os.getenv('MAX_RETRIES', '3'))
        self.timeout = int(os.getenv('TIMEOUT', '30'))

        # 日志配置
        self.log_level = os.getenv('TUSHARE_LOG_LEVEL', 'INFO')
        self.log_file = os.getenv('TUSHARE_LOG_FILE', './tushare_api.log')

    def _validate_config(self):
        """验证配置"""
        if not self.token:
            raise ValueError("TUSHARE_TOKEN环境变量未设置，请在.env文件中配置")

        if len(self.token) != 40:
            raise ValueError("Tushare token长度不正确，应为40个字符")

        # 创建必要的目录
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get_api_params(self) -> dict:
        """获取API参数"""
        return {
            'token': self.token,
            'api_url': self.api_url,
            'points_per_minute': self.points_per_minute,
            'request_delay': self.request_delay,
            'max_retries': self.max_retries,
            'timeout': self.timeout
        }

    def __str__(self) -> str:
        """字符串表示"""
        return f"TushareConfig(data_dir={self.data_dir}, token_set={bool(self.token)})"


# 全局配置实例
config = TushareConfig()