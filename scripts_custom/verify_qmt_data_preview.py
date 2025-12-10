#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
验证QMT数据预览功能
只处理少量股票，快速验证数据预览是否工作
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv
    env_path = project_root / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✓ 已加载环境配置文件: {env_path}")
except ImportError:
    print("警告：未安装python-dotenv")

try:
    from xtquant import xtdata
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    print("✓ QMT模块导入成功")
except ImportError as e:
    print(f"✗ QMT模块导入失败: {e}")
    sys.exit(1)

class SimpleQMTDownloader:
    """简化的QMT下载器，专门测试数据预览"""

    def __init__(self):
        # 连接QMT
        self.connect_qmt()
        self._preview_count = 0

    def connect_qmt(self):
        """连接QMT"""
        print("连接QMT...")
        result = xtdata.connect()
        if result is None:
            print("✗ QMT连接失败")
            return False
        print("✓ QMT连接成功")
        return True

    def log_data_preview(self, stock, period, df):
        """记录数据预览"""
        if df is None or df.empty:
            print(f"⚠️ {stock} 数据为空或None")
            return

        # 最多显示3只股票的预览
        if self._preview_count >= 3:
            print(f"... (省略更多股票数据预览)")
            return

        self._preview_count += 1

        print(f"\n📊 {stock} {period} 数据预览 (前5行):")
        print("=" * 80)

        # 显示列信息
        print(f"数据列: {list(df.columns)}")
        print(f"数据形状: {df.shape}")
        print(f"索引类型: {type(df.index).__name__}")
        print(f"索引范围: {df.index.min()} - {df.index.max()}")

        # 显示前5行数据
        print(f"\n📈 前5行数据:")
        print(df.head().to_string())

        # 显示数据类型
        print(f"\n📋 数据类型:")
        print(df.dtypes.to_string())

        # 显示基本统计信息
        if len(df) > 0:
            print(f"\n📊 基本统计:")
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                # 只显示非空列的统计
                valid_cols = [col for col in numeric_cols if not df[col].isnull().all()]
                if valid_cols:
                    stats = df[valid_cols].describe().to_string()
                    print(stats)

        print("=" * 80)
        print("")

    def test_data_preview(self):
        """测试数据预览功能"""
        print("="*60)
        print("验证QMT数据预览功能")
        print("="*60)

        try:
            # 获取股票列表
            print("获取股票列表...")
            stock_list = xtdata.get_stock_list_in_sector('沪深A股')
            print(f"✓ 获取到 {len(stock_list)} 只股票")

            # 选择前3只股票进行测试
            test_stocks = stock_list[:3]
            print(f"测试股票: {test_stocks}")

            # 设置合理的日期范围（过去1年）
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')

            print(f"\n数据时间范围: {start_date} - {end_date}")

            success_count = 0
            for i, stock in enumerate(test_stocks, 1):
                print(f"\n--- 处理第 {i} 只股票: {stock} ---")

                # 先尝试下载历史数据（确保有数据）
                try:
                    print(f"确保 {stock} 有历史数据...")
                    xtdata.download_history_data(
                        stock_code=stock,
                        period='1d',
                        start_time=start_date,
                        end_time=end_date,
                        incrementally=True
                    )
                    print(f"✓ {stock} 历史数据准备完成")
                except Exception as e:
                    print(f"⚠️ {stock} 历史数据准备失败: {e}")

                # 测试不同的获取方法
                methods = [
                    ("get_market_data_ex (count=20)", lambda: xtdata.get_market_data_ex(
                        stock_list=[stock], period='1d', count=20)),
                    ("get_market_data_ex (指定时间)", lambda: xtdata.get_market_data_ex(
                        stock_list=[stock], period='1d',
                        start_time=start_date, end_time=end_date, count=50)),
                    ("get_market_data (count=20)", lambda: xtdata.get_market_data(
                        stock_list=[stock], period='1d', count=20)),
                ]

                for method_name, method_func in methods:
                    try:
                        print(f"\n尝试 {method_name}...")
                        data = method_func()

                        if data and isinstance(data, dict) and stock in data:
                            df = data[stock]
                            print(f"✓ {method_name} 获取成功!")
                            self.log_data_preview(stock, '1d', df)
                            success_count += 1
                            break
                        else:
                            print(f"❌ {method_name} 返回空数据")
                            if isinstance(data, dict):
                                print(f"   可用键: {list(data.keys()) if hasattr(data, 'keys') else '无'}")
                    except Exception as e:
                        print(f"❌ {method_name} 异常: {e}")

                # 只处理前3只股票
                if i >= 3:
                    break

            print(f"\n" + "="*60)
            print(f"📋 验证结果总结:")
            print(f"✓ 成功处理股票: {success_count}/{len(test_stocks)}")
            print(f"✓ 数据预览功能: {'正常' if success_count > 0 else '需要调试'}")
            print("="*60)

            return success_count > 0

        except Exception as e:
            print(f"❌ 验证过程异常: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    print("开始验证QMT数据预览功能...")

    downloader = SimpleQMTDownloader()
    success = downloader.test_data_preview()

    if success:
        print("\n🎉 QMT数据预览功能验证成功!")
        print("\n💡 数据预览功能正常工作!")
    else:
        print("\n❌ QMT数据预览功能验证失败")
        print("\n💡 需要进一步调试数据获取问题")

    input("\n按回车键退出...")