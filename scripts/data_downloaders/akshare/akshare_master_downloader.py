#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare全能数据主下载器 (Master Version)
========================================

这是AKShare全能数据下载系统的主要入口和最终版本。
整合了所有功能，提供统一的数据下载解决方案。

主要特性：
- 🚀 支持所有AKShare数据接口
- 📊 智能多频率下载策略（1m、5m下载3年，其他全历史）
- ⚡ 高效并发下载和错误重试
- 🔍 完整的数据质量检查和验证
- 📦 自动转换为Qlib标准格式
- 📈 实时监控和详细报告
- 🗂️ 数据索引和快速查询
- ⏰ 支持定时任务和断点续传

使用方式：
    # 下载所有数据
    python akshare_master_downloader.py --download all

    # 下载特定分类
    python akshare_master_downloader.py --categories 股票数据 指数数据

    # 指定股票代码下载
    python akshare_master_downloader.py --symbols 000001 000002 --frequency 1m

作者: Claude Code AI Assistant
版本: Master v2.1 (最终版)
更新时间: 2025-12-11
"""

import os
import sys
import json
import time
import argparse
import logging
import warnings
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict

import pandas as pd
import numpy as np
import akshare as ak
from tqdm import tqdm

# 禁用警告
warnings.filterwarnings("ignore")

# 导入自定义模块
try:
    from akshare_optimized_downloader import AKShareConfig, AKShareOptimizedDownloader
    from akshare_data_processor import AKShareDataProcessor, ProcessingConfig

    # 集成download_utils.py的进度显示和数据预览功能
    try:
        # 添加上级目录到路径，导入download_utils
        sys.path.insert(0, str(Path(__file__).parent.parent))

        # 直接导入download_utils模块
        import download_utils

        # 从模块中获取需要的类和函数
        ProgressManager = download_utils.ProgressManager
        create_progress_manager = download_utils.create_progress_manager
        ProgressLevel = download_utils.ProgressLevel
        ProgressConfig = download_utils.ProgressConfig
        PreviewLevel = download_utils.PreviewLevel

        INTEGRATED_UTILS = True
        print("✅ 已集成download_utils.py - 支持进度显示和数据预览")
        print(f"📊 可用功能: 进度管理器、数据预览、统计分析")
    except ImportError as e:
        INTEGRATED_UTILS = False
        print(f"⚠️ 未集成download_utils.py: {e}")
        print("   使用基础进度显示功能")
    except Exception as e:
        INTEGRATED_UTILS = False
        print(f"⚠️ download_utils.py集成出错: {e}")
        print("   使用基础进度显示功能")

except ImportError as e:
    print("❌ 缺少必要模块，请确保相关文件在同一目录")
    print(f"错误详情: {e}")
    sys.exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('akshare_master_downloader.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class MasterDownloaderConfig:
    """主下载器配置"""
    # 基础配置
    data_dir: str = "E:/Database/.qlib/akshare_master_data"
    max_workers: int = 12
    retry_times: int = 3
    request_delay: float = 0.5

    # 下载策略
    download_all_categories: bool = True
    categories: List[str] = None
    symbols: List[str] = None
    frequency: str = "all"

    # 高频数据配置
    high_freq_periods: List[str] = None
    high_freq_years: int = 3
    low_freq_all_history: bool = True

    # 存储配置
    save_format: str = "parquet"
    enable_processing: bool = True
    create_index: bool = True

    # 质量控制
    enable_quality_check: bool = True
    min_data_rows: int = 10

    # 限制配置（测试用）
    limit_stocks: int = None
    limit_categories: int = None

    # 监控配置
    enable_progress: bool = True
    generate_report: bool = True
    progress_level: str = "detailed"  # simple/detailed
    enable_data_preview: bool = True
    max_preview_stocks: int = 10

    def __post_init__(self):
        if self.categories is None:
            self.categories = ["股票数据", "期货数据", "基金数据", "指数数据", "宏观债券", "板块数据"]
        if self.high_freq_periods is None:
            self.high_freq_periods = ["1m", "5m", "15m", "30m", "60m"]


class AKShareMasterDownloader:
    """AKShare全能数据主下载器"""

    def __init__(self, config: MasterDownloaderConfig = None):
        self.config = config or MasterDownloaderConfig()

        # 创建子配置
        self.download_config = AKShareConfig(
            data_dir=self.config.data_dir,
            max_workers=self.config.max_workers,
            retry_times=self.config.retry_times,
            request_delay=self.config.request_delay,
            high_freq_periods=self.config.high_freq_periods,
            high_freq_years=self.config.high_freq_years,
            save_format=self.config.save_format,
            enable_quality_check=self.config.enable_quality_check,
            enable_progress_bar=self.config.enable_progress,
            generate_report=self.config.generate_report
        )

        self.processing_config = ProcessingConfig(
            base_dir=self.config.data_dir,
            save_format=self.config.save_format,
            compress=True,
            create_index=self.config.create_index
        )

        # 初始化组件
        self.downloader = AKShareOptimizedDownloader(self.download_config)
        self.processor = AKShareDataProcessor(self.processing_config)

        # 初始化进度管理器
        if INTEGRATED_UTILS and self.config.enable_progress:
            try:
                self.progress_manager = create_progress_manager(
                    level=self.config.progress_level,
                    logger=self._setup_logger()
                )
                print(f"📊 进度管理器已初始化: {self.config.progress_level} 模式")
                print(f"🔍 数据预览: {'启用' if self.config.enable_data_preview else '禁用'}")
            except Exception as e:
                print(f"⚠️ 创建进度管理器失败: {e}")
                self.progress_manager = None
        else:
            self.progress_manager = None

        # 统计信息
        self.master_stats = {
            "start_time": None,
            "end_time": None,
            "download_results": {},
            "processing_results": [],
            "total_files_downloaded": 0,
            "total_files_processed": 0,
            "total_data_size_mb": 0
        }

        logger.info("AKShare全能数据主下载器初始化完成")

    def _setup_logger(self):
        """设置日志记录器"""
        logger = logging.getLogger('akshare_master_downloader')
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    def _show_progress(self, current: int, total: int, item_name: str = ""):
        """显示进度信息"""
        if self.progress_manager:
            try:
                # 使用集成的进度管理器
                progress_pct = (current / total) * 100 if total > 0 else 0
                self.progress_manager.show_progress(current, total, item_name)
            except Exception as e:
                print(f"⚠️ 进度显示失败: {e}")
        else:
            # 基础进度显示
            progress_pct = (current / total) * 100 if total > 0 else 0
            print(f"📈 进度: {current}/{total} ({progress_pct:.1f}%) - {item_name}")

    def _show_data_preview(self, df: pd.DataFrame, item_name: str, data_source: str):
        """显示数据预览"""
        if self.progress_manager and self.config.enable_data_preview and df is not None and not df.empty:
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

    def _update_progress_stats(self, rows: int = 0, success: bool = True):
        """更新进度统计"""
        if self.progress_manager:
            try:
                if success:
                    self.progress_manager.stats.update_success(rows)
                else:
                    self.progress_manager.stats.update_failure("下载失败")
            except Exception as e:
                print(f"⚠️ 统计更新失败: {e}")

    def download_all_data(self) -> Dict[str, Any]:
        """下载所有数据"""
        logger.info("🚀 开始下载所有AKShare数据...")
        self.master_stats["start_time"] = datetime.now()

        results = {}

        try:
            # 1. 获取股票列表
            if not self.config.symbols:
                logger.info("📋 获取股票列表...")
                symbols = self.downloader.get_stock_list()
                if self.config.limit_stocks:
                    symbols = symbols[:self.config.limit_stocks]
                logger.info(f"股票列表获取完成: {len(symbols)} 只股票")
            else:
                symbols = self.config.symbols
                logger.info(f"使用指定股票列表: {len(symbols)} 只股票")

            # 2. 下载各分类数据
            categories = self.config.categories
            if self.config.limit_categories:
                categories = categories[:self.config.limit_categories]

            for i, category in enumerate(categories):
                logger.info(f"📥 开始下载分类: {category}")
                try:
                    category_results = self.downloader.download_category(
                        category=category,
                        symbols=symbols if category == "股票数据" else None
                    )
                    results[category] = category_results
                    logger.info(f"✅ 分类 {category} 下载完成")

                    # 显示数据预览（仅对前几个分类）
                    if i <= 2 and category_results:
                        for item_name, item_data in list(category_results.items())[:3]:
                            if isinstance(item_data, dict) and item_data.get('status') == 'success':
                                # 尝试读取文件进行预览
                                try:
                                    file_path = item_data.get('file_path')
                                    if file_path and os.path.exists(file_path):
                                        df_preview = pd.read_csv(file_path)
                                        self._show_data_preview(df_preview, f"{category}_{item_name}", category)
                                except Exception as e:
                                    print(f"  ⚠️ 预览失败 {item_name}: {e}")

                    # 更新进度统计
                    if isinstance(category_results, dict):
                        success_count = sum(1 for r in category_results.values()
                                            if isinstance(r, dict) and r.get('status') == 'success')
                        total_count = len(category_results)
                        self._update_progress_stats(success_count, True)

                    # 分类间延迟
                    time.sleep(1)

                except Exception as e:
                    logger.error(f"❌ 分类 {category} 下载失败: {e}")
                    self._update_progress_stats(0, False)
                    results[category] = {"error": str(e)}

            self.master_stats["download_results"] = results

            # 3. 处理下载的数据
            if self.config.enable_processing:
                logger.info("🔧 开始处理下载的数据...")
                processing_results = self.process_downloaded_data()
                self.master_stats["processing_results"] = processing_results

            # 4. 生成主报告
            if self.config.generate_report:
                logger.info("📊 生成综合报告...")
                report_path = self.generate_master_report(results)
                logger.info(f"📋 主报告已生成: {report_path}")

            self.master_stats["end_time"] = datetime.now()

            # 5. 显示摘要
            self.print_master_summary()

            return results

        except Exception as e:
            logger.error(f"❌ 数据下载过程失败: {e}")
            self.master_stats["end_time"] = datetime.now()
            raise

    def download_specific_categories(self, categories: List[str]) -> Dict[str, Any]:
        """下载指定分类数据"""
        logger.info(f"📥 开始下载指定分类: {categories}")

        # 更新配置
        self.config.categories = categories

        # 执行下载
        return self.download_all_data()

    def download_specific_symbols(self, symbols: List[str],
                                 frequency: str = "all") -> Dict[str, Any]:
        """下载指定股票数据"""
        logger.info(f"📥 开始下载指定股票: {symbols} (频率: {frequency})")

        # 更新配置
        self.config.symbols = symbols
        self.config.frequency = frequency

        if frequency in ["1m", "5m", "15m", "30m", "60m"]:
            # 下载高频数据
            return self.downloader.download_high_frequency_data(
                symbols=symbols,
                years=self.config.high_freq_years
            )
        else:
            # 下载所有频率数据
            return self.download_all_data()

    def process_downloaded_data(self) -> List[Dict[str, Any]]:
        """处理下载的数据"""
        processing_results = []

        # 处理原始数据目录
        raw_data_dir = Path(self.config.data_dir)
        if raw_data_dir.exists():
            for category_dir in raw_data_dir.iterdir():
                if category_dir.is_dir() and category_dir.name not in ["reports", "logs"]:
                    logger.info(f"🔄 处理分类: {category_dir.name}")
                    try:
                        results = self.processor.process_directory(
                            str(category_dir),
                            pattern="*.csv"
                        )
                        processing_results.extend(results)
                        logger.info(f"✅ 分类 {category_dir.name} 处理完成: {len(results)} 个文件")
                    except Exception as e:
                        logger.error(f"❌ 分类 {category_dir.name} 处理失败: {e}")

        # 更新统计
        self.master_stats["total_files_processed"] = len(processing_results)

        return processing_results

    def generate_master_report(self, download_results: Dict[str, Any]) -> str:
        """生成主下载报告"""
        try:
            # 基础统计
            total_categories = len(download_results)
            total_downloads = 0
            successful_downloads = 0
            failed_downloads = 0

            category_stats = {}

            for category, results in download_results.items():
                if isinstance(results, dict) and "error" not in results:
                    successful = sum(1 for r in results.values() if r.get("status") == "success")
                    total = len(results)

                    category_stats[category] = {
                        "total": total,
                        "successful": successful,
                        "failed": total - successful,
                        "success_rate": successful / total * 100 if total > 0 else 0
                    }

                    total_downloads += total
                    successful_downloads += successful
                    failed_downloads += total - successful
                else:
                    category_stats[category] = {"error": str(results.get("error", "Unknown error"))}

            # 主报告数据
            master_report = {
                "download_summary": {
                    "master_version": "v2.1",
                    "download_time": datetime.now().isoformat(),
                    "duration_minutes": (
                        (self.master_stats["end_time"] - self.master_stats["start_time"]).total_seconds() / 60
                        if self.master_stats["start_time"] and self.master_stats["end_time"] else 0
                    ),
                    "config": asdict(self.config)
                },
                "overall_statistics": {
                    "total_categories": total_categories,
                    "total_downloads": total_downloads,
                    "successful_downloads": successful_downloads,
                    "failed_downloads": failed_downloads,
                    "overall_success_rate": successful_downloads / total_downloads * 100 if total_downloads > 0 else 0
                },
                "category_statistics": category_stats,
                "data_processing": {
                    "enabled": self.config.enable_processing,
                    "files_processed": self.master_stats["total_files_processed"]
                },
                "system_info": {
                    "python_version": sys.version,
                    "akshare_version": getattr(ak, '__version__', 'unknown'),
                    "pandas_version": pd.__version__,
                    "data_dir": self.config.data_dir
                }
            }

            # 保存主报告
            reports_dir = Path(self.config.data_dir) / "reports"
            reports_dir.mkdir(exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_path = reports_dir / f"akshare_master_report_{timestamp}.json"

            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(master_report, f, ensure_ascii=False, indent=2)

            return str(report_path)

        except Exception as e:
            logger.error(f"生成主报告失败: {e}")
            return ""

    def print_master_summary(self):
        """打印主下载摘要"""
        if not self.master_stats["start_time"] or not self.master_stats["end_time"]:
            return

        duration = (self.master_stats["end_time"] - self.master_stats["start_time"]).total_seconds() / 60

        print("\n" + "="*80)
        print("🎉 AKShare全能数据下载完成 - 主摘要")
        print("="*80)
        print(f"📅 下载时间: {self.master_stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')} - "
              f"{self.master_stats['end_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏱️  总耗时: {duration:.2f} 分钟")
        print(f"📂 数据目录: {self.config.data_dir}")
        print(f"📊 下载分类: {len(self.config.categories)}")
        print(f"📈 保存格式: {self.config.save_format}")

        # 下载统计
        total_downloads = sum(
            len(results) for results in self.master_stats["download_results"].values()
            if isinstance(results, dict) and "error" not in results
        )
        successful_downloads = sum(
            sum(1 for r in results.values() if r.get("status") == "success")
            for results in self.master_stats["download_results"].values()
            if isinstance(results, dict) and "error" not in results
        )

        if total_downloads > 0:
            success_rate = successful_downloads / total_downloads * 100
            print(f"✅ 成功下载: {successful_downloads}/{total_downloads} ({success_rate:.1f}%)")

        # 处理统计
        if self.config.enable_processing:
            print(f"🔄 处理文件: {self.master_stats['total_files_processed']}")

        # 集成工具状态
        if INTEGRATED_UTILS:
            print(f"📊 集成工具: ✅ download_utils.py")
            print(f"🔍 数据预览: {'✅ 已启用' if self.config.enable_data_preview else '❌ 已禁用'}")
        else:
            print(f"📊 集成工具: ⚠️ 未集成download_utils.py")

        print("="*80)
        print("🚀 数据已准备就绪，可以开始量化分析！")
        print("="*80)

        # 如果有进度管理器，显示额外统计
        if self.progress_manager:
            try:
                self.progress_manager.stats.finish()
                summary_report = self.progress_manager.get_summary_report()
                print(f"\n📊 进度管理器统计:")
                if 'total_downloads' in summary_report:
                    print(f"   管理器统计: {summary_report['total_downloads']} 次下载")
            except Exception as e:
                print(f"⚠️ 进度管理器统计获取失败: {e}")

    def create_qlib_instruments(self):
        """创建Qlib格式的股票列表"""
        try:
            if not self.config.symbols:
                symbols = self.downloader.get_stock_list()
                if self.config.limit_stocks:
                    symbols = symbols[:self.config.limit_stocks]
            else:
                symbols = self.config.symbols

            self.processor.create_qlib_instruments(symbols)
            logger.info(f"Qlib股票列表已创建: {len(symbols)} 只股票")

        except Exception as e:
            logger.error(f"创建Qlib股票列表失败: {e}")

    def get_data_index_info(self) -> Dict[str, Any]:
        """获取数据索引信息"""
        try:
            return self.processor.get_data_index_info()
        except:
            return {}


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='AKShare全能数据主下载器 - 最终版本',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 下载所有数据
  python akshare_master_downloader.py --download all

  # 下载指定分类
  python akshare_master_downloader.py --download categories --categories 股票数据 指数数据

  # 下载指定股票
  python akshare_master_downloader.py --download symbols --symbols 000001 000002 --frequency 1m

  # 测试模式（限制数量）
  python akshare_master_downloader.py --download all --limit-stocks 10 --limit-categories 2
        """
    )

    parser.add_argument('--download', type=str, required=True,
                       choices=['all', 'categories', 'symbols'],
                       help='下载模式: all(全部), categories(指定分类), symbols(指定股票)')

    parser.add_argument('--data-dir', type=str,
                       default='E:/Database/.qlib/akshare_master_data',
                       help='数据存储目录')

    parser.add_argument('--categories', type=str, nargs='+',
                       default=["股票数据", "期货数据", "基金数据", "指数数据", "宏观债券", "板块数据"],
                       help='指定下载的分类')

    parser.add_argument('--symbols', type=str, nargs='+',
                       help='指定股票代码列表')

    parser.add_argument('--frequency', type=str, default='all',
                       choices=['all', '1m', '5m', '15m', '30m', '60m', 'daily'],
                       help='数据频率')

    parser.add_argument('--max-workers', type=int, default=12,
                       help='最大并发数 (默认: 12)')

    parser.add_argument('--high-freq-years', type=int, default=3,
                       help='高频数据下载年数 (默认: 3)')

    parser.add_argument('--save-format', type=str, choices=['csv', 'parquet'],
                       default='parquet', help='保存格式 (默认: parquet)')

    parser.add_argument('--limit-stocks', type=int,
                       help='限制股票数量 (测试用)')

    parser.add_argument('--limit-categories', type=int,
                       help='限制分类数量 (测试用)')

    parser.add_argument('--no-processing', action='store_true',
                       help='禁用数据处理')

    parser.add_argument('--no-quality-check', action='store_true',
                       help='禁用数据质量检查')

    parser.add_argument('--no-progress', action='store_true',
                       help='禁用进度条')

    parser.add_argument('--create-qlib-instruments', action='store_true',
                       help='创建Qlib格式股票列表')

    parser.add_argument('--progress-level', type=str, choices=['simple', 'detailed'],
                       default='detailed',
                       help='进度显示级别 (默认: detailed)')

    parser.add_argument('--no-data-preview', action='store_true',
                       help='禁用数据预览功能')

    args = parser.parse_args()

    # 创建配置
    config = MasterDownloaderConfig(
        data_dir=args.data_dir,
        max_workers=args.max_workers,
        high_freq_years=args.high_freq_years,
        save_format=args.save_format,
        limit_stocks=args.limit_stocks,
        limit_categories=args.limit_categories,
        enable_processing=not args.no_processing,
        enable_quality_check=not args.no_quality_check,
        enable_progress=not args.no_progress,
        progress_level=args.progress_level,
        enable_data_preview=not args.no_data_preview
    )

    # 创建主下载器
    master_downloader = AKShareMasterDownloader(config)

    print("🚀 AKShare全能数据主下载器 v2.1 (最终版)")
    print("="*80)
    print(f"📂 数据目录: {config.data_dir}")
    print(f"⚡ 并发数: {config.max_workers}")
    print(f"📊 保存格式: {config.save_format}")
    print(f"🔍 质量检查: {'启用' if config.enable_quality_check else '禁用'}")
    print(f"🔄 数据处理: {'启用' if config.enable_processing else '禁用'}")
    print("="*80)

    try:
        results = None

        # 根据下载模式执行下载
        if args.download == 'all':
            results = master_downloader.download_all_data()

        elif args.download == 'categories':
            if not args.categories:
                print("❌ 下载分类模式需要指定 --categories 参数")
                sys.exit(1)
            results = master_downloader.download_specific_categories(args.categories)

        elif args.download == 'symbols':
            if not args.symbols:
                print("❌ 下载股票模式需要指定 --symbols 参数")
                sys.exit(1)
            results = master_downloader.download_specific_symbols(
                args.symbols,
                args.frequency
            )

        # 创建Qlib股票列表
        if args.create_qlib_instruments:
            master_downloader.create_qlib_instruments()

        # 显示索引信息
        index_info = master_downloader.get_data_index_info()
        if index_info:
            print(f"\n📋 数据索引统计:")
            print(f"总文件数: {index_info.get('total_files', 0)}")
            print(f"总数据量: {index_info.get('total_rows', 0):,}")
            print(f"存储大小: {index_info.get('total_size_mb', 0):.2f} MB")

        logger.info("🎉 AKShare全能数据下载任务完成！")

    except KeyboardInterrupt:
        logger.info("⚠️ 用户中断下载")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ 下载过程出错: {e}")
        raise


if __name__ == "__main__":
    main()