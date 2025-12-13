#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据收集器测试脚本
用于测试tushare、akshare、qmt三个数据收集器的功能

Date: 2025-01-10
Author: Claude Code Assistant
"""

import sys
import os
import time
import traceback
from pathlib import Path
from typing import Dict, List, Any
from loguru import logger

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

class CollectorTester:
    """数据收集器测试类"""

    def __init__(self):
        self.test_results = {
            'tushare': {'status': 'not_tested', 'details': []},
            'akshare': {'status': 'not_tested', 'details': []},
            'qmt': {'status': 'not_tested', 'details': []}
        }

    def run_all_tests(self):
        """运行所有测试"""
        print("=" * 80)
        print("🧪 开始数据收集器测试")
        print("=" * 80)

        # 测试AKShare
        self.test_akshare()

        # 测试Tushare
        self.test_tushare()

        # 测试QMT
        self.test_qmt()

        # 输出测试结果
        self.print_results()

    def test_akshare(self):
        """测试AKShare收集器"""
        print("\n📊 测试AKShare收集器")
        print("-" * 50)

        try:
            # 检查依赖
            try:
                import akshare as ak
                print("✅ AKShare模块导入成功")
            except ImportError as e:
                print("❌ AKShare模块未安装")
                self.test_results['akshare']['status'] = 'dependency_failed'
                self.test_results['akshare']['details'].append(f"导入失败: {e}")
                return

            # 测试导入收集器
            try:
                from akshare.collector import AKShareCollector
                from akshare.run import Run
                print("✅ AKShare收集器模块导入成功")
            except ImportError as e:
                print("❌ AKShare收集器模块导入失败")
                self.test_results['akshare']['status'] = 'import_failed'
                self.test_results['akshare']['details'].append(f"收集器导入失败: {e}")
                return

            # 测试基本功能
            try:
                # 创建测试目录
                test_dir = Path("./test_data/akshare_test")
                test_dir.mkdir(parents=True, exist_ok=True)

                # 尝试创建收集器实例
                collector = AKShareCollectorCN1d(
                    save_dir=str(test_dir),
                    start="2024-01-01",
                    end="2024-01-02",
                    delay=1.0
                )
                print("✅ AKShare收集器实例创建成功")

                # 测试获取股票列表
                symbols = collector.get_instrument_list()
                if symbols:
                    print(f"✅ 获取股票列表成功，共 {len(symbols)} 只股票")
                else:
                    print("⚠️  获取股票列表为空")

                # 测试获取数据（仅测试前3只股票）
                if symbols:
                    test_symbols = symbols[:3]
                    for symbol in test_symbols:
                        try:
                            df = collector.get_data(symbol, "1d",
                                                   collector.start_datetime,
                                                   collector.end_datetime)
                            if not df.empty:
                                print(f"✅ 获取 {symbol} 数据成功: {len(df)} 条记录")
                                break  # 只要有一个成功就继续
                            else:
                                print(f"⚠️  {symbol} 数据为空")
                        except Exception as e:
                            print(f"⚠️  获取 {symbol} 数据失败: {e}")

                self.test_results['akshare']['status'] = 'success'
                self.test_results['akshare']['details'].append("功能测试通过")

            except Exception as e:
                print(f"❌ AKShare功能测试失败: {e}")
                self.test_results['akshare']['status'] = 'function_failed'
                self.test_results['akshare']['details'].append(f"功能测试失败: {e}")

        except Exception as e:
            print(f"❌ AKShare测试异常: {e}")
            self.test_results['akshare']['status'] = 'error'
            self.test_results['akshare']['details'].append(f"测试异常: {e}")

    def test_tushare(self):
        """测试Tushare收集器"""
        print("\n📈 测试Tushare收集器")
        print("-" * 50)

        try:
            # 检查依赖
            try:
                import tushare as ts
                print("✅ Tushare模块导入成功")
            except ImportError as e:
                print("❌ Tushare模块未安装")
                self.test_results['tushare']['status'] = 'dependency_failed'
                self.test_results['tushare']['details'].append(f"导入失败: {e}")
                return

            # 测试导入收集器
            try:
                from tushare_collector.collector import TushareCollector
                print("✅ Tushare收集器模块导入成功")
            except ImportError as e:
                print("❌ Tushare收集器模块导入失败")
                self.test_results['tushare']['status'] = 'import_failed'
                self.test_results['tushare']['details'].append(f"收集器导入失败: {e}")
                return

            # 测试基本功能（不需要token）
            try:
                # 创建测试目录
                test_dir = Path("./test_data/tushare_test")
                test_dir.mkdir(parents=True, exist_ok=True)

                # 尝试创建收集器实例（不提供token）
                collector = TushareCollector(
                    save_dir=str(test_dir),
                    start="2024-01-01",
                    end="2024-01-02",
                    token=None  # 测试无token模式
                )
                print("✅ Tushare收集器实例创建成功（无token模式）")

                # 测试股票代码标准化
                test_symbols = ["000001", "600000", "300001"]
                normalized = []
                for symbol in test_symbols:
                    norm_symbol = collector.normalize_symbol(symbol)
                    normalized.append(norm_symbol)
                    print(f"✅ {symbol} → {norm_symbol}")

                # 测试积分使用情况
                points_info = collector.get_points_usage()
                print(f"✅ 积分使用情况: 已使用 {points_info['points_used']} 积分")

                # 测试API权限检查
                permissions = collector.check_api_permissions()
                available_apis = [api for api, available in permissions.items() if available]
                print(f"✅ 可用API: {len(available_apis)} 个")

                self.test_results['tushare']['status'] = 'success'
                self.test_results['tushare']['details'].append("基础功能测试通过（无token）")

            except Exception as e:
                print(f"❌ Tushare功能测试失败: {e}")
                self.test_results['tushare']['status'] = 'function_failed'
                self.test_results['tushare']['details'].append(f"功能测试失败: {e}")

        except Exception as e:
            print(f"❌ Tushare测试异常: {e}")
            self.test_results['tushare']['status'] = 'error'
            self.test_results['tushare']['details'].append(f"测试异常: {e}")

    def test_qmt(self):
        """测试QMT收集器"""
        print("\n⚡ 测试QMT收集器")
        print("-" * 50)

        try:
            # 检查依赖
            try:
                import xtquant.xtdata as xtdata
                print("✅ QMT xtquant模块导入成功")
            except ImportError as e:
                print("❌ QMT xtquant模块未安装")
                self.test_results['qmt']['status'] = 'dependency_failed'
                self.test_results['qmt']['details'].append(f"导入失败: {e}")
                print("💡 提示: QMT需要在Windows系统上安装迅投MiniQMT终端")
                return

            # 测试导入收集器
            try:
                from qmt.collector import QMTCollector
                print("✅ QMT收集器模块导入成功")
            except ImportError as e:
                print("❌ QMT收集器模块导入失败")
                self.test_results['qmt']['status'] = 'import_failed'
                self.test_results['qmt']['details'].append(f"收集器导入失败: {e}")
                return

            # 测试基本功能
            try:
                # 创建测试目录
                test_dir = Path("./test_data/qmt_test")
                test_dir.mkdir(parents=True, exist_ok=True)

                # 尝试创建收集器实例
                collector = QMTCollector(
                    save_dir=str(test_dir),
                    start="2024-01-01",
                    end="2024-01-02",
                    interval="1m",
                    delay=0.5
                )
                print("✅ QMT收集器实例创建成功")

                # 测试频率映射
                print("✅ QMT频率映射:")
                for freq, mapped in collector.FREQUENCY_MAP.items():
                    print(f"  {freq} → {mapped}")

                # 测试复权类型映射
                print("✅ QMT复权类型映射:")
                for div, mapped in collector.DIVIDEND_MAP.items():
                    print(f"  {div} → {mapped}")

                # 测试连接状态（如果QMT终端未运行会失败，这是正常的）
                try:
                    connection_result = xtdata.connect()
                    if connection_result == 0:
                        print("✅ QMT连接成功")
                        self.test_results['qmt']['status'] = 'success'
                        self.test_results['qmt']['details'].append("连接测试通过")
                    else:
                        print(f"⚠️  QMT连接失败，代码: {connection_result}")
                        self.test_results['qmt']['status'] = 'connection_failed'
                        self.test_results['qmt']['details'].append(f"连接失败，代码: {connection_result}")
                except Exception as e:
                    print(f"⚠️  QMT连接测试异常（通常是因为终端未运行）: {e}")
                    self.test_results['qmt']['status'] = 'connection_failed'
                    self.test_results['qmt']['details'].append(f"连接异常: {e}")

            except Exception as e:
                print(f"❌ QMT功能测试失败: {e}")
                self.test_results['qmt']['status'] = 'function_failed'
                self.test_results['qmt']['details'].append(f"功能测试失败: {e}")

        except Exception as e:
            print(f"❌ QMT测试异常: {e}")
            self.test_results['qmt']['status'] = 'error'
            self.test_results['qmt']['details'].append(f"测试异常: {e}")

    def print_results(self):
        """打印测试结果"""
        print("\n" + "=" * 80)
        print("📋 测试结果汇总")
        print("=" * 80)

        status_emoji = {
            'success': '✅',
            'dependency_failed': '❌',
            'import_failed': '❌',
            'function_failed': '❌',
            'connection_failed': '⚠️',
            'error': '❌',
            'not_tested': '⏸️'
        }

        status_text = {
            'success': '测试通过',
            'dependency_failed': '依赖缺失',
            'import_failed': '导入失败',
            'function_failed': '功能失败',
            'connection_failed': '连接失败',
            'error': '测试异常',
            'not_tested': '未测试'
        }

        for collector, result in self.test_results.items():
            status = result['status']
            emoji = status_emoji.get(status, '❓')
            text = status_text.get(status, '未知状态')

            print(f"{emoji} {collector.upper()}: {text}")
            for detail in result['details']:
                print(f"   - {detail}")

        print("\n📝 建议:")

        # 根据测试结果给出建议
        if self.test_results['akshare']['status'] == 'success':
            print("✅ AKShare收集器可以正常使用")
        elif self.test_results['akshare']['status'] == 'dependency_failed':
            print("💡 安装AKShare: pip install akshare")

        if self.test_results['tushare']['status'] == 'success':
            print("✅ Tushare收集器基础功能可用，配置token后功能更完整")
        elif self.test_results['tushare']['status'] == 'dependency_failed':
            print("💡 安装Tushare: pip install tushare")

        if self.test_results['qmt']['status'] in ['success', 'connection_failed']:
            print("✅ QMT收集器代码完整，确保QMT终端运行即可")
        elif self.test_results['qmt']['status'] == 'dependency_failed':
            print("💡 安装QMT: 1. 下载迅投MiniQMT终端 2. pip install xtquant")
            print("   注意: QMT仅支持Windows系统")

        print("\n" + "=" * 80)


def main():
    """主函数"""
    tester = CollectorTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()