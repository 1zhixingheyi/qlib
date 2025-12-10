#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT数据下载简化演示脚本
直接使用QMT官方API，避免依赖收集器的复杂配置
"""

import os
import sys
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta

# 正确添加QMT模块路径
CUR_DIR = Path(__file__).resolve().parent
QMT_MODULE_PATH = CUR_DIR.parent.parent / 'qmt'
sys.path.insert(0, str(QMT_MODULE_PATH))

try:
    import xtquant.xtdata as xtdata
    QMT_AVAILABLE = True
    print("✅ QMT官方API加载成功")
except ImportError as e:
    print(f"❌ QMT官方API导入失败: {e}")
    QMT_AVAILABLE = False


def test_qmt_connection():
    """测试QMT连接"""
    print("\n" + "="*60)
    print("🔗 测试QMT连接")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return False

    try:
        # 直接尝试获取服务器时间来测试连接
        print("正在测试QMT连接...")
        server_time = xtdata.get_trading_date('SH')

        if server_time:
            print("✅ QMT连接成功")
            print(f"📅 服务器时间: {server_time}")
            return True
        else:
            print("❌ QMT连接失败")
            return False

    except Exception as e:
        print(f"❌ QMT连接测试失败: {e}")
        print("💡 尝试直接连接...")

        try:
            result = xtdata.connect()
            print(f"📊 连接结果: {result}")
            # 无论返回值如何，都尝试继续
            return True
        except Exception as e2:
            print(f"❌ 连接尝试失败: {e2}")
            return False


def get_stock_list():
    """获取股票列表"""
    print("\n" + "="*60)
    print("📋 获取股票列表")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return []

    try:
        # 获取不同板块的股票
        print("正在获取各板块股票列表...")

        sectors = {
            '深证主板A股': '深证主板A股',
            '上证主板A股': '上证主板A股',
            '创业板': '创业板',
            '科创板': '科创板'
        }

        all_stocks = []
        for sector_name, sector_key in sectors.items():
            try:
                stocks = xtdata.get_stock_list_in_sector(sector_key)
                if stocks:
                    print(f"✅ {sector_name}: {len(stocks)} 只")
                    all_stocks.extend(stocks)
                else:
                    print(f"⚠️ {sector_name}: 0 只")
            except Exception as e:
                print(f"❌ {sector_name}: 获取失败 - {e}")

        # 去重
        all_stocks = list(set(all_stocks))
        print(f"\n📊 总计获取 {len(all_stocks)} 只A股")

        return all_stocks[:10]  # 返回前10只用于演示

    except Exception as e:
        print(f"❌ 获取股票列表失败: {e}")
        return ['000001.SZ', '600000.SH', '300001.SZ']  # fallback


def download_tick_data(symbol='000001.SZ'):
    """下载Tick数据演示"""
    print("\n" + "="*60)
    print("📈 Tick数据下载演示")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 设置时间范围（最近2个交易日）
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=2)).strftime('%Y%m%d')

        print(f"📊 获取 {symbol} Tick数据")
        print(f"⏰ 时间范围: {start_date} - {end_date}")

        # 使用官方API获取tick数据
        tick_data = xtdata.get_market_data(
            stock_list=[symbol],
            period='tick',
            start_time=start_date,
            end_time=end_date,
            count=-1,
            dividend_type='front'
        )

        if tick_data and symbol in tick_data:
            df = tick_data[symbol]
            print(f"✅ 成功获取 {len(df)} 条Tick数据")

            if not df.empty:
                print("\n📋 Tick数据结构:")
                print(f"   - 列数: {len(df.columns)}")
                print(f"   - 字段: {list(df.columns)}")

                print("\n📄 数据示例 (前3行):")
                print(df.head(3).to_string())

                # 展示关键字段统计
                if 'lastPrice' in df.columns:
                    price_col = 'lastPrice'
                elif 'price' in df.columns:
                    price_col = 'price'
                else:
                    price_col = df.columns[1]  # 假设第二列是价格

                print(f"\n📊 数据统计:")
                print(f"   - 价格范围: {df[price_col].min():.2f} - {df[price_col].max():.2f}")
                print(f"   - 平均价格: {df[price_col].mean():.2f}")

                if 'volume' in df.columns:
                    print(f"   - 总成交量: {df['volume'].sum():,.0f}")

        else:
            print("❌ 未获取到Tick数据")

    except Exception as e:
        print(f"❌ Tick数据下载失败: {e}")
        import traceback
        traceback.print_exc()


def download_kline_data(symbol='000001.SZ', period='1m'):
    """下载K线数据演示"""
    print("\n" + "="*60)
    print(f"📊 {period} K线数据下载演示")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    try:
        # 设置时间范围（最近5个交易日）
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=5)).strftime('%Y%m%d')

        print(f"📊 获取 {symbol} {period} K线数据")
        print(f"⏰ 时间范围: {start_date} - {end_date}")

        # 使用官方API获取K线数据
        kline_data = xtdata.get_market_data(
            stock_list=[symbol],
            period=period,
            start_time=start_date,
            end_time=end_date,
            count=-1,
            dividend_type='front'
        )

        if kline_data and symbol in kline_data:
            df = kline_data[symbol]
            print(f"✅ 成功获取 {len(df)} 条K线数据")

            if not df.empty:
                print("\n📋 K线数据结构:")
                print(f"   - 列数: {len(df.columns)}")
                print(f"   - 字段: {list(df.columns)}")

                print("\n📄 数据示例 (前5行):")
                print(df.head().to_string())

                # OHLCV统计
                if all(col in df.columns for col in ['open', 'high', 'low', 'close']):
                    print(f"\n📊 OHLCV统计:")
                    print(f"   - 开盘价: {df['open'].iloc[0]:.2f}")
                    print(f"   - 最高价: {df['high'].max():.2f}")
                    print(f"   - 最低价: {df['low'].min():.2f}")
                    print(f"   - 收盘价: {df['close'].iloc[-1]:.2f}")

                    if 'volume' in df.columns:
                        print(f"   - 总成交量: {df['volume'].sum():,.0f}")

                    # 计算涨跌幅
                    price_change = (df['close'].iloc[-1] - df['open'].iloc[0]) / df['open'].iloc[0] * 100
                    print(f"   - 涨跌幅: {price_change:+.2f}%")

        else:
            print("❌ 未获取到K线数据")

    except Exception as e:
        print(f"❌ K线数据下载失败: {e}")
        import traceback
        traceback.print_exc()


def demonstrate_frequencies():
    """演示不同频率的数据"""
    print("\n" + "="*60)
    print("🔄 多频率数据演示")
    print("="*60)

    if not QMT_AVAILABLE:
        print("❌ QMT不可用")
        return

    # 测试不同频率
    frequencies = ['1m', '5m', '15m', '30m', '1h', '1d']
    symbol = '600036.SH'  # 招商银行

    # 设置较短的时间范围以避免数据量过大
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=2)).strftime('%Y%m%d')

    print(f"📊 获取 {symbol} 多频率数据")
    print(f"⏰ 时间范围: {start_date} - {end_date}")
    print("")

    for freq in frequencies:
        try:
            print(f"🔸 {freq} K线:")
            kline_data = xtdata.get_market_data(
                stock_list=[symbol],
                period=freq,
                start_time=start_date,
                end_time=end_date,
                count=10,  # 限制获取数量
                dividend_type='front'
            )

            if kline_data and symbol in kline_data:
                df = kline_data[symbol]
                print(f"   ✅ {len(df)} 条数据")
                if not df.empty and 'close' in df.columns:
                    print(f"   📈 收盘价: {df['close'].iloc[-1]:.2f}")
            else:
                print(f"   ❌ 未获取到数据")

        except Exception as e:
            print(f"   ❌ 获取失败: {e}")


def main():
    """主演示函数"""
    print("🚀 QMT数据下载简化演示")
    print("直接使用QMT官方API (xtquant.xtdata)")
    print("")

    # 环境检查
    if not QMT_AVAILABLE:
        print("❌ QMT不可用，请检查:")
        print("   1. QMT客户端是否已启动并登录")
        print("   2. xtquant包是否已安装")
        return

    try:
        # 1. 连接测试 (即使连接失败也继续演示)
        test_qmt_connection()
        print("⚠️ 继续演示，直接尝试获取数据...")

        # 2. 获取股票列表
        stocks = get_stock_list()
        demo_symbol = stocks[0] if stocks else '000001.SZ'
        print(f"\n🎯 将使用股票 {demo_symbol} 进行演示")

        # 3. Tick数据演示
        download_tick_data(demo_symbol)

        # 4. 1分钟K线演示
        download_kline_data(demo_symbol, '1m')

        # 5. 多频率演示
        demonstrate_frequencies()

        print("\n" + "="*60)
        print("✅ QMT数据演示完成!")
        print("📝 所有API接口:")
        print("   - xtdata.connect()                    # 连接QMT")
        print("   - xtdata.get_stock_list_in_sector()   # 获取股票列表")
        print("   - xtdata.get_market_data()            # 获取市场数据")
        print("   - xtdata.get_full_tick()              # 获取完整tick")
        print("   - xtdata.get_trading_date()           # 获取交易日期")
        print("="*60)

    except KeyboardInterrupt:
        print("\n⚠️ 用户中断演示")
    except Exception as e:
        print(f"\n❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()