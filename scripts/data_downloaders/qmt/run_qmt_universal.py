#!/usr/bin/env python3
"""
QMT全能数据下载系统 - 快速启动脚本

简化用户使用，提供一键启动和常用场景的快捷方式。
"""

import argparse
import sys
from pathlib import Path

# 导入主下载器
from qmt_downloader import QMTUniversalDownloader, DownloadConfig


def quick_download_all():
    """快捷方式：下载全部数据"""
    print("🚀 开始下载全部QMT数据...")
    print("   - tick数据: 1年")
    print("   - 1分钟数据: 3年")
    print("   - 5分钟数据: 3年")
    print("   - 其他频率: 全部历史")

    config = DownloadConfig()
    downloader = QMTUniversalDownloader(config)
    downloader.run_full_download()


def quick_download_high_freq():
    """快捷方式：只下载高频数据"""
    print("📈 开始下载高频数据...")
    print("   - tick数据: 1年")
    print("   - 1分钟数据: 3年")
    print("   - 5分钟数据: 3年")

    config = DownloadConfig()
    downloader = QMTUniversalDownloader(config)
    downloader.run_full_download(frequencies=['tick', '1m', '5m'])


def quick_download_low_freq():
    """快捷方式：只下载低频数据"""
    print("📊 开始下载低频数据...")
    print("   - 15分钟数据: 全部历史")
    print("   - 30分钟数据: 全部历史")
    print("   - 1小时数据: 全部历史")
    print("   - 日线数据: 全部历史")

    config = DownloadConfig()
    downloader = QMTUniversalDownloader(config)
    downloader.run_full_download(frequencies=['15m', '30m', '1h', '1d'])


def quick_test_download():
    """快捷方式：测试下载（限制数量）"""
    print("🧪 开始测试下载（限制100只股票）...")
    print("   - 只下载前100只股票的各种频率数据")

    config = DownloadConfig()
    downloader = QMTUniversalDownloader(config)

    # 获取股票列表并限制数量
    all_symbols = downloader.get_all_symbols()[:100]
    downloader.run_full_download(symbols=all_symbols)


def interactive_mode():
    """交互模式：引导用户配置并下载"""
    print("🎯 QMT全能数据下载系统 - 交互模式")
    print("=" * 50)

    # 询问下载类型
    print("\n请选择下载类型:")
    print("1. 下载全部数据（推荐）")
    print("2. 只下载高频数据（tick, 1m, 5m）")
    print("3. 只下载低频数据（15m, 30m, 1h, 1d）")
    print("4. 自定义配置")

    choice = input("\n请输入选择 (1-4): ").strip()

    if choice == "1":
        quick_download_all()
    elif choice == "2":
        quick_download_high_freq()
    elif choice == "3":
        quick_download_low_freq()
    elif choice == "4":
        # 自定义配置
        print("\n📝 自定义配置")
        frequencies = input("数据频率 (用空格分隔，如: tick 1m 5m 1d): ").strip().split()
        if not frequencies:
            frequencies = ['1d']  # 默认值

        limit = input("股票数量限制 (回车使用全部): ").strip()
        symbols = None
        if limit.isdigit():
            downloader = QMTUniversalDownloader(DownloadConfig())
            symbols = downloader.get_all_symbols()[:int(limit)]

        max_workers = input("并发线程数 (默认4): ").strip()
        batch_size = input("批处理大小 (默认50): ").strip()

        config = DownloadConfig(
            max_workers=int(max_workers) if max_workers.isdigit() else 4,
            batch_size=int(batch_size) if batch_size.isdigit() else 50
        )

        downloader = QMTUniversalDownloader(config)
        downloader.run_full_download(frequencies=frequencies, symbols=symbols or [])
    else:
        print("❌ 无效选择")
        return


def show_status():
    """显示系统状态"""
    print("📊 QMT数据下载系统状态")
    print("=" * 50)

    try:
        # 检查QMT连接
        import xtquant.xtdata as xtdata
        result = xtdata.connect()
        if result == 0:
            print("✅ QMT连接: 正常 (状态码: 0)")
        elif isinstance(result, str) and 'success' in result.lower():
            print(f"✅ QMT连接: 正常 ({result})")
        elif 'PythonApiClient' in str(type(result)) or 'IPythonApiClient' in str(type(result)):
            print("✅ QMT连接: 正常 (Python API客户端)")
        elif hasattr(result, '__dict__'):
            print("✅ QMT连接: 正常 (API对象)")
        else:
            print(f"❌ QMT连接: 失败 ({result})")
    except ImportError:
        print("❌ QMT库: 未安装")
    except Exception as e:
        print(f"❌ QMT连接: 异常 - {e}")

    # 检查数据目录
    data_dir = Path("qmt_universal_data")
    if data_dir.exists():
        print(f"✅ 数据目录: {data_dir}")

        # 统计各频率的数据
        frequencies = [d.name for d in data_dir.iterdir() if d.is_dir()]
        for freq in frequencies:
            freq_dir = data_dir / freq
            file_count = len(list(freq_dir.glob("*.csv")))
            print(f"   - {freq}: {file_count} 个文件")
    else:
        print("❌ 数据目录: 不存在")

    # 检查日志
    log_dir = Path("logs")
    if log_dir.exists():
        print(f"✅ 日志目录: {log_dir}")
    else:
        print("❌ 日志目录: 不存在")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="QMT全能数据下载系统 - 快速启动",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
快捷命令示例:
  python run_qmt_universal.py all          # 下载全部数据
  python run_qmt_universal.py high-freq    # 下载高频数据
  python run_qmt_universal.py low-freq     # 下载低频数据
  python run_qmt_universal.py test         # 测试下载
  python run_qmt_universal.py interactive  # 交互模式
  python run_qmt_universal.py status       # 查看状态
        """
    )

    parser.add_argument('command', nargs='?',
                       choices=['all', 'high-freq', 'low-freq', 'test', 'interactive', 'status'],
                       help='执行的命令')

    args = parser.parse_args()

    if not args.command:
        # 显示菜单
        print("🎯 QMT全能数据下载系统")
        print("=" * 50)
        print("可用命令:")
        print("  all          - 下载全部数据")
        print("  high-freq    - 只下载高频数据")
        print("  low-freq     - 只下载低频数据")
        print("  test         - 测试下载（限制数量）")
        print("  interactive  - 交互模式")
        print("  status       - 查看系统状态")
        print("\n使用示例:")
        print("  python run_qmt_universal.py all")
        print("  python run_qmt_universal.py interactive")
        return

    try:
        if args.command == 'all':
            quick_download_all()
        elif args.command == 'high-freq':
            quick_download_high_freq()
        elif args.command == 'low-freq':
            quick_download_low_freq()
        elif args.command == 'test':
            quick_test_download()
        elif args.command == 'interactive':
            interactive_mode()
        elif args.command == 'status':
            show_status()

    except KeyboardInterrupt:
        print("\n⚠️ 用户中断操作")
    except Exception as e:
        print(f"❌ 执行失败: {e}")
        raise


if __name__ == "__main__":
    main()