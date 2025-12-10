# -*- coding: utf-8 -*-
"""
数据下载功能测试运行器
一键运行所有数据下载相关测试，生成综合报告

Author: Claude Code Assistant
Date: 2025-01-10
"""

import sys
import os
import subprocess
import json
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import argparse

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

try:
    import pytest
    PYTEST_AVAILABLE = True
except ImportError:
    print("pytest未安装，请运行: pip install pytest")
    PYTEST_AVAILABLE = False


class DataTestRunner:
    """数据测试运行器"""

    def __init__(self, test_dir: str = None):
        self.test_dir = Path(test_dir) if test_dir else CUR_DIR
        self.results = {}
        self.start_time = None
        self.end_time = None

    def run_all_tests(self, sources: List[str] = None, test_types: List[str] = None) -> Dict:
        """运行所有数据下载测试"""
        self.start_time = datetime.now()

        print("🚀 开始运行数据下载功能测试套件")
        print(f"测试目录: {self.test_dir}")
        print(f"开始时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)

        # 确定要运行的测试文件
        test_files = self._get_test_files(sources, test_types)

        if not test_files:
            print("❌ 没有找到符合条件的测试文件")
            return {}

        # 运行测试
        for test_file in test_files:
            print(f"\n📋 运行测试文件: {test_file.name}")
            print("-" * 40)

            result = self._run_single_test(test_file)
            self.results[test_file.name] = result

            self._print_test_summary(test_file.name, result)

        self.end_time = datetime.now()
        self._print_final_report()

        return self.results

    def _get_test_files(self, sources: List[str] = None, test_types: List[str] = None) -> List[Path]:
        """获取要运行的测试文件"""
        test_files = []

        # 所有可用的测试文件
        all_test_files = {
            'integration': 'test_data_download_integration.py',
            'tushare': 'test_data_download_integration.py',
            'akshare': 'test_akshare_specific.py',
            'qmt': 'test_qmt_specific.py',
            'validation': 'test_data_file_validation.py',
            'multi_source': 'test_multi_source_integration.py'
        }

        # 根据条件筛选测试文件
        if sources:
            # 按数据源筛选
            if 'tushare' in sources:
                test_files.append(self.test_dir / all_test_files['integration'])
                test_files.append(self.test_dir / all_test_files['tushare'])
            if 'akshare' in sources:
                test_files.append(self.test_dir / all_test_files['integration'])
                test_files.append(self.test_dir / all_test_files['akshare'])
            if 'qmt' in sources:
                test_files.append(self.test_dir / all_test_files['integration'])
                test_files.append(self.test_dir / all_test_files['qmt'])
        elif test_types:
            # 按测试类型筛选
            if 'integration' in test_types:
                test_files.append(self.test_dir / all_test_files['integration'])
            if 'specific' in test_types:
                test_files.extend([
                    self.test_dir / all_test_files['akshare'],
                    self.test_dir / all_test_files['qmt']
                ])
            if 'validation' in test_types:
                test_files.append(self.test_dir / all_test_files['validation'])
            if 'multi_source' in test_types:
                test_files.append(self.test_dir / all_test_files['multi_source'])
        else:
            # 运行所有测试文件
            test_files = [
                self.test_dir / all_test_files['integration'],
                self.test_dir / all_test_files['akshare'],
                self.test_dir / all_test_files['qmt'],
                self.test_dir / all_test_files['validation'],
                self.test_dir / all_test_files['multi_source']
            ]

        # 去重并检查文件存在性
        unique_files = []
        for file_path in test_files:
            if file_path.exists() and file_path not in unique_files:
                unique_files.append(file_path)

        return unique_files

    def _run_single_test(self, test_file: Path) -> Dict:
        """运行单个测试文件"""
        if not PYTEST_AVAILABLE:
            return {
                'success': False,
                'error': 'pytest not available',
                'duration': 0,
                'tests': 0,
                'failures': 0,
                'skipped': 0
            }

        try:
            # 构建pytest命令
            cmd = [
                sys.executable, '-m', 'pytest',
                str(test_file),
                '-v',
                '--tb=short',
                '--json-report',
                f'--json-report-file={test_file.with_suffix(".json")}'
            ]

            # 执行测试
            start_time = time.time()
            result = subprocess.run(
                cmd,
                cwd=str(self.test_dir.parent.parent),
                capture_output=True,
                text=True,
                timeout=600  # 10分钟超时
            )
            end_time = time.time()

            # 解析结果
            duration = end_time - start_time
            success = result.returncode == 0

            # 尝试读取JSON报告
            json_file = test_file.with_suffix(".json")
            json_data = {}

            if json_file.exists():
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        json_data = json.load(f)
                except:
                    pass

            # 提取测试统计信息
            if json_data.get('summary'):
                summary = json_data['summary']
                tests_run = summary.get('total', 0)
                failures = summary.get('failed', 0)
                skipped = summary.get('skipped', 0)
                passed = summary.get('passed', 0)
            else:
                # 从stdout解析
                tests_run = self._parse_test_count(result.stdout)
                failures = self._parse_failure_count(result.stdout)
                skipped = self._parse_skipped_count(result.stdout)
                passed = tests_run - failures - skipped

            # 清理JSON文件
            if json_file.exists():
                json_file.unlink()

            return {
                'success': success,
                'duration': duration,
                'tests': tests_run,
                'passed': passed,
                'failures': failures,
                'skipped': skipped,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }

        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'error': 'timeout',
                'duration': 600,
                'tests': 0,
                'failures': 0,
                'skipped': 0
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'duration': 0,
                'tests': 0,
                'failures': 0,
                'skipped': 0
            }

    def _parse_test_count(self, output: str) -> int:
        """从输出中解析测试数量"""
        import re
        patterns = [
            r'(\d+) tests? ran',
            r'(\d+) passed',
            r'=== test session starts ===.*?(\d+) collected'
        ]

        for pattern in patterns:
            match = re.search(pattern, output, re.MULTILINE | re.DOTALL)
            if match:
                return int(match.group(1))

        return 0

    def _parse_failure_count(self, output: str) -> int:
        """从输出中解析失败数量"""
        import re
        patterns = [
            r'(\d+) failed',
            r'(\d+) failures?'
        ]

        for pattern in patterns:
            match = re.search(pattern, output)
            if match:
                return int(match.group(1))

        return 0

    def _parse_skipped_count(self, output: str) -> int:
        """从输出中解析跳过数量"""
        import re
        patterns = [
            r'(\d+) skipped',
            r'(\d+) skips?'
        ]

        for pattern in patterns:
            match = re.search(pattern, output)
            if match:
                return int(match.group(1))

        return 0

    def _print_test_summary(self, test_name: str, result: Dict):
        """打印单个测试的摘要"""
        status = "✅ 通过" if result['success'] else "❌ 失败"
        duration = result['duration']

        print(f"状态: {status}")
        print(f"耗时: {duration:.2f}秒")
        print(f"测试: {result['tests']} 个")
        print(f"通过: {result['passed']} 个")
        print(f"失败: {result['failures']} 个")
        print(f"跳过: {result['skipped']} 个")

        if 'error' in result:
            print(f"错误: {result['error']}")

        if result['failures'] > 0:
            print("失败详情:")
            # 简化显示失败信息
            lines = result.get('stdout', '').split('\n')
            for line in lines:
                if 'FAILED' in line:
                    print(f"  - {line.strip()}")

    def _print_final_report(self):
        """打印最终报告"""
        duration = (self.end_time - self.start_time).total_seconds()

        print("\n" + "=" * 60)
        print("📊 测试完成 - 综合报告")
        print(f"结束时间: {self.end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"总耗时: {duration:.2f}秒")
        print("=" * 60)

        # 汇总统计
        total_tests = sum(r['tests'] for r in self.results.values())
        total_passed = sum(r['passed'] for r in self.results.values())
        total_failures = sum(r['failures'] for r in self.results.values())
        total_skipped = sum(r['skipped'] for r in self.results.values())
        successful_files = sum(1 for r in self.results.values() if r['success'])

        print(f"\n📈 总体统计:")
        print(f"  测试文件: {len(self.results)} 个")
        print(f"  成功文件: {successful_files} 个")
        print(f"  总测试数: {total_tests} 个")
        print(f"  通过: {total_passed} 个")
        print(f"  失败: {total_failures} 个")
        print(f"  跳过: {total_skipped} 个")

        if total_tests > 0:
            success_rate = (total_passed / total_tests) * 100
            file_success_rate = (successful_files / len(self.results)) * 100

            print(f"\n📊 成功率:")
            print(f"  测试成功率: {success_rate:.1f}%")
            print(f"  文件成功率: {file_success_rate:.1f}%")

        # 各文件详细结果
        print(f"\n📋 详细结果:")
        for test_name, result in self.results.items():
            status = "✅" if result['success'] else "❌"
            print(f"  {status} {test_name}: {result['tests']} tests, "
                  f"{result['passed']} passed, {result['failures']} failed")

        # 建议
        print(f"\n💡 建议:")
        if total_failures > 0:
            print("  - 检查失败的测试，确认是环境问题还是代码问题")
        if total_skipped > 0:
            print("  - 部分测试被跳过，可能是缺少依赖或环境配置")
        if success_rate < 80:
            print("  - 成功率偏低，建议检查环境配置和数据源连接")
        else:
            print("  - 测试结果良好，数据下载功能基本正常")

        # 保存报告
        self._save_report()

    def _save_report(self):
        """保存测试报告"""
        report_file = self.test_dir / f"test_report_{self.start_time.strftime('%Y%m%d_%H%M%S')}.json"

        report_data = {
            'test_time': {
                'start': self.start_time.isoformat(),
                'end': self.end_time.isoformat(),
                'duration': (self.end_time - self.start_time).total_seconds()
            },
            'summary': {
                'total_files': len(self.results),
                'successful_files': sum(1 for r in self.results.values() if r['success']),
                'total_tests': sum(r['tests'] for r in self.results.values()),
                'total_passed': sum(r['passed'] for r in self.results.values()),
                'total_failures': sum(r['failures'] for r in self.results.values()),
                'total_skipped': sum(r['skipped'] for r in self.results.values())
            },
            'details': self.results
        }

        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
            print(f"\n📄 详细报告已保存: {report_file}")
        except Exception as e:
            print(f"\n⚠️  保存报告失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='数据下载功能测试运行器')
    parser.add_argument('--sources', nargs='+',
                       choices=['tushare', 'akshare', 'qmt'],
                       help='指定要测试的数据源')
    parser.add_argument('--types', nargs='+',
                       choices=['integration', 'specific', 'validation', 'multi_source'],
                       help='指定要运行的测试类型')
    parser.add_argument('--test-dir', type=str,
                       help='测试目录路径')

    args = parser.parse_args()

    # 创建测试运行器
    runner = DataTestRunner(args.test_dir)

    # 运行测试
    results = runner.run_all_tests(args.sources, args.types)

    # 根据结果设置退出码
    total_failures = sum(r['failures'] for r in results.values())
    if total_failures > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()