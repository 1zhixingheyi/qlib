#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
从第一性原理调试股票基本信息获取问题
分析Tushare API返回的真实数据格式
"""

import sys
import os
from pathlib import Path
import pandas as pd
import re

# 添加项目路径
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root / 'scripts'))

from dotenv import load_dotenv

# 加载环境变量
env_files = [
    project_root / ".env.data",
    project_root / ".env.test",
    project_root / ".env"
]

for env_file in env_files:
    if env_file.exists():
        load_dotenv(env_file)
        break

def debug_stock_basic_info():
    """从第一性原理调试股票基本信息"""

    print("=== Tushare股票基本信息调试 ===")
    print(f"项目根目录: {project_root}")

    # 1. 验证环境变量
    token = os.getenv('TUSHARE_TOKEN')
    if not token:
        print("❌ TUSHARE_TOKEN 环境变量未设置")
        return

    print(f"✅ TUSHARE_TOKEN: {token[:10]}...")

    # 2. 导入tushare包
    try:
        import tushare as ts
        print(f"✅ tushare包版本: {ts.__version__}")
    except ImportError as e:
        print(f"❌ tushare包导入失败: {e}")
        return

    # 3. 初始化客户端
    try:
        pro = ts.pro_api(token)
        print("✅ Tushare客户端初始化成功")
    except Exception as e:
        print(f"❌ Tushare客户端初始化失败: {e}")
        return

    # 4. 调用API获取数据
    try:
        print("\n--- 调用stock_basic API ---")
        df = pro.stock_basic(
            exchange='',
            list_status='L',
            fields='ts_code,symbol,name,area,industry,list_date'
        )

        print(f"✅ API调用成功，获取数据行数: {len(df)}")
        print(f"✅ 数据列: {list(df.columns)}")

    except Exception as e:
        print(f"❌ API调用失败: {e}")
        return

    # 5. 分析股票代码格式（第一性原理分析）
    print("\n=== 股票代码格式分析 ===")

    # 提取所有唯一的股票代码后缀
    suffixes = set()
    code_samples = {}

    for idx, row in df.iterrows():
        ts_code = str(row['ts_code'])

        # 提取后缀
        if '.' in ts_code:
            suffix = ts_code.split('.')[-1]
            suffixes.add(suffix)

            if suffix not in code_samples:
                code_samples[suffix] = []

            if len(code_samples[suffix]) < 5:  # 每个后缀最多保存5个样本
                code_samples[suffix].append(ts_code)

    print(f"发现的后缀类型: {sorted(suffixes)}")

    # 显示每种后缀的样本
    for suffix in sorted(suffixes):
        print(f"\n{suffix} 后缀样本:")
        for code in code_samples[suffix]:
            print(f"  - {code}")

    # 6. 测试当前正则表达式
    print("\n=== 正则表达式测试 ===")

    current_pattern = r'\d{6}\.(SH|SZ)'
    print(f"当前正则表达式: {current_pattern}")

    # 测试当前正则表达式
    matched_count = 0
    failed_samples = []

    for idx, row in df.iterrows():
        ts_code = str(row['ts_code'])
        if re.match(current_pattern, ts_code):
            matched_count += 1
        else:
            if len(failed_samples) < 10:  # 保存前10个失败的样本
                failed_samples.append(ts_code)

    print(f"当前正则匹配数量: {matched_count}/{len(df)} ({matched_count/len(df)*100:.1f}%)")

    if failed_samples:
        print(f"不匹配的样本 (前10个):")
        for sample in failed_samples:
            print(f"  - {sample}")

    # 7. 提出改进的正则表达式
    print("\n=== 改进方案 ===")

    # 基于实际数据生成正则表达式
    all_suffixes = '|'.join(sorted(suffixes))
    improved_pattern = rf'\d{{6}}\.({all_suffixes})'

    print(f"改进的正则表达式: {improved_pattern}")

    # 测试改进的正则表达式
    improved_matched_count = 0
    for idx, row in df.iterrows():
        ts_code = str(row['ts_code'])
        if re.match(improved_pattern, ts_code):
            improved_matched_count += 1

    print(f"改进正则匹配数量: {improved_matched_count}/{len(df)} ({improved_matched_count/len(df)*100:.1f}%)")

    # 8. 生成修复代码
    print("\n=== 修复建议 ===")
    print("1. 更新测试中的正则表达式:")
    print(f"   从: r'{current_pattern}'")
    print(f"   到: r'{improved_pattern}'")

    print("\n2. 或者使用更灵活的验证:")
    print("   # 验证股票代码格式 (支持北交所等新交易所)")
    print("   pattern = r'^\\d{6}\\.[A-Z]{2}$'")
    print("   assert all(df['ts_code'].str.match(pattern)), '股票代码格式错误'")

    print("\n3. 统计各交易所股票数量:")
    for suffix in sorted(suffixes):
        count = sum(1 for _, row in df.iterrows() if str(row['ts_code']).endswith(f'.{suffix}'))
        exchange_name = {
            'SH': '上海证券交易所',
            'SZ': '深圳证券交易所',
            'BJ': '北京证券交易所'
        }.get(suffix, f'未知交易所({suffix})')
        print(f"   {exchange_name}: {count}只")

if __name__ == "__main__":
    debug_stock_basic_info()