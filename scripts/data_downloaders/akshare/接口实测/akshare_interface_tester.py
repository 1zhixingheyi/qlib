#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AkShare接口实测工具
==================

基于实际调用结果测试AkShare接口的可用性、数据质量和性能表现。
以实际返回数据为判断依据，提供详细的测试报告和使用建议。

特性：
- 实际调用AkShare接口进行测试
- 基于返回数据判断接口可用性
- 全面的数据质量分析
- 性能测试和错误处理
- 详细的测试报告生成

作者: Claude Code AI Assistant
版本: v1.0
创建时间: 2025-12-13
"""

import os
import sys
import json
import time
import traceback
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
import pandas as pd
import numpy as np

# 尝试导入akshare
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
    print(f"✅ AkShare已安装，版本: {getattr(ak, '__version__', 'unknown')}")
except ImportError as e:
    AKSHARE_AVAILABLE = False
    print(f"❌ AkShare未安装: {e}")
    print("请运行: pip install akshare")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('akshare_interface_tester.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class InterfaceTestConfig:
    """接口测试配置"""
    # 测试参数
    timeout: int = 30
    retry_times: int = 2
    request_delay: float = 1.0

    # 测试数据
    test_symbols: Dict[str, List[str]] = None
    test_dates: List[str] = None

    # 输出配置
    output_dir: str = "接口实测/测试结果"
    save_data_samples: bool = True
    max_sample_rows: int = 10

    def __post_init__(self):
        if self.test_symbols is None:
            self.test_symbols = {
                "股票": ["000001", "000002", "600000", "600036"],
                "指数": ["000001", "399001", "000300"],
                "期货": ["cu2401", "al2401"],
                "基金": ["510300", "159919"],
                "美股": ["AAPL", "MSFT"],
                "港股": ["00700", "00941"]
            }

        if self.test_dates is None:
            today = datetime.now()
            self.test_dates = [
                today.strftime("%Y%m%d"),
                (today - timedelta(days=1)).strftime("%Y%m%d"),
                (today - timedelta(days=7)).strftime("%Y%m%d"),
                "20241201", "20241101"
            ]


@dataclass
class TestResult:
    """单个接口测试结果"""
    interface_name: str
    interface_function: str
    status: str  # ✅可用 ⚠️部分可用 ❌不可用 🔄不稳定
    response_time: float  # 响应时间(秒)
    data_shape: Optional[Tuple[int, int]]  # 数据形状
    data_columns: Optional[List[str]]  # 数据列名
    error_message: Optional[str]  # 错误信息
    data_quality_score: Optional[float]  # 数据质量评分(0-100)
    test_parameters: Dict[str, Any]  # 测试参数
    sample_data: Optional[Dict[str, Any]]  # 样本数据
    notes: List[str]  # 备注信息
    timestamp: str  # 测试时间


class AkShareInterfaceTester:
    """AkShare接口测试器"""

    def __init__(self, config: InterfaceTestConfig = None):
        self.config = config or InterfaceTestConfig()
        self.test_results: List[TestResult] = []
        self.start_time = datetime.now()

        # 创建输出目录
        os.makedirs(self.config.output_dir, exist_ok=True)
        os.makedirs(os.path.join(self.config.output_dir, "数据样本"), exist_ok=True)

        # 检查AkShare可用性
        if not AKSHARE_AVAILABLE:
            raise ImportError("AkShare未安装，无法进行测试")

    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _calculate_data_quality_score(self, data: pd.DataFrame) -> float:
        """计算数据质量评分"""
        if data is None or data.empty:
            return 0.0

        score = 0.0

        # 基础分：有数据
        score += 20.0

        # 行数评分
        if len(data) >= 1000:
            score += 20.0
        elif len(data) >= 100:
            score += 15.0
        elif len(data) >= 10:
            score += 10.0

        # 列数评分
        if len(data.columns) >= 10:
            score += 15.0
        elif len(data.columns) >= 5:
            score += 10.0

        # 数据完整性评分
        null_ratio = data.isnull().sum().sum() / (len(data) * len(data.columns))
        completeness_score = max(0, 25 * (1 - null_ratio))
        score += completeness_score

        # 数据类型多样性评分
        numeric_cols = data.select_dtypes(include=[np.number]).shape[1]
        if numeric_cols >= 3:
            score += 10.0
        elif numeric_cols >= 1:
            score += 5.0

        # 时间列评分
        time_cols = sum(1 for col in data.columns if any(
            keyword in col.lower() for keyword in ['date', 'time', '日期', '时间']
        ))
        if time_cols >= 1:
            score += 10.0

        return min(100.0, score)

    def _save_sample_data(self, interface_name: str, data: pd.DataFrame) -> Optional[str]:
        """保存数据样本"""
        if not self.config.save_data_samples or data is None or data.empty:
            return None

        try:
            # 限制样本大小
            sample_data = data.head(self.config.max_sample_rows)

            # 生成文件名
            safe_name = interface_name.replace(":", "_").replace("/", "_")
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{safe_name}_{timestamp}.csv"
            filepath = os.path.join(self.config.output_dir, "数据样本", filename)

            # 保存数据
            sample_data.to_csv(filepath, index=False, encoding='utf-8-sig')

            logger.info(f"📁 数据样本已保存: {filename}")
            return filepath

        except Exception as e:
            logger.warning(f"⚠️ 保存数据样本失败: {e}")
            return None

    def _test_interface(self, interface_name: str, func_name: str,
                       test_cases: List[Dict[str, Any]]) -> TestResult:
        """测试单个接口"""
        logger.info(f"🧪 测试接口: {interface_name}")

        best_result = None
        best_score = -1

        for i, test_case in enumerate(test_cases):
            case_params = test_case.get("params", {})
            case_description = test_case.get("description", f"测试用例{i+1}")

            logger.info(f"   📋 {case_description}: {case_params}")

            start_time = time.time()

            try:
                # 获取函数
                func = getattr(ak, func_name)

                # 执行函数
                result = func(**case_params)
                response_time = time.time() - start_time

                # 处理结果
                if isinstance(result, pd.DataFrame):
                    data_shape = result.shape
                    data_columns = list(result.columns)

                    # 计算数据质量评分
                    quality_score = self._calculate_data_quality_score(result)

                    # 保存数据样本
                    sample_file = self._save_sample_data(interface_name, result)

                    # 生成样本数据摘要
                    sample_data = {
                        "head": result.head(3).to_dict('records') if not result.empty else [],
                        "dtypes": result.dtypes.astype(str).to_dict(),
                        "null_counts": result.isnull().sum().to_dict(),
                        "sample_file": sample_file
                    }

                    # 确定状态
                    if quality_score >= 80:
                        status = "✅可用"
                    elif quality_score >= 50:
                        status = "⚠️部分可用"
                    else:
                        status = "❌不可用"

                    notes = []
                    if quality_score >= 80:
                        notes.append("数据质量优秀，字段完整")
                    if len(result) > 10000:
                        notes.append("数据量大，建议分批处理")
                    if result.empty:
                        notes.append("返回空数据")

                    test_result = TestResult(
                        interface_name=interface_name,
                        interface_function=func_name,
                        status=status,
                        response_time=response_time,
                        data_shape=data_shape,
                        data_columns=data_columns,
                        error_message=None,
                        data_quality_score=quality_score,
                        test_parameters=case_params,
                        sample_data=sample_data,
                        notes=notes,
                        timestamp=self._get_current_timestamp()
                    )

                    # 保留最佳结果
                    if quality_score > best_score:
                        best_result = test_result
                        best_score = quality_score

                    logger.info(f"   ✅ 成功 - 耗时: {response_time:.2f}s, 数据: {data_shape}, 质量: {quality_score:.1f}")

                else:
                    # 非DataFrame结果
                    response_time = time.time() - start_time
                    test_result = TestResult(
                        interface_name=interface_name,
                        interface_function=func_name,
                        status="✅可用",
                        response_time=response_time,
                        data_shape=None,
                        data_columns=None,
                        error_message=None,
                        data_quality_score=50.0,
                        test_parameters=case_params,
                        sample_data={"result": str(result)[:200]},
                        notes=["返回非DataFrame数据"],
                        timestamp=self._get_current_timestamp()
                    )

                    if best_score < 50:
                        best_result = test_result
                        best_score = 50.0

                    logger.info(f"   ✅ 成功 - 耗时: {response_time:.2f}s, 类型: {type(result)}")

            except Exception as e:
                response_time = time.time() - start_time
                error_msg = f"{type(e).__name__}: {str(e)}"

                test_result = TestResult(
                    interface_name=interface_name,
                    interface_function=func_name,
                    status="❌不可用",
                    response_time=response_time,
                    data_shape=None,
                    data_columns=None,
                    error_message=error_msg,
                    data_quality_score=0.0,
                    test_parameters=case_params,
                    sample_data=None,
                    notes=[f"调用失败: {error_msg}"],
                    timestamp=self._get_current_timestamp()
                )

                logger.warning(f"   ❌ 失败 - 耗时: {response_time:.2f}s, 错误: {error_msg}")

                # 如果还没有好的结果，保留这个失败的结果
                if best_result is None:
                    best_result = test_result

            # 请求延迟
            if i < len(test_cases) - 1:
                time.sleep(self.config.request_delay)

        return best_result or TestResult(
            interface_name=interface_name,
            interface_function=func_name,
            status="🔄不稳定",
            response_time=0.0,
            data_shape=None,
            data_columns=None,
            error_message="所有测试用例均失败",
            data_quality_score=0.0,
            test_parameters={},
            sample_data=None,
            notes=["所有测试用例均失败"],
            timestamp=self._get_current_timestamp()
        )

    def run_tests(self, categories: List[str] = None) -> Dict[str, Any]:
        """运行接口测试"""
        if categories is None:
            categories = ["股票数据", "期货数据", "基金数据", "宏观数据", "指数数据"]

        logger.info(f"🚀 开始AkShare接口测试 - 类别: {categories}")

        # 接口测试配置
        interface_configs = [
            # 股票数据接口
            {
                "category": "股票数据",
                "interfaces": [
                    {
                        "name": "A股历史行情数据(东财)",
                        "function": "stock_zh_a_hist",
                        "test_cases": [
                            {
                                "description": "默认参数测试",
                                "params": {"symbol": "000001"}
                            },
                            {
                                "description": "指定日期范围",
                                "params": {"symbol": "000001", "start_date": "20241201", "end_date": "20241210"}
                            },
                            {
                                "description": "前复权数据",
                                "params": {"symbol": "000001", "adjust": "qfq"}
                            }
                        ]
                    },
                    {
                        "name": "A股实时行情数据(东财)",
                        "function": "stock_zh_a_spot_em",
                        "test_cases": [
                            {"description": "获取实时行情", "params": {}}
                        ]
                    },
                    {
                        "name": "A股实时行情数据(新浪)",
                        "function": "stock_zh_a_spot",
                        "test_cases": [
                            {"description": "获取实时行情", "params": {}}
                        ]
                    },
                    {
                        "name": "A股日线数据(新浪)",
                        "function": "stock_zh_a_daily",
                        "test_cases": [
                            {
                                "description": "获取日线数据",
                                "params": {"symbol": "sz000001", "start_date": "20241201", "end_date": "20241210"}
                            }
                        ]
                    },
                    {
                        "name": "分钟级数据",
                        "function": "stock_zh_a_minute",
                        "test_cases": [
                            {
                                "description": "1分钟数据",
                                "params": {"symbol": "sh600000", "period": "1"}
                            },
                            {
                                "description": "5分钟数据",
                                "params": {"symbol": "sh600000", "period": "5"}
                            }
                        ]
                    },
                    {
                        "name": "个股信息查询",
                        "function": "stock_individual_info_em",
                        "test_cases": [
                            {"description": "查询个股信息", "params": {"symbol": "000001"}}
                        ]
                    },
                    {
                        "name": "交易日历",
                        "function": "tool_trade_date_hist_sina",
                        "test_cases": [
                            {"description": "获取交易日历", "params": {}}
                        ]
                    }
                ]
            },

            # 期货数据接口
            {
                "category": "期货数据",
                "interfaces": [
                    {
                        "name": "全球期货实时数据",
                        "function": "futures_global_spot_em",
                        "test_cases": [
                            {"description": "获取全球期货", "params": {}}
                        ]
                    },
                    {
                        "name": "期货日线数据(新浪)",
                        "function": "futures_zh_daily_sina",
                        "test_cases": [
                            {"description": "获取期货日线", "params": {"symbol": "IF0"}}
                        ]
                    },
                    {
                        "name": "期货现货数据",
                        "function": "futures_zh_spot",
                        "test_cases": [
                            {"description": "获取期货现货", "params": {"symbol": "CU"}}
                        ]
                    }
                ]
            },

            # 基金数据接口
            {
                "category": "基金数据",
                "interfaces": [
                    {
                        "name": "ETF实时数据",
                        "function": "fund_etf_spot_em",
                        "test_cases": [
                            {"description": "获取ETF数据", "params": {}}
                        ]
                    },
                    {
                        "name": "基金持仓数据",
                        "function": "fund_portfolio_hold_em",
                        "test_cases": [
                            {"description": "获取基金持仓", "params": {"symbol": "000001"}}
                        ]
                    },
                    {
                        "name": "开放式基金信息",
                        "function": "fund_open_fund_info_em",
                        "test_cases": [
                            {"description": "获取基金信息", "params": {"symbol": "000001"}}
                        ]
                    }
                ]
            },

            # 宏观数据接口
            {
                "category": "宏观数据",
                "interfaces": [
                    {
                        "name": "中国CPI数据",
                        "function": "macro_china_cpi",
                        "test_cases": [
                            {"description": "获取CPI数据", "params": {}}
                        ]
                    },
                    {
                        "name": "中国GDP数据",
                        "function": "macro_china_gdp",
                        "test_cases": [
                            {"description": "获取GDP数据", "params": {}}
                        ]
                    },
                    {
                        "name": "中国M2数据",
                        "function": "macro_china_m2",
                        "test_cases": [
                            {"description": "获取M2数据", "params": {}}
                        ]
                    },
                    {
                        "name": "中国PMI数据",
                        "function": "macro_china_pmi",
                        "test_cases": [
                            {"description": "获取PMI数据", "params": {}}
                        ]
                    },
                    {
                        "name": "中国PPI数据",
                        "function": "macro_china_ppi",
                        "test_cases": [
                            {"description": "获取PPI数据", "params": {}}
                        ]
                    },
                    {
                        "name": "美国申请失业金人数",
                        "function": "macro_us_jobless_claims",
                        "test_cases": [
                            {"description": "获取失业金数据", "params": {}}
                        ]
                    }
                ]
            },

            # 指数数据接口
            {
                "category": "指数数据",
                "interfaces": [
                    {
                        "name": "指数日线数据",
                        "function": "stock_zh_index_daily",
                        "test_cases": [
                            {"description": "获取指数日线", "params": {"symbol": "sh000001"}}
                        ]
                    }
                ]
            }
        ]

        # 执行测试
        total_interfaces = 0
        for config in interface_configs:
            if config["category"] in categories:
                total_interfaces += len(config["interfaces"])

        logger.info(f"📊 总计需要测试 {total_interfaces} 个接口")

        tested_count = 0
        for config in interface_configs:
            if config["category"] not in categories:
                continue

            category_name = config["category"]
            logger.info(f"\n📁 测试类别: {category_name}")

            for interface_config in config["interfaces"]:
                tested_count += 1
                logger.info(f"🔄 [{tested_count}/{total_interfaces}] 开始测试")

                result = self._test_interface(
                    interface_config["name"],
                    interface_config["function"],
                    interface_config["test_cases"]
                )

                self.test_results.append(result)

                # 显示简要结果
                status_icon = result.status.split("]")[0] + "]" if "]" in result.status else result.status
                logger.info(f"   {status_icon} {interface_config['name']}")
                if result.response_time > 0:
                    logger.info(f"   ⏱️  响应时间: {result.response_time:.2f}s")
                if result.data_quality_score is not None:
                    logger.info(f"   📊 数据质量: {result.data_quality_score:.1f}/100")
                if result.error_message:
                    logger.warning(f"   ⚠️ 错误: {result.error_message}")

                # 请求延迟
                time.sleep(self.config.request_delay)

        # 生成测试报告
        report = self.generate_report()

        logger.info(f"✅ 测试完成！共测试 {len(self.test_results)} 个接口")
        return report

    def generate_report(self) -> Dict[str, Any]:
        """生成测试报告"""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()

        # 统计信息
        total_tests = len(self.test_results)
        available_tests = len([r for r in self.test_results if "✅" in r.status])
        partial_tests = len([r for r in self.test_results if "⚠️" in r.status])
        failed_tests = len([r for r in self.test_results if "❌" in r.status])
        unstable_tests = len([r for r in self.test_results if "🔄" in r.status])

        # 按类别统计
        category_stats = {}
        for result in self.test_results:
            # 从接口名称推断类别
            category = "其他"
            if any(keyword in result.interface_name for keyword in ["A股", "股票", "个股"]):
                category = "股票数据"
            elif any(keyword in result.interface_name for keyword in ["期货"]):
                category = "期货数据"
            elif any(keyword in result.interface_name for keyword in ["基金", "ETF"]):
                category = "基金数据"
            elif any(keyword in result.interface_name for keyword in ["CPI", "GDP", "M2", "PMI", "PPI", "失业金"]):
                category = "宏观数据"
            elif any(keyword in result.interface_name for keyword in ["指数"]):
                category = "指数数据"

            if category not in category_stats:
                category_stats[category] = {"total": 0, "available": 0, "partial": 0, "failed": 0}

            category_stats[category]["total"] += 1
            if "✅" in result.status:
                category_stats[category]["available"] += 1
            elif "⚠️" in result.status:
                category_stats[category]["partial"] += 1
            elif "❌" in result.status:
                category_stats[category]["failed"] += 1

        # 性能统计
        response_times = [r.response_time for r in self.test_results if r.response_time > 0]
        avg_response_time = np.mean(response_times) if response_times else 0
        max_response_time = np.max(response_times) if response_times else 0
        min_response_time = np.min(response_times) if response_times else 0

        # 数据质量统计
        quality_scores = [r.data_quality_score for r in self.test_results if r.data_quality_score is not None]
        avg_quality_score = np.mean(quality_scores) if quality_scores else 0

        report = {
            "test_summary": {
                "test_time": self.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "duration_seconds": duration,
                "total_interfaces": total_tests,
                "available_count": available_tests,
                "partial_count": partial_tests,
                "failed_count": failed_tests,
                "unstable_count": unstable_tests,
                "availability_rate": (available_tests + partial_tests) / total_tests * 100 if total_tests > 0 else 0
            },
            "performance_stats": {
                "avg_response_time": avg_response_time,
                "max_response_time": max_response_time,
                "min_response_time": min_response_time
            },
            "quality_stats": {
                "avg_quality_score": avg_quality_score
            },
            "category_stats": category_stats,
            "detailed_results": [asdict(result) for result in self.test_results]
        }

        # 保存报告
        self._save_report(report)

        # 打印摘要
        self._print_summary(report)

        return report

    def _save_report(self, report: Dict[str, Any]):
        """保存测试报告"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(self.config.output_dir, f"akshare_test_report_{timestamp}.json")

        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2, default=str)

            logger.info(f"📄 详细报告已保存: {report_file}")

            # 生成简化的Markdown报告
            markdown_file = report_file.replace('.json', '.md')
            self._save_markdown_report(report, markdown_file)

        except Exception as e:
            logger.error(f"❌ 保存报告失败: {e}")

    def _save_markdown_report(self, report: Dict[str, Any], filepath: str):
        """保存Markdown格式的报告"""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("# AkShare接口测试报告\n\n")

                # 测试摘要
                summary = report["test_summary"]
                f.write("## 📊 测试摘要\n\n")
                f.write(f"- **测试时间**: {summary['test_time']}\n")
                f.write(f"- **测试耗时**: {summary['duration_seconds']:.2f}秒\n")
                f.write(f"- **总接口数**: {summary['total_interfaces']}\n")
                f.write(f"- **可用接口**: {summary['available_count']} ✅\n")
                f.write(f"- **部分可用**: {summary['partial_count']} ⚠️\n")
                f.write(f"- **不可用接口**: {summary['failed_count']} ❌\n")
                f.write(f"- **不稳定接口**: {summary['unstable_count']} 🔄\n")
                f.write(f"- **可用率**: {summary['availability_rate']:.1f}%\n\n")

                # 性能统计
                perf = report["performance_stats"]
                f.write("## ⚡ 性能统计\n\n")
                f.write(f"- **平均响应时间**: {perf['avg_response_time']:.2f}秒\n")
                f.write(f"- **最长响应时间**: {perf['max_response_time']:.2f}秒\n")
                f.write(f"- **最短响应时间**: {perf['min_response_time']:.2f}秒\n\n")

                # 分类统计
                f.write("## 📁 分类统计\n\n")
                category_stats = report["category_stats"]
                f.write("| 类别 | 总数 | 可用 | 部分可用 | 不可用 | 可用率 |\n")
                f.write("|------|------|------|----------|--------|--------|\n")

                for category, stats in category_stats.items():
                    total = stats["total"]
                    available = stats["available"]
                    partial = stats["partial"]
                    failed = stats["failed"]
                    availability = ((available + partial) / total * 100) if total > 0 else 0

                    f.write(f"| {category} | {total} | {available} | {partial} | {failed} | {availability:.1f}% |\n")

                f.write("\n")

                # 详细结果
                f.write("## 🔍 详细测试结果\n\n")

                for result in report["detailed_results"]:
                    f.write(f"### {result['interface_name']}\n\n")
                    f.write(f"- **状态**: {result['status']}\n")
                    f.write(f"- **响应时间**: {result['response_time']:.2f}秒\n")

                    if result['data_shape']:
                        f.write(f"- **数据形状**: {result['data_shape']}\n")

                    if result['data_quality_score'] is not None:
                        f.write(f"- **数据质量**: {result['data_quality_score']:.1f}/100\n")

                    if result['error_message']:
                        f.write(f"- **错误信息**: {result['error_message']}\n")

                    if result['test_parameters']:
                        f.write(f"- **测试参数**: {result['test_parameters']}\n")

                    if result['notes']:
                        f.write(f"- **备注**: {'; '.join(result['notes'])}\n")

                    f.write(f"- **测试时间**: {result['timestamp']}\n\n")

            logger.info(f"📝 Markdown报告已保存: {filepath}")

        except Exception as e:
            logger.error(f"❌ 保存Markdown报告失败: {e}")

    def _print_summary(self, report: Dict[str, Any]):
        """打印测试摘要"""
        summary = report["test_summary"]

        print("\n" + "="*60)
        print("🎯 AkShare接口测试完成")
        print("="*60)
        print(f"📅 测试时间: {summary['test_time']}")
        print(f"⏱️  测试耗时: {summary['duration_seconds']:.2f}秒")
        print(f"📊 总接口数: {summary['total_interfaces']}")
        print()
        print("📈 可用性统计:")
        print(f"   ✅ 可用:     {summary['available_count']:3d} ({summary['available_count']/summary['total_interfaces']*100:.1f}%)")
        print(f"   ⚠️  部分可用: {summary['partial_count']:3d} ({summary['partial_count']/summary['total_interfaces']*100:.1f}%)")
        print(f"   ❌ 不可用:   {summary['failed_count']:3d} ({summary['failed_count']/summary['total_interfaces']*100:.1f}%)")
        print(f"   🔄 不稳定:   {summary['unstable_count']:3d} ({summary['unstable_count']/summary['total_interfaces']*100:.1f}%)")
        print()
        print(f"🎯 总体可用率: {summary['availability_rate']:.1f}%")
        print("="*60)


def main():
    """主函数"""
    print("🧪 AkShare接口实测工具")
    print("="*50)

    if not AKSHARE_AVAILABLE:
        print("❌ 请先安装AkShare: pip install akshare")
        return

    # 创建测试器
    config = InterfaceTestConfig()
    tester = AkShareInterfaceTester(config)

    # 运行测试
    try:
        # 可以指定要测试的类别，默认测试所有类别
        categories = ["股票数据", "期货数据", "基金数据", "宏观数据", "指数数据"]

        print(f"📋 将测试以下类别: {', '.join(categories)}")
        print("开始测试...\n")

        report = tester.run_tests(categories)

        print("\n✅ 测试完成！报告已保存到输出目录。")

    except KeyboardInterrupt:
        print("\n⚠️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")
        logger.error(f"测试错误: {e}", exc_info=True)


if __name__ == "__main__":
    main()