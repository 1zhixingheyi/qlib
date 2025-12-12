#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT历史数据下载脚本
根据QMT官方文档，先下载历史数据，然后再获取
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

# 统一下载工具导入
try:
    from scripts.data_downloaders import (
        create_simple_progress_manager,
        ProgressLevel,
        TQDM_AVAILABLE
    )
    UNIFIED_UTILS_AVAILABLE = True
except ImportError as e:
    print(f"警告：无法导入统一下载工具 - {e}")
    UNIFIED_UTILS_AVAILABLE = False
    TQDM_AVAILABLE = False

try:
    from xtquant import xtdata
    print("✓ QMT模块导入成功")
except ImportError as e:
    print(f"✗ QMT模块导入失败: {e}")
    sys.exit(1)

def download_qmt_history_data():
    """下载QMT历史数据"""
    print("="*60)
    print("QMT历史数据下载脚本")
    print("="*60)

    # 初始化统一下载工具进度管理器
    progress_manager = None
    if UNIFIED_UTILS_AVAILABLE:
        try:
            progress_manager = create_simple_progress_manager()
            print("✓ 已启用统一下载工具")
        except Exception as e:
            print(f"警告：统一下载工具初始化失败: {e}")
            progress_manager = None

    try:
        # 连接QMT
        print("1. 连接QMT...")
        result = xtdata.connect()
        if result is None:
            print("✗ QMT连接失败")
            return False
        print("✓ QMT连接成功")

        # 下载板块分类信息（重要！）
        print("\n2. 下载板块分类信息...")
        try:
            xtdata.download_sector_data()
            print("✓ 板块分类信息下载成功")
        except Exception as e:
            print(f"⚠️ 板块分类信息下载失败: {e}")

        # 获取股票列表
        print("\n3. 获取股票列表...")
        try:
            stock_list = xtdata.get_stock_list_in_sector('沪深A股')
            print(f"✓ 获取到 {len(stock_list)} 只股票")

            if len(stock_list) == 0:
                print("❌ 股票列表为空，可能板块数据未更新")
                return False

        except Exception as e:
            print(f"❌ 获取股票列表失败: {e}")
            return False

        # 选择测试股票（前5只）
        test_stocks = stock_list[:5]
        print(f"\n4. 测试股票: {test_stocks}")

        # 设置合理的日期范围（过去一年）
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')

        print(f"\n5. 下载历史数据...")
        print(f"时间范围: {start_date} - {end_date}")
        print(f"周期: 1d (日线)")

        # 创建统一下载工具进度条
        download_progress = None
        if progress_manager and TQDM_AVAILABLE:
            try:
                download_progress = progress_manager.create_overall_progress(
                    total_stocks=len(test_stocks),
                    description="下载QMT历史数据"
                )
                print("✓ 已启用实时进度条")
            except Exception as e:
                print(f"警告：进度条创建失败: {e}")

        # 下载历史数据
        success_count = 0
        for i, stock in enumerate(test_stocks, 1):
            print(f"\n[{i}/{len(test_stocks)}] 下载 {stock} 历史数据...")

            try:
                # 使用官方推荐的download_history_data方法
                xtdata.download_history_data(
                    stock_code=stock,
                    period='1d',
                    start_time=start_date,
                    end_time=end_date,
                    incrementally=True  # 增量下载
                )
                print(f"✓ {stock} 历史数据下载成功")
                success_count += 1

                # 更新统一下载工具统计
                if progress_manager:
                    try:
                        progress_manager.update_stats(successful=1)
                    except Exception as stats_e:
                        print(f"警告：统计更新失败: {stats_e}")

            except Exception as e:
                print(f"❌ {stock} 历史数据下载失败: {e}")

                # 更新统一下载工具失败统计
                if progress_manager:
                    try:
                        progress_manager.update_stats(failed=1)
                    except Exception as stats_e:
                        print(f"警告：统计更新失败: {stats_e}")

            # 更新统一下载工具进度条
            if download_progress:
                try:
                    download_progress.update(1)
                except Exception as e:
                    print(f"警告：进度更新失败: {e}")

        # 关闭进度条
        if download_progress:
            try:
                download_progress.close()
            except Exception as e:
                print(f"警告：进度条关闭失败: {e}")

        print(f"\n6. 下载完成统计: {success_count}/{len(test_stocks)} 只股票成功")

        if success_count > 0:
            # 测试数据获取
            print(f"\n7. 测试数据获取...")
            test_stock = test_stocks[0]
            print(f"测试股票: {test_stock}")

            try:
                # 使用get_market_data获取数据
                data = xtdata.get_market_data(
                    stock_list=[test_stock],
                    period='1d',
                    count=10  # 获取最近10条
                )

                if data and test_stock in data and data[test_stock] is not None:
                    df = data[test_stock]
                    if not df.empty:
                        print(f"✅ 数据获取成功!")
                        print(f"数据形状: {df.shape}")
                        print(f"数据列: {list(df.columns)}")

                        # 使用统一下载工具显示数据预览
                        if progress_manager:
                            try:
                                progress_manager.show_data_preview(test_stock, "1d", df, "QMT历史数据")
                            except Exception as e:
                                print(f"警告：数据预览失败，使用默认显示: {e}")
                                print(f"\n前3行数据:")
                                print(df.head(3).to_string())
                        else:
                            print(f"\n前3行数据:")
                            print(df.head(3).to_string())

                        return True
                    else:
                        print("⚠️ 数据获取成功但为空")
                else:
                    print("❌ 数据获取失败")

            except Exception as e:
                print(f"❌ 数据测试失败: {e}")

        return success_count > 0

    except Exception as e:
        print(f"❌ 下载过程异常: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_qmt_environment():
    """检查QMT环境"""
    print("QMT环境检查:")
    print("-" * 30)

    # 检查QMT客户端状态
    try:
        result = xtdata.connect()
        if result is not None:
            print("✅ QMT连接正常")
        else:
            print("❌ QMT连接失败")
            return False
    except Exception as e:
        print(f"❌ QMT连接异常: {e}")
        return False

    # 检查股票列表
    try:
        stocks = xtdata.get_stock_list_in_sector('沪深A股')
        print(f"✅ 股票列表: {len(stocks)} 只")
    except Exception as e:
        print(f"❌ 股票列表获取失败: {e}")
        return False

    return True

if __name__ == "__main__":
    print("开始QMT历史数据下载...")

    # 先检查环境
    if not check_qmt_environment():
        print("\n❌ QMT环境检查失败，请确保:")
        print("1. QMT客户端已启动")
        print("2. QMT客户端已完成登录")
        print("3. Python环境配置正确")
        input("\n按回车键退出...")
        sys.exit(1)

    # 下载历史数据
    success = download_qmt_history_data()

    if success:
        print("\n🎉 QMT历史数据下载成功!")
        print("\n💡 现在可以使用数据下载器获取数据了")
        print("💡 建议运行: python scripts_custom/qmt_data_downloader_optimized.py")
    else:
        print("\n❌ QMT历史数据下载失败")
        print("\n🔧 可能的解决方案:")
        print("1. 确保QMT客户端完全启动并登录")
        print("2. 检查网络连接")
        print("3. 稍后重试")
        print("4. 联系QMT技术支持")

    input("\n按回车键退出...")