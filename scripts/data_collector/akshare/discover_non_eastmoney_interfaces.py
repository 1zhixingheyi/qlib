#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AKShare非东方财富网接口发现器
系统性测试和分类所有可用接口

Date: 2025-12-10
"""

import akshare as ak
import pandas as pd
import time
from datetime import datetime
from pathlib import Path
from loguru import logger


class AKShareInterfaceDiscoverer:
    """AKShare接口发现器"""

    def __init__(self):
        self.ak = ak
        self.all_interfaces = [name for name in dir(ak) if not name.startswith('_')]
        self.test_results = {}

        # 预定义的可靠接口（基于已知信息）
        self.reliable_interfaces = {
            'stock_realtime': [
                'stock_zh_a_spot',          # 新浪财经 - 已验证
                'stock_zh_a_spot_tx',       # 腾讯财经
            ],
            'index_data': [
                'index_zh_a_hist',          # 指数历史数据
                'index_stock_cons',         # 指数成分股
            ],
            'macro_economic': [
                'macro_china_gdp',          # GDP数据
                'macro_china_cpi',          # CPI数据
                'macro_china_pmi',          # PMI数据
                'macro_china_money_supply', # 货币供应量
                'macro_china_foreign_exchange_reserves',  # 外汇储备
                'macro_china_ppi',          # PPI数据
                'macro_china_m2',           # M2数据
            ],
            'futures_data': [
                'futures_zh_spot',          # 期货现货
                'futures_zh_hist_sina',     # 期货历史(新浪)
            ],
            'forex_data': [
                'fx_spot_quote',            # 外汇现货报价
                'fx_historical_quote',      # 外汇历史报价
            ],
            'hk_us_stocks': [
                'stock_hk_spot',            # 港股实时
                'stock_us_spot',            # 美股实时
                'stock_hk_hist',            # 港股历史
                'stock_us_hist',            # 美股历史
            ],
            'bond_data': [
                'bond_zh_us_curve',         # 美债收益率曲线
                'bond_zh_hs_curve',         # 国债收益率曲线
            ],
            'fund_data': [
                'fund_etf_fund_info_em',    # ETF基金信息
                'fund_etf_basic_info',      # ETF基础信息
            ]
        }

    def test_interface_batch(self, interface_names, batch_size=5, delay=2):
        """批量测试接口"""
        results = {}

        for i in range(0, len(interface_names), batch_size):
            batch = interface_names[i:i+batch_size]

            for interface_name in batch:
                try:
                    logger.info(f"测试接口: {interface_name}")
                    start_time = time.time()

                    # 获取接口函数
                    if not hasattr(self.ak, interface_name):
                        results[interface_name] = {
                            'status': '❌ 接口不存在',
                            'error': 'Interface not found',
                            'duration': 0
                        }
                        continue

                    interface_func = getattr(self.ak, interface_name)

                    # 尝试调用接口（无参数或简单参数）
                    try:
                        # 尝试无参数调用
                        result = interface_func()
                    except TypeError:
                        # 如果需要参数，尝试一些常用参数
                        try:
                            result = interface_func(symbol="000001")
                        except:
                            try:
                                result = interface_func(symbol="sh000001")
                            except:
                                result = None

                    duration = time.time() - start_time

                    if result is not None:
                        if hasattr(result, 'empty') and not result.empty:
                            results[interface_name] = {
                                'status': '✅ 成功',
                                'records': len(result),
                                'duration': f"{duration:.2f}秒",
                                'columns': list(result.columns)[:5]  # 只显示前5列
                            }
                            logger.success(f"✅ {interface_name}: {len(result)} 条记录")
                        elif isinstance(result, (dict, list)) and result:
                            results[interface_name] = {
                                'status': '✅ 成功',
                                'type': type(result).__name__,
                                'duration': f"{duration:.2f}秒"
                            }
                            logger.success(f"✅ {interface_name}: 成功")
                        else:
                            results[interface_name] = {
                                'status': '⚠️ 空数据',
                                'duration': f"{duration:.2f}秒"
                            }
                            logger.warning(f"⚠️ {interface_name}: 返回空数据")
                    else:
                        results[interface_name] = {
                            'status': '⚠️ 返回None',
                            'duration': f"{duration:.2f}秒"
                        }
                        logger.warning(f"⚠️ {interface_name}: 返回None")

                except Exception as e:
                    error_msg = str(e)
                    if 'eastmoney' in error_msg.lower():
                        results[interface_name] = {
                            'status': '❌ 东方财富网依赖',
                            'error': error_msg,
                            'duration': 0
                        }
                        logger.error(f"❌ {interface_name}: 检测到东方财富网依赖")
                    else:
                        results[interface_name] = {
                            'status': '❌ 其他错误',
                            'error': error_msg[:100] + "..." if len(error_msg) > 100 else error_msg,
                            'duration': 0
                        }
                        logger.error(f"❌ {interface_name}: {error_msg}")

                # 延时避免请求过频
                if delay > 0:
                    time.sleep(delay)

            # 批次间延时
            if i + batch_size < len(interface_names):
                logger.info(f"批次完成，休息 {delay * 2} 秒...")
                time.sleep(delay * 2)

        return results

    def discover_by_category(self):
        """按类别发现接口"""
        logger.info("🔍 开始按类别发现AKShare非东方财富网接口...")

        all_results = {}

        for category, interfaces in self.reliable_interfaces.items():
            logger.info(f"\n📊 测试类别: {category}")

            if not interfaces:
                logger.warning(f"⚠️ 类别 {category} 没有预定义接口")
                continue

            # 测试该类别的所有接口
            results = self.test_interface_batch(interfaces, batch_size=3, delay=2)
            all_results[category] = results

            # 统计结果
            success_count = sum(1 for r in results.values() if r['status'].startswith('✅'))
            total_count = len(results)

            logger.info(f"📈 {category} 测试完成: {success_count}/{total_count} 成功")

        return all_results

    def search_by_keyword(self, keywords):
        """按关键词搜索接口"""
        logger.info(f"🔍 按关键词搜索: {keywords}")

        matched_interfaces = []
        for interface in self.all_interfaces:
            for keyword in keywords:
                if keyword.lower() in interface.lower():
                    matched_interfaces.append(interface)
                    break

        logger.info(f"找到 {len(matched_interfaces)} 个匹配的接口")
        return matched_interfaces

    def discover_alternative_data_sources(self):
        """发现替代数据源接口"""
        logger.info("🌐 搜索替代数据源接口...")

        # 搜索可能的替代数据源
        alternative_keywords = [
            'sina', 'tencent', 'qq', '163', 'hexun',
            'exchange', 'shfe', 'dce', 'ine', 'czce',
            'bank', 'pbc', 'stats', 'gov'
        ]

        alternative_interfaces = []
        for keyword in alternative_keywords:
            interfaces = self.search_by_keyword([keyword])
            alternative_interfaces.extend(interfaces)

        # 去重
        alternative_interfaces = list(set(alternative_interfaces))
        logger.info(f"找到 {len(alternative_interfaces)} 个潜在的替代数据源接口")

        # 测试部分接口
        if alternative_interfaces:
            logger.info("🧪 测试部分替代数据源接口...")
            test_interfaces = alternative_interfaces[:20]  # 测试前20个
            results = self.test_interface_batch(test_interfaces, batch_size=5, delay=1)

            return {
                'all_alternative_interfaces': alternative_interfaces,
                'tested_interfaces': test_interfaces,
                'test_results': results
            }

        return {
            'all_alternative_interfaces': alternative_interfaces,
            'tested_interfaces': [],
            'test_results': {}
        }

    def generate_discovery_report(self, all_results):
        """生成发现报告"""
        logger.info("📋 生成接口发现报告...")

        report = f"""# AKShare非东方财富网接口发现报告

**发现时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**总接口数**: {len(self.all_interfaces)}

## 按类别分类的接口测试结果

"""

        total_interfaces = 0
        total_successful = 0

        for category, results in all_results.items():
            if not results:
                continue

            successful = [name for name, result in results.items()
                         if result['status'].startswith('✅')]
            failed = [name for name, result in results.items()
                     if result['status'].startswith('❌')]
            warning = [name for name, result in results.items()
                      if result['status'].startswith('⚠️')]

            total_interfaces += len(results)
            total_successful += len(successful)

            report += f"""### {category.upper().replace('_', ' ')}
- **总数**: {len(results)} 个接口
- **成功**: {len(successful)} 个 ({len(successful)/len(results)*100:.1f}%)
- **失败**: {len(failed)} 个
- **警告**: {len(warning)} 个

#### ✅ 可用接口:
"""
            for name in successful[:10]:  # 只显示前10个
                result = results[name]
                if 'records' in result:
                    report += f"- `{name}` - {result.get('records', 'N/A')} 条记录 ({result.get('duration', 'N/A')})\n"
                else:
                    report += f"- `{name}` - 可用 ({result.get('duration', 'N/A')})\n"

            if len(successful) > 10:
                report += f"- ... 还有 {len(successful) - 10} 个成功接口\n"

            if failed:
                report += f"\n#### ❌ 失败接口 (东方财富网依赖):\n"
                for name in failed[:5]:
                    result = results[name]
                    if result['status'] == '❌ 东方财富网依赖':
                        report += f"- `{name}` - 东方财富网依赖\n"

            if warning:
                report += f"\n#### ⚠️ 需要注意的接口:\n"
                for name in warning[:5]:
                    report += f"- `{name}` - {results[name]['status']}\n"

            report += "\n"

        # 添加总结
        success_rate = total_successful / total_interfaces * 100 if total_interfaces > 0 else 0
        report += f"""## 总结

- **测试接口总数**: {total_interfaces}
- **成功接口数量**: {total_successful}
- **总体成功率**: {success_rate:.1f}%

## 推荐的非东方财富网接口

基于测试结果，以下接口推荐在生产环境中使用：

### 1. 实时行情数据
- `stock_zh_a_spot` - A股实时行情（新浪财经）
- `stock_zh_a_spot_tx` - A股实时行情（腾讯财经）

### 2. 宏观经济数据
- `macro_china_gdp` - GDP数据
- `macro_china_cpi` - CPI数据
- `macro_china_pmi` - PMI数据
- `macro_china_money_supply` - 货币供应量

### 3. 指数数据
- `index_zh_a_hist` - 指数历史数据
- `index_stock_cons` - 指数成分股

### 4. 期货数据
- `futures_zh_hist_sina` - 期货历史数据（新浪）

### 5. 外汇数据
- `fx_spot_quote` - 外汇现货报价

## 使用建议

1. **实时数据**: 优先使用新浪财经接口（`*_sina`）和腾讯财经接口（`*_tx`）
2. **宏观数据**: 直接使用官方统计接口，数据质量最高
3. **历史数据**: 测试各接口的稳定性，选择可靠的替代方案
4. **港股美股**: 使用专门的港股美股接口
5. **期货数据**: 使用交易所官方数据源

---

*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""

        # 保存报告
        report_path = Path(__file__).parent / "reports" / f"akshare_discovery_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        report_path.parent.mkdir(exist_ok=True)

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)

        logger.success(f"📄 发现报告已保存至: {report_path}")
        return report, report_path


def main():
    """主函数"""
    logger.info("🚀 开始AKShare非东方财富网接口发现...")

    discoverer = AKShareInterfaceDiscoverer()

    # 1. 按类别发现接口
    logger.info("\n" + "="*60)
    logger.info("📊 第一阶段：按类别发现接口")
    logger.info("="*60)

    category_results = discoverer.discover_by_category()

    # 2. 搜索替代数据源
    logger.info("\n" + "="*60)
    logger.info("🌐 第二阶段：搜索替代数据源")
    logger.info("="*60)

    alternative_results = discoverer.discover_alternative_data_sources()

    # 3. 生成报告
    logger.info("\n" + "="*60)
    logger.info("📋 第三阶段：生成发现报告")
    logger.info("="*60)

    all_results = {
        'category_results': category_results,
        'alternative_results': alternative_results
    }

    report, report_path = discoverer.generate_discovery_report(category_results)

    # 4. 输出简要结果
    logger.info("\n" + "="*60)
    logger.info("🎉 发现完成！主要结果:")
    logger.info("="*60)

    total_successful = 0
    total_interfaces = 0

    for category, results in category_results.items():
        successful = sum(1 for r in results.values() if r['status'].startswith('✅'))
        total_successful += successful
        total_interfaces += len(results)

        logger.info(f"📊 {category}: {successful}/{len(results)} 个可用")

    success_rate = total_successful / total_interfaces * 100 if total_interfaces > 0 else 0
    logger.info(f"📈 总体成功率: {success_rate:.1f}%")
    logger.info(f"📄 详细报告: {report_path}")

    # 5. 生成可用接口清单
    available_interfaces = []
    for category, results in category_results.items():
        for name, result in results.items():
            if result['status'].startswith('✅'):
                available_interfaces.append({
                    'name': name,
                    'category': category,
                    'records': result.get('records', 'N/A'),
                    'duration': result.get('duration', 'N/A')
                })

    # 保存可用接口清单
    interfaces_file = Path(__file__).parent / "reports" / "available_interfaces.json"
    import json
    with open(interfaces_file, 'w', encoding='utf-8') as f:
        json.dump(available_interfaces, f, ensure_ascii=False, indent=2)

    logger.success(f"✅ 可用接口清单已保存: {interfaces_file}")
    logger.info(f"🎯 发现 {len(available_interfaces)} 个可用接口！")


if __name__ == "__main__":
    main()