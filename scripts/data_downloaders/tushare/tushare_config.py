#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare数据下载系统配置管理
提供灵活的配置管理、模板生成和验证功能

Author: Claude Code Assistant
Date: 2025-01-11
Version: 2.0
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, field
from enum import Enum
import yaml

from loguru import logger


class ConfigProfile(Enum):
    """配置预设模板"""
    DEVELOPMENT = "development"      # 开发环境
    TESTING = "testing"            # 测试环境
    PRODUCTION = "production"      # 生产环境
    LIGHTWEIGHT = "lightweight"    # 轻量级模式
    COMPREHENSIVE = "comprehensive" # 全面模式
    HIGH_FREQUENCY = "high_frequency" # 高频模式


@dataclass
class DownloadConfig:
    """下载配置"""
    save_dir: str = "tushare_data"
    token: Optional[str] = None
    minute_data_years: int = 3
    full_history_data: bool = True
    max_workers: int = 3
    request_delay: float = 0.3
    batch_size: int = 50
    daily_points_limit: int = 20000
    save_format: str = "parquet"
    compress_data: bool = True
    log_level: str = "INFO"
    enable_retry: bool = True
    max_retries: int = 3


@dataclass
class SchedulerConfig:
    """调度器配置"""
    max_concurrent_tasks: int = 5
    max_points_per_minute: int = 200
    max_points_per_hour: int = 5000
    max_daily_points: int = 20000
    task_timeout: int = 300
    retry_delay: float = 5.0
    enable_priority_boost: bool = True
    enable_adaptive_throttling: bool = True
    save_statistics: bool = True
    cleanup_interval: int = 3600


@dataclass
class StorageConfig:
    """存储配置"""
    base_dir: str = "tushare_storage"
    default_format: str = "parquet"
    default_compression: str = "snappy"
    enable_compression: bool = True
    enable_caching: bool = True
    cache_size_mb: int = 1024
    enable_versioning: bool = True
    max_versions: int = 5
    enable_data_validation: bool = True
    enable_checksum: bool = True
    auto_cleanup_days: int = 30
    partition_by_date: bool = True
    partition_by_symbol: bool = True


@dataclass
class QualityConfig:
    """质量检查配置"""
    enable_auto_fix: bool = True
    min_quality_score: float = 0.8
    generate_reports: bool = True
    report_dir: str = "quality_reports"
    enable_price_validation: bool = True
    enable_outlier_detection: bool = True
    outlier_threshold: float = 3.0
    enable_duplicate_check: bool = True


@dataclass
class APIConfig:
    """API配置"""
    priorities: Dict[str, int] = field(default_factory=dict)
    enabled_apis: List[str] = field(default_factory=list)
    disabled_apis: List[str] = field(default_factory=list)
    custom_params: Dict[str, Dict[str, Any]] = field(default_factory=dict)


@dataclass
class SystemConfig:
    """系统配置"""
    download: DownloadConfig = field(default_factory=DownloadConfig)
    scheduler: SchedulerConfig = field(default_factory=SchedulerConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    quality: QualityConfig = field(default_factory=QualityConfig)
    api: APIConfig = field(default_factory=APIConfig)

    # 系统级设置
    enable_monitoring: bool = True
    enable_notifications: bool = False
    notification_email: Optional[str] = None
    backup_config: bool = True
    backup_interval_hours: int = 24


class TushareConfigManager:
    """Tushare配置管理器"""

    def __init__(self, config_file: Optional[Union[str, Path]] = None):
        self.config_file = Path(config_file) if config_file else Path("tushare_config.json")
        self.config = SystemConfig()

        # 加载配置
        if self.config_file.exists():
            self.load_config()
        else:
            logger.info(f"配置文件不存在，使用默认配置: {self.config_file}")

        # 从环境变量加载敏感信息
        self._load_env_vars()

    def _load_env_vars(self):
        """从环境变量加载配置"""
        # Tushare Token
        if not self.config.download.token:
            self.config.download.token = os.getenv("TUSHARE_TOKEN")

        # 数据目录
        data_dir = os.getenv("TUSHARE_DATA_DIR")
        if data_dir:
            self.config.download.save_dir = data_dir

        # 存储目录
        storage_dir = os.getenv("TUSHARE_STORAGE_DIR")
        if storage_dir:
            self.config.storage.base_dir = storage_dir

        # 积分限制
        daily_limit = os.getenv("TUSHARE_DAILY_POINTS_LIMIT")
        if daily_limit:
            try:
                self.config.download.daily_points_limit = int(daily_limit)
            except ValueError:
                logger.warning(f"无效的积分限制值: {daily_limit}")

    def load_config(self):
        """加载配置文件"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                if self.config_file.suffix.lower() in ['.yaml', '.yml']:
                    data = yaml.safe_load(f)
                else:
                    data = json.load(f)

            # 更新配置
            if 'download' in data:
                self.config.download = DownloadConfig(**data['download'])
            if 'scheduler' in data:
                self.config.scheduler = SchedulerConfig(**data['scheduler'])
            if 'storage' in data:
                self.config.storage = StorageConfig(**data['storage'])
            if 'quality' in data:
                self.config.quality = QualityConfig(**data['quality'])
            if 'api' in data:
                self.config.api = APIConfig(**data['api'])

            # 系统级设置
            for key in ['enable_monitoring', 'enable_notifications', 'notification_email',
                       'backup_config', 'backup_interval_hours']:
                if key in data:
                    setattr(self.config, key, data[key])

            logger.info(f"配置文件加载成功: {self.config_file}")

        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            raise

    def save_config(self, file_path: Optional[Path] = None):
        """保存配置文件"""
        save_path = file_path or self.config_file

        try:
            # 转换为字典
            config_dict = {
                'download': self.config.download.__dict__,
                'scheduler': self.config.scheduler.__dict__,
                'storage': self.config.storage.__dict__,
                'quality': self.config.quality.__dict__,
                'api': self.config.api.__dict__,
                'enable_monitoring': self.config.enable_monitoring,
                'enable_notifications': self.config.enable_notifications,
                'notification_email': self.config.notification_email,
                'backup_config': self.config.backup_config,
                'backup_interval_hours': self.config.backup_interval_hours
            }

            # 保存文件
            save_path.parent.mkdir(parents=True, exist_ok=True)

            if save_path.suffix.lower() in ['.yaml', '.yml']:
                with open(save_path, 'w', encoding='utf-8') as f:
                    yaml.dump(config_dict, f, default_flow_style=False, allow_unicode=True)
            else:
                with open(save_path, 'w', encoding='utf-8') as f:
                    json.dump(config_dict, f, indent=2, ensure_ascii=False)

            logger.info(f"配置文件已保存: {save_path}")

        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
            raise

    def validate_config(self) -> List[str]:
        """验证配置有效性"""
        errors = []

        # 验证下载配置
        if not self.config.download.token:
            errors.append("Tushare token未配置")

        if self.config.download.minute_data_years < 1:
            errors.append("分钟数据年份必须大于0")

        if self.config.download.max_workers < 1:
            errors.append("最大工作线程数必须大于0")

        # 验证调度器配置
        if self.config.scheduler.max_concurrent_tasks < 1:
            errors.append("最大并发任务数必须大于0")

        if self.config.scheduler.max_points_per_minute < 1:
            errors.append("每分钟积分限制必须大于0")

        # 验证存储配置
        if self.config.storage.cache_size_mb < 0:
            errors.append("缓存大小不能为负数")

        # 验证质量配置
        if not 0 <= self.config.quality.min_quality_score <= 1:
            errors.append("最低质量分数必须在0-1之间")

        return errors

    def apply_profile(self, profile: ConfigProfile):
        """应用配置预设模板"""
        if profile == ConfigProfile.DEVELOPMENT:
            self._apply_development_profile()
        elif profile == ConfigProfile.TESTING:
            self._apply_testing_profile()
        elif profile == ConfigProfile.PRODUCTION:
            self._apply_production_profile()
        elif profile == ConfigProfile.LIGHTWEIGHT:
            self._apply_lightweight_profile()
        elif profile == ConfigProfile.COMPREHENSIVE:
            self._apply_comprehensive_profile()
        elif profile == ConfigProfile.HIGH_FREQUENCY:
            self._apply_high_frequency_profile()

        logger.info(f"已应用配置模板: {profile.value}")

    def _apply_development_profile(self):
        """开发环境配置"""
        self.config.download.log_level = "DEBUG"
        self.config.download.max_workers = 2
        self.config.download.daily_points_limit = 5000
        self.config.scheduler.max_concurrent_tasks = 3
        self.config.storage.enable_caching = True
        self.config.storage.cache_size_mb = 512
        self.config.quality.enable_auto_fix = True
        self.config.enable_monitoring = True

    def _apply_testing_profile(self):
        """测试环境配置"""
        self.config.download.log_level = "INFO"
        self.config.download.max_workers = 1
        self.config.download.daily_points_limit = 2000
        self.config.download.minute_data_years = 1
        self.config.scheduler.max_concurrent_tasks = 2
        self.config.storage.enable_caching = False
        self.config.quality.min_quality_score = 0.6

    def _apply_production_profile(self):
        """生产环境配置"""
        self.config.download.log_level = "WARNING"
        self.config.download.max_workers = 5
        self.config.download.daily_points_limit = 50000
        self.config.scheduler.max_concurrent_tasks = 10
        self.config.storage.enable_versioning = True
        self.config.storage.enable_checksum = True
        self.config.enable_monitoring = True
        self.config.enable_notifications = True

    def _apply_lightweight_profile(self):
        """轻量级配置"""
        self.config.download.max_workers = 1
        self.config.download.daily_points_limit = 2000
        self.config.download.minute_data_years = 1
        self.config.scheduler.max_concurrent_tasks = 2
        self.config.storage.enable_caching = False
        self.config.storage.enable_versioning = False
        self.config.quality.enable_auto_fix = False

    def _apply_comprehensive_profile(self):
        """全面配置"""
        self.config.download.max_workers = 8
        self.config.download.daily_points_limit = 100000
        self.config.download.minute_data_years = 5
        self.config.scheduler.max_concurrent_tasks = 15
        self.config.storage.cache_size_mb = 4096
        self.config.storage.enable_versioning = True
        self.config.storage.enable_checksum = True
        self.config.quality.enable_auto_fix = True
        self.config.quality.min_quality_score = 0.9

    def _apply_high_frequency_profile(self):
        """高频交易配置"""
        self.config.download.minute_data_years = 3
        self.config.download.max_workers = 10
        self.config.download.daily_points_limit = 200000
        self.config.scheduler.max_concurrent_tasks = 20
        self.config.scheduler.max_points_per_minute = 1000
        self.config.storage.enable_caching = True
        self.config.storage.cache_size_mb = 8192
        self.config.quality.enable_outlier_detection = True
        self.config.quality.outlier_threshold = 2.5

    def get_api_priorities(self) -> Dict[str, int]:
        """获取API优先级配置"""
        if not self.config.api.priorities:
            # 设置默认优先级
            from tushare_full_downloader import TushareAPIDefinition
            self.config.api.priorities = {
                api: info.get("priority", 5)
                for api, info in TushareAPIDefinition.APIS.items()
            }

        return self.config.api.priorities

    def set_api_priority(self, api_name: str, priority: int):
        """设置API优先级"""
        self.config.api.priorities[api_name] = priority

    def enable_api(self, api_name: str):
        """启用API"""
        if api_name not in self.config.api.enabled_apis:
            self.config.api.enabled_apis.append(api_name)
        if api_name in self.config.api.disabled_apis:
            self.config.api.disabled_apis.remove(api_name)

    def disable_api(self, api_name: str):
        """禁用API"""
        if api_name not in self.config.api.disabled_apis:
            self.config.api.disabled_apis.append(api_name)
        if api_name in self.config.api.enabled_apis:
            self.config.api.enabled_apis.remove(api_name)

    def set_api_custom_params(self, api_name: str, params: Dict[str, Any]):
        """设置API自定义参数"""
        self.config.api.custom_params[api_name] = params

    def create_template_file(self, profile: ConfigProfile, output_path: Path):
        """创建配置模板文件"""
        # 创建临时配置管理器
        temp_manager = TushareConfigManager()
        temp_manager.apply_profile(profile)

        # 保存模板
        temp_manager.save_config(output_path)
        logger.info(f"配置模板已创建: {output_path} (profile: {profile.value})")

    def merge_config(self, other_config_path: Path, override: bool = True):
        """合并其他配置文件"""
        try:
            with open(other_config_path, 'r', encoding='utf-8') as f:
                if other_config_path.suffix.lower() in ['.yaml', '.yml']:
                    other_data = yaml.safe_load(f)
                else:
                    other_data = json.load(f)

            if override:
                # 覆盖模式：用其他配置覆盖当前配置
                self.load_config()
            else:
                # 合并模式：只更新指定字段
                self._merge_dict(self.config.__dict__, other_data)

            logger.info(f"配置合并完成: {other_config_path}")

        except Exception as e:
            logger.error(f"配置合并失败: {e}")
            raise

    def _merge_dict(self, base_dict: dict, update_dict: dict):
        """递归合并字典"""
        for key, value in update_dict.items():
            if key in base_dict and isinstance(base_dict[key], dict) and isinstance(value, dict):
                self._merge_dict(base_dict[key], value)
            else:
                base_dict[key] = value

    def export_config_summary(self) -> Dict[str, Any]:
        """导出配置摘要"""
        return {
            "download": {
                "save_dir": self.config.download.save_dir,
                "max_workers": self.config.download.max_workers,
                "daily_points_limit": self.config.download.daily_points_limit,
                "minute_data_years": self.config.download.minute_data_years
            },
            "scheduler": {
                "max_concurrent_tasks": self.config.scheduler.max_concurrent_tasks,
                "max_points_per_minute": self.config.scheduler.max_points_per_minute,
                "enable_adaptive_throttling": self.config.scheduler.enable_adaptive_throttling
            },
            "storage": {
                "base_dir": self.config.storage.base_dir,
                "default_format": self.config.storage.default_format,
                "enable_caching": self.config.storage.enable_caching,
                "cache_size_mb": self.config.storage.cache_size_mb
            },
            "quality": {
                "enable_auto_fix": self.config.quality.enable_auto_fix,
                "min_quality_score": self.config.quality.min_quality_score,
                "generate_reports": self.config.quality.generate_reports
            },
            "api": {
                "enabled_count": len(self.config.api.enabled_apis) if self.config.api.enabled_apis else "all",
                "disabled_count": len(self.config.api.disabled_apis),
                "custom_params_count": len(self.config.api.custom_params)
            }
        }

    def print_config_summary(self):
        """打印配置摘要"""
        summary = self.export_config_summary()

        print("\n" + "="*60)
        print("Tushare数据下载系统配置摘要")
        print("="*60)

        print(f"\n[下载配置]")
        print(f"  保存目录: {summary['download']['save_dir']}")
        print(f"  最大线程数: {summary['download']['max_workers']}")
        print(f"  每日积分限制: {summary['download']['daily_points_limit']}")
        print(f"  分钟数据年份: {summary['download']['minute_data_years']}")

        print(f"\n[调度器配置]")
        print(f"  最大并发任务: {summary['scheduler']['max_concurrent_tasks']}")
        print(f"  每分钟积分限制: {summary['scheduler']['max_points_per_minute']}")
        print(f"  自适应限流: {'启用' if summary['scheduler']['enable_adaptive_throttling'] else '禁用'}")

        print(f"\n[存储配置]")
        print(f"  存储目录: {summary['storage']['base_dir']}")
        print(f"  默认格式: {summary['storage']['default_format']}")
        print(f"  启用缓存: {'是' if summary['storage']['enable_caching'] else '否'}")
        if summary['storage']['enable_caching']:
            print(f"  缓存大小: {summary['storage']['cache_size_mb']} MB")

        print(f"\n[质量检查]")
        print(f"  自动修复: {'是' if summary['quality']['enable_auto_fix'] else '否'}")
        print(f"  最低质量分数: {summary['quality']['min_quality_score']}")
        print(f"  生成报告: {'是' if summary['quality']['generate_reports'] else '否'}")

        print(f"\n[API配置]")
        print(f"  启用API: {summary['api']['enabled_count']}")
        print(f"  禁用API: {summary['api']['disabled_count']}")
        print(f"  自定义参数: {summary['api']['custom_params_count']}")

        print("="*60)


# 便捷函数
def create_config_manager(config_file: Optional[str] = None) -> TushareConfigManager:
    """创建配置管理器"""
    return TushareConfigManager(config_file)


def load_config_from_file(config_file: Union[str, Path]) -> SystemConfig:
    """从文件加载配置"""
    manager = TushareConfigManager(config_file)
    return manager.config


def generate_config_templates(output_dir: Path):
    """生成所有配置模板"""
    output_dir.mkdir(parents=True, exist_ok=True)

    for profile in ConfigProfile:
        template_file = output_dir / f"config_{profile.value}.json"
        manager = TushareConfigManager()
        manager.apply_profile(profile)
        manager.save_config(template_file)

    logger.info(f"配置模板已生成到: {output_dir}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Tushare配置管理工具")
    parser.add_argument("--config", type=Path, help="配置文件路径", default="tushare_config.json")
    parser.add_argument("--profile", choices=[p.value for p in ConfigProfile],
                       help="应用配置模板")
    parser.add_argument("--validate", action="store_true", help="验证配置")
    parser.add_argument("--summary", action="store_true", help="显示配置摘要")
    parser.add_argument("--generate-templates", type=Path, help="生成配置模板目录")
    parser.add_argument("--create-template", type=Path, help="创建配置模板")

    args = parser.parse_args()

    try:
        manager = TushareConfigManager(args.config)

        if args.profile:
            manager.apply_profile(ConfigProfile(args.profile))
            manager.save_config()

        if args.validate:
            errors = manager.validate_config()
            if errors:
                print("配置验证失败:")
                for error in errors:
                    print(f"  - {error}")
            else:
                print("配置验证通过")

        if args.summary:
            manager.print_config_summary()

        if args.generate_templates:
            generate_config_templates(args.generate_templates)

        if args.create_template:
            if args.profile:
                manager.create_template_file(ConfigProfile(args.profile), args.create_template)
            else:
                print("请指定配置模板 (--profile)")

    except Exception as e:
        print(f"错误: {e}")
        exit(1)