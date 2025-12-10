#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare测试运行器
统一管理所有Tushare相关测试的执行、报告和结果分析
遵循TDD原则，提供完整的测试工作流程管理
"""

import pytest
import sys
import os
import time
import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))
sys.path.append(str(CUR_DIR.parent.parent / "tushare"))

from test_data_manager import TestDataManager


class TushareTestRunner:
    """Tushare测试运行器"""

    def __init__(self, test_dir: Optional[str] = None, report_dir: Optional[str] = None):
        """
        初始化测试运行器

        Args:
            test_dir: 测试目录
            report_dir: 报告输出目录
        """
        self.test_dir = Path(test_dir) if test_dir else CUR_DIR
        self.report_dir = Path(report_dir) if report_dir else self.test_dir / "reports"
        self.report_dir.mkdir(exist_ok=True)

        # 初始化数据管理器
        self.data_manager = TestDataManager()

        # 测试配置
        self.test_config = {
            'test_files': {
                'unit_tests': [
                    'test_collector_unit.py',
                    'test_board_collector_unit.py'
                ],
                'integration_tests': [
                    'test_integration.py'
                ],
                'e2e_tests': [
                    'test_e2e.py'
                ],
                'performance_tests': [
                    'test_performance.py'
                ]
            },
            'pytest_options': {
                'default': ['-v', '--tb=short'],
                'coverage': ['--cov=collector', '--cov=board_collector', '--cov-report=html'],
                'html_report': ['--html={report_file}', '--self-contained-html'],
                'junit_report': ['--junit-xml={report_file}'],
                'real_data_only': ['-m', 'real_data'],
                'skip_slow': ['-m', 'not slow']
            },
            'test_marks': {
                'unit': 'unit',
                'integration': 'integration',
                'e2e': 'e2e',
                'performance': 'performance',
                'real_data': 'real_data',
                'slow': 'slow'
            }
        }

    def run_test_suite(self, test_type: str = 'all', **kwargs) -> Dict[str, Any]:
        """
        运行测试套件

        Args:
            test_type: 测试类型 ('unit', 'integration', 'e2e', 'performance', 'all')
            **kwargs: 额外的测试参数

        Returns:
            测试结果报告
        """
        logger.info(f"开始运行测试套件: {test_type}")

        # 准备测试文件
        test_files = self._prepare_test_files(test_type)

        if not test_files:
            logger.error(f"没有找到测试文件: {test_type}")
            return {'success': False, 'error': f'没有找到测试文件: {test_type}'}

        # 准备pytest命令
        pytest_cmd = self._build_pytest_command(test_files, test_type, **kwargs)

        # 运行测试
        start_time = time.time()
        result = self._execute_pytest(pytest_cmd)
        execution_time = time.time() - start_time

        # 生成测试报告
        report = self._generate_test_report(result, test_type, execution_time, **kwargs)

        # 保存报告
        self._save_test_report(report, test_type)

        logger.info(f"测试套件完成: {test_type}, 耗时: {execution_time:.2f}s")

        return report

    def _prepare_test_files(self, test_type: str) -> List[str]:
        """准备测试文件列表"""
        if test_type == 'all':
            test_files = []
            for files in self.test_config['test_files'].values():
                test_files.extend(files)
        else:
            test_files = self.test_config['test_files'].get(f'{test_type}_tests', [])

        # 转换为完整路径
        return [str(self.test_dir / f) for f in test_files if (self.test_dir / f).exists()]

    def _build_pytest_command(self, test_files: List[str], test_type: str, **kwargs) -> List[str]:
        """构建pytest命令"""
        cmd = [sys.executable, '-m', 'pytest']

        # 添加测试文件
        cmd.extend(test_files)

        # 添加默认选项
        cmd.extend(self.test_config['pytest_options']['default'])

        # 根据测试类型添加特定选项
        if test_type in ['unit', 'integration']:
            # 单元测试和集成测试跳过慢速测试
            if not kwargs.get('include_slow', False):
                cmd.extend(self.test_config['pytest_options']['skip_slow'])

        if test_type == 'performance':
            # 性能测试包含特定标记
            cmd.extend(['-m', 'performance'])

        # 添加覆盖率报告
        if kwargs.get('coverage', False):
            cmd.extend(self.test_config['pytest_options']['coverage'])

        # 添加HTML报告
        if kwargs.get('html_report', False):
            html_file = self.report_dir / f'test_report_{test_type}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.html'
            cmd.extend([opt.format(report_file=html_file) for opt in self.test_config['pytest_options']['html_report']])

        # 添加JUnit报告
        if kwargs.get('junit_report', False):
            junit_file = self.report_dir / f'test_results_{test_type}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xml'
            cmd.extend([opt.format(report_file=junit_file) for opt in self.test_config['pytest_options']['junit_report']])

        # 添加自定义标记
        if kwargs.get('real_data_only', False):
            cmd.extend(self.test_config['pytest_options']['real_data_only'])

        # 添加自定义参数
        if 'extra_args' in kwargs:
            cmd.extend(kwargs['extra_args'])

        return cmd

    def _execute_pytest(self, pytest_cmd: List[str]) -> subprocess.CompletedProcess:
        """执行pytest命令"""
        logger.info(f"执行命令: {' '.join(pytest_cmd)}")

        # 设置环境变量
        env = os.environ.copy()
        env['PYTHONPATH'] = str(CUR_DIR.parent.parent) + ':' + env.get('PYTHONPATH', '')

        try:
            result = subprocess.run(
                pytest_cmd,
                cwd=self.test_dir,
                capture_output=True,
                text=True,
                env=env,
                timeout=1800  # 30分钟超时
            )
            return result
        except subprocess.TimeoutExpired:
            logger.error("测试执行超时")
            return subprocess.CompletedProcess(pytest_cmd, 1, '', 'Test execution timeout')
        except Exception as e:
            logger.error(f"测试执行异常: {e}")
            return subprocess.CompletedProcess(pytest_cmd, 1, '', str(e))

    def _generate_test_report(self, result: subprocess.CompletedProcess, test_type: str,
                            execution_time: float, **kwargs) -> Dict[str, Any]:
        """生成测试报告"""
        # 解析测试结果
        test_summary = self._parse_test_output(result.stdout, result.stderr)

        report = {
            'timestamp': datetime.now().isoformat(),
            'test_type': test_type,
            'execution_time': execution_time,
            'success': result.returncode == 0,
            'command': ' '.join(result.args),
            'exit_code': result.returncode,
            'test_summary': test_summary,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'environment': self._get_test_environment(),
            'data_manager_info': self.data_manager.get_cache_info()
        }

        return report

    def _parse_test_output(self, stdout: str, stderr: str) -> Dict[str, Any]:
        """解析pytest输出"""
        summary = {
            'total_tests': 0,
            'passed': 0,
            'failed': 0,
            'skipped': 0,
            'errors': 0,
            'duration': 0.0,
            'test_details': []
        }

        # 解析测试摘要行（通常在输出末尾）
        lines = stdout.split('\n')
        for line in lines:
            if 'passed' in line and 'failed' in line or 'skipped' in line:
                # 示例行: "5 passed, 2 failed, 1 skipped in 10.23s"
                try:
                    parts = line.split(' in ')
                    if len(parts) >= 2:
                        duration_part = parts[1].strip()
                        if 's' in duration_part:
                            summary['duration'] = float(duration_part.replace('s', '').strip())

                    results_part = parts[0]
                    for item in results_part.split(', '):
                        item = item.strip()
                        if 'passed' in item:
                            summary['passed'] = int(item.split()[0])
                        elif 'failed' in item:
                            summary['failed'] = int(item.split()[0])
                        elif 'skipped' in item:
                            summary['skipped'] = int(item.split()[0])
                        elif 'error' in item.lower():
                            summary['errors'] = int(item.split()[0])

                    summary['total_tests'] = summary['passed'] + summary['failed'] + summary['skipped'] + summary['errors']

                except (ValueError, IndexError):
                    logger.warning(f"无法解析测试摘要行: {line}")

        return summary

    def _get_test_environment(self) -> Dict[str, Any]:
        """获取测试环境信息"""
        return {
            'python_version': sys.version,
            'platform': sys.platform,
            'working_directory': str(Path.cwd()),
            'test_directory': str(self.test_dir),
            'report_directory': str(self.report_dir),
            'environment_variables': {
                'TUSHARE_TOKEN': '***' if os.getenv('TUSHARE_TOKEN') else None,
                'TUSHARE_POINTS_LEVEL': os.getenv('TUSHARE_POINTS_LEVEL'),
                'PYTHONPATH': os.getenv('PYTHONPATH')
            }
        }

    def _save_test_report(self, report: Dict[str, Any], test_type: str):
        """保存测试报告"""
        # 保存JSON格式报告
        json_file = self.report_dir / f'test_report_{test_type}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        # 保存最新报告副本
        latest_file = self.report_dir / f'latest_test_report_{test_type}.json'
        with open(latest_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        logger.info(f"测试报告已保存到: {json_file}")

    def run_all_tests(self, **kwargs) -> Dict[str, Any]:
        """运行所有类型的测试"""
        logger.info("开始运行全部测试套件")

        all_results = {}
        total_start_time = time.time()

        test_types = ['unit', 'integration', 'performance']

        # 根据参数决定是否包含端到端测试
        if kwargs.get('include_e2e', False):
            test_types.append('e2e')

        for test_type in test_types:
            logger.info(f"\n{'='*60}")
            logger.info(f"运行 {test_type} 测试")
            logger.info(f"{'='*60}")

            try:
                result = self.run_test_suite(test_type, **kwargs)
                all_results[test_type] = result
            except Exception as e:
                logger.error(f"运行 {test_type} 测试时出现异常: {e}")
                all_results[test_type] = {
                    'success': False,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                }

        total_execution_time = time.time() - total_start_time

        # 生成总体报告
        overall_report = {
            'timestamp': datetime.now().isoformat(),
            'total_execution_time': total_execution_time,
            'test_results': all_results,
            'summary': self._generate_overall_summary(all_results),
            'environment': self._get_test_environment()
        }

        # 保存总体报告
        overall_file = self.report_dir / f'overall_test_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        with open(overall_file, 'w', encoding='utf-8') as f:
            json.dump(overall_report, f, ensure_ascii=False, indent=2)

        logger.info(f"\n{'='*60}")
        logger.info(f"全部测试完成，总耗时: {total_execution_time:.2f}s")
        logger.info(f"总体报告: {overall_file}")
        logger.info(f"{'='*60}")

        return overall_report

    def _generate_overall_summary(self, all_results: Dict[str, Any]) -> Dict[str, Any]:
        """生成总体测试摘要"""
        summary = {
            'total_test_types': len(all_results),
            'successful_test_types': sum(1 for r in all_results.values() if r.get('success', False)),
            'total_tests': 0,
            'total_passed': 0,
            'total_failed': 0,
            'total_skipped': 0,
            'total_errors': 0,
            'test_type_details': {}
        }

        for test_type, result in all_results.items():
            if 'test_summary' in result:
                test_summary = result['test_summary']
                summary['total_tests'] += test_summary.get('total_tests', 0)
                summary['total_passed'] += test_summary.get('passed', 0)
                summary['total_failed'] += test_summary.get('failed', 0)
                summary['total_skipped'] += test_summary.get('skipped', 0)
                summary['total_errors'] += test_summary.get('errors', 0)

                summary['test_type_details'][test_type] = {
                    'success': result.get('success', False),
                    'tests': test_summary.get('total_tests', 0),
                    'passed': test_summary.get('passed', 0),
                    'failed': test_summary.get('failed', 0),
                    'execution_time': result.get('execution_time', 0)
                }

        # 计算成功率
        if summary['total_tests'] > 0:
            summary['success_rate'] = summary['total_passed'] / summary['total_tests']
        else:
            summary['success_rate'] = 0.0

        return summary

    def cleanup_test_data(self, days_old: int = 7) -> Dict[str, Any]:
        """清理旧的测试数据和报告"""
        logger.info(f"清理 {days_old} 天前的测试数据")

        # 清理过期的测试数据
        cleaned_datasets = self.data_manager.cleanup_expired_data()

        # 清理旧的测试报告
        cutoff_date = datetime.now().timestamp() - (days_old * 24 * 3600)
        cleaned_reports = 0

        for report_file in self.report_dir.glob('test_report_*.json'):
            if report_file.stat().st_mtime < cutoff_date:
                try:
                    report_file.unlink()
                    cleaned_reports += 1
                except Exception as e:
                    logger.warning(f"删除报告文件失败: {report_file}, 错误: {e}")

        cleanup_report = {
            'timestamp': datetime.now().isoformat(),
            'cleaned_datasets': cleaned_datasets,
            'cleaned_reports': cleaned_reports,
            'days_old': days_old
        }

        logger.info(f"清理完成: {cleaned_datasets} 个数据集, {cleaned_reports} 个报告文件")

        return cleanup_report


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description='Tushare测试运行器')
    parser.add_argument('test_type', nargs='?', default='all',
                       choices=['unit', 'integration', 'e2e', 'performance', 'all'],
                       help='测试类型')
    parser.add_argument('--coverage', action='store_true', help='生成覆盖率报告')
    parser.add_argument('--html-report', action='store_true', help='生成HTML报告')
    parser.add_argument('--junit-report', action='store_true', help='生成JUnit报告')
    parser.add_argument('--real-data-only', action='store_true', help='只运行需要真实数据的测试')
    parser.add_argument('--include-slow', action='store_true', help='包含慢速测试')
    parser.add_argument('--include-e2e', action='store_true', help='包含端到端测试')
    parser.add_argument('--cleanup', type=int, metavar='DAYS', help='清理指定天数前的测试数据')
    parser.add_argument('--report-dir', type=str, help='报告输出目录')

    args = parser.parse_args()

    # 初始化测试运行器
    runner = TushareTestRunner(report_dir=args.report_dir)

    if args.cleanup:
        # 清理测试数据
        runner.cleanup_test_data(args.cleanup)
        return

    # 运行测试
    kwargs = {
        'coverage': args.coverage,
        'html_report': args.html_report,
        'junit_report': args.junit_report,
        'real_data_only': args.real_data_only,
        'include_slow': args.include_slow,
        'include_e2e': args.include_e2e
    }

    if args.test_type == 'all':
        result = runner.run_all_tests(**kwargs)
    else:
        result = runner.run_test_suite(args.test_type, **kwargs)

    # 输出结果摘要
    if 'summary' in result:
        summary = result['summary']
        print(f"\n📊 测试摘要:")
        print(f"  总测试数: {summary.get('total_tests', 0)}")
        print(f"  通过: {summary.get('total_passed', 0)}")
        print(f"  失败: {summary.get('total_failed', 0)}")
        print(f"  跳过: {summary.get('total_skipped', 0)}")
        print(f"  成功率: {summary.get('success_rate', 0):.1%}")
        print(f"  总耗时: {result.get('total_execution_time', 0):.2f}s")

    # 设置退出码
    exit_code = 0 if result.get('success', False) else 1
    sys.exit(exit_code)


if __name__ == '__main__':
    main()