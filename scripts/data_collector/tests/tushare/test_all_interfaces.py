#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare全接口验证脚本
测试所有Tushare数据收集器创建的接口的真实下载效果
"""

import os
import sys
import time
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta

# 添加收集器路径
sys.path.append('scripts/data_collector/tushare')
sys.path.append('scripts/data_collector/tests/tushare')

# 手动加载环境变量
env_file = Path('.env')
if env_file.exists():
    with open(env_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key.strip()] = value.strip()

# 导入收集器
from collector import TushareCollector
from board_collector import TushareBoardCollector

class TushareInterfaceValidator:
    """Tushare接口验证器"""

    def __init__(self):
        """初始化验证器"""
        print("🔧 初始化Tushare接口验证器...")

        # 初始化收集器
        try:
            self.base_collector = TushareCollector()
            self.board_collector = TushareBoardCollector()
            print("✅ 收集器初始化成功")
        except Exception as e:
            print(f"❌ 收集器初始化失败: {e}")
            return

        # 测试日期配置
        self.test_dates = {
            'recent': '20241210',  # 最近交易日
            'start_date': '20241201',  # 测试开始日期
            'end_date': '20241209',    # 测试结束日期
            'month': '202411'          # 测试月份
        }

        # 测试股票代码
        self.test_symbols = ['000001.SZ', '600000.SH', '000002.SZ']

        print(f"✅ 测试配置准备完成")
        print(f"   测试日期范围: {self.test_dates['start_date']} 到 {self.test_dates['end_date']}")
        print(f"   测试股票: {self.test_symbols}")

    def validate_base_collector_interfaces(self):
        """验证基础收集器接口"""
        print("\n📊 验证基础收集器接口...")

        results = {}

        # 1. 股票基础信息
        print("1️⃣ 获取股票基础信息...")
        try:
            start_time = time.time()
            stock_basic = self.base_collector.get_stock_basic()
            end_time = time.time()

            if stock_basic is not None and not stock_basic.empty:
                results['stock_basic'] = {
                    'success': True,
                    'data_count': len(stock_basic),
                    'execution_time': end_time - start_time,
                    'sample_data': stock_basic.head(3)['ts_code'].tolist() if 'ts_code' in stock_basic.columns else []
                }
                print(f"   ✅ 成功获取 {len(stock_basic)} 只股票信息")
                print(f"   ⏱️ 耗时: {end_time - start_time:.2f}秒")
            else:
                results['stock_basic'] = {'success': False, 'error': '无数据返回'}
                print("   ⚠️ 无股票基础信息数据")
        except Exception as e:
            results['stock_basic'] = {'success': False, 'error': str(e)}
            print(f"   ❌ 获取股票基础信息失败: {e}")

        # 2. 日线数据
        print("\n2️⃣ 获取日线数据...")
        for symbol in self.test_symbols[:2]:  # 测试前2个股票
            try:
                start_time = time.time()
                daily_data = self.base_collector.get_daily_data(
                    ts_code=symbol,
                    start_date=self.test_dates['start_date'],
                    end_date=self.test_dates['end_date']
                )
                end_time = time.time()

                if daily_data is not None and not daily_data.empty:
                    results[f'daily_data_{symbol}'] = {
                        'success': True,
                        'data_count': len(daily_data),
                        'execution_time': end_time - start_time,
                        'date_range': f"{daily_data['trade_date'].min()} 到 {daily_data['trade_date'].max()}" if 'trade_date' in daily_data.columns else "未知"
                    }
                    print(f"   ✅ {symbol}: {len(daily_data)} 条日线数据")
                else:
                    results[f'daily_data_{symbol}'] = {'success': False, 'error': '无数据返回'}
                    print(f"   ⚠️ {symbol}: 无日线数据")
            except Exception as e:
                results[f'daily_data_{symbol}'] = {'success': False, 'error': str(e)}
                print(f"   ❌ {symbol}: 获取日线数据失败: {e}")

        # 3. 周线数据
        print("\n3️⃣ 获取周线数据...")
        try:
            start_time = time.time()
            weekly_data = self.base_collector.get_weekly_data(
                ts_code='000001.SZ',
                start_date=self.test_dates['start_date'],
                end_date=self.test_dates['end_date']
            )
            end_time = time.time()

            if weekly_data is not None and not weekly_data.empty:
                results['weekly_data'] = {
                    'success': True,
                    'data_count': len(weekly_data),
                    'execution_time': end_time - start_time
                }
                print(f"   ✅ 成功获取 {len(weekly_data)} 条周线数据")
            else:
                results['weekly_data'] = {'success': False, 'error': '无数据返回'}
                print("   ⚠️ 无周线数据")
        except Exception as e:
            results['weekly_data'] = {'success': False, 'error': str(e)}
            print(f"   ❌ 获取周线数据失败: {e}")

        # 4. 复权因子
        print("\n4️⃣ 获取复权因子...")
        try:
            start_time = time.time()
            adj_factor = self.base_collector.get_adj_factor(
                ts_code='000001.SZ',
                start_date=self.test_dates['start_date'],
                end_date=self.test_dates['end_date']
            )
            end_time = time.time()

            if adj_factor is not None and not adj_factor.empty:
                results['adj_factor'] = {
                    'success': True,
                    'data_count': len(adj_factor),
                    'execution_time': end_time - start_time
                }
                print(f"   ✅ 成功获取 {len(adj_factor)} 条复权因子数据")
            else:
                results['adj_factor'] = {'success': False, 'error': '无数据返回'}
                print("   ⚠️ 无复权因子数据")
        except Exception as e:
            results['adj_factor'] = {'success': False, 'error': str(e)}
            print(f"   ❌ 获取复权因子失败: {e}")

        # 5. 财务数据
        print("\n5️⃣ 获取财务指标...")
        try:
            start_time = time.time()
            financial_data = self.base_collector.get_financial_indicators(
                ts_code='000001.SZ',
                start_date=self.test_dates['start_date'],
                end_date=self.test_dates['end_date']
            )
            end_time = time.time()

            if financial_data is not None and not financial_data.empty:
                results['financial_indicators'] = {
                    'success': True,
                    'data_count': len(financial_data),
                    'execution_time': end_time - start_time
                }
                print(f"   ✅ 成功获取 {len(financial_data)} 条财务指标数据")
            else:
                results['financial_indicators'] = {'success': False, 'error': '无数据返回'}
                print("   ⚠️ 无财务指标数据")
        except Exception as e:
            results['financial_indicators'] = {'success': False, 'error': str(e)}
            print(f"   ❌ 获取财务指标失败: {e}")

        return results

    def validate_board_collector_interfaces(self):
        """验证打板收集器接口"""
        print("\n🔥 验证打板收集器接口...")

        results = {}

        # 1. 检查权限
        print("1️⃣ 检查打板权限...")
        try:
            permissions = self.board_collector.check_board_permissions()
            results['permissions'] = {
                'success': True,
                'points_level': permissions['points_level'],
                'available_apis': permissions['total_available'],
                'restricted_apis': permissions['total_restricted']
            }
            print(f"   ✅ 积分层级: {permissions['points_level']}")
            print(f"   ✅ 可用API: {permissions['total_available']} 个")
            print(f"   ⚠️ 受限API: {permissions['total_restricted']} 个")
        except Exception as e:
            results['permissions'] = {'success': False, 'error': str(e)}
            print(f"   ❌ 权限检查失败: {e}")

        # 2. 龙虎榜数据
        print("\n2️⃣ 获取龙虎榜数据...")
        try:
            start_time = time.time()
            dragon_tiger = self.board_collector.get_dragon_tiger_list(
                trade_date=self.test_dates['recent']
            )
            end_time = time.time()

            if dragon_tiger is not None and not dragon_tiger.empty:
                results['dragon_tiger_list'] = {
                    'success': True,
                    'data_count': len(dragon_tiger),
                    'execution_time': end_time - start_time,
                    'sample_data': dragon_tiger.head(3)['ts_code'].tolist() if 'ts_code' in dragon_tiger.columns else []
                }
                print(f"   ✅ 成功获取 {len(dragon_tiger)} 条龙虎榜数据")
                print(f"   ⏱️ 耗时: {end_time - start_time:.2f}秒")

                # 显示一些示例数据
                if len(dragon_tiger) > 0:
                    sample = dragon_tiger.head(3)
                    print(f"   📊 示例数据:")
                    for _, row in sample.iterrows():
                        print(f"      {row['ts_code']} - {row.get('name', 'N/A')} - {row.get('pct_change', 'N/A')}%")
            else:
                results['dragon_tiger_list'] = {'success': False, 'error': '该日期无龙虎榜数据'}
                print("   ⚠️ 该日期无龙虎榜数据")
        except Exception as e:
            results['dragon_tiger_list'] = {'success': False, 'error': str(e)}
            print(f"   ❌ 获取龙虎榜数据失败: {e}")

        # 3. 其他打板接口（根据积分权限）
        if results.get('permissions', {}).get('points_level', 0) >= 5000:
            print("\n3️⃣ 测试高级打板接口（5000积分权限）...")

            # 涨跌停数据
            try:
                start_time = time.time()
                limit_up = self.board_collector.get_limit_list_d(
                    trade_date=self.test_dates['recent'],
                    limit_type='U'
                )
                end_time = time.time()

                if limit_up is not None and not limit_up.empty:
                    results['limit_list_up'] = {
                        'success': True,
                        'data_count': len(limit_up),
                        'execution_time': end_time - start_time
                    }
                    print(f"   ✅ 涨停数据: {len(limit_up)} 条")
                else:
                    results['limit_list_up'] = {'success': False, 'error': '无数据'}
                    print("   ⚠️ 无涨停数据")
            except Exception as e:
                results['limit_list_up'] = {'success': False, 'error': str(e)}
                print(f"   ❌ 获取涨停数据失败: {e}")

            # 连板天梯
            try:
                start_time = time.time()
                limit_step = self.board_collector.get_limit_step(
                    trade_date=self.test_dates['recent']
                )
                end_time = time.time()

                if limit_step is not None and not limit_step.empty:
                    results['limit_step'] = {
                        'success': True,
                        'data_count': len(limit_step),
                        'execution_time': end_time - start_time
                    }
                    print(f"   ✅ 连板天梯: {len(limit_step)} 条")
                else:
                    results['limit_step'] = {'success': False, 'error': '无数据'}
                    print("   ⚠️ 无连板数据")
            except Exception as e:
                results['limit_step'] = {'success': False, 'error': str(e)}
                print(f"   ❌ 获取连板数据失败: {e}")

        return results

    def generate_report(self, base_results, board_results):
        """生成验证报告"""
        print("\n📋 = 生成接口验证报告 =")

        report = {
            'timestamp': datetime.now().isoformat(),
            'test_dates': self.test_dates,
            'test_symbols': self.test_symbols,
            'base_collector_results': base_results,
            'board_collector_results': board_results,
            'summary': {}
        }

        # 统计基础收集器结果
        base_success = sum(1 for result in base_results.values() if result.get('success', False))
        base_total = len(base_results)
        report['summary']['base_collector'] = {
            'success_rate': base_success / base_total if base_total > 0 else 0,
            'successful_tests': base_success,
            'total_tests': base_total
        }

        # 统计打板收集器结果
        board_success = sum(1 for result in board_results.values() if result.get('success', False))
        board_total = len(board_results)
        report['summary']['board_collector'] = {
            'success_rate': board_success / board_total if board_total > 0 else 0,
            'successful_tests': board_success,
            'total_tests': board_total
        }

        # 总体统计
        total_success = base_success + board_success
        total_tests = base_total + board_total
        report['summary']['overall'] = {
            'success_rate': total_success / total_tests if total_tests > 0 else 0,
            'successful_tests': total_success,
            'total_tests': total_tests
        }

        # 打印报告
        print("\n📊 接口验证结果摘要:")
        print(f"   总体成功率: {report['summary']['overall']['success_rate']:.1%}")
        print(f"   成功测试: {report['summary']['overall']['successful_tests']}/{report['summary']['overall']['total_tests']}")

        print("\n📊 基础收集器结果:")
        for interface, result in base_results.items():
            status = "✅" if result.get('success') else "❌"
            print(f"   {status} {interface}: {'成功' if result.get('success') else '失败'}")
            if result.get('data_count'):
                print(f"      数据量: {result['data_count']} 条")
            if result.get('execution_time'):
                print(f"      执行时间: {result['execution_time']:.2f}秒")

        print("\n📊 打板收集器结果:")
        for interface, result in board_results.items():
            status = "✅" if result.get('success') else "❌"
            print(f"   {status} {interface}: {'成功' if result.get('success') else '失败'}")
            if result.get('data_count'):
                print(f"      数据量: {result['data_count']} 条")
            if result.get('execution_time'):
                print(f"      执行时间: {result['execution_time']:.2f}秒")

        # 保存报告
        report_file = Path('scripts/data_collector/tests/tushare/interface_validation_report.json')
        with open(report_file, 'w', encoding='utf-8') as f:
            import json
            json.dump(report, f, ensure_ascii=False, indent=2, default=str)

        print(f"\n📄 详细报告已保存到: {report_file}")

        return report

def main():
    """主函数"""
    print("=" * 80)
    print("🚀 Tushare全接口验证")
    print("=" * 80)

    try:
        # 创建验证器
        validator = TushareInterfaceValidator()

        # 验证基础收集器
        base_results = validator.validate_base_collector_interfaces()

        # 验证打板收集器
        board_results = validator.validate_board_collector_interfaces()

        # 生成报告
        report = validator.generate_report(base_results, board_results)

        # 最终评估
        overall_success_rate = report['summary']['overall']['success_rate']

        print("\n" + "=" * 80)
        if overall_success_rate >= 0.7:
            print("🎉 接口验证成功！")
            print(f"   总体成功率: {overall_success_rate:.1%}")
            print("   测试体系已准备就绪！")
        else:
            print("⚠️ 接口验证部分成功")
            print(f"   总体成功率: {overall_success_rate:.1%}")
            print("   建议检查环境和权限配置")

        print("=" * 80)

        return overall_success_rate >= 0.7

    except Exception as e:
        print(f"\n❌ 接口验证失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)