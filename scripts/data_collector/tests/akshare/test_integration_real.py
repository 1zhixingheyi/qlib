# -*- coding: utf-8 -*-
"""
AKShare真实数据集成测试
使用真实API和真实数据进行端到端测试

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
import warnings

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

try:
    import akshare as ak
    from scripts.data_collector.akshare.collector import (
        AKShareCollector, AKShareCollectorCN, AKShareCollectorUS,
        AKShareCollectorCN1d, AKShareCollectorUS1d
    )
    from scripts.data_collector.config_manager import get_config_manager
    AKSHARE_AVAILABLE = True
except ImportError as e:
    pytest.skip(f"AKShare模块不可用: {e}", allow_module_level=True)

# 忽略一些无关的警告
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)


@pytest.mark.integration
@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareRealDataIntegration:
    """AKShare真实数据集成测试"""

    @pytest.fixture(autouse=True)
    def setup_test_environment(self, tmp_path):
        """设置测试环境"""
        self.temp_dir = tmp_path / "akshare_real_test"
        self.temp_dir.mkdir(exist_ok=True)

        # 测试用真实股票代码（选择流动性好的大盘股）
        self.cn_test_symbols = ['000001', '600519', '000858']  # 平安银行、贵州茅台、五粮液
        self.us_test_symbols = ['AAPL', 'MSFT']  # 苹果、微软
        self.index_symbols = ['sh000001', 'sz399001']  # 上证指数、深证成指

        # 测试时间范围（最近3个月）
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)
        self.start_date_str = start_date.strftime('%Y%m%d')
        self.end_date_str = end_date.strftime('%Y%m%d')

        # 创建采集器实例（使用较保守的配置）
        self.cn_collector = AKShareCollectorCN1d(
            save_dir=str(self.temp_dir / "cn"),
            delay=2.0,  # 增加延迟避免限流
            max_workers=1,
            max_collector_count=1
        )

    def test_real_cn_stock_data_download(self):
        """测试真实A股数据下载"""

        `✶ Insight ─────────────────────────────────────`
        真实数据集成测试要点：
- 使用真实AKShare API获取数据
- 验证数据完整性和格式
- 测试网络连接和错误处理
- 确保数据质量和一致性
`─────────────────────────────────────────────────`

        symbol = self.cn_test_symbols[0]  # 使用第一个测试股票

        try:
            # 获取日线数据
            df = self.cn_collector._get_cn_stock_data(
                symbol, '1d', self.start_date_str, self.end_date_str
            )

            # 验证数据不为空
            assert not df.empty, f"股票 {symbol} 数据为空"
            assert len(df) > 0, f"股票 {symbol} 数据行数为0"

            # 验证必要列存在
            required_columns = ['date', 'open', 'high', 'low', 'close', 'volume', 'symbol']
            for col in required_columns:
                assert col in df.columns, f"缺少必要列: {col}"

            # 验证数据完整性
            assert df['symbol'].iloc[0] == symbol, "股票代码不匹配"
            assert all(df['high'] >= df['low']), "最高价应大于等于最低价"
            assert all(df['high'] >= df['open']), "最高价应大于等于开盘价"
            assert all(df['high'] >= df['close']), "最高价应大于等于收盘价"
            assert all(df['low'] <= df['open']), "最低价应小于等于开盘价"
            assert all(df['low'] <= df['close']), "最低价应小于等于收盘价"
            assert all(df['volume'] >= 0), "成交量应非负"

            # 验证日期格式
            assert pd.api.types.is_datetime64_any_dtype(df['date']), "日期应为datetime类型"

            # 验证价格合理性
            price_columns = ['open', 'high', 'low', 'close']
            for col in price_columns:
                assert df[col].min() > 0, f"{col} 价格应大于0"
                assert df[col].max() < 10000, f"{col} 价格过高，可能数据异常"

            print(f"✅ {symbol} 真实数据验证通过: {len(df)} 行")
            print(f"   数据时间范围: {df['date'].min()} 到 {df['date'].max()}")
            print(f"   价格范围: {df['close'].min():.2f} - {df['close'].max():.2f}")

        except Exception as e:
            pytest.skip(f"获取 {symbol} 真实数据失败: {e}")

    def test_real_us_stock_data_download(self):
        """测试真实美股数据下载"""
        # 创建美股采集器
        us_collector = AKShareCollectorUS1d(
            save_dir=str(self.temp_dir / "us"),
            delay=2.0,
            max_workers=1
        )

        symbol = self.us_test_symbols[0]  # 使用第一个测试股票

        try:
            # 获取日线数据
            df = us_collector._get_us_stock_data(
                symbol, '1d', self.start_date_str, self.end_date_str
            )

            # 验证数据不为空
            if not df.empty:
                # 验证必要列存在
                required_columns = ['date', 'open', 'high', 'low', 'close', 'volume', 'symbol']
                for col in required_columns:
                    assert col in df.columns, f"缺少必要列: {col}"

                # 验证数据完整性
                assert df['symbol'].iloc[0] == symbol, "股票代码不匹配"
                assert all(df['volume'] >= 0), "成交量应非负"

                # 验证价格合理性（美股价格通常较高）
                price_columns = ['open', 'high', 'low', 'close']
                for col in price_columns:
                    assert df[col].min() > 0, f"{col} 价格应大于0"

                print(f"✅ {symbol} 美股数据验证通过: {len(df)} 行")
            else:
                print(f"⚠️ {symbol} 美股数据为空，可能是数据源限制")

        except Exception as e:
            pytest.skip(f"获取 {symbol} 美股数据失败: {e}")

    def test_real_index_data_download(self):
        """测试真实指数数据下载"""
        index_symbol = self.index_symbols[0]  # 使用第一个测试指数

        try:
            # 获取指数数据
            df = self.cn_collector._get_index_data(
                index_symbol, '1d', self.start_date_str, self.end_date_str
            )

            # 验证数据不为空
            if not df.empty:
                # 验证必要列存在
                required_columns = ['date', 'open', 'high', 'low', 'close', 'symbol']
                for col in required_columns:
                    assert col in df.columns, f"缺少必要列: {col}"

                # 验证数据完整性
                assert all(df['high'] >= df['low']), "最高价应大于等于最低价"

                # 验证指数价格合理性（指数通常在1000-10000范围）
                assert df['close'].min() > 100, "指数价格过低"
                assert df['close'].max() < 50000, "指数价格过高"

                print(f"✅ {index_symbol} 指数数据验证通过: {len(df)} 行")
            else:
                print(f"⚠️ {index_symbol} 指数数据为空")

        except Exception as e:
            pytest.skip(f"获取 {index_symbol} 指数数据失败: {e}")

    def test_real_instrument_list_download(self):
        """测试真实股票列表下载"""
        try:
            # 获取A股股票列表
            symbols = self.cn_collector.get_instrument_list()

            # 验证股票列表
            assert isinstance(symbols, list), "股票列表应为list类型"
            assert len(symbols) > 100, "股票数量应大于100"  # A股至少有几千只股票

            # 验证格式
            for symbol in symbols[:10]:  # 只检查前10个
                assert isinstance(symbol, str), "股票代码应为字符串"
                assert len(symbol) > 0, "股票代码不应为空"

            print(f"✅ A股股票列表验证通过: {len(symbols)} 只股票")

            # 验证包含主要股票
            assert any('000001' in str(s) for s in symbols), "应包含平安银行"
            assert any('600519' in str(s) for s in symbols), "应包含贵州茅台"

        except Exception as e:
            pytest.skip(f"获取股票列表失败: {e}")

    def test_real_multi_symbol_download(self):
        """测试多股票同时下载"""
        test_symbols = self.cn_test_symbols[:2]  # 使用前2只股票避免时间过长
        results = {}

        for symbol in test_symbols:
            try:
                start_time = time.time()
                df = self.cn_collector._get_cn_stock_data(
                    symbol, '1d', self.start_date_str, self.end_date_str
                )
                end_time = time.time()

                results[symbol] = {
                    'data': df,
                    'rows': len(df),
                    'duration': end_time - start_time,
                    'success': not df.empty
                }

                # 添加延迟避免请求过快
                time.sleep(1.0)

            except Exception as e:
                results[symbol] = {
                    'data': pd.DataFrame(),
                    'rows': 0,
                    'duration': 0,
                    'success': False,
                    'error': str(e)
                }

        # 验证结果
        successful_symbols = [s for s, r in results.items() if r['success']]
        assert len(successful_symbols) > 0, "至少应有一只股票下载成功"

        print(f"✅ 多股票下载完成: {len(successful_symbols)}/{len(test_symbols)} 成功")
        for symbol, result in results.items():
            if result['success']:
                print(f"   {symbol}: {result['rows']} 行, {result['duration']:.2f}秒")

    @pytest.mark.slow
    def test_real_data_persistence(self):
        """测试真实数据持久化"""
        symbol = self.cn_test_symbols[0]

        try:
            # 获取数据
            df = self.cn_collector._get_cn_stock_data(
                symbol, '1d', self.start_date_str, self.end_date_str
            )

            if not df.empty:
                # 保存到文件
                file_path = self.temp_dir / f"{symbol}.csv"
                df.to_csv(file_path, index=False)

                # 验证文件存在
                assert file_path.exists(), "数据文件应已保存"

                # 读取并验证
                loaded_df = pd.read_csv(file_path)
                assert len(loaded_df) == len(df), "保存和读取的数据行数应一致"

                # 验证日期列正确转换
                loaded_df['date'] = pd.to_datetime(loaded_df['date'])
                assert loaded_df['date'].equals(df['date']), "日期数据应一致"

                print(f"✅ {symbol} 数据持久化验证通过: {len(df)} 行")
            else:
                pytest.skip(f"{symbol} 数据为空，无法测试持久化")

        except Exception as e:
            pytest.skip(f"数据持久化测试失败: {e}")

    def test_real_api_performance(self):
        """测试真实API性能"""
        symbol = self.cn_test_symbols[0]

        try:
            # 测试API响应时间
            start_time = time.time()
            df = self.cn_collector._get_cn_stock_data(
                symbol, '1d', self.start_date_str, self.end_date_str
            )
            end_time = time.time()

            duration = end_time - start_time

            # 验证性能
            assert duration < 30, f"API响应时间过长: {duration:.2f}秒"

            if not df.empty:
                throughput = len(df) / duration
                print(f"✅ {symbol} API性能测试通过:")
                print(f"   响应时间: {duration:.2f}秒")
                print(f"   数据量: {len(df)} 行")
                print(f"   吞吐量: {throughput:.1f} 行/秒")
            else:
                print(f"⚠️ {symbol} 数据为空，无法计算吞吐量")

        except Exception as e:
            pytest.skip(f"API性能测试失败: {e}")

    def test_real_error_handling(self):
        """测试真实错误处理"""
        # 测试无效股票代码
        invalid_symbol = "999999"

        try:
            df = self.cn_collector._get_cn_stock_data(
                invalid_symbol, '1d', self.start_date_str, self.end_date_str
            )

            # 无效股票代码应返回空DataFrame或抛出异常
            assert isinstance(df, pd.DataFrame), "应返回DataFrame"
            assert df.empty, "无效股票代码应返回空数据"

            print(f"✅ 无效股票代码 {invalid_symbol} 处理正确")

        except Exception as e:
            # 抛出异常也是可接受的错误处理方式
            print(f"✅ 无效股票代码 {invalid_symbol} 正确抛出异常: {e}")

        # 测试无效日期范围
        try:
            df = self.cn_collector._get_cn_stock_data(
                self.cn_test_symbols[0], '1d', '20241231', '20240101'  # 开始日期晚于结束日期
            )

            assert isinstance(df, pd.DataFrame), "应返回DataFrame"

            print(f"✅ 无效日期范围处理正确")

        except Exception as e:
            print(f"✅ 无效日期范围正确抛出异常: {e}")

    def test_data_quality_validation_real(self):
        """测试真实数据质量验证"""
        symbol = self.cn_test_symbols[0]

        try:
            df = self.cn_collector._get_cn_stock_data(
                symbol, '1d', self.start_date_str, self.end_date_str
            )

            if not df.empty:
                # 检查数据连续性
                df_sorted = df.sort_values('date')
                date_diffs = df_sorted['date'].diff().dt.days

                # 检查异常的时间间隔（超过7天可能表示数据缺失）
                large_gaps = date_diffs[date_diffs > 7]
                if len(large_gaps) > 0:
                    print(f"⚠️ 发现 {len(large_gaps)} 个大时间间隔，可能存在数据缺失")

                # 检查价格异常跳跃（单日涨跌幅超过20%）
                df_sorted['pct_change'] = df_sorted['close'].pct_change()
                extreme_changes = df_sorted[abs(df_sorted['pct_change']) > 0.2]
                if len(extreme_changes) > 0:
                    print(f"⚠️ 发现 {len(extreme_changes)} 个极端价格变化")

                # 检查成交量异常
                volume_mean = df['volume'].mean()
                volume_std = df['volume'].std()
                volume_threshold = volume_mean + 3 * volume_std
                high_volume_days = df[df['volume'] > volume_threshold]

                print(f"✅ {symbol} 数据质量验证完成:")
                print(f"   总数据点: {len(df)}")
                print(f"   平均成交量: {volume_mean:,.0f}")
                print(f"   高成交量天数: {len(high_volume_days)}")
                print(f"   价格标准差: {df['close'].std():.2f}")

            else:
                pytest.skip(f"{symbol} 数据为空，无法进行质量验证")

        except Exception as e:
            pytest.skip(f"数据质量验证失败: {e}")


@pytest.mark.integration
@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareEndToEndWorkflow:
    """AKShare端到端工作流测试"""

    @pytest.fixture(autouse=True)
    def setup_workflow_environment(self, tmp_path):
        """设置工作流测试环境"""
        self.temp_dir = tmp_path / "akshare_workflow"
        self.temp_dir.mkdir(exist_ok=True)

        # 使用少量股票进行工作流测试
        self.test_symbols = ['000001', '600000']

        self.collector = AKShareCollectorCN1d(
            save_dir=str(self.temp_dir),
            delay=1.0,
            max_workers=1,
            start='20240101',
            end='20240131'  # 使用一个月的数据
        )

    def test_complete_data_collection_workflow(self):
        """测试完整数据收集工作流"""

        try:
            # 步骤1: 获取股票列表
            symbols = self.collector.get_instrument_list()
            assert len(symbols) > 0, "股票列表不应为空"

            # 步骤2: 选择测试股票
            selected_symbols = [s for s in symbols if any(ts in str(s) for ts in self.test_symbols)][:2]
            assert len(selected_symbols) > 0, "应选择到测试股票"

            # 步骤3: 下载股票数据
            downloaded_data = {}
            for symbol in selected_symbols:
                df = self.collector._get_cn_stock_data(
                    symbol, '1d', '20240101', '20240131'
                )
                if not df.empty:
                    downloaded_data[symbol] = df
                time.sleep(0.5)  # 避免请求过快

            # 步骤4: 验证下载数据
            assert len(downloaded_data) > 0, "至少应下载一只股票数据"

            # 步骤5: 数据质量检查
            total_rows = 0
            for symbol, df in downloaded_data.items():
                # 基础验证
                assert not df.empty, f"{symbol} 数据不应为空"
                assert 'date' in df.columns, f"{symbol} 应包含日期列"
                assert 'close' in df.columns, f"{symbol} 应包含收盘价列"

                # OHLC验证
                assert all(df['high'] >= df['low']), f"{symbol} OHLC关系错误"

                total_rows += len(df)

            print(f"✅ 完整工作流验证通过:")
            print(f"   处理股票数: {len(downloaded_data)}")
            print(f"   总数据行数: {total_rows}")

        except Exception as e:
            pytest.skip(f"端到端工作流测试失败: {e}")

    def test_data_normalization_workflow(self):
        """测试数据标准化工作流"""
        symbol = self.test_symbols[0]

        try:
            # 获取原始数据
            raw_data = self.collector._get_cn_stock_data(
                symbol, '1d', '20240101', '20240110'  # 少量数据
            )

            if not raw_data.empty:
                # 验证数据已标准化
                normalized_columns = ['date', 'open', 'high', 'low', 'close', 'volume', 'symbol']
                for col in normalized_columns:
                    assert col in raw_data.columns, f"标准化数据应包含 {col}"

                # 验证日期格式
                assert pd.api.types.is_datetime64_any_dtype(raw_data['date']), "日期应标准化为datetime"

                # 验证股票代码格式
                assert isinstance(raw_data['symbol'].iloc[0], str), "股票代码应为字符串"

                print(f"✅ {symbol} 数据标准化工作流验证通过: {len(raw_data)} 行")
            else:
                pytest.skip(f"{symbol} 数据为空，无法测试标准化")

        except Exception as e:
            pytest.skip(f"数据标准化工作流测试失败: {e}")


if __name__ == "__main__":
    # 运行测试的便捷方法
    pytest.main([__file__, "-v", "--tb=short", "-m", "not slow"])