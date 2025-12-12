#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare数据下载高级调度器
实现智能任务调度、并发控制和资源管理

Author: Claude Code Assistant
Date: 2025-01-11
Version: 2.0
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import threading
import queue
from concurrent.futures import ThreadPoolExecutor
import heapq
from loguru import logger

import pandas as pd
import numpy as np

import sys
sys.path.append(str(Path(__file__).parent.parent))

# 注释掉不必要的外部依赖导入
# from data_collector.base import BaseCollector
# from data_collector.config_manager import get_config_manager
from tushare_full_downloader import TushareFullDataDownloader, DataDownloadConfig, TushareAPIDefinition


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRY = "retry"


class TaskPriority(Enum):
    """任务优先级枚举"""
    CRITICAL = 1    # 关键任务（如基础信息）
    HIGH = 2        # 高优先级（如日线数据）
    MEDIUM = 3      # 中等优先级（如财务数据）
    LOW = 4         # 低优先级（如概念分类）
    BACKGROUND = 5  # 后台任务（如历史数据补充）


@dataclass
class DownloadTask:
    """下载任务定义"""
    task_id: str
    api_name: str
    priority: TaskPriority
    params: Dict[str, Any] = field(default_factory=dict)
    retry_count: int = 0
    max_retries: int = 3
    created_at: datetime = field(default_factory=datetime.now)
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: TaskStatus = TaskStatus.PENDING
    error_message: Optional[str] = None
    result: Optional[pd.DataFrame] = None
    points_cost: int = 1
    estimated_duration: float = 60.0  # 预估执行时间（秒）

    def __lt__(self, other):
        """用于优先队列排序"""
        if self.priority.value != other.priority.value:
            return self.priority.value < other.priority.value
        return self.created_at < other.created_at


@dataclass
class SchedulerConfig:
    """调度器配置"""
    max_concurrent_tasks: int = 5
    max_points_per_minute: int = 200
    max_points_per_hour: int = 1000
    max_daily_points: int = 20000
    task_timeout: int = 300  # 任务超时时间（秒）
    retry_delay: float = 5.0  # 重试延迟（秒）
    cleanup_interval: int = 3600  # 清理间隔（秒）
    enable_priority_boost: bool = True  # 启用优先级提升
    enable_adaptive_throttling: bool = True  # 启用自适应限流
    save_statistics: bool = True  # 保存统计信息


class PointsTracker:
    """积分使用跟踪器"""

    def __init__(self, config: SchedulerConfig):
        self.config = config
        self.points_used_minute = 0
        self.points_used_hour = 0
        self.points_used_day = 0
        self.minute_reset_time = time.time() + 60
        self.hour_reset_time = time.time() + 3600
        self.day_reset_time = time.time() + 86400
        self.lock = threading.Lock()

    def can_consume_points(self, points: int) -> bool:
        """检查是否可以消耗指定积分"""
        with self.lock:
            self._reset_counters_if_needed()
            return (
                self.points_used_minute + points <= self.config.max_points_per_minute and
                self.points_used_hour + points <= self.config.max_points_per_hour and
                self.points_used_day + points <= self.config.max_daily_points
            )

    def consume_points(self, points: int) -> bool:
        """消耗积分"""
        with self.lock:
            if not self.can_consume_points(points):
                return False

            self._reset_counters_if_needed()
            self.points_used_minute += points
            self.points_used_hour += points
            self.points_used_day += points
            return True

    def _reset_counters_if_needed(self):
        """如果需要，重置计数器"""
        now = time.time()

        if now >= self.minute_reset_time:
            self.points_used_minute = 0
            self.minute_reset_time = now + 60

        if now >= self.hour_reset_time:
            self.points_used_hour = 0
            self.hour_reset_time = now + 3600

        if now >= self.day_reset_time:
            self.points_used_day = 0
            self.day_reset_time = now + 86400

    def get_usage_stats(self) -> Dict[str, Any]:
        """获取使用统计"""
        with self.lock:
            self._reset_counters_if_needed()
            return {
                'minute': {
                    'used': self.points_used_minute,
                    'limit': self.config.max_points_per_minute,
                    'remaining': self.config.max_points_per_minute - self.points_used_minute
                },
                'hour': {
                    'used': self.points_used_hour,
                    'limit': self.config.max_points_per_hour,
                    'remaining': self.config.max_points_per_hour - self.points_used_hour
                },
                'day': {
                    'used': self.points_used_day,
                    'limit': self.config.max_daily_points,
                    'remaining': self.config.max_daily_points - self.points_used_day
                }
            }


class TushareTaskScheduler:
    """Tushare任务调度器"""

    def __init__(self, downloader: TushareFullDataDownloader, config: SchedulerConfig):
        self.downloader = downloader
        self.config = config
        self.points_tracker = PointsTracker(config)

        # 任务队列和执行状态
        self.task_queue = []  # 优先队列
        self.running_tasks: Dict[str, DownloadTask] = {}
        self.completed_tasks: Dict[str, DownloadTask] = {}
        self.failed_tasks: Dict[str, DownloadTask] = {}

        # 线程池和锁
        self.executor = ThreadPoolExecutor(max_workers=config.max_concurrent_tasks)
        self.queue_lock = threading.Lock()
        self.scheduler_running = False
        self.scheduler_thread = None

        # 统计信息
        self.stats = {
            'total_tasks_created': 0,
            'total_tasks_completed': 0,
            'total_tasks_failed': 0,
            'total_points_consumed': 0,
            'average_task_duration': 0.0,
            'scheduler_start_time': None,
            'last_cleanup_time': None
        }

    def add_task(self, api_name: str, params: Dict[str, Any],
                 priority: TaskPriority = TaskPriority.MEDIUM,
                 max_retries: int = 3) -> str:
        """添加下载任务"""
        task_id = f"{api_name}_{int(time.time() * 1000)}"

        # 获取API信息
        api_info = TushareAPIDefinition.get_api_info(api_name)
        points_cost = api_info.get("points", 1)

        # 创建任务
        task = DownloadTask(
            task_id=task_id,
            api_name=api_name,
            priority=priority,
            params=params,
            max_retries=max_retries,
            points_cost=points_cost,
            estimated_duration=self._estimate_task_duration(api_name, params)
        )

        # 添加到队列
        with self.queue_lock:
            heapq.heappush(self.task_queue, task)
            self.stats['total_tasks_created'] += 1

        logger.info(f"添加任务: {task_id} (API: {api_name}, 优先级: {priority.name})")
        return task_id

    def add_batch_tasks(self, api_name: str, params_list: List[Dict[str, Any]],
                       priority: TaskPriority = TaskPriority.MEDIUM) -> List[str]:
        """批量添加任务"""
        task_ids = []
        for params in params_list:
            task_id = self.add_task(api_name, params, priority)
            task_ids.append(task_id)

        logger.info(f"批量添加任务: {len(task_ids)} 个 (API: {api_name})")
        return task_ids

    def _estimate_task_duration(self, api_name: str, params: Dict[str, Any]) -> float:
        """估算任务执行时间"""
        # 基于API类型和历史数据估算
        base_durations = {
            'daily': 30.0,
            'weekly': 25.0,
            'monthly': 20.0,
            'bar': 45.0,
            'income': 60.0,
            'balancesheet': 60.0,
            'cashflow': 60.0,
            'fina_indicator': 40.0,
            'stock_basic': 10.0,
            'trade_cal': 15.0
        }

        base_duration = base_durations.get(api_name, 30.0)

        # 根据参数调整
        if 'ts_code' in params:
            # 单股票任务
            base_duration *= 0.3
        if 'start_date' in params and 'end_date' in params:
            # 根据日期范围调整
            start = datetime.strptime(params['start_date'], '%Y%m%d')
            end = datetime.strptime(params['end_date'], '%Y%m%d')
            days = (end - start).days
            base_duration *= min(days / 365.0, 2.0)  # 最多2倍

        return base_duration

    def start_scheduler(self):
        """启动调度器"""
        if self.scheduler_running:
            logger.warning("调度器已在运行")
            return

        self.scheduler_running = True
        self.stats['scheduler_start_time'] = datetime.now()

        self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.scheduler_thread.start()

        logger.info("任务调度器已启动")

    def stop_scheduler(self):
        """停止调度器"""
        self.scheduler_running = False
        if self.scheduler_thread:
            self.scheduler_thread.join()

        # 等待所有运行任务完成
        self.executor.shutdown(wait=True)

        logger.info("任务调度器已停止")

    def _scheduler_loop(self):
        """调度器主循环"""
        logger.info("调度器主循环开始")

        while self.scheduler_running:
            try:
                # 清理已完成的任务
                self._cleanup_completed_tasks()

                # 获取下一个可执行的任务
                task = self._get_next_task()
                if task:
                    # 检查积分限制
                    if self.points_tracker.can_consume_points(task.points_cost):
                        # 执行任务
                        self._execute_task(task)
                    else:
                        # 积分不足，等待
                        logger.debug("积分限制，等待执行任务")
                        time.sleep(1)
                else:
                    # 没有待执行任务，短暂休眠
                    time.sleep(0.5)

                # 自适应限流
                if self.config.enable_adaptive_throttling:
                    self._adaptive_throttling()

            except Exception as e:
                logger.error(f"调度器循环错误: {e}")
                time.sleep(1)

    def _get_next_task(self) -> Optional[DownloadTask]:
        """获取下一个待执行任务"""
        with self.queue_lock:
            while self.task_queue:
                task = heapq.heappop(self.task_queue)

                # 检查任务状态
                if task.status == TaskStatus.CANCELLED:
                    continue

                # 检查重试任务
                if task.status == TaskStatus.RETRY:
                    if time.time() < task.scheduled_at.timestamp():
                        # 重试时间未到，重新放回队列
                        heapq.heappush(self.task_queue, task)
                        continue

                # 检查运行任务数量限制
                if len(self.running_tasks) >= self.config.max_concurrent_tasks:
                    # 达到并发限制，重新放回队列
                    heapq.heappush(self.task_queue, task)
                    return None

                return task

        return None

    def _execute_task(self, task: DownloadTask):
        """执行任务"""
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now()
        self.running_tasks[task.task_id] = task

        logger.info(f"开始执行任务: {task.task_id}")

        # 提交到线程池执行
        future = self.executor.submit(self._execute_task_worker, task)
        future.add_done_callback(lambda f: self._task_completed(f, task))

    def _execute_task_worker(self, task: DownloadTask) -> Tuple[bool, Optional[pd.DataFrame], Optional[str]]:
        """任务工作函数"""
        try:
            # 消耗积分
            if not self.points_tracker.consume_points(task.points_cost):
                return False, None, "积分不足"

            # 执行下载
            api_info = TushareAPIDefinition.get_api_info(task.api_name)
            method_name = api_info["method"]
            api_method = getattr(self.downloader.pro_client, method_name)

            result_df = api_method(**task.params)

            if result_df is not None and not result_df.empty:
                # 保存数据
                self.downloader.save_data(result_df, task.api_name, f"_{task.task_id}")
                return True, result_df, None
            else:
                return False, None, "返回空数据"

        except Exception as e:
            error_msg = str(e)
            logger.error(f"执行任务 {task.task_id} 失败: {error_msg}")
            return False, None, error_msg

    def _task_completed(self, future, task: DownloadTask):
        """任务完成回调"""
        try:
            success, result_df, error_msg = future.result()

            # 移除运行任务
            if task.task_id in self.running_tasks:
                del self.running_tasks[task.task_id]

            # 更新任务状态
            task.completed_at = datetime.now()
            task.result = result_df

            if success:
                task.status = TaskStatus.COMPLETED
                self.completed_tasks[task.task_id] = task
                self.stats['total_tasks_completed'] += 1
                self.stats['total_points_consumed'] += task.points_cost

                logger.info(f"任务完成: {task.task_id}")
            else:
                # 检查是否需要重试
                if task.retry_count < task.max_retries:
                    task.retry_count += 1
                    task.status = TaskStatus.RETRY
                    task.scheduled_at = datetime.now() + timedelta(seconds=self.config.retry_delay)
                    task.error_message = error_msg

                    # 重新加入队列
                    with self.queue_lock:
                        heapq.heappush(self.task_queue, task)

                    logger.warning(f"任务失败，准备重试: {task.task_id} (第 {task.retry_count} 次)")
                else:
                    task.status = TaskStatus.FAILED
                    task.error_message = error_msg
                    self.failed_tasks[task.task_id] = task
                    self.stats['total_tasks_failed'] += 1

                    logger.error(f"任务最终失败: {task.task_id}")

            # 更新平均执行时间
            self._update_average_task_duration(task)

        except Exception as e:
            logger.error(f"处理任务完成回调失败: {e}")

    def _update_average_task_duration(self, task: DownloadTask):
        """更新平均任务执行时间"""
        if task.started_at and task.completed_at:
            duration = (task.completed_at - task.started_at).total_seconds()
            current_avg = self.stats['average_task_duration']
            count = self.stats['total_tasks_completed']

            # 计算新的平均值
            new_avg = (current_avg * (count - 1) + duration) / count
            self.stats['average_task_duration'] = new_avg

    def _cleanup_completed_tasks(self):
        """清理已完成的任务"""
        now = datetime.now()
        cutoff_time = now - timedelta(hours=1)  # 保留1小时内的完成记录

        # 清理完成的任务
        completed_to_remove = [
            task_id for task_id, task in self.completed_tasks.items()
            if task.completed_at and task.completed_at < cutoff_time
        ]

        for task_id in completed_to_remove:
            del self.completed_tasks[task_id]

        # 清理失败的任务
        failed_to_remove = [
            task_id for task_id, task in self.failed_tasks.items()
            if task.completed_at and task.completed_at < cutoff_time
        ]

        for task_id in failed_to_remove:
            del self.failed_tasks[task_id]

        if completed_to_remove or failed_to_remove:
            logger.debug(f"清理任务: {len(completed_to_remove)} 完成, {len(failed_to_remove)} 失败")

        self.stats['last_cleanup_time'] = now

    def _adaptive_throttling(self):
        """自适应限流"""
        # 根据积分使用情况调整请求频率
        usage_stats = self.points_tracker.get_usage_stats()

        minute_usage_ratio = usage_stats['minute']['used'] / usage_stats['minute']['limit']
        hour_usage_ratio = usage_stats['hour']['used'] / usage_stats['hour']['limit']

        # 如果积分使用率过高，调整并发数
        if minute_usage_ratio > 0.8 or hour_usage_ratio > 0.7:
            # 降低并发
            new_max_workers = max(1, self.config.max_concurrent_tasks // 2)
            if len(self.running_tasks) >= new_max_workers:
                logger.debug("积分使用率过高，启动限流")

        # 动态调整优先级
        if self.config.enable_priority_boost:
            self._priority_boost()

    def _priority_boost(self):
        """优先级提升机制"""
        # 对于长时间未执行的任务，提升优先级
        with self.queue_lock:
            now = datetime.now()
            for task in self.task_queue:
                if task.status == TaskStatus.PENDING:
                    wait_time = (now - task.created_at).total_seconds()
                    if wait_time > 300:  # 等待超过5分钟
                        # 提升优先级
                        if task.priority.value > TaskPriority.HIGH.value:
                            task.priority = TaskPriority(task.priority.value - 1)
                            logger.debug(f"提升任务优先级: {task.task_id} -> {task.priority.name}")

            # 重新堆化（因为优先级可能已改变）
            heapq.heapify(self.task_queue)

    def get_scheduler_status(self) -> Dict[str, Any]:
        """获取调度器状态"""
        return {
            'scheduler_running': self.scheduler_running,
            'queue_length': len(self.task_queue),
            'running_tasks': len(self.running_tasks),
            'completed_tasks': len(self.completed_tasks),
            'failed_tasks': len(self.failed_tasks),
            'points_usage': self.points_tracker.get_usage_stats(),
            'statistics': self.stats,
            'next_tasks': [
                {
                    'task_id': task.task_id,
                    'api_name': task.api_name,
                    'priority': task.priority.name,
                    'points_cost': task.points_cost,
                    'wait_time': (datetime.now() - task.created_at).total_seconds()
                }
                for task in sorted(self.task_queue)[:10]  # 显示前10个任务
            ]
        }

    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        with self.queue_lock:
            for i, task in enumerate(self.task_queue):
                if task.task_id == task_id:
                    task.status = TaskStatus.CANCELLED
                    return True

        # 检查运行中的任务
        if task_id in self.running_tasks:
            # 运行中的任务无法直接取消，但可以标记
            self.running_tasks[task_id].status = TaskStatus.CANCELLED
            logger.warning(f"任务 {task_id} 正在运行，已标记为取消")
            return True

        return False

    def save_statistics(self, save_dir: Path):
        """保存统计信息"""
        if not self.config.save_statistics:
            return

        stats = {
            'scheduler_status': self.get_scheduler_status(),
            'completed_tasks_summary': {
                task_id: {
                    'api_name': task.api_name,
                    'priority': task.priority.name,
                    'duration': (task.completed_at - task.started_at).total_seconds() if task.started_at and task.completed_at else None,
                    'points_cost': task.points_cost,
                    'retry_count': task.retry_count
                }
                for task_id, task in self.completed_tasks.items()
            },
            'failed_tasks_summary': {
                task_id: {
                    'api_name': task.api_name,
                    'priority': task.priority.name,
                    'error_message': task.error_message,
                    'retry_count': task.retry_count
                }
                for task_id, task in self.failed_tasks.items()
            },
            'generated_at': datetime.now().isoformat()
        }

        # 保存到文件
        stats_file = save_dir / f"scheduler_stats_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2, ensure_ascii=False)

        logger.info(f"调度器统计信息已保存: {stats_file}")


# 使用示例和便捷函数
def create_comprehensive_download_schedule(save_dir: str, token: Optional[str] = None) -> TushareTaskScheduler:
    """创建综合下载调度"""
    # 配置下载器
    download_config = DataDownloadConfig(
        save_dir=save_dir,
        token=token,
        minute_data_years=3,
        full_history_data=True,
        save_format="parquet"
    )

    # 创建下载器
    downloader = TushareFullDataDownloader(download_config)

    # 配置调度器
    scheduler_config = SchedulerConfig(
        max_concurrent_tasks=3,
        max_points_per_minute=200,
        max_points_per_hour=5000,
        max_daily_points=20000,
        enable_adaptive_throttling=True,
        enable_priority_boost=True
    )

    # 创建调度器
    scheduler = TushareTaskScheduler(downloader, scheduler_config)

    return scheduler


def setup_daily_download_schedule(scheduler: TushareTaskScheduler):
    """设置每日下载任务计划"""
    # 关键基础信息（最高优先级）
    scheduler.add_task("stock_basic", {}, TaskPriority.CRITICAL)
    scheduler.add_task("trade_cal", {"exchange": "SSE,SZSE"}, TaskPriority.CRITICAL)

    # 日线行情（高优先级）
    # 这里需要获取股票列表后添加具体任务
    # 示例：
    # scheduler.add_task("daily", {"ts_code": "000001.SZ", "start_date": "20240101", "end_date": "20241201"}, TaskPriority.HIGH)

    # 财务数据（中等优先级）
    # scheduler.add_task("fina_indicator", {"ts_code": "000001.SZ", "start_date": "20240101", "end_date": "20241201"}, TaskPriority.MEDIUM)

    logger.info("每日下载任务计划设置完成")


if __name__ == "__main__":
    # 示例使用
    scheduler = create_comprehensive_download_schedule("scheduled_download_data")

    try:
        # 启动调度器
        scheduler.start_scheduler()

        # 设置任务计划
        setup_daily_download_schedule(scheduler)

        # 模拟运行一段时间
        logger.info("调度器运行中，按 Ctrl+C 停止...")
        while True:
            status = scheduler.get_scheduler_status()
            logger.info(f"状态: 队列={status['queue_length']}, 运行={status['running_tasks']}, 完成={status['completed_tasks']}")
            time.sleep(30)

    except KeyboardInterrupt:
        logger.info("用户停止调度器")
    finally:
        scheduler.stop_scheduler()
        scheduler.save_statistics(Path("scheduled_download_data"))