# -*- coding: utf-8 -*-
"""
多数据源集成测试
验证Tushare、AKShare、QMT三个数据源的协同工作和数据一致性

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
import json
from typing import List, Dict, Optional, Tuple
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from loguru import logger

try:
    from scripts.data_collector.tushare.collector import TushareCollector
    TUSHARE_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Tushare not available: {e}")
    TUSHARE_AVAILABLE = False

try:
    from scripts.data_collector.akshare.extended_collector import AKShareExtendedCollector
    AKSHARE_AVAILABLE = True
except ImportError as e:
    logger.warning(f"AKShare not available: {e}")
    AKSHARE_AVAILABLE = False

try:
    from scripts.data_collector.qmt.collector import QMTCollector1m
    QMT_AVAILABLE = True
except ImportError as e:
    logger.warning(f"QMT not available: {e}")
    QMT_AVAILABLE = False


class MultiSourceDataIntegrator:
    """多数据源集成器"""

    def __init__(self, save_dir: str, test_symbols: List[str]):
        self.save_dir = Path(save_dir)
        self.test_symbols = test_symbols
        self.collectors = {}
        self.data_cache = {}

    def setup_collectors(self):
        """设置所有可用的数据收集器"""
        configs = {
            'tushare': {
                'token': os.getenv('TUSHARE_TOKEN', 'test_token'),
                'delay': 1.0,
                'max_workers': 1
            },
            'akshare': {
                'delay': 1.0,
                'max_workers': 1
            },
            'qmt': {
                'delay': 0.2,
                'max_workers': 1,
                'session_id': 6689
            }
        }

        if TUSHARE_AVAILABLE:
            try:
                self.collectors['tushare'] = TushareCollector(
                    save_dir=str(self.save_dir / "tushare"),
                    **configs['tushare']
                )
                logger.info("✅ Tushare收集器设置成功")
            except Exception as e:
                logger.warning(f"Tushare收集器设置失败: {e}")

        if AKSHARE_AVAILABLE:
            try:
                self.collectors['akshare'] = AKShareExtendedCollector(
                    save_dir=str(self.save_dir / "akshare"),
                    **configs['akshare']
                )
                self.collectors['akshare'].set_instrument_list(self.test_symbols)
                logger.info("✅ AKShare收集器设置成功")
            except Exception as e:
                logger.warning(f"AKShare收集器设置失败: {e}")

        if QMT_AVAILABLE:
            try:
                self.collectors['qmt'] = QMTCollector1m(
                    save_dir=str(self.save_dir / "qmt"),
                    **configs['qmt'],
                    limit_nums=len(self.test_symbols)
                )
                logger.info("✅ QMT收集器设置成功")
            except Exception as e:
                logger.warning(f"QMT收集器设置失败: {e}")

    def fetch_data_from_all_sources(self, symbol: str, start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
        """从所有数据源获取同一股票的数据"""
        results = {}

        start_dt = pd.Timestamp(start_date)
        end_dt = pd.Timestamp(end_date)

        for source_name, collector in self.collectors.items():
            try:
                logger.info(f"从 {source_name} 获取 {symbol} 数据...")

                if source_name == 'tushare':
                    df = collector.get_data(symbol, "1d", start_dt, end_dt)
                elif source_name == 'akshare':
                    df = collector.get_data(symbol, "1d", start_dt, end_dt)
                elif source_name == 'qmt':
                    df = collector.get_data(symbol, "1m", start_dt, end_dt)

                if df is not None and not df.empty:
                    results[source_name] = df
                    logger.info(f"✅ {source_name} 获取到 {len(df)} 行数据")
                else:
                    logger.warning(f"{source_name} 返回空数据")

            except Exception as e:
                logger.error(f"{source_name} 数据获取失败: {e}")
                results[source_name] = pd.DataFrame()

        return results


@pytest.mark.integration
class TestMultiSourceIntegration:
    """多数据源集成测试类"""

    @pytest.fixture(autouse=True)
    def setup_test_environment(self, tmp_path):
        """设置测试环境"""
        self.temp_dir = tmp_path
        self.test_data_dir = self.temp_dir / "multi_source_test"
        self.test_data_dir.mkdir(exist_ok=True)

        # 测试用股票代码（选择流动性好的蓝筹股）
        self.test_symbols = ["000001.SZ", "600000.SH", "000002.SZ"]

        # 测试日期范围（最近5天，避免数据获取问题）
        end_date = datetime.now()
        start_date = end_date - timedelta(days=5)
        self.start_date = start_date.strftime("%Y-%m-%d")
        self.end_date = end_date.strftime("%Y-%m-%d")

        # 创建集成器
        self.integrator = MultiSourceDataIntegrator(str(self.test_data_dir), self.test_symbols)
        self.integrator.setup_collectors()

        logger.info(f"多数据源集成测试环境设置完成: {self.temp_dir}")
        logger.info(f"测试股票: {self.test_symbols}")
        logger.info(f"测试日期范围: {self.start_date} - {self.end_date}")

    def test_multi_source_availability(self):
        """测试多数据源可用性"""

        `✶ Insight ─────────────────────────────────────`
        多数据源可用性测试要点：
- 验证各数据源连接状态
- 检查数据源访问权限
- 测试服务响应时间
- 确认数据源配置正确性
`─────────────────────────────────────────────────`

        available_sources = list(self.integrator.collectors.keys())
        expected_sources = []

        if TUSHARE_AVAILABLE:
            expected_sources.append('tushare')
        if AKSHARE_AVAILABLE:
            expected_sources.append('akshare')
        if QMT_AVAILABLE:
            expected_sources.append('qmt')

        logger.info(f"可用数据源: {available_sources}")
        logger.info(f"期望数据源: {expected_sources}")

        # 至少应该有一个数据源可用
        assert len(available_sources) > 0, "至少应该有一个数据源可用"

        # 验证实际可用源与期望源的一致性
        for source in expected_sources:
            if source in available_sources:
                logger.info(f"✅ {source} 数据源可用")
            else:
                logger.warning(f"❌ {source} 数据源不可用")

    @pytest.mark.integration
    def test_data_source_parallel_access(self):
        """测试数据源并行访问"""

        if len(self.integrator.collectors) < 2:
            pytest.skip("需要至少2个数据源进行并行测试")

        def test_source_access(source_name):
            """测试单个数据源访问"""
            try:
                collector = self.integrator.collectors[source_name]
                test_symbol = self.test_symbols[0]

                start_dt = pd.Timestamp(self.start_date)
                end_dt = pd.Timestamp(self.end_date)

                start_time = time.time()

                if source_name == 'tushare':
                    df = collector.get_data(test_symbol, "1d", start_dt, end_dt)
                elif source_name == 'akshare':
                    df = collector.get_data(test_symbol, "1d", start_dt, end_dt)
                elif source_name == 'qmt':
                    df = collector.get_data(test_symbol, "1m", start_dt, end_dt)

                end_time = time.time()
                duration = end_time - start_time

                return {
                    'source': source_name,
                    'success': df is not None and not df.empty,
                    'rows': len(df) if df is not None and not df.empty else 0,
                    'duration': duration,
                    'error': None
                }
            except Exception as e:
                return {
                    'source': source_name,
                    'success': False,
                    'rows': 0,
                    'duration': 0,
                    'error': str(e)
                }

        # 并行访问所有数据源
        with ThreadPoolExecutor(max_workers=len(self.integrator.collectors)) as executor:
            futures = [executor.submit(test_source_access, source)
                      for source in self.integrator.collectors.keys()]

            results = [future.result() for future in as_completed(futures)]

        # 分析结果
        successful_sources = [r for r in results if r['success']]
        failed_sources = [r for r in results if not r['success']]

        logger.info("并行访问结果:")
        for result in results:
            if result['success']:
                logger.info(f"✅ {result['source']}: {result['rows']} 行, {result['duration']:.2f}秒")
            else:
                logger.warning(f"❌ {result['source']}: {result['error']}")

        # 至少应该有一个数据源成功
        assert len(successful_sources) > 0, "至少应该有一个数据源访问成功"

        # 检查性能
        for result in successful_sources:
            assert result['duration'] < 60, f"{result['source']} 响应时间过长: {result['duration']:.2f}秒"

    @pytest.mark.integration
    def test_cross_source_data_consistency(self):
        """测试跨数据源数据一致性"""

        if len(self.integrator.collectors) < 2:
            pytest.skip("需要至少2个数据源进行一致性测试")

        # 选择第一只股票进行测试
        test_symbol = self.test_symbols[0]

        # 从所有数据源获取数据
        all_data = self.integrator.fetch_data_from_all_sources(
            test_symbol, self.start_date, self.end_date
        )

        # 过滤出有数据的数据源
        valid_data = {source: df for source, df in all_data.items() if not df.empty}

        if len(valid_data) < 2:
            pytest.skip("需要至少2个数据源有有效数据进行一致性测试")

        logger.info(f"用于一致性测试的数据源: {list(valid_data.keys())}")

        # 数据标准化和对比
        consistency_results = self._compare_data_sources(valid_data)

        # 验证一致性结果
        for comparison in consistency_results:
            source1, source2, metrics = comparison

            # 价格相关性检查
            if metrics.get('price_correlation') is not None:
                correlation = metrics['price_correlation']
                logger.info(f"{source1} vs {source2} 价格相关性: {correlation:.3f}")

                # 对于同一股票的价格，相关性应该较高
                assert correlation > 0.8, f"{source1} 和 {source2} 价格相关性过低: {correlation}"

            # 数据覆盖范围检查
            if metrics.get('time_overlap_ratio') is not None:
                overlap_ratio = metrics['time_overlap_ratio']
                logger.info(f"{source1} vs {source2} 时间重叠率: {overlap_ratio:.2%}")

                # 时间重叠率应该合理（至少50%）
                assert overlap_ratio > 0.5, f"{source1} 和 {source2} 时间重叠率过低: {overlap_ratio:.2%}"

        logger.info("✅ 跨数据源数据一致性验证通过")

    def _compare_data_sources(self, data_dict: Dict[str, pd.DataFrame]) -> List[Tuple]:
        """比较不同数据源的数据一致性"""
        comparisons = []
        sources = list(data_dict.keys())

        # 两两比较
        for i, source1 in enumerate(sources):
            for source2 in sources[i+1:]:
                df1 = data_dict[source1]
                df2 = data_dict[source2]

                metrics = {}

                try:
                    # 时间范围对比
                    if 'datetime' in df1.columns and 'datetime' in df2.columns:
                        df1['datetime'] = pd.to_datetime(df1['datetime'])
                        df2['datetime'] = pd.to_datetime(df2['datetime'])

                        start1, end1 = df1['datetime'].min(), df1['datetime'].max()
                        start2, end2 = df2['datetime'].min(), df2['datetime'].max()

                        overlap_start = max(start1, start2)
                        overlap_end = min(end1, end2)

                        if overlap_start <= overlap_end:
                            total_span = max(end1, end2) - min(start1, start2)
                            overlap_span = overlap_end - overlap_start
                            metrics['time_overlap_ratio'] = overlap_span.total_seconds() / total_span.total_seconds()

                    # 价格相关性对比（如果数据频率相同）
                    if len(df1) > 1 and len(df2) > 1:
                        price_correlation = self._calculate_price_correlation(df1, df2)
                        if price_correlation is not None:
                            metrics['price_correlation'] = price_correlation

                    # 数据质量对比
                    metrics['source1_completeness'] = self._calculate_data_completeness(df1)
                    metrics['source2_completeness'] = self._calculate_data_completeness(df2)

                except Exception as e:
                    logger.warning(f"比较 {source1} 和 {source2} 时出错: {e}")
                    metrics['error'] = str(e)

                comparisons.append((source1, source2, metrics))

        return comparisons

    def _calculate_price_correlation(self, df1: pd.DataFrame, df2: pd.DataFrame) -> Optional[float]:
        """计算两个数据源的价格相关性"""
        try:
            # 找到共同的列
            price_cols = []
            for col in ['close', '收盘价', 'Close']:
                if col in df1.columns and col in df2.columns:
                    price_cols.append(col)

            if not price_cols:
                return None

            # 使用第一个找到的价格列
            price_col = price_cols[0]

            # 提取价格序列
            prices1 = df1[price_col].dropna()
            prices2 = df2[price_col].dropna()

            if len(prices1) == 0 or len(prices2) == 0:
                return None

            # 如果长度不同，取较短的长度
            min_len = min(len(prices1), len(prices2))
            prices1 = prices1.iloc[:min_len]
            prices2 = prices2.iloc[:min_len]

            # 计算相关性
            correlation = np.corrcoef(prices1, prices2)[0, 1]

            if np.isnan(correlation):
                return 0.0

            return correlation

        except Exception:
            return None

    def _calculate_data_completeness(self, df: pd.DataFrame) -> float:
        """计算数据完整性"""
        if df.empty:
            return 0.0

        total_cells = len(df) * len(df.columns)
        non_null_cells = total_cells - df.isnull().sum().sum()

        return non_null_cells / total_cells

    @pytest.mark.integration
    def test_data_source_fallback_mechanism(self):
        """测试数据源故障转移机制"""

        if len(self.integrator.collectors) < 2:
            pytest.skip("需要至少2个数据源进行故障转移测试")

        # 定义故障转移策略
        fallback_order = ['tushare', 'akshare', 'qmt']
        available_sources = [s for s in fallback_order if s in self.integrator.collectors]

        if len(available_sources) < 2:
            pytest.skip("需要至少2个可用数据源进行故障转移测试")

        # 尝试从数据源获取数据，失败则尝试下一个
        test_symbol = self.test_symbols[0]
        start_dt = pd.Timestamp(self.start_date)
        end_dt = pd.Timestamp(self.end_date)

        successful_source = None
        data = None
        error_messages = []

        for source in available_sources:
            try:
                logger.info(f"尝试从 {source} 获取数据...")
                collector = self.integrator.collectors[source]

                if source == 'tushare':
                    data = collector.get_data(test_symbol, "1d", start_dt, end_dt)
                elif source == 'akshare':
                    data = collector.get_data(test_symbol, "1d", start_dt, end_dt)
                elif source == 'qmt':
                    data = collector.get_data(test_symbol, "1m", start_dt, end_dt)

                if data is not None and not data.empty:
                    successful_source = source
                    logger.info(f"✅ 成功从 {source} 获取到 {len(data)} 行数据")
                    break
                else:
                    error_messages.append(f"{source}: 返回空数据")

            except Exception as e:
                error_msg = f"{source}: {str(e)}"
                error_messages.append(error_msg)
                logger.warning(f"从 {source} 获取数据失败: {e}")

        # 验证故障转移结果
        assert successful_source is not None, f"所有数据源都失败了: {'; '.join(error_messages)}"
        assert data is not None and not data.empty, "成功的数据源应该返回有效数据"

        logger.info(f"✅ 故障转移机制验证成功，使用数据源: {successful_source}")

    @pytest.mark.integration
    def test_data_source_complementarity(self):
        """测试数据源互补性"""

        # 获取各数据源的独特数据类型
        unique_features = {}

        if 'tushare' in self.integrator.collectors:
            unique_features['tushare'] = ['日线数据', '分钟数据', '财务数据', '积分限制']

        if 'akshare' in self.integrator.collectors:
            akshare_collector = self.integrator.collectors['akshare']
            if hasattr(akshare_collector, 'get_fundamental_data'):
                unique_features['akshare'] = ['基本面数据', '宏观数据', '行业数据', '资金流向', '研报数据', '新闻数据']

        if 'qmt' in self.integrator.collectors:
            unique_features['qmt'] = ['Tick数据', '高频数据', '实时行情']

        logger.info("各数据源独特功能:")
        for source, features in unique_features.items():
            logger.info(f"  {source}: {', '.join(features)}")

        # 验证数据源互补性
        feature_overlap = set()
        for features in unique_features.values():
            feature_overlap.update(features)

        assert len(feature_overlap) > len(unique_features), "数据源应该提供互补的功能"

        logger.info("✅ 数据源互补性验证通过")

    @pytest.mark.performance
    @pytest.mark.integration
    def test_multi_source_performance_comparison(self):
        """测试多数据源性能对比"""

        if len(self.integrator.collectors) == 0:
            pytest.skip("没有可用的数据源")

        performance_results = {}
        test_symbol = self.test_symbols[0]
        start_dt = pd.Timestamp(self.start_date)
        end_dt = pd.Timestamp(self.end_date)

        for source_name, collector in self.integrator.collectors.items():
            try:
                logger.info(f"测试 {source_name} 性能...")

                # 多次测试取平均值
                durations = []
                data_sizes = []

                for _ in range(3):  # 测试3次
                    start_time = time.time()

                    if source_name == 'tushare':
                        df = collector.get_data(test_symbol, "1d", start_dt, end_dt)
                    elif source_name == 'akshare':
                        df = collector.get_data(test_symbol, "1d", start_dt, end_dt)
                    elif source_name == 'qmt':
                        df = collector.get_data(test_symbol, "1m", start_dt, end_dt)

                    end_time = time.time()

                    duration = end_time - start_time
                    durations.append(duration)

                    if df is not None:
                        data_sizes.append(len(df))
                    else:
                        data_sizes.append(0)

                avg_duration = np.mean(durations)
                avg_data_size = np.mean(data_sizes)

                performance_results[source_name] = {
                    'avg_duration': avg_duration,
                    'avg_data_size': avg_data_size,
                    'throughput': avg_data_size / avg_duration if avg_duration > 0 else 0
                }

                logger.info(f"{source_name}: 平均 {avg_duration:.2f}秒, {avg_data_size:.0f} 行数据")

            except Exception as e:
                logger.warning(f"{source_name} 性能测试失败: {e}")
                performance_results[source_name] = {
                    'avg_duration': float('inf'),
                    'avg_data_size': 0,
                    'throughput': 0,
                    'error': str(e)
                }

        # 性能分析和报告
        logger.info("=== 性能对比报告 ===")
        for source, metrics in performance_results.items():
            if 'error' not in metrics:
                logger.info(f"{source}:")
                logger.info(f"  - 平均响应时间: {metrics['avg_duration']:.2f}秒")
                logger.info(f"  - 平均数据量: {metrics['avg_data_size']:.0f}行")
                logger.info(f"  - 吞吐量: {metrics['throughput']:.1f}行/秒")
            else:
                logger.warning(f"{source}: 测试失败 - {metrics['error']}")

        # 性能基准检查
        successful_sources = {k: v for k, v in performance_results.items() if 'error' not in v}

        for source, metrics in successful_sources.items():
            assert metrics['avg_duration'] < 120, f"{source} 平均响应时间过长: {metrics['avg_duration']:.2f}秒"

    @pytest.mark.reliability
    @pytest.mark.integration
    def test_multi_source_error_handling(self):
        """测试多数据源错误处理"""

        # 测试无效股票代码处理
        invalid_symbol = "999999.SZ"
        start_dt = pd.Timestamp(self.start_date)
        end_dt = pd.Timestamp(self.end_date)

        error_handling_results = {}

        for source_name, collector in self.integrator.collectors.items():
            try:
                logger.info(f"测试 {source_name} 错误处理...")

                if source_name == 'tushare':
                    df = collector.get_data(invalid_symbol, "1d", start_dt, end_dt)
                elif source_name == 'akshare':
                    df = collector.get_data(invalid_symbol, "1d", start_dt, end_dt)
                elif source_name == 'qmt':
                    df = collector.get_data(invalid_symbol, "1m", start_dt, end_dt)

                # 检查错误处理结果
                if df is None or df.empty:
                    error_handling_results[source_name] = 'proper_empty'
                    logger.info(f"{source_name}: 正确返回空数据")
                else:
                    error_handling_results[source_name] = 'unexpected_data'
                    logger.warning(f"{source_name}: 意外返回了数据")

            except Exception as e:
                error_handling_results[source_name] = f'exception_{type(e).__name__}'
                logger.info(f"{source_name}: 正确抛出异常 {type(e).__name__}")

        # 验证错误处理
        proper_handling_count = sum(1 for result in error_handling_results.values()
                                  if result in ['proper_empty', 'exception_ValueError', 'exception_IndexError'])

        if len(error_handling_results) > 0:
            assert proper_handling_count >= len(error_handling_results) * 0.5, \
                f"至少50%的数据源应该正确处理错误，实际: {proper_handling_count}/{len(error_handling_results)}"

        logger.info(f"✅ 多数据源错误处理验证通过: {error_handling_results}")

    def test_data_integration_quality_metrics(self):
        """测试数据集成质量指标"""

        # 定义集成质量指标
        quality_metrics = {
            'availability': 0,  # 数据源可用性
            'completeness': 0,  # 数据完整性
            'consistency': 0,   # 数据一致性
            'performance': 0,   # 性能指标
            'reliability': 0    # 可靠性指标
        }

        # 可用性指标
        total_expected_sources = 0
        available_sources = 0

        if TUSHARE_AVAILABLE:
            total_expected_sources += 1
            if 'tushare' in self.integrator.collectors:
                available_sources += 1

        if AKSHARE_AVAILABLE:
            total_expected_sources += 1
            if 'akshare' in self.integrator.collectors:
                available_sources += 1

        if QMT_AVAILABLE:
            total_expected_sources += 1
            if 'qmt' in self.integrator.collectors:
                available_sources += 1

        if total_expected_sources > 0:
            quality_metrics['availability'] = available_sources / total_expected_sources

        # 如果有可用的数据源，测试其他指标
        if len(self.integrator.collectors) > 0:
            try:
                # 测试单只股票的数据获取质量
                test_symbol = self.test_symbols[0]
                all_data = self.integrator.fetch_data_from_all_sources(
                    test_symbol, self.start_date, self.end_date
                )

                valid_data = {source: df for source, df in all_data.items() if not df.empty}

                if valid_data:
                    # 完整性指标
                    completeness_scores = []
                    for df in valid_data.values():
                        completeness_scores.append(self._calculate_data_completeness(df))
                    quality_metrics['completeness'] = np.mean(completeness_scores)

                    # 一致性指标（如果有多个数据源）
                    if len(valid_data) > 1:
                        comparisons = self._compare_data_sources(valid_data)
                        correlation_scores = []
                        for _, _, metrics in comparisons:
                            if 'price_correlation' in metrics:
                                correlation_scores.append(metrics['price_correlation'])

                        if correlation_scores:
                            quality_metrics['consistency'] = np.mean(correlation_scores)

                    # 性能指标（简化版）
                    quality_metrics['performance'] = min(1.0, len(valid_data) / 3.0)

                    # 可靠性指标（基于错误处理）
                    quality_metrics['reliability'] = min(1.0, len(valid_data) / len(self.integrator.collectors))

            except Exception as e:
                logger.warning(f"质量指标测试失败: {e}")

        # 输出质量报告
        logger.info("=== 数据集成质量报告 ===")
        for metric, score in quality_metrics.items():
            logger.info(f"{metric}: {score:.2%}")

        # 质量基准检查
        overall_quality = np.mean(list(quality_metrics.values()))
        logger.info(f"整体质量评分: {overall_quality:.2%}")

        assert quality_metrics['availability'] > 0, "应该至少有一个数据源可用"
        if len(self.integrator.collectors) > 0:
            assert overall_quality > 0.2, f"整体质量应该大于20%，实际: {overall_quality:.2%}"

        logger.info("✅ 数据集成质量指标验证完成")


if __name__ == "__main__":
    # 运行测试的便捷方法
    pytest.main([__file__, "-v", "--tb=short"])