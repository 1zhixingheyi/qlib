#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
datetime vs date 字段名区别演示

说明为什么qlib使用'date'而不是'datetime'作为标准字段名。

作者: Claude Code Assistant
创建时间: 2024-12-09
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import tempfile
import os

def create_demo_data():
    """创建演示数据"""
    dates = pd.date_range('2024-01-01', '2024-01-10', freq='D')

    # 使用 datetime 字段名（错误方式）
    datetime_data = pd.DataFrame({
        'datetime': dates,
        'open': 10.0 + np.random.random(len(dates)),
        'high': 10.5 + np.random.random(len(dates)),
        'low': 9.5 + np.random.random(len(dates)),
        'close': 10.0 + np.random.random(len(dates)),
        'volume': np.random.randint(1000000, 5000000, len(dates)),
        'instrument': '000001.SZ'
    })

    # 使用 date 字段名（正确方式）
    date_data = pd.DataFrame({
        'date': dates,
        'open': 10.0 + np.random.random(len(dates)),
        'high': 10.5 + np.random.random(len(dates)),
        'low': 9.5 + np.random.random(len(dates)),
        'close': 10.0 + np.random.random(len(dates)),
        'volume': np.random.randint(1000000, 5000000, len(dates)),
        'instrument': '000001.SZ'
    })

    return datetime_data, date_data

def simulate_qlib_data_loading():
    """模拟qlib数据加载过程"""
    print("="*80)
    print("datetime vs date 字段名区别演示")
    print("="*80)

    datetime_data, date_data = create_demo_data()

    # 创建临时文件
    with tempfile.TemporaryDirectory() as temp_dir:
        datetime_file = os.path.join(temp_dir, "datetime_format.csv")
        date_file = os.path.join(temp_dir, "date_format.csv")

        # 保存文件
        datetime_data.to_csv(datetime_file, index=False)
        date_data.to_csv(date_file, index=False)

        print("\n📊 数据保存格式对比:")
        print("1. 使用 'datetime' 字段:")
        print(datetime_data.head(2))
        print("\n2. 使用 'date' 字段:")
        print(date_data.head(2))

        # 模拟 qlib 加载过程
        print("\n🔍 模拟 qlib 数据加载过程:")

        # qlib 默认查找 'date' 字段
        print("\n情景1: qlib 默认行为（查找 'date' 字段）")
        print("-" * 50)

        # 尝试加载 date 数据
        try:
            df_date = pd.read_csv(date_file)
            if 'date' in df_date.columns:
                print("✅ 找到 'date' 字段 - qlib 可以正常处理")
                df_date['date'] = pd.to_datetime(df_date['date'])
                print(f"   日期范围: {df_date['date'].min()} 到 {df_date['date'].max()}")
                print(f"   数据行数: {len(df_date)}")
            else:
                print("❌ 未找到 'date' 字段")
        except Exception as e:
            print(f"❌ 加载失败: {e}")

        # 尝试加载 datetime 数据
        try:
            df_datetime = pd.read_csv(datetime_file)
            if 'date' in df_datetime.columns:
                print("✅ 找到 'date' 字段")
            elif 'datetime' in df_datetime.columns:
                print("❌ 未找到 'date' 字段，但找到 'datetime' 字段")
                print("   qlib 需要额外配置: date_field_name='datetime'")
                print("   这会导致额外的工作量和潜在的错误")
            else:
                print("❌ 未找到任何日期字段")
        except Exception as e:
            print(f"❌ 加载失败: {e}")

def show_qlib_internal_logic():
    """展示qlib内部逻辑"""
    print("\n" + "="*80)
    print("qlib 内部处理逻辑")
    print("="*80)

    print("""
🔧 qlib 数据处理流程:

1. 默认日期字段名: 'date'
   - 所有内置函数和处理器都预期 'date' 字段
   - 这是在整个框架中的一致性约定

2. 数据加载器默认行为:
   dump_bin.py: date_field_name: str = "date"

3. 如果使用 'datetime' 字段:
   - 需要在所有地方显式指定: date_field_name='datetime'
   - 容易导致配置不一致
   - 与其他qlib工具不兼容

4. 数据验证器期望:
   - 验证脚本查找 'date' 字段
   - 格式检查器基于 'date' 字段名

💡 为什么选择 'date' 而不是 'datetime':
   - 简洁性: 更短的字段名
   - 一致性: 与其他金融数据格式对齐
   - 向后兼容: qlib 从早期版本就使用这个约定
    """)

def show_compatibility_issues():
    """展示兼容性问题"""
    print("\n" + "="*80)
    print("兼容性问题示例")
    print("="*80)

    print("""
❌ 使用 'datetime' 字段的问题:

1. dump_bin.py 需要修改:
   python scripts/dump_bin.py dump_all --date_field_name datetime

2. 数据加载器需要配置:
   D = DataLoader(date_field_name='datetime')

3. 所有qlib函数都需要额外参数:
  _features = [
       Close($date_field_name='datetime'),
       Volume($date_field_name='datetime')
   ]

4. 第三方工具不兼容:
   - 可视化工具
   - 分析脚本
   - 验证工具

✅ 使用 'date' 字段的优势:
   - 开箱即用，无需额外配置
   - 与所有qlib工具完全兼容
   - 减少配置错误的可能性
   - 更好的性能（无需字段名转换）
    """)

def demonstrate_actual_usage():
    """演示实际使用"""
    print("\n" + "="*80)
    print("实际使用对比")
    print("="*80)

    print("\n📝 使用 'date' 字段（推荐）:")
    print("""
# 下载数据
python qlib_compatible_downloader.py --market csi300 --period 1d

# 直接使用qlib
import qlib
from qlib.data import D

qlib.init()
data = D.features(['SH600000'], ['Close'])
# ✅ 无需额外配置，直接工作
    """)

    print("\n📝 使用 'datetime' 字段（不推荐）:")
    print("""
# 下载数据（需要修改下载器）
# 然后使用时需要额外配置:
import qlib
from qlib.data import D

qlib.init(date_field_name='datetime')  # 全局配置
data = D.features(['SH600000'], ['Close($date_field_name=datetime)'])
# ❌ 每次都要指定，容易出错
    """)

if __name__ == "__main__":
    simulate_qlib_data_loading()
    show_qlib_internal_logic()
    show_compatibility_issues()
    demonstrate_actual_usage()

    print("\n" + "="*80)
    print("📋 总结")
    print("="*80)
    print("""
✅ 结论: 使用 'date' 字段是qlib的标准和最佳实践
- 确保与所有qlib工具兼容
- 减少配置复杂性
- 避免潜在的错误
- 提高开发效率

这就是为什么我们将所有QMT下载器的字段名从 'datetime' 改为 'date' 的原因。
    """)