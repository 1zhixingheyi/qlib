#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据收集器统一配置管理器
从.env文件读取所有配置项，提供统一的配置接口

Author: Claude Code Assistant
Date: 2024-12-10
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any
from loguru import logger


class ConfigManager:
    """数据收集器配置管理器"""

    def __init__(self, env_file: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            env_file: .env文件路径，默认为项目根目录下的.env
        """
        if env_file is None:
            # 获取项目根目录
            self.project_root = Path(__file__).parent.parent.parent
            env_file = self.project_root / ".env"

        self.env_file = Path(env_file)
        self._load_env()
        self._validate_config()

    def _load_env(self):
        """加载.env文件"""
        if not self.env_file.exists():
            logger.warning(f".env文件不存在: {self.env_file}")
            return

        try:
            with open(self.env_file, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()

                    # 跳过空行和注释
                    if not line or line.startswith('#'):
                        continue

                    # 解析键值对
                    if '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip()

                        # 移除引号
                        if value.startswith('"') and value.endswith('"'):
                            value = value[1:-1]
                        elif value.startswith("'") and value.endswith("'"):
                            value = value[1:-1]

                        os.environ[key] = value
                    else:
                        logger.warning(f".env文件第{line_num}行格式错误: {line}")

            logger.info(f"成功加载配置文件: {self.env_file}")

        except Exception as e:
            logger.error(f"加载.env文件失败: {e}")
            raise

    def _validate_config(self):
        """验证关键配置项"""
        critical_configs = [
            'QLIB_DATA_DIR',
        ]

        missing_configs = []
        for config in critical_configs:
            if not self.get(config):
                missing_configs.append(config)

        if missing_configs:
            logger.warning(f"缺少关键配置项: {missing_configs}")

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项

        Args:
            key: 配置键名
            default: 默认值

        Returns:
            配置值
        """
        return os.getenv(key, default)

    def get_int(self, key: str, default: int = 0) -> int:
        """获取整数配置"""
        try:
            return int(self.get(key, str(default)))
        except (ValueError, TypeError):
            logger.warning(f"配置项 {key} 转换为整数失败，使用默认值: {default}")
            return default

    def get_float(self, key: str, default: float = 0.0) -> float:
        """获取浮点数配置"""
        try:
            return float(self.get(key, str(default)))
        except (ValueError, TypeError):
            logger.warning(f"配置项 {key} 转换为浮点数失败，使用默认值: {default}")
            return default

    def get_bool(self, key: str, default: bool = False) -> bool:
        """获取布尔配置"""
        value = self.get(key, str(default)).lower()
        return value in ('true', '1', 'yes', 'on')

    def get_path(self, key: str, default: Optional[str] = None) -> Path:
        """获取路径配置"""
        path_str = self.get(key, default)
        if path_str is None:
            raise ValueError(f"路径配置 {key} 未设置")

        # 转换为Path对象并展开用户目录
        path = Path(path_str).expanduser()

        # 如果是相对路径，则相对于项目根目录
        if not path.is_absolute():
            path = self.project_root / path

        return path

    def get_tushare_config(self) -> Dict[str, Any]:
        """获取Tushare配置"""
        return {
            'token': self.get('TUSHARE_TOKEN'),
            'api_url': self.get('TUSHARE_API_URL', 'https://api.tushare.pro'),
            'points_per_minute': self.get_int('TUSHARE_POINTS_PER_MINUTE', 200),
            'data_dir': self.get_path('TUSHARE_DATA_DIR'),
            'cache_dir': self.get_path('TUSHARE_CACHE_DIR'),
            'log_level': self.get('TUSHARE_LOG_LEVEL', 'INFO'),
            'log_file': self.get('TUSHARE_LOG_FILE', 'logs/tushare/tushare_api.log'),
        }

    def get_qmt_config(self) -> Dict[str, Any]:
        """获取QMT配置"""
        return {
            'install_path': self.get_path('QMT_INSTALL_PATH'),
            'executable_path': self.get_path('QMT_PATH'),
            'data_dir': self.get_path('QMT_DATA_DIR'),
            'userdata_dir': self.get_path('QMT_USERDATA_DIR'),
            'connection_mode': self.get('QMT_CONNECTION_MODE', 'standard'),
            'port': self.get_int('QMT_PORT', 58610),
            'token': self.get('QMT_TOKEN'),
            'session_id': self.get_int('QMT_SESSION_ID', 6689),
            'client_id': self.get('QMT_CLIENT_ID', 'python_client_001'),
            'app_id': self.get('QMT_APP_ID', 'python_app_001'),
            'app_version': self.get('QMT_APP_VERSION', '1.0.0'),
            'account': self.get('QMT_ACCOUNT'),
            'password': self.get('QMT_PASSWORD'),
            'server_address': self.get('QMT_SERVER_ADDRESS', '127.0.0.1'),
            'server_port': self.get_int('QMT_SERVER_PORT', 58610),
            'service_tag': self.get('QMT_SERVICE_TAG', 'sp3'),
        }

    def get_default_download_config(self) -> Dict[str, Any]:
        """获取默认下载配置"""
        return {
            'start_date': self.get('DEFAULT_START_DATE', '20240101'),
            'end_date': self.get('DEFAULT_END_DATE', '20241231'),
            'periods': self.get('DEFAULT_PERIODS', '1d'),
            'markets': self.get('DEFAULT_MARKETS', '沪深A股'),
            'count': self.get_int('DEFAULT_COUNT', 100),
        }

    def get_global_settings(self) -> Dict[str, Any]:
        """获取全局设置"""
        return {
            'qlib_data_dir': self.get_path('QLIB_DATA_DIR'),
            'request_delay': self.get_float('REQUEST_DELAY', 0.2),
            'max_retries': self.get_int('MAX_RETRIES', 3),
            'timeout': self.get_int('TIMEOUT', 30),
            'script_log_dir': self.get('SCRIPT_LOG_DIR', 'logs/'),
        }

    def validate_tushare_config(self) -> bool:
        """验证Tushare配置"""
        config = self.get_tushare_config()

        if not config['token']:
            logger.warning("Tushare token未配置，部分功能可能受限")
            return False

        if not config['data_dir']:
            logger.error("Tushare数据目录未配置")
            return False

        return True

    def validate_qmt_config(self) -> bool:
        """验证QMT配置"""
        config = self.get_qmt_config()

        if not config['install_path'].exists():
            logger.warning(f"QMT安装路径不存在: {config['install_path']}")

        if config['connection_mode'] not in ['standard', 'port', 'token']:
            logger.error(f"不支持的QMT连接模式: {config['connection_mode']}")
            return False

        return True

    def create_directories(self):
        """创建必要的目录"""
        directories = [
            self.get_path('TUSHARE_DATA_DIR') if self.get('TUSHARE_DATA_DIR') else None,
            self.get_path('TUSHARE_CACHE_DIR') if self.get('TUSHARE_CACHE_DIR') else None,
            self.get_path('QLIB_DATA_DIR') if self.get('QLIB_DATA_DIR') else None,
            Path(self.get('SCRIPT_LOG_DIR', 'logs/')) if self.get('SCRIPT_LOG_DIR') else None,
        ]

        for directory in directories:
            if directory is not None:
                try:
                    directory.mkdir(parents=True, exist_ok=True)
                    logger.debug(f"确保目录存在: {directory}")
                except Exception as e:
                    logger.warning(f"创建目录失败 {directory}: {e}")

    def print_config_summary(self):
        """打印配置摘要"""
        print("\n" + "="*60)
        print("📋 数据收集器配置摘要")
        print("="*60)

        # 全局设置
        global_config = self.get_global_settings()
        print(f"📁 Qlib数据目录: {global_config['qlib_data_dir']}")
        print(f"⏱️  请求延迟: {global_config['request_delay']}秒")
        print(f"🔄 最大重试: {global_config['max_retries']}次")

        # Tushare配置
        tushare_config = self.get_tushare_config()
        print(f"\n📊 Tushare配置:")
        print(f"   Token已配置: {'是' if tushare_config['token'] else '否'}")
        print(f"   每分钟积分限制: {tushare_config['points_per_minute']}")
        print(f"   数据目录: {tushare_config['data_dir']}")

        # QMT配置
        qmt_config = self.get_qmt_config()
        print(f"\n🏆 QMT配置:")
        print(f"   安装路径: {qmt_config['install_path']}")
        print(f"   连接模式: {qmt_config['connection_mode']}")
        print(f"   会话ID: {qmt_config['session_id']}")

        print("="*60)


# 全局配置管理器实例
_config_manager = None

def get_config_manager(env_file: Optional[str] = None) -> ConfigManager:
    """获取全局配置管理器实例"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager(env_file)
    return _config_manager

def reload_config(env_file: Optional[str] = None):
    """重新加载配置"""
    global _config_manager
    _config_manager = ConfigManager(env_file)


if __name__ == "__main__":
    # 测试配置管理器
    config = get_config_manager()
    config.print_config_summary()

    # 验证配置
    print("\n🔍 配置验证:")
    print(f"Tushare配置: {'✅' if config.validate_tushare_config() else '⚠️'}")
    print(f"QMT配置: {'✅' if config.validate_qmt_config() else '⚠️'}")

    # 创建目录
    print("\n📁 创建目录...")
    config.create_directories()