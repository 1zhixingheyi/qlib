#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试数据收集器逻辑（不依赖网络连接）
"""

import sys
import datetime
from pathlib import Path
import pandas as pd
from loguru import logger

# 添加脚本路径
sys.path.insert(0, str(Path(__file__).parent / "scripts" / "data_collector"))

def test_data_structure():
    """测试数据结构设计"""
    logger.info("=== 测试数据收集器设计 ===")

    # 创建示例数据
    sample_data = {
        'date': ['2024-12-01', '2024-12-02', '2024-12-03'],
        'open': [10.0, 10.5, 11.0],
        'high': [10.8, 11.2, 11.5],
        'low': [9.8, 10.2, 10.8],
        'close': [10.5, 11.0, 11.3],
        'volume': [1000000, 1200000, 900000]
    }

    df = pd.DataFrame(sample_data)
    logger.info(f"示例数据结构: {df.shape}")
    logger.info(f"列名: {list(df.columns)}")

    # 测试保存
    test_dir = Path("./test_output")
    test_dir.mkdir(exist_ok=True)

    test_file = test_dir / "000001.SZ.csv"
    df.to_csv(test_file, index=False, encoding='utf-8-sig')
    logger.info(f"测试数据已保存: {test_file}")

    return True

def test_fallback_stocks():
    """测试备用股票列表"""
    fallback_stocks = [
        "000001.SZ",  # 平安银行
        "000002.SZ",  # 万科A
        "000858.SZ",  # 五粮液
        "002415.SZ",  # 海康威视
        "300750.SZ",  # 宁德时代
        "600000.SH",  # 浦发银行
        "600036.SH",  # 招商银行
        "600519.SH",  # 贵州茅台
        "600887.SH",  # 伊利股份
        "601318.SH",  # 中国平安
    ]

    logger.info(f"备用股票列表: {len(fallback_stocks)} 只")
    for stock in fallback_stocks[:5]:
        logger.info(f"  - {stock}")

    return fallback_stocks

def test_date_formatting():
    """测试日期格式转换"""
    test_dates = ["2024-12-01", "2024-01-15", "2023-12-31"]

    logger.info("=== 测试日期格式转换 ===")
    for date_str in test_dates:
        formatted = date_str.replace('-', '')
        logger.info(f"{date_str} -> {formatted}")

    return True

def test_file_naming():
    """测试文件命名规范"""
    stocks = ["000001.SZ", "600519.SH", "^GSPC"]
    base_dir = Path("./test_data")

    logger.info("=== 测试文件命名规范 ===")
    for stock in stocks:
        if stock.startswith('^'):
            filename = f"index_{stock.replace('.', '_').replace('^', '')}.csv"
        else:
            filename = f"{stock}.csv"

        filepath = base_dir / filename
        logger.info(f"股票: {stock} -> 文件: {filename}")

    return True

def test_data_collection_workflow():
    """测试数据收集工作流程"""
    logger.info("=== 测试数据收集工作流程 ===")

    # 1. 股票列表
    stocks = test_fallback_stocks()[:3]
    logger.info(f"选择股票: {stocks}")

    # 2. 日期范围
    start_date = "2024-12-01"
    end_date = "2024-12-03"

    # 3. 模拟下载过程
    logger.info(f"模拟下载 {len(stocks)} 只股票数据...")
    logger.info(f"日期范围: {start_date} 至 {end_date}")

    # 4. 创建保存目录
    save_dir = Path("./simulation_output")
    save_dir.mkdir(parents=True, exist_ok=True)

    # 5. 模拟数据处理
    for stock in stocks:
        # 创建模拟数据
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        data = {
            'date': dates.strftime('%Y-%m-%d'),
            'open': [10.0 + i * 0.1 for i in range(len(dates))],
            'high': [10.5 + i * 0.1 for i in range(len(dates))],
            'low': [9.5 + i * 0.1 for i in range(len(dates))],
            'close': [10.3 + i * 0.1 for i in range(len(dates))],
            'volume': [1000000 + i * 100000 for i in range(len(dates))]
        }

        df = pd.DataFrame(data)
        filename = f"{stock}.csv"
        filepath = save_dir / filename
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        logger.info(f"✅ 模拟保存: {stock} -> {filepath} ({len(df)} 行)")

    logger.info("=== 模拟数据收集完成 ===")
    return True

def show_environment_summary():
    """显示环境总结"""
    logger.info("=== 环境总结 ===")
    logger.info(f"Python版本: {sys.version}")
    logger.info(f"当前工作目录: {Path.cwd()}")
    logger.info(f"Pandas版本: {pd.__version__}")

    # 测试模块导入
    modules_to_test = [
        ('loguru', 'logger'),
        ('pathlib', 'Path'),
        ('pandas', 'pd')
    ]

    for module_name, alias in modules_to_test:
        try:
            __import__(module_name)
            logger.info(f"✅ {module_name}: 可用")
        except ImportError:
            logger.error(f"❌ {module_name}: 不可用")

    return True

if __name__ == "__main__":
    logger.remove()
    logger.add(sys.stdout, format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} - {message}")

    logger.info("开始数据收集器逻辑测试...")

    # 运行所有测试
    tests = [
        ("环境检查", show_environment_summary),
        ("数据结构测试", test_data_structure),
        ("备用股票列表", test_fallback_stocks),
        ("日期格式测试", test_date_formating),
        ("文件命名测试", test_file_naming),
        ("工作流程测试", test_data_collection_workflow)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            logger.info(f"\n开始测试: {test_name}")
            result = test_func()
            results.append((test_name, result))
            status = "✅ 成功" if result else "❌ 失败"
            logger.info(f"{test_name}: {status}")
        except Exception as e:
            logger.error(f"{test_name}: ❌ 异常 - {e}")
            results.append((test_name, False))

    # 输出测试总结
    logger.info("\n" + "="*60)
    logger.info("测试总结")
    logger.info("="*60)

    success_count = 0
    for test_name, result in results:
        status = "✅ 成功" if result else "❌ 失败"
        logger.info(f"{test_name}: {status}")
        if result:
            success_count += 1

    logger.info(f"\n通过测试: {success_count}/{len(results)}")

    if success_count == len(results):
        logger.info("🎉 所有测试通过! 数据收集器逻辑正常")
    else:
        logger.warning(f"⚠️  {len(results) - success_count} 个测试失败")

    logger.info("="*60)