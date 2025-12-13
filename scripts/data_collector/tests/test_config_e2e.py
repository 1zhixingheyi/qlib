#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
配置端到端测试
测试完整的配置管理工作流程，必须使用生产级真实数据和真实环境

遵循严格Mock规则：
- ✅ 允许：算法输入参数模拟（TDD必需）
- ❌ 禁止：外部系统Mock（必须使用真实生产环境）
- ❌ 禁止：业务逻辑Mock
"""

import pytest
import os
import sys
import tempfile
import shutil
import subprocess
from pathlib import Path

# 导入测试目标
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_manager import ConfigManager, get_config_manager, get_test_config_manager


@pytest.mark.e2e
@pytest.mark.slow
class TestConfigManagerProductionWorkflow:
    """测试ConfigManager生产级完整工作流程"""

    @pytest.fixture
    def production_config_dir(self):
        """创建生产级配置环境"""
        temp_dir = tempfile.mkdtemp()
        config_dir = Path(temp_dir)

        # 创建生产级主配置文件
        (config_dir / ".env").write_text("""# =============================================================================
# Qlib生产环境主配置文件
# 包含全局设置和系统配置
# =============================================================================

# =============================================================================
# 全局数据配置
# =============================================================================
QLIB_DATA_DIR=E:/Database/.qlib/qlib_data

# =============================================================================
# 系统配置
# =============================================================================
REQUEST_DELAY=0.2
MAX_RETRIES=3
TIMEOUT=30
SCRIPT_LOG_DIR=logs/

# =============================================================================
# 默认下载设置
# =============================================================================
DEFAULT_START_DATE=20240101
DEFAULT_END_DATE=20241231
DEFAULT_PERIODS=1d
DEFAULT_MARKETS=沪深A股
DEFAULT_COUNT=100
""", encoding='utf-8')

        # 创建生产级数据配置文件
        (config_dir / ".env.data").write_text("""# =============================================================================
# 数据收集器生产环境配置
# =============================================================================

# Tushare Pro API Configuration
TUSHARE_TOKEN=5307a1ee47d71dd7db023120cbd088a8dabff1f082570573688e32d7
TUSHARE_API_URL=https://api.tushare.pro
TUSHARE_POINTS_PER_MINUTE=200
TUSHARE_POINTS_LEVEL=2000
TUSHARE_DATA_DIR=E:/Database/.qlib/qlib_data/raw_data/tushare
TUSHARE_CACHE_DIR=E:/Database/.qlib/qlib_data/cache_data/tushare
TUSHARE_LOG_LEVEL=INFO
TUSHARE_LOG_FILE=logs/tushare/tushare_api.log

# QMT Configuration
QMT_INSTALL_PATH=D:\\国金QMT交易端模拟
QMT_PATH=D:\\国金QMT交易端模拟\\bin.x64\\XtMiniQmt.exe
QMT_DATA_DIR=D:\\国金QMT交易端模拟\\userdata_mini\\datadir
QMT_USERDATA_DIR=D:\\国金QMT交易端模拟\\userdata_mini
QMT_CONNECTION_MODE=standard
QMT_PORT=58610
QMT_TOKEN=d855071c62e9d71e055a37727f45ea6b76b66915
QMT_SESSION_ID=6689
QMT_CLIENT_ID=python_client_001
QMT_APP_ID=python_app_001
QMT_APP_VERSION=1.0.0
QMT_ACCOUNT=62081427
QMT_PASSWORD=434075
QMT_SERVER_ADDRESS=127.0.0.1
QMT_SERVER_PORT=58610
QMT_SERVICE_TAG=sp3

# AKShare Configuration
AKSHARE_SAVE_DIR=E:/Database/.qlib/akshare_data/source
AKSHARE_NORMALIZE_DIR=E:/Database/.qlib/akshare_data/normalize
AKSHARE_MAX_WORKERS=1
AKSHARE_MAX_COLLECTOR_COUNT=2
AKSHARE_REQUEST_DELAY=1.0
AKSHARE_CHECK_DATA_LENGTH=None
AKSHARE_LIMIT_NUMS=None

AKSHARE_CACHE_ENABLED=true
AKSHARE_CACHE_DIR=E:/Database/.qlib/akshare_data/cache
AKSHARE_CACHE_EXPIRY=3600

AKSHARE_TIMEZONE_CN=Asia/Shanghai
AKSHARE_AM_RANGE_CN=09:30:00,11:30:00
AKSHARE_PM_RANGE_CN=13:00:00,15:00:00
AKSHARE_CN_DEFAULT_INDICES=000001.SH,399001.SZ,399006.SZ,000300.SH

AKSHARE_TIMEZONE_US=America/New_York
AKSHARE_US_DEFAULT_INDICES=^GSPC,^IXIC,^DJI

AKSHARE_TIMEZONE_HK=Asia/Hong_Kong

AKSHARE_LOG_LEVEL=INFO
AKSHARE_LOG_FILE=logs/akshare/akshare_collector.log

AKSHARE_MAX_RETRIES=3
AKSHARE_RETRY_DELAY=2.0
AKSHARE_EXPONENTIAL_BACKOFF=true

AKSHARE_REQUESTS_PER_MINUTE=30
AKSHARE_BURST_SIZE=5
AKSHARE_ADAPTIVE_LIMITING=true

AKSHARE_PRICE_CHANGE_THRESHOLD=0.5
AKSHARE_VOLUME_ANOMALY_THRESHOLD=10.0

AKSHARE_USER_AGENT=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36
AKSHARE_TIMEOUT_CONNECT=10
AKSHARE_TIMEOUT_READ=30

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
AKSHARE_DAILY_DEFAULT_START=2000-01-01
AKSHARE_ENABLE_MINUTE=true
AKSHARE_MINUTE_DEFAULT_START=2023-01-01
""", encoding='utf-8')

        # 创建测试配置文件
        (config_dir / ".env.test").write_text("""# =============================================================================
# 数据收集器测试配置文件
# =============================================================================

# Tushare测试配置
TUSHARE_TEST_TOKEN=5307a1ee47d71dd7db023120cbd088a8dabff1f082570573688e32d7
TUSHARE_TEST_POINTS_LEVEL=2000
TUSHARE_TEST_API_URL=https://api.tushare.pro

TUSHARE_TEST_DATA_DIR=scripts/data_collector/tests/tushare/test_data
TUSHARE_TEST_CACHE_DIR=scripts/data_collector/tests/tushare/cache

TUSHARE_TEST_TIMEOUT=30
TUSHARE_TEST_MAX_RETRIES=3
TUSHARE_TEST_REQUEST_DELAY=0.2

TUSHARE_TEST_START_DATE=20240101
TUSHARE_TEST_END_DATE=20241201
TUSHARE_TEST_RECENT_DATE=20241210
TUSHARE_TEST_MONTH_RANGE=202411

TUSHARE_TEST_SYMBOLS=000001.SZ,600000.SH,000002.SZ,300001.SZ,600036.SH
""", encoding='utf-8')

        yield config_dir
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_production_config_loading_workflow(self, production_config_dir):
        """测试生产环境配置加载完整工作流程"""
        # 清理环境变量
        old_cwd = os.getcwd()

        try:
            # 切换到生产配置目录
            os.chdir(str(production_config_dir))

            # 清理模块缓存
            if 'config_manager' in sys.modules:
                del sys.modules['config_manager']

            # Act (执行) - 完整的生产配置加载流程
            config = get_config_manager()

            # Assert (断言) - 验证生产级配置加载
            # 验证全局配置
            assert os.getenv("QLIB_DATA_DIR") == "E:/Database/.qlib/qlib_data"
            assert os.getenv("REQUEST_DELAY") == "0.2"
            assert os.getenv("MAX_RETRIES") == "3"

            # 验证Tushare生产配置
            assert os.getenv("TUSHARE_TOKEN") is not None
            assert len(os.getenv("TUSHARE_TOKEN")) > 20  # 真实token长度
            assert os.getenv("TUSHARE_API_URL") == "https://api.tushare.pro"
            assert os.getenv("TUSHARE_POINTS_PER_MINUTE") == "200"

            # 验证QMT生产配置
            assert "QMT" in os.getenv("QMT_INSTALL_PATH", "")
            assert os.getenv("QMT_CONNECTION_MODE") == "standard"
            assert os.getenv("QMT_PORT") == "58610"

            # 验证AKShare生产配置
            assert "akshare_data" in os.getenv("AKSHARE_SAVE_DIR", "")
            assert os.getenv("AKSHARE_MAX_WORKERS") == "1"
            assert os.getenv("AKSHARE_CACHE_ENABLED") == "true"

        finally:
            os.chdir(old_cwd)

    def test_production_data_source_configs(self, production_config_dir):
        """测试生产环境数据源配置"""
        old_cwd = os.getcwd()

        try:
            os.chdir(str(production_config_dir))

            # 清理模块缓存
            import importlib
            if 'config_manager' in sys.modules:
                importlib.reload(sys.modules['config_manager'])

            # Act (执行)
            config = get_config_manager()

            # 获取生产级数据源配置
            global_config = config.get_global_settings()
            tushare_config = config.get_tushare_config()
            qmt_config = config.get_qmt_config()
            akshare_config = config.get_akshare_config()

            # Assert (断言) - 验证生产级配置数据完整性
            # 验证全局配置
            assert isinstance(global_config['qlib_data_dir'], Path)
            assert str(global_config['qlib_data_dir']).endswith("qlib_data")
            assert global_config['request_delay'] == 0.2
            assert global_config['max_retries'] == 3

            # 验证Tushare生产配置完整性
            assert tushare_config['token'] is not None
            assert len(tushare_config['token']) > 20
            assert tushare_config['api_url'] == "https://api.tushare.pro"
            assert tushare_config['points_per_minute'] == 200
            assert isinstance(tushare_config['data_dir'], Path)
            assert tushare_config['log_level'] == "INFO"

            # 验证QMT生产配置完整性
            assert isinstance(qmt_config['install_path'], Path)
            assert qmt_config['connection_mode'] == "standard"
            assert qmt_config['port'] == 58610
            assert qmt_config['session_id'] == 6689
            assert qmt_config['client_id'] == "python_client_001"

            # 验证AKShare生产配置完整性
            assert isinstance(akshare_config['save_dir'], Path)
            assert akshare_config['max_workers'] == 1
            assert akshare_config['delay'] == 1.0
            assert akshare_config['cache_enabled'] == True
            assert akshare_config['timezone_cn'] == "Asia/Shanghai"

        finally:
            os.chdir(old_cwd)

    def test_production_config_validation(self, production_config_dir):
        """测试生产环境配置验证"""
        old_cwd = os.getcwd()

        try:
            os.chdir(str(production_config_dir))

            # Act (执行)
            config = get_config_manager()

            # 验证所有生产配置
            tushare_valid = config.validate_tushare_config()
            qmt_valid = config.validate_qmt_config()
            akshare_valid = config.validate_akshare_config()

            # Assert (断言) - 生产配置应该全部通过验证
            assert tushare_valid is True, "Tushare生产配置验证失败"
            assert qmt_valid is True, "QMT生产配置验证失败"
            assert akshare_valid is True, "AKShare生产配置验证失败"

        finally:
            os.chdir(old_cwd)

    def test_production_directory_creation(self, production_config_dir):
        """测试生产环境目录创建"""
        # 创建测试基础目录
        test_base = production_config_dir / "test_production_data"
        test_base.mkdir(exist_ok=True)

        # 替换配置中的路径为测试路径
        env_data_content = (production_config_dir / ".env.data").read_text(encoding='utf-8')
        modified_content = env_data_content.replace("E:/Database/.qlib", str(test_base))
        (production_config_dir / ".env.data").write_text(modified_content, encoding='utf-8')

        env_content = (production_config_dir / ".env").read_text(encoding='utf-8')
        modified_env_content = env_content.replace("E:/Database/.qlib", str(test_base))
        (production_config_dir / ".env").write_text(modified_env_content, encoding='utf-8')

        old_cwd = os.getcwd()

        try:
            os.chdir(str(production_config_dir))

            # 清理模块缓存
            if 'config_manager' in sys.modules:
                del sys.modules['config_manager']

            # Act (执行)
            config = get_config_manager()
            config.create_directories()

            # Assert (断言) - 验证生产级目录结构创建
            assert test_base.exists()
            assert (test_base / "qlib_data").exists()
            assert (test_base / "qlib_data" / "raw_data" / "tushare").exists()
            assert (test_base / "qlib_data" / "cache_data" / "tushare").exists()
            assert (test_base / "akshare_data" / "source").exists()
            assert (test_base / "akshare_data" / "normalize").exists()
            assert (test_base / "akshare_data" / "cache").exists()

        finally:
            os.chdir(old_cwd)


@pytest.mark.e2e
@pytest.mark.slow
class TestConfigManagerTestEnvironmentWorkflow:
    """测试ConfigManager测试环境完整工作流程"""

    @pytest.fixture
    def test_config_dir(self):
        """创建测试环境配置"""
        temp_dir = tempfile.mkdtemp()
        config_dir = Path(temp_dir)

        (config_dir / ".env").write_text("""# 测试环境配置
QLIB_DATA_DIR=/test_env/qlib_data
REQUEST_DELAY=0.1
MAX_RETRIES=2
SCRIPT_LOG_DIR=test_logs/
""")

        (config_dir / ".env.data").write_text("""# 测试数据配置
TUSHARE_TOKEN=test_token_for_environment
TUSHARE_POINTS_PER_MINUTE=100
TUSHARE_LOG_LEVEL=DEBUG
""")

        (config_dir / ".env.test").write_text("""# 专用测试配置
TUSHARE_TEST_TOKEN=test_env_token
TUSHARE_TEST_POINTS_LEVEL=1000
TUSHARE_TEST_SYMBOLS=TEST001,TEST002
""")

        yield config_dir
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_test_environment_complete_workflow(self, test_config_dir):
        """测试测试环境完整工作流程"""
        old_cwd = os.getcwd()

        try:
            os.chdir(str(test_config_dir))

            # 清理模块缓存
            if 'config_manager' in sys.modules:
                del sys.modules['config_manager']

            # Act (执行) - 测试环境配置加载
            test_config = get_test_config_manager()

            # Assert (断言) - 验证测试环境配置
            assert os.getenv("QLIB_DATA_DIR") == "/test_env/qlib_data"
            assert os.getenv("TUSHARE_TOKEN") == "test_token_for_environment"
            assert os.getenv("TUSHARE_TEST_TOKEN") == "test_env_token"
            assert os.getenv("TUSHARE_TEST_SYMBOLS") == "TEST001,TEST002"

        finally:
            os.chdir(old_cwd)

    def test_config_isolation_between_environments(self, test_config_dir):
        """测试不同环境间的配置隔离"""
        old_cwd = os.getcwd()

        try:
            os.chdir(str(test_config_dir))

            # 清理模块缓存
            if 'config_manager' in sys.modules:
                del sys.modules['config_manager']

            # Act (执行) - 测试配置隔离
            normal_config = get_config_manager()
            normal_has_test = os.getenv("TUSHARE_TEST_TOKEN") is not None

            # 重新加载为测试配置
            import importlib
            importlib.reload(sys.modules['config_manager'])
            test_config = get_test_config_manager()
            test_has_test = os.getenv("TUSHARE_TEST_TOKEN") is not None

            # Assert (断言) - 验证配置隔离
            assert normal_has_test is False, "普通配置不应包含测试配置"
            assert test_has_test is True, "测试配置应包含测试配置"

        finally:
            os.chdir(old_cwd)


@pytest.mark.e2e
@pytest.mark.slow
class TestConfigManagerCLIIntegration:
    """测试ConfigManager命令行集成"""

    @pytest.fixture
    def cli_config_dir(self):
        """创建CLI测试配置"""
        temp_dir = tempfile.mkdtemp()
        config_dir = Path(temp_dir)

        (config_dir / ".env").write_text("""# CLI测试配置
QLIB_DATA_DIR=/cli_test/qlib_data
REQUEST_DELAY=0.15
MAX_RETRIES=4
""")

        (config_dir / ".env.data").write_text("""# CLI数据配置
TUSHARE_TOKEN=cli_test_token_12345
TUSHARE_POINTS_PER_MINUTE=150
TUSHARE_LOG_LEVEL=INFO
""")

        yield config_dir
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_config_manager_cli_execution(self, cli_config_dir):
        """测试ConfigManager命令行执行"""
        old_cwd = os.getcwd()

        try:
            os.chdir(str(cli_config_dir))

            # Act (执行) - 运行ConfigManager CLI
            result = subprocess.run([
                sys.executable, "config_manager.py"
            ], capture_output=True, text=True, cwd=str(cli_config_dir.parent))

            # Assert (断言) - 验证CLI执行成功
            assert result.returncode == 0, f"CLI执行失败: {result.stderr}"

            # 验证输出包含配置摘要
            output = result.stdout
            assert "数据收集器配置摘要" in output
            assert "Qlib数据目录" in output
            assert "Tushare配置" in output
            assert "配置验证" in output

            # 验证配置加载成功
            assert "✅" in output  # 应该有成功标记

        finally:
            os.chdir(old_cwd)

    def test_config_manager_config_summary_output(self, cli_config_dir):
        """测试ConfigManager配置摘要输出"""
        old_cwd = os.getcwd()

        try:
            os.chdir(str(cli_config_dir))

            # Act (执行)
            result = subprocess.run([
                sys.executable, "config_manager.py"
            ], capture_output=True, text=True, cwd=str(cli_config_dir.parent))

            # Assert (断言) - 验证配置摘要内容
            output = result.stdout

            # 验证全局配置显示
            assert "Qlib数据目录" in output
            assert "请求延迟" in output
            assert "最大重试" in output

            # 验证数据源配置显示
            assert "Token已配置" in output
            assert "每分钟积分限制" in output
            assert "数据目录" in output

        finally:
            os.chdir(old_cwd)


if __name__ == "__main__":
    # 运行端到端测试
    pytest.main([__file__, "-v", "--tb=short", "-m=e2e"])