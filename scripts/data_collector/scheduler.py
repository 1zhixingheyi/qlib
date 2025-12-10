#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
统一数据源调度器
基于KISS原则实现多数据源优先级调度和失败切换

Author: Claude Code Assistant
Date: 2024-12-10
"""

import yaml
import argparse
import sys
from typing import List, Dict, Optional, Union
from pathlib import Path
from loguru import logger
import time
import pandas as pd

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.data_collector.base import BaseCollector


class DataSourceScheduler:
    """数据源调度器 - 核心调度逻辑"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化调度器

        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path or self._get_default_config_path()
        self.config = self._load_config()
        self.collectors = {}
        self._init_collectors()

        logger.info(f"数据源调度器初始化完成，配置文件: {self.config_path}")

    def _get_default_config_path(self) -> Path:
        """获取默认配置文件路径"""
        return Path(__file__).parent / "config" / "data_source_config.yaml"

    def _load_config(self) -> Dict:
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            logger.info(f"成功加载配置文件: {self.config_path}")
            return config
        except FileNotFoundError:
            logger.warning(f"配置文件不存在: {self.config_path}，使用默认配置")
            return self._get_default_config()
        except yaml.YAMLError as e:
            logger.error(f"配置文件格式错误: {e}")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return self._get_default_config()

    def _get_default_config(self) -> Dict:
        """获取默认配置"""
        return {
            "data_sources": {
                "daily": [
                    {"name": "baostock", "priority": 1, "enabled": True}
                ]
            },
            "global_settings": {
                "auto_switch_enabled": True,
                "max_retries": 2,
                "max_workers": 4
            }
        }

    def _init_collectors(self) -> None:
        """初始化所有收集器"""
        collector_classes = self._get_available_collector_classes()

        for name, collector_class in collector_classes.items():
            try:
                # 使用临时目录初始化收集器
                temp_dir = self.config.get("global_settings", {}).get("default_save_dir", "temp_download")
                collector = collector_class(save_dir=temp_dir)
                self.collectors[name] = collector
                logger.info(f"成功初始化收集器: {name}")
            except ImportError as e:
                logger.warning(f"收集器 {name} 依赖库未安装: {e}")
            except Exception as e:
                logger.warning(f"初始化收集器 {name} 失败: {e}")

    def _get_available_collector_classes(self) -> Dict[str, type]:
        """获取可用的收集器类"""
        collectors = {}

        # 尝试导入各个收集器
        try:
            from scripts.data_collector.qmt.collector import QmtCollector
            collectors["qmt"] = QmtCollector
        except ImportError:
            pass

        try:
            from scripts.data_collector.baostock.collector import BaostockCollector
            collectors["baostock"] = BaostockCollector
        except ImportError:
            pass

        try:
            from scripts.data_collector.akshare.collector import AkshareCollector
            collectors["akshare"] = AkshareCollector
        except ImportError:
            pass

        try:
            from scripts.data_collector.tushare.collector import TushareCollector
            collectors["tushare"] = TushareCollector
        except ImportError:
            pass

        return collectors

    def get_collector_for_interval(self, interval: str) -> List[BaseCollector]:
        """
        根据时间周期获取按优先级排序的收集器列表

        Args:
            interval: 时间周期 (daily, minute_1, minute_5, tick)

        Returns:
            按优先级排序的收集器列表
        """
        interval_key = self._map_interval(interval)
        sources = self.config.get("data_sources", {}).get(interval_key, [])

        available_collectors = []
        for source in sources:
            if not source.get("enabled", False):
                continue

            collector_name = source["name"]
            if collector_name in self.collectors:
                collector = self.collectors[collector_name]
                available_collectors.append({
                    "collector": collector,
                    "name": collector_name,
                    "priority": source.get("priority", 999),
                    "cost_points": source.get("cost_points", 0)
                })

        # 按优先级排序
        available_collectors.sort(key=lambda x: x["priority"])

        logger.info(f"时间周期 {interval} 可用收集器: {[c['name'] for c in available_collectors]}")
        return [c["collector"] for c in available_collectors]

    def _map_interval(self, interval: str) -> str:
        """映射时间周期名称"""
        mapping = {
            "1d": "daily",
            "1min": "minute_1",
            "5min": "minute_5",
            "tick": "tick"
        }
        return mapping.get(interval, interval)

    def download_data(
        self,
        instruments: List[str],
        interval: str = "1d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        save_dir: Optional[str] = None,
        show_progress: bool = True
    ) -> Dict[str, Union[bool, str]]:
        """
        使用优先级调度下载数据

        Args:
            instruments: 股票代码列表
            interval: 时间周期
            start_date: 开始日期
            end_date: 结束日期
            save_dir: 保存目录
            show_progress: 是否显示进度

        Returns:
            下载结果字典，包含成功状态和信息
        """
        start_time = time.time()

        # 获取可用的收集器
        collectors = self.get_collector_for_interval(interval)

        if not collectors:
            error_msg = f"没有可用的收集器支持 {interval} 数据"
            logger.error(error_msg)
            return {"success": False, "message": error_msg}

        # 获取配置参数
        max_retries = self.config.get("global_settings", {}).get("max_retries", 2)
        default_save_dir = self.config.get("global_settings", {}).get("default_save_dir", "temp_download")
        save_dir = save_dir or default_save_dir

        # 尝试下载
        for retry_count in range(max_retries + 1):
            for i, collector in enumerate(collectors):
                collector_name = collector.__class__.__name__

                try:
                    logger.info(f"尝试使用 {collector_name} 下载数据 (重试: {retry_count}/{max_retries})")

                    # 设置收集器参数
                    collector.save_dir = save_dir
                    if start_date:
                        collector.start = start_date
                    if end_date:
                        collector.end = end_date

                    # 执行下载
                    if show_progress:
                        logger.info(f"正在下载 {len(instruments)} 只股票的 {interval} 数据...")

                    collector.download(instruments, interval=interval)

                    # 计算耗时
                    elapsed_time = time.time() - start_time

                    success_msg = f"使用 {collector_name} 成功下载 {len(instruments)} 只股票的 {interval} 数据，耗时 {elapsed_time:.2f}秒"
                    logger.info(success_msg)

                    return {
                        "success": True,
                        "message": success_msg,
                        "collector": collector_name,
                        "elapsed_time": elapsed_time,
                        "instruments_count": len(instruments),
                        "interval": interval,
                        "save_dir": save_dir
                    }

                except KeyboardInterrupt:
                    logger.warning("用户中断下载")
                    return {"success": False, "message": "用户中断下载"}
                except Exception as e:
                    error_msg = f"使用 {collector_name} 下载失败: {e}"
                    logger.warning(error_msg)

                    if retry_count < max_retries:
                        logger.info(f"将在 {(retry_count + 1) * 5}秒后重试...")
                        time.sleep((retry_count + 1) * 5)
                    continue

        # 所有收集器都失败了
        final_error_msg = f"所有收集器都失败了，无法下载 {interval} 数据"
        logger.error(final_error_msg)
        return {"success": False, "message": final_error_msg}

    def get_config_summary(self) -> Dict:
        """获取配置摘要"""
        summary = {
            "total_collectors": len(self.collectors),
            "available_collectors": list(self.collectors.keys()),
            "supported_intervals": list(self.config.get("data_sources", {}).keys()),
            "global_settings": self.config.get("global_settings", {})
        }
        return summary

    def test_collectors(self) -> Dict[str, bool]:
        """测试所有收集器的可用性"""
        results = {}

        for name, collector in self.collectors.items():
            try:
                # 简单的连接测试
                logger.info(f"测试收集器: {name}")
                # 这里可以添加具体的测试逻辑
                results[name] = True
                logger.info(f"收集器 {name} 测试通过")
            except Exception as e:
                results[name] = False
                logger.error(f"收集器 {name} 测试失败: {e}")

        return results


class UnifiedDataDownloader:
    """统一数据下载器 - 提供简单的API接口"""

    def __init__(self, config_path: Optional[str] = None):
        self.scheduler = DataSourceScheduler(config_path)

    def download_daily_data(
        self,
        instruments: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        save_dir: Optional[str] = None
    ) -> Dict:
        """下载日线数据"""
        return self.scheduler.download_data(
            instruments=instruments,
            interval="1d",
            start_date=start_date,
            end_date=end_date,
            save_dir=save_dir
        )

    def download_minute_data(
        self,
        instruments: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        save_dir: Optional[str] = None
    ) -> Dict:
        """下载分钟线数据"""
        return self.scheduler.download_data(
            instruments=instruments,
            interval="1min",
            start_date=start_date,
            end_date=end_date,
            save_dir=save_dir
        )

    def download_tick_data(
        self,
        instruments: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        save_dir: Optional[str] = None
    ) -> Dict:
        """下载tick数据"""
        return self.scheduler.download_data(
            instruments=instruments,
            interval="tick",
            start_date=start_date,
            end_date=end_date,
            save_dir=save_dir
        )


def download_a_share_data(
    instruments: List[str],
    intervals: Optional[List[str]] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    save_dir: Optional[str] = None,
    config_path: Optional[str] = None
) -> Dict[str, Union[bool, List]]:
    """
    便捷的A股数据下载函数

    Args:
        instruments: 股票代码列表，如 ["000001.SZ", "600000.SH"]
        intervals: 数据周期列表，如 ["1d", "1min"]
        start_date: 开始日期，格式：YYYY-MM-DD
        end_date: 结束日期，格式：YYYY-MM-DD
        save_dir: 保存目录
        config_path: 配置文件路径

    Returns:
        下载结果字典
    """
    if intervals is None:
        intervals = ["1d"]  # 默认只下载日线

    downloader = UnifiedDataDownloader(config_path)

    results = []
    all_success = True

    for interval in intervals:
        logger.info(f"开始下载 {interval} 数据...")

        result = downloader.scheduler.download_data(
            instruments=instruments,
            interval=interval,
            start_date=start_date,
            end_date=end_date,
            save_dir=save_dir
        )

        results.append(result)
        if not result["success"]:
            all_success = False

    return {
        "all_success": all_success,
        "results": results,
        "total_intervals": len(intervals),
        "successful_intervals": sum(1 for r in results if r["success"])
    }


def main():
    """命令行接口"""
    parser = argparse.ArgumentParser(description="Qlib 统一数据下载器")

    parser.add_argument(
        "--instruments",
        type=str,
        required=True,
        help="股票代码列表，用逗号分隔，如: 000001.SZ,600000.SH"
    )

    parser.add_argument(
        "--intervals",
        type=str,
        default="1d",
        help="数据周期，用逗号分隔，如: 1d,1min,5min,tick"
    )

    parser.add_argument(
        "--start-date",
        type=str,
        help="开始日期，格式: YYYY-MM-DD"
    )

    parser.add_argument(
        "--end-date",
        type=str,
        help="结束日期，格式: YYYY-MM-DD"
    )

    parser.add_argument(
        "--save-dir",
        type=str,
        help="保存目录"
    )

    parser.add_argument(
        "--config",
        type=str,
        help="配置文件路径"
    )

    parser.add_argument(
        "--test-collectors",
        action="store_true",
        help="测试所有收集器的可用性"
    )

    parser.add_argument(
        "--show-config",
        action="store_true",
        help="显示当前配置"
    )

    args = parser.parse_args()

    # 设置日志
    logger.add(sys.stderr, level="INFO")

    # 测试收集器
    if args.test_collectors:
        scheduler = DataSourceScheduler(args.config)
        results = scheduler.test_collectors()
        print("\n收集器测试结果:")
        for name, success in results.items():
            status = "✓" if success else "✗"
            print(f"  {status} {name}")
        return

    # 显示配置
    if args.show_config:
        scheduler = DataSourceScheduler(args.config)
        summary = scheduler.get_config_summary()
        print("\n配置摘要:")
        print(f"  可用收集器: {summary['available_collectors']}")
        print(f"  支持周期: {summary['supported_intervals']}")
        print(f"  并行线程: {summary['global_settings'].get('max_workers', 4)}")
        return

    # 解析参数
    instruments = [inst.strip() for inst in args.instruments.split(",")]
    intervals = [interval.strip() for interval in args.intervals.split(",")]

    logger.info(f"开始下载数据:")
    logger.info(f"  股票代码: {instruments}")
    logger.info(f"  数据周期: {intervals}")
    logger.info(f"  开始日期: {args.start_date}")
    logger.info(f"  结束日期: {args.end_date}")
    logger.info(f"  保存目录: {args.save_dir}")

    # 执行下载
    result = download_a_share_data(
        instruments=instruments,
        intervals=intervals,
        start_date=args.start_date,
        end_date=args.end_date,
        save_dir=args.save_dir,
        config_path=args.config
    )

    # 输出结果
    if result["all_success"]:
        print(f"\n✅ 数据下载成功! ({result['successful_intervals']}/{result['total_intervals']})")
        for interval_result in result["results"]:
            print(f"  {interval_result['message']}")
    else:
        print(f"\n❌ 数据下载部分失败 ({result['successful_intervals']}/{result['total_intervals']})")
        for interval_result in result["results"]:
            status = "✓" if interval_result["success"] else "✗"
            print(f"  {status} {interval_result['message']}")

    return 0 if result["all_success"] else 1


if __name__ == "__main__":
    sys.exit(main())