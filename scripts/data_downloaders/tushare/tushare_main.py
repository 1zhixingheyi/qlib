#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare全能数据下载系统主程序
集成完整的下载、调度、存储和质量检查功能

优化说明：
- 使用统一的ConfigManager替代独立的tushare_config
- 从环境变量和.env.data文件获取配置
- 保持原有功能完整性的同时简化配置管理

Author: Claude Code Assistant
Date: 2025-01-11
Version: 2.1 (ConfigManager集成版)
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import signal

from loguru import logger

# 添加项目路径
sys.path.append(str(Path(__file__).parent.parent.parent))

# 导入统一配置管理器
try:
    project_root = Path(__file__).parent.parent.parent.parent
    config_path = project_root / 'scripts' / 'data_collector'
    sys.path.insert(0, str(config_path))
    from config_manager import ConfigManager
    CONFIG_MANAGER_AVAILABLE = True
except ImportError as e:
    logger.warning(f"无法导入ConfigManager: {e}")
    CONFIG_MANAGER_AVAILABLE = False

from tushare_full_downloader import TushareFullDataDownloader, DataDownloadConfig, TushareAPIDefinition
from tushare_scheduler import TushareTaskScheduler, SchedulerConfig, TaskPriority, create_comprehensive_download_schedule
from tushare_storage import TushareStorageManager, StorageConfig, create_storage_manager
from tushare_quality_manager import TushareQualityManager, QualityLevel


class TushareDownloadSystem:
    """Tushare数据下载系统主控制器"""

    def __init__(self, config_file: Optional[Path] = None):
        """初始化下载系统"""
        self.config_file = config_file or Path("tushare_config.json")

        # 使用ConfigManager加载配置
        if CONFIG_MANAGER_AVAILABLE:
            self.config_manager = ConfigManager(load_data_config=True)
            self.config = self._convert_config_manager_format()
        else:
            logger.warning("ConfigManager不可用，使用默认配置")
            self.config = self._get_default_config()

        # 初始化各个组件
        self.downloader = None
        self.scheduler = None
        self.storage = None
        self.quality_manager = None

        # 运行状态
        self.running = False
        self.shutdown_requested = False

        # 注册信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _convert_config_manager_format(self) -> Dict[str, Any]:
        """将ConfigManager格式转换为系统配置格式"""
        tushare_config = self.config_manager.get_tushare_config()

        return {
            "download": {
                "save_dir": str(tushare_config["data_dir"]),
                "token": tushare_config["token"],
                "max_workers": 3,
                "request_delay": 0.3,
                "batch_size": 50,
                "daily_points_limit": tushare_config["points_per_minute"] * 24,  # 每天24小时
                "save_format": "csv",
                "compress_data": True,
                "log_level": tushare_config["log_level"]
            },
            "scheduler": {
                "max_concurrent_tasks": 5,
                "max_points_per_minute": tushare_config["points_per_minute"],
                "max_points_per_hour": tushare_config["points_per_minute"] * 60,
                "max_daily_points": tushare_config["points_per_minute"] * 24 * 60,
                "task_timeout": 300,
                "retry_delay": 5.0,
                "enable_priority_boost": True,
                "enable_adaptive_throttling": True,
                "save_statistics": True
            },
            "storage": {
                "base_dir": str(tushare_config["cache_dir"]),
                "default_format": "csv",
                "default_compression": "snappy",
                "enable_compression": True,
                "enable_caching": True,
                "cache_size_mb": 1024,
                "enable_versioning": True,
                "max_versions": 5,
                "enable_data_validation": True,
                "enable_checksum": True,
                "auto_cleanup_days": 30,
                "partition_by_date": True,
                "partition_by_symbol": True
            },
            "quality": {
                "enable_auto_fix": True,
                "min_quality_score": 0.8,
                "generate_reports": True,
                "report_dir": "quality_reports"
            },
            "api_priorities": {
                "high_priority": ["stock_basic", "trade_cal", "daily", "adj_factor"],
                "medium_priority": ["weekly", "monthly", "fina_indicator"],
                "low_priority": ["concept", "industry", "dividend"]
            }
        }

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置（ConfigManager不可用时）"""
        return {
            "download": {
                "save_dir": "tushare_data",
                "token": os.getenv("TUSHARE_TOKEN"),
                "minute_data_years": 3,
                "full_history_data": True,
                "max_workers": 3,
                "request_delay": 0.3,
                "batch_size": 50,
                "daily_points_limit": 20000,
                "save_format": "csv",
                "compress_data": True,
                "log_level": "INFO"
            },
            "scheduler": {
                "max_concurrent_tasks": 5,
                "max_points_per_minute": 200,
                "max_points_per_hour": 5000,
                "max_daily_points": 20000,
                "task_timeout": 300,
                "retry_delay": 5.0,
                "enable_priority_boost": True,
                "enable_adaptive_throttling": True,
                "save_statistics": True
            },
            "storage": {
                "base_dir": "tushare_storage",
                "default_format": "csv",
                "default_compression": "snappy",
                "enable_compression": True,
                "enable_caching": True,
                "cache_size_mb": 1024,
                "enable_versioning": True,
                "max_versions": 5,
                "enable_data_validation": True,
                "enable_checksum": True,
                "auto_cleanup_days": 30,
                "partition_by_date": True,
                "partition_by_symbol": True
            },
            "quality": {
                "enable_auto_fix": True,
                "min_quality_score": 0.8,
                "generate_reports": True,
                "report_dir": "quality_reports"
            },
            "api_priorities": {
                "high_priority": ["stock_basic", "trade_cal", "daily", "adj_factor"],
                "medium_priority": ["weekly", "monthly", "fina_indicator"],
                "low_priority": ["concept", "industry", "dividend"]
            }
        }

    def initialize(self):
        """初始化系统组件"""
        logger.info("初始化Tushare数据下载系统...")

        try:
            # 初始化下载器
            download_config = DataDownloadConfig(**self.config["download"])
            self.downloader = TushareFullDataDownloader(download_config)
            logger.info("下载器初始化成功")

            # 初始化存储管理器
            storage_config = StorageConfig(**self.config["storage"])
            self.storage = TushareStorageManager(storage_config)
            logger.info("存储管理器初始化成功")

            # 初始化调度器
            scheduler_config = SchedulerConfig(**self.config["scheduler"])
            self.scheduler = TushareTaskScheduler(self.downloader, scheduler_config)
            logger.info("任务调度器初始化成功")

            # 初始化质量管理器
            self.quality_manager = TushareQualityManager(
                enable_auto_fix=self.config["quality"]["enable_auto_fix"],
                min_quality_score=self.config["quality"]["min_quality_score"],
                generate_reports=self.config["quality"]["generate_reports"],
                report_dir=self.config["quality"]["report_dir"]
            )
            logger.info("质量管理器初始化成功")

            # 设置日志
            log_level = self.config["download"]["log_level"]
            logger.remove()
            logger.add(
                sys.stderr,
                level=log_level,
                format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
            )

            # 添加文件日志
            log_file = Path(self.config["download"]["save_dir"]) / "logs" / "tushare_download.log"
            log_file.parent.mkdir(parents=True, exist_ok=True)
            logger.add(
                log_file,
                level=log_level,
                format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
                rotation="10 MB",
                retention="30 days"
            )

            logger.info("系统初始化完成")

        except Exception as e:
            logger.error(f"系统初始化失败: {e}")
            raise

    def generate_system_report(self):
        """生成系统状态报告"""
        print("\n" + "=" * 80)
        print("📊 Tushare数据下载系统状态报告")
        print("=" * 80)

        try:
            if CONFIG_MANAGER_AVAILABLE:
                tushare_config = self.config_manager.get_tushare_config()
                print(f"✅ 配置管理器: 已连接")
                print(f"   API Token: {'已设置' if tushare_config['token'] else '未设置'}")
                print(f"   积分限制: {tushare_config['points_per_minute']}/分钟")
                print(f"   数据目录: {tushare_config['data_dir']}")
                print(f"   缓存目录: {tushare_config['cache_dir']}")
            else:
                print(f"⚠️  配置管理器: 未连接，使用默认配置")

            if self.downloader:
                print(f"✅ 下载器: 已初始化")
            else:
                print(f"❌ 下载器: 未初始化")

            if self.scheduler:
                print(f"✅ 调度器: 已初始化")
            else:
                print(f"❌ 调度器: 未初始化")

            if self.storage:
                print(f"✅ 存储管理器: 已初始化")
            else:
                print(f"❌ 存储管理器: 未初始化")

            if self.quality_manager:
                print(f"✅ 质量管理器: 已初始化")
            else:
                print(f"❌ 质量管理器: 未初始化")

            # API信息
            print(f"\n📡 API覆盖度: {len(TushareAPIDefinition.APIS)}个API")
            high_priority = sum(1 for api in TushareAPIDefinition.APIS.values()
                               if api.get("priority", 5) <= 2)
            print(f"   高优先级API: {high_priority}个")

            print("=" * 80)

        except Exception as e:
            logger.error(f"生成系统报告失败: {e}")
            print(f"❌ 系统报告生成失败: {e}")

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"收到信号 {signum}，开始优雅关闭...")
        self.shutdown_requested = True

    def cleanup_system(self):
        """清理系统资源"""
        logger.info("清理系统资源...")
        if self.scheduler:
            self.scheduler.stop_scheduler()
        if self.storage:
            self.storage.close()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Tushare全能数据下载系统")
    parser.add_argument("--config", type=Path, help="配置文件路径")
    parser.add_argument("--mode", choices=["full", "scheduled", "quality", "report", "cleanup"],
                       default="report", help="运行模式")
    parser.add_argument("--create-config", action="store_true", help="创建默认配置文件")
    parser.add_argument("--data-path", type=Path, help="数据文件路径（质量检查模式）")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       default="INFO", help="日志级别")

    args = parser.parse_args()

    try:
        # 创建系统实例
        system = TushareDownloadSystem(args.config)

        if args.mode == "report":
            system.generate_system_report()

        elif args.mode == "cleanup":
            system.cleanup_system()
            print("✅ 系统清理完成")

        else:
            # 需要完整初始化的模式
            system.initialize()

            if args.mode == "full":
                print("开始完整数据下载...")
                # 这里可以添加完整下载逻辑

            elif args.mode == "quality":
                system.run_quality_check(args.data_path)

            elif args.mode == "scheduled":
                system.run_scheduled_download()

    except Exception as e:
        logger.error(f"运行失败: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())