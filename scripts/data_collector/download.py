#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Qlib 数据下载命令行工具
基于统一调度器的便捷下载工具

使用示例:
  python download.py --instruments "000001.SZ,600000.SH" --intervals "1d,1min"
  python download.py --help
"""

import sys
import argparse
from pathlib import Path
from loguru import logger

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from scheduler import download_a_share_data, DataSourceScheduler
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保在正确的目录下运行此脚本")
    sys.exit(1)


def setup_logging(verbose: bool = False, quiet: bool = False):
    """设置日志"""
    if quiet:
        logger.remove()
        logger.add(sys.stderr, level="ERROR")
    elif verbose:
        logger.remove()
        logger.add(sys.stderr, level="DEBUG", format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>")
    else:
        logger.remove()
        logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | <level>{message}</level>")


def parse_instruments(instruments_str: str) -> list:
    """解析股票代码字符串"""
    instruments = [inst.strip().upper() for inst in instruments_str.split(",")]

    # 验证股票代码格式
    validated_instruments = []
    for inst in instruments:
        if "." in inst:
            # 标准格式: 000001.SZ, 600000.SH
            code, market = inst.split(".")
            if market in ["SZ", "SH"] and code.isdigit() and len(code) == 6:
                validated_instruments.append(inst)
            else:
                logger.warning(f"股票代码格式可能不正确: {inst}")
                validated_instruments.append(inst)  # 仍然加入，让下游处理
        else:
            # 简单格式，尝试推断市场
            if inst.startswith("6"):
                validated_instruments.append(f"{inst}.SH")
            elif inst.startswith(("0", "3")):
                validated_instruments.append(f"{inst}.SZ")
            else:
                logger.warning(f"无法推断股票代码 {inst} 的市场，使用原始格式")
                validated_instruments.append(inst)

    return validated_instruments


def parse_intervals(intervals_str: str) -> list:
    """解析数据周期字符串"""
    intervals = [interval.strip().lower() for interval in intervals_str.split(",")]

    # 验证周期格式
    valid_intervals = ["1d", "1min", "5min", "tick", "daily", "minute", "minute_1", "minute_5"]
    validated_intervals = []

    for interval in intervals:
        # 标准化周期名称
        if interval == "daily":
            validated_intervals.append("1d")
        elif interval == "minute":
            validated_intervals.append("1min")
        elif interval == "minute_1":
            validated_intervals.append("1min")
        elif interval == "minute_5":
            validated_intervals.append("5min")
        elif interval in valid_intervals:
            validated_intervals.append(interval)
        else:
            logger.warning(f"不支持的数据周期: {interval}")

    return list(set(validated_intervals))  # 去重


def print_progress_bar(current: int, total: int, prefix: str = "", suffix: str = "", length: int = 50):
    """打印进度条"""
    percent = current / total
    filled_length = int(length * percent)
    bar = "█" * filled_length + "░" * (length - filled_length)

    print(f"\r{prefix} |{bar}| {percent:.1%} {suffix}", end="", flush=True)

    if current == total:
        print()  # 完成时换行


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Qlib 统一数据下载工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 下载单只股票的日线数据
  python download.py --instruments "000001.SZ" --intervals "1d"

  # 下载多只股票的多种周期数据
  python download.py --instruments "000001.SZ,600000.SH" --intervals "1d,1min,5min"

  # 使用简化的股票代码格式
  python download.py --instruments "000001,600000" --intervals "1d"

  # 指定日期范围和保存目录
  python download.py --instruments "000001.SZ" --intervals "1d" --start-date "2024-01-01" --end-date "2024-12-31" --save-dir "my_data"

  # 测试所有收集器
  python download.py --test-collectors

  # 查看当前配置
  python download.py --show-config
        """
    )

    # 必需参数
    parser.add_argument(
        "--instruments",
        type=str,
        help="股票代码列表，用逗号分隔，如: 000001.SZ,600000.SH 或 000001,600000"
    )

    # 可选参数
    parser.add_argument(
        "--intervals",
        type=str,
        default="1d",
        help="数据周期，用逗号分隔，如: 1d,1min,5min,tick (默认: 1d)"
    )

    parser.add_argument(
        "--start-date",
        type=str,
        help="开始日期，格式: YYYY-MM-DD (可选)"
    )

    parser.add_argument(
        "--end-date",
        type=str,
        help="结束日期，格式: YYYY-MM-DD (可选)"
    )

    parser.add_argument(
        "--save-dir",
        type=str,
        help="保存目录 (可选，使用配置文件中的默认目录)"
    )

    parser.add_argument(
        "--config",
        type=str,
        help="配置文件路径 (可选)"
    )

    # 工具选项
    parser.add_argument(
        "--test-collectors",
        action="store_true",
        help="测试所有收集器的可用性"
    )

    parser.add_argument(
        "--show-config",
        action="store_true",
        help="显示当前配置摘要"
    )

    parser.add_argument(
        "--list-symbols",
        action="store_true",
        help="列出支持的股票代码示例"
    )

    # 日志选项
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="详细输出"
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="静默模式"
    )

    args = parser.parse_args()

    # 设置日志
    setup_logging(args.verbose, args.quiet)

    # 如果没有提供任何参数，显示帮助
    if len(sys.argv) == 1:
        parser.print_help()
        return 0

    # 测试收集器
    if args.test_collectors:
        print("🧪 测试数据收集器可用性...")
        scheduler = DataSourceScheduler(args.config)
        results = scheduler.test_collectors()

        print("\n测试结果:")
        all_passed = True
        for name, success in results.items():
            status = "✅ 可用" if success else "❌ 不可用"
            print(f"  {name:<12} {status}")
            if not success:
                all_passed = False

        if all_passed:
            print("\n🎉 所有收集器测试通过!")
        else:
            print("\n⚠️  部分收集器不可用，请检查依赖库安装")

        return 0 if all_passed else 1

    # 显示配置
    if args.show_config:
        print("⚙️  当前配置摘要:")
        scheduler = DataSourceScheduler(args.config)
        summary = scheduler.get_config_summary()

        print(f"  可用收集器 ({len(summary['available_collectors'])}): {', '.join(summary['available_collectors'])}")
        print(f"  支持周期: {', '.join(summary['supported_intervals'])}")
        print(f"  并行线程: {summary['global_settings'].get('max_workers', 4)}")
        print(f"  自动重试: {summary['global_settings'].get('max_retries', 2)}次")
        print(f"  默认保存目录: {summary['global_settings'].get('default_save_dir', '未设置')}")
        return 0

    # 列出股票代码示例
    if args.list_symbols:
        print("📈 支持的股票代码格式示例:")
        print("  深圳证券交易所 (SZ):")
        print("    000001.SZ - 平安银行")
        print("    000002.SZ - 万科A")
        print("    300001.SZ - 特锐德")
        print("  上海证券交易所 (SH):")
        print("    600000.SH - 浦发银行")
        print("    600001.SH - 邯郸钢铁")
        print("  简化格式 (自动推断市场):")
        print("    000001 -> 000001.SZ")
        print("    600000 -> 600000.SH")
        print("    300001 -> 300001.SZ")
        return 0

    # 检查必需参数
    if not args.instruments:
        print("❌ 错误: 必须提供 --instruments 参数")
        parser.print_help()
        return 1

    # 解析参数
    try:
        instruments = parse_instruments(args.instruments)
        intervals = parse_intervals(args.intervals)

        if not instruments:
            print("❌ 错误: 没有有效的股票代码")
            return 1

        if not intervals:
            print("❌ 错误: 没有有效的数据周期")
            return 1

    except Exception as e:
        print(f"❌ 参数解析错误: {e}")
        return 1

    # 显示下载信息
    print("🚀 开始下载数据...")
    print(f"  📊 股票代码 ({len(instruments)}只): {', '.join(instruments)}")
    print(f"  ⏰ 数据周期 ({len(intervals)}个): {', '.join(intervals)}")

    if args.start_date or args.end_date:
        print(f"  📅 时间范围: {args.start_date or '最早'} ~ {args.end_date or '最新'}")

    if args.save_dir:
        print(f"  💾 保存目录: {args.save_dir}")

    print()

    # 执行下载
    try:
        result = download_a_share_data(
            instruments=instruments,
            intervals=intervals,
            start_date=args.start_date,
            end_date=args.end_date,
            save_dir=args.save_dir,
            config_path=args.config
        )

        # 输出结果
        print("\n" + "="*60)

        if result["all_success"]:
            print("🎉 数据下载完成!")
            print(f"✅ 成功: {result['successful_intervals']}/{result['total_intervals']} 个周期")
        else:
            print("⚠️  数据下载部分完成")
            print(f"⚠️  成功: {result['successful_intervals']}/{result['total_intervals']} 个周期")

        print("\n📋 详细结果:")
        for i, interval_result in enumerate(result["results"], 1):
            if interval_result["success"]:
                print(f"  {i}. ✅ {interval_result['message']}")
                if "elapsed_time" in interval_result:
                    print(f"     ⏱️  耗时: {interval_result['elapsed_time']:.2f}秒")
                    print(f"     📁 保存: {interval_result.get('save_dir', '未知')}")
            else:
                print(f"  {i}. ❌ {interval_result['message']}")

        print("\n" + "="*60)

        return 0 if result["all_success"] else 1

    except KeyboardInterrupt:
        print("\n⚠️  用户中断下载")
        return 130
    except Exception as e:
        print(f"\n❌ 下载过程中发生错误: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())