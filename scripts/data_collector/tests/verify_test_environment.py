# -*- coding: utf-8 -*-
"""
测试环境验证脚本
验证运行数据下载测试所需的环境和依赖

Author: Claude Code Assistant
Date: 2025-01-10
"""

import sys
import os
import importlib
from pathlib import Path
from typing import Dict, List, Tuple
import json

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))


class TestEnvironmentVerifier:
    """测试环境验证器"""

    def __init__(self):
        self.results = {
            'python_version': self._check_python_version(),
            'dependencies': self._check_dependencies(),
            'data_sources': self._check_data_sources(),
            'environment_vars': self._check_environment_variables(),
            'project_structure': self._check_project_structure()
        }

    def _check_python_version(self) -> Dict[str, any]:
        """检查Python版本"""
        version = sys.version_info
        return {
            'version': f"{version.major}.{version.minor}.{version.micro}",
            'recommended': '3.8+',
            'compatible': version.major >= 3 and version.minor >= 8,
            'details': f"Python {version.major}.{version.minor}.{version.micro}"
        }

    def _check_dependencies(self) -> Dict[str, Dict[str, any]]:
        """检查依赖包"""
        required_packages = {
            'pytest': '测试框架',
            'pandas': '数据处理',
            'numpy': '数值计算',
            'loguru': '日志记录'
        }

        optional_packages = {
            'tushare': 'Tushare数据源',
            'akshare': 'AKShare数据源',
            'xtquant': 'QMT数据源',
            'pytest_json_report': '测试报告生成'
        }

        results = {}

        # 检查必需包
        results['required'] = {}
        for package, description in required_packages.items():
            try:
                module = importlib.import_module(package)
                version = getattr(module, '__version__', 'unknown')
                results['required'][package] = {
                    'available': True,
                    'version': version,
                    'description': description
                }
            except ImportError:
                results['required'][package] = {
                    'available': False,
                    'version': None,
                    'description': description
                }

        # 检查可选包
        results['optional'] = {}
        for package, description in optional_packages.items():
            try:
                module = importlib.import_module(package)
                version = getattr(module, '__version__', 'unknown')
                results['optional'][package] = {
                    'available': True,
                    'version': version,
                    'description': description
                }
            except ImportError:
                results['optional'][package] = {
                    'available': False,
                    'version': None,
                    'description': description
                }

        return results

    def _check_data_sources(self) -> Dict[str, Dict[str, any]]:
        """检查数据源模块"""
        data_sources = {}

        # 检查Tushare
        try:
            from scripts.data_collector.tushare_collector import TushareCollector
            data_sources['tushare'] = {
                'available': True,
                'collector_class': 'TushareCollector',
                'status': '可导入'
            }
        except ImportError as e:
            data_sources['tushare'] = {
                'available': False,
                'error': str(e),
                'status': '导入失败'
            }

        # 检查AKShare
        try:
            from scripts.data_collector.akshare.extended_collector import AKShareExtendedCollector
            data_sources['akshare'] = {
                'available': True,
                'collector_class': 'AKShareExtendedCollector',
                'status': '可导入'
            }
        except ImportError as e:
            data_sources['akshare'] = {
                'available': False,
                'error': str(e),
                'status': '导入失败'
            }

        # 检查QMT
        try:
            from scripts.data_collector.qmt.collector import QMTCollector
            data_sources['qmt'] = {
                'available': True,
                'collector_class': 'QMTCollector',
                'status': '可导入'
            }
        except ImportError as e:
            data_sources['qmt'] = {
                'available': False,
                'error': str(e),
                'status': '导入失败'
            }

        return data_sources

    def _check_environment_variables(self) -> Dict[str, Dict[str, any]]:
        """检查环境变量"""
        env_vars = {
            'TUSHARE_TOKEN': 'Tushare API密钥'
        }

        results = {}
        for var, description in env_vars.items():
            value = os.getenv(var)
            results[var] = {
                'configured': value is not None and len(value) > 0,
                'description': description,
                'value_set': bool(value)
            }

        return results

    def _check_project_structure(self) -> Dict[str, bool]:
        """检查项目结构"""
        base_dir = CUR_DIR.parent.parent
        required_paths = [
            'scripts/data_collector',
            'scripts/data_collector/base.py',
            'scripts/data_collector/tushare_collector/collector.py',
            'scripts/data_collector/akshare/extended_collector.py',
            'scripts/data_collector/qmt/collector.py',
            'scripts/data_collector/tests'
        ]

        results = {}
        for path in required_paths:
            full_path = base_dir / path
            results[path] = full_path.exists()

        return results

    def print_report(self):
        """打印验证报告"""
        print("🔍 数据下载测试环境验证报告")
        print("=" * 50)

        # Python版本检查
        python_info = self.results['python_version']
        status = "✅" if python_info['compatible'] else "❌"
        print(f"\n🐍 Python版本: {status}")
        print(f"   当前版本: {python_info['details']}")
        print(f"   推荐版本: {python_info['recommended']}")

        # 依赖包检查
        print(f"\n📦 依赖包检查:")
        self._print_dependencies_report()

        # 数据源检查
        print(f"\n📊 数据源检查:")
        self._print_data_sources_report()

        # 环境变量检查
        print(f"\n🔑 环境变量检查:")
        self._print_environment_vars_report()

        # 项目结构检查
        print(f"\n📁 项目结构检查:")
        self._print_project_structure_report()

        # 总体评估
        self._print_overall_assessment()

    def _print_dependencies_report(self):
        """打印依赖包报告"""
        deps = self.results['dependencies']

        # 必需包
        print(f"   必需包:")
        for package, info in deps['required'].items():
            status = "✅" if info['available'] else "❌"
            version = f" (v{info['version']})" if info['available'] else ""
            print(f"   {status} {package}{version} - {info['description']}")

        # 可选包
        print(f"   可选包:")
        for package, info in deps['optional'].items():
            status = "✅" if info['available'] else "⚠️"
            version = f" (v{info['version']})" if info['available'] else ""
            print(f"   {status} {package}{version} - {info['description']}")

    def _print_data_sources_report(self):
        """打印数据源报告"""
        sources = self.results['data_sources']

        for source, info in sources.items():
            status = "✅" if info['available'] else "❌"
            print(f"   {status} {source.upper()}: {info['status']}")
            if not info['available'] and 'error' in info:
                print(f"      错误: {info['error']}")

    def _print_environment_vars_report(self):
        """打印环境变量报告"""
        env_vars = self.results['environment_variables']

        for var, info in env_vars.items():
            status = "✅" if info['configured'] else "⚠️"
            print(f"   {status} {var}: {info['description']}")
            if not info['configured']:
                print(f"      未设置，相关测试可能被跳过")

    def _print_project_structure_report(self):
        """打印项目结构报告"""
        structure = self.results['project_structure']

        for path, exists in structure.items():
            status = "✅" if exists else "❌"
            print(f"   {status} {path}")

    def _print_overall_assessment(self):
        """打印总体评估"""
        print(f"\n📋 总体评估:")

        # 计算各项目评分
        python_ok = self.results['python_version']['compatible']

        required_deps = [info['available'] for info in self.results['dependencies']['required'].values()]
        required_deps_ok = all(required_deps) if required_deps else False

        data_sources = list(self.results['data_sources'].values())
        available_sources = sum(1 for ds in data_sources if ds['available'])

        project_files = list(self.results['project_structure'].values())
        project_structure_ok = sum(project_files) / len(project_files) if project_files else 0

        # 生成建议
        suggestions = []

        if not python_ok:
            suggestions.append("升级Python到3.8或更高版本")

        if not required_deps_ok:
            suggestions.append("安装缺失的必需依赖包")

        if available_sources == 0:
            suggestions.append("至少安装一个数据源模块")
        elif available_sources == 1:
            suggestions.append("建议安装多个数据源以进行集成测试")

        missing_files = [path for path, exists in self.results['project_structure'].items() if not exists]
        if missing_files:
            suggestions.append(f"检查项目结构，缺失文件: {len(missing_files)}个")

        # 输出建议
        if suggestions:
            print("   ⚠️  需要改进:")
            for i, suggestion in enumerate(suggestions, 1):
                print(f"   {i}. {suggestion}")
        else:
            print("   ✅ 环境配置良好，可以运行测试")

        # 运行建议
        print(f"\n🚀 运行建议:")
        if available_sources > 0:
            print("   运行所有测试: python run_data_tests.py")
            print("   运行特定数据源: python run_data_tests.py --sources tushare akshare qmt")
        else:
            print("   请先解决环境问题，然后重新运行此验证脚本")

    def save_report(self, filename: str = None):
        """保存验证报告"""
        if filename is None:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"env_verification_{timestamp}.json"

        report_file = CUR_DIR / filename
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        print(f"\n📄 详细报告已保存: {report_file}")


def main():
    """主函数"""
    verifier = TestEnvironmentVerifier()
    verifier.print_report()
    verifier.save_report()


if __name__ == "__main__":
    main()