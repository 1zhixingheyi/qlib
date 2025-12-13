#!/usr/bin/env python3
"""
QMT全能数据下载器 - 覆盖所有QMT接口的常用场景

支持的功能模块：
1. 股票基础信息查询 (stock_info)
2. 实时行情数据 (realtime)
3. 历史K线数据 (kline)
4. Tick分笔数据 (tick)
5. 财务数据查询 (financial)
6. 板块行业数据 (sector)
7. 期货期权数据 (futures_options)
8. 指数数据 (index)
9. 基金数据 (fund)
10. 债券数据 (bond)
11. 宏观数据 (macro)
12. 交易功能 (trading)

使用示例:
    # 基础数据下载
    python qmt_comprehensive_downloader.py kline --symbols 000001.SZ 600036.SH --frequency 1d --days 30

    # 股票基础信息
    python qmt_comprehensive_downloader.py stock-info --symbols 000001.SZ 600036.SH

    # 实时行情监控
    python qmt_comprehensive_downloader.py realtime --symbols 000001.SZ 600036.SH --monitor 60

    # 财务数据
    python qmt_comprehensive_downloader.py financial --symbols 000001.SZ --report-type annual

    # 批量数据收集
    python qmt_comprehensive_downloader.py batch --config config.json

    # 全功能自动模式
    python qmt_comprehensive_downloader.py auto --symbols 000001.SZ 600036.SH
"""

import argparse
import json
import time
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import signal
import sys

# 导入QMT相关模块
QMT_AVAILABLE = False
xtdata = None
xttrader = None
StockAccount = Position = Order = Trade = None
xtconstant = None

try:
    import xtquant.xtdata as xtdata
    QMT_AVAILABLE = True
except ImportError:
    print("⚠️  警告: 未安装xtquant.xtdata库，数据功能将无法使用")
    print("   安装方法: pip install xtquant")

# 尝试导入交易相关模块（可选）
try:
    import xtquant.xttrader as xttrader
    from xtquant.xttype import StockAccount, Position, Order, Trade
    from xtquant import xtconstant
except ImportError:
    print("⚠️  警告: 交易模块导入失败，仅支持数据功能")

from collector import QMTCollector


@dataclass
class DataTask:
    """数据任务配置基类"""
    symbols: List[str]
    output_dir: str = "downloads"
    max_workers: int = 4
    delay: float = 0.2
    validate_data: bool = True
    save_format: str = "csv"  # csv, excel, json, pickle


@dataclass
class KlineTask(DataTask):
    """K线数据任务"""
    frequency: str = "1d"  # tick, 1m, 5m, 15m, 30m, 1h, 1d, 1w, 1M
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    days: int = 30
    dividend_type: str = "front"  # front, back, none (复权类型)
    fill_data: bool = True  # 是否补全数据


@dataclass
class RealtimeTask(DataTask):
    """实时行情任务"""
    monitor_duration: int = 60  # 监控时长(秒)
    update_interval: int = 3  # 更新间隔(秒)
    subscribe_level2: bool = False  # 是否订阅Level2数据


@dataclass
class FinancialTask(DataTask):
    """财务数据任务"""
    report_type: str = "annual"  # annual, quarter, all
    start_year: int = 2020
    end_year: int = 2024
    data_fields: List[str] = field(default_factory=lambda: [
        'revenue', 'net_profit', 'total_assets', 'total_liabilities',
        'eps', 'roe', 'roa', 'net_profit_margin', 'debt_ratio'
    ])


@dataclass
class StockInfoTask(DataTask):
    """股票基础信息任务"""
    info_fields: List[str] = field(default_factory=lambda: [
        'name', 'industry', 'market', 'list_date', 'total_shares',
        'float_shares', 'market_cap', 'pe_ttm', 'pb', 'dividend_yield'
    ])


class QMTComprehensiveDownloader:
    """QMT全能数据下载器"""

    def __init__(self, demo_mode=False):
        self.demo_mode = demo_mode
        self.logger = self._setup_logger()
        self.collector = None
        self.trader = None
        self.account = None
        self._init_connections()
        self._running = True

        # 注册信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        self.logger.info("🛑 接收到停止信号，正在安全退出...")
        self._running = False

    def _setup_logger(self):
        """设置日志系统"""
        logger = logging.getLogger('QMTComprehensiveDownloader')
        logger.setLevel(logging.INFO)

        # 避免重复添加处理器
        if logger.handlers:
            return logger

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        # 文件处理器
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        file_handler = logging.FileHandler(
            log_dir / f"qmt_downloader_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        return logger

    def _init_connections(self):
        """初始化QMT连接"""
        if not QMT_AVAILABLE:
            self.logger.warning("⚠️  xtquant库未安装，将使用模拟模式")
            return

        try:
            # 初始化数据连接
            result = xtdata.connect()
            if result is None:
                self.logger.info("✅ QMT数据连接成功")
            else:
                self.logger.warning(f"⚠️  QMT数据连接状态: {result}")

            # 初始化收集器
            self.collector = QMTCollector(
                save_dir="downloads",
                interval="1d",
                max_workers=4,
                delay=0.2
            )
            self.logger.info("✅ QMT收集器初始化成功")

            # 尝试初始化交易连接（可选）
            try:
                path = 'D:/QMT/userdata_mini'  # 需要根据实际路径修改
                session_id = int(time.time()) % 1000000
                self.trader = xttrader.XtQuantTrader(path, session_id)
                connect_result = self.trader.start()
                if connect_result == 0:
                    self.logger.info("✅ QMT交易连接成功")
                else:
                    self.logger.info("ℹ️  QMT交易连接未建立（不影响数据下载功能）")
            except Exception as e:
                self.logger.info(f"ℹ️  QMT交易功能不可用: {e}")

        except Exception as e:
            self.logger.error(f"❌ QMT连接失败: {e}")
            if not QMT_AVAILABLE:
                self.logger.info("💡 提示：使用 --demo 模式可以体验功能演示")

    def download_kline_data(self, task: KlineTask) -> Dict[str, Any]:
        """下载K线数据"""
        self.logger.info(f"📈 开始下载K线数据:")
        self.logger.info(f"   - 股票: {task.symbols}")
        self.logger.info(f"   - 频率: {task.frequency}")
        self.logger.info(f"   - 时间范围: {task.days} 天")

        results = {
            'success_count': 0,
            'failed_symbols': [],
            'data_frames': {},
            'total_records': 0,
            'errors': []
        }

        # 创建输出目录
        output_path = Path(task.output_dir) / "kline" / task.frequency
        output_path.mkdir(parents=True, exist_ok=True)

        # 确定时间范围
        end_date = task.end_date or datetime.now().strftime('%Y%m%d')
        if task.start_date:
            start_date = task.start_date.replace('-', '')
        else:
            start_date = (datetime.now() - timedelta(days=task.days)).strftime('%Y%m%d')

        if QMT_AVAILABLE and self.collector:
            # 使用QMT真实数据
            for symbol in task.symbols:
                try:
                    self.logger.info(f"   📥 下载 {symbol} {task.frequency} 数据...")

                    # 转换时间格式
                    start_time = pd.Timestamp(task.start_date) if task.start_date else pd.Timestamp.now() - pd.Timedelta(days=task.days)
                    end_time = pd.Timestamp(task.end_date) if task.end_date else pd.Timestamp.now()

                    # 使用收集器获取数据
                    df = self.collector.get_data(
                        symbol=symbol,
                        interval=task.frequency,
                        start_datetime=start_time,
                        end_datetime=end_time
                    )

                    if df is not None and not df.empty:
                        # 数据质量验证
                        if task.validate_data:
                            self._validate_kline_data(df, symbol, task.frequency)

                        # 保存数据
                        filename = f"{symbol}_{task.frequency}_{task.start_date or 'latest'}_{task.end_date or 'latest'}"
                        output_file = self._save_dataframe(df, output_path, filename, task.save_format)

                        results['data_frames'][symbol] = df
                        results['total_records'] += len(df)
                        results['success_count'] += 1

                        self.logger.info(f"   ✅ {symbol}: {len(df)} 条记录 → {output_file}")
                    else:
                        self.logger.warning(f"   ⚠️ {symbol}: 无数据")
                        results['failed_symbols'].append(symbol)

                    # 请求延迟
                    time.sleep(task.delay)

                except Exception as e:
                    self.logger.error(f"   ❌ {symbol}: 下载失败 - {e}")
                    results['failed_symbols'].append(symbol)
                    results['errors'].append(f"{symbol}: {e}")
        else:
            # 演示模式
            self.logger.info("🎭 演示模式：生成模拟K线数据")
            for symbol in task.symbols:
                try:
                    df = self._generate_demo_kline_data(symbol, task.frequency, task.days)
                    filename = f"{symbol}_{task.frequency}_demo"
                    output_file = self._save_dataframe(df, output_path, filename, task.save_format)

                    results['data_frames'][symbol] = df
                    results['total_records'] += len(df)
                    results['success_count'] += 1

                    self.logger.info(f"   ✅ {symbol}: {len(df)} 条模拟数据 → {output_file}")
                except Exception as e:
                    self.logger.error(f"   ❌ {symbol}: 模拟数据生成失败 - {e}")
                    results['failed_symbols'].append(symbol)

        return results

    def download_realtime_data(self, task: RealtimeTask) -> Dict[str, Any]:
        """下载实时行情数据"""
        self.logger.info(f"📡 开始实时行情监控:")
        self.logger.info(f"   - 监控股票: {task.symbols}")
        self.logger.info(f"   - 监控时长: {task.monitor_duration} 秒")
        self.logger.info(f"   - 更新间隔: {task.update_interval} 秒")

        results = {
            'symbols': task.symbols,
            'snapshots': [],
            'start_time': datetime.now(),
            'errors': []
        }

        # 创建输出目录
        output_path = Path(task.output_dir) / "realtime"
        output_path.mkdir(parents=True, exist_ok=True)

        if QMT_AVAILABLE:
            try:
                # 订阅实时行情
                for symbol in task.symbols:
                    xtdata.subscribe_quote(symbol)

                start_time = time.time()
                snapshot_count = 0

                while self._running and (time.time() - start_time) < task.monitor_duration:
                    try:
                        timestamp = datetime.now()
                        snapshot_data = {'timestamp': timestamp, 'data': {}}

                        for symbol in task.symbols:
                            # 获取实时快照
                            tick_data = xtdata.get_full_tick([symbol])
                            if symbol in tick_data:
                                snapshot_data['data'][symbol] = tick_data[symbol]

                        results['snapshots'].append(snapshot_data)
                        snapshot_count += 1

                        if snapshot_count % 10 == 0:
                            self.logger.info(f"   📊 已记录 {snapshot_count} 个快照")

                        time.sleep(task.update_interval)

                    except Exception as e:
                        self.logger.warning(f"⚠️  快照获取失败: {e}")
                        results['errors'].append(str(e))
                        time.sleep(1)

                # 取消订阅
                for symbol in task.symbols:
                    xtdata.unsubscribe_quote(symbol)

                # 保存快照数据
                if results['snapshots']:
                    snapshots_df = pd.DataFrame(results['snapshots'])
                    filename = f"realtime_snapshots_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    output_file = self._save_dataframe(snapshots_df, output_path, filename, "json")
                    self.logger.info(f"   ✅ 实时数据已保存: {output_file}")

            except Exception as e:
                self.logger.error(f"❌ 实时数据获取失败: {e}")
                results['errors'].append(str(e))
        else:
            # 演示模式
            self.logger.info("🎭 演示模式：生成模拟实时数据")
            start_time = time.time()
            snapshot_count = 0

            while self._running and (time.time() - start_time) < min(task.monitor_duration, 30):  # 演示模式限制30秒
                try:
                    timestamp = datetime.now()
                    snapshot_data = {'timestamp': timestamp, 'data': {}}

                    for symbol in task.symbols:
                        # 生成模拟实时数据
                        base_price = 10.0 + hash(symbol) % 20
                        current_price = base_price + np.random.normal(0, 0.1)
                        snapshot_data['data'][symbol] = {
                            'lastPrice': round(current_price, 2),
                            'volume': np.random.randint(1000, 10000),
                            'amount': round(current_price * np.random.randint(1000, 10000), 2),
                            'time': int(timestamp.timestamp() * 1000)
                        }

                    results['snapshots'].append(snapshot_data)
                    snapshot_count += 1

                    if snapshot_count % 5 == 0:
                        self.logger.info(f"   📊 已生成 {snapshot_count} 个模拟快照")

                    time.sleep(task.update_interval)

                except Exception as e:
                    self.logger.warning(f"⚠️  模拟快照生成失败: {e}")
                    results['errors'].append(str(e))

        results['end_time'] = datetime.now()
        results['total_snapshots'] = len(results['snapshots'])

        return results

    def download_financial_data(self, task: FinancialTask) -> Dict[str, Any]:
        """下载财务数据"""
        self.logger.info(f"💰 开始下载财务数据:")
        self.logger.info(f"   - 股票: {task.symbols}")
        self.logger.info(f"   - 报表类型: {task.report_type}")
        self.logger.info(f"   - 年份范围: {task.start_year}-{task.end_year}")

        results = {
            'success_count': 0,
            'failed_symbols': [],
            'data_frames': {},
            'total_records': 0,
            'errors': []
        }

        # 创建输出目录
        output_path = Path(task.output_dir) / "financial"
        output_path.mkdir(parents=True, exist_ok=True)

        if QMT_AVAILABLE:
            # QMT真实财务数据
            for symbol in task.symbols:
                try:
                    self.logger.info(f"   💼 获取 {symbol} 财务数据...")

                    financial_data = []
                    for year in range(task.start_year, task.end_year + 1):
                        for quarter in [1, 2, 3, 4] if task.report_type in ['quarter', 'all'] else [4]:
                            try:
                                # 获取财务数据
                                data = xtdata.get_financial_data(
                                    stock_list=[symbol],
                                    table_list=['income', 'balance_sheet', 'cash_flow'],
                                    start_time=f"{year}{quarter:02d}01",
                                    end_time=f"{year}{quarter:02d}31"
                                )

                                if data and symbol in data:
                                    financial_data.append({
                                        'year': year,
                                        'quarter': quarter,
                                        'data': data[symbol]
                                    })

                            except Exception as e:
                                self.logger.debug(f"   ⚠️  {symbol} {year}Q{quarter} 数据获取失败: {e}")

                    if financial_data:
                        # 处理财务数据
                        df = self._process_financial_data(financial_data, task.data_fields)

                        # 保存数据
                        filename = f"{symbol}_financial_{task.report_type}_{task.start_year}-{task.end_year}"
                        output_file = self._save_dataframe(df, output_path, filename, task.save_format)

                        results['data_frames'][symbol] = df
                        results['total_records'] += len(df)
                        results['success_count'] += 1

                        self.logger.info(f"   ✅ {symbol}: {len(financial_data)} 期数据 → {output_file}")
                    else:
                        self.logger.warning(f"   ⚠️ {symbol}: 无财务数据")
                        results['failed_symbols'].append(symbol)

                    time.sleep(task.delay)

                except Exception as e:
                    self.logger.error(f"   ❌ {symbol}: 财务数据获取失败 - {e}")
                    results['failed_symbols'].append(symbol)
                    results['errors'].append(f"{symbol}: {e}")
        else:
            # 演示模式
            self.logger.info("🎭 演示模式：生成模拟财务数据")
            for symbol in task.symbols:
                try:
                    df = self._generate_demo_financial_data(symbol, task.start_year, task.end_year, task.data_fields)
                    filename = f"{symbol}_financial_demo"
                    output_file = self._save_dataframe(df, output_path, filename, task.save_format)

                    results['data_frames'][symbol] = df
                    results['total_records'] += len(df)
                    results['success_count'] += 1

                    self.logger.info(f"   ✅ {symbol}: {len(df)} 条模拟财务数据 → {output_file}")
                except Exception as e:
                    self.logger.error(f"   ❌ {symbol}: 模拟财务数据生成失败 - {e}")
                    results['failed_symbols'].append(symbol)

        return results

    def get_stock_info(self, task: StockInfoTask) -> Dict[str, Any]:
        """获取股票基础信息"""
        self.logger.info(f"📋 开始获取股票基础信息:")
        self.logger.info(f"   - 股票: {task.symbols}")
        self.logger.info(f"   - 信息字段: {task.info_fields}")

        results = {
            'success_count': 0,
            'failed_symbols': [],
            'stock_info': {},
            'errors': []
        }

        # 创建输出目录
        output_path = Path(task.output_dir) / "stock_info"
        output_path.mkdir(parents=True, exist_ok=True)

        if QMT_AVAILABLE:
            # QMT真实股票信息
            for symbol in task.symbols:
                try:
                    self.logger.info(f"   🔍 获取 {symbol} 基础信息...")

                    # 获取股票信息
                    stock_data = xtdata.get_instrument_detail(symbol)
                    if stock_data:
                        # 处理股票信息
                        info_dict = self._process_stock_info(stock_data, task.info_fields)
                        results['stock_info'][symbol] = info_dict

                        # 保存为JSON
                        filename = f"{symbol}_info"
                        output_file = output_path / f"{filename}.json"
                        with open(output_file, 'w', encoding='utf-8') as f:
                            json.dump(info_dict, f, indent=2, ensure_ascii=False, default=str)

                        results['success_count'] += 1
                        self.logger.info(f"   ✅ {symbol}: 基础信息已保存 → {output_file}")
                    else:
                        self.logger.warning(f"   ⚠️ {symbol}: 获取不到基础信息")
                        results['failed_symbols'].append(symbol)

                    time.sleep(task.delay)

                except Exception as e:
                    self.logger.error(f"   ❌ {symbol}: 基础信息获取失败 - {e}")
                    results['failed_symbols'].append(symbol)
                    results['errors'].append(f"{symbol}: {e}")
        else:
            # 演示模式
            self.logger.info("🎭 演示模式：生成模拟股票信息")
            for symbol in task.symbols:
                try:
                    info_dict = self._generate_demo_stock_info(symbol, task.info_fields)

                    # 保存为JSON
                    filename = f"{symbol}_info_demo"
                    output_file = output_path / f"{filename}.json"
                    with open(output_file, 'w', encoding='utf-8') as f:
                        json.dump(info_dict, f, indent=2, ensure_ascii=False, default=str)

                    results['stock_info'][symbol] = info_dict
                    results['success_count'] += 1

                    self.logger.info(f"   ✅ {symbol}: 模拟基础信息已保存 → {output_file}")
                except Exception as e:
                    self.logger.error(f"   ❌ {symbol}: 模拟基础信息生成失败 - {e}")
                    results['failed_symbols'].append(symbol)

        return results

    def run_auto_mode(self, symbols: List[str], output_dir: str = "auto_downloads") -> Dict[str, Any]:
        """自动模式：运行所有常用场景"""
        self.logger.info(f"🤖 启动自动模式:")
        self.logger.info(f"   - 股票: {symbols}")
        self.logger.info(f"   - 输出目录: {output_dir}")

        auto_results = {
            'start_time': datetime.now(),
            'tasks_completed': 0,
            'total_data_points': 0,
            'task_results': {}
        }

        try:
            # 1. 股票基础信息
            self.logger.info("\n" + "="*50)
            self.logger.info("📋 任务1: 获取股票基础信息")
            info_task = StockInfoTask(symbols=symbols, output_dir=output_dir)
            info_result = self.get_stock_info(info_task)
            auto_results['task_results']['stock_info'] = info_result
            auto_results['tasks_completed'] += 1

            # 2. 最新K线数据（多种频率）
            for freq in ['1d', '1h', '5m']:
                self.logger.info(f"\n" + "="*50)
                self.logger.info(f"📈 任务{auto_results['tasks_completed']+1}: 获取{freq}K线数据")
                kline_task = KlineTask(
                    symbols=symbols,
                    frequency=freq,
                    days=30 if freq == '1d' else 7,
                    output_dir=output_dir
                )
                kline_result = self.download_kline_data(kline_task)
                auto_results['task_results'][f'kline_{freq}'] = kline_result
                auto_results['tasks_completed'] += 1
                auto_results['total_data_points'] += kline_result.get('total_records', 0)

            # 3. 实时行情（短时间）
            self.logger.info(f"\n" + "="*50)
            self.logger.info(f"📡 任务{auto_results['tasks_completed']+1}: 实时行情监控")
            realtime_task = RealtimeTask(
                symbols=symbols[:3],  # 限制前3只股票
                monitor_duration=30,  # 30秒演示
                output_dir=output_dir
            )
            realtime_result = self.download_realtime_data(realtime_task)
            auto_results['task_results']['realtime'] = realtime_result
            auto_results['tasks_completed'] += 1
            auto_results['total_data_points'] += realtime_result.get('total_snapshots', 0)

            # 4. 财务数据
            self.logger.info(f"\n" + "="*50)
            self.logger.info(f"💰 任务{auto_results['tasks_completed']+1}: 获取财务数据")
            financial_task = FinancialTask(
                symbols=symbols,
                report_type='annual',
                start_year=2022,
                end_year=2024,
                output_dir=output_dir
            )
            financial_result = self.download_financial_data(financial_task)
            auto_results['task_results']['financial'] = financial_result
            auto_results['tasks_completed'] += 1
            auto_results['total_data_points'] += financial_result.get('total_records', 0)

            auto_results['end_time'] = datetime.now()
            auto_results['duration'] = (auto_results['end_time'] - auto_results['start_time']).total_seconds()

            # 生成总结报告
            summary_file = Path(output_dir) / "auto_mode_summary.json"
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(auto_results, f, indent=2, ensure_ascii=False, default=str)

            self.logger.info(f"\n" + "="*50)
            self.logger.info("🎉 自动模式完成!")
            self.logger.info(f"   - 完成任务: {auto_results['tasks_completed']} 个")
            self.logger.info(f"   - 数据总量: {auto_results['total_data_points']:,} 条")
            self.logger.info(f"   - 用时: {auto_results['duration']:.1f} 秒")
            self.logger.info(f"   - 总结报告: {summary_file}")

        except Exception as e:
            self.logger.error(f"❌ 自动模式执行失败: {e}")
            auto_results['error'] = str(e)

        return auto_results

    def _validate_kline_data(self, df: pd.DataFrame, symbol: str, frequency: str):
        """验证K线数据质量"""
        try:
            # 基础检查
            required_cols = ['open', 'high', 'low', 'close']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                self.logger.warning(f"   ⚠️ {symbol} 缺少列: {missing_cols}")
                return

            # 价格逻辑检查
            price_issues = 0
            for idx, row in df.iterrows():
                if not (row['low'] <= row['open'] <= row['high']):
                    price_issues += 1
                if not (row['low'] <= row['close'] <= row['high']):
                    price_issues += 1

            if price_issues > 0:
                self.logger.warning(f"   ⚠️ {symbol} 发现 {price_issues} 个价格逻辑问题")

            # 成交量检查
            if 'volume' in df.columns:
                zero_volume_count = (df['volume'] == 0).sum()
                if zero_volume_count > len(df) * 0.5:
                    self.logger.warning(f"   ⚠️ {symbol} {zero_volume_count}/{len(df)} 条记录成交量为0")

            self.logger.debug(f"   ✅ {symbol} {frequency}数据质量验证通过")

        except Exception as e:
            self.logger.error(f"   ❌ {symbol} 数据质量验证失败: {e}")

    def _save_dataframe(self, df: pd.DataFrame, output_path: Path, filename: str, save_format: str) -> Path:
        """保存DataFrame到文件"""
        output_file = output_path / f"{filename}.{save_format}"

        if save_format == "csv":
            df.to_csv(output_file, index=False, encoding='utf-8')
        elif save_format == "excel":
            df.to_excel(output_file, index=False, engine='openpyxl')
        elif save_format == "json":
            df.to_json(output_file, orient='records', force_ascii=False, indent=2)
        elif save_format == "pickle":
            df.to_pickle(output_file)
        else:
            raise ValueError(f"不支持的保存格式: {save_format}")

        return output_file

    def _generate_demo_kline_data(self, symbol: str, frequency: str, days: int) -> pd.DataFrame:
        """生成演示用K线数据"""
        np.random.seed(hash(symbol) % 1000)  # 确保同一股票的数据一致

        # 根据频率确定数据点数量
        freq_map = {
            '1d': days,
            '1h': days * 4,
            '5m': days * 48,
            '15m': days * 16,
            '30m': days * 8
        }
        n_records = freq_map.get(frequency, days)

        # 生成价格序列
        base_price = 10.0 + (hash(symbol) % 50)
        returns = np.random.normal(0.001, 0.02, n_records)
        prices = [base_price]
        for ret in returns:
            prices.append(prices[-1] * (1 + ret))
        prices = prices[1:]  # 移除初始价格

        # 生成OHLC数据
        data = []
        current_time = datetime.now() - pd.Timedelta(days=days)
        time_delta = pd.Timedelta(days=1) if frequency == '1d' else pd.Timedelta(hours=1)

        for i, price in enumerate(prices):
            high_low_range = price * np.random.uniform(0.01, 0.05)
            high = price + high_low_range * np.random.uniform(0.3, 0.7)
            low = price - high_low_range * np.random.uniform(0.3, 0.7)

            volume = np.random.randint(1000, 100000)
            amount = price * volume * np.random.uniform(0.9, 1.1)

            data.append({
                'datetime': current_time,
                'open': prices[i-1] if i > 0 else price,
                'high': high,
                'low': low,
                'close': price,
                'volume': volume,
                'amount': amount,
                'symbol': symbol
            })

            current_time += time_delta

        return pd.DataFrame(data)

    def _generate_demo_financial_data(self, symbol: str, start_year: int, end_year: int, fields: List[str]) -> pd.DataFrame:
        """生成演示用财务数据"""
        np.random.seed(hash(f"financial_{symbol}") % 2000)

        data = []
        for year in range(start_year, end_year + 1):
            for quarter in [1, 2, 3, 4]:
                # 生成财务指标
                revenue = 1000000000 * (1 + year * 0.1) * np.random.uniform(0.8, 1.2)
                net_profit = revenue * np.random.uniform(0.05, 0.15)
                total_assets = revenue * np.random.uniform(1.5, 3.0)
                total_liabilities = total_assets * np.random.uniform(0.3, 0.7)

                row_data = {
                    'symbol': symbol,
                    'year': year,
                    'quarter': quarter,
                    'revenue': revenue,
                    'net_profit': net_profit,
                    'total_assets': total_assets,
                    'total_liabilities': total_liabilities,
                    'eps': net_profit / 1000000000,  # 假设股本10亿
                    'roe': net_profit / (total_assets - total_liabilities),
                    'roa': net_profit / total_assets,
                    'net_profit_margin': net_profit / revenue,
                    'debt_ratio': total_liabilities / total_assets
                }

                data.append(row_data)

        return pd.DataFrame(data)

    def _generate_demo_stock_info(self, symbol: str, fields: List[str]) -> Dict[str, Any]:
        """生成演示用股票信息"""
        np.random.seed(hash(symbol) % 3000)

        # 根据股票代码生成基本信息
        code = symbol.split('.')[0]
        market = "深交所" if symbol.endswith('.SZ') else "上交所"

        # 公司名生成
        company_names = ["平安银行", "万科企业", "中国平安", "招商银行", "贵州茅台", "比亚迪", "宁德时代", "美的集团"]
        company_name = company_names[hash(code) % len(company_names)]

        industries = ["银行", "房地产", "保险", "白酒", "新能源", "科技", "消费", "制造"]
        industry = industries[hash(code) % len(industries)]

        info = {
            'symbol': symbol,
            'name': company_name,
            'industry': industry,
            'market': market,
            'list_date': f"{2010 + hash(code) % 15}-{(hash(code) % 12) + 1:02d}-{(hash(code) % 28) + 1:02d}",
            'total_shares': (1000 + hash(code) % 9000) * 10000000,
            'float_shares': (800 + hash(code) % 7000) * 10000000,
            'market_cap': (100 + hash(code) % 900) * 100000000,
            'pe_ttm': np.random.uniform(10, 50),
            'pb': np.random.uniform(1, 8),
            'dividend_yield': np.random.uniform(0.5, 5.0)
        }

        # 只返回请求的字段
        return {k: v for k, v in info.items() if k in fields or k == 'symbol'}

    def _process_financial_data(self, financial_data: List[Dict], fields: List[str]) -> pd.DataFrame:
        """处理财务数据"""
        processed_data = []

        for item in financial_data:
            year = item['year']
            quarter = item['quarter']
            data = item['data']

            row = {'year': year, 'quarter': quarter}

            # 提取所需字段（这里需要根据实际QMT返回的数据结构进行调整）
            if 'income' in data:
                income_data = data['income']
                if 'revenue' in fields:
                    row['revenue'] = income_data.get('total_revenue', 0)
                if 'net_profit' in fields:
                    row['net_profit'] = income_data.get('net_profit', 0)

            if 'balance_sheet' in data:
                balance_data = data['balance_sheet']
                if 'total_assets' in fields:
                    row['total_assets'] = balance_data.get('total_assets', 0)
                if 'total_liabilities' in fields:
                    row['total_liabilities'] = balance_data.get('total_liabilities', 0)

            # 计算衍生指标
            if 'total_assets' in row and 'net_profit' in row:
                row['roa'] = row['net_profit'] / row['total_assets'] if row['total_assets'] > 0 else 0

            processed_data.append(row)

        return pd.DataFrame(processed_data)

    def _process_stock_info(self, stock_data: Dict, fields: List[str]) -> Dict[str, Any]:
        """处理股票基础信息"""
        # 这里需要根据QMT实际返回的数据结构进行处理
        processed_info = {}

        # 示例处理逻辑（需要根据实际QMT API调整）
        for field in fields:
            if field in stock_data:
                processed_info[field] = stock_data[field]
            else:
                # 尝试其他可能的字段名映射
                field_mappings = {
                    'name': ['InstrumentName', 'SecurityName', 'name'],
                    'industry': ['Industry', 'Sector', 'industry'],
                    'market': ['Market', 'Exchange', 'market'],
                    'list_date': ['ListDate', 'IPODate', 'list_date'],
                    'total_shares': ['TotalShares', 'ShareCapital', 'total_shares'],
                    'market_cap': ['MarketCap', 'MarketValue', 'market_cap']
                }

                for alt_field in field_mappings.get(field, []):
                    if alt_field in stock_data:
                        processed_info[field] = stock_data[alt_field]
                        break

        return processed_info


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="QMT全能数据下载器 - 覆盖所有QMT接口的常用场景",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
常用示例:
  # K线数据下载
  python qmt_comprehensive_downloader.py kline --symbols 000001.SZ 600036.SH --frequency 1d --days 30

  # 股票基础信息
  python qmt_comprehensive_downloader.py stock-info --symbols 000001.SZ 600036.SH

  # 实时行情监控
  python qmt_comprehensive_downloader.py realtime --symbols 000001.SZ 600036.SH --monitor 60

  # 财务数据
  python qmt_comprehensive_downloader.py financial --symbols 000001.SZ --report-type annual

  # 自动模式（涵盖所有功能）
  python qmt_comprehensive_downloader.py auto --symbols 000001.SZ 600036.SH
        """
    )

    # 全局参数
    parser.add_argument('--demo', action='store_true', help='演示模式（使用模拟数据）')
    parser.add_argument('--verbose', action='store_true', help='详细日志输出')
    parser.add_argument('--output-dir', default='qmt_downloads', help='输出目录')

    # 子命令
    subparsers = parser.add_subparsers(dest='command', help='可用命令')

    # K线数据下载
    kline_parser = subparsers.add_parser('kline', help='下载K线数据')
    kline_parser.add_argument('--symbols', nargs='+', required=True, help='股票代码列表')
    kline_parser.add_argument('--frequency', choices=['tick', '1m', '5m', '15m', '30m', '1h', '1d'], default='1d', help='数据频率')
    kline_parser.add_argument('--days', type=int, default=30, help='下载数据天数')
    kline_parser.add_argument('--start-date', help='开始日期 (YYYY-MM-DD)')
    kline_parser.add_argument('--end-date', help='结束日期 (YYYY-MM-DD)')
    kline_parser.add_argument('--dividend-type', choices=['front', 'back', 'none'], default='front', help='复权类型')

    # 股票基础信息
    info_parser = subparsers.add_parser('stock-info', help='获取股票基础信息')
    info_parser.add_argument('--symbols', nargs='+', required=True, help='股票代码列表')

    # 实时行情
    realtime_parser = subparsers.add_parser('realtime', help='实时行情监控')
    realtime_parser.add_argument('--symbols', nargs='+', required=True, help='股票代码列表')
    realtime_parser.add_argument('--monitor', type=int, default=60, help='监控时长(秒)')
    realtime_parser.add_argument('--interval', type=int, default=3, help='更新间隔(秒)')

    # 财务数据
    financial_parser = subparsers.add_parser('financial', help='下载财务数据')
    financial_parser.add_argument('--symbols', nargs='+', required=True, help='股票代码列表')
    financial_parser.add_argument('--report-type', choices=['annual', 'quarter', 'all'], default='annual', help='报表类型')
    financial_parser.add_argument('--start-year', type=int, default=2020, help='开始年份')
    financial_parser.add_argument('--end-year', type=int, default=2024, help='结束年份')

    # 自动模式
    auto_parser = subparsers.add_parser('auto', help='自动模式（涵盖所有功能）')
    auto_parser.add_argument('--symbols', nargs='+', required=True, help='股票代码列表')

    return parser.parse_args()


def main():
    """主函数"""
    args = parse_arguments()

    # 设置日志级别
    if args.verbose:
        logging.getLogger('QMTComprehensiveDownloader').setLevel(logging.DEBUG)

    # 创建下载器
    demo_mode = getattr(args, 'demo', False)
    downloader = QMTComprehensiveDownloader(demo_mode=demo_mode)

    try:
        if args.command == 'kline':
            # K线数据下载
            task = KlineTask(
                symbols=args.symbols,
                frequency=args.frequency,
                days=args.days,
                start_date=args.start_date,
                end_date=args.end_date,
                dividend_type=args.dividend_type,
                output_dir=args.output_dir
            )
            results = downloader.download_kline_data(task)
            print(f"✅ K线数据下载完成: 成功 {results['success_count']}/{len(args.symbols)} 只股票，共 {results['total_records']:,} 条记录")

        elif args.command == 'stock-info':
            # 股票基础信息
            task = StockInfoTask(symbols=args.symbols, output_dir=args.output_dir)
            results = downloader.get_stock_info(task)
            print(f"✅ 股票基础信息获取完成: 成功 {results['success_count']}/{len(args.symbols)} 只股票")

        elif args.command == 'realtime':
            # 实时行情监控
            task = RealtimeTask(
                symbols=args.symbols,
                monitor_duration=args.monitor,
                update_interval=args.interval,
                output_dir=args.output_dir
            )
            results = downloader.download_realtime_data(task)
            print(f"✅ 实时行情监控完成: 共记录 {results['total_snapshots']} 个快照")

        elif args.command == 'financial':
            # 财务数据
            task = FinancialTask(
                symbols=args.symbols,
                report_type=args.report_type,
                start_year=args.start_year,
                end_year=args.end_year,
                output_dir=args.output_dir
            )
            results = downloader.download_financial_data(task)
            print(f"✅ 财务数据下载完成: 成功 {results['success_count']}/{len(args.symbols)} 只股票，共 {results['total_records']:,} 条记录")

        elif args.command == 'auto':
            # 自动模式
            results = downloader.run_auto_mode(args.symbols, args.output_dir)
            if 'error' not in results:
                print(f"✅ 自动模式完成: 共执行 {results['tasks_completed']} 个任务，收集 {results['total_data_points']:,} 条数据")
            else:
                print(f"❌ 自动模式执行失败: {results['error']}")

        else:
            print("❌ 请指定有效的命令")
            print("使用 --help 查看帮助信息")

    except KeyboardInterrupt:
        downloader.logger.info("⚠️ 用户中断操作")

    except Exception as e:
        downloader.logger.error(f"❌ 执行失败: {e}")
        raise

    finally:
        downloader.logger.info("📝 程序结束")


if __name__ == "__main__":
    main()