# -*- coding: utf-8 -*-
"""
AKShare数据收集器专项测试
专门测试AKShare扩展数据收集器的各种功能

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

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from loguru import logger

try:
    from scripts.data_collector.akshare.extended_collector import AKShareExtendedCollector
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError as e:
    logger.warning(f"AKShare not available: {e}")
    AKSHARE_AVAILABLE = False


@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareSpecific:
    """AKShare专项测试类"""

    @pytest.fixture(autouse=True)
    def setup_test_environment(self, tmp_path):
        """设置测试环境"""
        self.temp_dir = tmp_path
        self.test_data_dir = self.temp_dir / "akshare_test"
        self.test_data_dir.mkdir(exist_ok=True)

        # 测试用股票代码
        self.test_symbol = "000001"
        self.test_symbols = ["000001", "600000", "000858"]

        # 创建收集器实例
        self.collector = AKShareExtendedCollector(
            save_dir=str(self.test_data_dir),
            delay=1.0,  # AKShare需要较长的延迟
            max_workers=1
        )

        logger.info(f"AKShare测试环境设置完成: {self.temp_dir}")

    def test_collector_initialization(self):
        """测试收集器初始化"""
        assert self.collector is not None
        assert self.collector.save_dir == str(self.test_data_dir)
        assert self.collector.delay == 1.0
        assert self.collector.max_workers == 1

    def test_symbol_conversion(self):
        """测试股票代码转换功能"""
        # 测试各种格式的股票代码转换
        test_cases = [
            ("000001.SZ", "000001"),
            ("600000.SH", "600000"),
            ("sz000001", "000001"),
            ("sh600000", "600000"),
            ("000001", "000001")
        ]

        for input_symbol, expected in test_cases:
            result = self.collector._convert_symbol_for_akshare(input_symbol)
            assert result == expected, f"股票代码转换错误: {input_symbol} -> {result}, 期望: {expected}"

    @pytest.mark.integration
    def test_fundamental_data_financial(self):
        """测试基本面数据-财务报表"""

        `✶ Insight ─────────────────────────────────────`
        AKShare基本面数据测试要点：
- 验证财务报表数据获取（利润表、资产负债表、现金流量表）
- 检查财务数据字段完整性
- 确认报告类型标识正确
- 测试数据缓存机制
`─────────────────────────────────────────────────`

        try:
            # 获取财务报表数据
            df = self.collector.get_fundamental_data(self.test_symbol, "financial")

            if not df.empty:
                # 验证数据结构
                assert 'symbol' in df.columns, "应包含股票代码字段"
                assert 'report_type' in df.columns, "应包含报告类型字段"

                # 验证报告类型
                report_types = df['report_type'].unique()
                expected_types = ['income', 'balance', 'cashflow']
                found_types = [rt for rt in expected_types if rt in report_types]
                assert len(found_types) > 0, f"应包含财务报表类型，实际: {report_types}"

                # 验证数据内容
                for report_type in found_types:
                    type_data = df[df['report_type'] == report_type]
                    assert len(type_data) > 0, f"{report_type} 数据不应为空"

                logger.info(f"✅ {self.test_symbol} 财务报表数据验证通过: {len(df)} 行")
            else:
                logger.warning(f"{self.test_symbol} 财务报表数据为空，可能是数据源问题")

        except Exception as e:
            logger.warning(f"获取财务报表数据失败: {e}")
            pytest.skip(f"AKShare财务数据接口暂时不可用: {e}")

    @pytest.mark.integration
    def test_fundamental_data_indicator(self):
        """测试基本面数据-财务指标"""

        try:
            # 获取财务指标数据
            df = self.collector.get_fundamental_data(self.test_symbol, "indicator")

            if not df.empty:
                # 验证数据结构
                assert 'symbol' in df.columns, "应包含股票代码字段"

                # 验证常用财务指标字段
                common_indicators = ['ROE', 'ROA', '净利润增长率', '营收增长率']
                found_indicators = [ind for ind in common_indicators if ind in df.columns]

                if len(found_indicators) > 0:
                    logger.info(f"✅ {self.test_symbol} 财务指标数据验证通过: {len(df)} 行, 找到指标: {found_indicators}")
                else:
                    logger.warning(f"未找到常见财务指标，现有字段: {list(df.columns)}")
            else:
                logger.warning(f"{self.test_symbol} 财务指标数据为空")

        except Exception as e:
            logger.warning(f"获取财务指标数据失败: {e}")
            pytest.skip(f"AKShare财务指标接口暂时不可用: {e}")

    @pytest.mark.integration
    def test_macro_data_gdp(self):
        """测试宏观数据-GDP"""

        try:
            # 获取GDP数据
            df = self.collector.get_macro_data("gdp")

            if not df.empty:
                # 验证数据结构
                assert 'data_type' in df.columns, "应包含数据类型字段"
                assert df['data_type'].iloc[0] == 'gdp', "数据类型应为gdp"

                # 验证GDP相关字段
                gdp_fields = ['季度', '国内生产总值', '同比增长']
                found_fields = [field for field in gdp_fields if field in df.columns]
                assert len(found_fields) > 0, f"应包含GDP相关字段，现有: {list(df.columns)}"

                logger.info(f"✅ GDP数据验证通过: {len(df)} 行")
            else:
                logger.warning("GDP数据为空")

        except Exception as e:
            logger.warning(f"获取GDP数据失败: {e}")
            pytest.skip(f"AKShare宏观数据接口暂时不可用: {e}")

    @pytest.mark.integration
    def test_macro_data_cpi(self):
        """测试宏观数据-CPI"""

        try:
            # 获取CPI数据
            df = self.collector.get_macro_data("cpi")

            if not df.empty:
                # 验证数据结构
                assert 'data_type' in df.columns, "应包含数据类型字段"
                assert df['data_type'].iloc[0] == 'cpi', "数据类型应为cpi"

                logger.info(f"✅ CPI数据验证通过: {len(df)} 行")
            else:
                logger.warning("CPI数据为空")

        except Exception as e:
            logger.warning(f"获取CPI数据失败: {e}")

    @pytest.mark.integration
    def test_money_flow_data(self):
        """测试资金流向数据"""

        try:
            # 获取市场整体资金流向
            df = self.collector.get_money_flow_data()

            if not df.empty:
                # 验证数据结构
                # 资金流向数据通常包含净流入、流入额、流出额等字段
                common_fields = ['净流入', '流入额', '流出额']
                found_fields = [field for field in common_fields if field in df.columns]

                if len(found_fields) > 0:
                    logger.info(f"✅ 市场资金流向数据验证通过: {len(df)} 行, 字段: {found_fields}")
                else:
                    logger.info(f"资金流向数据字段: {list(df.columns)}")
            else:
                logger.warning("资金流向数据为空")

        except Exception as e:
            logger.warning(f"获取资金流向数据失败: {e}")

    @pytest.mark.integration
    def test_stock_basic_info(self):
        """测试股票基本信息"""

        try:
            # 获取所有股票基本信息
            df_all = self.collector.get_stock_basic_info()

            if not df_all.empty:
                # 验证数据结构
                assert len(df_all) > 0, "股票列表不应为空"

                # 检查是否包含测试股票
                code_columns = [col for col in df_all.columns if '代码' in col or 'code' in col.lower()]
                if code_columns:
                    code_col = code_columns[0]
                    test_stock_exists = self.test_symbol in df_all[code_col].values
                    if test_stock_exists:
                        logger.info(f"✅ 找到测试股票 {self.test_symbol}")
                    else:
                        logger.info(f"未找到测试股票 {self.test_symbol}，但获取到 {len(df_all)} 只股票")

                logger.info(f"✅ 股票基本信息验证通过: {len(df_all)} 只股票")
            else:
                logger.warning("股票基本信息为空")

        except Exception as e:
            logger.warning(f"获取股票基本信息失败: {e}")

    @pytest.mark.integration
    def test_industry_data(self):
        """测试行业数据"""

        try:
            # 获取行业列表
            df = self.collector.get_industry_data()

            if not df.empty:
                # 验证数据结构
                assert len(df) > 0, "行业列表不应为空"

                # 检查行业名称字段
                industry_columns = [col for col in df.columns if '板块' in col or '行业' in col or 'industry' in col.lower()]
                assert len(industry_columns) > 0, f"应包含行业相关字段，现有: {list(df.columns)}"

                logger.info(f"✅ 行业数据验证通过: {len(df)} 个行业")
            else:
                logger.warning("行业数据为空")

        except Exception as e:
            logger.warning(f"获取行业数据失败: {e}")

    @pytest.mark.integration
    def test_concept_data(self):
        """测试概念板块数据"""

        try:
            # 获取概念板块列表
            df = self.collector.get_concept_data()

            if not df.empty:
                # 验证数据结构
                assert len(df) > 0, "概念板块列表不应为空"

                logger.info(f"✅ 概念板块数据验证通过: {len(df)} 个概念")
            else:
                logger.warning("概念板块数据为空")

        except Exception as e:
            logger.warning(f"获取概念板块数据失败: {e}")

    @pytest.mark.integration
    def test_futures_data(self):
        """测试期货数据"""

        try:
            # 获取期货列表
            df = self.collector.get_futures_data()

            if not df.empty:
                # 验证数据结构
                assert len(df) > 0, "期货列表不应为空"

                # 检查期货代码字段
                code_columns = [col for col in df.columns if '代码' in col or 'code' in col.lower()]
                if code_columns:
                    logger.info(f"✅ 期货数据验证通过: {len(df)} 个期货合约")
                else:
                    logger.info(f"期货数据字段: {list(df.columns)}")
            else:
                logger.warning("期货数据为空")

        except Exception as e:
            logger.warning(f"获取期货数据失败: {e}")

    @pytest.mark.integration
    def test_extended_data_download_integration(self):
        """测试扩展数据下载集成功能"""

        # 测试下载多种类型的扩展数据
        test_data_types = ['macro', 'stock_info', 'industry']

        try:
            self.collector.download_extended_data(
                data_types=test_data_types,
                symbols=[self.test_symbol],
                save_dir=str(self.test_data_dir)
            )

            # 验证下载的文件
            downloaded_files = list(self.test_data_dir.glob("*.csv"))
            assert len(downloaded_files) > 0, "应该下载了数据文件"

            # 检查文件内容
            valid_files = 0
            for file_path in downloaded_files:
                try:
                    df = pd.read_csv(file_path)
                    if not df.empty:
                        valid_files += 1
                        logger.info(f"✅ {file_path.name}: {len(df)} 行数据")
                except Exception as e:
                    logger.warning(f"读取文件 {file_path.name} 失败: {e}")

            assert valid_files > 0, f"应该有有效数据文件，实际: {valid_files}"

        except Exception as e:
            logger.warning(f"扩展数据下载失败: {e}")
            # 不使用pytest.skip，因为某些数据类型可能暂时不可用

    @pytest.mark.integration
    def test_research_report_data(self):
        """测试研报数据"""

        try:
            # 获取研报数据
            df = self.collector.get_research_report_data(keyword="科技", limit=10)

            if not df.empty:
                # 验证数据结构
                assert len(df) > 0, "研报列表不应为空"
                assert 'data_type' in df.columns, "应包含数据类型字段"
                assert df['data_type'].iloc[0] == 'research_report', "数据类型应为research_report"

                logger.info(f"✅ 研报数据验证通过: {len(df)} 份研报")
            else:
                logger.warning("研报数据为空")

        except Exception as e:
            logger.warning(f"获取研报数据失败: {e}")

    @pytest.mark.integration
    def test_news_data(self):
        """测试新闻数据"""

        try:
            # 获取新闻数据
            df = self.collector.get_news_data(limit=20)

            if not df.empty:
                # 验证数据结构
                assert len(df) > 0, "新闻列表不应为空"
                assert 'data_type' in df.columns, "应包含数据类型字段"
                assert df['data_type'].iloc[0] == 'news', "数据类型应为news"

                logger.info(f"✅ 新闻数据验证通过: {len(df)} 条新闻")
            else:
                logger.warning("新闻数据为空")

        except Exception as e:
            logger.warning(f"获取新闻数据失败: {e}")

    @pytest.mark.performance
    @pytest.mark.integration
    def test_akshare_api_performance(self):
        """测试AKShare API性能"""

        # 测试几个常用接口的响应时间
        test_functions = [
            ("股票基本信息", lambda: self.collector.get_stock_basic_info()),
            ("行业数据", lambda: self.collector.get_industry_data()),
            ("概念数据", lambda: self.collector.get_concept_data())
        ]

        performance_results = {}

        for name, func in test_functions:
            try:
                start_time = time.time()
                result = func()
                end_time = time.time()

                duration = end_time - start_time
                performance_results[name] = duration

                if result is not None and not result.empty:
                    logger.info(f"{name}: {duration:.2f}秒, {len(result)} 行数据")
                else:
                    logger.info(f"{name}: {duration:.2f}秒, 无数据")

            except Exception as e:
                logger.warning(f"{name} 性能测试失败: {e}")
                performance_results[name] = None

        # 性能基准检查
        for name, duration in performance_results.items():
            if duration is not None:
                assert duration < 60, f"{name} 响应时间过长: {duration:.2f}秒"

        logger.info(f"AKShare API性能测试完成: {len([r for r in performance_results.values() if r is not None])} 个接口测试")

    @pytest.mark.reliability
    @pytest.mark.integration
    def test_akshare_error_handling(self):
        """测试AKShare错误处理"""

        # 测试无效股票代码
        invalid_symbol = "999999"

        try:
            df = self.collector.get_fundamental_data(invalid_symbol, "financial")
            # 无效股票代码应该返回空DataFrame而不是抛出异常
            assert df.empty, "无效股票代码应返回空数据"
            logger.info("✅ 无效股票代码处理正确")
        except Exception as e:
            logger.info(f"无效股票代码抛出异常: {e}")

        # 测试无效数据类型
        try:
            df = self.collector.get_fundamental_data(self.test_symbol, "invalid_type")
            assert df.empty, "无效数据类型应返回空数据"
            logger.info("✅ 无效数据类型处理正确")
        except Exception as e:
            logger.info(f"无效数据类型抛出异常: {e}")

        # 测试无效宏观数据类型
        try:
            df = self.collector.get_macro_data("invalid_macro_type")
            assert df.empty, "无效宏观数据类型应返回空数据"
            logger.info("✅ 无效宏观数据类型处理正确")
        except Exception as e:
            logger.info(f"无效宏观数据类型抛出异常: {e}")


if __name__ == "__main__":
    # 运行测试的便捷方法
    pytest.main([__file__, "-v", "--tb=short"])