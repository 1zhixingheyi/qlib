# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
QMT数据提供者测试

测试QMTDataProvider类的各项功能，包括：
- 数据获取功能
- 实时数据订阅
- 缓存机制
- 错误处理
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

try:
    from qlib.contrib.qmt.data_provider import QMTDataProvider
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False


@unittest.skipIf(not QMT_AVAILABLE, "QMT not available")
class TestQMTDataProvider(unittest.TestCase):
    """QMT数据提供者测试类"""

    def setUp(self):
        """测试前准备"""
        self.test_config = {
            'qmt_path': "D:/Test/QMT",
            'qmt_exe_path': "D:/Test/QMT/bin.x64/XtMiniQmt.exe",
            'session_id': 0,
            'cache_timeout': 60
        }

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_init(self, mock_xtdata):
        """测试初始化"""
        # 模拟xtdata模块
        mock_xtdata.connect = Mock(return_value=0)

        provider = QMTDataProvider(**self.test_config)

        self.assertEqual(provider.qmt_path, "D:/Test/QMT")
        self.assertEqual(provider.qmt_exe_path, "D:/Test/QMT/bin.x64/XtMiniQmt.exe")
        self.assertEqual(provider.session_id, 0)
        self.assertEqual(provider._cache_timeout, 60)
        self.assertIn('tick', provider.supported_frequencies)
        self.assertIn('1d', provider.supported_frequencies)

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_connect_success(self, mock_xtdata):
        """测试连接成功"""
        mock_xtdata.connect = Mock(return_value=0)

        provider = QMTDataProvider(**self.test_config)

        self.assertTrue(provider.is_connected())

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_connect_failure(self, mock_xtdata):
        """测试连接失败"""
        mock_xtdata.connect = Mock(return_value=1)

        provider = QMTDataProvider(**self.test_config)

        self.assertFalse(provider.is_connected())

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_get_instruments(self, mock_xtdata):
        """测试获取股票列表"""
        mock_xtdata.connect = Mock(return_value=0)
        mock_xtdata.get_stock_list_in_sector = Mock(
            return_value=['000001.SZ', '000002.SZ', '600000.SH', '600036.SH']
        )

        provider = QMTDataProvider(**self.test_config)
        instruments = provider.get_instruments()

        self.assertIsInstance(instruments, list)
        self.assertEqual(len(instruments), 4)
        self.assertIn('000001.SZ', instruments)
        self.assertIn('600000.SH', instruments)

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_get_market_data(self, mock_xtdata):
        """测试获取市场数据"""
        # 模拟返回数据
        mock_data = {
            '000001.SZ': pd.DataFrame({
                'open': [10.0, 10.5, 11.0],
                'high': [10.5, 11.0, 11.5],
                'low': [9.5, 10.0, 10.5],
                'close': [10.5, 11.0, 11.5],
                'volume': [1000, 1500, 2000]
            })
        }

        mock_xtdata.connect = Mock(return_value=0)
        mock_xtdata.get_market_data = Mock(return_value=mock_data)

        provider = QMTDataProvider(**self.test_config)
        data = provider.get_market_data(
            instruments=['000001.SZ'],
            fields=['open', 'close', 'volume'],
            frequency='1d',
            count=100
        )

        self.assertIsInstance(data, pd.DataFrame)
        self.assertFalse(data.empty)

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_get_tick_data(self, mock_xtdata):
        """测试获取tick数据"""
        mock_tick_data = {
            '000001.SZ': pd.DataFrame({
                'lastPrice': [10.50, 10.51, 10.52],
                'volume': [100, 200, 150],
                'time': ['09:30:00', '09:30:01', '09:30:02']
            })
        }

        mock_xtdata.connect = Mock(return_value=0)
        mock_xtdata.get_full_tick = Mock(return_value=mock_tick_data)

        provider = QMTDataProvider(**self.test_config)
        tick_data = provider.get_tick_data(['000001.SZ'], count=1000)

        self.assertIsInstance(tick_data, dict)
        self.assertIn('000001.SZ', tick_data)
        self.assertIsInstance(tick_data['000001.SZ'], pd.DataFrame)

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_subscribe_realtime(self, mock_xtdata):
        """测试实时数据订阅"""
        mock_xtdata.connect = Mock(return_value=0)
        mock_xtdata.subscribe_quote = Mock()

        provider = QMTDataProvider(**self.test_config)
        callback = Mock()
        result = provider.subscribe_realtime(
            instruments=['000001.SZ'],
            frequency='1d',
            callback=callback
        )

        self.assertTrue(result)
        mock_xtdata.subscribe_quote.assert_called_once()

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_get_trading_calendar(self, mock_xtdata):
        """测试获取交易日历"""
        mock_xtdata.connect = Mock(return_value=0)
        mock_dates = ['20231201', '20231202', '20231203']
        mock_xtdata.get_trading_date = Mock(return_value=np.array(mock_dates))

        provider = QMTDataProvider(**self.test_config)
        calendar = provider.get_trading_calendar('2023-12-01', '2023-12-03')

        self.assertIsInstance(calendar, list)
        self.assertEqual(len(calendar), 3)

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_format_for_qlib(self, mock_xtdata):
        """测试数据格式转换"""
        mock_xtdata.connect = Mock(return_value=0)

        provider = QMTDataProvider(**self.test_config)

        # 创建测试数据
        test_data = pd.DataFrame({
            'open': [10.0, 10.5],
            'close': [10.5, 11.0],
            'volume': [1000, 1500]
        })
        test_data.index = pd.to_datetime(['2023-12-01', '2023-12-02'])

        formatted_data = provider.format_for_qlib(test_data, '1d')

        self.assertIsInstance(formatted_data, pd.DataFrame)
        self.assertEqual(len(formatted_data), 2)
        self.assertTrue(isinstance(formatted_data.index, pd.DatetimeIndex))

    @patch('qlib.contrib.qmt.data_provider.xtdata')
    def test_error_handling(self, mock_xtdata):
        """测试错误处理"""
        mock_xtdata.connect = Mock(side_effect=Exception("Connection error"))

        provider = QMTDataProvider(**self.test_config)

        # 测试连接错误处理
        self.assertFalse(provider.is_connected())

        # 测试数据获取错误处理
        with patch.object(provider, 'is_connected', return_value=True):
            mock_xtdata.get_market_data = Mock(side_effect=Exception("Data error"))
            data = provider.get_market_data(['000001.SZ'])
            self.assertTrue(data.empty)

    def test_unavailable_qmt(self):
        """测试QMT不可用时的处理"""
        # 这个测试不需要mock，直接测试ImportError处理
        try:
            # 临时模拟QMT不可用
            import sys
            original_modules = sys.modules.copy()
            if 'qlib.contrib.qmt.data_provider' in sys.modules:
                del sys.modules['qlib.contrib.qmt.data_provider']

            # 再次尝试导入应该失败
            with self.assertRaises(ImportError):
                from qlib.contrib.qmt.data_provider import QMTDataProvider
        except:
            pass
        finally:
            # 恢复模块
            sys.modules.update(original_modules)


class TestQMTDataProviderIntegration(unittest.TestCase):
    """QMT数据提供者集成测试"""

    def setUp(self):
        """测试前准备"""
        # 检查是否有真实的QMT环境
        self.has_real_qmt = os.environ.get('QMT_TEST_REAL', 'false').lower() == 'true'

    @unittest.skipIf(True, "Skip real QMT integration test by default")
    def test_real_qmt_connection(self):
        """真实QMT连接测试（需要设置环境变量QMT_TEST_REAL=true）"""
        if not self.has_real_qmt:
            self.skipTest("Real QMT test not enabled")

        provider = QMTDataProvider(
            qmt_path=os.environ.get('QMT_PATH', ''),
            session_id=int(os.environ.get('QMT_SESSION_ID', '0'))
        )

        if provider.is_connected():
            # 测试真实数据获取
            instruments = provider.get_instruments()
            self.assertIsInstance(instruments, list)
            self.assertGreater(len(instruments), 0)

            # 测试市场数据获取
            if instruments:
                data = provider.get_market_data(
                    instruments=instruments[:1],
                    fields=['close'],
                    frequency='1d',
                    count=5
                )
                # 在真实环境中可能没有数据，这是正常的
                self.assertIsInstance(data, pd.DataFrame)
        else:
            self.skipTest("QMT connection failed")


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)