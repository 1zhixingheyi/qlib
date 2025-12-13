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
    # 使用正确的ConfigManager路径 - data_collector目录
    config_path = Path(__file__).parent.parent.parent / 'data_collector'
    sys.path.insert(0, str(config_path))
    from config_manager import ConfigManager
    CONFIG_MANAGER_AVAILABLE = True
    logger.info("ConfigManager导入成功")
except ImportError as e:
    logger.warning(f"无法导入ConfigManager: {e}")
    CONFIG_MANAGER_AVAILABLE = False

# 导入Tushare专用配置管理器
from tushare_config import TushareConfigManager, create_preset_scopes, TushareDownloadScope

from tushare_downloader import TushareFullDataDownloader, DataDownloadConfig, TushareAPIDefinition
from tushare_scheduler import TushareTaskScheduler, SchedulerConfig, TaskPriority, create_comprehensive_download_schedule
from tushare_storage import TushareStorageManager, StorageConfig, StorageFormat, create_storage_manager
from tushare_quality_manager import TushareQualityManager, QualityLevel


class TushareDownloadSystem:
    """Tushare数据下载系统主控制器 - 基于统一配置管理"""

    def __init__(self, config_file: Optional[Path] = None):
        """初始化下载系统"""
        # config_file参数保留用于兼容性，但不再使用

        # 使用新的Tushare配置管理器
        try:
            self.tushare_config_manager = TushareConfigManager()
            logger.info("Tushare配置管理器初始化成功")
        except Exception as e:
            logger.error(f"Tushare配置管理器初始化失败: {e}")
            raise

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

    def create_download_config(self,
                             symbols: Optional[List[str]] = None,
                             start_date: Optional[str] = None,
                             end_date: Optional[str] = None,
                             frequencies: Optional[List[str]] = None,
                             market_scope: str = "all") -> DataDownloadConfig:
        """
        创建下载配置 - 基于统一配置和官方最佳实践

        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            frequencies: 数据频率
            market_scope: 市场范围

        Returns:
            DataDownloadConfig: 下载配置对象
        """
        # 获取下载范围
        scope = self.tushare_config_manager.get_download_scope(
            symbols=symbols,
            start_date=start_date,
            end_date=end_date,
            frequencies=frequencies,
            market_scope=market_scope
        )

        # 获取API配置
        api_config = self.tushare_config_manager.get_api_config()

        # 创建下载配置
        return DataDownloadConfig(
            token=api_config["token"],
            save_dir=scope.save_dir,
            save_format=scope.save_format,
            target_symbols=scope.target_symbols,
            data_frequency=scope.frequencies[0] if scope.frequencies else "daily",
            start_date=scope.start_date,
            end_date=scope.end_date,
            max_workers=scope.max_workers,
            request_delay=scope.request_delay,
            daily_points_limit=scope.points_per_minute * 60 * 8,  # 8小时
            full_history_data=scope.is_full_history,
            market_scope=scope.market_scope
        )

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
            # 创建下载配置，应用命令行参数
            if hasattr(self, 'download_scope') and self.download_scope:
                # 使用已有的下载范围配置
                download_config = self.create_download_config(
                    symbols=self.download_scope.target_symbols,
                    start_date=self.download_scope.start_date,
                    end_date=self.download_scope.end_date,
                    frequencies=self.download_scope.frequencies,
                    market_scope=self.download_scope.market_scope
                )
            else:
                # 使用默认配置
                download_config = self.create_download_config()

            # 初始化下载器
            self.downloader = TushareFullDataDownloader(download_config)
            logger.info("下载器初始化成功")

            # 初始化存储管理器
            storage_config = StorageConfig(
                base_dir=download_config.save_dir,
                default_format=StorageFormat.CSV,  # 使用CSV格式
                enable_compression=True
            )
            self.storage = TushareStorageManager(storage_config)
            logger.info("存储管理器初始化成功")

            # 初始化调度器
            scheduler_config = SchedulerConfig(
                max_concurrent_tasks=download_config.max_workers,
                max_points_per_minute=200,  # 基于统一配置
                task_timeout=30
            )
            self.scheduler = TushareTaskScheduler(self.downloader, scheduler_config)
            logger.info("任务调度器初始化成功")

            # 初始化质量管理器
            self.quality_manager = TushareQualityManager(enable_auto_fix=True)
            logger.info("质量管理器初始化成功")

            # 设置日志
            log_level = os.getenv("TUSHARE_LOG_LEVEL", "INFO").upper()
            logger.remove()
            logger.add(
                sys.stderr,
                level=log_level,
                format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
            )

            # 添加文件日志
            if hasattr(self, 'download_scope') and self.download_scope:
                save_dir = self.download_scope.save_dir
            else:
                # 使用默认保存目录
                save_dir = os.getenv("TUSHARE_DATA_DIR", "tushare_data")

            log_file = Path(save_dir) / "logs" / "tushare_download.log"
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
            # 使用新的Tushare配置管理器
            if hasattr(self, 'tushare_config_manager'):
                api_config = self.tushare_config_manager.get_api_config()
                print(f"✅ Tushare配置管理器: 已连接")
                print(f"   API Token: {'已设置' if api_config['token'] else '未设置'}")
                print(f"   积分限制: {api_config['points_per_minute']}/分钟")
                print(f"   API URL: {api_config['api_url']}")

                # 显示存储配置
                storage_config = self.tushare_config_manager.get_storage_config()
                print(f"   数据目录: {storage_config['data_dir']}")
                print(f"   缓存目录: {storage_config['cache_dir']}")
                print(f"   保存格式: {storage_config['save_format']}")
            else:
                print(f"⚠️  Tushare配置管理器: 未连接，使用默认配置")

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

    def apply_command_line_config(self, args):
        """应用命令行参数到系统配置 - 使用新的Tushare配置管理器"""
        try:
            # 检查是否使用了预设模式
            preset_mode = getattr(args, 'preset', None)
            if preset_mode:
                presets = create_preset_scopes()
                if preset_mode in presets:
                    scope = presets[preset_mode]
                    logger.info(f"使用预设配置: {preset_mode}")
                else:
                    logger.error(f"未知的预设配置: {preset_mode}")
                    return
            else:
                # 从命令行参数创建配置
                # 解析股票代码
                symbols = None
                if hasattr(args, 'symbols') and args.symbols:
                    symbols = [s.strip() for s in args.symbols.split(',')]
                    symbols = self.tushare_config_manager.validate_stock_codes(symbols)

                # 解析频率
                frequencies = None
                if hasattr(args, 'frequency') and args.frequency != "all":
                    frequencies = [args.frequency]
                    if args.frequency != "minute" and not getattr(args, 'no_minute', False):
                        frequencies.append("minute")

                # 创建下载范围
                scope = self.tushare_config_manager.get_download_scope(
                    symbols=symbols,
                    start_date=getattr(args, 'start_date', None),
                    end_date=getattr(args, 'end_date', None),
                    frequencies=frequencies,
                    market_scope=getattr(args, 'market', 'all')
                )

                # 应用其他参数
                if hasattr(args, 'exclude_st') and args.exclude_st:
                    scope.exclude_st = True
                if hasattr(args, 'exclude_new_days') and args.exclude_new_days > 0:
                    scope.exclude_new_days = args.exclude_new_days

                logger.info("使用自定义命令行配置")

            # 保存下载范围配置供后续使用
            self.download_scope = scope

            # 创建下载计划并显示
            download_plan = self.tushare_config_manager.create_download_plan(scope)

            logger.info("=" * 60)
            logger.info("📋 Tushare下载计划")
            logger.info("=" * 60)
            logger.info(f"🎯 预设: {preset_mode or '自定义配置'}")

            if scope.target_symbols:
                logger.info(f"📈 目标股票: {len(scope.target_symbols)} 只")
                logger.info(f"📊 股票代码: {', '.join(scope.target_symbols[:3])}{'...' if len(scope.target_symbols) > 3 else ''}")
            else:
                logger.info(f"🏛️ 市场范围: {scope.market_scope}")

            logger.info(f"📅 时间范围: {scope.start_date} 至 {scope.end_date}")
            logger.info(f"🔄 数据频率: {', '.join(scope.frequencies)}")

            logger.info(f"💰 积分估算: {download_plan['points_estimation']['total']} 分")
            logger.info(f"⏱️ 预计时间: {download_plan['estimated_time_hours']:.1f} 小时")

            if download_plan['recommendations']:
                logger.info("💡 下载建议:")
                for rec in download_plan['recommendations']:
                    logger.info(f"   • {rec}")

            logger.info("=" * 60)

            # 重新初始化下载器
            self.downloader = TushareFullDataDownloader(
                self.create_download_config(
                    symbols=scope.target_symbols,
                    start_date=scope.start_date,
                    end_date=scope.end_date,
                    frequencies=scope.frequencies,
                    market_scope=scope.market_scope
                )
            )
            logger.info("下载器已使用新配置初始化")

            # 保存下载计划到文件
            import json
            plan_file = Path(scope.save_dir) / "download_plan.json"
            plan_file.parent.mkdir(parents=True, exist_ok=True)

            # 转换scope为可序列化格式
            scope_dict = {
                "start_date": scope.start_date,
                "end_date": scope.end_date,
                "is_full_history": scope.is_full_history,
                "target_symbols": scope.target_symbols,
                "market_scope": scope.market_scope,
                "frequencies": scope.frequencies,
                "minute_years": scope.minute_years,
                "save_format": scope.save_format,
                "save_dir": str(scope.save_dir)  # 转换Path为字符串
            }

            # 简化plan对象，避免复杂对象序列化问题
            simple_plan = {
                "phases": [
                    {
                        "name": phase["name"],
                        "apis": phase["apis"],
                        "points": phase["points"],
                        "priority": phase["priority"]
                    } for phase in download_plan["phases"]
                ],
                "points_estimation": download_plan["points_estimation"],
                "estimated_time_minutes": download_plan["estimated_time_minutes"],
                "recommendations": download_plan["recommendations"]
            }

            plan_data = {
                "scope": scope_dict,
                "plan": simple_plan,
                "created_at": datetime.now().isoformat()
            }

            with open(plan_file, 'w', encoding='utf-8') as f:
                json.dump(plan_data, f, indent=2, ensure_ascii=False)

            logger.info(f"下载计划已保存到: {plan_file}")

        except Exception as e:
            logger.error(f"应用命令行配置失败: {e}")
            import traceback
            logger.error(traceback.format_exc())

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
    parser.add_argument("--mode", choices=["full", "scheduled", "quality", "report", "cleanup", "all_shares"],
                       default="report", help="运行模式: full(完整下载), scheduled(定时下载), quality(质量检查), report(系统报告), cleanup(清理系统), all_shares(A股全市场)")
    parser.add_argument("--create-config", action="store_true", help="创建默认配置文件")
    parser.add_argument("--data-path", type=Path, help="数据文件路径（质量检查模式）")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       default="INFO", help="日志级别")

    # 数据范围配置
    data_group = parser.add_argument_group('数据范围配置')
    data_group.add_argument("--start-date", type=str, help="开始日期 (YYYYMMDD)")
    data_group.add_argument("--end-date", type=str, help="结束日期 (YYYYMMDD)")
    data_group.add_argument("--frequency", choices=["all", "daily", "weekly", "monthly", "minute"],
                           default="all", help="数据频率 (默认: all)")
    data_group.add_argument("--no-minute", action="store_true", help="不包含分钟线数据")
    data_group.add_argument("--minute-years", type=int, default=3, help="分钟线数据年数 (默认: 3年)")

    # 股票范围配置
    stock_group = parser.add_argument_group('股票范围配置')
    stock_group.add_argument("--symbols", type=str, help="指定股票代码 (逗号分隔，如: 000001.SZ,000002.SZ)")
    stock_group.add_argument("--market", choices=["all", "sh", "sz", "cyb", "kcb"],
                            default="all", help="市场范围 (默认: all)")
    stock_group.add_argument("--exclude-st", action="store_true", help="排除ST股票")
    stock_group.add_argument("--exclude-new-days", type=int, default=0, help="排除上市不足N天的股票 (默认: 0)")
    stock_group.add_argument("--min-market-cap", type=float, help="最小市值(亿元)")
    stock_group.add_argument("--max-market-cap", type=float, help="最大市值(亿元)")

    # 复权配置
    adjust_group = parser.add_argument_group('复权配置')
    adjust_group.add_argument("--adjust", choices=["none", "qfq", "hfq"], default="none",
                             help="复权类型: none(不复权), qfq(前复权), hfq(后复权)")

    # 预设配置
    preset_group = parser.add_argument_group('预设配置')
    preset_group.add_argument("--preset", choices=["quick_test", "single_stock", "a_share_core", "full_data"],
                             help="使用预设配置 (将覆盖其他参数)")

    args = parser.parse_args()

    try:
        # 创建系统实例并应用命令行配置
        system = TushareDownloadSystem(args.config)

        # 应用命令行参数到配置
        system.apply_command_line_config(args)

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
                # 实现完整下载逻辑
                try:
                    # 使用下载器进行数据下载
                    downloader = system.downloader

                    if downloader is None:
                        print("❌ 下载器未正确初始化")
                        return 1

                    # 获取API统计信息
                    all_apis = len(TushareAPIDefinition.APIS)
                    high_priority_apis = len(TushareAPIDefinition.get_apis_by_priority(1, 2))

                    print(f"📊 准备下载 {all_apis} 个API的数据")
                    print(f"🎯 高优先级API: {high_priority_apis} 个")
                    print(f"⏱️ 预计需要时间: 30-60分钟（取决于数据量）")
                    print("=" * 60)

                    # 开始下载（优先级1-3，避免一次性下载太多）
                    downloader.download_all_data(priority_range=(1, 3))

                    print("=" * 60)
                    print("✅ 高优先级数据下载完成！")
                    print(f"📈 成功API: {getattr(downloader, '_successful_apis', 0)}")
                    print(f"❌ 失败API: {getattr(downloader, '_failed_apis', 0)}")
                    print(f"📁 数据保存在: {downloader.save_dir}")

                except Exception as e:
                    logger.error(f"数据下载失败: {e}")
                    print(f"❌ 下载过程中出现错误: {e}")
                    return 1

            elif args.mode == "quality":
                # 使用质量管理器检查指定数据文件
                if args.data_path and Path(args.data_path).exists():
                    quality_results = system.quality_manager.check_data_quality(args.data_path)
                    print(f"📊 数据质量检查完成: {quality_results}")
                else:
                    print("❌ 请提供有效的数据文件路径")
                    return 1

            elif args.mode == "all_shares":
                print("开始A股全市场数据下载...")
                try:
                    # 使用下载器进行全A股数据下载
                    downloader = system.downloader

                    if downloader is None:
                        print("❌ 下载器未正确初始化")
                        return 1

                    print(f"🏛️ 准备下载A股全市场数据")
                    print(f"⏱️ 预计需要时间: 2-4小时（核心数据）")
                    print(f"📊 预计积分消耗: 5,000-15,000分")
                    print(f"💾 预计数据量: 100GB-500GB")
                    print("=" * 60)

                    # 加载基础信息
                    downloader.load_basic_info()
                    print(f"✅ 基础信息加载完成: {len(downloader.stock_list):,} 只股票")

                    # 下载核心数据（优先级1-2）
                    downloader.download_all_data(priority_range=(1, 2))

                    print("=" * 60)
                    print("✅ A股核心数据下载完成！")
                    print(f"📈 成功API: {getattr(downloader, '_successful_apis', 0)}")
                    print(f"❌ 失败API: {getattr(downloader, '_failed_apis', 0)}")
                    print(f"📁 数据保存在: {downloader.save_dir}")

                    # 显示下载统计
                    if hasattr(downloader, '_download_stats'):
                        stats = downloader._download_stats
                        total_records = stats.get('total_records', 0)
                        print(f"📊 总记录数: {total_records:,}")

                    print("\n💡 建议下一步操作:")
                    print("1. 检查数据质量: python tushare_main.py --mode quality --data-path your_data.csv")
                    print("2. 查看下载报告: 检查quality_reports目录")
                    print("3. 监控日志: tail -f tushare_data/logs/tushare_download.log")

                except Exception as e:
                    logger.error(f"A股数据下载失败: {e}")
                    print(f"❌ 下载过程中出现错误: {e}")
                    print("\n💡 故障排除:")
                    print("1. 检查网络连接")
                    print("2. 检查TuShare积分余额")
                    print("3. 检查API Token权限")
                    print("4. 查看详细日志文件")
                    return 1

            elif args.mode == "scheduled":
                print("启动定时下载服务...")
                try:
                    # 使用调度器启动定时下载
                    scheduler = system.scheduler
                    if scheduler is None:
                        print("❌ 调度器未正确初始化")
                        return 1

                    # 创建下载计划
                    schedule = create_comprehensive_download_schedule()

                    # 添加任务到调度器
                    for task in schedule:
                        scheduler.add_task(task)

                    print(f"✅ 已添加 {len(schedule)} 个定时任务")

                    # 启动调度器（非阻塞）
                    scheduler.start_scheduler(blocking=False)

                    print("🕐 定时下载服务已启动")
                    print("💡 按 Ctrl+C 停止服务")

                    # 等待用户中断
                    try:
                        while system.running and not system.shutdown_requested:
                            time.sleep(1)
                    except KeyboardInterrupt:
                        print("\n🛑 收到停止信号，正在关闭调度器...")

                    scheduler.stop_scheduler()
                    print("✅ 定时下载服务已停止")

                except Exception as e:
                    logger.error(f"定时下载服务失败: {e}")
                    print(f"❌ 服务启动失败: {e}")
                    return 1

    except Exception as e:
        logger.error(f"运行失败: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())