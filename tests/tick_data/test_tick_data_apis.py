#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股Tick数据接口测试脚本
测试AKShare、Tushare和Baostock三个主要的免费数据源
"""

import time
import pandas as pd
from datetime import datetime, date
import warnings
warnings.filterwarnings('ignore')

def test_akshare_tick():
    """测试AKShare的Tick数据接口"""
    print("="*50)
    print("🔍 测试 AKShare Tick数据接口")
    print("="*50)

    try:
        import akshare as ak
        print("✅ AKShare导入成功")
        print(f"   版本: {ak.__version__}")

        # 测试实时tick数据
        print("\n📊 测试实时Tick数据获取...")
        start_time = time.time()

        # 获取实时行情数据（模拟tick数据）
        tick_data = ak.stock_zh_a_spot()

        end_time = time.time()
        elapsed = end_time - start_time

        print(f"   ⏱️  耗时: {elapsed:.2f}秒")
        print(f"   📏 数据行数: {len(tick_data)}")
        print(f"   📋 数据列数: {len(tick_data.columns)}")
        print(f"   📝 数据列名: {list(tick_data.columns)}")

        if not tick_data.empty:
            # 查找平安银行(000001)的数据
            pingan_data = tick_data[tick_data['代码'] == '000001']
            if not pingan_data.empty:
                print(f"   💰 平安银行最新价格: {pingan_data['最新价'].iloc[0]}")
                print(f"   📈 最新成交量: {pingan_data['成交量'].iloc[0]}")
            else:
                print(f"   📊 总数据行数: {len(tick_data)}")
                print(f"   💰 示例股票价格: {tick_data['最新价'].iloc[0] if '最新价' in tick_data.columns else 'N/A'}")

            # 显示前5行数据
            print("\n   📄 前5行数据示例:")
            print(tick_data.head().to_string())

            return True, elapsed, len(tick_data)
        else:
            print("   ❌ 未获取到数据")
            return False, elapsed, 0

    except ImportError:
        print("❌ AKShare未安装，请运行: pip install akshare")
        return False, 0, 0
    except Exception as e:
        print(f"❌ AKShare测试失败: {str(e)}")
        return False, 0, 0

def test_tushare_tick():
    """测试Tushare的Tick数据接口"""
    print("\n" + "="*50)
    print("🔍 测试 Tushare Tick数据接口")
    print("="*50)

    try:
        import tushare as ts
        print("✅ Tushare导入成功")
        print(f"   版本: {ts.__version__}")

        # 注意：需要token才能使用，这里使用免费的公开接口
        print("\n📊 测试历史Tick数据获取...")
        start_time = time.time()

        # 由于tick_data需要token，我们测试基本的历史数据接口
        pro = ts.pro_api()  # 使用免费token

        # 获取最近一个交易日的日线数据作为替代测试
        today = date.today()
        # 简单的交易日判断（实际应该更复杂）
        if today.weekday() >= 5:  # 周末
            trade_date = today.replace(day=today.day-1)
        else:
            trade_date = today

        df = pro.daily(ts_code='000001.SZ', trade_date=trade_date.strftime('%Y%m%d'))

        end_time = time.time()
        elapsed = end_time - start_time

        print(f"   ⏱️  耗时: {elapsed:.2f}秒")
        print(f"   📏 数据行数: {len(df)}")
        print(f"   📋 数据列数: {len(df.columns)}")
        print(f"   📝 数据列名: {list(df.columns)}")

        if not df.empty:
            print(f"   💰 收盘价: {df['close'].iloc[0]}")
            print(f"   📈 成交量: {df['vol'].iloc[0]}")

            # 显示数据
            print("\n   📄 数据示例:")
            print(df.to_string())

            print(f"\n   ⚠️  注意: Tushare的tick_data接口需要付费token，以上为日线数据测试")
            return True, elapsed, len(df)
        else:
            print("   ❌ 未获取到数据")
            return False, elapsed, 0

    except ImportError:
        print("❌ Tushare未安装，请运行: pip install tushare")
        return False, 0, 0
    except Exception as e:
        print(f"❌ Tushare测试失败: {str(e)}")
        return False, 0, 0

def test_baostock_tick():
    """测试Baostock的Tick数据接口"""
    print("\n" + "="*50)
    print("🔍 测试 Baostock Tick数据接口")
    print("="*50)

    try:
        import baostock as bs
        print("✅ Baostock导入成功")
        print(f"   版本: {bs.__version__}")

        # 登录系统
        print("\n🔐 登录Baostock...")
        lg = bs.login()
        if lg.error_code != '0':
            print(f"   ❌ 登录失败: {lg.error_msg}")
            return False, 0, 0
        print("   ✅ 登录成功")

        # 测试历史tick数据
        print("\n📊 测试历史Tick数据获取...")
        start_time = time.time()

        # 获取最近一个交易日
        today = date.today()
        start_date = today.replace(day=today.day-7).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')

        # 获取平安银行的历史数据
        rs = bs.query_history_k_data_plus("sz.000001",
                                        "date,time,code,open,high,low,close,volume,amount,adjustflag",
                                        start_date=start_date,
                                        end_date=end_date,
                                        frequency="30")  # 30分钟线，模拟tick数据

        data_list = []
        while (rs.error_code == '0') & rs.next():
            data_list.append(rs.get_row_data())

        end_time = time.time()
        elapsed = end_time - start_time

        if data_list:
            df = pd.DataFrame(data_list, columns=rs.fields)
            print(f"   ⏱️  耗时: {elapsed:.2f}秒")
            print(f"   📏 数据行数: {len(df)}")
            print(f"   📋 数据列数: {len(df.columns)}")
            print(f"   📝 数据列名: {list(df.columns)}")

            # 显示最近几行
            print("\n   📄 最新数据:")
            print(df.tail(5).to_string())

            # 登出系统
            bs.logout()
            return True, elapsed, len(df)
        else:
            print("   ❌ 未获取到数据")
            bs.logout()
            return False, elapsed, 0

    except ImportError:
        print("❌ Baostock未安装，请运行: pip install baostock")
        return False, 0, 0
    except Exception as e:
        print(f"❌ Baostock测试失败: {str(e)}")
        try:
            bs.logout()
        except:
            pass
        return False, 0, 0

def generate_comparison_report(results):
    """生成对比报告"""
    print("\n" + "="*60)
    print("📊 接口测试结果对比报告")
    print("="*60)

    api_names = ['AKShare', 'Tushare', 'Baostock']
    success_rates = []
    avg_times = []
    data_counts = []

    for result in results:
        success_rates.append(1 if result[0] else 0)
        avg_times.append(result[1])
        data_counts.append(result[2])

    # 对比表格
    print(f"{'接口名称':<12} {'状态':<8} {'耗时(秒)':<10} {'数据量':<10}")
    print("-" * 45)
    for i, name in enumerate(api_names):
        status = "✅ 成功" if success_rates[i] else "❌ 失败"
        time_str = f"{avg_times[i]:.2f}" if avg_times[i] > 0 else "N/A"
        count_str = str(data_counts[i]) if data_counts[i] > 0 else "N/A"
        print(f"{name:<12} {status:<8} {time_str:<10} {count_str:<10}")

    print("\n💡 总结建议:")
    print("1. AKShare: 免费易用，适合个人学习和研究")
    print("2. Tushare: 数据质量高，tick数据需要付费token")
    print("3. Baostock: 开源免费，适合历史数据分析")

    # 推荐方案
    print("\n🎯 针对不同使用场景的推荐:")
    print("- 个人学习研究: AKShare")
    print("- 专业量化研究: Tushare (付费)")
    print("- 历史数据分析: Baostock")

def main():
    """主测试函数"""
    print("🚀 开始测试A股Tick数据免费接口")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    # 测试各个接口
    results = []

    # 测试AKShare
    result = test_akshare_tick()
    results.append(result)

    # 测试Tushare
    result = test_tushare_tick()
    results.append(result)

    # 测试Baostock
    result = test_baostock_tick()
    results.append(result)

    # 生成对比报告
    generate_comparison_report(results)

    print("\n" + "="*60)
    print("✅ 测试完成！")
    print("="*60)

if __name__ == "__main__":
    main()