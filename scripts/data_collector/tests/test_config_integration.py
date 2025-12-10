#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
配置集成测试
测试ConfigManager与真实配置文件的集成，必须使用真实数据和真实服务

遵循严格Mock规则：
- ✅ 允许：算法输入参数模拟（TDD必需）
- ❌ 禁止：外部系统Mock（必须使用真实文件系统）
- ❌ 禁止：业务逻辑Mock
"""

import pytest
import os
import tempfile
import shutil
from pathlib import Path
import sys

# 导入测试目标
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_manager import ConfigManager, get_config_manager, get_test_config_manager


@pytest.mark.integration
class TestConfigManagerRealFiles:
    """测试ConfigManager与真实配置文件的集成"""

    @pytest.fixture
    def temp_config_dir(self):
        """创建临时配置目录"""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def real_env_file(self, temp_config_dir):
        """创建真实的.env文件"""
        env_content = """# Qlib主配置文件
QLIB_DATA_DIR=/test/qlib_data
REQUEST_DELAY=0.2
MAX_RETRIES=3
TIMEOUT=30
SCRIPT_LOG_DIR=logs/

DEFAULT_START_DATE=20240101
DEFAULT_END_DATE=20241231
DEFAULT_PERIODS=1d
DEFAULT_MARKETS=沪深A股
DEFAULT_COUNT=100
"""
        env_file = temp_config_dir / ".env"
        env_file.write_text(env_content, encoding='utf-8')
        return env_file

    @pytest.fixture
    def real_data_env_file(self, temp_config_dir):
        """创建真实的.env.data文件"""
        data_content = """# 数据源配置文件

# Tushare配置
TUSHARE_TOKEN=test_token_12345
TUSHARE_API_URL=https://api.tushare.pro
TUSHARE_POINTS_PER_MINUTE=200
TUSHARE_POINTS_LEVEL=2000
TUSHARE_DATA_DIR=/test/tushare_data
TUSHARE_CACHE_DIR=/test/tushare_cache
TUSHARE_LOG_LEVEL=INFO
TUSHARE_LOG_FILE=logs/tushare/tushare.log

# QMT配置
QMT_INSTALL_PATH=D:/QMT/Simulation
QMT_PATH=D:/QMT/Simulation/bin.x64/XtMiniQmt.exe
QMT_DATA_DIR=D:/QMT/Simulation/userdata_mini/datadir
QMT_USERDATA_DIR=D:/QMT/Simulation/userdata_mini
QMT_CONNECTION_MODE=standard
QMT_PORT=58610
QMT_TOKEN=test_qmt_token
QMT_SESSION_ID=6689
QMT_CLIENT_ID=python_client_001
QMT_APP_ID=python_app_001
QMT_APP_VERSION=1.0.0
QMT_ACCOUNT=62081427
QMT_PASSWORD=test_password
QMT_SERVER_ADDRESS=127.0.0.1
QMT_SERVER_PORT=58610
QMT_SERVICE_TAG=sp3

# AKShare配置
AKSHARE_SAVE_DIR=/test/akshare_data
AKSHARE_NORMALIZE_DIR=/test/akshare_normalize
AKSHARE_MAX_WORKERS=2
AKSHARE_MAX_COLLECTOR_COUNT=3
AKSHARE_REQUEST_DELAY=1.5
AKSHARE_CHECK_DATA_LENGTH=1000
AKSHARE_LIMIT_NUMS=500

AKSHARE_CACHE_ENABLED=true
AKSHARE_CACHE_DIR=/test/akshare_cache
AKSHARE_CACHE_EXPIRY=7200

AKSHARE_TIMEZONE_CN=Asia/Shanghai
AKSHARE_AM_RANGE_CN=09:30:00,11:30:00
AKSHARE_PM_RANGE_CN=13:00:00,15:00:00
AKSHARE_CN_DEFAULT_INDICES=000001.SH,399001.SZ,399006.SZ,000300.SH

AKSHARE_TIMEZONE_US=America/New_York
AKSHARE_US_DEFAULT_INDICES=^GSPC,^IXIC,^DJI

AKSHARE_TIMEZONE_HK=Asia/Hong_Kong

AKSHARE_LOG_LEVEL=DEBUG
AKSHARE_LOG_FILE=logs/akshare/akshare_collector.log

AKSHARE_MAX_RETRIES=5
AKSHARE_RETRY_DELAY=3.0
AKSHARE_EXPONENTIAL_BACKOFF=true

AKSHARE_REQUESTS_PER_MINUTE=25
AKSHARE_BURST_SIZE=8
AKSHARE_ADAPTIVE_LIMITING=true

AKSHARE_PRICE_CHANGE_THRESHOLD=0.8
AKSHARE_VOLUME_ANOMALY_THRESHOLD=15.0

AKSHARE_USER_AGENT=Mozilla/5.0 (Test Browser)
AKSHARE_TIMEOUT_CONNECT=15
AKSHARE_TIMEOUT_READ=45

AKSHARE_ENABLE_STOCK=true
AKSHARE_ENABLE_INDEX=true
AKSHARE_ENABLE_FUND=false
AKSHARE_ENABLE_FINANCIAL=true
AKSHARE_ENABLE_MACRO=true
AKSHARE_ENABLE_FUTURES=false
AKSHARE_ENABLE_MONEY_FLOW=true
AKSHARE_ENABLE_STOCK_INFO=true
AKSHARE_ENABLE_RESEARCH=false
AKSHARE_ENABLE_NEWS=false
AKSHARE_ENABLE_SECTOR=false

AKSHARE_ENABLE_DAILY=true
AKSHARE_DAILY_DEFAULT_START=2019-01-01
AKSHARE_ENABLE_MINUTE=true
AKSHARE_MINUTE_DEFAULT_START=2022-01-01
"""
        data_file = temp_config_dir / ".env.data"
        data_file.write_text(data_content, encoding='utf-8')
        return data_file

    @pytest.fixture
    def real_test_env_file(self, temp_config_dir):
        """创建真实的.env.test文件"""
        test_content = """# 测试配置文件

# Tushare测试配置
TUSHARE_TEST_TOKEN=test_token_67890
TUSHARE_TEST_POINTS_LEVEL=2000
TUSHARE_TEST_API_URL=https://api.tushare.pro

TUSHARE_TEST_DATA_DIR=/test/tushare_test_data
TUSHARE_TEST_CACHE_DIR=/test/tushare_test_cache
TUSHARE_TEST_TIMEOUT=60
TUSHARE_TEST_MAX_RETRIES=5
TUSHARE_TEST_REQUEST_DELAY=0.5

TUSHARE_TEST_REPORT_DIR=/test/tushare_reports
TUSHARE_TEST_COVERAGE_DIR=/test/tushare_coverage
TUSHARE_TEST_DB_PATH=/test/tushare_test.db

TUSHARE_TEST_START_DATE=20240101
TUSHARE_TEST_END_DATE=20241101
TUSHARE_TEST_RECENT_DATE=20241101
TUSHARE_TEST_MONTH_RANGE=202410

TUSHARE_TEST_SYMBOLS=000001.SZ,600000.SH,000002.SZ,300001.SZ,600036.SH
"""
        test_file = temp_config_dir / ".env.test"
        test_file.write_text(test_content, encoding='utf-8')
        return test_file

    def test_load_real_env_files(self, real_env_file, real_data_env_file):
        """测试加载真实环境变量文件"""
        # Act (执行) - 使用真实文件
        config = ConfigManager(
            env_file=str(real_env_file),
            load_data_config=True,
            load_test_config=False
        )

        # Assert (断言) - 验证真实配置被加载
        assert os.getenv("QLIB_DATA_DIR") == "/test/qlib_data"
        assert os.getenv("REQUEST_DELAY") == "0.2"
        assert os.getenv("TUSHARE_TOKEN") == "test_token_12345"
        assert os.getenv("QMT_INSTALL_PATH") == "D:/QMT/Simulation"
        assert os.getenv("AKSHARE_SAVE_DIR") == "/test/akshare_data"
        assert os.getenv("TUSHARE_TEST_TOKEN") is None  # 测试配置未加载

    def test_load_all_real_env_files(self, real_env_file, real_data_env_file, real_test_env_file):
        """测试加载所有真实环境变量文件"""
        # Act (执行) - 使用真实文件
        config = ConfigManager(
            env_file=str(real_env_file),
            load_data_config=True,
            load_test_config=True
        )

        # Assert (断言) - 验证所有配置被加载
        assert os.getenv("QLIB_DATA_DIR") == "/test/qlib_data"
        assert os.getenv("TUSHARE_TOKEN") == "test_token_12345"
        assert os.getenv("TUSHARE_TEST_TOKEN") == "test_token_67890"

    def test_real_config_manager_integration(self, real_env_file, real_data_env_file):
        """测试ConfigManager与真实配置的完整集成"""
        # Act (执行)
        config = ConfigManager(
            env_file=str(real_env_file),
            load_data_config=True
        )

        # 获取各数据源配置
        global_config = config.get_global_settings()
        tushare_config = config.get_tushare_config()
        qmt_config = config.get_qmt_config()
        akshare_config = config.get_akshare_config()

        # Assert (断言) - 验证真实配置数据
        # 全局配置
        assert str(global_config['qlib_data_dir']) == "/test/qlib_data"
        assert global_config['request_delay'] == 0.2
        assert global_config['max_retries'] == 3

        # Tushare配置
        assert tushare_config['token'] == "test_token_12345"
        assert tushare_config['points_per_minute'] == 200
        assert tushare_config['api_url'] == "https://api.tushare.pro"
        assert str(tushare_config['data_dir']) == "/test/tushare_data"

        # QMT配置
        assert str(qmt_config['install_path']) == "D:/QMT/Simulation"
        assert qmt_config['connection_mode'] == "standard"
        assert qmt_config['port'] == 58610
        assert qmt_config['session_id'] == 6689

        # AKShare配置
        assert str(akshare_config['save_dir']) == "/test/akshare_data"
        assert akshare_config['max_workers'] == 2
        assert akshare_config['delay'] == 1.5
        assert akshare_config['cache_enabled'] == True

    def test_real_config_validation(self, real_env_file, real_data_env_file):
        """测试真实配置验证"""
        # Act (执行)
        config = ConfigManager(
            env_file=str(real_env_file),
            load_data_config=True
        )

        # Assert (断言) - 验证真实配置
        assert config.validate_tushare_config() is True
        assert config.validate_qmt_config() is True
        assert config.validate_akshare_config() is True

    def test_real_directory_creation(self, real_env_file, real_data_env_file, temp_config_dir):
        """测试真实目录创建"""
        # 创建临时目录用于测试
        test_base_dir = temp_config_dir / "test_data"
        test_base_dir.mkdir(exist_ok=True)

        # 修改配置为临时目录
        real_data_env_file.write_text(
            real_data_env_file.read_text().replace("/test/", str(test_base_dir) + "/"),
            encoding='utf-8'
        )

        # Act (执行)
        config = ConfigManager(
            env_file=str(real_env_file),
            load_data_config=True
        )
        config.create_directories()

        # Assert (断言) - 验证真实目录被创建
        assert (test_base_dir / "qlib_data").exists()
        assert (test_base_dir / "tushare_data").exists()
        assert (test_base_dir / "tushare_cache").exists()
        assert (test_base_dir / "akshare_data").exists()
        assert (test_base_dir / "akshare_cache").exists()


@pytest.mark.integration
class TestConfigManagerComplexScenarios:
    """测试ConfigManager复杂场景集成"""

    @pytest.fixture
    def complex_config_dir(self):
        """创建复杂配置场景的临时目录"""
        temp_dir = tempfile.mkdtemp()
        config_dir = Path(temp_dir)

        # 创建主配置文件
        (config_dir / ".env").write_text("""
QLIB_DATA_DIR=/complex/qlib_data
REQUEST_DELAY=0.3
MAX_RETRIES=5
TIMEOUT=60
SCRIPT_LOG_DIR=/complex/logs

DEFAULT_START_DATE=20230101
DEFAULT_END_DATE=20241231
DEFAULT_PERIODS=1d
DEFAULT_MARKETS=沪深A股,港股
DEFAULT_COUNT=200
""")

        # 创建数据配置文件（包含复杂配置）
        (config_dir / ".env.data").write_text("""
# Tushare高级配置
TUSHARE_TOKEN=complex_token_abc123
TUSHARE_API_URL=https://api.tushare.pro
TUSHARE_POINTS_PER_MINUTE=500
TUSHARE_POINTS_LEVEL=5000
TUSHARE_DATA_DIR=/complex/tushare/raw_data
TUSHARE_CACHE_DIR=/complex/tushare/cache_data
TUSHARE_LOG_LEVEL=DEBUG
TUSHARE_LOG_FILE=/complex/logs/tushare_advanced.log

# QMT多账户配置
QMT_INSTALL_PATH=D:/AdvancedQMT
QMT_CONNECTION_MODE=port
QMT_PORT=58610
QMT_TOKEN=advanced_qmt_token_xyz
QMT_SESSION_ID=8888
QMT_CLIENT_ID=advanced_python_client
QMT_APP_ID=advanced_python_app
QMT_APP_VERSION=2.0.0
QMT_ACCOUNT=62081427
QMT_PASSWORD=advanced_password
QMT_SERVER_ADDRESS=192.168.1.100
QMT_SERVER_PORT=58610
QMT_SERVICE_TAG=sp4

# AKShare企业级配置
AKSHARE_SAVE_DIR=/complex/akshare/enterprise_data
AKSHARE_NORMALIZE_DIR=/complex/akshare/normalized_data
AKSHARE_MAX_WORKERS=4
AKSHARE_MAX_COLLECTOR_COUNT=8
AKSHARE_REQUEST_DELAY=0.8
AKSHARE_CHECK_DATA_LENGTH=5000
AKSHARE_LIMIT_NUMS=2000

AKSHARE_CACHE_ENABLED=true
AKSHARE_CACHE_DIR=/complex/akshare/enterprise_cache
AKSHARE_CACHE_EXPIRY=14400

AKSHARE_TIMEZONE_CN=Asia/Shanghai
AKSHARE_AM_RANGE_CN=09:15:00,11:30:00
AKSHARE_PM_RANGE_CN=13:00:00,15:00:00
AKSHARE_CN_DEFAULT_INDICES=000001.SH,399001.SZ,399006.SZ,000300.SH,000905.SH

AKSHARE_REQUESTS_PER_MINUTE=50
AKSHARE_BURST_SIZE=10
AKSHARE_ADAPTIVE_LIMITING=true

AKSHARE_PRICE_CHANGE_THRESHOLD=0.3
AKSHARE_VOLUME_ANOMALY_THRESHOLD=8.0

AKSHARE_ENABLE_STOCK=true
AKSHARE_ENABLE_INDEX=true
AKSHARE_ENABLE_FUND=true
AKSHARE_ENABLE_FINANCIAL=true
AKSHARE_ENABLE_MACRO=true
AKSHARE_ENABLE_FUTURES=true
AKSHARE_ENABLE_MONEY_FLOW=true
AKSHARE_ENABLE_STOCK_INFO=true
AKSHARE_ENABLE_RESEARCH=true
AKSHARE_ENABLE_NEWS=true
AKSHARE_ENABLE_SECTOR=true
""")

        yield config_dir
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_complex_configuration_loading(self, complex_config_dir):
        """测试复杂配置加载"""
        # Act (执行)
        config = ConfigManager(
            env_file=str(complex_config_dir / ".env"),
            load_data_config=True
        )

        # Assert (断言) - 验证复杂配置
        # 验证全局配置
        global_config = config.get_global_settings()
        assert global_config['request_delay'] == 0.3
        assert global_config['max_retries'] == 5
        assert global_config['timeout'] == 60

        # 验证Tushare高级配置
        tushare_config = config.get_tushare_config()
        assert tushare_config['points_per_minute'] == 500
        assert tushare_config['points_level'] == 5000
        assert tushare_config['log_level'] == "DEBUG"

        # 验证QMT高级配置
        qmt_config = config.get_qmt_config()
        assert qmt_config['connection_mode'] == "port"
        assert qmt_config['session_id'] == 8888
        assert qmt_config['app_version'] == "2.0.0"

        # 验证AKShare企业级配置
        akshare_config = config.get_akshare_config()
        assert akshare_config['max_workers'] == 4
        assert akshare_config['max_collector_count'] == 8
        assert akshare_config['delay'] == 0.8
        assert akshare_config['cache_expiry'] == 14400

    def test_complex_configuration_validation(self, complex_config_dir):
        """测试复杂配置验证"""
        # Act (执行)
        config = ConfigManager(
            env_file=str(complex_config_dir / ".env"),
            load_data_config=True
        )

        # Assert (断言) - 验证复杂配置通过验证
        assert config.validate_tushare_config() is True
        assert config.validate_qmt_config() is True
        assert config.validate_akshare_config() is True

    def test_configuration_priority_override(self, complex_config_dir):
        """测试配置优先级覆盖"""
        # 修改环境变量来覆盖文件配置
        os.environ["REQUEST_DELAY"] = "0.1"  # 覆盖文件中的0.3
        os.environ["TUSHARE_POINTS_PER_MINUTE"] = "1000"  # 覆盖文件中的500

        try:
            # Act (执行)
            config = ConfigManager(
                env_file=str(complex_config_dir / ".env"),
                load_data_config=True
            )

            # Assert (断言) - 验证环境变量优先级
            assert config.get_float("REQUEST_DELAY", 0.0) == 0.1
            assert config.get_int("TUSHARE_POINTS_PER_MINUTE", 0) == 1000

        finally:
            # 清理环境变量
            if "REQUEST_DELAY" in os.environ:
                del os.environ["REQUEST_DELAY"]
            if "TUSHARE_POINTS_PER_MINUTE" in os.environ:
                del os.environ["TUSHARE_POINTS_PER_MINUTE"]


@pytest.mark.integration
class TestConfigManagerErrorHandling:
    """测试ConfigManager错误处理集成"""

    @pytest.fixture
    def error_config_dir(self):
        """创建错误配置场景的临时目录"""
        temp_dir = tempfile.mkdtemp()
        config_dir = Path(temp_dir)

        # 创建格式错误的配置文件
        (config_dir / ".env").write_text("""
# 格式错误的配置
QLIB_DATA_DIR=/error/qlib_data
INVALID_LINE_WITHOUT_EQUALS
REQUEST_DELAY=0.2

MALFORMED_LINE=VALUE
ANOTHER_INVALID_LINE
MAX_RETRIES=3
""")

        yield config_dir
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_malformed_config_handling(self, error_config_dir):
        """测试格式错误配置的处理"""
        # Act (执行) - 应该能处理格式错误的行
        config = ConfigManager(
            env_file=str(error_config_dir / ".env"),
            load_data_config=False
        )

        # Assert (断言) - 验证正确配置被加载，错误行被跳过
        assert os.getenv("QLIB_DATA_DIR") == "/error/qlib_data"
        assert os.getenv("REQUEST_DELAY") == "0.2"
        assert os.getenv("MAX_RETRIES") == "3"

    def test_missing_file_error_handling(self):
        """测试缺失文件错误处理"""
        # Act & Assert (执行和断言)
        with pytest.raises(FileNotFoundError):
            ConfigManager(env_file="/nonexistent/path/.env")


@pytest.mark.integration
class TestConfigManagerGlobalIntegration:
    """测试ConfigManager全局函数集成"""

    @pytest.fixture
    def global_config_dir(self):
        """创建全局配置测试目录"""
        temp_dir = tempfile.mkdtemp()
        config_dir = Path(temp_dir)

        (config_dir / ".env").write_text("""
QLIB_DATA_DIR=/global/qlib_data
REQUEST_DELAY=0.25
MAX_RETRIES=4
""")

        (config_dir / ".env.data").write_text("""
TUSHARE_TOKEN=global_token_123
TUSHARE_POINTS_PER_MINUTE=300
""")

        yield config_dir
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_global_config_manager_functions(self, global_config_dir):
        """测试全局配置管理器函数"""
        # 清理全局变量
        import config_manager
        config_manager._config_manager = None

        # 改变工作目录到测试配置目录
        original_cwd = os.getcwd()
        try:
            os.chdir(str(global_config_dir))

            # Act & Assert (执行和断言)
            # 测试普通配置管理器
            config1 = get_config_manager()
            assert os.getenv("TUSHARE_TOKEN") == "global_token_123"
            assert os.getenv("REQUEST_DELAY") == "0.25"

            # 测试单例模式
            config2 = get_config_manager()
            assert config1 is config2

            # 测试数据配置管理器
            data_config = get_data_config_manager()
            assert os.getenv("TUSHARE_TOKEN") == "global_token_123"

            # 清理并重新加载
            reload_config()
            config3 = get_config_manager()
            assert config3 is config1  # 还是同一个实例

        finally:
            os.chdir(original_cwd)
            # 清理全局变量
            config_manager._config_manager = None


if __name__ == "__main__":
    # 运行集成测试
    pytest.main([__file__, "-v", "--tb=short"])