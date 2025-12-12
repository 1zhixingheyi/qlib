#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare下载器测试脚本
===================

用于测试AKShare下载器的核心功能，不依赖外部模块。
"""

import os
import sys
import json
import time
import pandas as pd
import akshare as ak
from datetime import datetime, timedelta
from pathlib import Path

def test_akshare_interfaces():
    """测试AKShare接口功能"""
    print("🧪 测试AKShare接口功能...")

    # 测试接口列表（使用可用的接口）
    test_interfaces = [
        {
            'name': 'stock_zh_index_daily',
            'func': ak.stock_zh_index_daily,
            'params': {'symbol': 'sh000001'},
            'category': '指数数据'
        },
        {
            'name': 'macro_china_cpi',
            'func': ak.macro_china_cpi,
            'params': {},
            'category': '宏观数据'
        }
    ]

    results = {}

    for interface in test_interfaces:
        print(f"\n📡 测试接口: {interface['name']}")
        try:
            # 添加日期参数（根据不同接口类型）
            params = interface['params'].copy()

            if interface['name'] == 'stock_zh_a_hist':
                end_date = datetime.now().strftime('%Y%m%d')
                start_date = (datetime.now() - timedelta(days=30)).strftime('%Y%m%d')
                params['start_date'] = start_date
                params['end_date'] = end_date
            elif interface['name'] == 'stock_zh_index_daily':
                # 指数数据通常不需要日期参数，返回最近数据
                pass
            elif interface['name'] == 'macro_china_cpi':
                # 宏观数据通常不需要日期参数
                pass

            df = interface['func'](**params)

            if df is not None and not df.empty:
                print(f"✅ {interface['name']} 成功: {len(df)} 行数据")
                print(f"   列名: {df.columns.tolist()[:5]}...")  # 只显示前5列

                results[interface['name']] = {
                    'status': 'success',
                    'rows': len(df),
                    'columns': df.columns.tolist(),
                    'category': interface['category']
                }

                # 保存测试数据
                test_dir = Path("./test_data")
                test_dir.mkdir(exist_ok=True)

                filename = f"test_{interface['name']}.csv"
                filepath = test_dir / filename
                df.to_csv(filepath, index=False, encoding='utf-8-sig')
                print(f"   💾 测试数据已保存: {filepath}")

            else:
                print(f"❌ {interface['name']} 返回空数据")
                results[interface['name']] = {
                    'status': 'empty',
                    'category': interface['category']
                }

        except Exception as e:
            print(f"❌ {interface['name']} 失败: {str(e)[:100]}...")
            results[interface['name']] = {
                'status': 'error',
                'error': str(e),
                'category': interface['category']
            }

        # 短暂延迟避免请求过于频繁
        time.sleep(1)

    return results

def test_data_processing():
    """测试数据处理功能"""
    print("\n🔧 测试数据处理功能...")

    test_dir = Path("./test_data")
    if not test_dir.exists():
        print("⚠️ 没有测试数据，跳过数据处理测试")
        return

    csv_files = list(test_dir.glob("*.csv"))

    if not csv_files:
        print("⚠️ 没有CSV测试数据，跳过数据处理测试")
        return

    for csv_file in csv_files[:2]:  # 只处理前2个文件
        print(f"\n📄 处理文件: {csv_file.name}")

        try:
            # 读取数据
            df = pd.read_csv(csv_file, encoding='utf-8-sig')
            print(f"   原始数据: {len(df)} 行, {len(df.columns)} 列")

            # 数据清洗
            df_clean = df.dropna()
            print(f"   清洗后数据: {len(df_clean)} 行")

            # 标准化列名
            column_mapping = {
                '日期': 'date',
                '时间': 'date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume'
            }

            df_std = df_clean.rename(columns=column_mapping)

            # 确保日期列
            if 'date' not in df_std.columns:
                date_cols = [col for col in df_std.columns if '日期' in col or '时间' in col]
                if date_cols:
                    df_std['date'] = pd.to_datetime(df_std[date_cols[0]])

            # 保存处理后的数据
            processed_file = test_dir / f"processed_{csv_file.name}"
            df_std.to_csv(processed_file, index=False, encoding='utf-8-sig')
            print(f"   ✅ 处理完成，保存到: {processed_file}")

        except Exception as e:
            print(f"   ❌ 处理失败: {e}")

def test_data_structure():
    """测试数据结构设计"""
    print("\n🏗️ 测试数据结构设计...")

    # 模拟下载器配置
    config = {
        'data_dir': './test_akshare_data',
        'max_workers': 4,
        'save_format': 'csv',
        'categories': ['股票数据', '指数数据', '基金数据'],
        'high_freq_periods': ['1m', '5m'],
        'high_freq_years': 3
    }

    print(f"📋 配置信息:")
    for key, value in config.items():
        print(f"   {key}: {value}")

    # 创建目录结构
    base_dir = Path(config['data_dir'])
    base_dir.mkdir(exist_ok=True)

    for category in config['categories']:
        category_dir = base_dir / category
        category_dir.mkdir(exist_ok=True)

        # 为股票数据创建频率子目录
        if category == '股票数据':
            for freq in ['daily', '1m', '5m']:
                (category_dir / freq).mkdir(exist_ok=True)

    print(f"✅ 目录结构创建完成: {base_dir}")

    # 创建配置文件
    config_file = base_dir / "config.json"
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    print(f"✅ 配置文件已保存: {config_file}")

def generate_test_report(results):
    """生成测试报告"""
    print("\n📊 生成测试报告...")

    report = {
        'test_time': datetime.now().isoformat(),
        'akshare_version': getattr(ak, '__version__', 'unknown'),
        'test_results': results,
        'summary': {
            'total_interfaces': len(results),
            'successful': sum(1 for r in results.values() if r.get('status') == 'success'),
            'failed': sum(1 for r in results.values() if r.get('status') in ['error', 'empty'])
        }
    }

    # 统计分类
    category_stats = {}
    for interface_name, result in results.items():
        category = result.get('category', 'unknown')
        if category not in category_stats:
            category_stats[category] = {'total': 0, 'success': 0}

        category_stats[category]['total'] += 1
        if result.get('status') == 'success':
            category_stats[category]['success'] += 1

    report['category_statistics'] = category_stats

    # 保存报告
    report_file = Path("./test_data") / f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_file.parent.mkdir(exist_ok=True)

    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"✅ 测试报告已保存: {report_file}")

    # 打印摘要
    print(f"\n📋 测试摘要:")
    print(f"   总接口数: {report['summary']['total_interfaces']}")
    print(f"   成功: {report['summary']['successful']}")
    print(f"   失败: {report['summary']['failed']}")
    print(f"   成功率: {report['summary']['successful']/report['summary']['total_interfaces']*100:.1f}%")

    print(f"\n📈 分类统计:")
    for category, stats in category_stats.items():
        success_rate = stats['success']/stats['total']*100 if stats['total'] > 0 else 0
        print(f"   {category}: {stats['success']}/{stats['total']} ({success_rate:.1f}%)")

def main():
    """主测试函数"""
    print("🚀 AKShare下载器测试开始")
    print("="*60)
    print(f"🕐 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🐍 Python版本: {sys.version.split()[0]}")
    print(f"📦 AKShare版本: {getattr(ak, '__version__', 'unknown')}")
    print("="*60)

    try:
        # 1. 测试AKShare接口
        results = test_akshare_interfaces()

        # 2. 测试数据处理
        test_data_processing()

        # 3. 测试数据结构
        test_data_structure()

        # 4. 生成测试报告
        generate_test_report(results)

        print(f"\n🎉 所有测试完成！")

    except KeyboardInterrupt:
        print(f"\n⚠️ 用户中断测试")
    except Exception as e:
        print(f"\n❌ 测试过程出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()