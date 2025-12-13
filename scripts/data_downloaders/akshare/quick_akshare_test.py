#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
快速AKShare下载器测试
验证核心接口和配置集成功能
"""

import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 添加路径
sys.path.append(str(Path(__file__).parent))
sys.path.append(str(Path(__file__).parent.parent))

try:
    import akshare as ak
    from config_manager import get_config_manager
    print("✅ 导入成功")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

class QuickAKShareTest:
    """快速AKShare测试"""

    def __init__(self):
        self.config_manager = get_config_manager()

        # 核心可用接口（经过验证）
        self.core_interfaces = {
            'stock_zh_index_daily': {
                'name': '上证指数',
                'func': ak.stock_zh_index_daily,
                'params': {'symbol': 'sh000001'}
            },
            'macro_china_cpi': {
                'name': 'CPI数据',
                'func': ak.macro_china_cpi,
                'params': {}
            },
            'futures_global_spot_em': {
                'name': '期货实时数据',
                'func': ak.futures_global_spot_em,
                'params': {}
            },
            'fund_etf_spot_em': {
                'name': 'ETF实时数据',
                'func': ak.fund_etf_spot_em,
                'params': {}
            }
        }

    def test_interface(self, interface_name, interface_info):
        """测试单个接口"""
        print(f"\n📡 测试接口: {interface_info['name']} ({interface_name})")

        try:
            func = interface_info['func']
            params = interface_info['params']

            logger.info(f"正在调用: {interface_name}")
            df = func(**params)

            if df is not None and not df.empty:
                logger.info(f"✅ 接口可用: {interface_info['name']} - {len(df)} 行数据")
                print(f"📊 数据维度: {df.shape}")
                print(f"📋 列名: {df.columns.tolist()[:3]}..." if len(df.columns) > 3 else f"📋 列名: {df.columns.tolist()}")

                # 显示前几行数据样例
                if len(df) > 0:
                    print(f"📄 数据样例:")
                    if len(df.columns) > 5:
                        print(df.head(2).iloc[:, :5].to_string(index=False))
                    else:
                        print(df.head(2).to_string(index=False))

                return True, df
            else:
                logger.warning(f"数据为空: {interface_info['name']}")
                return False, None

        except Exception as e:
            logger.error(f"接口测试失败: {interface_info['name']} - {e}")
            return False, None

    def run_quick_test(self):
        """运行快速测试"""
        print("🚀 AKShare核心接口快速测试")
        print(f"📦 AKShare版本: {getattr(ak, '__version__', 'unknown')}")
        print(f"🐍 Python版本: {sys.version.split()[0]}")
        print(f"⚙️ 配置管理: {self.config_manager.get_data_dir()}")
        print("="*60)

        success_count = 0
        total_count = len(self.core_interfaces)

        for interface_name, interface_info in self.core_interfaces.items():
            success, df = self.test_interface(interface_name, interface_info)

            if success:
                success_count += 1

                # 保存测试数据（CSV格式）
                if df is not None:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"quick_test_{interface_name}_{timestamp}.csv"
                    filepath = Path(f"./quick_test_results/{filename}")

                    filepath.parent.mkdir(exist_ok=True)
                    df.to_csv(filepath, index=False, encoding='utf-8-sig')
                    print(f"💾 测试数据已保存: {filepath}")

        print(f"\n" + "="*60)
        print(f"📊 测试结果: {success_count}/{total_count} 接口可用")

        if success_count > 0:
            print("🎉 AKShare核心功能正常！")
            print(f"📁 测试数据保存在: ./quick_test_results/")
            return True
        else:
            print("⚠️ 所有接口测试失败")
            return False

def main():
    """主函数"""
    tester = QuickAKShareTest()
    return tester.run_quick_test()

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⚠️ 用户中断测试")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 测试过程出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)