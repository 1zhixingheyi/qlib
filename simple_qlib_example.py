#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Qlib简单使用示例
展示如何使用Qlib进行基础的量化分析
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path
from loguru import logger
import matplotlib.pyplot as plt

# 确保在虚拟环境中运行
import qlib
from qlib.data import D
from qlib.constant import REG_CN

def init_qlib():
    """初始化Qlib环境"""
    logger.info("🔧 初始化Qlib环境...")

    # 先尝试使用已有数据
    data_path = Path("E:/Database/.qlib/qlib_data/cn_data")

    if data_path.exists():
        try:
            qlib.init(provider_uri=str(data_path), region=REG_CN)
            logger.info(f"✅ 使用数据路径: {data_path}")
            return True
        except Exception as e:
            logger.warning(f"⚠️  数据初始化失败: {e}")

    # 如果没有数据，使用简化模式
    logger.info("📝 使用简化模式（无需真实数据）")
    return False

def create_sample_data():
    """创建示例数据进行演示"""
    logger.info("📊 创建示例数据...")

    # 创建示例股票数据
    dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
    dates = dates[dates.weekday < 5]  # 只保留工作日

    # 模拟5只股票的OHLCV数据
    stocks = ['000001.SZ', '000002.SZ', '600000.SH', '600036.SH', '600519.SH']

    data_list = []
    for stock in stocks:
        # 生成随机价格数据
        np.random.seed(hash(stock) % 1000)  # 基于股票名称设置随机种子

        close_prices = 100 + np.cumsum(np.random.normal(0, 0.02, len(dates)))
        high_prices = close_prices * (1 + np.abs(np.random.normal(0, 0.01, len(dates))))
        low_prices = close_prices * (1 - np.abs(np.random.normal(0, 0.01, len(dates))))
        open_prices = close_prices + np.random.normal(0, 0.5, len(dates))

        # 确保价格逻辑正确
        high_prices = np.maximum(high_prices, np.maximum(open_prices, close_prices))
        low_prices = np.minimum(low_prices, np.minimum(open_prices, close_prices))

        # 生成交易量
        volumes = np.random.randint(1000000, 10000000, len(dates))

        for i, date in enumerate(dates):
            data_list.append({
                'datetime': date,
                'instrument': stock,
                'close': close_prices[i],
                'high': high_prices[i],
                'low': low_prices[i],
                'open': open_prices[i],
                'volume': volumes[i]
            })

    df = pd.DataFrame(data_list)
    df.set_index('datetime', inplace=True)

    logger.info(f"✅ 创建示例数据: {df.shape}")
    logger.info(f"   - 时间范围: {df.index[0]} 到 {df.index[-1]}")
    logger.info(f"   - 股票数量: {len(df['instrument'].unique())}")

    return df

def calculate_technical_indicators(df):
    """计算技术指标"""
    logger.info("📈 计算技术指标...")

    def calculate_rsi(prices, period=14):
        """计算RSI指标"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def calculate_ma(prices, period):
        """计算移动平均"""
        return prices.rolling(window=period).mean()

    # 为每只股票计算指标
    results = []

    for stock in df['instrument'].unique():
        stock_data = df[df['instrument'] == stock].copy()

        # 计算技术指标
        stock_data['ma5'] = calculate_ma(stock_data['close'], 5)
        stock_data['ma20'] = calculate_ma(stock_data['close'], 20)
        stock_data['rsi'] = calculate_rsi(stock_data['close'], 14)

        # 计算收益率
        stock_data['return_1d'] = stock_data['close'].pct_change(1)
        stock_data['return_5d'] = stock_data['close'].pct_change(5)

        results.append(stock_data)

    df_with_indicators = pd.concat(results)
    logger.info("✅ 技术指标计算完成")
    return df_with_indicators

def generate_trading_signals(df):
    """生成交易信号"""
    logger.info("📊 生成交易信号...")

    signals = []

    for stock in df['instrument'].unique():
        stock_data = df[df['instrument'] == stock].copy()

        # 基于技术指标的简单策略
        stock_data['signal'] = 0  # 0: 持有, 1: 买入, -1: 卖出

        # 买入信号: MA5 > MA20 且 RSI < 30
        buy_condition = (stock_data['ma5'] > stock_data['ma20']) & (stock_data['rsi'] < 30)
        stock_data.loc[buy_condition, 'signal'] = 1

        # 卖出信号: MA5 < MA20 且 RSI > 70
        sell_condition = (stock_data['ma5'] < stock_data['ma20']) & (stock_data['rsi'] > 70)
        stock_data.loc[sell_condition, 'signal'] = -1

        signals.append(stock_data)

    df_signals = pd.concat(signals)

    # 统计信号
    buy_signals = (df_signals['signal'] == 1).sum()
    sell_signals = (df_signals['signal'] == -1).sum()
    hold_signals = (df_signals['signal'] == 0).sum()

    logger.info(f"✅ 信号统计: 买入 {buy_signals}, 卖出 {sell_signals}, 持有 {hold_signals}")

    return df_signals

def analyze_performance(df):
    """分析策略表现"""
    logger.info("📊 分析策略表现...")

    # 计算每只股票的收益
    performance_results = []

    for stock in df['instrument'].unique():
        stock_data = df[df['instrument'] == stock].copy()

        # 计算每日收益
        daily_returns = stock_data['return_1d']

        # 计算累计收益
        cumulative_returns = (1 + daily_returns).cumprod() - 1

        # 计算风险指标
        annual_return = cumulative_returns.iloc[-1] * (252 / len(cumulative_returns))
        volatility = daily_returns.std() * np.sqrt(252)
        sharpe_ratio = annual_return / volatility if volatility > 0 else 0

        # 最大回撤
        running_max = cumulative_returns.expanding().max()
        drawdown = (cumulative_returns - running_max) / running_max
        max_drawdown = drawdown.min()

        performance_results.append({
            'stock': stock,
            'total_return': cumulative_returns.iloc[-1],
            'annual_return': annual_return,
            'volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown
        })

    perf_df = pd.DataFrame(performance_results)
    perf_df.set_index('stock', inplace=True)

    logger.info("✅ 策略表现分析完成:")
    for stock, row in perf_df.iterrows():
        logger.info(f"   {stock}: 总收益 {row['total_return']:.2%}, 年化收益 {row['annual_return']:.2%}, 夏普比率 {row['sharpe_ratio']:.2f}")

    return perf_df

def visualize_results(df, perf_df):
    """可视化结果"""
    logger.info("📈 生成可视化图表...")

    try:
        # 创建图表
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Qlib量化分析示例结果', fontsize=16)

        # 1. 选择一只股票展示价格和技术指标
        sample_stock = df['instrument'].unique()[0]
        stock_data = df[df['instrument'] == sample_stock]

        axes[0, 0].plot(stock_data.index, stock_data['close'], label='收盘价')
        axes[0, 0].plot(stock_data.index, stock_data['ma5'], label='MA5')
        axes[0, 0].plot(stock_data.index, stock_data['ma20'], label='MA20')
        axes[0, 0].set_title(f'{sample_stock} 价格走势')
        axes[0, 0].legend()

        # 2. RSI指标
        axes[0, 1].plot(stock_data.index, stock_data['rsi'], label='RSI')
        axes[0, 1].axhline(y=70, color='r', linestyle='--', label='超买线')
        axes[0, 1].axhline(y=30, color='g', linestyle='--', label='超卖线')
        axes[0, 1].set_title(f'{sample_stock} RSI指标')
        axes[0, 1].legend()

        # 3. 收益率分布
        all_returns = df.groupby('instrument')['return_1d'].mean()
        axes[1, 0].bar(all_returns.index, all_returns.values * 100)
        axes[1, 0].set_title('各股票平均日收益率 (%)')
        axes[1, 0].tick_params(axis='x', rotation=45)

        # 4. 夏普比率对比
        axes[1, 1].bar(perf_df.index, perf_df['sharpe_ratio'])
        axes[1, 1].set_title('各股票夏普比率')
        axes[1, 1].tick_params(axis='x', rotation=45)
        axes[1, 1].axhline(y=0, color='black', linestyle='-', alpha=0.3)

        plt.tight_layout()

        # 保存图表
        output_dir = Path("./qlib_analysis_results")
        output_dir.mkdir(exist_ok=True)

        chart_path = output_dir / "quant_analysis_chart.png"
        plt.savefig(chart_path, dpi=300, bbox_inches='tight')
        logger.info(f"✅ 图表已保存: {chart_path}")

        # 保存数据
        df.to_csv(output_dir / "stock_data_with_signals.csv")
        perf_df.to_csv(output_dir / "performance_summary.csv")
        logger.info(f"✅ 数据已保存到: {output_dir}")

        plt.show()

    except Exception as e:
        logger.warning(f"⚠️  可视化失败: {e}")
        logger.info("请确保安装了matplotlib: pip install matplotlib")

def main():
    """主函数"""
    logger.remove()
    logger.add(sys.stdout, format="{time:HH:mm:ss} | {level} | {message}")

    logger.info("🚀 Qlib量化分析示例")
    logger.info("=" * 50)

    # 初始化Qlib
    qlib_initialized = init_qlib()

    # 创建示例数据
    df = create_sample_data()

    # 计算技术指标
    df_with_indicators = calculate_technical_indicators(df)

    # 生成交易信号
    df_with_signals = generate_trading_signals(df_with_indicators)

    # 分析表现
    perf_df = analyze_performance(df_with_signals)

    # 可视化结果
    visualize_results(df_with_signals, perf_df)

    # 总结
    logger.info("\n" + "=" * 50)
    logger.info("📊 分析总结")
    logger.info("=" * 50)

    best_stock = perf_df['sharpe_ratio'].idxmax()
    worst_stock = perf_df['sharpe_ratio'].idxmin()

    logger.info(f"🏆 最佳表现股票: {best_stock}")
    logger.info(f"   夏普比率: {perf_df.loc[best_stock, 'sharpe_ratio']:.2f}")
    logger.info(f"   总收益率: {perf_df.loc[best_stock, 'total_return']:.2%}")

    logger.info(f"⚠️  最差表现股票: {worst_stock}")
    logger.info(f"   夏普比率: {perf_df.loc[worst_stock, 'sharpe_ratio']:.2f}")
    logger.info(f"   总收益率: {perf_df.loc[worst_stock, 'total_return']:.2%}")

    logger.info(f"\n💡 这是一个简单的量化分析示例")
    logger.info("   - 使用了技术指标: MA5, MA20, RSI")
    logger.info("   - 实现了基础策略: 均线交叉 + RSI过滤")
    logger.info("   - 计算了风险指标: 夏普比率, 最大回撤")
    logger.info("   - 生成了可视化图表和分析报告")

    logger.info("\n🚀 下一步可以:")
    logger.info("   1. 使用真实市场数据替换示例数据")
    logger.info("   2. 尝试更复杂的技术指标和策略")
    logger.info("   3. 使用Qlib的完整回测功能")
    logger.info("   4. 集成机器学习模型")

if __name__ == "__main__":
    main()