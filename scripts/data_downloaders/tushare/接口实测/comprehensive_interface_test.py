#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
TuShare接口全面测试脚本
基于官方文档和实测结果，验证和记录每个接口的最佳调用方式
"""

import json
import os
import time
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any
import pandas as pd

# 添加父目录到路径
sys.path.append(str(Path(__file__).parent.parent))

try:
    import tushare as ts
    from loguru import logger
    from tushare_config import TushareConfigManager
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


class TushareInterfaceTester:
    """TuShare接口全面测试器"""

    def __init__(self):
        """初始化测试器"""
        # 获取配置
        try:
            config_manager = TushareConfigManager()
            api_config = config_manager.get_api_config()
            token = api_config.get("token", "")
        except Exception as e:
            logger.error(f"获取配置失败: {e}")
            logger.info("尝试从环境变量获取token...")
            token = os.getenv("TUSHARE_TOKEN", "")

        # 初始化API
        if not token:
            logger.error("TuShare Token未配置，请检查.env.data文件或设置TUSHARE_TOKEN环境变量")
            sys.exit(1)

        self.pro = ts.pro_api(token)
        self.test_results = {}
        self.test_errors = []

        # 测试参数
        self.test_ts_code = "000001.SZ"
        self.test_date = "20251212"
        self.test_start_date = "20251101"
        self.test_end_date = "20251212"

        logger.success("TuShare接口测试器初始化完成")

    def _safe_api_call(self, api_name: str, method_name: str = None, **params) -> Tuple[bool, Any, float, str]:
        """安全的API调用"""
        start_time = time.time()

        try:
            if method_name:
                api_method = getattr(self.pro, method_name)
            else:
                api_method = getattr(self.pro, api_name)

            result = api_method(**params)
            response_time = time.time() - start_time

            if result is None:
                return False, None, response_time, "返回None"

            if hasattr(result, 'empty') and result.empty:
                return False, result, response_time, "返回空数据"

            return True, result, response_time, "成功"

        except Exception as e:
            response_time = time.time() - start_time
            error_msg = str(e)
            return False, None, response_time, error_msg

    def test_daily_api(self) -> Dict[str, Any]:
        """测试日线行情API的各种调用方式"""
        logger.info("🔍 测试日线行情API (daily)")

        test_cases = [
            {
                "name": "单股票单日",
                "params": {"ts_code": self.test_ts_code, "trade_date": self.test_date},
                "description": "获取单只股票单日数据"
            },
            {
                "name": "单股票日期范围",
                "params": {"ts_code": self.test_ts_code, "start_date": self.test_start_date, "end_date": self.test_end_date},
                "description": "获取单只股票日期范围数据"
            },
            {
                "name": "多股票单日",
                "params": {"ts_code": "000001.SZ,600000.SH", "trade_date": self.test_date},
                "description": "获取多只股票单日数据"
            },
            {
                "name": "全市场单日",
                "params": {"trade_date": self.test_date},
                "description": "获取全市场单日数据"
            }
        ]

        results = {}
        for case in test_cases:
            logger.info(f"   测试: {case['name']}")
            success, data, response_time, message = self._safe_api_call("daily", **case['params'])

            results[case['name']] = {
                "success": success,
                "data_points": len(data) if data is not None and not getattr(data, 'empty', True) else 0,
                "response_time": response_time,
                "message": message,
                "params": case['params'],
                "description": case['description'],
                "sample_data": self._get_sample_data(data) if success else None
            }

            time.sleep(0.2)  # 避免频率限制

        return {"daily": results}

    def test_weekly_monthly_api(self) -> Dict[str, Any]:
        """测试周线月线API（新的替代方案）"""
        logger.info("🔍 测试周线月线API (stk_weekly_monthly)")

        test_cases = [
            {
                "name": "周线数据",
                "params": {
                    "ts_code": self.test_ts_code,
                    "freq": "week",
                    "start_date": "20250101",
                    "end_date": self.test_end_date
                },
                "description": "获取周线行情数据"
            },
            {
                "name": "月线数据",
                "params": {
                    "ts_code": self.test_ts_code,
                    "freq": "month",
                    "start_date": "20240101",
                    "end_date": self.test_end_date
                },
                "description": "获取月线行情数据"
            }
        ]

        results = {}
        for case in test_cases:
            logger.info(f"   测试: {case['name']}")
            success, data, response_time, message = self._safe_api_call("stk_weekly_monthly", **case['params'])

            results[case['name']] = {
                "success": success,
                "data_points": len(data) if data is not None and not getattr(data, 'empty', True) else 0,
                "response_time": response_time,
                "message": message,
                "params": case['params'],
                "description": case['description'],
                "sample_data": self._get_sample_data(data) if success else None
            }

            time.sleep(0.3)

        return {"stk_weekly_monthly": results}

    def test_old_apis(self) -> Dict[str, Any]:
        """测试旧的周线月线API（确认不可用）"""
        logger.info("🔍 测试旧的周线月线API（确认不可用）")

        results = {}

        # 测试weekly API
        logger.info("   测试: 旧weekly API")
        success, data, response_time, message = self._safe_api_call(
            "weekly",
            ts_code=self.test_ts_code,
            start_date=self.test_start_date,
            end_date=self.test_end_date
        )

        results["weekly"] = {
            "success": success,
            "data_points": len(data) if data is not None else 0,
            "response_time": response_time,
            "message": message,
            "expected_result": "应该失败，API已不可用"
        }

        # 测试monthly API
        logger.info("   测试: 旧monthly API")
        success, data, response_time, message = self._safe_api_call(
            "monthly",
            ts_code=self.test_ts_code,
            start_date="20240101",
            end_date=self.test_end_date
        )

        results["monthly"] = {
            "success": success,
            "data_points": len(data) if data is not None else 0,
            "response_time": response_time,
            "message": message,
            "expected_result": "应该失败，API已不可用"
        }

        return {"old_apis": results}

    def test_basic_info_apis(self) -> Dict[str, Any]:
        """测试基础信息API"""
        logger.info("🔍 测试基础信息API")

        test_cases = [
            {
                "name": "stock_basic",
                "description": "股票基础信息",
                "test_cases": [
                    {
                        "name": "活跃股票列表",
                        "params": {"list_status": "L", "limit": 10}
                    },
                    {
                        "name": "上交所股票",
                        "params": {"exchange": "SSE", "list_status": "L"}
                    },
                    {
                        "name": "深交所股票",
                        "params": {"exchange": "SZSE", "list_status": "L"}
                    }
                ]
            },
            {
                "name": "trade_cal",
                "description": "交易日历",
                "test_cases": [
                    {
                        "name": "日期范围查询",
                        "params": {
                            "exchange": "SSE,SZSE",
                            "start_date": self.test_start_date,
                            "end_date": self.test_end_date
                        }
                    },
                    {
                        "name": "单日查询",
                        "params": {"exchange": "SSE", "cal_date": self.test_date}
                    }
                ]
            },
            {
                "name": "daily_basic",
                "description": "每日基本面",
                "test_cases": [
                    {
                        "name": "全市场数据",
                        "params": {"trade_date": self.test_date}
                    },
                    {
                        "name": "单股票数据",
                        "params": {
                            "ts_code": self.test_ts_code,
                            "start_date": self.test_start_date,
                            "end_date": self.test_end_date
                        }
                    }
                ]
            }
        ]

        results = {}
        for api_group in test_cases:
            api_name = api_group["name"]
            api_results = {}

            logger.info(f"   测试API: {api_name}")

            for case in api_group["test_cases"]:
                logger.info(f"     测试: {case['name']}")
                success, data, response_time, message = self._safe_api_call(api_name, **case['params'])

                api_results[case['name']] = {
                    "success": success,
                    "data_points": len(data) if data is not None and not getattr(data, 'empty', True) else 0,
                    "response_time": response_time,
                    "message": message,
                    "params": case['params'],
                    "sample_data": self._get_sample_data(data) if success else None
                }

                time.sleep(0.2)

            results[api_name] = {
                "description": api_group["description"],
                "test_results": api_results
            }

        return results

    def test_financial_apis(self) -> Dict[str, Any]:
        """测试财务数据API"""
        logger.info("🔍 测试财务数据API")

        financial_apis = ["income", "balancesheet", "cashflow", "fina_indicator"]
        test_period = "20241231"  # 2024年报

        results = {}
        for api_name in financial_apis:
            logger.info(f"   测试财务API: {api_name}")

            test_cases = [
                {
                    "name": "单股票最新报告期",
                    "params": {"ts_code": self.test_ts_code, "period": test_period}
                },
                {
                    "name": "单股票日期范围",
                    "params": {
                        "ts_code": self.test_ts_code,
                        "start_date": "20230101",
                        "end_date": test_period
                    }
                }
            ]

            api_results = {}
            for case in test_cases:
                logger.info(f"     测试: {case['name']}")
                success, data, response_time, message = self._safe_api_call(api_name, **case['params'])

                api_results[case['name']] = {
                    "success": success,
                    "data_points": len(data) if data is not None and not getattr(data, 'empty', True) else 0,
                    "response_time": response_time,
                    "message": message,
                    "params": case['params'],
                    "sample_data": self._get_sample_data(data) if success else None
                }

                time.sleep(0.5)  # 财务API需要更长延迟

            results[api_name] = api_results

        return {"financial_apis": results}

    def _get_sample_data(self, data: Any, max_rows: int = 3) -> Dict[str, Any]:
        """获取示例数据"""
        if data is None or (hasattr(data, 'empty') and data.empty):
            return None

        try:
            if hasattr(data, 'head'):
                sample_df = data.head(max_rows)
                return {
                    "columns": list(data.columns),
                    "sample_rows": sample_df.to_dict('records'),
                    "total_rows": len(data)
                }
            else:
                return {"data": str(data)[:200]}
        except Exception:
            return {"data": str(data)[:200]}

    def run_comprehensive_test(self) -> Dict[str, Any]:
        """运行全面测试"""
        logger.info("🚀 开始TuShare接口全面测试")

        test_results = {
            "test_info": {
                "test_time": datetime.now().isoformat(),
                "test_ts_code": self.test_ts_code,
                "test_date": self.test_date,
                "test_start_date": self.test_start_date,
                "test_end_date": self.test_end_date
            }
        }

        # 执行各项测试
        test_functions = [
            self.test_daily_api,
            self.test_weekly_monthly_api,
            self.test_old_apis,
            self.test_basic_info_apis,
            self.test_financial_apis
        ]

        for test_func in test_functions:
            try:
                result = test_func()
                test_results.update(result)
                logger.success(f"✅ {test_func.__name__} 完成")
            except Exception as e:
                logger.error(f"❌ {test_func.__name__} 失败: {e}")
                self.test_errors.append(f"{test_func.__name__}: {str(e)}")

        # 添加错误信息
        test_results["test_errors"] = self.test_errors

        logger.success("🎉 TuShare接口全面测试完成")
        return test_results

    def save_test_results(self, results: Dict[str, Any]):
        """保存测试结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # 保存JSON格式
        json_file = Path(__file__).parent / f"test_results/comprehensive_test_results_{timestamp}.json"
        json_file.parent.mkdir(exist_ok=True)

        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)

        logger.info(f"📊 测试结果已保存到: {json_file}")

        # 生成可读性报告
        report_file = Path(__file__).parent / f"test_results/interface_test_report_{timestamp}.md"
        self._generate_readable_report(results, report_file)

    def _generate_readable_report(self, results: Dict[str, Any], output_file: Path):
        """生成可读性测试报告"""
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# TuShare接口全面测试报告\n\n")
            f.write(f"**测试时间**: {results['test_info']['test_time']}\n")
            f.write(f"**测试股票**: {results['test_info']['test_ts_code']}\n")
            f.write(f"**测试日期范围**: {results['test_info']['test_start_date']} - {results['test_info']['test_end_date']}\n\n")

            # 日线行情测试结果
            if 'daily' in results:
                f.write("## 📈 日线行情API (daily)\n\n")
                for test_name, test_result in results['daily'].items():
                    status = "✅" if test_result['success'] else "❌"
                    f.write(f"### {status} {test_name}\n")
                    f.write(f"- **状态**: {'成功' if test_result['success'] else '失败'}\n")
                    f.write(f"- **数据条数**: {test_result['data_points']}\n")
                    f.write(f"- **响应时间**: {test_result['response_time']:.3f}s\n")
                    f.write(f"- **描述**: {test_result['description']}\n")
                    f.write(f"- **参数**: `{test_result['params']}`\n")
                    if test_result['success'] and test_result['sample_data']:
                        f.write(f"- **数据列**: {test_result['sample_data']['columns']}\n")
                    f.write("\n")

            # 周线月线测试结果
            if 'stk_weekly_monthly' in results:
                f.write("## 📊 周线月线API (stk_weekly_monthly)\n\n")
                for test_name, test_result in results['stk_weekly_monthly'].items():
                    status = "✅" if test_result['success'] else "❌"
                    f.write(f"### {status} {test_name}\n")
                    f.write(f"- **状态**: {'成功' if test_result['success'] else '失败'}\n")
                    f.write(f"- **数据条数**: {test_result['data_points']}\n")
                    f.write(f"- **响应时间**: {test_result['response_time']:.3f}s\n")
                    f.write(f"- **描述**: {test_result['description']}\n")
                    f.write(f"- **参数**: `{test_result['params']}`\n")
                    if test_result['success'] and test_result['sample_data']:
                        f.write(f"- **数据列**: {test_result['sample_data']['columns']}\n")
                    f.write("\n")

            # 旧API测试结果
            if 'old_apis' in results:
                f.write("## ⚠️ 旧API测试结果\n\n")
                for api_name, test_result in results['old_apis'].items():
                    actual_status = "✅" if not test_result['success'] else "❌"
                    expected_status = "✅" if test_result['success'] else "✅"

                    f.write(f"### {api_name} API\n")
                    f.write(f"- **实际结果**: {actual_status} {'成功' if test_result['success'] else '失败'}\n")
                    f.write(f"- **预期结果**: ✅ 失败 (API已不可用)\n")
                    f.write(f"- **测试结果**: {'✅ 符合预期' if not test_result['success'] else '❌ 不符合预期'}\n")
                    f.write(f"- **错误信息**: {test_result['message']}\n")
                    f.write("\n")

            # 错误信息
            if results.get('test_errors'):
                f.write("## ❌ 测试错误\n\n")
                for error in results['test_errors']:
                    f.write(f"- {error}\n")
                f.write("\n")

        logger.info(f"📋 测试报告已保存到: {output_file}")


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("TuShare接口全面测试")
    logger.info("=" * 60)

    tester = TushareInterfaceTester()

    try:
        results = tester.run_comprehensive_test()
        tester.save_test_results(results)

        logger.success("测试完成！请查看测试结果文件")

    except KeyboardInterrupt:
        logger.warning("测试被用户中断")
    except Exception as e:
        logger.error(f"测试失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()