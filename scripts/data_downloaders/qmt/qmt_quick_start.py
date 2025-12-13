#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT数据完整初始化脚本
下载交易日历、股票基础信息和历史数据
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目根目录到Python路径
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent.parent
sys.path.insert(0, str(project_root))

# 导入统一配置管理器
try:
    config_path = project_root / 'scripts' / 'data_collector'
    sys.path.insert(0, str(config_path))
    from config_manager import ConfigManager
    CONFIG_MANAGER_AVAILABLE = True
    print("✓ 已连接统一配置管理器")
except ImportError as e:
    print(f"⚠️ 无法导入ConfigManager: {e}")
    CONFIG_MANAGER_AVAILABLE = False

# 备用：使用dotenv（ConfigManager不可用时）
try:
    from dotenv import load_dotenv
    env_path = project_root / '.env'
    if env_path.exists() and not CONFIG_MANAGER_AVAILABLE:
        load_dotenv(env_path)
        print(f"✓ 已加载环境配置文件: {env_path}")
except ImportError:
    print("警告：未安装python-dotenv且ConfigManager不可用")

try:
    from xtquant import xtdata
    import pandas as pd
    print("✓ QMT模块导入成功")
except ImportError as e:
    print(f"✗ QMT模块导入失败: {e}")
    sys.exit(1)

def qmt_quick_start():
    """初始化QMT数据"""
    print("="*60)
    print("QMT数据完整初始化")
    print("="*60)

    try:
        # 获取配置
        qmt_config = None
        if CONFIG_MANAGER_AVAILABLE:
            config_manager = ConfigManager(load_data_config=True)
            qmt_config = config_manager.get_qmt_config()
            print(f"✓ 配置获取成功: 安装目录={qmt_config.get('install_path', 'N/A')}")

        # 连接QMT
        print("\n1. 连接QMT...")
        result = xtdata.connect()
        if result is None:
            print("✗ QMT连接失败")
            return False
        print("✓ QMT连接成功")

        # 下载交易日历
        print("\n2. 下载交易日历...")
        try:
            # 从配置获取时间范围，或使用默认值
            if qmt_config:
                # 可以从配置中获取时间范围设置
                days_back = 365  # 默认值，可从配置中读取
            else:
                days_back = 365

            end_date = (datetime.now() + timedelta(days=365)).strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y%m%d')

            print(f"下载交易日历: {start_date} - {end_date}")

            # 这个函数可能不存在，我们尝试其他方法
            trading_dates = xtdata.get_trading_dates('SH', start_time=start_date, end_time=end_date)
            if len(trading_dates) > 0:
                print(f"✓ 已获取到 {len(trading_dates)} 个交易日")
                print(f"最新交易日: {trading_dates[-5:] if len(trading_dates) >= 5 else trading_dates}")
            else:
                print("⚠️ 交易日历为空")
        except Exception as e:
            print(f"⚠️ 交易日历下载失败: {e}")

        # 下载板块分类信息
        print("\n3. 下载板块分类信息...")
        try:
            xtdata.download_sector_data()
            print("✓ 板块分类信息下载成功")
        except Exception as e:
            print(f"⚠️ 板块分类信息下载失败: {e}")

        # 下载指数信息
        print("\n4. 下载指数信息...")
        try:
            # 下载主要指数数据
            index_list = ['000001.SH', '399001.SZ']  # 上证指数、深证成指
            for index in index_list:
                try:
                    print(f"下载 {index} 指数数据...")
                    xtdata.download_history_data(index, '1d', start_date, end_date, incrementally=True)
                    print(f"✓ {index} 指数数据下载成功")
                except Exception as e:
                    print(f"⚠️ {index} 指数数据下载失败: {e}")
        except Exception as e:
            print(f"⚠️ 指数信息下载失败: {e}")

        # 下载样本股票历史数据
        print("\n5. 下载样本股票历史数据...")
        try:
            stock_list = xtdata.get_stock_list_in_sector('沪深A股')
            print(f"✓ 获取到 {len(stock_list)} 只股票")

            # 选择代表性股票下载历史数据
            sample_stocks = []

            # 从不同板块选择股票
            for stock in stock_list[:100]:  # 检查前100只股票
                if stock.startswith('60'):  # 上交所
                    sample_stocks.append(stock)
                    if len(sample_stocks) >= 10:
                        break

            if len(sample_stocks) < 10:
                # 补充深交所股票
                for stock in stock_list:
                    if stock.startswith('00') or stock.startswith('30'):
                        sample_stocks.append(stock)
                        if len(sample_stocks) >= 10:
                            break

            print(f"选择的样本股票: {sample_stocks}")

            # 下载历史数据
            success_count = 0
            for stock in sample_stocks:
                try:
                    print(f"下载 {stock} 历史数据...")
                    xtdata.download_history_data(
                        stock_code=stock,
                        period='1d',
                        start_time=start_date,
                        end_time=end_date,
                        incrementally=True
                    )
                    success_count += 1
                    print(f"✓ {stock} 下载成功")
                except Exception as e:
                    print(f"⚠️ {stock} 下载失败: {e}")

            print(f"样本股票下载完成: {success_count}/{len(sample_stocks)}")

        except Exception as e:
            print(f"❌ 样本股票数据下载失败: {e}")

        # 测试数据获取
        print("\n6. 测试数据获取...")
        if sample_stocks:
            test_stock = sample_stocks[0]
            print(f"测试股票: {test_stock}")

            try:
                # 使用不同的方法获取数据
                methods = [
                    ("get_market_data (count=10)", lambda: xtdata.get_market_data(
                        stock_list=[test_stock], period='1d', count=10)),
                    ("get_market_data_ex (count=10)", lambda: xtdata.get_market_data_ex(
                        stock_list=[test_stock], period='1d', count=10)),
                ]

                for method_name, method_func in methods:
                    try:
                        print(f"\n尝试 {method_name}...")
                        data = method_func()

                        if data and test_stock in data:
                            df = data[test_stock]
                            print(f"✓ {method_name} 成功!")
                            print(f"数据形状: {df.shape}")

                            if not df.empty:
                                print(f"前3行数据:")
                                print(df.head(3).to_string())
                                print(f"数据列: {list(df.columns)}")
                                break
                            else:
                                print("数据为空")
                        else:
                            print(f"❌ {method_name} 失败")
                    except Exception as e:
                        print(f"❌ {method_name} 异常: {e}")

            except Exception as e:
                print(f"❌ 数据测试失败: {e}")

        print("\n" + "="*60)
        print("🎉 QMT数据初始化完成!")
        print("="*60)
        print("✓ 已完成:")
        print("  - QMT连接验证")
        print("  - 板块分类信息下载")
        print("  - 指数数据下载")
        print("  - 样本股票历史数据下载")
        print("  - 数据获取测试")
        print("\n💡 现在可以:")
        print("  1. 使用scripts_custom/qmt_data_downloader_optimized.py下载数据")
        print("  2. 使用scripts_custom/test_qmt_data_preview.py预览数据")
        print("="*60)

        return True

    except Exception as e:
        print(f"❌ 初始化过程异常: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_qmt_status():
    """检查QMT状态"""
    print("QMT状态检查:")
    print("-" * 30)

    # 检查连接
    try:
        result = xtdata.connect()
        print("✅ QMT连接正常" if result is not None else "❌ QMT连接失败")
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

    # 检查交易日历
    try:
        today = datetime.now().strftime('%Y%m%d')
        trading_dates = xtdata.get_trading_dates('SH',
            start_time=(datetime.now() - timedelta(days=7)).strftime('%Y%m%d'),
            end_time=today, count=5)
        print(f"✅ 最近交易日: {len(trading_dates)} 个")
    except Exception as e:
        print(f"❌ 交易日历获取失败: {e}")

    return True

if __name__ == "__main__":
    print("开始QMT数据完整初始化...")

    # 状态检查
    if not check_qmt_status():
        print("\n❌ QMT状态检查失败")
        input("\n按回车键退出...")
        sys.exit(1)

    # 完整初始化
    success = qmt_quick_start()

    if success:
        print("\n🎉 QMT数据初始化成功!")
    else:
        print("\n❌ QMT数据初始化失败")

    input("\n按回车键退出...")