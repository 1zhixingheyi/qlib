#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
下载今日A股日线行情数据
使用Tushare API获取最新股票数据
"""

import pandas as pd
from pathlib import Path
import sys
from datetime import datetime, timedelta

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / 'scripts'))

from data_collector.tushare_collector.collector import TushareCollector


def download_today_stock_data():
    """下载今日A股日线行情数据"""

    # 创建Tushare收集器
    print("🚀 初始化Tushare数据收集器...")
    collector = TushareCollector(save_dir="data/daily")

    # 计算日期
    today = datetime.now()
    trade_date = today.strftime('%Y%m%d')

    print(f"📅 目标日期: {trade_date}")
    print(f"📊 积分层级: {collector.points_level}")
    print(f"⚡ 频率限制: {collector.points_per_minute}/分钟")

    try:
        # 获取所有A股股票列表
        print("\n📋 获取股票基本信息...")
        stock_basic = collector.pro_client.stock_basic(
            exchange='',
            list_status='L',  # L: 上市 D: 退市 P: 暂停
            fields='ts_code,symbol,name,area,industry,market,list_date'
        )

        print(f"✅ 获取到 {len(stock_basic)} 只股票")

        # 过滤A股（排除北交所等）
        a_stocks = stock_basic[stock_basic['market'].isin(['主板', '中小板', '创业板'])]
        # 或者更精确的过滤
        a_stocks = stock_basic[
            stock_basic['ts_code'].str.endswith(('.SH', '.SZ'))
        ]

        print(f"🎯 A股数量: {len(a_stocks)} 只")

        # 分批下载日线数据
        print(f"\n📥 开始下载 {trade_date} 日线行情数据...")

        all_data = []
        batch_size = 100  # 每批100只股票

        for i in range(0, len(a_stocks), batch_size):
            batch = a_stocks.iloc[i:i+batch_size]
            symbols = batch['ts_code'].tolist()

            print(f"⬇️  下载进度: {i+1}-{min(i+batch_size, len(a_stocks))}/{len(a_stocks)}")

            try:
                # 下载日线数据
                daily_data = collector.pro_client.daily(
                    ts_code=symbols,
                    trade_date=trade_date,
                    fields='ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount'
                )

                if not daily_data.empty:
                    all_data.append(daily_data)
                    print(f"   ✅ 获取到 {len(daily_data)} 条数据")
                else:
                    print(f"   ⚠️  当日无交易数据或非交易日")

            except Exception as e:
                print(f"   ❌ 下载失败: {e}")
                continue

        # 合并所有数据
        if all_data:
            final_data = pd.concat(all_data, ignore_index=True)

            # 保存数据
            output_file = f"data/daily/stock_daily_{trade_date}.csv"
            Path(output_file).parent.mkdir(parents=True, exist_ok=True)

            final_data.to_csv(output_file, index=False, encoding='utf-8-sig')

            print(f"\n📊 数据下载完成!")
            print(f"📁 保存路径: {output_file}")
            print(f"📈 总记录数: {len(final_data)} 条")

            # 显示数据概览
            print(f"\n📋 数据概览:")
            print(f"   - 涨跌统计: 涨 {len(final_data[final_data['pct_chg'] > 0])} 只")
            print(f"   - 跌: {len(final_data[final_data['pct_chg'] < 0])} 只")
            print(f"   - 平盘: {len(final_data[final_data['pct_chg'] == 0])} 只")
            print(f"   - 平均涨幅: {final_data['pct_chg'].mean():.2f}%")
            print(f"   - 最大涨幅: {final_data['pct_chg'].max():.2f}%")
            print(f"   - 最大跌幅: {final_data['pct_chg'].min():.2f}%")

            # 显示前10条数据
            print(f"\n🔍 前10条数据预览:")
            print(final_data.head(10).to_string(index=False))

            return final_data

        else:
            print(f"\n⚠️  {trade_date} 无交易数据，可能是非交易日")
            return None

    except Exception as e:
        print(f"\n❌ 下载失败: {e}")
        return None


def check_trading_status():
    """检查今日是否为交易日"""
    today = datetime.now().strftime('%Y%m%d')

    try:
        collector = TushareCollector(save_dir="data/daily")

        # 获取交易日历
        trade_cal = collector.pro_client.trade_cal(
            exchange='SSE',  # 上交所
            start_date=today,
            end_date=today
        )

        if not trade_cal.empty:
            is_open = trade_cal['is_open'].iloc[0]
            if is_open == 1:
                print(f"✅ {today} 是交易日")
                return True
            else:
                print(f"📴 {today} 非交易日")
                return False
        else:
            print(f"❓ 无法确定 {today} 的交易状态")
            return False

    except Exception as e:
        print(f"❌ 检查交易状态失败: {e}")
        return True  # 如果无法确定，假设是交易日


def get_recent_trading_day():
    """获取最近一个交易日"""
    today = datetime.now()

    # 最多向前查找7天
    for i in range(7):
        check_date = (today - timedelta(days=i)).strftime('%Y%m%d')

        try:
            collector = TushareCollector(save_dir="data/daily")

            # 检查是否为交易日
            trade_cal = collector.pro_client.trade_cal(
                exchange='SSE',
                start_date=check_date,
                end_date=check_date
            )

            if not trade_cal.empty and trade_cal['is_open'].iloc[0] == 1:
                print(f"📅 最近交易日: {check_date}")
                return check_date

        except Exception as e:
            print(f"检查 {check_date} 失败: {e}")
            continue

    # 如果都失败了，返回上一个工作日
    last_weekday = (today - timedelta(days=1)).strftime('%Y%m%d')
    print(f"📅 使用上一个工作日: {last_weekday}")
    return last_weekday


if __name__ == "__main__":
    print("=" * 60)
    print("🏦 A股日线行情数据下载工具")
    print("=" * 60)

    # 总是获取最近交易日的数据（无论今天是否交易日）
    print("\n🔄 获取最近交易日数据...")
    trade_date = get_recent_trading_day()

    # 下载最近交易日数据
    def download_recent_data():
        collector = TushareCollector(save_dir="data/daily")

        print(f"\n📥 下载 {trade_date} 日线数据...")

        try:
            # 获取日线数据
            daily_data = collector.pro_client.daily(
                trade_date=trade_date,
                fields='ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount'
            )

            if not daily_data.empty:
                output_file = f"data/daily/stock_daily_{trade_date}.csv"
                Path(output_file).parent.mkdir(parents=True, exist_ok=True)

                daily_data.to_csv(output_file, index=False, encoding='utf-8-sig')

                print(f"✅ 数据下载完成!")
                print(f"📁 保存路径: {output_file}")
                print(f"📈 总记录数: {len(daily_data)} 条")

                # 显示数据概览
                print(f"\n📋 {trade_date} 数据概览:")
                print(f"   - 涨: {len(daily_data[daily_data['pct_chg'] > 0])} 只")
                print(f"   - 跌: {len(daily_data[daily_data['pct_chg'] < 0])} 只")
                print(f"   - 平盘: {len(daily_data[daily_data['pct_chg'] == 0])} 只")
                print(f"   - 平均涨幅: {daily_data['pct_chg'].mean():.2f}%")
                print(f"   - 最大涨幅: {daily_data['pct_chg'].max():.2f}%")
                print(f"   - 最大跌幅: {daily_data['pct_chg'].min():.2f}%")

                # 显示前10条数据
                print(f"\n🔍 前10条数据预览:")
                print(daily_data.head(10).to_string(index=False))

                return daily_data
            else:
                print(f"❌ {trade_date} 无数据")
                return None

        except Exception as e:
            print(f"❌ 下载失败: {e}")
            return None

    # 下载最近交易日数据
    download_recent_data()

    print("\n" + "=" * 60)
    print("🎉 任务完成!")
    print("=" * 60)