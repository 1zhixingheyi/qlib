#!/usr/bin/env python3
"""
QMT全能数据下载器使用示例

本文件展示了如何使用QMT全能数据下载器的各种功能。
包括基础数据下载、高级功能使用、批量处理等场景。
"""

import sys
import time
import logging
from pathlib import Path
from datetime import datetime, timedelta

# 导入QMT下载器模块
from qmt_comprehensive_downloader import (
    QMTComprehensiveDownloader,
    KlineTask,
    RealtimeTask,
    FinancialTask,
    StockInfoTask
)
from qmt_extended_interfaces import (
    FuturesInterface,
    OptionsInterface,
    SectorInterface,
    IndexInterface,
    FuturesTask,
    OptionsTask
)
from qmt_trading_interface import (
    TradingInterface,
    TradingAccount,
    OrderRequest,
    OrderType,
    OrderSide
)

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def example_1_basic_kline_download():
    """示例1: 基础K线数据下载"""
    print("=" * 60)
    print("示例1: 基础K线数据下载")
    print("=" * 60)

    # 创建下载器
    downloader = QMTComprehensiveDownloader()

    # 创建K线下载任务
    task = KlineTask(
        symbols=['000001.SZ', '600036.SH'],  # 平安银行、招商银行
        frequency='1d',                       # 日线数据
        days=30,                              # 30天数据
        dividend_type='front',                # 前复权
        output_dir='examples/kline_daily'
    )

    # 执行下载
    results = downloader.download_kline_data(task)

    # 显示结果
    print(f"✅ K线数据下载完成:")
    print(f"   - 成功股票: {results['success_count']}/{len(task.symbols)}")
    print(f"   - 总记录数: {results['total_records']:,}")

    if results['failed_symbols']:
        print(f"   - 失败股票: {results['failed_symbols']}")

    return results


def example_2_realtime_monitoring():
    """示例2: 实时行情监控"""
    print("=" * 60)
    print("示例2: 实时行情监控")
    print("=" * 60)

    downloader = QMTComprehensiveDownloader()

    # 创建实时监控任务（演示用较短时间）
    task = RealtimeTask(
        symbols=['000001.SZ'],            # 只监控一只股票
        monitor_duration=30,              # 监控30秒
        update_interval=2,                # 2秒更新一次
        output_dir='examples/realtime'
    )

    print(f"📡 开始实时监控: {task.symbols}")
    print(f"   - 监控时长: {task.monitor_duration} 秒")
    print(f"   - 更新间隔: {task.update_interval} 秒")

    # 执行监控
    results = downloader.download_realtime_data(task)

    # 显示结果
    print(f"✅ 实时监控完成:")
    print(f"   - 快照数量: {results['total_snapshots']}")
    print(f"   - 监控时长: {(results['end_time'] - results['start_time']).total_seconds():.1f} 秒")

    return results


def example_3_financial_data():
    """示例3: 财务数据下载"""
    print("=" * 60)
    print("示例3: 财务数据下载")
    print("=" * 60)

    downloader = QMTComprehensiveDownloader()

    # 创建财务数据任务
    task = FinancialTask(
        symbols=['000001.SZ', '600036.SH'],
        report_type='annual',                # 年度报告
        start_year=2022,
        end_year=2024,
        data_fields=[
            'revenue', 'net_profit', 'total_assets',
            'eps', 'roe', 'roa', 'debt_ratio'
        ],
        output_dir='examples/financial'
    )

    print(f"💰 开始下载财务数据:")
    print(f"   - 股票: {task.symbols}")
    print(f"   - 报告类型: {task.report_type}")
    print(f"   - 年份范围: {task.start_year}-{task.end_year}")

    # 执行下载
    results = downloader.download_financial_data(task)

    # 显示结果
    print(f"✅ 财务数据下载完成:")
    print(f"   - 成功股票: {results['success_count']}/{len(task.symbols)}")
    print(f"   - 总记录数: {results['total_records']}")

    return results


def example_4_stock_info():
    """示例4: 股票基础信息"""
    print("=" * 60)
    print("示例4: 股票基础信息")
    print("=" * 60)

    downloader = QMTComprehensiveDownloader()

    # 创建股票信息任务
    task = StockInfoTask(
        symbols=['000001.SZ', '600036.SH', '000858.SZ'],
        info_fields=[
            'name', 'industry', 'market', 'list_date',
            'total_shares', 'market_cap', 'pe_ttm', 'pb'
        ],
        output_dir='examples/stock_info'
    )

    print(f"📋 开始获取股票基础信息:")
    print(f"   - 股票: {task.symbols}")
    print(f"   - 信息字段: {task.info_fields}")

    # 执行查询
    results = downloader.get_stock_info(task)

    # 显示结果
    print(f"✅ 股票基础信息获取完成:")
    print(f"   - 成功股票: {results['success_count']}/{len(task.symbols)}")

    # 显示获取到的信息
    for symbol, info in results['stock_info'].items():
        print(f"\n📊 {symbol} ({info.get('name', 'N/A')}):")
        for key, value in info.items():
            if key != 'symbol':
                print(f"   - {key}: {value}")

    return results


def example_5_futures_data():
    """示例5: 期货数据"""
    print("=" * 60)
    print("示例5: 期货数据")
    print("=" * 60)

    # 创建期货接口
    futures_interface = FuturesInterface(logger)

    # 创建期货数据任务
    task = FuturesTask(
        symbols=['cu2401', 'au2401'],      # 铜、黄金主力合约
        exchange='SHFE',                    # 上期所
        frequency='15m',                    # 15分钟
        days=3,                             # 3天数据
        output_dir='examples/futures'
    )

    print(f"🏭 开始获取期货数据:")
    print(f"   - 合约: {task.symbols}")
    print(f"   - 交易所: {task.exchange}")
    print(f"   - 频率: {task.frequency}")

    # 执行下载
    results = futures_interface.get_futures_kline(task)

    # 显示结果
    print(f"✅ 期货数据下载完成:")
    print(f"   - 成功合约: {results['success_count']}/{len(task.symbols)}")
    print(f"   - 总记录数: {results['total_records']}")

    # 获取期货合约列表
    print(f"\n📋 获取期货合约列表...")
    instruments = futures_interface.get_futures_instruments(task.exchange)
    if not instruments.empty:
        print(f"   - 合约数量: {len(instruments)}")
        print(f"   - 前5个合约:")
        for _, row in instruments.head().iterrows():
            print(f"     {row.get('Symbol', 'N/A')} - {row.get('Name', 'N/A')}")

    return results


def example_6_options_data():
    """示例6: 期权数据"""
    print("=" * 60)
    print("示例6: 期权数据")
    print("=" * 60)

    # 创建期权接口
    options_interface = OptionsInterface(logger)

    # 创建期权任务
    task = OptionsTask(
        underlying_symbol='000300.SH',        # 沪深300指数
        option_type='all',                    # 所有期权类型
        strike_range=(0.95, 1.05),           # 行权价范围
        data_type='quote',                   # 报价数据
        output_dir='examples/options'
    )

    print(f"📊 开始获取期权数据:")
    print(f"   - 标的: {task.underlying_symbol}")
    print(f"   - 期权类型: {task.option_type}")
    print(f"   - 行权价范围: {task.strike_range}")

    # 执行获取
    results = options_interface.get_options_chain(task)

    # 显示结果
    print(f"✅ 期权数据获取完成:")
    print(f"   - 合约总数: {results['total_contracts']}")

    # 获取期权希腊字母
    print(f"\n📈 获取期权希腊字母数据...")
    greeks_data = options_interface.get_options_greeks(task.underlying_symbol)
    if not greeks_data.empty:
        print(f"   - 希腊字母记录数: {len(greeks_data)}")

    return results


def example_7_sector_data():
    """示例7: 板块数据"""
    print("=" * 60)
    print("示例7: 板块数据")
    print("=" * 60)

    # 创建板块接口
    sector_interface = SectorInterface(logger)

    print(f"🏢 开始获取板块数据:")

    # 获取银行板块成分股
    print(f"\n📋 获取银行板块成分股...")
    sector_stocks = sector_interface.get_sector_stocks('银行')
    if not sector_stocks.empty:
        print(f"   - 成分股数量: {len(sector_stocks)}")
        print(f"   - 前5只股票:")
        for _, row in sector_stocks.head().iterrows():
            print(f"     {row.get('symbol', 'N/A')} - {row.get('name', 'N/A')}")

    # 获取板块表现
    print(f"\n📈 获取板块表现数据...")
    sector_performance = sector_interface.get_sector_performance('1d')
    if not sector_performance.empty:
        print(f"   - 板块数量: {len(sector_performance)}")
        print(f"   - 表现最好的3个板块:")
        top_performers = sector_performance.nlargest(3, 'return')
        for _, row in top_performers.iterrows():
            print(f"     {row.get('sector', 'N/A')}: {row.get('return', 0):+.2%}")

    # 获取行业分类
    print(f"\n🏷️  获取行业分类...")
    industry_classification = sector_interface.get_industry_classification()
    if not industry_classification.empty:
        print(f"   - 行业数量: {len(industry_classification)}")

    return sector_stocks, sector_performance, industry_classification


def example_8_comprehensive_auto():
    """示例8: 综合自动模式"""
    print("=" * 60)
    print("示例8: 综合自动模式")
    print("=" * 60)

    downloader = QMTComprehensiveDownloader()

    # 运行自动模式
    print(f"🤖 启动综合自动模式...")
    symbols = ['000001.SZ', '600036.SH']

    results = downloader.run_auto_mode(
        symbols=symbols,
        output_dir='examples/auto_comprehensive'
    )

    # 显示结果
    print(f"\n📊 自动模式执行结果:")
    print(f"   - 执行任务数: {results['tasks_completed']}")
    print(f"   - 数据总量: {results['total_data_points']:,}")
    if 'duration' in results:
        print(f"   - 执行时长: {results['duration']:.1f} 秒")

    # 显示各任务结果
    for task_name, task_result in results['task_results'].items():
        if isinstance(task_result, dict):
            success_count = task_result.get('success_count', 0)
            total_records = task_result.get('total_records', 0)
            total_snapshots = task_result.get('total_snapshots', 0)

            print(f"   - {task_name}:")
            if success_count > 0:
                print(f"     成功数: {success_count}")
            if total_records > 0:
                print(f"     记录数: {total_records:,}")
            if total_snapshots > 0:
                print(f"     快照数: {total_snapshots}")

    return results


def example_9_trading_interface():
    """示例9: 交易接口"""
    print("=" * 60)
    print("示例9: 交易接口演示")
    print("=" * 60)

    # 注意：此示例需要真实的QMT交易环境
    # 演示模式下会显示模拟交易功能

    print("⚠️  注意: 交易功能需要真实的QMT交易环境")
    print("   当前使用演示模式，不会进行真实交易\n")

    # 这里只演示交易接口的基本结构
    # 实际使用时需要配置真实的交易账户

    trading_config = {
        'demo_account_id': 'DEMO_123456',
        'demo_account_name': '演示账户'
    }

    print(f"📈 交易接口演示:")
    print(f"   - 演示账户: {trading_config['demo_account_name']}")
    print(f"   - 账户ID: {trading_config['demo_account_id']}")

    print(f"\n🛡️  演示交易功能:")
    print(f"   - ✅ 账户管理")
    print(f"   - ✅ 下单功能（演示）")
    print(f"   - ✅ 持仓查询（演示）")
    print(f"   - ✅ 资金查询（演示）")
    print(f"   - ✅ 风控管理")

    print(f"\n📝 使用真实交易的注意事项:")
    print(f"   1. 确保QMT客户端正常运行")
    print(f"   2. 配置正确的交易账户")
    print(f"   3. 设置合理的风控参数")
    print(f"   4. 在测试环境充分验证")
    print(f"   5. 小资金开始实盘")

    return trading_config


def main():
    """主函数 - 运行所有示例"""
    print("🚀 QMT全能数据下载器使用示例")
    print("本示例将演示下载器的各种功能")
    print("注意：部分功能可能需要真实的QMT环境\n")

    # 创建输出目录
    output_dir = Path("examples")
    output_dir.mkdir(exist_ok=True)

    # 运行示例
    examples = [
        ("基础K线数据下载", example_1_basic_kline_download),
        ("实时行情监控", example_2_realtime_monitoring),
        ("财务数据下载", example_3_financial_data),
        ("股票基础信息", example_4_stock_info),
        ("期货数据", example_5_futures_data),
        ("期权数据", example_6_options_data),
        ("板块数据", example_7_sector_data),
        ("综合自动模式", example_8_comprehensive_auto),
        ("交易接口演示", example_9_trading_interface)
    ]

    results = {}
    start_time = time.time()

    for i, (name, example_func) in enumerate(examples, 1):
        try:
            print(f"\n{'='*80}")
            print(f"执行示例 {i}/{len(examples)}: {name}")
            print(f"{'='*80}")

            # 执行示例
            result = example_func()
            results[name] = result

            # 示例间间隔
            if i < len(examples):
                print(f"\n⏳ 等待 2 秒后继续下一个示例...")
                time.sleep(2)

        except Exception as e:
            print(f"❌ 示例 '{name}' 执行失败: {e}")
            logger.error(f"示例 '{name}' 执行失败: {e}", exc_info=True)
            results[name] = {'error': str(e)}

    # 显示总结
    end_time = time.time()
    duration = end_time - start_time

    print(f"\n{'='*80}")
    print(f"📊 示例执行总结")
    print(f"{'='*80}")
    print(f"   - 总示例数: {len(examples)}")
    print(f"   - 执行时长: {duration:.1f} 秒")
    print(f"   - 成功示例: {sum(1 for r in results.values() if 'error' not in str(r))}")
    print(f"   - 失败示例: {sum(1 for r in results.values() if 'error' in str(r))}")

    print(f"\n📁 输出文件位置:")
    examples_dir = Path("examples")
    if examples_dir.exists():
        for subdir in examples_dir.iterdir():
            if subdir.is_dir():
                file_count = len(list(subdir.glob("*")))
                print(f"   - {subdir.name}: {file_count} 个文件")

    print(f"\n🎉 所有示例执行完成！")
    print(f"💡 提示: 查看 examples/ 目录获取生成的数据文件")


if __name__ == "__main__":
    main()