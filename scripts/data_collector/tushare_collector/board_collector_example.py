#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare打板数据收集器使用示例
演示如何使用专门的打板数据收集器获取各种打板相关的数据
"""

import sys
import os
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目路径
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

def main():
    """主函数演示打板数据收集器的使用"""
    print("=" * 80)
    print("Tushare打板数据收集器使用示例")
    print("=" * 80)

    try:
        # 导入打板数据收集器
        from board_collector import TushareBoardCollector

        # 1. 初始化收集器
        print("\n📋 1. 初始化打板数据收集器")
        print("-" * 40)

        # 可以指定不同的积分层级进行测试
        # 2000积分：基础权限（龙虎榜）
        # 5000积分：标准权限（包含涨跌停、题材等）
        # 8000积分：高级权限（全部功能）
        os.environ['TUSHARE_POINTS_LEVEL'] = '2000'  # 修改这里测试不同层级

        collector = TushareBoardCollector(save_dir="default")

        # 2. 检查权限和状态
        print("\n🔍 2. 检查权限和状态")
        print("-" * 40)

        # 获取权限信息
        permissions = collector.check_board_permissions()
        print(f"当前积分层级: {permissions['points_level']}")
        print(f"权限描述: {permissions['description']}")
        print(f"可用API数量: {permissions['total_available']}")
        print(f"受限API数量: {permissions['total_restricted']}")

        # 获取层级信息
        tier_info = collector.get_board_tier_info()
        print(f"是否最高层级: {tier_info['is_highest_tier']}")
        if tier_info['upgrade_benefits']:
            print(f"升级好处:")
            for benefit in tier_info['upgrade_benefits']:
                print(f"  - {benefit}")

        # 3. 获取状态报告
        print("\n📊 3. 详细状态报告")
        print("-" * 40)

        status_report = collector.get_board_status_report()
        usage_recommendations = status_report['usage_recommendations']

        print(f"推荐策略: {usage_recommendations['strategy']}")
        print(f"使用场景:")
        for use_case in usage_recommendations['use_cases']:
            print(f"  - {use_case}")

        # 4. 演示数据获取（如果配置了token）
        print("\n🔥 4. 打板数据获取演示")
        print("-" * 40)

        # 使用一个最近的交易日作为示例
        today = datetime.now()
        # 寻找最近一个交易日（假设是前一个交易日）
        trade_date = today - timedelta(days=1)
        trade_date_str = trade_date.strftime('%Y%m%d')

        print(f"示例交易日期: {trade_date_str}")

        # 获取龙虎榜数据（2000积分可访问）
        print(f"\n🐉 获取龙虎榜数据...")
        try:
            dragon_tiger_data = collector.get_dragon_tiger_list(trade_date_str)
            if dragon_tiger_data is not None:
                print(f"✅ 成功获取龙虎榜数据，共 {len(dragon_tiger_data)} 条记录")
                print("数据列:", dragon_tiger_data.columns.tolist())
                # 显示前几条数据（如果有的话）
                if not dragon_tiger_data.empty:
                    print("示例数据:")
                    print(dragon_tiger_data.head(3)[['ts_code', 'name', 'pct_change', 'reason']].to_string())
            else:
                print("⚠️ 该日期无龙虎榜数据或API不可用")
        except Exception as e:
            print(f"❌ 获取龙虎榜数据失败: {e}")

        # 根据积分层级演示其他数据获取
        if permissions['points_level'] >= 5000:
            print(f"\n🚀 演示高级打板数据获取（5000积分权限）...")

            # 涨跌停数据
            print(f"📈 获取涨跌停数据...")
            try:
                limit_data = collector.get_limit_list_d(trade_date_str, limit_type='U')
                if limit_data is not None:
                    print(f"✅ 成功获取涨停数据，共 {len(limit_data)} 条记录")
                else:
                    print("⚠️ 该日期无涨停数据")
            except Exception as e:
                print(f"❌ 获取涨停数据失败: {e}")

            # 连板天梯数据
            print(f"🔥 获取连板天梯数据...")
            try:
                step_data = collector.get_limit_step(trade_date_str)
                if step_data is not None:
                    print(f"✅ 成功获取连板天梯数据，共 {len(step_data)} 条记录")
                    if not step_data.empty:
                        print("连板排行:")
                        print(step_data.head(5)[['name', 'nums']].to_string())
                else:
                    print("⚠️ 该日期无连板数据")
            except Exception as e:
                print(f"❌ 获取连板天梯数据失败: {e}")

        if permissions['points_level'] >= 8000:
            print(f"\n💎 演示最强板块数据获取（8000积分权限）...")

            # 最强板块统计
            print(f"🏆 获取最强板块统计...")
            try:
                sector_data = collector.get_limit_cpt_list(trade_date_str)
                if sector_data is not None:
                    print(f"✅ 成功获取最强板块数据，共 {len(sector_data)} 条记录")
                    if not sector_data.empty:
                        print("热门板块TOP5:")
                        print(sector_data.head(5)[['name', 'up_nums', 'rank']].to_string())
                else:
                    print("⚠️ 该日期无板块统计数据")
            except Exception as e:
                print(f"❌ 获取最强板块数据失败: {e}")

        # 5. 数据摘要演示
        print(f"\n📝 5. 数据摘要演示")
        print("-" * 40)

        data_summary = collector.get_board_data_summary(trade_date_str)
        print(f"数据状态摘要:")
        for data_type, status_info in data_summary['data_status'].items():
            print(f"  - {data_type}: {'✅ 可用' if status_info['available'] else '❌ 不可用'} ({status_info['count']} 条)")

    except ImportError as e:
        print(f"❌ 导入错误: {e}")
        print("请确保已安装tushare: pip install tushare")
    except Exception as e:
        print(f"❌ 运行错误: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 80)
    print("💡 使用提示:")
    print("1. 配置环境变量 TUSHARE_TOKEN 以使用完整功能")
    print("2. 设置 TUSHARE_POINTS_LEVEL=2000/5000/8000 指定积分层级")
    print("3. 2000积分：基础龙虎榜分析")
    print("4. 5000积分：主流打板策略（推荐）")
    print("5. 8000积分：全面打板分析")
    print("6. 根据权限选择合适的数据接口避免API调用失败")

if __name__ == "__main__":
    main()