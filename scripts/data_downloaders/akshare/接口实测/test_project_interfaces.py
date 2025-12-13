#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AkShare项目配置接口专项测试
==========================

针对项目中实际配置的AkShare接口进行实测，以实际返回数据为判断依据。
重点测试下载器中使用的核心接口，验证其在当前环境下的可用性。

测试重点：
1. 验证下载器中实际使用的接口
2. 测试不同参数组合的效果
3. 分析返回数据的结构和质量
4. 记录接口的稳定性和性能

作者: Claude Code AI Assistant
版本: v1.0
创建时间: 2025-12-13
"""

import os
import sys
import json
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np

# 导入akshare
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError as e:
    AKSHARE_AVAILABLE = False
    print(f"❌ AkShare未安装: {e}")

# 配置日志
log_file = os.path.join("接口实测", "测试日志", f"project_interface_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
os.makedirs(os.path.dirname(log_file), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ProjectInterfaceTester:
    """项目接口测试器"""

    def __init__(self):
        self.results = []
        self.start_time = datetime.now()
        self.output_dir = os.path.join("接口实测", "测试结果")
        os.makedirs(self.output_dir, exist_ok=True)

        if not AKSHARE_AVAILABLE:
            raise ImportError("AkShare未安装，无法进行测试")

    def test_interface_with_details(self, name: str, func_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """详细测试单个接口"""
        logger.info(f"🧪 测试: {name}")
        logger.info(f"   参数: {params}")

        start_time = time.time()

        try:
            # 获取函数
            func = getattr(ak, func_name)

            # 执行函数
            result = func(**params)
            execution_time = time.time() - start_time

            # 分析结果
            analysis = self._analyze_result(result)

            # 生成测试记录
            test_record = {
                "interface_name": name,
                "function_name": func_name,
                "parameters": params,
                "status": "✅可用" if analysis["success"] else "❌不可用",
                "execution_time": execution_time,
                "analysis": analysis,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            # 记录成功信息
            if analysis["success"]:
                logger.info(f"   ✅ 成功 - 耗时: {execution_time:.2f}s")
                if analysis["data_type"] == "DataFrame":
                    logger.info(f"   📊 数据: {analysis['shape']}")
                    logger.info(f"   📋 字段: {', '.join(analysis['columns'][:5])}{'...' if len(analysis['columns']) > 5 else ''}")
                else:
                    logger.info(f"   📊 类型: {analysis['data_type']}")
            else:
                logger.warning(f"   ❌ 失败 - {analysis['error']}")

            self.results.append(test_record)
            return test_record

        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"{type(e).__name__}: {str(e)}"

            test_record = {
                "interface_name": name,
                "function_name": func_name,
                "parameters": params,
                "status": "❌不可用",
                "execution_time": execution_time,
                "analysis": {
                    "success": False,
                    "error": error_msg,
                    "data_type": None,
                    "shape": None,
                    "columns": None,
                    "sample_data": None,
                    "quality_score": 0
                },
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            logger.error(f"   ❌ 异常 - {error_msg}")
            self.results.append(test_record)
            return test_record

    def _analyze_result(self, result) -> Dict[str, Any]:
        """分析接口返回结果"""
        analysis = {
            "success": True,
            "error": None,
            "data_type": type(result).__name__,
            "shape": None,
            "columns": None,
            "sample_data": None,
            "quality_score": 0
        }

        try:
            if isinstance(result, pd.DataFrame):
                analysis["shape"] = result.shape
                analysis["columns"] = list(result.columns)

                if result.empty:
                    analysis["success"] = False
                    analysis["error"] = "返回空DataFrame"
                    analysis["quality_score"] = 0
                else:
                    # 计算质量评分
                    analysis["quality_score"] = self._calculate_quality_score(result)

                    # 获取样本数据
                    sample_rows = min(3, len(result))
                    analysis["sample_data"] = result.head(sample_rows).to_dict('records')

            elif result is None:
                analysis["success"] = False
                analysis["error"] = "返回None"
                analysis["quality_score"] = 0

            elif isinstance(result, (list, tuple)):
                analysis["shape"] = len(result)
                if len(result) > 0:
                    analysis["sample_data"] = str(result[0])[:200]
                analysis["quality_score"] = 50 if len(result) > 0 else 0

            else:
                analysis["sample_data"] = str(result)[:500]
                analysis["quality_score"] = 50

        except Exception as e:
            analysis["success"] = False
            analysis["error"] = f"分析结果时出错: {str(e)}"
            analysis["quality_score"] = 0

        return analysis

    def _calculate_quality_score(self, df: pd.DataFrame) -> float:
        """计算DataFrame数据质量评分"""
        if df.empty:
            return 0

        score = 0

        # 基础分 (有数据)
        score += 20

        # 数据量评分
        if len(df) >= 1000:
            score += 20
        elif len(df) >= 100:
            score += 15
        elif len(df) >= 10:
            score += 10
        else:
            score += 5

        # 字段数评分
        if len(df.columns) >= 10:
            score += 15
        elif len(df.columns) >= 5:
            score += 10
        elif len(df.columns) >= 3:
            score += 5

        # 数据完整性评分
        null_ratio = df.isnull().sum().sum() / (len(df) * len(df.columns))
        completeness_score = max(0, 25 * (1 - null_ratio))
        score += completeness_score

        # 数据类型评分 (有数值字段)
        numeric_cols = df.select_dtypes(include=[np.number]).shape[1]
        if numeric_cols >= 3:
            score += 10
        elif numeric_cols >= 1:
            score += 5

        # 时间字段评分
        time_keywords = ['date', 'time', '日期', '时间', 'day', 'timestamp']
        has_time_col = any(any(keyword in col.lower() for keyword in time_keywords)
                          for col in df.columns)
        if has_time_col:
            score += 10

        return min(100, score)

    def run_comprehensive_test(self):
        """运行全面测试"""
        logger.info("🚀 开始AkShare项目接口全面测试")
        logger.info("="*60)

        # 测试配置 - 基于项目中实际使用的接口
        test_cases = [
            # 股票数据接口测试
            {
                "category": "股票数据",
                "interfaces": [
                    {
                        "name": "A股历史行情数据",
                        "function": "stock_zh_a_hist",
                        "test_params": [
                            {"symbol": "000001", "description": "平安银行默认参数"},
                            {"symbol": "000001", "period": "daily", "start_date": "20241201", "end_date": "20241210", "description": "指定日期范围"},
                            {"symbol": "000001", "adjust": "qfq", "description": "前复权数据"},
                            {"symbol": "000001", "adjust": "hfq", "description": "后复权数据"},
                            {"symbol": "600036", "description": "招商银行测试"}
                        ]
                    },
                    {
                        "name": "A股实时行情数据(东财)",
                        "function": "stock_zh_a_spot_em",
                        "test_params": [
                            {"description": "获取所有A股实时数据"}
                        ]
                    },
                    {
                        "name": "A股实时行情数据(新浪)",
                        "function": "stock_zh_a_spot",
                        "test_params": [
                            {"description": "获取新浪实时数据"}
                        ]
                    },
                    {
                        "name": "分钟级历史数据",
                        "function": "stock_zh_a_minute",
                        "test_params": [
                            {"symbol": "sh600000", "period": "1", "description": "浦发银行1分钟"},
                            {"symbol": "sh600000", "period": "5", "description": "浦发银行5分钟"},
                            {"symbol": "sh600000", "period": "15", "description": "浦发银行15分钟"}
                        ]
                    },
                    {
                        "name": "A股日线数据(新浪)",
                        "function": "stock_zh_a_daily",
                        "test_params": [
                            {"symbol": "sz000001", "start_date": "20241201", "end_date": "20241210", "description": "平安银行日线数据"}
                        ]
                    },
                    {
                        "name": "个股信息查询",
                        "function": "stock_individual_info_em",
                        "test_params": [
                            {"symbol": "000001", "description": "平安银行基本信息"},
                            {"symbol": "600036", "description": "招商银行基本信息"}
                        ]
                    }
                ]
            },

            # 指数数据接口测试
            {
                "category": "指数数据",
                "interfaces": [
                    {
                        "name": "指数日线数据",
                        "function": "stock_zh_index_daily",
                        "test_params": [
                            {"symbol": "sh000001", "description": "上证指数"},
                            {"symbol": "sz399001", "description": "深证成指"},
                            {"symbol": "sh000300", "description": "沪深300"}
                        ]
                    }
                ]
            },

            # 期货数据接口测试
            {
                "category": "期货数据",
                "interfaces": [
                    {
                        "name": "全球期货实时数据",
                        "function": "futures_global_spot_em",
                        "test_params": [
                            {"description": "获取全球期货实时数据"}
                        ]
                    },
                    {
                        "name": "期货日线数据",
                        "function": "futures_zh_daily_sina",
                        "test_params": [
                            {"symbol": "IF0", "description": "沪深300期货"}
                        ]
                    },
                    {
                        "name": "期货现货数据",
                        "function": "futures_zh_spot",
                        "test_params": [
                            {"symbol": "CU", "description": "铜期货"},
                            {"symbol": "AL", "description": "铝期货"}
                        ]
                    }
                ]
            },

            # 基金数据接口测试
            {
                "category": "基金数据",
                "interfaces": [
                    {
                        "name": "ETF实时数据",
                        "function": "fund_etf_spot_em",
                        "test_params": [
                            {"description": "获取ETF实时数据"}
                        ]
                    },
                    {
                        "name": "基金持仓数据",
                        "function": "fund_portfolio_hold_em",
                        "test_params": [
                            {"symbol": "000001", "description": "基金持仓查询"}
                        ]
                    },
                    {
                        "name": "开放式基金信息",
                        "function": "fund_open_fund_info_em",
                        "test_params": [
                            {"symbol": "000001", "description": "开放式基金信息"}
                        ]
                    }
                ]
            },

            # 宏观数据接口测试
            {
                "category": "宏观数据",
                "interfaces": [
                    {
                        "name": "中国CPI数据",
                        "function": "macro_china_cpi",
                        "test_params": [
                            {"description": "居民消费价格指数"}
                        ]
                    },
                    {
                        "name": "中国GDP数据",
                        "function": "macro_china_gdp",
                        "test_params": [
                            {"description": "国内生产总值"}
                        ]
                    },
                    {
                        "name": "中国M2数据",
                        "function": "macro_china_m2",
                        "test_params": [
                            {"description": "广义货币供应量"}
                        ]
                    },
                    {
                        "name": "中国PMI数据",
                        "function": "macro_china_pmi",
                        "test_params": [
                            {"description": "采购经理指数"}
                        ]
                    },
                    {
                        "name": "中国PPI数据",
                        "function": "macro_china_ppi",
                        "test_params": [
                            {"description": "工业生产者出厂价格指数"}
                        ]
                    }
                ]
            },

            # 交易日历测试
            {
                "category": "交易日历",
                "interfaces": [
                    {
                        "name": "交易日历数据",
                        "function": "tool_trade_date_hist_sina",
                        "test_params": [
                            {"description": "获取历史交易日历"}
                        ]
                    }
                ]
            }
        ]

        # 执行测试
        total_tests = 0
        for category in test_cases:
            for interface in category["interfaces"]:
                total_tests += len(interface["test_params"])

        logger.info(f"📊 总计需要测试 {total_tests} 个用例")

        test_count = 0
        for category in test_cases:
            logger.info(f"\n📁 测试类别: {category['category']}")
            logger.info("-" * 40)

            for interface in category["interfaces"]:
                for param_config in interface["test_params"]:
                    test_count += 1
                    logger.info(f"\n🔄 [{test_count}/{total_tests}] {interface['name']}")

                    # 准备参数
                    params = {k: v for k, v in param_config.items() if k != "description"}
                    if "description" in param_config:
                        logger.info(f"   📝 {param_config['description']}")

                    # 执行测试
                    self.test_interface_with_details(
                        interface["name"],
                        interface["function"],
                        params
                    )

                    # 请求间隔，避免过于频繁
                    time.sleep(0.5)

        # 生成报告
        self.generate_final_report()
        logger.info(f"\n✅ 测试完成！共测试 {len(self.results)} 个用例")

    def generate_final_report(self):
        """生成最终测试报告"""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()

        # 统计信息
        total_tests = len(self.results)
        successful_tests = len([r for r in self.results if r["status"] == "✅可用"])
        failed_tests = total_tests - successful_tests

        # 性能统计
        execution_times = [r["execution_time"] for r in self.results]
        avg_time = np.mean(execution_times) if execution_times else 0
        max_time = np.max(execution_times) if execution_times else 0

        # 质量统计
        quality_scores = [r["analysis"]["quality_score"] for r in self.results if r["analysis"]["quality_score"] > 0]
        avg_quality = np.mean(quality_scores) if quality_scores else 0

        # 接口可用性统计
        interface_stats = {}
        for result in self.results:
            interface_name = result["interface_name"]
            if interface_name not in interface_stats:
                interface_stats[interface_name] = {"total": 0, "success": 0, "total_time": 0}

            interface_stats[interface_name]["total"] += 1
            if result["status"] == "✅可用":
                interface_stats[interface_name]["success"] += 1
            interface_stats[interface_name]["total_time"] += result["execution_time"]

        # 生成报告数据
        report = {
            "test_info": {
                "start_time": self.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
                "duration_seconds": duration
            },
            "summary": {
                "total_tests": total_tests,
                "successful_tests": successful_tests,
                "failed_tests": failed_tests,
                "success_rate": (successful_tests / total_tests * 100) if total_tests > 0 else 0
            },
            "performance": {
                "avg_execution_time": avg_time,
                "max_execution_time": max_time
            },
            "quality": {
                "avg_quality_score": avg_quality
            },
            "interface_stats": interface_stats,
            "detailed_results": self.results
        }

        # 保存报告
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(self.output_dir, f"project_interface_test_report_{timestamp}.json")

        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"📄 详细报告已保存: {report_file}")
        except Exception as e:
            logger.error(f"❌ 保存报告失败: {e}")

        # 打印摘要
        self.print_summary(report, interface_stats)

    def print_summary(self, report: Dict[str, Any], interface_stats: Dict[str, Any]):
        """打印测试摘要"""
        summary = report["summary"]
        perf = report["performance"]
        quality = report["quality"]

        print("\n" + "="*70)
        print("🎯 AkShare项目接口测试完成")
        print("="*70)
        print(f"📅 测试时间: {report['test_info']['start_time']}")
        print(f"⏱️  测试耗时: {report['test_info']['duration_seconds']:.2f}秒")
        print(f"📊 总测试数: {summary['total_tests']}")
        print()
        print("📈 测试结果:")
        print(f"   ✅ 成功:     {summary['successful_tests']:3d} ({summary['success_rate']:.1f}%)")
        print(f"   ❌ 失败:     {summary['failed_tests']:3d} ({100-summary['success_rate']:.1f}%)")
        print()
        print("⚡ 性能统计:")
        print(f"   平均响应时间: {perf['avg_execution_time']:.2f}秒")
        print(f"   最长响应时间: {perf['max_execution_time']:.2f}秒")
        print()
        print("📊 数据质量:")
        print(f"   平均质量评分: {quality['avg_quality_score']:.1f}/100")
        print()
        print("🔍 接口可用性详情:")
        print("-" * 70)
        print(f"{'接口名称':<30} {'成功率':<10} {'平均耗时':<10} {'状态'}")
        print("-" * 70)

        for interface_name, stats in interface_stats.items():
            success_rate = (stats["success"] / stats["total"] * 100) if stats["total"] > 0 else 0
            avg_time = stats["total_time"] / stats["total"] if stats["total"] > 0 else 0

            # 状态判断
            if success_rate >= 90:
                status = "✅优秀"
            elif success_rate >= 70:
                status = "⚠️良好"
            elif success_rate >= 50:
                status = "🔄一般"
            else:
                status = "❌较差"

            print(f"{interface_name:<30} {success_rate:>6.1f}%    {avg_time:>6.2f}s     {status}")

        print("-" * 70)
        print("="*70)

        # 保存可用接口列表
        self.save_available_interfaces(interface_stats)

    def save_available_interfaces(self, interface_stats: Dict[str, Any]):
        """保存可用接口列表"""
        available_interfaces = []
        unstable_interfaces = []
        unavailable_interfaces = []

        for interface_name, stats in interface_stats.items():
            success_rate = (stats["success"] / stats["total"] * 100) if stats["total"] > 0 else 0

            interface_info = {
                "name": interface_name,
                "success_rate": success_rate,
                "total_tests": stats["total"],
                "successful_tests": stats["success"]
            }

            if success_rate >= 90:
                available_interfaces.append(interface_info)
            elif success_rate >= 50:
                unstable_interfaces.append(interface_info)
            else:
                unavailable_interfaces.append(interface_info)

        # 保存到文件
        interfaces_file = os.path.join(self.output_dir, f"available_interfaces_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")

        interfaces_data = {
            "available": available_interfaces,      # 90%+ 可用
            "unstable": unstable_interfaces,       # 50-90% 可用
            "unavailable": unavailable_interfaces,  # <50% 可用
            "test_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "summary": {
                "total_interfaces": len(interface_stats),
                "available_count": len(available_interfaces),
                "unstable_count": len(unstable_interfaces),
                "unavailable_count": len(unavailable_interfaces)
            }
        }

        try:
            with open(interfaces_file, 'w', encoding='utf-8') as f:
                json.dump(interfaces_data, f, ensure_ascii=False, indent=2)
            logger.info(f"📋 可用接口列表已保存: {interfaces_file}")

            # 生成Markdown版本的可用性报告
            markdown_file = interfaces_file.replace('.json', '.md')
            self.save_interfaces_markdown(interfaces_data, markdown_file)

        except Exception as e:
            logger.error(f"❌ 保存接口列表失败: {e}")

    def save_interfaces_markdown(self, interfaces_data: Dict[str, Any], filepath: str):
        """保存接口可用性的Markdown报告"""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("# AkShare接口可用性测试报告\n\n")
                f.write(f"**测试时间**: {interfaces_data['test_time']}\n\n")

                summary = interfaces_data['summary']
                f.write("## 📊 测试摘要\n\n")
                f.write(f"- **总接口数**: {summary['total_interfaces']}\n")
                f.write(f"- **可用接口**: {summary['available_count']} ✅ (90%+成功率)\n")
                f.write(f"- **不稳定接口**: {summary['unstable_count']} ⚠️ (50-90%成功率)\n")
                f.write(f"- **不可用接口**: {summary['unavailable_count']} ❌ (<50%成功率)\n\n")

                # 可用接口
                if interfaces_data['available']:
                    f.write("## ✅ 可用接口 (90%+ 成功率)\n\n")
                    f.write("| 接口名称 | 成功率 | 测试次数 | 成功次数 |\n")
                    f.write("|----------|--------|----------|----------|\n")

                    for interface in sorted(interfaces_data['available'], key=lambda x: x['success_rate'], reverse=True):
                        f.write(f"| {interface['name']} | {interface['success_rate']:.1f}% | {interface['total_tests']} | {interface['successful_tests']} |\n")
                    f.write("\n")

                # 不稳定接口
                if interfaces_data['unstable']:
                    f.write("## ⚠️ 不稳定接口 (50-90% 成功率)\n\n")
                    f.write("| 接口名称 | 成功率 | 测试次数 | 成功次数 |\n")
                    f.write("|----------|--------|----------|----------|\n")

                    for interface in sorted(interfaces_data['unstable'], key=lambda x: x['success_rate'], reverse=True):
                        f.write(f"| {interface['name']} | {interface['success_rate']:.1f}% | {interface['total_tests']} | {interface['successful_tests']} |\n")
                    f.write("\n")

                # 不可用接口
                if interfaces_data['unavailable']:
                    f.write("## ❌ 不可用接口 (<50% 成功率)\n\n")
                    f.write("| 接口名称 | 成功率 | 测试次数 | 成功次数 |\n")
                    f.write("|----------|--------|----------|----------|\n")

                    for interface in sorted(interfaces_data['unavailable'], key=lambda x: x['success_rate'], reverse=True):
                        f.write(f"| {interface['name']} | {interface['success_rate']:.1f}% | {interface['total_tests']} | {interface['successful_tests']} |\n")
                    f.write("\n")

                # 使用建议
                f.write("## 💡 使用建议\n\n")
                f.write("1. **推荐使用可用接口**: 对于标记为✅的接口，可以在生产环境中稳定使用\n")
                f.write("2. **谨慎使用不稳定接口**: 对于标记为⚠️的接口，建议增加重试机制和错误处理\n")
                f.write("3. **避免使用不可用接口**: 对于标记为❌的接口，建议寻找替代方案\n")
                f.write("4. **定期重新测试**: 接口可用性可能随时间变化，建议定期重新测试\n")

            logger.info(f"📝 Markdown报告已保存: {filepath}")

        except Exception as e:
            logger.error(f"❌ 保存Markdown报告失败: {e}")


def main():
    """主函数"""
    print("🧪 AkShare项目配置接口专项测试")
    print("="*60)
    print("📋 测试范围: 项目中实际配置的AkShare接口")
    print("🎯 测试目标: 验证接口可用性和数据质量")
    print("="*60)

    if not AKSHARE_AVAILABLE:
        print("❌ 请先安装AkShare: pip install akshare")
        return

    try:
        tester = ProjectInterfaceTester()
        tester.run_comprehensive_test()

    except KeyboardInterrupt:
        print("\n⚠️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")
        logger.error(f"测试错误: {e}", exc_info=True)


if __name__ == "__main__":
    main()