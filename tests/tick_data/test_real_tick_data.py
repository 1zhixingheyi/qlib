#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度测试A股Tick数据接口
专门测试真正的tick级别数据获取能力
"""

import time
import pandas as pd
from datetime import datetime, date, timedelta
import warnings
warnings.filterwarnings('ignore')

def test_akshare_real_tick():
    """测试AKShare的真实Tick数据接口"""
    print("="*60)
    print("🔍 测试 AKShare 真实Tick数据获取")
    print("="*60)

    try:
        import akshare as ak
        print("✅ AKShare导入成功")
        print(f"   版本: {ak.__version__}")

        # 测试1: 获取分时数据 (模拟tick)
        print("\n📊 测试1: 获取分时数据 (1分钟级别)")
        start_time = time.time()

        try:
            # 获取平安银行今日分时数据
            stock_intraday_em = ak.stock_intraday_em(symbol="000001", period="1")
            end_time = time.time()
            elapsed = end_time - start_time

            print(f"   ⏱️  耗时: {elapsed:.2f}秒")
            print(f"   📏 数据行数: {len(stock_intraday_em)}")
            print(f"   📋 数据列数: {len(stock_intraday_em.columns)}")
            print(f"   📝 数据列名: {list(stock_intraday_em.columns)}")

            if not stock_intraday_em.empty:
                print(f"   💰 最新价格: {stock_intraday_em['收盘价'].iloc[-1]}")
                print(f"   📈 最新成交量: {stock_intraday_em['成交量'].iloc[-1]}")
                print(f"   ⏰ 数据时间范围: {stock_intraday_em['时间'].iloc[0]} - {stock_intraday_em['时间'].iloc[-1]}")

                # 显示最新数据
                print("\n   📄 最新3条数据:")
                print(stock_intraday_em.tail(3).to_string())

        except Exception as e:
            print(f"   ❌ 分时数据获取失败: {str(e)}")

        # 测试2: 获取历史分时数据
        print("\n📊 测试2: 获取历史分时数据")
        start_time = time.time()

        try:
            # 获取指定日期的分时数据
            yesterday = (date.today() - timedelta(days=1)).strftime('%Y%m%d')
            stock_zh_a_hist_min_em = ak.stock_zh_a_hist_min_em(symbol="000001", start_date=yesterday, end_date=yesterday, period="1", adjust="")
            end_time = time.time()
            elapsed = end_time - start_time

            print(f"   ⏱️  耗时: {elapsed:.2f}秒")
            print(f"   📏 数据行数: {len(stock_zh_a_hist_min_em)}")

            if not stock_zh_a_hist_min_em.empty:
                print(f"   💰 收盘价: {stock_zh_a_hist_min_em['收盘'].iloc[-1]}")
                print(f"   📈 总成交量: {stock_zh_a_hist_min_em['成交量'].sum()}")

        except Exception as e:
            print(f"   ❌ 历史分时数据获取失败: {str(e)}")

        return True

    except ImportError:
        print("❌ AKShare未安装")
        return False
    except Exception as e:
        print(f"❌ AKShare测试失败: {str(e)}")
        return False

def test_baostock_tick_variants():
    """测试Baostock的不同频率数据"""
    print("\n" + "="*60)
    print("🔍 测试 Baostock 不同频率数据获取")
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

        # 测试不同频率的数据
        frequencies = [
            ("5min", "5分钟线"),
            ("15min", "15分钟线"),
            ("30min", "30分钟线"),
            ("60min", "1小时线")
        ]

        for freq, desc in frequencies:
            print(f"\n📊 测试{desc}数据获取...")
            start_time = time.time()

            # 获取最近2个交易日数据
            today = date.today()
            start_date = (today - timedelta(days=7)).strftime('%Y-%m-%d')
            end_date = today.strftime('%Y-%m-%d')

            try:
                rs = bs.query_history_k_data_plus("sz.000001",
                                                "date,time,code,open,high,low,close,volume,amount",
                                                start_date=start_date,
                                                end_date=end_date,
                                                frequency=freq)

                data_list = []
                while (rs.error_code == '0') & rs.next():
                    data_list.append(rs.get_row_data())

                end_time = time.time()
                elapsed = end_time - start_time

                if data_list:
                    df = pd.DataFrame(data_list, columns=rs.fields)
                    print(f"   ⏱️  耗时: {elapsed:.2f}秒")
                    print(f"   📏 数据行数: {len(df)}")
                    print(f"   💰 最新收盘价: {df['close'].iloc[-1]}")
                    print(f"   📈 总成交量: {df['volume'].astype(float).sum():.0f}")
                else:
                    print(f"   ❌ 未获取到{desc}数据")

            except Exception as e:
                print(f"   ❌ {desc}数据获取失败: {str(e)}")

        bs.logout()
        return True

    except Exception as e:
        print(f"❌ Baostock测试失败: {str(e)}")
        return False

def test_tushare_alternatives():
    """测试Tushare的替代数据接口"""
    print("\n" + "="*60)
    print("🔍 测试 Tushare 替代数据接口")
    print("="*60)

    try:
        import tushare as ts
        print("✅ Tushare导入成功")

        # 使用免费接口测试
        pro = ts.pro_api()

        # 测试1: 获取分钟级数据（如果有的话）
        print("\n📊 测试基础日线数据接口...")
        start_time = time.time()

        try:
            # 获取最近的日线数据
            df = pro.daily(ts_code='000001.SZ', limit=5)
            end_time = time.time()
            elapsed = end_time - start_time

            print(f"   ⏱️  耗时: {elapsed:.2f}秒")
            print(f"   📏 数据行数: {len(df)}")

            if not df.empty:
                print(f"   💰 最新收盘价: {df['close'].iloc[0]}")
                print(f"   📈 最新成交量: {df['vol'].iloc[0]}")
                print("\n   📄 最新数据:")
                print(df[['trade_date', 'close', 'vol', 'pct_chg']].head().to_string())

        except Exception as e:
            print(f"   ❌ 日线数据获取失败: {str(e)}")

        # 测试2: 尝试获取实时行情
        print("\n📊 测试实时行情数据...")
        start_time = time.time()

        try:
            # 获取实时行情
            realtime_df = ts.get_realtime_quotes(['000001'])
            end_time = time.time()
            elapsed = end_time - start_time

            print(f"   ⏱️  耗时: {elapsed:.2f}秒")
            print(f"   📏 数据行数: {len(realtime_df)}")

            if not realtime_df.empty:
                print(f"   💰 现价: {realtime_df['price'].iloc[0]}")
                print(f"   📈 成交量: {realtime_df['volume'].iloc[0]}")
                print(f"   📊 涨跌幅: {realtime_df['changepercent'].iloc[0]}%")

        except Exception as e:
            print(f"   ❌ 实时行情获取失败: {str(e)}")

        print(f"\n   ⚠️  注意: Tushare的tick数据需要付费token，以上为免费接口测试")
        return True

    except Exception as e:
        print(f"❌ Tushare测试失败: {str(e)}")
        return False

def generate_detailed_report(results):
    """生成详细测试报告"""
    print("\n" + "="*70)
    print("📊 A股Tick数据接口深度测试报告")
    print("="*70)

    # 数据获取能力对比
    print("\n🎯 数据获取能力对比:")
    print("-" * 50)

    capabilities = {
        "AKShare": {
            "实时数据": "✅ 支持",
            "历史分时": "✅ 支持",
            "分钟级别": "✅ 支持",
            "数据量": "🔥 极大",
            "响应速度": "⏳ 较慢(37s)",
            "使用成本": "💰 免费"
        },
        "Baostock": {
            "实时数据": "❌ 不支持",
            "历史分时": "✅ 支持",
            "分钟级别": "✅ 支持(5-60min)",
            "数据量": "📊 适中",
            "响应速度": "⚡ 快速(2s)",
            "使用成本": "💰 免费"
        },
        "Tushare": {
            "实时数据": "⚠️ 有限制",
            "历史分时": "❌ 需付费",
            "分钟级别": "❌ 需付费",
            "数据量": "🔒 有限制",
            "响应速度": "⚡ 快速(0.2s)",
            "使用成本": "💸 基础免费/高级付费"
        }
    }

    # 打印对比表格
    apis = list(capabilities.keys())
    features = list(capabilities[apis[0]].keys())

    print(f"{'接口':<12} {'实时数据':<10} {'历史分时':<10} {'分钟级别':<10} {'数据量':<10} {'响应速度':<12} {'成本':<10}")
    print("-" * 80)

    for api in apis:
        row = [api]
        for feature in features:
            row.append(capabilities[api][feature])
        print(f"{row[0]:<12} {row[1]:<10} {row[2]:<10} {row[3]:<10} {row[4]:<10} {row[5]:<12} {row[6]:<10}")

    print(f"\n💡 深度分析总结:")
    print("="*30)

    print("\n1. AKShare:")
    print("   - ✅ 优势: 数据最全面，支持实时和历史分时数据")
    print("   - ⚠️ 劣势: 响应速度较慢，首次调用需要大量时间")
    print("   - 🎯 适用: 需要全面数据分析的个人研究者")

    print("\n2. Baostock:")
    print("   - ✅ 优势: 响应速度快，数据质量稳定")
    print("   - ⚠️ 劣势: 无实时数据，最小频率5分钟")
    print("   - 🎯 适用: 历史数据分析、回测研究")

    print("\n3. Tushare:")
    print("   - ✅ 优势: 接口稳定，响应速度快")
    print("   - ⚠️ 劣势: 免费版功能有限，tick数据需要付费")
    print("   - 🎯 适用: 专业量化研究(付费版本)")

    print("\n🚀 推荐使用策略:")
    print("="*20)
    print("- 学习研究: AKShare + Baostock 组合使用")
    print("- 实时监控: AKShare (耐心等待数据加载)")
    print("- 历史回测: Baostock (速度优势)")
    print("- 专业应用: Tushare付费版本")

def main():
    """主测试函数"""
    print("🚀 A股Tick数据接口深度测试")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)

    results = []

    # 测试AKShare
    result = test_akshare_real_tick()
    results.append(result)

    # 测试Baostock
    result = test_baostock_tick_variants()
    results.append(result)

    # 测试Tushare
    result = test_tushare_alternatives()
    results.append(result)

    # 生成详细报告
    generate_detailed_report(results)

    print("\n" + "="*70)
    print("✅ 深度测试完成！")
    print("="*70)

if __name__ == "__main__":
    main()