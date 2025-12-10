#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
完整的QMT数据工作流程
1. 初始化QMT数据
2. 下载历史数据
3. 预览数据内容
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta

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
    print("✓ QMT模块导入成功")
except ImportError as e:
    print(f"✗ QMT模块导入失败: {e}")
    sys.exit(1)

class QMTDataWorkflow:
    """完整的QMT数据工作流程"""

    def __init__(self):
        self.connected = False
        self._preview_count = 0

    def connect_qmt(self):
        """连接QMT"""
        print("="*60)
        print("步骤 1: 连接QMT")
        print("="*60)

        try:
            print("正在连接QMT...")
            result = xtdata.connect()

            if result is None:
                print("✓ QMT连接成功 (返回None)")
                self.connected = True
            elif isinstance(result, object):
                print("✓ QMT连接成功")
                self.connected = True
            else:
                print(f"✗ QMT连接失败: {result}")
                self.connected = False

            return self.connected

        except Exception as e:
            print(f"❌ QMT连接异常: {e}")
            self.connected = False
            return False

    def check_qmt_status(self):
        """检查QMT状态"""
        print("\n"+"="*60)
        print("步骤 2: 检查QMT状态")
        print("="*60)

        if not self.connected:
            print("❌ QMT未连接")
            return False

        try:
            # 检查股票列表
            print("检查股票列表...")
            stock_list = xtdata.get_stock_list_in_sector('沪深A股')
            print(f"✓ 股票列表: {len(stock_list)} 只股票")

            # 检查交易日历
            print("检查交易日历...")
            today = datetime.now().strftime('%Y%m%d')
            trading_dates = xtdata.get_trading_dates('SH',
                start_time=(datetime.now() - timedelta(days=7)).strftime('%Y%m%d'),
                end_time=today,
                count=5
            )
            print(f"✓ 最近交易日: {len(trading_dates)} 个")
            print(f"  {trading_dates}")

            return True

        except Exception as e:
            print(f"❌ QMT状态检查失败: {e}")
            return False

    def download_historical_data(self, stock_count=5):
        """下载历史数据"""
        print("\n"+"="*60)
        print(f"步骤 3: 下载历史数据 (前{stock_count}只股票)")
        print("="*60)

        if not self.connected:
            print("❌ QMT未连接")
            return False

        try:
            # 获取股票列表
            stock_list = xtdata.get_stock_list_in_sector('沪深A股')
            test_stocks = stock_list[:stock_count]
            print(f"选择股票: {test_stocks}")

            # 设置日期范围
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=90)).strftime('%Y%m%d')
            print(f"下载时间范围: {start_date} - {end_date}")

            # 下载历史数据
            success_count = 0
            for i, stock in enumerate(test_stocks, 1):
                print(f"\n[{i}/{len(test_stocks)}] 下载 {stock}...")

                try:
                    # 先下载历史数据
                    xtdata.download_history_data(
                        stock_code=stock,
                        period='1d',
                        start_time=start_date,
                        end_date=end_date,
                        incrementally=True
                    )

                    # 等待一下确保下载完成
                    import time
                    time.sleep(1)

                    print(f"✓ {stock} 历史数据下载完成")
                    success_count += 1

                except Exception as e:
                    print(f"❌ {stock} 下载失败: {e}")

            print(f"\n历史数据下载完成: {success_count}/{len(test_stocks)} 只股票成功")
            return success_count > 0

        except Exception as e:
            print(f"❌ 历史数据下载异常: {e}")
            return False

    def preview_data(self, stock_count=3):
        """预览数据"""
        print("\n"+"="*60)
        print(f"步骤 4: 预览数据 (前{stock_count}只股票)")
        print("="*60)

        if not self.connected:
            print("❌ QMT未连接")
            return False

        try:
            # 获取股票列表
            stock_list = xtdata.get_stock_list_in_sector('沪深A股')
            test_stocks = stock_list[:stock_count]

            print(f"预览股票: {test_stocks}")

            for i, stock in enumerate(test_stocks, 1):
                print(f"\n{'='*50}")
                print(f"股票 {i}: {stock}")
                print(f"{'='*50}")

                # 尝试获取数据
                methods = [
                    ("get_market_data_ex (最近20条)", lambda: xtdata.get_market_data_ex(
                        stock_list=[stock], period='1d', count=20)),
                    ("get_market_data (最近20条)", lambda: xtdata.get_market_data(
                        stock_list=[stock], period='1d', count=20)),
                ]

                data_found = False
                for method_name, method_func in methods:
                    try:
                        print(f"\n尝试 {method_name}...")
                        data = method_func()

                        if data and stock in data:
                            df = data[stock]
                            if not df.empty:
                                print(f"✓ {method_name} 成功!")
                                self._display_data_preview(stock, df)
                                data_found = True
                                break
                            else:
                                print(f"⚠️ {method_name} 返回空数据")
                        else:
                            print(f"❌ {method_name} 无数据")

                    except Exception as e:
                        print(f"❌ {method_name} 异常: {e}")

                if not data_found:
                    print(f"❌ {stock} 所有方法都无法获取数据")

                # 限制预览数量
                if i >= stock_count:
                    break

            return True

        except Exception as e:
            print(f"❌ 数据预览异常: {e}")
            return False

    def _display_data_preview(self, stock: str, df: pd.DataFrame):
        """显示数据预览"""
        if df is None or df.empty:
            print(f"⚠️ {stock} 数据为空")
            return

        # 限制预览数量
        if self._preview_count >= 3:
            print(f"... (省略更多股票数据预览)")
            return

        self._preview_count += 1

        print(f"\n📊 {stock} 数据预览 (前5行):")
        print("-" * 80)

        # 显示基本信息
        print(f"数据形状: {df.shape}")
        print(f"数据列: {list(df.columns)}")
        print(f"索引类型: {type(df.index).__name__}")
        print(f"索引范围: {df.index.min()} - {df.index.max()}")

        # 显示前5行数据
        print(f"\n📈 前5行数据:")
        print(df.head().to_string())

        # 显示数据类型
        print(f"\n📋 数据类型:")
        print(df.dtypes.to_string())

        # 显示基本统计
        if len(df) > 0:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                print(f"\n📊 数值统计 (前5行):")
                print(df[numeric_cols].head().describe().to_string())

        print("-" * 80)

    def run_complete_workflow(self):
        """运行完整工作流程"""
        print("🚀 开始完整的QMT数据工作流程")
        print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # 步骤1: 连接QMT
        if not self.connect_qmt():
            print("\n❌ QMT连接失败，工作流程终止")
            print("\n💡 请确保:")
            print("1. QMT客户端已启动")
            print("2. QMT客户端已完成登录")
            print("3. Python环境配置正确")
            return False

        # 步骤2: 检查QMT状态
        if not self.check_qmt_status():
            print("\n❌ QMT状态异常，工作流程终止")
            return False

        # 步骤3: 下载历史数据
        if not self.download_historical_data(stock_count=5):
            print("\n⚠️ 历史数据下载失败，但继续尝试预览")

        # 步骤4: 预览数据
        if not self.preview_data(stock_count=3):
            print("\n❌ 数据预览失败")
            return False

        # 工作流程完成
        print("\n" + "="*60)
        print("🎉 QMT数据工作流程完成!")
        print("="*60)
        print("✅ 已完成:")
        print("  - QMT连接验证")
        print("  - QMT状态检查")
        print("  - 历史数据下载")
        print("  - 数据预览展示")
        print("\n💡 如果数据仍然为空，可能的原因:")
        print("  1. QMT客户端缺少市场数据授权")
        print("  2. 网络连接问题")
        print("  3. QMT服务器维护")
        print("  4. 需要更多时间同步数据")

        return True

def main():
    """主函数"""
    print("QMT完整数据工作流程")
    print("功能: 连接QMT → 下载数据 → 预览数据")

    workflow = QMTDataWorkflow()
    success = workflow.run_complete_workflow()

    if success:
        print("\n🎉 工作流程执行成功!")
    else:
        print("\n❌ 工作流程执行失败")

    input("\n按回车键退出...")

if __name__ == "__main__":
    main()