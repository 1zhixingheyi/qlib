#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化版A股5分钟数据下载脚本

直接使用Baostock API下载指定股票的5分钟数据
"""

import sys
import time
import pandas as pd
import baostock as bs
from pathlib import Path
from datetime import datetime, timedelta
from tqdm import tqdm

def download_stock_5min_data(symbol, start_date, end_date, save_dir):
    """下载单只股票的5分钟数据"""
    try:
        # 查询5分钟K线数据
        rs = bs.query_history_k_data_plus(
            symbol,
            "date,time,code,open,high,low,close,volume,amount,adjustflag",
            start_date=start_date,
            end_date=end_date,
            frequency="5",
            adjustflag="3"  # 后复权
        )

        if rs.error_code != "0":
            print(f"❌ {symbol} 数据获取失败: {rs.error_msg}")
            return None

        data_list = []
        while rs.error_code == "0" and rs.next():
            data_list.append(rs.get_row_data())

        if not data_list:
            print(f"⚠️  {symbol} 无数据")
            return None

        # 转换为DataFrame
        df = pd.DataFrame(data_list, columns=rs.fields)

        # 数据预处理
        df['time'] = pd.to_datetime(df['time'], format='%Y%m%d%H%M%S%f')
        df['datetime'] = df['time']
        df['symbol'] = df['code'].str.replace('.', '').str.upper()

        # 选择和重命名列
        df = df[['datetime', 'symbol', 'open', 'high', 'low', 'close', 'volume', 'amount']]

        # 保存数据
        filename = f"{df['symbol'].iloc[0]}.csv"
        filepath = save_dir / filename
        df.to_csv(filepath, index=False)

        print(f"✅ {symbol} 下载完成: {len(df)} 条数据")
        return df

    except Exception as e:
        print(f"❌ {symbol} 下载异常: {e}")
        return None

def get_stock_list(limit=None):
    """获取股票列表"""
    print("获取股票列表...")

    # 获取股票基本信息
    rs = bs.query_stock_basic()
    stocks = []

    while rs.error_code == "0" and rs.next():
        row = rs.get_row_data()
        # 过滤正常交易的A股
        if (row[0] and
            row[0].startswith(('sh.60', 'sz.00', 'sz.30')) and
            'ST' not in row[1] and
            row[2] and row[2] != '1'):
            stocks.append(row[0])

    # 限制数量（用于测试）
    if limit and limit > 0:
        stocks = stocks[:limit]

    print(f"获取到 {len(stocks)} 只股票")
    return stocks

def main():
    """主函数"""
    print("🚀 A股5分钟数据下载器")
    print("=" * 50)

    # 配置参数
    end_date = datetime.now().strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d")
    save_dir = Path("./downloaded_5min_data")
    stock_limit = 10  # 限制下载10只股票用于测试

    print(f"📅 时间范围: {start_date} 到 {end_date}")
    print(f"📁 保存目录: {save_dir.absolute()}")
    print(f"📊 股票限制: {stock_limit} 只")

    # 创建保存目录
    save_dir.mkdir(exist_ok=True)

    # 登录Baostock
    login_result = bs.login()
    if login_result.error_code != "0":
        print(f"❌ 登录失败: {login_result.error_msg}")
        return

    print("✅ 登录成功")

    try:
        # 获取股票列表
        stocks = get_stock_list(limit=stock_limit)

        if not stocks:
            print("❌ 未获取到股票列表")
            return

        print(f"\n开始下载 {len(stocks)} 只股票的5分钟数据...")

        successful_downloads = 0
        total_records = 0

        # 逐个下载股票数据
        with tqdm(stocks, desc="下载进度") as pbar:
            for stock in pbar:
                pbar.set_description(f"正在下载 {stock}")

                df = download_stock_5min_data(stock, start_date, end_date, save_dir)

                if df is not None and not df.empty:
                    successful_downloads += 1
                    total_records += len(df)

                # 避免请求过于频繁
                time.sleep(0.5)

        print(f"\n📋 下载结果:")
        print(f"  成功下载: {successful_downloads} 只股票")
        print(f"  总记录数: {total_records:,} 条")
        print(f"  保存目录: {save_dir.absolute()}")

        # 显示下载的文件
        downloaded_files = list(save_dir.glob("*.csv"))
        if downloaded_files:
            print(f"\n📁 下载的文件:")
            for i, file in enumerate(downloaded_files[:10], 1):
                size = file.stat().st_size
                print(f"  {i:2d}. {file.name} ({size:,} bytes)")

            if len(downloaded_files) > 10:
                print(f"  ... 还有 {len(downloaded_files) - 10} 个文件")

        # 数据样例展示
        if downloaded_files:
            sample_file = downloaded_files[0]
            try:
                sample_df = pd.read_csv(sample_file)
                print(f"\n📄 数据样例 ({sample_file.name}):")
                print(sample_df.head())
            except Exception as e:
                print(f"⚠️  无法读取样例文件: {e}")

    except Exception as e:
        print(f"❌ 下载过程异常: {e}")

    finally:
        # 登出
        bs.logout()
        print("✅ 任务完成")

if __name__ == "__main__":
    main()