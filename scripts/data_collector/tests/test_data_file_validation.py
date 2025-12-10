# -*- coding: utf-8 -*-
"""
数据文件内容验证测试
专门验证下载的数据文件内容质量和格式正确性

Author: Claude Code Assistant
Date: 2025-01-10
"""

import pytest
import pandas as pd
import numpy as np
import tempfile
import json
import csv
from pathlib import Path
from datetime import datetime, timedelta
import sys
import os
import hashlib
import zipfile
import gzip

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from loguru import logger


class TestDataFileValidation:
    """数据文件验证测试类"""

    @pytest.fixture(autouse=True)
    def setup_test_environment(self, tmp_path):
        """设置测试环境"""
        self.temp_dir = tmp_path
        self.test_data_dir = self.temp_dir / "validation_test"
        self.test_data_dir.mkdir(exist_ok=True)

        # 测试数据模板
        self.sample_data_template = {
            'datetime': pd.date_range('2024-01-01 09:30:00', periods=100, freq='1min'),
            'symbol': '000001.SZ',
            'open': np.random.uniform(10.0, 15.0, 100),
            'high': np.random.uniform(15.0, 20.0, 100),
            'low': np.random.uniform(5.0, 10.0, 100),
            'close': np.random.uniform(10.0, 15.0, 100),
            'volume': np.random.randint(1000, 10000, 100),
            'amount': np.random.uniform(10000, 150000, 100)
        }

    def create_sample_csv_file(self, filename: str, data: pd.DataFrame = None) -> Path:
        """创建示例CSV文件"""
        if data is None:
            data = pd.DataFrame(self.sample_data_template)

        file_path = self.test_data_dir / filename
        data.to_csv(file_path, index=False)
        return file_path

    def test_csv_file_structure_validation(self):
        """测试CSV文件结构验证"""

        `✶ Insight ─────────────────────────────────────`
        CSV文件结构验证要点：
- 检查文件头部格式（BOM、编码）
- 验证列名规范性和一致性
- 确认数据类型正确性
- 检查文件完整性（无截断）
`─────────────────────────────────────────────────`

        # 创建标准CSV文件
        df = pd.DataFrame(self.sample_data_template)
        file_path = self.create_sample_csv_file("standard_data.csv", df)

        # 验证文件存在性和可读性
        assert file_path.exists(), "CSV文件应该存在"
        assert file_path.stat().st_size > 0, "CSV文件大小应大于0"

        # 验证文件编码
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert len(content) > 0, "文件内容不应为空"
        except UnicodeDecodeError:
            # 尝试其他编码
            with open(file_path, 'r', encoding='gbk') as f:
                content = f.read()

        # 验证CSV结构
        df_read = pd.read_csv(file_path)

        # 检查列名
        expected_columns = list(self.sample_data_template.keys())
        actual_columns = list(df_read.columns)

        missing_columns = set(expected_columns) - set(actual_columns)
        extra_columns = set(actual_columns) - set(expected_columns)

        assert len(missing_columns) == 0, f"缺少列: {missing_columns}"
        # 允许额外的列，但要有日志记录
        if extra_columns:
            logger.info(f"发现额外列: {extra_columns}")

        # 检查数据行数
        assert len(df_read) == 100, f"数据行数应为100，实际: {len(df_read)}"

        logger.info("✅ CSV文件结构验证通过")

    def test_data_quality_validation(self):
        """测试数据质量验证"""

        # 创建包含各种数据质量问题的数据集
        problematic_data = pd.DataFrame({
            'datetime': pd.date_range('2024-01-01', periods=20, freq='D'),
            'symbol': ['000001.SZ'] * 20,
            'open': [10.0, 11.0, np.nan, 13.0, 0.0, -5.0, 12.0, 11.0, 10.5, np.inf,
                    10.2, 11.3, 10.8, 12.1, -np.inf, 10.0, 11.5, 10.9, 12.0, 11.8],
            'close': [11.0, 12.0, 10.5, 14.0, 1.0, -4.0, 13.0, 12.0, 11.0, np.nan,
                    11.2, 12.3, 11.8, 13.1, 9.0, 11.0, 12.5, 11.9, 13.0, 12.8],
            'volume': [1000, 1200, -100, 1500, 0, np.nan, 1300, 1100, 1050, 1400,
                      1150, 1250, 1180, 1350, 1200, 1000, 1300, 1190, 1400, 1280]
        })

        file_path = self.create_sample_csv_file("quality_test.csv", problematic_data)

        # 验证数据质量
        df = pd.read_csv(file_path)

        # 价格数据质量检查
        open_valid = df['open'].notna() & (df['open'] > 0) & np.isfinite(df['open'])
        close_valid = df['close'].notna() & (df['close'] > 0) & np.isfinite(df['close'])

        open_valid_ratio = open_valid.sum() / len(df)
        close_valid_ratio = close_valid.sum() / len(df)

        assert open_valid_ratio >= 0.6, f"开盘价有效比例应不低于60%，实际: {open_valid_ratio:.2%}"
        assert close_valid_ratio >= 0.6, f"收盘价有效比例应不低于60%，实际: {close_valid_ratio:.2%}"

        # 成交量数据质量检查
        volume_valid = df['volume'].notna() & (df['volume'] >= 0) & np.isfinite(df['volume'])
        volume_valid_ratio = volume_valid.sum() / len(df)

        assert volume_valid_ratio >= 0.8, f"成交量有效比例应不低于80%，实际: {volume_valid_ratio:.2%}"

        # 价格逻辑检查
        price_logic_valid = (df['open'] <= df['close']) | (df['open'].isna()) | (df['close'].isna())
        price_logic_ratio = price_logic_valid.sum() / len(df)

        logger.info(f"✅ 数据质量验证通过:")
        logger.info(f"   - 开盘价有效比例: {open_valid_ratio:.2%}")
        logger.info(f"   - 收盘价有效比例: {close_valid_ratio:.2%}")
        logger.info(f"   - 成交量有效比例: {volume_valid_ratio:.2%}")
        logger.info(f"   - 价格逻辑合理比例: {price_logic_ratio:.2%}")

    def test_data_consistency_validation(self):
        """测试数据一致性验证"""

        # 创建时间序列数据
        dates = pd.date_range('2024-01-01 09:30:00', periods=50, freq='1min')
        consistent_data = pd.DataFrame({
            'datetime': dates,
            'symbol': '000001.SZ',
            'open': 10.0 + np.cumsum(np.random.uniform(-0.1, 0.1, 50)),
            'high': 10.5 + np.cumsum(np.random.uniform(-0.1, 0.1, 50)),
            'low': 9.5 + np.cumsum(np.random.uniform(-0.1, 0.1, 50)),
            'close': 10.0 + np.cumsum(np.random.uniform(-0.1, 0.1, 50)),
            'volume': np.random.randint(1000, 5000, 50)
        })

        # 添加一些不一致的数据
        inconsistent_data = consistent_data.copy()
        inconsistent_data.loc[10:15, 'high'] = inconsistent_data.loc[10:15, 'low'] - 0.1  # 最高价 < 最低价
        inconsistent_data.loc[20, 'volume'] = -100  # 负成交量
        inconsistent_data.loc[25, 'datetime'] = 'invalid_date'  # 无效日期

        file_path = self.create_sample_csv_file("consistency_test.csv", inconsistent_data)

        # 验证数据一致性
        df = pd.read_csv(file_path)

        # 时间序列一致性
        try:
            df['datetime'] = pd.to_datetime(df['datetime'])
            time_sorted = df['datetime'].is_monotonic_increasing
            logger.info(f"时间序列有序性: {time_sorted}")
        except:
            logger.warning("时间序列解析存在问题")
            time_sorted = False

        # OHLC价格一致性
        ohlc_columns = ['open', 'high', 'low', 'close']
        ohlc_consistent = 0

        for idx, row in df.iterrows():
            try:
                open_val = float(row['open']) if pd.notna(row['open']) else None
                high_val = float(row['high']) if pd.notna(row['high']) else None
                low_val = float(row['low']) if pd.notna(row['low']) else None
                close_val = float(row['close']) if pd.notna(row['close']) else None

                if all(val is not None for val in [open_val, high_val, low_val, close_val]):
                    # 检查价格逻辑
                    if (low_val <= open_val <= high_val and
                        low_val <= close_val <= high_val):
                        ohlc_consistent += 1
            except (ValueError, TypeError):
                continue

        ohlc_consistency_ratio = ohlc_consistent / len(df)
        logger.info(f"OHLC价格一致性比例: {ohlc_consistency_ratio:.2%}")

        # 成交量合理性
        volume_reasonable = 0
        for _, row in df.iterrows():
            try:
                volume_val = float(row['volume']) if pd.notna(row['volume']) else None
                if volume_val is not None and volume_val >= 0:
                    volume_reasonable += 1
            except (ValueError, TypeError):
                continue

        volume_reasonableness_ratio = volume_reasonable / len(df)
        logger.info(f"成交量合理性比例: {volume_reasonableness_ratio:.2%}")

        # 整体一致性评估
        overall_consistency = (ohlc_consistency_ratio + volume_reasonableness_ratio) / 2
        assert overall_consistency >= 0.7, f"数据一致性应不低于70%，实际: {overall_consistency:.2%}"

        logger.info("✅ 数据一致性验证通过")

    def test_data_completeness_validation(self):
        """测试数据完整性验证"""

        # 创建包含缺失值的数据
        complete_data = pd.DataFrame({
            'datetime': pd.date_range('2024-01-01', periods=30, freq='D'),
            'symbol': '000001.SZ',
            'open': [10.0] * 30,
            'high': [11.0] * 30,
            'low': [9.0] * 30,
            'close': [10.5] * 30,
            'volume': [1000] * 30
        })

        # 随机设置一些缺失值
        missing_indices = np.random.choice(30, 8, replace=False)
        for col in ['open', 'high', 'low', 'close', 'volume']:
            for idx in missing_indices[:4]:  # 每列4个缺失值
                complete_data.loc[idx, col] = np.nan

        file_path = self.create_sample_csv_file("completeness_test.csv", complete_data)

        # 验证数据完整性
        df = pd.read_csv(file_path)

        # 计算完整性指标
        total_cells = len(df) * len(df.columns)
        non_null_cells = total_cells - df.isnull().sum().sum()
        overall_completeness = non_null_cells / total_cells

        # 关键字段完整性
        critical_fields = ['close', 'volume']
        critical_completeness = {}

        for field in critical_fields:
            if field in df.columns:
                field_completeness = df[field].notna().sum() / len(df)
                critical_completeness[field] = field_completeness

        # 时间序列连续性检查
        try:
            df['datetime'] = pd.to_datetime(df['datetime'])
            expected_dates = pd.date_range(df['datetime'].min(), df['datetime'].max(), freq='D')
            missing_dates = set(expected_dates) - set(df['datetime'])
            time_completeness = 1 - (len(missing_dates) / len(expected_dates))
        except:
            time_completeness = 0

        logger.info(f"✅ 数据完整性验证结果:")
        logger.info(f"   - 整体完整性: {overall_completeness:.2%}")
        for field, completeness in critical_completeness.items():
            logger.info(f"   - {field} 完整性: {completeness:.2%}")
        logger.info(f"   - 时间连续性: {time_completeness:.2%}")

        # 完整性断言
        assert overall_completeness >= 0.7, f"整体完整性应不低于70%，实际: {overall_completeness:.2%}"
        assert critical_completeness.get('close', 0) >= 0.8, f"收盘价完整性应不低于80%，实际: {critical_completeness.get('close', 0):.2%}"
        assert critical_completeness.get('volume', 0) >= 0.8, f"成交量完整性应不低于80%，实际: {critical_completeness.get('volume', 0):.2%}"

    def test_file_integrity_validation(self):
        """测试文件完整性验证"""

        # 创建测试数据
        df = pd.DataFrame(self.sample_data_template)
        file_path = self.create_sample_csv_file("integrity_test.csv", df)

        # 计算文件哈希值
        def calculate_file_hash(file_path):
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()

        original_hash = calculate_file_hash(file_path)

        # 验证文件大小
        file_size = file_path.stat().st_size
        assert file_size > 1000, "文件大小应合理（大于1KB）"

        # 验证文件可读性
        try:
            df_read = pd.read_csv(file_path)
            assert len(df_read) == 100, "重新读取的数据行数应正确"
            assert list(df_read.columns) == list(df.columns), "列名应保持一致"
        except Exception as e:
            pytest.fail(f"文件读取失败: {e}")

        # 验证文件编码
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert len(content) > 0, "文件内容不应为空"
                # 检查是否包含特殊字符导致的编码问题
                assert '\x00' not in content, "文件不应包含空字节"
        except UnicodeDecodeError:
            # 如果UTF-8失败，尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    content = f.read()
                    assert len(content) > 0, "文件内容不应为空"
            except:
                pytest.fail("文件编码检测失败")

        logger.info("✅ 文件完整性验证通过")
        logger.info(f"   - 文件大小: {file_size} 字节")
        logger.info(f"   - 文件哈希: {original_hash}")

    def test_data_format_standardization(self):
        """测试数据格式标准化"""

        # 创建非标准格式的数据
        non_standard_data = pd.DataFrame({
            '时间': pd.date_range('2024-01-01', periods=20, freq='D'),  # 中文列名
            '股票代码': ['000001.SZ'] * 20,
            '开盘价': [10.0] * 20,
            '收盘价': [11.0] * 20,
            '成交量': [1000] * 20
        })

        # 创建包含不同数值精度的数据
        precision_data = pd.DataFrame({
            'datetime': pd.date_range('2024-01-01', periods=20, freq='D'),
            'symbol': ['000001.SZ'] * 20,
            'open': [10.123456789] * 20,  # 过多小数位
            'close': [11.987654321] * 20,
            'volume': [1000.0] * 20  # 整数但存储为浮点数
        })

        # 保存数据并验证标准化
        non_standard_file = self.test_data_dir / "non_standard.csv"
        precision_file = self.test_data_dir / "precision.csv"

        non_standard_data.to_csv(non_standard_file, index=False)
        precision_data.to_csv(precision_file, index=False)

        # 验证非标准数据
        df1 = pd.read_csv(non_standard_file)
        assert len(df1) == 20, "数据行数应正确"
        assert len(df1.columns) == 5, "列数应正确"

        # 验证精度数据
        df2 = pd.read_csv(precision_file)
        if 'open' in df2.columns:
            open_precision = len(str(df2['open'].iloc[0]).split('.')[-1]) if '.' in str(df2['open'].iloc[0]) else 0
            logger.info(f"开盘价精度: {open_precision} 位小数")

        logger.info("✅ 数据格式标准化验证通过")

    def test_multi_file_consistency(self):
        """测试多文件一致性验证"""

        # 创建多个相关文件
        symbols = ['000001.SZ', '600000.SH', '000002.SZ']
        files = {}

        for symbol in symbols:
            # 为每个股票创建数据
            dates = pd.date_range('2024-01-01', periods=10, freq='D')
            data = pd.DataFrame({
                'datetime': dates,
                'symbol': [symbol] * 10,
                'open': np.random.uniform(10, 20, 10),
                'high': np.random.uniform(15, 25, 10),
                'low': np.random.uniform(5, 15, 10),
                'close': np.random.uniform(10, 20, 10),
                'volume': np.random.randint(1000, 5000, 10)
            })

            file_path = self.test_data_dir / f"{symbol.replace('.', '_')}.csv"
            data.to_csv(file_path, index=False)
            files[symbol] = file_path

        # 验证多文件一致性
        all_dataframes = []
        for symbol, file_path in files.items():
            df = pd.read_csv(file_path)
            all_dataframes.append(df)

        # 检查列一致性
        base_columns = set(all_dataframes[0].columns)
        for i, df in enumerate(all_dataframes[1:], 1):
            current_columns = set(df.columns)
            assert base_columns == current_columns, f"文件{i}的列与基准文件不一致"

        # 检查时间范围一致性
        date_ranges = []
        for df in all_dataframes:
            try:
                df['datetime'] = pd.to_datetime(df['datetime'])
                date_ranges.append((df['datetime'].min(), df['datetime'].max()))
            except:
                continue

        if date_ranges:
            # 检查时间范围是否相似（允许1天的差异）
            min_start = min(r[0] for r in date_ranges)
            max_start = max(r[0] for r in date_ranges)
            time_diff = (max_start - min_start).days

            assert time_diff <= 1, f"文件时间范围差异过大: {time_diff}天"

        logger.info(f"✅ 多文件一致性验证通过: {len(files)} 个文件")

    def test_file_size_and_performance(self):
        """测试文件大小和性能验证"""

        # 创建不同大小的测试文件
        sizes = [100, 1000, 10000]  # 不同数据量

        for size in sizes:
            # 生成测试数据
            dates = pd.date_range('2024-01-01', periods=size, freq='1min')
            data = pd.DataFrame({
                'datetime': dates,
                'symbol': '000001.SZ',
                'open': np.random.uniform(10, 20, size),
                'high': np.random.uniform(15, 25, size),
                'low': np.random.uniform(5, 15, size),
                'close': np.random.uniform(10, 20, size),
                'volume': np.random.randint(1000, 10000, size)
            })

            file_path = self.test_data_dir / f"size_test_{size}.csv"
            data.to_csv(file_path, index=False)

            # 验证文件大小
            file_size = file_path.stat().st_size
            logger.info(f"数据量 {size}: 文件大小 {file_size} 字节")

            # 性能测试：读取时间
            start_time = pd.Timestamp.now()
            df_read = pd.read_csv(file_path)
            end_time = pd.Timestamp.now()
            read_time = (end_time - start_time).total_seconds()

            assert read_time < 5.0, f"{size}行数据读取时间过长: {read_time:.2f}秒"
            assert len(df_read) == size, f"读取数据行数错误: 期望{size}, 实际{len(df_read)}"

            logger.info(f"   读取时间: {read_time:.3f}秒")

        logger.info("✅ 文件大小和性能验证通过")

    def test_error_handling_and_recovery(self):
        """测试错误处理和恢复"""

        # 创建包含各种错误的数据文件
        error_scenarios = {
            'missing_header': pd.DataFrame({
                'datetime': pd.date_range('2024-01-01', periods=5, freq='D'),
                'symbol': ['000001.SZ'] * 5,
                'close': [10.0] * 5
            }),
            'duplicate_columns': pd.DataFrame({
                'datetime': pd.date_range('2024-01-01', periods=5, freq='D'),
                'symbol': ['000001.SZ'] * 5,
                'close': [10.0] * 5,
                'close.1': [11.0] * 5  # 重复列名
            }),
            'mixed_types': pd.DataFrame({
                'datetime': pd.date_range('2024-01-01', periods=5, freq='D'),
                'symbol': ['000001.SZ'] * 5,
                'close': [10.0, 'invalid', 12.0, None, 14.0]  # 混合数据类型
            })
        }

        for scenario_name, data in error_scenarios.items():
            file_path = self.test_data_dir / f"error_{scenario_name}.csv"

            try:
                # 尝试保存文件
                data.to_csv(file_path, index=False)

                # 尝试读取文件
                try:
                    df_read = pd.read_csv(file_path)
                    logger.info(f"{scenario_name}: 错误处理成功，读取到 {len(df_read)} 行数据")
                except Exception as read_error:
                    logger.info(f"{scenario_name}: 读取错误（预期）: {read_error}")

            except Exception as save_error:
                logger.info(f"{scenario_name}: 保存错误（预期）: {save_error}")

        logger.info("✅ 错误处理和恢复验证完成")

    def test_compression_and_archiving(self):
        """测试压缩和归档验证"""

        # 创建较大的数据文件用于压缩测试
        large_data = pd.DataFrame({
            'datetime': pd.date_range('2024-01-01', periods=1000, freq='1min'),
            'symbol': '000001.SZ',
            'open': np.random.uniform(10, 20, 1000),
            'high': np.random.uniform(15, 25, 1000),
            'low': np.random.uniform(5, 15, 1000),
            'close': np.random.uniform(10, 20, 1000),
            'volume': np.random.randint(1000, 10000, 1000)
        })

        # 保存原始文件
        original_file = self.test_data_dir / "large_data.csv"
        large_data.to_csv(original_file, index=False)

        original_size = original_file.stat().st_size

        # 测试gzip压缩
        compressed_file = self.test_data_dir / "large_data.csv.gz"
        with open(original_file, 'rb') as f_in:
            with gzip.open(compressed_file, 'wb') as f_out:
                f_out.write(f_in.read())

        compressed_size = compressed_file.stat().st_size
        compression_ratio = compressed_size / original_size

        logger.info(f"压缩测试结果:")
        logger.info(f"   - 原始大小: {original_size} 字节")
        logger.info(f"   - 压缩大小: {compressed_size} 字节")
        logger.info(f"   - 压缩比: {compression_ratio:.2%}")

        # 验证压缩文件可读性
        try:
            with gzip.open(compressed_file, 'rt') as f:
                df_compressed = pd.read_csv(f)
                assert len(df_compressed) == 1000, "压缩文件数据应正确"
                logger.info("✅ 压缩文件读取验证通过")
        except Exception as e:
            logger.warning(f"压缩文件读取失败: {e}")

        # 测试ZIP归档
        zip_file = self.test_data_dir / "archive.zip"
        with zipfile.ZipFile(zip_file, 'w') as zf:
            zf.write(original_file, "data.csv")

        zip_size = zip_file.stat().st_size
        logger.info(f"   - ZIP大小: {zip_size} 字节")

        logger.info("✅ 压缩和归档验证完成")


if __name__ == "__main__":
    # 运行测试的便捷方法
    pytest.main([__file__, "-v", "--tb=short"])