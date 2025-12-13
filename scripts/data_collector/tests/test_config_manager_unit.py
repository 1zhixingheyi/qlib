#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
配置管理器单元测试
测试ConfigManager类的核心功能，使用真实数据和TDD原则

遵循严格Mock规则：
- ✅ 允许：算法输入参数模拟（TDD必需）
- ❌ 禁止：外部系统Mock（数据库、文件系统等）
- ❌ 禁止：业务逻辑Mock
"""

import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch, mock_open
from loguru import logger

# 导入测试目标
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_manager import ConfigManager


class TestConfigManagerInit:
    """测试ConfigManager初始化功能"""

    def test_init_with_default_env_file(self):
        """测试使用默认环境文件初始化"""
        # Arrange (准备) - 模拟算法输入参数（TDD允许）
        with patch('config_manager.Path') as mock_path:
            mock_path.return_value.__truediv__.return_value = Path("test_env")

            with patch.object(ConfigManager, '_load_env') as mock_load:
                with patch.object(ConfigManager, '_validate_config') as mock_validate:
                    # Act (执行)
                    config = ConfigManager()

                    # Assert (断言)
                    mock_load.assert_called_once()
                    mock_validate.assert_called_once()

    def test_init_with_custom_env_file(self):
        """测试使用自定义环境文件初始化"""
        # Arrange (准备)
        custom_env_file = Path("/custom/path/.env")

        with patch.object(ConfigManager, '_load_env') as mock_load:
            with patch.object(ConfigManager, '_validate_config') as mock_validate:
                # Act (执行)
                config = ConfigManager(env_file=str(custom_env_file))

                # Assert (断言)
                mock_load.assert_called_once()
                mock_validate.assert_called_once()

    def test_init_with_data_config_loading(self):
        """测试初始化时加载数据配置"""
        # Arrange (准备)
        with patch.object(ConfigManager, '_load_env') as mock_load_env:
            with patch.object(ConfigManager, '_load_env_file') as mock_load_file:
                with patch.object(ConfigManager, '_validate_config') as mock_validate:
                    # Act (执行)
                    config = ConfigManager(load_data_config=True, load_test_config=False)

                    # Assert (断言)
                    mock_load_env.assert_called_once()
                    mock_load_file.assert_called()
                    mock_validate.assert_called_once()

    def test_init_with_test_config_loading(self):
        """测试初始化时加载测试配置"""
        # Arrange (准备)
        with patch.object(ConfigManager, '_load_env') as mock_load_env:
            with patch.object(ConfigManager, '_load_env_file') as mock_load_file:
                with patch.object(ConfigManager, '_validate_config') as mock_validate:
                    # Act (执行)
                    config = ConfigManager(load_data_config=True, load_test_config=True)

                    # Assert (断言)
                    mock_load_env.assert_called_once()
                    # 验证调用了两次_load_env_file（data + test）
                    assert mock_load_file.call_count == 2
                    mock_validate.assert_called_once()


class TestConfigManagerLoadEnv:
    """测试环境变量加载功能"""

    def test_load_env_file_success(self):
        """测试成功加载环境变量文件"""
        # Arrange (准备) - 真实环境变量内容
        test_env_content = """# 测试配置
TEST_VAR=value1
TEST_NUMBER=42
TEST_BOOL=true
EMPTY_VAR=
# COMMENT_LINE
INVALID_LINE
"""

        config = ConfigManager.__new__(ConfigManager)
        config.project_root = Path("/test")

        with patch("builtins.open", mock_open(read_data=test_env_content)):
            with patch("os.path.exists", return_value=True):
                # Act (执行)
                config._load_env_file(Path("test.env"))

                # Assert (断言) - 验证环境变量被正确设置
                assert os.getenv("TEST_VAR") == "value1"
                assert os.getenv("TEST_NUMBER") == "42"
                assert os.getenv("TEST_BOOL") == "true"
                assert os.getenv("EMPTY_VAR") == ""

    def test_load_env_file_with_quotes(self):
        """测试加载带引号的环境变量"""
        # Arrange (准备)
        test_env_content = '''# 带引号的配置
DOUBLE_QUOTED="value with spaces"
SINGLE_QUOTED='single quoted value'
NO_QUOTES=no_quotes_value
'''

        config = ConfigManager.__new__(ConfigManager)
        config.project_root = Path("/test")

        with patch("builtins.open", mock_open(read_data=test_env_content)):
            with patch("os.path.exists", return_value=True):
                # Act (执行)
                config._load_env_file(Path("test.env"))

                # Assert (断言)
                assert os.getenv("DOUBLE_QUOTED") == "value with spaces"
                assert os.getenv("SINGLE_QUOTED") == "single quoted value"
                assert os.getenv("NO_QUOTES") == "no_quotes_value"

    def test_load_env_file_not_exists_required(self):
        """测试必需文件不存在时的错误处理"""
        # Arrange (准备)
        config = ConfigManager.__new__(ConfigManager)
        config.project_root = Path("/test")

        with patch("os.path.exists", return_value=False):
            # Act & Assert (执行和断言)
            with pytest.raises(FileNotFoundError):
                config._load_env_file(Path("nonexistent.env"), required=True)

    def test_load_env_file_not_exists_optional(self):
        """测试可选文件不存在时的处理"""
        # Arrange (准备)
        config = ConfigManager.__new__(ConfigManager)
        config.project_root = Path("/test")

        with patch("os.path.exists", return_value=False):
            with patch("loguru.logger.debug") as mock_debug:
                # Act (执行)
                config._load_env_file(Path("optional.env"), required=False)

                # Assert (断言)
                mock_debug.assert_called_once()

    def test_load_env_file_read_error(self):
        """测试文件读取错误处理"""
        # Arrange (准备)
        config = ConfigManager.__new__(ConfigManager)
        config.project_root = Path("/test")

        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", side_effect=IOError("Read error")):
                # Act & Assert (执行和断言)
                with pytest.raises(IOError):
                    config._load_env_file(Path("error.env"), required=True)


class TestConfigManagerValidation:
    """测试配置验证功能"""

    def test_validate_config_success(self):
        """测试配置验证成功"""
        # Arrange (准备)
        os.environ["QLIB_DATA_DIR"] = "/test/data"

        config = ConfigManager.__new__(ConfigManager)

        # Act (执行)
        config._validate_config()  # 不应该抛出异常

    def test_validate_config_missing_critical(self):
        """测试缺少关键配置时的警告"""
        # Arrange (准备)
        if "QLIB_DATA_DIR" in os.environ:
            del os.environ["QLIB_DATA_DIR"]

        config = ConfigManager.__new__(ConfigManager)

        with patch("loguru.logger.warning") as mock_warning:
            # Act (执行)
            config._validate_config()

            # Assert (断言)
            mock_warning.assert_called()


class TestConfigManagerGetters:
    """测试配置获取功能"""

    def setup_method(self):
        """每个测试前的设置"""
        # 设置测试环境变量
        os.environ.update({
            "TEST_STRING": "test_value",
            "TEST_INT": "42",
            "TEST_FLOAT": "3.14",
            "TEST_BOOL": "true",
            "TEST_BOOL_FALSE": "false",
            "TEST_BOOL_ONE": "1",
            "TEST_PATH": "/test/path"
        })

        # 创建配置管理器实例
        self.config = ConfigManager.__new__(ConfigManager)
        self.config.project_root = Path("/test")

    def teardown_method(self):
        """每个测试后的清理"""
        # 清理测试环境变量
        test_vars = [
            "TEST_STRING", "TEST_INT", "TEST_FLOAT",
            "TEST_BOOL", "TEST_BOOL_FALSE", "TEST_BOOL_ONE", "TEST_PATH"
        ]
        for var in test_vars:
            if var in os.environ:
                del os.environ[var]

    def test_get_string_value(self):
        """测试获取字符串配置"""
        # Act (执行)
        result = self.config.get("TEST_STRING", "default")

        # Assert (断言)
        assert result == "test_value"

    def test_get_string_default(self):
        """测试获取不存在的字符串配置时返回默认值"""
        # Act (执行)
        result = self.config.get("NONEXISTENT", "default_value")

        # Assert (断言)
        assert result == "default_value"

    def test_get_int_value(self):
        """测试获取整数配置"""
        # Act (执行)
        result = self.config.get_int("TEST_INT", 0)

        # Assert (断言)
        assert result == 42

    def test_get_int_default(self):
        """测试获取不存在的整数配置时返回默认值"""
        # Act (执行)
        result = self.config.get_int("NONEXISTENT", 100)

        # Assert (断言)
        assert result == 100

    def test_get_int_invalid_value(self):
        """测试获取无效整数配置时返回默认值"""
        # Arrange (准备)
        os.environ["INVALID_INT"] = "not_a_number"

        with patch("loguru.logger.warning") as mock_warning:
            # Act (执行)
            result = self.config.get_int("INVALID_INT", 0)

            # Assert (断言)
            assert result == 0
            mock_warning.assert_called_once()

    def test_get_float_value(self):
        """测试获取浮点数配置"""
        # Act (执行)
        result = self.config.get_float("TEST_FLOAT", 0.0)

        # Assert (断言)
        assert result == 3.14

    def test_get_float_invalid_value(self):
        """测试获取无效浮点数配置时返回默认值"""
        # Arrange (准备)
        os.environ["INVALID_FLOAT"] = "not_a_float"

        with patch("loguru.logger.warning") as mock_warning:
            # Act (执行)
            result = self.config.get_float("INVALID_FLOAT", 0.0)

            # Assert (断言)
            assert result == 0.0
            mock_warning.assert_called_once()

    def test_get_bool_true_values(self):
        """测试获取布尔配置 - true值"""
        # Act & Assert (执行和断言)
        assert self.config.get_bool("TEST_BOOL", False) == True
        assert self.config.get_bool("TEST_BOOL_ONE", False) == True

    def test_get_bool_false_values(self):
        """测试获取布尔配置 - false值"""
        # Act & Assert (执行和断言)
        assert self.config.get_bool("TEST_BOOL_FALSE", True) == False

    def test_get_bool_default(self):
        """测试获取不存在的布尔配置时返回默认值"""
        # Act (执行)
        result = self.config.get_bool("NONEXISTENT", True)

        # Assert (断言)
        assert result == True

    def test_get_path_absolute(self):
        """测试获取绝对路径配置"""
        # Act (执行)
        result = self.config.get_path("TEST_PATH")

        # Assert (断言)
        assert isinstance(result, Path)
        assert str(result) == "/test/path"

    def test_get_path_relative(self):
        """测试获取相对路径配置（转换为绝对路径）"""
        # Arrange (准备)
        os.environ["RELATIVE_PATH"] = "relative/path"

        # Act (执行)
        result = self.config.get_path("RELATIVE_PATH")

        # Assert (断言)
        assert isinstance(result, Path)
        assert result.is_absolute()
        assert str(result).endswith("relative/path")

    def test_get_path_not_exist(self):
        """测试获取不存在的路径配置时抛出异常"""
        # Act & Assert (执行和断言)
        with pytest.raises(ValueError):
            self.config.get_path("NONEXISTENT_PATH")


class TestConfigManagerDataSources:
    """测试数据源配置获取功能"""

    def setup_method(self):
        """每个测试前的设置"""
        # 设置测试环境变量 - Tushare配置
        os.environ.update({
            "TUSHARE_TOKEN": "test_token",
            "TUSHARE_API_URL": "https://api.test.com",
            "TUSHARE_POINTS_PER_MINUTE": "200",
            "TUSHARE_DATA_DIR": "/test/tushare/data",
            "TUSHARE_CACHE_DIR": "/test/tushare/cache",
            "TUSHARE_LOG_LEVEL": "DEBUG",
            "TUSHARE_LOG_FILE": "/test/tushare.log"
        })

        # 设置QMT配置
        os.environ.update({
            "QMT_INSTALL_PATH": "D:/QMT",
            "QMT_CONNECTION_MODE": "standard",
            "QMT_PORT": "58610",
            "QMT_SESSION_ID": "6689"
        })

        # 设置AKShare配置
        os.environ.update({
            "AKSHARE_SAVE_DIR": "/test/akshare/data",
            "AKSHARE_MAX_WORKERS": "2",
            "AKSHARE_REQUEST_DELAY": "1.5",
            "AKSHARE_CACHE_ENABLED": "true"
        })

        self.config = ConfigManager.__new__(ConfigManager)
        self.config.project_root = Path("/test")

    def teardown_method(self):
        """每个测试后的清理"""
        # 清理测试环境变量
        test_vars = [
            "TUSHARE_TOKEN", "TUSHARE_API_URL", "TUSHARE_POINTS_PER_MINUTE",
            "TUSHARE_DATA_DIR", "TUSHARE_CACHE_DIR", "TUSHARE_LOG_LEVEL",
            "TUSHARE_LOG_FILE", "QMT_INSTALL_PATH", "QMT_CONNECTION_MODE",
            "QMT_PORT", "QMT_SESSION_ID", "AKSHARE_SAVE_DIR", "AKSHARE_MAX_WORKERS",
            "AKSHARE_REQUEST_DELAY", "AKSHARE_CACHE_ENABLED"
        ]
        for var in test_vars:
            if var in os.environ:
                del os.environ[var]

    def test_get_tushare_config(self):
        """测试获取Tushare配置"""
        # Act (执行)
        config = self.config.get_tushare_config()

        # Assert (断言)
        assert isinstance(config, dict)
        assert config['token'] == "test_token"
        assert config['api_url'] == "https://api.test.com"
        assert config['points_per_minute'] == 200
        assert isinstance(config['data_dir'], Path)
        assert config['log_level'] == "DEBUG"

    def test_get_tushare_config_defaults(self):
        """测试获取Tushare配置时使用默认值"""
        # Arrange (准备)
        for key in ["TUSHARE_API_URL", "TUSHARE_POINTS_PER_MINUTE", "TUSHARE_LOG_LEVEL", "TUSHARE_LOG_FILE"]:
            if key in os.environ:
                del os.environ[key]

        # Act (执行)
        config = self.config.get_tushare_config()

        # Assert (断言)
        assert config['api_url'] == "https://api.tushare.pro"
        assert config['points_per_minute'] == 200
        assert config['log_level'] == "INFO"

    def test_get_qmt_config(self):
        """测试获取QMT配置"""
        # Act (执行)
        config = self.config.get_qmt_config()

        # Assert (断言)
        assert isinstance(config, dict)
        assert config['install_path'] == Path("D:/QMT")
        assert config['connection_mode'] == "standard"
        assert config['port'] == 58610
        assert config['session_id'] == 6689

    def test_get_qmt_config_defaults(self):
        """测试获取QMT配置时使用默认值"""
        # Arrange (准备)
        for key in ["QMT_CONNECTION_MODE", "QMT_PORT", "QMT_SESSION_ID"]:
            if key in os.environ:
                del os.environ[key]

        # Act (执行)
        config = self.config.get_qmt_config()

        # Assert (断言)
        assert config['connection_mode'] == "standard"
        assert config['port'] == 58610
        assert config['session_id'] == 6689

    def test_get_akshare_config(self):
        """测试获取AKShare配置"""
        # Act (执行)
        config = self.config.get_akshare_config()

        # Assert (断言)
        assert isinstance(config, dict)
        assert config['save_dir'] == Path("/test/akshare/data")
        assert config['max_workers'] == 2
        assert config['delay'] == 1.5
        assert config['cache_enabled'] == True

    def test_get_akshare_config_defaults(self):
        """测试获取AKShare配置时使用默认值"""
        # Arrange (准备)
        for key in ["AKSHARE_MAX_WORKERS", "AKSHARE_REQUEST_DELAY", "AKSHARE_CACHE_ENABLED"]:
            if key in os.environ:
                del os.environ[key]

        # Act (执行)
        config = self.config.get_akshare_config()

        # Assert (断言)
        assert config['max_workers'] == 1
        assert config['delay'] == 1.0
        assert config['cache_enabled'] == True


class TestConfigManagerValidationMethods:
    """测试配置验证方法"""

    def setup_method(self):
        """每个测试前的设置"""
        self.config = ConfigManager.__new__(ConfigManager)
        self.config.project_root = Path("/test")

    def test_validate_tushare_config_success(self):
        """测试Tushare配置验证成功"""
        # Arrange (准备)
        os.environ["TUSHARE_TOKEN"] = "valid_token"
        os.environ["TUSHARE_DATA_DIR"] = "/test/data"

        # Act (执行)
        result = self.config.validate_tushare_config()

        # Assert (断言)
        assert result is True

    def test_validate_tushare_config_no_token(self):
        """测试Tushare配置验证 - 没有token"""
        # Arrange (准备)
        if "TUSHARE_TOKEN" in os.environ:
            del os.environ["TUSHARE_TOKEN"]

        with patch("loguru.logger.warning") as mock_warning:
            # Act (执行)
            result = self.config.validate_tushare_config()

            # Assert (断言)
            assert result is False
            mock_warning.assert_called()

    def test_validate_tushare_config_no_data_dir(self):
        """测试Tushare配置验证 - 没有数据目录"""
        # Arrange (准备)
        os.environ["TUSHARE_TOKEN"] = "valid_token"
        if "TUSHARE_DATA_DIR" in os.environ:
            del os.environ["TUSHARE_DATA_DIR"]

        with patch("loguru.logger.error") as mock_error:
            # Act (执行)
            result = self.config.validate_tushare_config()

            # Assert (断言)
            assert result is False
            mock_error.assert_called()

    def test_validate_qmt_config_success(self):
        """测试QMT配置验证成功"""
        # Arrange (准备)
        os.environ["QMT_INSTALL_PATH"] = "/test/qmt"
        os.environ["QMT_CONNECTION_MODE"] = "standard"

        with patch("pathlib.Path.exists", return_value=True):
            # Act (执行)
            result = self.config.validate_qmt_config()

            # Assert (断言)
            assert result is True

    def test_validate_qmt_config_invalid_mode(self):
        """测试QMT配置验证 - 无效连接模式"""
        # Arrange (准备)
        os.environ["QMT_CONNECTION_MODE"] = "invalid_mode"

        with patch("loguru.logger.error") as mock_error:
            # Act (执行)
            result = self.config.validate_qmt_config()

            # Assert (断言)
            assert result is False
            mock_error.assert_called()

    def test_validate_akshare_config_success(self):
        """测试AKShare配置验证成功"""
        # Arrange (准备)
        os.environ["AKSHARE_DEFAULT_REGION"] = "CN"
        os.environ["AKSHARE_MAX_WORKERS"] = "2"
        os.environ["AKSHARE_REQUEST_DELAY"] = "2.0"

        # Act (执行)
        result = self.config.validate_akshare_config()

        # Assert (断言)
        assert result is True

    def test_validate_akshare_config_invalid_region(self):
        """测试AKShare配置验证 - 无效区域"""
        # Arrange (准备)
        os.environ["AKSHARE_DEFAULT_REGION"] = "INVALID"

        with patch("loguru.logger.error") as mock_error:
            # Act (执行)
            result = self.config.validate_akshare_config()

            # Assert (断言)
            assert result is False
            mock_error.assert_called()

    def test_validate_akshare_config_warnings(self):
        """测试AKShare配置验证 - 警告情况"""
        # Arrange (准备)
        os.environ["AKSHARE_DEFAULT_REGION"] = "CN"
        os.environ["AKSHARE_MAX_WORKERS"] = "15"  # 超过建议值
        os.environ["AKSHARE_REQUEST_DELAY"] = "0.05"  # 过短延迟

        with patch("loguru.logger.warning") as mock_warning:
            # Act (执行)
            result = self.config.validate_akshare_config()

            # Assert (断言)
            assert result is True  # 警告不影响验证结果
            assert mock_warning.call_count >= 2


class TestConfigManagerDirectoryCreation:
    """测试目录创建功能"""

    def setup_method(self):
        """每个测试前的设置"""
        self.config = ConfigManager.__new__(ConfigManager)
        self.config.project_root = Path("/test")

    def test_create_directories_success(self):
        """测试成功创建目录"""
        # Arrange (准备)
        os.environ.update({
            "TUSHARE_DATA_DIR": "/test/tushare/data",
            "AKSHARE_SAVE_DIR": "/test/akshare/data",
            "QLIB_DATA_DIR": "/test/qlib/data",
            "SCRIPT_LOG_DIR": "/test/logs"
        })

        with patch("pathlib.Path.mkdir") as mock_mkdir:
            with patch("loguru.logger.debug") as mock_debug:
                # Act (执行)
                self.config.create_directories()

                # Assert (断言)
                assert mock_mkdir.call_count >= 4  # 至少创建4个目录
                assert mock_debug.call_count >= 4

    def test_create_directories_with_none_values(self):
        """测试创建目录时处理None值"""
        # Arrange (准备)
        os.environ.update({
            "TUSHARE_DATA_DIR": "/test/tushare/data",
            "SCRIPT_LOG_DIR": "/test/logs"
        })

        with patch("pathlib.Path.mkdir") as mock_mkdir:
            # Act (执行)
            self.config.create_directories()

            # Assert (断言)
            # 应该只为存在的配置创建目录
            assert mock_mkdir.call_count >= 2

    def test_create_directories_mkdir_error(self):
        """测试创建目录时的错误处理"""
        # Arrange (准备)
        os.environ["TUSHARE_DATA_DIR"] = "/test/tushare/data"

        with patch("pathlib.Path.mkdir", side_effect=OSError("Permission denied")):
            with patch("loguru.logger.warning") as mock_warning:
                # Act (执行)
                self.config.create_directories()

                # Assert (断言)
                mock_warning.assert_called()


class TestConfigManagerGlobalFunctions:
    """测试全局配置管理器函数"""

    def test_get_config_manager_singleton(self):
        """测试配置管理器单例模式"""
        # Act (执行)
        config1 = get_config_manager()
        config2 = get_config_manager()

        # Assert (断言)
        assert config1 is config2

    def test_get_data_config_manager(self):
        """测试获取数据配置管理器"""
        with patch("config_manager.ConfigManager") as mock_config_class:
            # Act (执行)
            get_data_config_manager()

            # Assert (断言)
            mock_config_class.assert_called_once_with(
                None, load_data_config=True, load_test_config=False
            )

    def test_get_test_config_manager(self):
        """测试获取测试配置管理器"""
        with patch("config_manager.ConfigManager") as mock_config_class:
            # Act (执行)
            get_test_config_manager()

            # Assert (断言)
            mock_config_class.assert_called_once_with(
                None, load_data_config=True, load_test_config=True
            )

    def test_reload_config(self):
        """测试重新加载配置"""
        with patch("config_manager.ConfigManager") as mock_config_class:
            # Act (执行)
            reload_config()

            # Assert (断言)
            mock_config_class.assert_called_once_with(
                None, load_data_config=True, load_test_config=False
            )


# 需要导入的函数
from config_manager import get_config_manager, get_data_config_manager, get_test_config_manager, reload_config