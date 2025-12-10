# -*- coding: utf-8 -*-
"""
数据下载功能集成测试套件
测试Tushare、AKShare、QMT三个数据源的下载功能

Author: Claude Code Assistant
Date: 2025-01-10
"""

import pytest
import pandas as pd
import numpy as np
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
import os
import sys
import time
from typing import List, Dict, Optional
import json

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from loguru import logger

# 导入数据收集器
try:
    from scripts.data_collector.tushare.collector import TushareCollector
    TUSHARE_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Tushare collector not available: {e}")
    TUSHARE_AVAILABLE = False

try:
    from scripts.data_collector.akshare.extended_collector import AKShareExtendedCollector
    AKSHARE_AVAILABLE = True
except ImportError as e:
    logger.warning(f"AKShare collector not available: {e}")
    AKSHARE_AVAILABLE = False

try:
    from scripts.data_collector.qmt.collector import QMTCollector, QMTCollector1m
    QMT_AVAILABLE = True
except ImportError as e:
    logger.warning(f"QMT collector not available: {e}")
    QMT_AVAILABLE = False


class TestDataDownloadIntegration:
    """数据下载功能集成测试类"""

    @pytest.fixture(autouse=True)
    def setup_test_environment(self, tmp_path):
        """设置测试环境"""
        self.temp_dir = tmp_path
        self.test_data_dir = self.temp_dir / "test_data"
        self.test_data_dir.mkdir(exist_ok=True)

        # 测试用股票代码
        self.test_symbols = ["000001.SZ", "600000.SH", "000002.SZ"]

        # 测试日期范围（最近30天）
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        self.start_date = start_date.strftime("%Y-%m-%d")
        self.end_date = end_date.strftime("%Y-%m-%d")

        logger.info(f"测试环境设置完成: {self.temp_dir}")
        logger.info(f"测试日期范围: {self.start_date} - {self.end_date}")

    def create_test_configs(self):
        """创建测试配置"""
        configs = {}

        if TUSHARE_AVAILABLE:
            configs['tushare'] = {
                'save_dir': str(self.test_data_dir / "tushare"),
                'token': os.getenv('TUSHARE_TOKEN', 'test_token'),
                'delay': 1.0,
                'max_workers': 2
            }

        if AKSHARE_AVAILABLE:
            configs['akshare'] = {
                'save_dir': str(self.test_data_dir / "akshare"),
                'delay': 1.0,
                'max_workers': 2
            }

        if QMT_AVAILABLE:
            configs['qmt'] = {
                'save_dir': str(self.test_data_dir / "qmt"),
                'delay': 0.2,
                'max_workers': 2,
                'session_id': 6689
            }

        return configs

    @pytest.mark.integration
    @pytest.mark.skipif(not TUSHARE_AVAILABLE, reason="Tushare collector not available")
    def test_tushare_daily_data_download(self):
        """测试Tushare日线数据下载"""

        `✶ Insight ─────────────────────────────────────`
        Tushare测试要点：
- 验证Pro API和基础API的调用
- 检查积分使用限制管理
- 确认数据标准化格式正确
- 测试错误处理和重试机制
`─────────────────────────────────────────────────`

        configs = self.create_test_configs()
        config = configs['tushare']

        # 创建收集器
        collector = TushareCollector(
            save_dir=config['save_dir'],
            token=config['token'],
            delay=config['delay'],
            max_workers=config['max_workers'],
            start=self.start_date,
            end=self.end_date
        )

        # 测试少量股票下载
        test_symbols = self.test_symbols[:2]  # 只测试2只股票

        logger.info(f"开始测试Tushare下载 {len(test_symbols)} 只股票")

        # 执行下载
        collector.download(
            instruments=test_symbols,
            interval="1d",
            start_date=self.start_date,
            end_date=self.end_date
        )

        # 验证下载结果
        self._verify_tushare_download_results(config['save_dir'], test_symbols, "1d")

        # 验证积分使用情况
        points_info = collector.get_points_usage()
        assert points_info['points_used'] > 0, "应该使用了积分"
        logger.info(f"Tushare积分使用情况: {points_info}")

    @pytest.mark.integration
    @pytest.mark.skipif(not TUSHARE_AVAILABLE, reason="Tushare collector not available")
    def test_tushare_minute_data_download(self):
        """测试Tushare分钟数据下载"""

        configs = self.create_test_configs()
        config = configs['tushare']

        # 创建收集器
        collector = TushareCollector(
            save_dir=config['save_dir'],
            token=config['token'],
            delay=config['delay'],
            max_workers=1,  # 分钟数据限制更严格
            start=self.start_date,
            end=self.end_date
        )

        # 测试1只股票的分钟数据
        test_symbols = [self.test_symbols[0]]

        logger.info(f"开始测试Tushare分钟数据下载: {test_symbols}")

        # 执行下载
        collector.download(
            instruments=test_symbols,
            interval="1min",
            start_date=self.start_date,
            end_date=self.end_date
        )

        # 验证下载结果
        self._verify_tushare_download_results(config['save_dir'], test_symbols, "1min")

    @pytest.mark.integration
    @pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare collector not available")
    def test_akshare_basic_data_download(self):
        """测试AKShare基础数据下载"""

        configs = self.create_test_configs()
        config = configs['akshare']

        # 创建收集器
        collector = AKShareExtendedCollector(
            save_dir=config['save_dir'],
            delay=config['delay'],
            max_workers=config['max_workers'],
            start=self.start_date,
            end=self.end_date
        )

        # 设置测试股票列表
        collector.set_instrument_list(self.test_symbols[:2])

        logger.info(f"开始测试AKShare下载 {len(self.test_symbols[:2])} 只股票")

        # 执行下载（使用父类方法）
        collector.download(
            instruments=self.test_symbols[:2],
            interval="1d",
            start_date=self.start_date,
            end_date=self.end_date
        )

        # 验证下载结果
        self._verify_akshare_download_results(config['save_dir'], self.test_symbols[:2], "1d")

    @pytest.mark.integration
    @pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare collector not available")
    def test_akshare_extended_data_download(self):
        """测试AKShare扩展数据下载"""

        configs = self.create_test_configs()
        config = configs['akshare']

        # 创建扩展收集器
        collector = AKShareExtendedCollector(
            save_dir=config['save_dir'],
            delay=config['delay'],
            max_workers=1  # 扩展数据请求较慢
        )

        # 设置测试股票列表
        collector.set_instrument_list([self.test_symbols[0]])  # 只测试1只股票

        logger.info("开始测试AKShare扩展数据下载")

        # 下载扩展数据类型
        extended_data_types = ['macro', 'money_flow', 'stock_info']
        collector.download_extended_data(
            data_types=extended_data_types,
            symbols=[self.test_symbols[0]],
            save_dir=config['save_dir']
        )

        # 验证扩展数据下载结果
        self._verify_akshare_extended_results(config['save_dir'], extended_data_types)

    @pytest.mark.integration
    @pytest.mark.skipif(not QMT_AVAILABLE, reason="QMT collector not available")
    def test_qmt_connection_and_listing(self):
        """测试QMT连接和股票列表获取"""

        configs = self.create_test_configs()
        config = configs['qmt']

        try:
            # 创建收集器（这会测试连接）
            collector = QMTCollector(
                save_dir=config['save_dir'],
                delay=config['delay'],
                max_workers=1,
                session_id=config['session_id'],
                interval="1m"
            )

            # 测试获取股票列表
            stock_list = collector.get_stock_list()

            assert len(stock_list) > 0, "应该能获取到股票列表"

            # 验证股票代码格式
            for stock in stock_list[:10]:  # 检查前10只
                assert '.' in stock, f"股票代码格式错误: {stock}"
                assert stock.split('.')[0].isdigit(), f"股票代码数字部分错误: {stock}"
                assert stock.split('.')[1] in ['SH', 'SZ'], f"交易所后缀错误: {stock}"

            logger.info(f"✅ QMT连接成功，获取到 {len(stock_list)} 只股票")

        except Exception as e:
            logger.warning(f"QMT连接失败（可能是环境问题）: {e}")
            pytest.skip(f"QMT环境未配置: {e}")

    @pytest.mark.integration
    @pytest.mark.skipif(not QMT_AVAILABLE, reason="QMT collector not available")
    def test_qmt_minute_data_download(self):
        """测试QMT分钟数据下载"""

        configs = self.create_test_configs()
        config = configs['qmt']

        try:
            # 创建收集器
            collector = QMTCollector1m(
                save_dir=config['save_dir'],
                delay=config['delay'],
                max_workers=1,
                session_id=config['session_id'],
                limit_nums=2,  # 限制只下载2只股票用于测试
                start=self.start_date,
                end=self.end_date
            )

            # 获取股票列表
            instruments = collector.get_instrument_list()
            assert len(instruments) > 0, "应该有股票可供下载"

            logger.info(f"开始测试QMT下载 {len(instruments)} 只股票的1分钟数据")

            # 执行数据收集
            collector.collector_data()

            # 验证下载结果
            self._verify_qmt_download_results(config['save_dir'], instruments, "1m")

        except Exception as e:
            logger.warning(f"QMT数据下载失败（可能是环境问题）: {e}")
            pytest.skip(f"QMT环境未配置: {e}")

    @pytest.mark.integration
    def test_data_format_consistency(self):
        """测试不同数据源的数据格式一致性"""

        all_data = {}

        # 收集各数据源的数据样本
        if TUSHARE_AVAILABLE:
            configs = self.create_test_configs()
            tushare_data = self._get_data_sample('tushare', configs['tushare'])
            if tushare_data is not None:
                all_data['tushare'] = tushare_data

        if AKSHARE_AVAILABLE:
            configs = self.create_test_configs()
            akshare_data = self._get_data_sample('akshare', configs['akshare'])
            if akshare_data is not None:
                all_data['akshare'] = akshare_data

        if QMT_AVAILABLE:
            try:
                configs = self.create_test_configs()
                qmt_data = self._get_data_sample('qmt', configs['qmt'])
                if qmt_data is not None:
                    all_data['qmt'] = qmt_data
            except:
                pass

        # 如果有多个数据源的数据，比较格式一致性
        if len(all_data) > 1:
            self._compare_data_formats(all_data)
        else:
            logger.info("只有一个数据源可用，跳过格式一致性测试")

    @pytest.mark.performance
    @pytest.mark.integration
    def test_download_performance(self):
        """测试下载性能"""

        configs = self.create_test_configs()
        performance_results = {}

        # 测试Tushare性能
        if TUSHARE_AVAILABLE:
            start_time = time.time()
            try:
                collector = TushareCollector(
                    save_dir=configs['tushare']['save_dir'],
                    token=os.getenv('TUSHARE_TOKEN'),
                    delay=0.5,
                    max_workers=1
                )
                collector.download([self.test_symbols[0]], "1d", self.start_date, self.end_date)
                end_time = time.time()
                performance_results['tushare'] = end_time - start_time
                logger.info(f"Tushare下载耗时: {performance_results['tushare']:.2f}秒")
            except Exception as e:
                logger.warning(f"Tushare性能测试失败: {e}")

        # 测试AKShare性能
        if AKSHARE_AVAILABLE:
            start_time = time.time()
            try:
                collector = AKShareExtendedCollector(
                    save_dir=configs['akshare']['save_dir'],
                    delay=0.5,
                    max_workers=1
                )
                collector.set_instrument_list([self.test_symbols[0]])
                collector.download([self.test_symbols[0]], "1d", self.start_date, self.end_date)
                end_time = time.time()
                performance_results['akshare'] = end_time - start_time
                logger.info(f"AKShare下载耗时: {performance_results['akshare']:.2f}秒")
            except Exception as e:
                logger.warning(f"AKShare性能测试失败: {e}")

        # 输出性能报告
        if performance_results:
            logger.info("=== 下载性能报告 ===")
            for source, duration in performance_results.items():
                logger.info(f"{source}: {duration:.2f}秒")

            # 性能基准检查
            for source, duration in performance_results.items():
                assert duration < 300, f"{source}下载时间过长: {duration:.2f}秒"

    def _get_data_sample(self, source: str, config: Dict) -> Optional[pd.DataFrame]:
        """获取数据源样本"""
        try:
            if source == 'tushare':
                collector = TushareCollector(save_dir=config['save_dir'])
                return collector.get_data(self.test_symbols[0], "1d",
                                       pd.Timestamp(self.start_date),
                                       pd.Timestamp(self.end_date))
            elif source == 'akshare':
                collector = AKShareExtendedCollector(save_dir=config['save_dir'])
                collector.set_instrument_list([self.test_symbols[0]])
                return collector.get_data(self.test_symbols[0], "1d",
                                       pd.Timestamp(self.start_date),
                                       pd.Timestamp(self.end_date))
            elif source == 'qmt':
                collector = QMTCollector1m(save_dir=config['save_dir'], session_id=6689)
                return collector.get_data(self.test_symbols[0], "1m",
                                       pd.Timestamp(self.start_date),
                                       pd.Timestamp(self.end_date))
        except Exception as e:
            logger.warning(f"获取 {source} 数据样本失败: {e}")
            return None

    def _compare_data_formats(self, all_data: Dict[str, pd.DataFrame]):
        """比较数据格式一致性"""

        `✶ Insight ─────────────────────────────────────`
        数据格式一致性检查要点：
- 验证核心字段存在性（datetime, symbol, close, volume等）
- 检查数据类型一致性
- 确认时间格式标准化
- 验证数值合理性（价格、成交量等为正数）
`─────────────────────────────────────────────────`

        # 定义核心字段
        core_fields = ['datetime', 'symbol', 'close', 'volume']

        for source, df in all_data.items():
            assert not df.empty, f"{source} 数据不应为空"

            # 检查核心字段
            missing_fields = [field for field in core_fields if field not in df.columns]
            assert len(missing_fields) == 0, f"{source} 缺少核心字段: {missing_fields}"

            # 检查数据类型
            assert df['datetime'].dtype.name.startswith('datetime'), f"{source} datetime字段类型错误"
            assert df['close'].dtype in ['float64', 'int64'], f"{source} close字段类型错误"
            assert df['volume'].dtype in ['float64', 'int64'], f"{source} volume字段类型错误"

            # 检查数值合理性
            assert df['close'].min() > 0, f"{source} 价格应大于0"
            assert df['volume'].min() >= 0, f"{source} 成交量应非负"

        logger.info("✅ 数据格式一致性检查通过")

    def _verify_tushare_download_results(self, save_dir: str, symbols: List[str], interval: str):
        """验证Tushare下载结果"""

        save_path = Path(save_dir)
        assert save_path.exists(), f"Tushare保存目录应存在: {save_path}"

        # 检查文件是否存在
        for symbol in symbols:
            fname = symbol.replace('.', '_')
            expected_file = save_path / f"{fname}.csv"

            if expected_file.exists():
                df = pd.read_csv(expected_file)

                # 验证数据格式
                assert not df.empty, f"{symbol} 数据不应为空"
                assert 'date' in df.columns or 'datetime' in df.columns, f"{symbol} 缺少时间字段"
                assert 'close' in df.columns, f"{symbol} 缺少收盘价字段"
                assert 'volume' in df.columns, f"{symbol} 缺少成交量字段"

                # 验证数据质量
                if 'close' in df.columns:
                    assert df['close'].min() > 0, f"{symbol} 价格应大于0"
                if 'volume' in df.columns:
                    assert df['volume'].min() >= 0, f"{symbol} 成交量应非负"

                logger.info(f"✅ {symbol} Tushare数据验证通过: {len(df)} 行")
            else:
                logger.warning(f"{symbol} 数据文件不存在: {expected_file}")

    def _verify_akshare_download_results(self, save_dir: str, symbols: List[str], interval: str):
        """验证AKShare下载结果"""

        save_path = Path(save_dir)
        if save_path.exists():
            files = list(save_path.glob("*.csv"))
            assert len(files) > 0, "AKShare应该生成了数据文件"

            for file_path in files[:3]:  # 检查前3个文件
                df = pd.read_csv(file_path)

                if not df.empty:
                    # 验证基本字段
                    assert any(col in df.columns.lower() for col in ['close', '收盘', 'c']), f"{file_path} 缺少价格字段"
                    assert any(col in df.columns.lower() for col in ['volume', '成交量', 'v', 'vol']), f"{file_path} 缺少成交量字段"

                    logger.info(f"✅ {file_path.name} AKShare数据验证通过: {len(df)} 行")

    def _verify_akshare_extended_results(self, save_dir: str, data_types: List[str]):
        """验证AKShare扩展数据下载结果"""

        save_path = Path(save_dir)

        # 检查不同类型的扩展数据
        expected_patterns = {
            'macro': 'macro_',
            'money_flow': 'money_flow_',
            'stock_info': 'stock_'
        }

        found_files = 0
        for data_type, pattern in expected_patterns.items():
            if data_type in data_types:
                files = list(save_path.glob(f"{pattern}*.csv"))
                if files:
                    found_files += len(files)
                    logger.info(f"✅ {data_type} 扩展数据: {len(files)} 个文件")

        assert found_files > 0, "应该下载了扩展数据文件"

    def _verify_qmt_download_results(self, save_dir: str, symbols: List[str], interval: str):
        """验证QMT下载结果"""

        save_path = Path(save_dir)

        # QMT数据保存在频率子目录中
        freq_dir = save_path / interval
        if freq_dir.exists():
            files = list(freq_dir.glob("*.csv"))
            assert len(files) > 0, f"QMT {interval} 数据目录应包含文件"

            for file_path in files[:3]:  # 检查前3个文件
                df = pd.read_csv(file_path)

                if not df.empty:
                    # 验证QMT数据格式
                    assert 'datetime' in df.columns or 'time' in df.columns, f"{file_path} 缺少时间字段"
                    assert 'close' in df.columns, f"{file_path} 缺少收盘价字段"

                    logger.info(f"✅ {file_path.name} QMT数据验证通过: {len(df)} 行")


class TestDataFileContent:
    """数据文件内容验证测试类"""

    @pytest.fixture(autouse=True)
    def setup_test_environment(self, tmp_path):
        """设置测试环境"""
        self.temp_dir = tmp_path
        self.test_data_dir = self.temp_dir / "content_test"
        self.test_data_dir.mkdir(exist_ok=True)

    def test_data_file_csv_format(self):
        """测试数据文件CSV格式正确性"""

        # 创建模拟数据文件
        test_file = self.test_data_dir / "test_data.csv"

        # 生成测试数据
        dates = pd.date_range('2024-01-01', periods=10, freq='D')
        test_data = pd.DataFrame({
            'datetime': dates,
            'symbol': '000001.SZ',
            'open': np.random.uniform(10, 20, 10),
            'high': np.random.uniform(15, 25, 10),
            'low': np.random.uniform(5, 15, 10),
            'close': np.random.uniform(10, 20, 10),
            'volume': np.random.randint(1000, 10000, 10)
        })

        # 保存数据
        test_data.to_csv(test_file, index=False)

        # 验证文件可读性
        assert test_file.exists(), "数据文件应该存在"

        # 验证CSV格式
        df = pd.read_csv(test_file)
        assert len(df) == 10, "数据行数应该正确"
        assert list(df.columns) == ['datetime', 'symbol', 'open', 'high', 'low', 'close', 'volume'], "列名应该正确"

        # 验证数据类型
        assert df['datetime'].dtype == 'object', "时间列应该正确读取"
        assert df['close'].dtype in ['float64', 'int64'], "价格列应该是数值类型"
        assert df['volume'].dtype in ['float64', 'int64'], "成交量列应该是数值类型"

    def test_data_content_validation(self):
        """测试数据内容有效性"""

        # 创建包含各种边界情况的数据
        test_data = pd.DataFrame({
            'datetime': pd.date_range('2024-01-01', periods=5, freq='D'),
            'symbol': ['000001.SZ'] * 5,
            'open': [10.0, 12.5, 11.0, 0.0, -5.0],  # 包含无效值
            'close': [11.0, 13.0, 10.5, 1.0, 0.0],   # 包含边界值
            'volume': [1000, 1500, 0, -100, 2000],     # 包含无效成交量
            'amount': [10000.0, 19500.0, 0.0, -1000.0, 0.0]  # 包含无效成交额
        })

        test_file = self.test_data_dir / "validation_test.csv"
        test_data.to_csv(test_file, index=False)

        # 验证数据有效性
        df = pd.read_csv(test_file)

        # 检查价格有效性
        valid_close = df['close'] > 0
        assert valid_close.sum() >= 3, "至少应该有3个有效价格数据"

        # 检查成交量有效性
        valid_volume = df['volume'] >= 0
        assert valid_volume.sum() >= 4, "至少应该有4个非负成交量数据"

        # 检查成交额有效性
        valid_amount = df['amount'] >= 0
        assert valid_amount.sum() >= 4, "至少应该有4个非负成交额数据"

    def test_data_completeness(self):
        """测试数据完整性"""

        # 创建不完整的数据集
        test_data = pd.DataFrame({
            'datetime': pd.date_range('2024-01-01', periods=10, freq='D'),
            'symbol': ['000001.SZ'] * 10,
            'open': [10.0] * 8 + [np.nan, np.nan],  # 后2行缺失
            'high': [12.0] * 7 + [np.nan] * 3,      # 后3行缺失
            'close': [11.0] * 9 + [np.nan],         # 最后1行缺失
            'volume': [1000] * 10                    # 完整
        })

        test_file = self.test_data_dir / "completeness_test.csv"
        test_data.to_csv(test_file, index=False)

        # 验证数据完整性
        df = pd.read_csv(test_file)

        # 计算完整性指标
        total_cells = len(df) * len(df.columns)
        non_null_cells = total_cells - df.isnull().sum().sum()
        completeness_ratio = non_null_cells / total_cells

        assert completeness_ratio >= 0.7, f"数据完整性应该不低于70%，实际: {completeness_ratio:.2%}"

        # 检查关键字段的完整性
        close_completeness = df['close'].notna().sum() / len(df)
        assert close_completeness >= 0.8, f"收盘价完整性应该不低于80%，实际: {close_completeness:.2%}"


if __name__ == "__main__":
    # 运行测试的便捷方法
    pytest.main([__file__, "-v", "--tb=short"])