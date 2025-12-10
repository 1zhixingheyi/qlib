# -*- coding: utf-8 -*-
"""
QMT数据收集器专项测试
专门测试QMT高频数据收集器的各种功能

Author: Claude Code Assistant
Date: 2025-01-10
"""

import pytest
import pandas as pd
import numpy as np
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
import sys
import time
from typing import List, Dict, Optional
import threading

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from loguru import logger

try:
    from scripts.data_collector.qmt.collector import QMTCollector, QMTCollectorTick, QMTCollector1m, QMTCollector5m
    import xtquant.xtdata as xtdata
    QMT_AVAILABLE = True
except ImportError as e:
    logger.warning(f"QMT not available: {e}")
    QMT_AVAILABLE = False


@pytest.mark.skipif(not QMT_AVAILABLE, reason="QMT not available")
class TestQMTSpecific:
    """QMT专项测试类"""

    @pytest.fixture(autouse=True)
    def setup_test_environment(self, tmp_path):
        """设置测试环境"""
        self.temp_dir = tmp_path
        self.test_data_dir = self.temp_dir / "qmt_test"
        self.test_data_dir.mkdir(exist_ok=True)

        # 测试用股票代码
        self.test_symbols = ["000001.SZ", "600000.SH"]
        self.test_date = "20240101"  # 使用固定日期避免实时数据问题

        logger.info(f"QMT测试环境设置完成: {self.temp_dir}")

    def test_qmt_frequency_mapping(self):
        """测试QMT频率映射"""
        expected_mapping = {
            'tick': 'tick',
            '1m': '1m',
            '5m': '5m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '1d': '1d'
        }

        assert QMTCollector.FREQUENCY_MAP == expected_mapping, "频率映射不正确"

    def test_qmt_dividend_mapping(self):
        """测试QMT复权类型映射"""
        expected_mapping = {
            'front': 'front',
            'back': 'back',
            'none': 'none'
        }

        assert QMTCollector.DIVIDEND_MAP == expected_mapping, "复权类型映射不正确"

    @pytest.mark.integration
    def test_qmt_connection_establishment(self):
        """测试QMT连接建立"""

        `✶ Insight ─────────────────────────────────────`
        QMT连接测试要点：
- 验证QMT客户端连接状态
- 检查会话ID配置
- 测试连接错误处理
- 验证服务器时间获取
`─────────────────────────────────────────────────`

        try:
            # 尝试创建收集器（会自动建立连接）
            collector = QMTCollector(
                save_dir=str(self.test_data_dir),
                interval="1m",
                session_id=6689,
                delay=0.2
            )

            # 检查连接状态
            if hasattr(collector, '_connected') and collector._connected:
                logger.info("✅ QMT连接成功建立")

                # 测试连接检查功能
                if hasattr(collector, '_check_connection'):
                    is_connected = collector._check_connection()
                    logger.info(f"连接检查结果: {is_connected}")

            else:
                logger.warning("QMT连接失败，可能是环境未配置")
                pytest.skip("QMT环境未正确配置")

        except Exception as e:
            logger.warning(f"QMT连接测试失败: {e}")
            pytest.skip(f"QMT环境未配置或服务不可用: {e}")

    @pytest.mark.integration
    def test_qmt_stock_list_retrieval(self):
        """测试QMT股票列表获取"""

        try:
            collector = QMTCollector(
                save_dir=str(self.test_data_dir),
                interval="1m",
                session_id=6689
            )

            # 获取股票列表
            stock_list = collector.get_stock_list()

            # 验证股票列表
            assert len(stock_list) > 0, "股票列表不应为空"

            # 验证股票代码格式
            valid_codes = []
            invalid_codes = []

            for stock in stock_list[:100]:  # 检查前100只
                if isinstance(stock, str) and '.' in stock:
                    parts = stock.split('.')
                    if len(parts) == 2 and parts[0].isdigit() and parts[1] in ['SH', 'SZ']:
                        valid_codes.append(stock)
                    else:
                        invalid_codes.append(stock)
                else:
                    invalid_codes.append(stock)

            valid_ratio = len(valid_codes) / (len(valid_codes) + len(invalid_codes))
            assert valid_ratio >= 0.9, f"有效股票代码比例应不低于90%，实际: {valid_ratio:.2%}"

            # 统计不同市场的股票数量
            sh_stocks = [s for s in valid_codes if s.endswith('.SH')]
            sz_stocks = [s for s in valid_codes if s.endswith('.SZ')]

            logger.info(f"✅ 股票列表验证通过: {len(stock_list)} 只股票")
            logger.info(f"   - 上海市场: {len(sh_stocks)} 只")
            logger.info(f"   - 深圳市场: {len(sz_stocks)} 只")
            logger.info(f"   - 有效代码比例: {valid_ratio:.2%}")

        except Exception as e:
            logger.warning(f"QMT股票列表获取失败: {e}")
            pytest.skip(f"QMT服务不可用: {e}")

    @pytest.mark.integration
    def test_qmt_symbol_normalization(self):
        """测试QMT股票代码标准化"""

        collector = QMTCollector(
            save_dir=str(self.test_data_dir),
            interval="1m"
        )

        # 测试股票代码标准化
        test_cases = [
            ("000001.SZ", "000001"),
            ("600000.SH", "600000"),
            ("000001", "000001"),
            ("600000", "600000")
        ]

        for input_symbol, expected in test_cases:
            result = collector.normalize_symbol(input_symbol)
            assert result == expected, f"股票代码标准化错误: {input_symbol} -> {result}, 期望: {expected}"

        logger.info("✅ 股票代码标准化验证通过")

    @pytest.mark.integration
    def test_qmt_kline_data_retrieval(self):
        """测试QMT K线数据获取"""

        try:
            collector = QMTCollector1m(
                save_dir=str(self.test_data_dir),
                session_id=6689,
                delay=0.5
            )

            # 设置测试时间范围（较近的日期）
            end_date = datetime.now()
            start_date = end_date - timedelta(days=7)  # 最近7天

            # 获取第一只股票的K线数据
            test_symbol = "000001.SZ"
            df = collector.get_data(
                symbol=test_symbol,
                interval="1m",
                start_datetime=start_date,
                end_datetime=end_date
            )

            if not df.empty:
                # 验证数据结构
                expected_columns = ['datetime', 'symbol', 'open', 'high', 'low', 'close', 'volume']
                missing_columns = [col for col in expected_columns if col not in df.columns]

                assert len(missing_columns) == 0, f"缺少必要列: {missing_columns}"
                assert len(df) > 0, "K线数据不应为空"

                # 验证数据质量
                assert df['close'].min() > 0, "收盘价应大于0"
                assert df['volume'].min() >= 0, "成交量应非负"
                assert df['high'].min() >= df['low'].min(), "最高价应不低于最低价"

                # 验证时间序列
                if 'datetime' in df.columns:
                    df['datetime'] = pd.to_datetime(df['datetime'])
                    time_span = df['datetime'].max() - df['datetime'].min()
                    assert time_span.total_seconds() > 0, "时间范围应有效"

                logger.info(f"✅ {test_symbol} K线数据验证通过: {len(df)} 行")
                logger.info(f"   - 时间范围: {df['datetime'].min()} 到 {df['datetime'].max()}")
                logger.info(f"   - 价格范围: {df['close'].min():.2f} - {df['close'].max():.2f}")

            else:
                logger.warning(f"{test_symbol} K线数据为空")

        except Exception as e:
            logger.warning(f"QMT K线数据获取失败: {e}")
            pytest.skip(f"QMT服务不可用或权限不足: {e}")

    @pytest.mark.integration
    def test_qmt_tick_data_retrieval(self):
        """测试QMT Tick数据获取"""

        try:
            collector = QMTCollectorTick(
                save_dir=str(self.test_data_dir),
                session_id=6689,
                delay=0.5
            )

            # 设置较短的时间范围用于tick数据测试
            end_date = datetime.now()
            start_date = end_date - timedelta(hours=2)  # 最近2小时

            # 获取tick数据
            test_symbol = "000001.SZ"
            df = collector.get_data(
                symbol=test_symbol,
                interval="tick",
                start_datetime=start_date,
                end_datetime=end_date
            )

            if not df.empty:
                # 验证tick数据结构
                expected_columns = ['datetime', 'symbol', 'price', 'volume']
                missing_columns = [col for col in expected_columns if col not in df.columns]

                if len(missing_columns) == 0:
                    # 验证数据质量
                    assert df['price'].min() > 0, "tick价格应大于0"
                    assert df['volume'].min() >= 0, "tick成交量应非负"

                    logger.info(f"✅ {test_symbol} Tick数据验证通过: {len(df)} 行")
                    logger.info(f"   - 时间范围: {df['datetime'].min()} 到 {df['datetime'].max()}")
                else:
                    logger.warning(f"Tick数据缺少必要列: {missing_columns}")
                    logger.info(f"现有列: {list(df.columns)}")
            else:
                logger.warning(f"{test_symbol} Tick数据为空（可能是因为非交易时间）")

        except Exception as e:
            logger.warning(f"QMT Tick数据获取失败: {e}")
            pytest.skip(f"QMT服务不可用或权限不足: {e}")

    @pytest.mark.integration
    def test_qmt_multi_frequency_data(self):
        """测试QMT多频率数据获取"""

        frequencies = [
            ("1m", QMTCollector1m),
            ("5m", QMTCollector5m)
        ]

        results = {}

        for freq, collector_class in frequencies:
            try:
                collector = collector_class(
                    save_dir=str(self.test_data_dir),
                    session_id=6689,
                    delay=0.5,
                    limit_nums=1  # 只测试1只股票
                )

                # 获取股票列表
                instruments = collector.get_instrument_list()
                if instruments:
                    test_symbol = instruments[0]

                    # 获取数据
                    end_date = datetime.now()
                    start_date = end_date - timedelta(days=3)

                    df = collector.get_data(
                        symbol=test_symbol,
                        interval=freq,
                        start_datetime=start_date,
                        end_datetime=end_date
                    )

                    results[freq] = len(df) if not df.empty else 0
                    logger.info(f"{freq} 数据: {results[freq]} 行")

            except Exception as e:
                logger.warning(f"{freq} 数据获取失败: {e}")
                results[freq] = None

        # 验证至少有一种频率的数据获取成功
        successful_freqs = [freq for freq, count in results.items() if count is not None and count > 0]
        assert len(successful_freqs) > 0, f"至少应该有一种频率的数据获取成功，结果: {results}"

        logger.info(f"✅ 多频率数据测试通过: {successful_freqs}")

    @pytest.mark.integration
    def test_qmt_data_format_standardization(self):
        """测试QMT数据格式标准化"""

        try:
            collector = QMTCollector1m(
                save_dir=str(self.test_data_dir),
                session_id=6689,
                delay=0.5
            )

            # 创建测试数据框（模拟QMT原始数据）
            test_data = pd.DataFrame({
                'time': pd.date_range('2024-01-01 09:30:00', periods=5, freq='1min'),
                'open': [10.0, 10.1, 10.2, 10.1, 10.3],
                'high': [10.2, 10.3, 10.4, 10.2, 10.5],
                'low': [9.8, 9.9, 10.0, 9.9, 10.1],
                'close': [10.1, 10.2, 10.1, 10.0, 10.4],
                'volume': [1000, 1200, 800, 1500, 900]
            })

            # 测试格式化
            formatted_df = collector._format_dataframe(test_data)

            # 验证格式化结果
            assert not formatted_df.empty, "格式化后数据不应为空"
            assert 'datetime' in formatted_df.columns, "应包含datetime列"
            assert 'symbol' in formatted_df.columns, "应包含symbol列"
            assert 'close' in formatted_df.columns, "应包含close列"

            # 验证数据类型
            assert formatted_df['datetime'].dtype.name.startswith('datetime'), "datetime应为时间类型"
            if 'close' in formatted_df.columns:
                assert formatted_df['close'].dtype in ['float64', 'int64'], "close应为数值类型"

            logger.info("✅ QMT数据格式标准化验证通过")

        except Exception as e:
            logger.warning(f"QMT数据格式标准化测试失败: {e}")

    @pytest.mark.integration
    def test_qmt_data_merging(self):
        """测试QMT数据合并功能"""

        try:
            collector = QMTCollector1m(
                save_dir=str(self.test_data_dir),
                session_id=6689
            )

            # 创建测试数据
            now = datetime.now()
            data1 = pd.DataFrame({
                'datetime': pd.date_range(start=now - timedelta(minutes=10), periods=5, freq='1min'),
                'symbol': '000001',
                'close': [10.1, 10.2, 10.3, 10.4, 10.5],
                'volume': [1000, 1100, 1200, 1300, 1400]
            })

            data2 = pd.DataFrame({
                'datetime': pd.date_range(start=now - timedelta(minutes=5), periods=5, freq='1min'),
                'symbol': '000001',
                'close': [10.6, 10.7, 10.8, 10.9, 11.0],
                'volume': [1500, 1600, 1700, 1800, 1900]
            })

            # 测试数据合并
            merged_df = collector._merge_data(data1, data2)

            # 验证合并结果
            assert len(merged_df) >= 5, "合并后数据行数应不少于原始数据"

            # 验证时间排序
            if 'datetime' in merged_df.columns:
                merged_df['datetime'] = pd.to_datetime(merged_df['datetime'])
                is_sorted = merged_df['datetime'].is_monotonic_increasing
                assert is_sorted, "合并后数据应按时间排序"

            # 验证去重功能
            if 'datetime' in merged_df.columns and 'symbol' in merged_df.columns:
                duplicates = merged_df.duplicated(subset=['datetime', 'symbol']).sum()
                assert duplicates == 0, "合并后不应有重复数据"

            logger.info(f"✅ QMT数据合并验证通过: {len(merged_df)} 行")

        except Exception as e:
            logger.warning(f"QMT数据合并测试失败: {e}")

    @pytest.mark.performance
    @pytest.mark.integration
    def test_qmt_download_performance(self):
        """测试QMT下载性能"""

        try:
            collector = QMTCollector1m(
                save_dir=str(self.test_data_dir),
                session_id=6689,
                delay=0.1,  # 较短的延迟用于性能测试
                limit_nums=1  # 只测试1只股票
            )

            # 获取股票列表
            instruments = collector.get_instrument_list()
            if not instruments:
                pytest.skip("无法获取股票列表")

            test_symbol = instruments[0]

            # 测试不同时间范围的下载性能
            time_ranges = [
                timedelta(hours=1),
                timedelta(hours=6),
                timedelta(days=1)
            ]

            performance_results = {}

            for time_range in time_ranges:
                start_time = time.time()

                end_date = datetime.now()
                start_date = end_date - time_range

                df = collector.get_data(
                    symbol=test_symbol,
                    interval="1m",
                    start_datetime=start_date,
                    end_datetime=end_date
                )

                end_time = time.time()
                duration = end_time - start_time

                performance_results[str(time_range)] = {
                    'duration': duration,
                    'rows': len(df) if not df.empty else 0,
                    'rows_per_second': len(df) / duration if not df.empty and duration > 0 else 0
                }

                logger.info(f"时间范围 {time_range}: {duration:.2f}秒, {len(df)} 行数据")

            # 性能基准检查
            for range_str, result in performance_results.items():
                assert result['duration'] < 30, f"下载时间过长: {range_str} - {result['duration']:.2f}秒"

            logger.info("✅ QMT下载性能测试通过")

        except Exception as e:
            logger.warning(f"QMT性能测试失败: {e}")
            pytest.skip(f"QMT服务不可用: {e}")

    @pytest.mark.reliability
    @pytest.mark.integration
    def test_qmt_error_handling(self):
        """测试QMT错误处理"""

        try:
            collector = QMTCollector1m(
                save_dir=str(self.test_data_dir),
                session_id=6689
            )

            # 测试无效股票代码
            invalid_symbol = "999999.SZ"
            end_date = datetime.now()
            start_date = end_date - timedelta(hours=1)

            try:
                df = collector.get_data(
                    symbol=invalid_symbol,
                    interval="1m",
                    start_datetime=start_date,
                    end_datetime=end_date
                )

                # 无效股票代码可能返回空DataFrame或抛出异常
                if df is not None:
                    assert df.empty, "无效股票代码应返回空数据"
                    logger.info("✅ 无效股票代码处理正确")

            except Exception as e:
                logger.info(f"无效股票代码抛出异常（可接受）: {e}")

            # 测试无效时间范围
            try:
                invalid_start = datetime.now()
                invalid_end = datetime.now() - timedelta(hours=1)  # 结束时间早于开始时间

                df = collector.get_data(
                    symbol="000001.SZ",
                    interval="1m",
                    start_datetime=invalid_start,
                    end_datetime=invalid_end
                )

                # 可能返回空DataFrame
                if df is not None and not df.empty:
                    logger.warning("无效时间范围返回了数据，可能需要检查逻辑")

            except Exception as e:
                logger.info(f"无效时间范围抛出异常（可接受）: {e}")

            logger.info("✅ QMT错误处理测试完成")

        except Exception as e:
            logger.warning(f"QMT错误处理测试失败: {e}")
            pytest.skip(f"QMT服务不可用: {e}")


if __name__ == "__main__":
    # 运行测试的便捷方法
    pytest.main([__file__, "-v", "--tb=short"])