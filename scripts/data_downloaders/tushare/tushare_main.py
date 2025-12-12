#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare全能数据下载系统主程序
集成完整的下载、调度、存储和质量检查功能

Author: Claude Code Assistant
Date: 2025-01-11
Version: 2.0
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

from tushare_full_downloader import TushareFullDataDownloader, DataDownloadConfig, TushareAPIDefinition
from tushare_scheduler import TushareTaskScheduler, SchedulerConfig, TaskPriority, create_comprehensive_download_schedule
from tushare_storage import TushareStorageManager, StorageConfig, create_storage_manager
from tushare_quality_manager import TushareQualityManager, QualityLevel


class TushareDownloadSystem:
    """Tushare数据下载系统主控制器"""

    def __init__(self, config_file: Optional[Path] = None):
        """初始化下载系统"""
        self.config_file = config_file or Path("tushare_config.json")
        self.config = self._load_config()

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

    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        default_config = {
            "download": {
                "save_dir": "tushare_data",
                "token": None,  # 将从环境变量读取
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

        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)

                # 合并配置
                default_config.update(loaded_config)
                logger.info(f"配置文件已加载: {self.config_file}")

            except Exception as e:
                logger.warning(f"加载配置文件失败，使用默认配置: {e}")

        # 从环境变量读取token
        if not default_config["download"]["token"]:
            default_config["download"]["token"] = os.getenv("TUSHARE_TOKEN")

        return default_config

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
                enable_auto_fix=self.config["quality"]["enable_auto_fix"]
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

    def run_full_download(self, priority_range: tuple = (1, 5)):
        """运行完整数据下载"""
        logger.info("开始完整数据下载...")

        try:
            # 加载基础信息
            self.downloader.load_basic_info()

            # 启动调度器
            self.scheduler.start_scheduler()

            # 根据配置的优先级添加任务
            api_priorities = self.config["api_priorities"]

            # 高优先级任务
            for api_name in api_priorities["high_priority"]:
                self._add_api_tasks(api_name, TaskPriority.HIGH)

            # 中等优先级任务
            for api_name in api_priorities["medium_priority"]:
                self._add_api_tasks(api_name, TaskPriority.MEDIUM)

            # 低优先级任务
            for api_name in api_priorities["low_priority"]:
                self._add_api_tasks(api_name, TaskPriority.LOW)

            # 等待所有任务完成
            self._wait_for_completion()

            logger.info("完整数据下载完成")

        except Exception as e:
            logger.error(f"数据下载失败: {e}")
            raise

    def _add_api_tasks(self, api_name: str, priority: TaskPriority):
        """为指定API添加下载任务"""
        api_info = TushareAPIDefinition.get_api_info(api_name)
        if not api_info:
            logger.warning(f"未知API: {api_name}")
            return

        frequency = api_info.get("frequency", "daily")

        if api_name in ["stock_basic", "trade_cal", "concept", "industry"]:
            # 一次性数据
            self.scheduler.add_task(api_name, {}, priority)

        elif api_name.startswith("index"):
            # 指数数据
            if self.downloader.index_list:
                for index_code in self.downloader.index_list[:10]:  # 限制数量
                    date_range = self.downloader.calculate_date_range(api_name)
                    params = {
                        "ts_code": index_code,
                        "start_date": date_range[0],
                        "end_date": date_range[1]
                    }
                    self.scheduler.add_task(api_name, params, priority)

        elif frequency in ["daily", "weekly", "monthly"]:
            # 股票行情数据
            if self.downloader.stock_list:
                sample_stocks = self.downloader.stock_list[:50]  # 限制数量
                date_range = self.downloader.calculate_date_range(api_name)

                for stock in sample_stocks:
                    params = {
                        "ts_code": stock,
                        "start_date": date_range[0],
                        "end_date": date_range[1]
                    }
                    self.scheduler.add_task(api_name, params, priority)

        elif frequency == "minute":
            # 分钟数据（限制年数）
            if self.downloader.stock_list:
                sample_stocks = self.downloader.stock_list[:20]  # 限制数量
                date_range = self.downloader.calculate_date_range(api_name)

                for stock in sample_stocks:
                    params = {
                        "ts_code": stock,
                        "start_date": date_range[0],
                        "end_date": date_range[1],
                        "freq": "1min"
                    }
                    self.scheduler.add_task(api_name, params, priority)

    def _wait_for_completion(self):
        """等待所有任务完成"""
        logger.info("等待所有任务完成...")

        while True:
            if self.shutdown_requested:
                logger.info("收到关闭信号，停止下载")
                break

            status = self.scheduler.get_scheduler_status()

            if status["queue_length"] == 0 and status["running_tasks"] == 0:
                logger.info("所有任务已完成")
                break

            logger.info(f"任务状态: 队列={status['queue_length']}, 运行={status['running_tasks']}, "
                       f"完成={status['completed_tasks']}, 失败={status['failed_tasks']}")

            time.sleep(30)  # 每30秒检查一次

    def run_scheduled_download(self):
        """运行定时下载"""
        logger.info("启动定时下载模式...")

        # 设置每日下载任务
        scheduler = create_comprehensive_download_schedule(
            self.config["download"]["save_dir"],
            self.config["download"]["token"]
        )

        try:
            scheduler.start_scheduler()

            # 设置基础每日任务
            self._setup_daily_tasks(scheduler)

            # 保持运行
            logger.info("定时下载服务已启动，按 Ctrl+C 停止...")
            while not self.shutdown_requested:
                status = scheduler.get_scheduler_status()
                logger.info(f"调度器状态: {status['queue_length']} 待执行, {status['running_tasks']} 运行中")
                time.sleep(60)

        except KeyboardInterrupt:
            logger.info("用户停止定时下载")
        finally:
            scheduler.stop_scheduler()

    def _setup_daily_tasks(self, scheduler: TushareTaskScheduler):
        """设置每日下载任务"""
        # 关键基础信息
        scheduler.add_task("stock_basic", {}, TaskPriority.CRITICAL)
        scheduler.add_task("trade_cal", {"exchange": "SSE,SZSE"}, TaskPriority.CRITICAL)

        # 如果有股票列表，添加行情数据下载
        if self.downloader and self.downloader.stock_list:
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=7)).strftime('%Y%m%d')

            for stock in self.downloader.stock_list[:30]:  # 限制数量
                scheduler.add_task("daily", {
                    "ts_code": stock,
                    "start_date": start_date,
                    "end_date": end_date
                }, TaskPriority.HIGH)

    def run_quality_check(self, data_path: Optional[Path] = None):
        """运行数据质量检查"""
        logger.info("开始数据质量检查...")

        if data_path:
            # 检查指定文件
            if data_path.suffix == '.parquet':
                df = pd.read_parquet(data_path)
            elif data_path.suffix == '.csv':
                df = pd.read_csv(data_path)
            else:
                logger.error(f"不支持的文件格式: {data_path.suffix}")
                return

            # 执行质量检查
            api_name = data_path.stem.split('_')[0]
            report = self.quality_manager.check_data_quality(df, api_name)

            # 生成报告
            report_dir = Path(self.config["quality"]["report_dir"])
            summary = self.quality_manager.generate_quality_report(report, report_dir)

            # 打印结果
            print(f"\n数据质量检查结果:")
            print(f"文件: {data_path}")
            print(f"质量分数: {report.quality_score:.3f}")
            print(f"质量等级: {report.quality_level.value}")
            print(f"发现问题: {len(report.issues)} 个")

        else:
            # 检查所有已下载的数据
            logger.info("检查所有已下载数据的质量...")
            storage_path = Path(self.config["storage"]["base_dir"])

            # 遍历所有数据文件
            for data_file in storage_path.rglob("*.parquet"):
                try:
                    df = pd.read_parquet(data_file)
                    api_name = data_file.stem.split('_')[0]

                    report = self.quality_manager.check_data_quality(df, api_name)

                    # 只保存质量较差的报告
                    if report.quality_level in [QualityLevel.POOR, QualityLevel.UNACCEPTABLE]:
                        report_dir = Path(self.config["quality"]["report_dir"])
                        self.quality_manager.generate_quality_report(report, report_dir)
                        logger.warning(f"发现质量问题: {data_file} (质量分数: {report.quality_score:.3f})")

                except Exception as e:
                    logger.error(f"检查文件失败 {data_file}: {e}")

        logger.info("数据质量检查完成")

    def generate_system_report(self):
        """生成系统状态报告"""
        logger.info("生成系统状态报告...")

        report = {
            "system_info": {
                "timestamp": datetime.now().isoformat(),
                "version": "2.0",
                "components": {
                    "downloader": self.downloader is not None,
                    "scheduler": self.scheduler is not None,
                    "storage": self.storage is not None,
                    "quality_manager": self.quality_manager is not None
                }
            },
            "configuration": self.config,
            "storage_stats": {},
            "api_coverage": {}
        }

        # 存储统计
        if self.storage:
            report["storage_stats"] = self.storage.get_storage_stats()

        # API覆盖情况
        report["api_coverage"] = {
            "total_apis": len(TushareAPIDefinition.APIS),
            "apis_by_priority": {}
        }

        for priority in range(1, 6):
            priority_apis = TushareAPIDefinition.get_apis_by_priority(priority, priority)
            report["api_coverage"]["apis_by_priority"][f"priority_{priority}"] = len(priority_apis)

        # 保存报告
        report_file = Path(self.config["download"]["save_dir"]) / "system_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        logger.info(f"系统报告已保存: {report_file}")

        # 打印摘要
        print("\n" + "="*60)
        print("系统状态报告")
        print("="*60)
        print(f"总API数量: {report['api_coverage']['total_apis']}")
        print(f"存储统计: {report['storage_stats'].get('total_files', 0)} 文件, "
              f"{report['storage_stats'].get('total_size_mb', 0):.2f} MB")
        print(f"配置文件: {self.config_file}")
        print("="*60)

    def cleanup_system(self):
        """清理系统"""
        logger.info("开始系统清理...")

        # 清理存储
        if self.storage:
            self.storage.cleanup()

        # 清理调度器
        if self.scheduler:
            self.scheduler.stop_scheduler()

        logger.info("系统清理完成")

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"收到信号 {signum}，准备关闭...")
        self.shutdown_requested = True

    def save_config(self):
        """保存配置文件"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)
        logger.info(f"配置已保存: {self.config_file}")


def create_default_config_file(file_path: Path):
    """创建默认配置文件"""
    system = TushareDownloadSystem(file_path)
    system.save_config()
    logger.info(f"默认配置文件已创建: {file_path}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Tushare全能数据下载系统")
    parser.add_argument("--config", type=Path, help="配置文件路径", default="tushare_config.json")
    parser.add_argument("--mode", choices=["full", "scheduled", "quality", "report", "cleanup"],
                       help="运行模式", default="full")
    parser.add_argument("--create-config", action="store_true", help="创建默认配置文件")
    parser.add_argument("--data-path", type=Path, help="数据文件路径（质量检查模式）")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       help="日志级别", default="INFO")

    args = parser.parse_args()

    if args.create_config:
        create_default_config_file(args.config)
        return 0

    try:
        # 创建下载系统
        system = TushareDownloadSystem(args.config)

        # 初始化
        system.initialize()

        # 根据模式运行
        if args.mode == "full":
            system.run_full_download()
        elif args.mode == "scheduled":
            system.run_scheduled_download()
        elif args.mode == "quality":
            system.run_quality_check(args.data_path)
        elif args.mode == "report":
            system.generate_system_report()
        elif args.mode == "cleanup":
            system.cleanup_system()

        return 0

    except KeyboardInterrupt:
        logger.info("用户中断操作")
        return 0
    except Exception as e:
        logger.error(f"运行失败: {e}")
        return 1


if __name__ == "__main__":
    import pandas as pd  # 延迟导入，避免依赖问题
    sys.exit(main())