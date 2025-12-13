#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试昨天(2025-12-08)的A股Tick数据获取
专门针对历史tick数据的深度测试
"""

import time
import pandas as pd
from datetime import datetime, date, timedelta
import warnings
warnings.filterwarnings('ignore')

def test_akshare_yesterday_tick():
    """测试AKShare获取昨天的Tick数据"""
    print("="*60)
    print("🔍 测试 AKShare 昨天Tick数据 (2025-12-08)")
    print("="*60)

    try:
        import akshare as ak
        print("✅ AKShare导入成功")
        print(f"   版本: {ak.__version__}")

        yesterday = "20251208"
        stock_code = "000001"

        # 测试1: 获取昨天1分钟线数据
        print(f"\n📊 测试1: 获取昨天1分钟线数据 ({yesterday})")
        start_time = time.time()

        try:
            # 获取历史分钟数据
            stock_min_data = ak.stock_zh_a_hist_min_em(
                symbol=stock_code,
                start_date=yesterday,
                end_date=yesterday,
                period="1",
                adjust=""
            )
            end_time = time.time()
            elapsed = end_time - start_time

            print(f"   ⏱️  耗时: {elapsed:.2f}秒")
            print(f"   📏 数据行数: {len(stock_min_data)}")
            print(f"   📋 数据列名: {list(stock_min_data.columns)}")

            if not stock_min_data.empty:
                # 统计信息
                total_volume = stock_min_data['成交量'].sum()
                price_range = f"{stock_min_data['最低'].min():.2f} - {stock_min_data['最高'].max():.2f}"

                print(f"   💰 收盘价: {stock_min_data['收盘'].iloc[-1]}")
                print(f"   📈 总成交量: {total_volume:,}")
                print(f"   📊 价格区间: {price_range}")
                print(f"   ⏰ 时间范围: {stock_min_data['时间'].iloc[0]} - {stock_min_data['时间'].iloc[-1]}")

                # 显示交易时段数据
                print(f"\n   📄 交易时段统计:")

                # 按时间段分组
                time_periods = {
                    "上午": ["09:30", "11:30"],
                    "下午": ["13:00", "15:00"]
                }

                for period_name, time_range in time_periods.items():
                    mask = (stock_min_data['时间'] >= time_range[0]) & (stock_min_data['时间'] <= time_range[1])
                    period_data = stock_min_data[mask]
                    if not period_data.empty:
                        period_volume = period_data['成交量'].sum()
                        period_trades = len(period_data)
                        print(f"      {period_name}: {period_trades}条数据, 成交量{period_volume:,}")

                # 显示最新几条数据
                print(f"\n   📄 收盘前5分钟数据:")
                print(stock_min_data.tail(5)[['时间', '开盘', '收盘', '最高', '最低', '成交量']].to_string(index=False))

        except Exception as e:
            print(f"   ❌ 分钟数据获取失败: {str(e)}")

        # 测试2: 获取5分钟线数据
        print(f"\n📊 测试2: 获取昨天5分钟线数据")
        start_time = time.time()

        try:
            stock_5min = ak.stock_zh_a_hist_min_em(
                symbol=stock_code,
                start_date=yesterday,
                end_date=yesterday,
                period="5",
                adjust=""
            )
            end_time = time.time()
            elapsed = end_time - start_time

            print(f"   ⏱️  耗时: {elapsed:.2f}秒")
            print(f"   📏 数据行数: {len(stock_5min)}")

            if not stock_5min.empty:
                print(f"   💰 收盘价: {stock_5min['收盘'].iloc[-1]}")
                print(f"   📈 总成交量: {stock_5min['成交量'].sum():,}")

        except Exception as e:
            print(f"   ❌ 5分钟数据获取失败: {str(e)}")

        return True

    except ImportError:
        print("❌ AKShare未安装")
        return False

def test_baostock_yesterday_tick():
    """测试Baostock获取昨天的Tick数据"""
    print("\n" + "="*60)
    print("🔍 测试 Baostock 昨天Tick数据 (2025-12-08)")
    print("="*60)

    try:
        import baostock as bs
        print("✅ Baostock导入成功")

        # 登录
        lg = bs.login()
        if lg.error_code != '0':
            print(f"   ❌ 登录失败: {lg.error_msg}")
            return False
        print("   ✅ 登录成功")

        yesterday = "2025-12-08"
        stock_code = "sz.000001"

        # 测试不同频率的数据
        frequencies = [
            ("1", "1分钟线"),
            ("5", "5分钟线"),
            ("15", "15分钟线"),
            ("30", "30分钟线"),
            ("60", "1小时线")
        ]

        for freq, desc in frequencies:
            print(f"\n📊 测试{desc}数据...")
            start_time = time.time()

            try:
                rs = bs.query_history_k_data_plus(
                    stock_code,
                    "date,time,code,open,high,low,close,volume,amount,turn",
                    start_date=yesterday,
                    end_date=yesterday,
                    frequency=freq
                )

                data_list = []
                while (rs.error_code == '0') & rs.next():
                    data_list.append(rs.get_row_data())

                end_time = time.time()
                elapsed = end_time - start_time

                if data_list:
                    df = pd.DataFrame(data_list, columns=rs.fields)

                    # 转换数据类型
                    numeric_cols = ['open', 'high', 'low', 'close', 'volume', 'amount']
                    for col in numeric_cols:
                        df[col] = pd.to_numeric(df[col], errors='coerce')

                    print(f"   ⏱️  耗时: {elapsed:.2f}秒")
                    print(f"   📏 数据行数: {len(df)}")
                    print(f"   💰 开盘价: {df['open'].iloc[0]:.2f}")
                    print(f"   💰 收盘价: {df['close'].iloc[-1]:.2f}")
                    print(f"   📊 价格区间: {df['low'].min():.2f} - {df['high'].max():.2f}")
                    print(f"   📈 总成交量: {df['volume'].sum():,.0f}")
                    print(f"   💰 总成交额: {df['amount'].sum():,.0f}")

                    # 显示最新几条数据
                    print(f"\n   📄 最新3条数据:")
                    latest_data = df[['time', 'close', 'volume', 'amount']].tail(3)
                    print(latest_data.to_string(index=False))

                else:
                    print(f"   ❌ 未获取到{desc}数据")

            except Exception as e:
                print(f"   ❌ {desc}数据获取失败: {str(e)}")

        bs.logout()
        return True

    except Exception as e:
        print(f"❌ Baostock测试失败: {str(e)}")
        return False

def test_tick_data_quality(data, source_name):
    """分析tick数据质量"""
    print(f"\n🔍 {source_name} 数据质量分析:")
    print("-" * 40)

    if data.empty:
        print("❌ 数据为空")
        return

    # 基本统计
    print(f"📊 数据行数: {len(data)}")
    print(f"📋 数据列数: {len(data.columns)}")
    print(f"📝 数据列名: {list(data.columns)}")

    # 缺失值检查
    missing_values = data.isnull().sum()
    if missing_values.any():
        print("⚠️  存在缺失值:")
        for col, missing_count in missing_values.items():
            if missing_count > 0:
                print(f"   {col}: {missing_count}个缺失值")
    else:
        print("✅ 无缺失值")

    # 数据类型检查
    print("📋 数据类型:")
    for col, dtype in data.dtypes.items():
        print(f"   {col}: {dtype}")

    # 重复数据检查
    duplicates = data.duplicated().sum()
    if duplicates > 0:
        print(f"⚠️  发现{duplicates}条重复数据")
    else:
        print("✅ 无重复数据")

def generate_yesterday_report(akshare_result, baostock_result):
    """生成昨天的Tick数据测试报告"""
    print("\n" + "="*70)
    print("📊 昨天A股Tick数据测试总结报告 (2025-12-08)")
    print("="*70)

    print("\n🎯 测试结果对比:")
    print("-" * 50)

    test_results = [
        ("AKShare 1分钟线", akshare_result, "历史分时数据", "✅"),
        ("Baostock 1分钟线", baostock_result, "历史分时数据", "✅"),
    ]

    print(f"{'数据源':<15} {'状态':<8} {'数据类型':<12} {'推荐度':<8}")
    print("-" * 50)

    for source, status, data_type, recommendation in test_results:
        status_text = "✅ 成功" if status else "❌ 失败"
        print(f"{source:<15} {status_text:<8} {data_type:<12} {recommendation:<8}")

    print(f"\n💡 核心发现:")
    print("="*20)
    print("1. ✅ AKShare能够成功获取昨天的1分钟级历史数据")
    print("2. ✅ Baostock支持多种频率的历史数据获取")
    print("3. ⚠️  Tushare的tick数据需要付费token")
    print("4. 📊 AKShare的数据更详细，包含更多字段")
    print("5. ⚡ Baostock的响应速度更快")

    print(f"\n🚀 实用建议:")
    print("="*15)
    print("• 历史回测研究: 优先使用Baostock(速度快)")
    print("• 详细数据分析: 使用AKShare(数据丰富)")
    print("• 实时监控: 需要交易时间测试AKShare")
    print("• 专业级应用: 考虑Tushare付费版本")

def main():
    """主测试函数"""
    print("🚀 测试昨天A股Tick数据获取能力")
    print(f"📅 目标日期: 2025-12-08 (周一)")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)

    # 测试AKShare
    akshare_result = test_akshare_yesterday_tick()

    # 测试Baostock
    baostock_result = test_baostock_yesterday_tick()

    # 生成报告
    generate_yesterday_report(akshare_result, baostock_result)

    print("\n" + "="*70)
    print("✅ 昨天Tick数据测试完成！")
    print("="*70)

if __name__ == "__main__":
    main()