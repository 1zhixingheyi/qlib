# -*- coding: utf-8 -*-
"""
调度器单元测试
"""

import unittest
import tempfile
import yaml
from pathlib import Path
import sys

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# 直接导入当前目录的模块
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from scheduler import DataSourceScheduler, UnifiedDataDownloader, download_a_share_data
except ImportError:
    # 如果失败，尝试绝对导入
    from scripts.data_collector.scheduler import DataSourceScheduler, UnifiedDataDownloader, download_a_share_data


class TestDataSourceScheduler(unittest.TestCase):
    """数据源调度器测试"""

    def setUp(self):
        """测试前准备"""
        # 创建临时配置文件
        self.temp_config = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        self.test_config = {
            "data_sources": {
                "daily": [
                    {"name": "baostock", "priority": 1, "enabled": True}
                ],
                "minute_1": [
                    {"name": "qmt", "priority": 1, "enabled": False}
                ]
            },
            "global_settings": {
                "auto_switch_enabled": True,
                "max_retries": 2,
                "max_workers": 4
            }
        }
        yaml.dump(self.test_config, self.temp_config, default_flow_style=False)
        self.temp_config.close()

        self.scheduler = DataSourceScheduler(self.temp_config.name)

    def tearDown(self):
        """测试后清理"""
        # 删除临时文件
        Path(self.temp_config.name).unlink()

    def test_load_config(self):
        """测试配置加载"""
        self.assertEqual(self.scheduler.config["global_settings"]["max_retries"], 2)
        self.assertEqual(len(self.scheduler.config["data_sources"]["daily"]), 1)

    def test_get_default_config(self):
        """测试默认配置"""
        scheduler = DataSourceScheduler("non_existent_file.yaml")
        config = scheduler.config
        self.assertIn("data_sources", config)
        self.assertIn("global_settings", config)

    def test_map_interval(self):
        """测试时间周期映射"""
        self.assertEqual(self.scheduler._map_interval("1d"), "daily")
        self.assertEqual(self.scheduler._map_interval("1min"), "minute_1")
        self.assertEqual(self.scheduler._map_interval("5min"), "minute_5")
        self.assertEqual(self.scheduler._map_interval("unknown"), "unknown")

    def test_get_collector_for_interval(self):
        """测试获取收集器"""
        collectors = self.scheduler.get_collector_for_interval("daily")
        # 由于baostock可能没有安装，这里主要测试逻辑
        self.assertIsInstance(collectors, list)

        # 测试不支持的周期
        collectors = self.scheduler.get_collector_for_interval("unsupported")
        self.assertEqual(len(collectors), 0)

    def test_get_config_summary(self):
        """测试配置摘要"""
        summary = self.scheduler.get_config_summary()
        self.assertIn("total_collectors", summary)
        self.assertIn("available_collectors", summary)
        self.assertIn("supported_intervals", summary)
        self.assertIn("global_settings", summary)

    def test_download_data_invalid_instruments(self):
        """测试无效股票代码下载"""
        result = self.scheduler.download_data(
            instruments=["INVALID.CODE"],
            interval="1d",
            show_progress=False
        )
        # 应该失败，因为没有可用的收集器或股票代码无效
        self.assertFalse(result["success"])

    def test_download_data_no_collectors(self):
        """测试没有可用收集器的情况"""
        result = self.scheduler.download_data(
            instruments=["000001.SZ"],
            interval="unsupported_interval",
            show_progress=False
        )
        self.assertFalse(result["success"])
        self.assertIn("没有可用的收集器", result["message"])


class TestUnifiedDataDownloader(unittest.TestCase):
    """统一数据下载器测试"""

    def setUp(self):
        """测试前准备"""
        self.downloader = UnifiedDataDownloader()

    def test_download_daily_data(self):
        """测试下载日线数据"""
        # 使用模拟数据测试
        result = self.downloader.download_daily_data(
            instruments=["000001.SZ"],
            show_progress=False
        )
        # 结果应该是字典格式
        self.assertIsInstance(result, dict)
        self.assertIn("success", result)

    def test_download_minute_data(self):
        """测试下载分钟数据"""
        result = self.downloader.download_minute_data(
            instruments=["000001.SZ"],
            show_progress=False
        )
        self.assertIsInstance(result, dict)
        self.assertIn("success", result)

    def test_download_tick_data(self):
        """测试下载tick数据"""
        result = self.downloader.download_tick_data(
            instruments=["000001.SZ"],
            show_progress=False
        )
        self.assertIsInstance(result, dict)
        self.assertIn("success", result)


class TestConvenienceFunctions(unittest.TestCase):
    """便捷函数测试"""

    def test_download_a_share_data_default_intervals(self):
        """测试默认下载日线数据"""
        result = download_a_share_data(
            instruments=["000001.SZ"],
            show_progress=False
        )
        self.assertIsInstance(result, dict)
        self.assertIn("all_success", result)
        self.assertIn("results", result)
        self.assertEqual(result["total_intervals"], 1)

    def test_download_a_share_data_multiple_intervals(self):
        """测试下载多周期数据"""
        result = download_a_share_data(
            instruments=["000001.SZ"],
            intervals=["1d", "1min"],
            show_progress=False
        )
        self.assertIsInstance(result, dict)
        self.assertIn("all_success", result)
        self.assertIn("results", result)
        self.assertEqual(len(result["results"]), 2)
        self.assertEqual(result["total_intervals"], 2)

    def test_download_a_share_data_empty_instruments(self):
        """测试空股票列表"""
        result = download_a_share_data(
            instruments=[],
            show_progress=False
        )
        # 应该返回空结果或失败
        self.assertIsInstance(result, dict)


class TestConfigValidation(unittest.TestCase):
    """配置验证测试"""

    def test_invalid_yaml_config(self):
        """测试无效YAML配置"""
        # 创建无效的YAML文件
        temp_config = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        temp_config.write("invalid: yaml: content: [")
        temp_config.close()

        try:
            # 应该回退到默认配置
            scheduler = DataSourceScheduler(temp_config.name)
            config = scheduler.config
            self.assertIn("data_sources", config)
        finally:
            Path(temp_config.name).unlink()

    def test_missing_config_file(self):
        """测试配置文件不存在"""
        scheduler = DataSourceScheduler("non_existent_config_file.yaml")
        config = scheduler.config
        self.assertIn("data_sources", config)
        self.assertIn("global_settings", config)


if __name__ == "__main__":
    # 运行测试
    unittest.main(verbosity=2)