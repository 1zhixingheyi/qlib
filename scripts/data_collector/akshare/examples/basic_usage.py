#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare数据收集器基础使用示例

本示例展示了AKShare收集器的基本使用方法，包括：
- 股票数据收集
- 数据标准化
- 增量更新
- 错误处理
"""

import sys
import time
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目路径
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from data_collector.akshare.collector import AKShareCollectorCN1d, AKShareCollectorCN1min
from data_collector.akshare.run import Run
from data_collector.akshare.extended_collector import AKShareExtendedCollector


def example_1_basic_stock_collection():
    """示例1: 基础股票数据收集"""
    print("=" * 50)
    print("示例1: 基础股票数据收集")
    print("=" * 50)

    # 设置数据路径
    source_dir = "./akshare_data/source"
    normalize_dir = "./akshare_data/normalize"

    # 创建运行器
    runner = Run(
        source_dir=source_dir,
        normalize_dir=normalize_dir,
        region="CN",
        interval="1d",
        max_workers=1
    )

    try:
        # 下载A股日线数据（样本股票）
        print("开始下载A股日线数据...")
        runner.download_data(
            start="2023-12-01",
            end="2023-12-31",
            delay=1.0,
            limit_nums=10,  # 限制股票数量
            data_types=['stock', 'index']
        )
        print("✅ A股日线数据下载完成")

        # 标准化数据
        print("开始标准化数据...")
        runner.normalize_data()
        print("✅ 数据标准化完成")

    except Exception as e:
        print(f"❌ 错误: {e}")


def example_2_minute_data_collection():
    """示例2: 分钟级数据收集"""
    print("\n" + "=" * 50)
    print("示例2: 分钟级数据收集")
    print("=" * 50)

    # 分钟级数据收集器
    collector = AKShareCollectorCN1min(
        save_dir="./akshare_data/minute_source",
        start="2023-12-01",
        end="2023-12-02",  # 只下载1天数据避免数据量过大
        delay=2.0,  # 分钟数据建议更长的延迟
        max_workers=1
    )

    try:
        print("开始下载分钟级数据...")
        collector.collector_data()
        print("✅ 分钟级数据下载完成")

    except Exception as e:
        print(f"❌ 错误: {e}")


def example_3_incremental_update():
    """示例3: 增量更新"""
    print("\n" + "=" * 50)
    print("示例3: 增量更新")
    print("=" * 50)

    runner = Run(
        source_dir="./akshare_data/source",
        normalize_dir="./akshare_data/normalize",
        region="CN",
        interval="1d"
    )

    try:
        # 更新最近7天的数据
        print("开始增量更新最近7天的数据...")
        runner.update_data(days_back=7, delay=1.0)
        print("✅ 增量更新完成")

    except Exception as e:
        print(f"❌ 错误: {e}")


def example_4_today_data():
    """示例4: 下载今日数据"""
    print("\n" + "=" * 50)
    print("示例4: 下载今日数据")
    print("=" * 50)

    runner = Run(
        source_dir="./akshare_data/today_source",
        region="CN",
        interval="1d"
    )

    try:
        print("开始下载今日数据...")
        runner.download_today_data(delay=1.0, limit_nums=5)
        print("✅ 今日数据下载完成")

    except Exception as e:
        print(f"❌ 错误: {e}")


def example_5_multiple_data_types():
    """示例5: 多数据类型下载"""
    print("\n" + "=" * 50)
    print("示例5: 多数据类型下载")
    print("=" * 50)

    runner = Run(
        source_dir="./akshare_data/multi_source",
        region="CN",
        interval="1d"
    )

    try:
        print("开始下载多种数据类型...")
        runner.download_multiple_data_types(
            start="2023-12-01",
            end="2023-12-31",
            delay=1.0,
            max_collector_count=1
        )
        print("✅ 多数据类型下载完成")

    except Exception as e:
        print(f"❌ 错误: {e}")


def example_6_error_handling():
    """示例6: 错误处理和重试"""
    print("\n" + "=" * 50)
    print("示例6: 错误处理和重试")
    print("=" * 50)

    # 创建自定义收集器，增加重试次数
    class RobustCollector(AKShareCollectorCN1d):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.retry = 5  # 增加重试次数
            self.delay = 2.0  # 增加延迟

        def get_data(self, symbol, interval, start_datetime, end_datetime):
            try:
                return super().get_data(symbol, interval, start_datetime, end_datetime)
            except Exception as e:
                print(f"⚠️ 获取{symbol}数据失败: {e}")
                return pd.DataFrame()  # 返回空DataFrame而不是抛出异常

    collector = RobustCollector(
        save_dir="./akshare_data/robust_source",
        start="2023-12-01",
        end="2023-12-31",
        delay=2.0,
        max_workers=1
    )

    try:
        print("开始使用增强错误处理的收集器...")
        success_count = 0
        total_count = len(collector.instrument_list)

        for symbol in collector.instrument_list[:5]:  # 只处理前5个股票
            try:
                print(f"处理股票: {symbol}")
                df = collector.get_data(symbol, collector.interval, collector.start_datetime, collector.end_datetime)
                if not df.empty:
                    collector.save_instrument(symbol, df)
                    success_count += 1
                    print(f"✅ {symbol} 数据获取成功")
                else:
                    print(f"⚠️ {symbol} 数据为空")
                time.sleep(collector.delay)
            except Exception as e:
                print(f"❌ {symbol} 处理失败: {e}")

        print(f"处理完成: {success_count}/{total_count}")

    except Exception as e:
        print(f"❌ 整体错误: {e}")


def example_7_custom_stock_list():
    """示例7: 自定义股票列表"""
    print("\n" + "=" * 50)
    print("示例7: 自定义股票列表")
    print("=" * 50)

    # 自定义收集器，只收集特定股票
    class CustomStockCollector(AKShareCollectorCN1d):
        def get_instrument_list(self):
            # 自定义股票列表（蓝筹股）
            custom_stocks = [
                '000001.SZ',  # 平安银行
                '000002.SZ',  # 万科A
                '600036.SH',  # 招商银行
                '600519.SH',  # 贵州茅台
                '000858.SZ',  # 五粮液
                '002594.SZ',  # 比亚迪
                '600276.SH',  # 恒瑞医药
                '002415.SZ',  # 海康威视
                '601318.SH',  # 中国平安
                '000568.SZ'   # 泸州老窖
            ]
            print(f"自定义股票列表: {custom_stocks}")
            return custom_stocks

    collector = CustomStockCollector(
        save_dir="./akshare_data/custom_source",
        start="2023-12-01",
        end="2023-12-31",
        delay=1.0,
        max_workers=1
    )

    try:
        print("开始下载自定义股票列表数据...")
        collector.collector_data()
        print("✅ 自定义股票数据下载完成")

        # 显示下载的股票数量
        downloaded_files = list(Path(collector.save_dir).glob("*.csv"))
        print(f"下载了 {len(downloaded_files)} 个股票的数据文件")

    except Exception as e:
        print(f"❌ 错误: {e}")


def example_8_data_quality_check():
    """示例8: 数据质量检查"""
    print("\n" + "=" * 50)
    print("示例8: 数据质量检查")
    print("=" * 50)

    def check_data_quality(file_path):
        """检查单个CSV文件的数据质量"""
        try:
            df = pd.read_csv(file_path)

            if df.empty:
                return False, "数据为空"

            # 检查必要字段
            required_fields = ['date', 'symbol', 'close']
            missing_fields = [field for field in required_fields if field not in df.columns]
            if missing_fields:
                return False, f"缺少字段: {missing_fields}"

            # 检查数据完整性
            null_count = df.isnull().sum().sum()
            if null_count > len(df) * 0.1:  # 超过10%的空值
                return False, f"空值过多: {null_count}"

            # 检查价格异常
            price_changes = df['close'].pct_change().abs()
            extreme_changes = (price_changes > 0.2).sum()  # 超过20%变化的数量
            if extreme_changes > len(df) * 0.05:  # 超过5%的极端变化
                return False, f"价格异常过多: {extreme_changes}"

            return True, "数据质量良好"

        except Exception as e:
            return False, f"读取错误: {e}"

    # 检查之前下载的数据
    data_dir = Path("./akshare_data/source")
    if data_dir.exists():
        csv_files = list(data_dir.glob("*.csv"))
        print(f"找到 {len(csv_files)} 个数据文件")

        good_files = 0
        for file_path in csv_files[:5]:  # 只检查前5个文件
            is_good, message = check_data_quality(file_path)
            status = "✅" if is_good else "❌"
            print(f"{status} {file_path.name}: {message}")
            if is_good:
                good_files += 1

        print(f"数据质量检查完成: {good_files}/5 个文件质量良好")
    else:
        print("❌ 数据目录不存在，请先运行其他示例下载数据")


def example_9_extended_data_collection():
    """示例9: 扩展数据收集"""
    print("\n" + "=" * 50)
    print("示例9: 扩展数据收集（基本面、宏观数据等）")
    print("=" * 50)

    extended_collector = AKShareExtendedCollector(
        save_dir="./akshare_data/extended_source",
        region="CN"
    )

    try:
        # 下载扩展数据
        print("开始下载扩展数据...")
        extended_collector.download_extended_data(
            data_types=['fundamental', 'macro', 'money_flow'],
            symbols=['000001.SZ', '600519.SH'],  # 只下载样本股票的基本面数据
            save_dir="./akshare_data/extended_source"
        )
        print("✅ 扩展数据下载完成")

        # 显示下载的文件
        extended_dir = Path("./akshare_data/extended_source")
        if extended_dir.exists():
            files = list(extended_dir.glob("*.csv"))
            print(f"下载了 {len(files)} 个扩展数据文件")
            for file_path in files[:5]:  # 显示前5个文件
                print(f"  - {file_path.name}")

    except Exception as e:
        print(f"❌ 错误: {e}")


def main():
    """运行所有示例"""
    print("AKShare数据收集器基础使用示例")
    print("=" * 50)
    print("注意: 运行这些示例会下载一些示例数据到当前目录")
    print("建议在运行前确保有足够的磁盘空间和网络连接")
    print("")

    # 运行所有示例
    examples = [
        example_1_basic_stock_collection,
        example_2_minute_data_collection,
        example_3_incremental_update,
        example_4_today_data,
        example_5_multiple_data_types,
        example_6_error_handling,
        example_7_custom_stock_list,
        example_8_data_quality_check,
        example_9_extended_data_collection,
    ]

    for i, example_func in enumerate(examples, 1):
        try:
            example_func()
        except KeyboardInterrupt:
            print("\n⚠️ 用户中断了示例执行")
            break
        except Exception as e:
            print(f"\n❌ 示例{i}执行失败: {e}")

        # 在示例之间添加一些延迟
        if i < len(examples):
            time.sleep(2)

    print("\n" + "=" * 50)
    print("所有示例执行完成！")
    print("=" * 50)
    print("下载的数据保存在 ./akshare_data/ 目录中")
    print("您可以查看这些数据文件来了解AKShare收集器的输出格式")


if __name__ == "__main__":
    # 导入pandas
    import pandas as pd

    main()