#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试替代数据源可用性
测试Tushare、Baostock等数据源的实际可用性

运行方式:
python test_alternative_sources.py
"""

import sys
from pathlib import Path
import time
import traceback
from datetime import datetime, timedelta
from loguru import logger

# 添加路径
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / 'collectors'))


def test_tushare_availability():
    """测试Tushare可用性"""
    logger.info("🧪 测试Tushare数据源可用性...")

    try:
        import tushare as ts
        logger.success("✅ Tushare模块导入成功")

        # 测试无需token的基础功能
        logger.info("📊 测试基础功能...")

        # 测试获取交易日历
        try:
            # 获取最近的交易日
            trade_cal = ts.pro_api().trade_cal(exchange='SSE',
                                            start_date='20241201',
                                            end_date='20241210')
            if not trade_cal.empty:
                logger.success(f"✅ 交易日历获取成功: {len(trade_cal)} 条记录")
                logger.info(f"最新交易日: {trade_cal.tail(1)['cal_date'].iloc[0]}")
            else:
                logger.warning("⚠️ 交易日历为空")
        except Exception as e:
            logger.warning(f"⚠️ 交易日历获取失败: {e}")

        # 测试股票列表（需要token）
        try:
            # 这里会因为没有token而失败，但可以测试API连接
            pro = ts.pro_api()
            df = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name')
            logger.success(f"✅ 股票列表获取成功: {len(df)} 条记录")
            return True
        except Exception as e:
            if "token" in str(e).lower():
                logger.warning("⚠️ 需要Tushare token才能获取完整数据")
                logger.info("💡 获取token地址: https://tushare.pro/register")
                return False
            else:
                logger.error(f"❌ Tushare API连接失败: {e}")
                return False

    except ImportError:
        logger.error("❌ Tushare未安装，请运行: pip install tushare")
        return False
    except Exception as e:
        logger.error(f"❌ Tushare测试失败: {e}")
        logger.debug(traceback.format_exc())
        return False


def test_baostock_availability():
    """测试Baostock可用性"""
    logger.info("🧪 测试Baostock数据源可用性...")

    try:
        import baostock as bs
        logger.success("✅ Baostock模块导入成功")

        # 测试登录
        try:
            lg = bs.login()
            if lg.error_code == '0':
                logger.success("✅ Baostock登录成功")
            else:
                logger.error(f"❌ Baostock登录失败: {lg.error_msg}")
                return False
        except Exception as e:
            logger.error(f"❌ Baostock登录失败: {e}")
            return False

        # 测试获取股票列表
        try:
            rs = bs.query_stock_basic()
            if rs.error_code == '0':
                # 获取前10条数据
                stocks = []
                count = 0
                while (rs.error_code == '0') & rs.next() and count < 10:
                    stocks.append(rs.get_row_data())
                    count += 1

                logger.success(f"✅ 股票列表获取成功: 已获取{len(stocks)}条示例数据")
                logger.info(f"示例股票: {stocks[:3]}")
            else:
                logger.error(f"❌ 股票列表获取失败: {rs.error_msg}")
                return False
        except Exception as e:
            logger.error(f"❌ 股票列表获取失败: {e}")
            return False

        # 测试获取股票数据
        try:
            rs = bs.query_history_k_data_plus("sh.600000",
                                            "date,open,high,low,close,volume",
                                            start_date='2024-12-01',
                                            end_date='2024-12-10',
                                            frequency="d")
            if rs.error_code == '0':
                data_list = []
                count = 0
                while (rs.error_code == '0') & rs.next() and count < 5:
                    data_list.append(rs.get_row_data())
                    count += 1

                if data_list:
                    logger.success(f"✅ 历史数据获取成功: {len(data_list)}条记录")
                    logger.info(f"示例数据: {data_list[0]}")
                else:
                    logger.warning("⚠️ 历史数据为空")
            else:
                logger.error(f"❌ 历史数据获取失败: {rs.error_msg}")
        except Exception as e:
            logger.error(f"❌ 历史数据获取失败: {e}")

        # 登出
        bs.logout()
        logger.info("✅ Baostock登出成功")
        return True

    except ImportError:
        logger.error("❌ Baostock未安装，请运行: pip install baostock")
        return False
    except Exception as e:
        logger.error(f"❌ Baostock测试失败: {e}")
        logger.debug(traceback.format_exc())
        return False


def test_akshare_alternatives():
    """测试AKShare的非东方财富网接口"""
    logger.info("🧪 测试AKShare非东方财富网接口...")

    try:
        import akshare as ak
        logger.success("✅ AKShare模块导入成功")

        # 测试一些可能不依赖东方财富网的接口
        test_functions = [
            {
                'name': '概念板块信息',
                'func': lambda: ak.stock_board_concept_name_em(),
                'likely_eastmoney': True
            },
            {
                'name': '新浪财经股票实时数据',
                'func': lambda: ak.stock_zh_a_spot_em(),
                'likely_eastmoney': True
            },
            {
                'name': 'A股基本信息',
                'func': lambda: ak.stock_zh_a_spot(),
                'likely_eastmoney': False
            }
        ]

        successful_tests = 0
        for test in test_functions:
            logger.info(f"📊 测试: {test['name']}")
            try:
                result = test['func']()
                if result is not None and not result.empty:
                    logger.success(f"✅ {test['name']}: {len(result)}条记录")
                    successful_tests += 1
                else:
                    logger.warning(f"⚠️ {test['name']}: 返回空数据")
            except Exception as e:
                error_msg = str(e)
                if test['likely_eastmoney']:
                    logger.warning(f"⚠️ {test['name']}: 可能是东方财富网接口 - {error_msg}")
                else:
                    logger.error(f"❌ {test['name']}: {error_msg}")

        logger.info(f"📈 AKShare测试结果: {successful_tests}/{len(test_functions)} 个接口可用")
        return successful_tests > 0

    except ImportError:
        logger.error("❌ AKShare未安装")
        return False
    except Exception as e:
        logger.error(f"❌ AKShare测试失败: {e}")
        return False


def test_network_connectivity():
    """测试网络连接性"""
    logger.info("🌐 测试网络连接性...")

    import requests

    test_urls = [
        ('Tushare API', 'https://tushare.pro'),
        ('Baostock官网', 'https://baostock.com'),
        ('AKShare官网', 'https://akshare.akfamily.xyz'),
        ('东方财富网', 'https://quote.eastmoney.com'),
        ('新浪财经', 'https://finance.sina.com.cn'),
    ]

    connectivity_results = {}

    for name, url in test_urls:
        try:
            response = requests.get(url, timeout=10)
            status = "✅ 可访问" if response.status_code == 200 else f"⚠️ 状态码: {response.status_code}"
            logger.info(f"{name}: {status}")
            connectivity_results[name] = response.status_code == 200
        except Exception as e:
            logger.error(f"{name}: ❌ 连接失败 - {e}")
            connectivity_results[name] = False

    return connectivity_results


def generate_recommendation_report():
    """生成数据源推荐报告"""
    logger.info("📋 生成数据源推荐报告...")

    # 测试各个数据源
    tushare_available = test_tushare_availability()
    baostock_available = test_baostock_availability()
    akshare_alternatives = test_akshare_alternatives()
    connectivity = test_network_connectivity()

    # 生成推荐
    recommendations = []

    if tushare_available:
        recommendations.append({
            'source': 'Tushare',
            'priority': 1,
            'reason': '专业金融数据服务商，数据质量高',
            'action': '获取免费token: https://tushare.pro/register'
        })

    if baostock_available:
        recommendations.append({
            'source': 'Baostock',
            'priority': 2,
            'reason': '免费开源，数据质量较好',
            'action': '直接使用，无需token'
        })

    if akshare_alternatives:
        recommendations.append({
            'source': 'AKShare (优化版)',
            'priority': 3,
            'reason': '多数据源聚合，避开东方财富网',
            'action': '配置avoid_eastmoney=True'
        })

    # 输出报告
    logger.info("\n" + "="*60)
    logger.info("📊 数据源可用性测试报告")
    logger.info("="*60)

    logger.info(f"Tushare: {'✅ 可用' if tushare_available else '❌ 不可用'}")
    logger.info(f"Baostock: {'✅ 可用' if baostock_available else '❌ 不可用'}")
    logger.info(f"AKShare替代接口: {'✅ 部分可用' if akshare_alternatives else '❌ 不可用'}")

    logger.info(f"\n🌐 网络连接性:")
    for name, available in connectivity.items():
        status = "✅" if available else "❌"
        logger.info(f"  {status} {name}")

    logger.info(f"\n💡 推荐配置:")
    for i, rec in enumerate(sorted(recommendations, key=lambda x: x['priority']), 1):
        logger.info(f"  {i}. {rec['source']} (优先级: {rec['priority']})")
        logger.info(f"     理由: {rec['reason']}")
        logger.info(f"     操作: {rec['action']}")

    # 保存报告
    report_content = f"""# 数据源可用性测试报告
测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 数据源状态
- Tushare: {'✅ 可用' if tushare_available else '❌ 不可用'}
- Baostock: {'✅ 可用' if baostock_available else '❌ 不可用'}
- AKShare替代接口: {'✅ 部分可用' if akshare_alternatives else '❌ 不可用'}

## 网络连接性
{chr(10).join([f"- {name}: {'✅ 可访问' if available else '❌ 连接失败'}" for name, available in connectivity.items()])}

## 推荐配置
{chr(10).join([f"{i}. **{rec['source']}** (优先级: {rec['priority']})\\n   - 理由: {rec['reason']}\\n   - 操作: {rec['action']}" for i, rec in enumerate(sorted(recommendations, key=lambda x: x['priority']), 1)])}

## 下一步行动
1. 根据推荐配置多数据源收集器
2. 安装缺失的数据源包: pip install tushare baostock
3. 配置Tushare token（如需要）
4. 运行多数据源演示: python multi_source_demo.py --demo
"""

    report_path = Path(__file__).parent / "reports" / f"alternative_sources_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    report_path.parent.mkdir(exist_ok=True)

    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_content)

    logger.info(f"\n📄 详细报告已保存至: {report_path}")


if __name__ == "__main__":
    logger.info("🚀 开始测试替代数据源可用性...")

    try:
        generate_recommendation_report()
        logger.success("✅ 测试完成！")
    except Exception as e:
        logger.error(f"❌ 测试过程中发生错误: {e}")
        logger.debug(traceback.format_exc())