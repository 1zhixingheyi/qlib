#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QMT连接测试脚本

基于迅投官网推荐用法的连接和API测试
"""

import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR))

try:
    import xtquant.xtdata as xtdata
    QMT_AVAILABLE = True
    print("✅ xtquant模块导入成功")
except ImportError as e:
    QMT_AVAILABLE = False
    print(f"❌ xtquant模块导入失败: {e}")
    print("请安装: pip install xtquant")
    sys.exit(1)


def test_connection():
    """测试QMT连接 (基于官方推荐用法)"""
    print("\n🔗 测试QMT连接...")
    print("-" * 50)

    try:
        # 导入配置管理器检查环境变量配置
        try:
            from config_manager import get_config_manager
            config = get_config_manager()
            qmt_config = config.get_qmt_config()

            print("📋 QMT环境变量配置:")
            print(f"   - 安装路径: {qmt_config.get('install_path', '未配置')}")
            print(f"   - 可执行文件: {qmt_config.get('executable_path', '未配置')}")
            print(f"   - 连接模式: {qmt_config.get('connection_mode', 'standard')}")
            print(f"   - 会话ID: {qmt_config.get('session_id', 6689)}")

            # 验证配置
            if not config.validate_qmt_config():
                print("⚠️ QMT配置验证失败，但继续测试...")

        except ImportError:
            print("⚠️ 配置管理器未找到，使用默认配置")

        # 官方推荐的连接方式
        print("正在连接QMT服务器...")
        result = xtdata.connect()

        if result == 0:
            print("✅ QMT连接成功")
            return True
        else:
            print(f"❌ QMT连接失败，错误码: {result}")
            print("\n可能的原因:")
            print("1. QMT客户端未启动")
            print("2. 未登录QMT账户")
            print("3. 网络连接问题")
            print("4. 账户权限不足")
            print("5. 配置文件中的路径不正确")
            return False

    except Exception as e:
        print(f"❌ 连接异常: {e}")
        return False


def test_basic_api():
    """测试基础API功能"""
    print("\n🧪 测试基础API功能...")
    print("-" * 50)

    try:
        # 测试1: 获取交易日历
        print("1. 获取交易日历...")
        trading_date = xtdata.get_trading_date('SH')
        if trading_date:
            print(f"   ✅ 上证交易日: {trading_date}")
        else:
            print("   ❌ 获取交易日历失败")
            return False

        # 测试2: 获取股票列表
        print("2. 获取股票列表...")
        try:
            # 获取少量股票进行测试
            sz_stocks = xtdata.get_stock_list_in_sector('深证主板A股')
            if sz_stocks:
                print(f"   ✅ 深证主板股票数量: {len(sz_stocks)}")
                test_stocks = sz_stocks[:3]  # 取前3只股票测试
            else:
                # 使用默认测试股票
                test_stocks = ['000001.SZ', '000002.SZ', '600000.SH']
                print(f"   ⚠️  使用默认测试股票: {test_stocks}")
        except:
            test_stocks = ['000001.SZ', '000002.SZ', '600000.SH']
            print(f"   ⚠️  使用默认测试股票: {test_stocks}")

        # 测试3: 获取K线数据
        print("3. 获取K线数据...")
        test_stock = test_stocks[0]
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=5)).strftime('%Y%m%d')

        print(f"   测试股票: {test_stock}")
        print(f"   时间范围: {start_date} - {end_date}")

        # 官方推荐的get_market_data用法
        kline_data = xtdata.get_market_data(
            stock_list=[test_stock],
            period='1d',
            start_time=start_date,
            end_time=end_date,
            count=-1,
            dividend_type='front'
        )

        if kline_data and test_stock in kline_data:
            df = kline_data[test_stock]
            print(f"   ✅ 获取到 {len(df)} 条日线数据")
            print(f"   数据列: {list(df.columns)}")
            if not df.empty:
                print(f"   最新数据日期: {df.index[-1] if hasattr(df.index, '[-1]') else 'N/A'}")
        else:
            print("   ❌ 获取K线数据失败")
            return False

        return True

    except Exception as e:
        print(f"❌ API测试异常: {e}")
        return False


def test_different_frequencies():
    """测试不同频率数据"""
    print("\n📊 测试不同频率数据...")
    print("-" * 50)

    test_stock = '000001.SZ'
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=2)).strftime('%Y%m%d')

    frequencies = [
        ('tick', 'tick数据'),
        ('1m', '1分钟K线'),
        ('5m', '5分钟K线'),
        ('15m', '15分钟K线'),
        ('1d', '日K线')
    ]

    success_count = 0

    for period, desc in frequencies:
        try:
            print(f"测试 {desc} ({period})...")

            if period == 'tick':
                # tick数据通常只支持很短的时间范围
                tick_end = datetime.now()
                tick_start = tick_end - timedelta(hours=1)
                start_str = tick_start.strftime('%Y%m%d')
                end_str = tick_end.strftime('%Y%m%d')
            else:
                start_str = start_date
                end_str = end_date

            data = xtdata.get_market_data(
                stock_list=[test_stock],
                period=period,
                start_time=start_str,
                end_time=end_str,
                count=-1,
                dividend_type='front'
            )

            if data and test_stock in data:
                df = data[test_stock]
                if not df.empty:
                    print(f"   ✅ 成功获取 {len(df)} 条{desc}")
                    success_count += 1
                else:
                    print(f"   ⚠️  {desc}数据为空")
            else:
                print(f"   ❌ {desc}数据获取失败")

            # 添加延迟避免API限制
            time.sleep(0.2)

        except Exception as e:
            print(f"   ❌ {desc}测试异常: {e}")

    print(f"\n频率测试结果: {success_count}/{len(frequencies)} 成功")
    return success_count > 0


def main():
    """主函数"""
    print("🚀 QMT连接和API测试")
    print("=" * 50)

    # 连接测试
    if not test_connection():
        print("\n❌ 连接测试失败，请检查QMT状态")
        return

    # API功能测试
    if not test_basic_api():
        print("\n❌ 基础API测试失败")
        return

    # 频率测试
    test_different_frequencies()

    print("\n" + "=" * 50)
    print("🎉 所有测试完成！")

    # 提供使用建议
    print("\n📋 使用建议:")
    print("1. 确保QMT客户端正在运行并已登录")
    print("2. 调用API时添加适当的延迟(0.1-0.5秒)")
    print("3. 限制并发数不超过16")
    print("4. 处理连接断开的情况，实现自动重连")
    print("5. 定期检查连接状态")

    print("\n📖 更多信息:")
    print("- 官方文档: https://xtquant.readthedocs.io")
    print("- 官网: https://www.xtquant.com")


if __name__ == "__main__":
    main()