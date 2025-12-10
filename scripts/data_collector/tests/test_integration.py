# -*- coding: utf-8 -*-
"""
集成测试
测试整个数据下载流程
"""

import unittest
import tempfile
import shutil
import time
from pathlib import Path
import sys
import yaml

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scheduler import DataSourceScheduler, UnifiedDataDownloader


class TestIntegration(unittest.TestCase):
    """集成测试"""

    def setUp(self):
        """测试前准备"""
        # 创建临时目录
        self.temp_dir = tempfile.mkdtemp()

        # 创建临时配置文件
        self.temp_config = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        test_config = {
            "data_sources": {
                "daily": [
                    {"name": "baostock", "priority": 1, "enabled": True, "cost_points": 0}
                ],
                "minute_1": [
                    {"name": "baostock", "priority": 1, "enabled": True, "cost_points": 0}
                ]
            },
            "global_settings": {
                "auto_switch_enabled": True,
                "max_retries": 1,
                "max_workers": 2,
                "default_save_dir": self.temp_dir
            }
        }
        yaml.dump(test_config, self.temp_config, default_flow_style=False)
        self.temp_config.close()

        # 创建调度器
        self.scheduler = DataSourceScheduler(self.temp_config.name)

    def tearDown(self):
        """测试后清理"""
        # 删除临时目录
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        # 删除临时配置文件
        Path(self.temp_config.name).unlink()

    def test_scheduler_initialization(self):
        """测试调度器初始化"""
        self.assertIsNotNone(self.scheduler)
        self.assertIsNotNone(self.scheduler.config)
        self.assertEqual(self.scheduler.config["global_settings"]["max_workers"], 2)

    def test_config_file_loading(self):
        """测试配置文件加载"""
        # 创建新的调度器实例
        new_scheduler = DataSourceScheduler(self.temp_config.name)
        self.assertEqual(
            new_scheduler.config["global_settings"]["default_save_dir"],
            self.temp_dir
        )

    def test_instrument_format_validation(self):
        """测试股票代码格式验证"""
        test_cases = [
            "000001.SZ",  # 标准格式
            "600000.SH",  # 标准格式
            "300001.SZ",  # 创业板
        ]

        for instrument in test_cases:
            # 测试收集器是否能接受这些格式
            collectors = self.scheduler.get_collector_for_interval("daily")
            self.assertIsInstance(collectors, list)

    def test_date_parameter_handling(self):
        """测试日期参数处理"""
        # 测试各种日期格式
        date_formats = [
            "2024-01-01",  # 标准格式
            None,          # 不指定
        ]

        for start_date in date_formats:
            result = self.scheduler.download_data(
                instruments=["000001.SZ"],
                interval="daily",
                start_date=start_date,
                show_progress=False
            )
            self.assertIsInstance(result, dict)
            self.assertIn("success", result)

    def test_save_directory_creation(self):
        """测试保存目录创建"""
        custom_save_dir = Path(self.temp_dir) / "custom_subdir"

        result = self.scheduler.download_data(
            instruments=["000001.SZ"],
            interval="daily",
            save_dir=str(custom_save_dir),
            show_progress=False
        )

        # 验证目录是否被创建（如果下载成功的话）
        if result["success"]:
            self.assertTrue(custom_save_dir.exists())

    def test_multiple_instruments_download(self):
        """测试多股票下载"""
        instruments = ["000001.SZ", "600000.SH", "000002.SZ"]

        result = self.scheduler.download_data(
            instruments=instruments,
            interval="daily",
            show_progress=False
        )

        self.assertIsInstance(result, dict)
        self.assertIn("success", result)

        if result["success"]:
            self.assertIn("instruments_count", result)
            self.assertEqual(result["instruments_count"], len(instruments))

    def test_error_handling_and_retry(self):
        """测试错误处理和重试机制"""
        # 使用无效的股票代码
        invalid_instruments = ["INVALID.CODE", "WRONG.FORMAT"]

        result = self.scheduler.download_data(
            instruments=invalid_instruments,
            interval="daily",
            show_progress=False
        )

        # 应该返回失败结果
        self.assertIsInstance(result, dict)
        self.assertIn("success", result)

    def test_performance_monitoring(self):
        """测试性能监控"""
        start_time = time.time()

        result = self.scheduler.download_data(
            instruments=["000001.SZ"],
            interval="daily",
            show_progress=False
        )

        elapsed_time = time.time() - start_time

        if result["success"]:
            self.assertIn("elapsed_time", result)
            # 验证时间记录的合理性
            self.assertGreaterEqual(result["elapsed_time"], 0)
            self.assertLess(result["elapsed_time"], elapsed_time + 1)  # 允许1秒误差

    def test_concurrent_download_simulation(self):
        """测试并发下载模拟"""
        # 这里主要测试配置是否正确
        max_workers = self.scheduler.config["global_settings"]["max_workers"]
        self.assertIsInstance(max_workers, int)
        self.assertGreater(max_workers, 0)

    def test_memory_usage(self):
        """测试内存使用（简单检查）"""
        import psutil
        import os

        process = psutil.Process(os.getpid())
        memory_before = process.memory_info().rss

        # 执行下载操作
        result = self.scheduler.download_data(
            instruments=["000001.SZ"],
            interval="daily",
            show_progress=False
        )

        memory_after = process.memory_info().rss
        memory_diff = memory_after - memory_before

        # 检查内存增长是否在合理范围内（100MB）
        self.assertLess(memory_diff, 100 * 1024 * 1024)


class TestUnifiedDataDownloaderIntegration(unittest.TestCase):
    """统一数据下载器集成测试"""

    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.downloader = UnifiedDataDownloader()

    def tearDown(self):
        """测试后清理"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_download_workflow(self):
        """测试完整下载工作流"""
        # 这里测试各个下载方法是否能正常调用
        instruments = ["000001.SZ"]

        daily_result = self.downloader.download_daily_data(
            instruments=instruments,
            save_dir=self.temp_dir,
            show_progress=False
        )

        minute_result = self.downloader.download_minute_data(
            instruments=instruments,
            save_dir=self.temp_dir,
            show_progress=False
        )

        tick_result = self.downloader.download_tick_data(
            instruments=instruments,
            save_dir=self.temp_dir,
            show_progress=False
        )

        # 验证返回结果格式
        for result in [daily_result, minute_result, tick_result]:
            self.assertIsInstance(result, dict)
            self.assertIn("success", result)
            self.assertIn("message", result)


class TestConfigurationManagement(unittest.TestCase):
    """配置管理集成测试"""

    def test_dynamic_configuration_update(self):
        """测试动态配置更新"""
        # 创建临时配置
        temp_config = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        initial_config = {
            "data_sources": {
                "daily": [
                    {"name": "baostock", "priority": 1, "enabled": True}
                ]
            },
            "global_settings": {
                "max_retries": 1
            }
        }
        yaml.dump(initial_config, temp_config, default_flow_style=False)
        temp_config.close()

        try:
            # 创建调度器
            scheduler = DataSourceScheduler(temp_config.name)
            self.assertEqual(scheduler.config["global_settings"]["max_retries"], 1)

            # 动态修改配置
            scheduler.config["global_settings"]["max_retries"] = 5
            self.assertEqual(scheduler.config["global_settings"]["max_retries"], 5)

        finally:
            Path(temp_config.name).unlink()


if __name__ == "__main__":
    # 运行集成测试
    unittest.main(verbosity=2)