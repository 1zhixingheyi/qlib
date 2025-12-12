#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare统一下载器 - 集成版
==========================

集成了download_utils.py的AKShare下载器，提供统一的进度显示和数据预览功能。

特性：
- 🎯 集成download_utils.py的完整功能
- 📊 实时数据预览和质量检查
- 📈 详细进度显示和性能监控
- 🔄 智能重试和错误处理
- 📁 自动数据分类和索引
- ⚡ 多频率数据下载策略

使用方式：
    # 基础使用
    python akshare_unified_downloader.py --categories 指数数据 宏观数据

    # 指定股票下载
    python akshare_unified_downloader.py --symbols 000001 000002 --frequency 1m

    # 高频数据下载
    python akshare_unified_downloader.py --high-freq --years 3

作者: Claude Code AI Assistant
版本: v2.0 (集成版)
更新时间: 2025-12-11
"""

import os
import sys
import time
import json
import argparse
import logging
import warnings
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union

import pandas as pd
import numpy as np
import akshare as ak

# 禁用警告
warnings.filterwarnings("ignore")

# 添加上级目录到路径，导入download_utils
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from download_utils import (
        ProgressManager,
        create_progress_manager,
        ProgressLevel,
        ProgressConfig,
        PreviewLevel
    )
    INTEGRATED_UTILS = True
    print("✅ 已集成download_utils.py - 支持进度显示和数据预览")
except ImportError as e:
    INTEGRATED_UTILS = False
    print(f"⚠️ 未集成download_utils.py: {e}")
    print("   使用基础进度显示功能")


class AKShareUnifiedDownloader:
    """AKShare统一下载器 - 集成版"""

    def __init__(self, data_dir: str = "./akshare_unified_data",
                 progress_level: str = "detailed"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 创建进度管理器
        if INTEGRATED_UTILS:
            try:
                self.progress_manager = create_progress_manager(
                    level=progress_level,
                    logger=self._setup_logger()
                )
                print(f"📊 进度管理器: {progress_level} 模式")
            except Exception as e:
                print(f"⚠️ 创建进度管理器失败: {e}")
                self.progress_manager = None
        else:
            self.progress_manager = None

        # 创建目录结构
        self._setup_directories()

        # 数据接口配置
        self._setup_interfaces()

        # 下载配置
        self.config = {
            'max_workers': 8,
            'retry_times': 3,
            'request_delay': 0.5,
            'high_freq_periods': ['1m', '5m', '15m', '30m', '60m'],
            'high_freq_years': 3,
            'save_format': 'csv',
            'enable_quality_check': True
        }

        # 统计信息
        self.stats = {
            'start_time': None,
            'end_time': None,
            'total_requests': 0,
            'successful_downloads': 0,
            'failed_downloads': 0,
            'total_rows': 0,
            'total_size_mb': 0,
            'categories_downloaded': [],
            'errors': []
        }

    def _setup_logger(self):
        """设置日志记录器"""
        logger = logging.getLogger('akshare_downloader')
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    def _setup_directories(self):
        """创建目录结构"""
        categories = [
            "股票数据", "期货数据", "基金数据", "指数数据",
            "宏观数据", "板块数据", "债券数据"
        ]

        for category in categories:
            category_dir = self.data_dir / category
            category_dir.mkdir(exist_ok=True)

            # 为股票数据创建频率子目录
            if category == "股票数据":
                for freq in ['daily', '1m', '5m', '15m', '30m', '60m', 'weekly', 'monthly']:
                    (category_dir / freq).mkdir(exist_ok=True)

        # 创建报告目录
        (self.data_dir / "reports").mkdir(exist_ok=True)

        print(f"📁 数据目录: {self.data_dir}")

    def _setup_interfaces(self):
        """设置数据接口配置"""
        self.interfaces = {
            # 股票数据接口
            "股票数据": [
                {
                    'name': 'stock_zh_a_hist',
                    'func': ak.stock_zh_a_hist,
                    'params': {'period': 'daily', 'adjust': 'qfq'},
                    'required': ['symbol'],
                    'description': 'A股历史行情数据'
                },
                {
                    'name': 'stock_zh_index_daily',
                    'func': ak.stock_zh_index_daily,
                    'params': {},
                    'required': ['symbol'],
                    'description': '指数历史行情数据'
                }
            ],
            # 宏观数据接口
            "宏观数据": [
                {
                    'name': 'macro_china_cpi',
                    'func': ak.macro_china_cpi,
                    'params': {},
                    'required': [],
                    'description': '中国CPI数据'
                },
                {
                    'name': 'macro_china_gdp',
                    'func': ak.macro_china_gdp,
                    'params': {},
                    'required': [],
                    'description': '中国GDP数据'
                }
            ],
            # 指数数据接口
            "指数数据": [
                {
                    'name': 'stock_zh_index_daily',
                    'func': ak.stock_zh_index_daily,
                    'params': {},
                    'required': ['symbol'],
                    'description': '指数历史数据'
                }
            ]
        }

    def _download_interface(self, interface_info: Dict, symbol: str = None) -> Optional[pd.DataFrame]:
        """下载单个接口数据"""
        interface_name = interface_info['name']
        func = interface_info['func']
        base_params = interface_info['params'].copy()

        # 添加必需参数
        for param in interface_info.get('required', []):
            if param == 'symbol' and symbol:
                base_params['symbol'] = symbol
            elif param == 'symbol' and not symbol:
                return None

        # 添加日期参数（如果适用）
        if interface_name == 'stock_zh_a_hist':
            end_date = datetime.now().strftime('%Y%m%d')
            # 根据频率确定开始日期
            if symbol and symbol in ['000001', '000002', '600000']:  # 测试股票使用较短时间范围
                start_date = (datetime.now() - timedelta(days=30)).strftime('%Y%m%d')
            else:
                start_date = (datetime.now() - timedelta(days=365 * self.config['high_freq_years'])).strftime('%Y%m%d')

            base_params['start_date'] = start_date
            base_params['end_date'] = end_date

        # 重试下载
        for attempt in range(self.config['retry_times']):
            try:
                self.stats['total_requests'] += 1
                df = func(**base_params)

                if df is not None and not df.empty:
                    return df
                else:
                    print(f"⚠️ {interface_name} 返回空数据 (尝试 {attempt + 1})")

            except Exception as e:
                print(f"❌ {interface_name} 失败 (尝试 {attempt + 1}): {str(e)[:100]}")
                if attempt < self.config['retry_times'] - 1:
                    time.sleep(self.config['retry_delay'] * (2 ** attempt))

        self.stats['failed_downloads'] += 1
        return None

    def _save_data(self, df: pd.DataFrame, category: str, interface_name: str,
                   symbol: str = None, frequency: str = None) -> str:
        """保存数据到文件"""
        try:
            # 确定文件名和路径
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

            if symbol:
                safe_symbol = symbol.replace('.', '_')
                filename = f"{interface_name}_{safe_symbol}_{timestamp}.csv"
            else:
                filename = f"{interface_name}_{timestamp}.csv"

            # 确定保存目录
            if category == "股票数据" and frequency:
                if frequency in self.config['high_freq_periods']:
                    save_dir = self.data_dir / category / frequency
                else:
                    save_dir = self.data_dir / category / "daily"
            else:
                save_dir = self.data_dir / category

            save_dir.mkdir(exist_ok=True)
            filepath = save_dir / filename

            # 保存数据
            df.to_csv(filepath, index=False, encoding='utf-8-sig')

            # 更新统计
            file_size_mb = filepath.stat().st_size / (1024 * 1024)
            self.stats['successful_downloads'] += 1
            self.stats['total_rows'] += len(df)
            self.stats['total_size_mb'] += file_size_mb

            return str(filepath)

        except Exception as e:
            print(f"❌ 保存数据失败: {e}")
            return ""

    def _show_progress(self, current: int, total: int, item_name: str = ""):
        """显示进度信息"""
        if self.progress_manager:
            # 使用集成的进度管理器
            progress_pct = (current / total) * 100 if total > 0 else 0
            self.progress_manager.show_progress(current, total, item_name)
        else:
            # 基础进度显示
            print(f"📈 进度: {current}/{total} ({progress_pct:.1f}%) - {item_name}")

    def _show_data_preview(self, df: pd.DataFrame, item_name: str, data_source: str):
        """显示数据预览"""
        if self.progress_manager and df is not None and not df.empty:
            try:
                # 使用集成的数据预览功能
                self.progress_manager.show_data_preview(
                    stock_code=item_name,
                    period="unknown",  # AKShare数据频率未知时使用默认值
                    dataframe=df,
                    source=f"AKShare-{data_source}"
                )
            except Exception as e:
                print(f"⚠️ 数据预览失败: {e}")

    def download_category(self, category: str, symbols: List[str] = None,
                         limit: int = None) -> Dict[str, Any]:
        """下载指定分类的数据"""
        print(f"\n📥 开始下载分类: {category}")

        if category not in self.interfaces:
            print(f"❌ 不支持的分类: {category}")
            return {}

        interfaces = self.interfaces[category]
        if limit:
            interfaces = interfaces[:limit]

        results = {}

        for i, interface_info in enumerate(interfaces, 1):
            self._show_progress(i, len(interfaces), f"接口: {interface_info['name']}")

            try:
                # 下载接口数据
                if category == "股票数据" and symbols:
                    # 股票数据需要为每个股票下载
                    stock_results = {}
                    for j, symbol in enumerate(symbols[:10]):  # 限制数量用于测试
                        print(f"  📊 下载股票: {symbol}")
                        df = self._download_interface(interface_info, symbol)

                        if df is not None:
                            # 数据预览（只显示前几只股票）
                            if j < 5:  # 只显示前5只股票的详细预览
                                self._show_data_preview(df, symbol, category)

                            file_path = self._save_data(df, category, interface_info['name'], symbol)
                            stock_results[symbol] = {
                                'status': 'success',
                                'rows': len(df),
                                'file_path': file_path
                            }

                        # 更新进度
                        self._show_progress(j + 1, len(symbols), f"股票: {symbol}")

                        # 请求延迟
                        time.sleep(self.config['request_delay'])

                    results[interface_info['name']] = stock_results
                else:
                    # 其他分类数据直接下载
                    df = self._download_interface(interface_info)

                    if df is not None:
                        # 数据预览
                        self._show_data_preview(df, category, category)

                        file_path = self._save_data(df, category, interface_info['name'])
                        results[interface_info['name']] = {
                            'status': 'success',
                            'rows': len(df),
                            'file_path': file_path
                        }

                print(f"✅ {interface_info['name']} 下载完成")

            except Exception as e:
                print(f"❌ {interface_info['name']} 下载失败: {e}")
                results[interface_info['name']] = {
                    'status': 'error',
                    'error': str(e)
                }
                self.stats['errors'].append(f"{interface_info['name']}: {e}")

        if category not in self.stats['categories_downloaded']:
            self.stats['categories_downloaded'].append(category)

        return results

    def download_categories(self, categories: List[str], symbols: List[str] = None) -> Dict[str, Any]:
        """下载多个分类的数据"""
        print(f"🚀 开始下载分类: {categories}")
        self.stats['start_time'] = datetime.now()

        all_results = {}

        for i, category in enumerate(categories, 1):
            print(f"\n{'='*60}")
            print(f"📂 下载分类 {i}/{len(categories)}: {category}")
            print(f"{'='*60}")

            try:
                results = self.download_category(category, symbols)
                all_results[category] = results

                # 显示当前统计
                self._show_current_stats()

                # 分类间延迟
                time.sleep(1)

            except Exception as e:
                print(f"❌ 分类 {category} 下载失败: {e}")
                all_results[category] = {"error": str(e)}

        self.stats['end_time'] = datetime.now()
        return all_results

    def download_symbols(self, symbols: List[str], frequency: str = "daily") -> Dict[str, Any]:
        """下载指定股票的数据"""
        print(f"📊 开始下载股票数据: {symbols}")
        print(f"📈 频率: {frequency}")

        self.stats['start_time'] = datetime.now()
        results = {}

        for i, symbol in enumerate(symbols, 1):
            self._show_progress(i, len(symbols), f"股票: {symbol}")

            try:
                # 获取股票数据
                df = ak.stock_zh_a_hist(symbol=symbol, period=frequency, adjust='qfq')

                if df is not None and not df.empty:
                    # 数据预览（只显示前几只）
                    if i <= 5:
                        self._show_data_preview(df, symbol, "股票数据")

                    # 保存数据
                    file_path = self._save_data(df, "股票数据", f"stock_zh_a_hist_{frequency}", symbol, frequency)

                    results[symbol] = {
                        'status': 'success',
                        'rows': len(df),
                        'file_path': file_path
                    }
                    print(f"  ✅ {symbol}: {len(df)} 行数据")
                else:
                    results[symbol] = {'status': 'empty'}
                    print(f"  ⚠️ {symbol}: 无数据")

            except Exception as e:
                results[symbol] = {
                    'status': 'error',
                    'error': str(e)
                }
                print(f"  ❌ {symbol}: {e}")

            time.sleep(self.config['request_delay'])

        self.stats['end_time'] = datetime.now()
        return results

    def download_high_frequency(self, symbols: List[str], years: int = 3) -> Dict[str, Any]:
        """下载高频数据"""
        print(f"⚡ 开始下载高频数据: {symbols}")
        print(f"⏱️  时间范围: {years} 年")

        high_freq_results = {}

        for freq in ['1m', '5m']:  # 只下载1分钟和5分钟数据
            print(f"\n📈 下载 {freq} 数据...")

            for symbol in symbols[:5]:  # 限制数量用于测试
                try:
                    # AKShare的分钟数据接口
                    df = ak.stock_zh_a_hist_min_em(symbol=symbol, period=freq, adjust='qfq')

                    if df is not None and not df.empty:
                        # 数据预览
                        self._show_data_preview(df, f"{symbol}_{freq}", "高频数据")

                        # 保存数据
                        file_path = self._save_data(df, "股票数据", f"stock_zh_a_hist_min_{freq}", symbol, freq)

                        key = f"{symbol}_{freq}"
                        high_freq_results[key] = {
                            'status': 'success',
                            'rows': len(df),
                            'file_path': file_path
                        }
                        print(f"  ✅ {symbol} {freq}: {len(df)} 行数据")

                except Exception as e:
                    key = f"{symbol}_{freq}"
                    high_freq_results[key] = {
                        'status': 'error',
                        'error': str(e)
                    }
                    print(f"  ❌ {symbol} {freq}: {e}")

                time.sleep(self.config['request_delay'])

        return high_freq_results

    def _show_current_stats(self):
        """显示当前统计信息"""
        duration = (datetime.now() - self.stats['start_time']).total_seconds() / 60

        print(f"\n📊 当前统计:")
        print(f"   运行时间: {duration:.1f} 分钟")
        print(f"   总请求数: {self.stats['total_requests']}")
        print(f"   成功下载: {self.stats['successful_downloads']}")
        print(f"   失败下载: {self.stats['failed_downloads']}")
        print(f"   总数据行: {self.stats['total_rows']:,}")
        print(f"   总大小: {self.stats['total_size_mb']:.2f} MB")

        if self.stats['total_requests'] > 0:
            success_rate = self.stats['successful_downloads'] / self.stats['total_requests'] * 100
            print(f"   成功率: {success_rate:.1f}%")

    def print_final_summary(self):
        """打印最终摘要"""
        if self.stats['start_time'] and self.stats['end_time']:
            duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds() / 60

            print("\n" + "="*80)
            print("🎉 AKShare下载完成 - 最终摘要")
            print("="*80)
            print(f"📅 开始时间: {self.stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"📅 结束时间: {self.stats['end_time'].strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"⏱️  总耗时: {duration:.1f} 分钟")
            print(f"📂 数据目录: {self.data_dir}")
            print(f"📊 下载分类: {len(self.stats['categories_downloaded'])} 个")
            print(f"📈 下载统计:")
            print(f"   总请求数: {self.stats['total_requests']}")
            print(f"   成功下载: {self.stats['successful_downloads']}")
            print(f"   失败下载: {self.stats['failed_downloads']}")
            print(f"   总数据行: {self.stats['total_rows']:,}")
            print(f"   总大小: {self.stats['total_size_mb']:.2f} MB")

            if self.stats['total_requests'] > 0:
                success_rate = self.stats['successful_downloads'] / self.stats['total_requests'] * 100
                print(f"   成功率: {success_rate:.1f}%")

            if self.stats['errors']:
                print(f"⚠️ 错误汇总:")
                for error in self.stats['errors'][:5]:  # 只显示前5个错误
                    print(f"   - {error}")

            if self.progress_manager:
                print(f"📊 进度管理器: 已启用数据预览和质量检查")

            print("="*80)

    def generate_report(self, results: Dict[str, Any]) -> str:
        """生成下载报告"""
        try:
            report = {
                "download_info": {
                    "start_time": self.stats['start_time'].isoformat() if self.stats['start_time'] else None,
                    "end_time": self.stats['end_time'].isoformat() if self.stats['end_time'] else None,
                    "duration_minutes": (
                        (self.stats['end_time'] - self.stats['start_time']).total_seconds() / 60
                        if self.stats['start_time'] and self.stats['end_time'] else 0
                    ),
                    "integrated_utils": INTEGRATED_UTILS,
                    "config": self.config
                },
                "statistics": self.stats,
                "results": results
            }

            # 保存报告
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_path = self.data_dir / "reports" / f"akshare_unified_report_{timestamp}.json"

            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)

            return str(report_path)

        except Exception as e:
            print(f"❌ 生成报告失败: {e}")
            return ""


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='AKShare统一下载器 - 集成版',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    group = parser.add_mutually_exclusive_group(required=True)

    group.add_argument('--categories', type=str, nargs='+',
                       choices=['股票数据', '期货数据', '基金数据', '指数数据', '宏观数据', '板块数据', '债券数据'],
                       help='下载指定分类数据')

    group.add_argument('--symbols', type=str, nargs='+',
                       help='下载指定股票代码')

    group.add_argument('--test', action='store_true',
                       help='测试模式 - 下载少量数据')

    group.add_argument('--high-freq', action='store_true',
                       help='下载高频数据（1m、5m）')

    parser.add_argument('--data-dir', type=str,
                       default='./akshare_unified_data',
                       help='数据存储目录')

    parser.add_argument('--progress-level', type=str,
                       choices=['simple', 'detailed'],
                       default='detailed',
                       help='进度显示级别')

    parser.add_argument('--years', type=int, default=3,
                       help='高频数据下载年数（默认: 3）')

    args = parser.parse_args()

    print("🚀 AKShare统一下载器 - 集成版")
    print("="*60)
    print(f"📅 下载时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📁 数据目录: {args.data_dir}")
    print(f"📊 进度级别: {args.progress_level}")
    print(f"⚙️  集成状态: {'✅ 已集成' if INTEGRATED_UTILS else '⚠️ 未集成'}")
    print("="*60)

    # 创建下载器
    downloader = AKShareUnifiedDownloader(
        data_dir=args.data_dir,
        progress_level=args.progress_level
    )

    results = None

    try:
        if args.test:
            # 测试模式
            print("🧪 测试模式 - 下载少量数据")
            results = downloader.download_categories(['指数数据', '宏观数据'], limit=2)

        elif args.categories:
            # 指定分类下载
            print(f"📂 下载分类: {args.categories}")
            results = downloader.download_categories(args.categories)

        elif args.symbols:
            # 指定股票下载
            print(f"📈 下载股票: {args.symbols}")
            results = downloader.download_symbols(args.symbols)

        elif args.high_freq:
            # 高频数据下载
            print("⚡ 高频数据下载")
            test_symbols = ["000001", "000002", "600000"]
            results = downloader.download_high_frequency(test_symbols, args.years)

        # 生成报告
        if results:
            report_path = downloader.generate_report(results)
            if report_path:
                print(f"\n📋 报告已生成: {report_path}")

        # 打印最终摘要
        downloader.print_final_summary()

        print("\n🎉 AKShare统一下载完成！")

    except KeyboardInterrupt:
        print(f"\n⚠️ 用户中断下载")
    except Exception as e:
        print(f"\n❌ 下载过程出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()