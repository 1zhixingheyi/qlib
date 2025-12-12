#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare数据下载便捷启动器 - 统一版本
使用现有的ConfigManager，避免重复代码
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def main():
    """主函数"""
    print("=" * 60)
    print("Tushare数据下载便捷启动器 - 统一版本")
    print("=" * 60)

    # 导入配置管理器
    try:
        from scripts.data_collector.config_manager import ConfigManager
        CONFIG_MANAGER_AVAILABLE = True
    except ImportError as e:
        print(f"❌ 导入配置管理器失败: {e}")
        return

    # 加载配置
    config_manager = ConfigManager(load_data_config=True)
    tushare_config = config_manager.get_tushare_config()

    # 检查Tushare token
    token = tushare_config.get('token')
    if not token:
        print("\n❌ 错误：未找到有效的Tushare token")
        print("请在.env.data文件中配置 TUSHARE_TOKEN=your_token_here")
        return

    print(f"\n🔑 Tushare Token: {token[:10]}...{token[-6:]}")

    # 显示配置摘要
    print(f"\n📋 Tushare配置摘要:")
    print(f"   API URL: {tushare_config.get('api_url', 'N/A')}")
    print(f"   每分钟积分: {tushare_config.get('points_per_minute', 'N/A')}")
    print(f"   积分等级: {tushare_config.get('points_level', 'N/A')}")
    print(f"   数据目录: {tushare_config.get('data_dir', 'N/A')}")

    # 检查依赖
    print("\n📦 检查依赖包...")
    try:
        import tushare as ts
        import pandas as pd
        print("✅ tushare 已安装")
        print("✅ pandas 已安装")
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install tushare pandas")
        return

    # 选择下载选项
    print("\n🚀 请选择下载选项:")
    print("1. 运行Tushare完整下载器")
    print("2. 运行基础测试（下载少量数据）")
    print("3. 显示配置信息")
    print("0. 退出")

    try:
        choice = input("\n请输入选项 (0-3): ").strip()

        if choice == "1":
            print("\n🏃 启动Tushare完整下载器...")
            try:
                # 直接使用配置创建下载器
                from scripts.data_downloaders.tushare.tushare_full_downloader import DataDownloadConfig, TushareFullDataDownloader

                # 创建配置，使用从ConfigManager读取的token
                config = DataDownloadConfig(
                    save_dir="tushare_full_data",
                    token=token  # 直接使用已经加载的token
                )

                downloader = TushareFullDataDownloader(config)

                # 运行下载
                results = downloader.download_all_data()
                print("🎉 下载完成！")

            except ImportError as e:
                print(f"❌ 导入Tushare下载器失败: {e}")
                print("请确保文件存在: scripts/data_downloaders/tushare/tushare_full_downloader.py")
            except Exception as e:
                print(f"❌ 运行下载器时出错: {e}")

        elif choice == "2":
            print("\n🧪 运行基础测试...")
            run_basic_test(token)

        elif choice == "3":
            print("\n📋 显示详细配置信息:")
            for key, value in tushare_config.items():
                if 'token' not in key.lower():  # 避免显示完整token
                    print(f"   {key}: {value}")

        elif choice == "0":
            print("\n👋 退出")
            return

        else:
            print("\n❌ 无效选项")

    except KeyboardInterrupt:
        print("\n\n👋 用户中断，退出")
    except Exception as e:
        print(f"\n❌ 运行出错: {e}")

def run_basic_test(token):
    """运行基础测试"""
    try:
        import tushare as ts
        import pandas as pd

        print("正在测试Tushare连接...")

        # 设置token
        ts.set_token(token)
        pro = ts.pro_api()

        # 测试获取交易日历
        print("📅 获取交易日历...")
        cal_df = pro.trade_cal(exchange='SSE', start_date='20241201', end_date='20241210')

        if not cal_df.empty:
            print(f"✅ 成功获取 {len(cal_df)} 条交易日历数据")
            print("\n📊 数据预览:")
            print(cal_df.head().to_string())

            # 测试获取股票基本信息
            print("\n🏢 获取股票基本信息...")
            stock_df = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry,list_date')

            if not stock_df.empty:
                print(f"✅ 成功获取 {len(stock_df)} 条股票基本信息")
                print(f"📈 包含股票: {stock_df['ts_code'].iloc[0]}, {stock_df['name'].iloc[0]} 等")

                # 测试获取单只股票日线数据
                print("\n📈 测试获取股票日线数据...")
                sample_stock = stock_df['ts_code'].iloc[0]
                daily_df = pro.daily(ts_code=sample_stock, start_date='20241201', end_date='20241210')

                if not daily_df.empty:
                    print(f"✅ 成功获取 {sample_stock} 日线数据")
                    print(f"📊 数据范围: {len(daily_df)} 天")

                    # 使用统一下载工具显示数据预览
                    try:
                        from scripts.data_downloaders import create_simple_progress_manager
                        pm = create_simple_progress_manager()
                        pm.show_data_preview(sample_stock, '1d', daily_df, "Tushare测试")
                    except Exception as e:
                        print(f"⚠️  数据预览功能异常: {e}")
                        print(daily_df.head().to_string())
                else:
                    print("⚠️  日线数据获取失败")

            else:
                print("⚠️  股票基本信息获取失败")
        else:
            print("❌ 交易日历获取失败")

        print("\n🎉 基础测试完成！Tushare连接正常")

    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    main()