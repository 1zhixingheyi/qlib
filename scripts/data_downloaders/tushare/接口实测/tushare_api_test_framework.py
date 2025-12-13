#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
TuShare API接口实测框架
基于实际返回数据判断API可用性，测试所有调用方式和参数组合

Author: Claude Code Assistant
Date: 2025-12-13
Version: 1.0
"""

import os
import sys
import json
import time
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from loguru import logger
import traceback

# 导入TuShare配置
sys.path.append(str(Path(__file__).parent.parent))
from tushare_config import TushareConfigManager
from tushare_downloader import TushareAPIDefinition

try:
    import tushare as ts
except ImportError:
    print("请安装tushare: pip install tushare")
    sys.exit(1)


@dataclass
class APITestResult:
    """API测试结果"""
    api_name: str
    test_method: str
    parameters: Dict[str, Any]
    success: bool
    error_message: Optional[str] = None
    data_shape: Optional[Tuple[int, int]] = None
    data_columns: Optional[List[str]] = None
    sample_data: Optional[Dict[str, Any]] = None
    points_used: int = 0
    response_time: float = 0.0
    data_quality_score: float = 0.0
    notes: List[str] = None

    def __post_init__(self):
        if self.notes is None:
            self.notes = []


@dataclass
class APITestSummary:
    """API测试总结"""
    api_name: str
    total_tests: int
    successful_tests: int
    failed_tests: int
    best_method: str
    success_rate: float
    avg_response_time: float
    total_points_used: int
    data_quality_issues: List[str]
    recommendations: List[str]
    test_date: str

    def __post_init__(self):
        if not self.test_date:
            self.test_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class TushareAPITester:
    """TuShare API接口测试器"""

    def __init__(self):
        """初始化测试器"""
        self.config_manager = TushareConfigManager()
        self.api_config = self.config_manager.get_api_config()

        # 初始化TuShare客户端
        self.pro = ts.pro_api(self.api_config["token"])

        # 测试结果存储
        self.test_results: List[APITestResult] = []
        self.test_summaries: Dict[str, APITestSummary] = {}

        # 输出目录
        self.output_dir = Path(__file__).parent / "test_results"
        self.output_dir.mkdir(exist_ok=True)

        # 常用测试参数
        self.test_symbols = ["000001.SZ", "600000.SH", "300001.SZ"]
        self.test_dates = {
            "today": datetime.now().strftime("%Y%m%d"),
            "yesterday": (datetime.now() - timedelta(days=1)).strftime("%Y%m%d"),
            "this_month": (datetime.now().replace(day=1)).strftime("%Y%m%d"),
            "last_month": (datetime.now().replace(day=1) - timedelta(days=1)).strftime("%Y%m%d"),
            "this_year": datetime.now().strftime("%Y0101"),
            "recent_week": (datetime.now() - timedelta(days=7)).strftime("%Y%m%d"),
            "recent_month": (datetime.now() - timedelta(days=30)).strftime("%Y%m%d"),
        }

        logger.info(f"TuShare API测试器初始化完成，输出目录: {self.output_dir}")

    def _calculate_data_quality_score(self, df: pd.DataFrame) -> float:
        """计算数据质量评分"""
        if df is None or df.empty:
            return 0.0

        score = 100.0

        # 检查空值比例
        null_ratio = df.isnull().sum().sum() / (df.shape[0] * df.shape[1])
        if null_ratio > 0.1:
            score -= null_ratio * 50  # 空值比例超过10%开始扣分

        # 检查重复数据
        if df.duplicated().sum() > 0:
            score -= 10

        # 检查数据量合理性
        if df.shape[0] < 5:  # 数据太少
            score -= 20
        elif df.shape[0] > 10000:  # 数据太多可能是全量数据
            score -= 5

        # 检查关键字段
        key_fields = ['ts_code', 'trade_date', 'name']
        for field in key_fields:
            if field in df.columns and df[field].isnull().all():
                score -= 15

        return max(0.0, score)

    def _safe_api_call(self, method_name: str, **params) -> Tuple[bool, Any, str, float]:
        """安全调用API"""
        start_time = time.time()

        try:
            # 获取API方法
            api_method = getattr(self.pro, method_name)

            # 调用API
            result = api_method(**params)

            response_time = time.time() - start_time

            # 检查返回结果
            if isinstance(result, pd.DataFrame):
                if result.empty:
                    return True, result, "返回空数据集", response_time
                else:
                    return True, result, "成功", response_time
            else:
                return True, result, "成功", response_time

        except Exception as e:
            response_time = time.time() - start_time
            error_msg = str(e)

            # 分析错误类型
            if "抱歉，您每天最多访问该接口" in error_msg:
                error_msg = f"每日访问次数限制: {error_msg}"
            elif "积分不足" in error_msg:
                error_msg = f"积分不足: {error_msg}"
            elif "请指定正确的接口名" in error_msg:
                error_msg = f"接口名错误: {error_msg}"
            elif "权限不足" in error_msg:
                error_msg = f"权限不足: {error_msg}"
            elif "请求参数不合法" in error_msg:
                error_msg = f"参数错误: {error_msg}"
            else:
                error_msg = f"未知错误: {error_msg}"

            return False, None, error_msg, response_time

    def test_api_with_params(self, api_name: str, test_params: Dict[str, Any], test_method: str = "") -> APITestResult:
        """测试API特定参数组合"""
        api_info = TushareAPIDefinition.get_api_info(api_name)
        method_name = api_info.get("method", api_name)
        points_cost = api_info.get("points", 1)

        if not test_method:
            test_method = f"{method_name}_{len(self.test_results)}"

        logger.info(f"测试API: {api_name}, 方法: {method_name}, 参数: {test_params}")

        # 执行API调用
        success, data, error_msg, response_time = self._safe_api_call(method_name, **test_params)

        # 创建测试结果
        result = APITestResult(
            api_name=api_name,
            test_method=test_method,
            parameters=test_params,
            success=success,
            error_message=error_msg if not success else None,
            response_time=response_time,
            points_used=points_cost if success else 0
        )

        # 分析返回数据
        if success and isinstance(data, pd.DataFrame) and not data.empty:
            result.data_shape = data.shape
            result.data_columns = data.columns.tolist()

            # 获取样本数据（前3行）
            try:
                sample_dict = data.head(3).to_dict('records')
                # 处理NaN值
                for record in sample_dict:
                    for key, value in record.items():
                        if pd.isna(value):
                            record[key] = None
                result.sample_data = sample_dict
            except Exception as e:
                result.notes.append(f"样本数据获取失败: {str(e)}")

            # 计算数据质量评分
            result.data_quality_score = self._calculate_data_quality_score(data)

            # 数据质量检查
            if result.data_quality_score < 60:
                result.notes.append("数据质量较低")
            if data.shape[0] == 0:
                result.notes.append("返回空数据集")
            if data.isnull().sum().sum() > 0:
                null_ratio = data.isnull().sum().sum() / (data.shape[0] * data.shape[1])
                result.notes.append(f"存在空值，比例: {null_ratio:.2%}")

        elif success and data is not None:
            # 非DataFrame类型数据
            result.notes.append(f"返回数据类型: {type(data)}")
            result.data_quality_score = 70.0  # 给一个中等分数

        self.test_results.append(result)

        logger.info(f"API测试完成: {api_name}, 成功: {success}, 响应时间: {response_time:.2f}s")

        return result

    def test_daily_api(self) -> List[APITestResult]:
        """测试日线行情API"""
        results = []

        test_cases = [
            # 基础参数测试
            {"ts_code": "000001.SZ", "trade_date": self.test_dates["recent_week"]},
            {"ts_code": "600000.SH", "trade_date": self.test_dates["recent_week"]},

            # 日期范围测试
            {"ts_code": "000001.SZ", "start_date": self.test_dates["recent_month"], "end_date": self.test_dates["yesterday"]},
            {"ts_code": "600000.SH", "start_date": self.test_dates["this_month"], "end_date": self.test_dates["yesterday"]},

            # 多股票测试
            {"ts_code": "000001.SZ,600000.SH", "trade_date": self.test_dates["recent_week"]},

            # 缺少参数测试（预期失败）
            {},  # 缺少必要参数
            {"ts_code": "000001.SZ"},  # 缺少日期
            {"trade_date": self.test_dates["recent_week"]},  # 缺少股票代码
        ]

        for i, params in enumerate(test_cases):
            result = self.test_api_with_params("daily", params, f"daily_test_{i+1}")
            results.append(result)

            # 添加延迟避免频率限制
            time.sleep(0.5)

        return results

    def test_stock_basic_api(self) -> List[APITestResult]:
        """测试股票基础信息API"""
        results = []

        test_cases = [
            # 基础测试
            {},
            {"list_status": "L"},  # 只获取上市股票
            {"exchange": "SSE"},  # 上交所
            {"exchange": "SZSE"},  # 深交所
            {"market": "主板"},  # 主板
            {"market": "创业板"},  # 创业板
            {"industry": "银行"},  # 银行业
            {"limit": 10},  # 限制返回数量

            # 组合参数
            {"list_status": "L", "exchange": "SSE", "limit": 5},
            {"list_status": "D", "limit": 3},  # 退市股票

            # 错误参数测试
            {"exchange": "INVALID"},  # 无效交易所
            {"list_status": "X"},  # 无效状态
        ]

        for i, params in enumerate(test_cases):
            result = self.test_api_with_params("stock_basic", params, f"stock_basic_test_{i+1}")
            results.append(result)
            time.sleep(0.3)

        return results

    def test_trade_cal_api(self) -> List[APITestResult]:
        """测试交易日历API"""
        results = []

        test_cases = [
            # 基础测试
            {"exchange": "SSE", "start_date": self.test_dates["this_month"], "end_date": self.test_dates["yesterday"]},
            {"exchange": "SZSE", "start_date": self.test_dates["this_month"], "end_date": self.test_dates["yesterday"]},
            {"exchange": "SSE,SZSE", "start_date": self.test_dates["this_month"], "end_date": self.test_dates["yesterday"]},

            # 大范围测试
            {"exchange": "SSE", "start_date": self.test_dates["this_year"], "end_date": self.test_dates["yesterday"]},

            # 特定日期测试
            {"exchange": "SSE", "cal_date": self.test_dates["yesterday"]},

            # 筛选测试
            {"exchange": "SSE", "start_date": self.test_dates["this_month"], "end_date": self.test_dates["yesterday"], "is_open": "1"},
            {"exchange": "SSE", "start_date": self.test_dates["this_month"], "end_date": self.test_dates["yesterday"], "is_open": "0"},

            # 错误参数测试
            {"exchange": "INVALID", "start_date": self.test_dates["this_month"]},
            {"exchange": "SSE"},  # 缺少日期
        ]

        for i, params in enumerate(test_cases):
            result = self.test_api_with_params("trade_cal", params, f"trade_cal_test_{i+1}")
            results.append(result)
            time.sleep(0.3)

        return results

    def test_financial_apis(self) -> List[APITestResult]:
        """测试财务数据API"""
        results = []

        financial_apis = ["income", "balancesheet", "cashflow", "fina_indicator"]

        for api_name in financial_apis:
            test_cases = [
                # 基础测试
                {"ts_code": "000001.SZ", "start_date": "20230101", "end_date": "20231231"},
                {"ts_code": "600000.SH", "start_date": "20230101", "end_date": "20231231"},

                # 单季度测试
                {"ts_code": "000001.SZ", "period": "20231231"},
                {"ts_code": "600000.SH", "period": "20231231"},

                # 多年测试
                {"ts_code": "000001.SZ", "start_date": "20200101", "end_date": "20231231"},

                # 错误参数测试
                {"ts_code": "000001.SZ"},  # 缺少日期
                {"start_date": "20230101", "end_date": "20231231"},  # 缺少股票代码
                {"ts_code": "INVALID", "start_date": "20230101", "end_date": "20231231"},  # 无效股票
            ]

            for i, params in enumerate(test_cases):
                result = self.test_api_with_params(api_name, params, f"{api_name}_test_{i+1}")
                results.append(result)
                time.sleep(0.5)

        return results

    def test_all_apis(self) -> Dict[str, APITestSummary]:
        """测试所有API"""
        logger.info("开始测试所有TuShare API...")

        # 按类别测试API
        api_categories = {
            "行情数据": ["daily", "weekly", "monthly", "daily_basic"],
            "基础信息": ["stock_basic", "trade_cal", "namechange"],
            "财务数据": ["income", "balancesheet", "cashflow", "fina_indicator"],
            "市场参考": ["adj_factor", "stk_limit"],
            "指数数据": ["index_basic", "index_daily"],
            "概念行业": ["concept", "industry"],
        }

        all_summaries = {}

        for category, apis in api_categories.items():
            logger.info(f"测试类别: {category}")

            for api_name in apis:
                try:
                    logger.info(f"开始测试API: {api_name}")

                    # 根据API类型选择测试方法
                    if api_name == "daily":
                        results = self.test_daily_api()
                    elif api_name == "stock_basic":
                        results = self.test_stock_basic_api()
                    elif api_name == "trade_cal":
                        results = self.test_trade_cal_api()
                    elif api_name in ["income", "balancesheet", "cashflow", "fina_indicator"]:
                        results = self.test_financial_apis()
                        # 过滤出当前API的结果
                        results = [r for r in results if r.api_name == api_name]
                    else:
                        # 通用测试方法
                        results = self._test_api_generic(api_name)

                    # 生成测试总结
                    summary = self._generate_test_summary(api_name, results)
                    all_summaries[api_name] = summary

                    logger.info(f"API {api_name} 测试完成: 成功率 {summary.success_rate:.1%}")

                    # 保存单个API的测试结果
                    self._save_api_test_results(api_name, results, summary)

                except Exception as e:
                    logger.error(f"测试API {api_name} 时发生错误: {e}")
                    traceback.print_exc()

        # 保存总体测试报告
        self._save_overall_test_report(all_summaries)

        logger.info("所有API测试完成!")
        return all_summaries

    def _test_api_generic(self, api_name: str) -> List[APITestResult]:
        """通用API测试方法"""
        results = []
        api_info = TushareAPIDefinition.get_api_info(api_name)

        # 基础无参数测试
        results.append(self.test_api_with_params(api_name, {}, "no_params"))

        # 根据API类型添加特定测试
        if "daily" in api_name.lower() or "index" in api_name.lower():
            results.append(self.test_api_with_params(api_name, {
                "ts_code": "000001.SZ" if "index" not in api_name.lower() else "000001.SH",
                "trade_date": self.test_dates["recent_week"]
            }, "with_date"))

        # 常用参数测试
        common_params = {"limit": 5}
        results.append(self.test_api_with_params(api_name, common_params, "limit_5"))

        return results

    def _generate_test_summary(self, api_name: str, results: List[APITestResult]) -> APITestSummary:
        """生成API测试总结"""
        total_tests = len(results)
        successful_tests = sum(1 for r in results if r.success)
        failed_tests = total_tests - successful_tests
        success_rate = successful_tests / total_tests if total_tests > 0 else 0

        # 找出最佳测试方法
        best_method = ""
        best_score = -1
        for result in results:
            if result.success:
                score = result.data_quality_score - result.response_time * 10  # 考虑响应时间
                if score > best_score:
                    best_score = score
                    best_method = result.test_method

        avg_response_time = sum(r.response_time for r in results) / total_tests if total_tests > 0 else 0
        total_points_used = sum(r.points_used for r in results if r.success)

        # 收集数据质量问题和建议
        data_quality_issues = []
        recommendations = []

        if success_rate < 0.5:
            recommendations.append("成功率较低，建议检查API权限或参数")

        for result in results:
            if result.data_quality_score < 60 and result.success:
                data_quality_issues.extend(result.notes)

        if not data_quality_issues:
            data_quality_issues.append("无严重数据质量问题")

        if avg_response_time > 5.0:
            recommendations.append("响应时间较长，建议优化调用策略")

        return APITestSummary(
            api_name=api_name,
            total_tests=total_tests,
            successful_tests=successful_tests,
            failed_tests=failed_tests,
            best_method=best_method,
            success_rate=success_rate,
            avg_response_time=avg_response_time,
            total_points_used=total_points_used,
            data_quality_issues=data_quality_issues,
            recommendations=recommendations
        )

    def _save_api_test_results(self, api_name: str, results: List[APITestResult], summary: APITestSummary):
        """保存单个API的测试结果"""
        api_dir = self.output_dir / api_name
        api_dir.mkdir(exist_ok=True)

        # 保存详细结果
        results_file = api_dir / f"{api_name}_test_results.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump([asdict(r) for r in results], f, ensure_ascii=False, indent=2)

        # 保存测试总结
        summary_file = api_dir / f"{api_name}_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(summary), f, ensure_ascii=False, indent=2)

        # 保存样本数据
        for result in results:
            if result.success and result.sample_data:
                sample_file = api_dir / f"{result.test_method}_sample.json"
                with open(sample_file, 'w', encoding='utf-8') as f:
                    json.dump(result.sample_data, f, ensure_ascii=False, indent=2)

    def _save_overall_test_report(self, summaries: Dict[str, APITestSummary]):
        """保存总体测试报告"""
        overall_file = self.output_dir / "overall_test_report.json"

        # 准备报告数据
        report_data = {
            "test_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_apis_tested": len(summaries),
            "apis": {name: asdict(summary) for name, summary in summaries.items()},
            "summary": {
                "total_tests": sum(s.total_tests for s in summaries.values()),
                "total_successful": sum(s.successful_tests for s in summaries.values()),
                "total_failed": sum(s.failed_tests for s in summaries.values()),
                "overall_success_rate": sum(s.successful_tests for s in summaries.values()) / sum(s.total_tests for s in summaries.values()) if summaries else 0,
                "total_points_used": sum(s.total_points_used for s in summaries.values()),
                "avg_response_time": sum(s.avg_response_time for s in summaries.values()) / len(summaries) if summaries else 0
            }
        }

        with open(overall_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)

        # 生成Markdown报告
        self._generate_markdown_report(report_data)

    def _generate_markdown_report(self, report_data: Dict[str, Any]):
        """生成Markdown格式的测试报告"""
        md_file = self.output_dir / "test_report.md"

        with open(md_file, 'w', encoding='utf-8') as f:
            f.write("# TuShare API接口测试报告\n\n")
            f.write(f"**测试时间**: {report_data['test_date']}\n\n")
            f.write(f"**测试API总数**: {report_data['total_apis_tested']}\n\n")

            summary = report_data['summary']
            f.write("## 总体统计\n\n")
            f.write(f"- **总测试数**: {summary['total_tests']}\n")
            f.write(f"- **成功测试**: {summary['total_successful']}\n")
            f.write(f"- **失败测试**: {summary['total_failed']}\n")
            f.write(f"- **整体成功率**: {summary['overall_success_rate']:.1%}\n")
            f.write(f"- **总积分消耗**: {summary['total_points_used']}\n")
            f.write(f"- **平均响应时间**: {summary['avg_response_time']:.2f}秒\n\n")

            f.write("## 各API详细结果\n\n")

            for api_name, api_summary in report_data['apis'].items():
                f.write(f"### {api_name}\n\n")
                f.write(f"- **测试次数**: {api_summary['total_tests']}\n")
                f.write(f"- **成功次数**: {api_summary['successful_tests']}\n")
                f.write(f"- **失败次数**: {api_summary['failed_tests']}\n")
                f.write(f"- **成功率**: {api_summary['success_rate']:.1%}\n")
                f.write(f"- **积分消耗**: {api_summary['total_points_used']}\n")
                f.write(f"- **平均响应时间**: {api_summary['avg_response_time']:.2f}秒\n")
                f.write(f"- **最佳测试方法**: {api_summary['best_method']}\n")

                if api_summary['recommendations']:
                    f.write("- **建议**:\n")
                    for rec in api_summary['recommendations']:
                        f.write(f"  - {rec}\n")

                f.write("\n")


def main():
    """主函数"""
    print("🧪 TuShare API接口实测工具")
    print("=" * 50)

    try:
        # 创建测试器
        tester = TushareAPITester()

        # 运行测试
        print("📡 开始测试所有API接口...")
        summaries = tester.test_all_apis()

        # 输出结果摘要
        print("\n📊 测试结果摘要")
        print("-" * 30)
        for api_name, summary in summaries.items():
            status = "✅" if summary.success_rate > 0.7 else "⚠️" if summary.success_rate > 0.3 else "❌"
            print(f"{status} {api_name}: {summary.success_rate:.1%} ({summary.successful_tests}/{summary.total_tests})")

        print(f"\n📁 详细测试结果已保存到: {tester.output_dir}")
        print("📄 查看test_report.md获取完整报告")

    except Exception as e:
        print(f"❌ 测试过程中发生错误: {e}")
        traceback.print_exc()


if __name__ == "__main__":
    main()