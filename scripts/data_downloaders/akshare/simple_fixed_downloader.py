#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简化版AKShare下载器 - 测试修复后的功能
仅包含核心接口和配置管理器集成

Author: Claude Code Assistant
Date: 2025-12-12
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
sys.path.append(str(Path(__file__).parent.parent))

try:
    import akshare as ak
    from config_manager import ConfigManager, get_config_manager
    print("✅ 导入成功")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

class SimpleAKShareDownloader:
    """简化版AKShare下载器"""

    def __init__(self):
        self.config_manager = get_config_manager()
        self.interface_mapping = self.config_manager.get_akshare_interface_mapping()

        # 测试接口列表
        self.test_interfaces = {
            'stock_zh_index_daily': {
                'name': '上证指数',
                'func': self._get_function('stock_zh_index_daily'),
                'params': {'symbol': 'sh000001'}
            },
            'macro_china_cpi': {
                'name': 'CPI数据',
                'func': self._get_function('macro_china_cpi'),
                'params': {}
            },
            'macro_china_gdp': {
                'name': 'GDP数据',
                'func': self._get_function('macro_china_gdp'),
                'params': {}
            }
        }

    def _get_function(self, interface_name):
        """获取有效的AKShare函数"""
        actual_name = self.interface_mapping.get(interface_name, interface_name)

        if actual_name is None:
            logger.warning(f"AKShare接口已废弃: {interface_name}")
            return None

        if hasattr(ak, actual_name):
            return getattr(ak, actual_name)

        if hasattr(ak, interface_name):
            return getattr(ak, interface_name)

        logger.error(f"AKShare接口不可用: {interface_name} -> {actual_name}")
        return None

    def download_data(self, interface_name, **extra_params):
        """下载数据"""
        if interface_name not in self.test_interfaces:
            logger.error(f"未知接口: {interface_name}")
            return None

        interface_info = self.test_interfaces[interface_name]
        func = interface_info['func']

        if func is None:
            logger.error(f"接口函数不可用: {interface_name}")
            return None

        try:
            # 合并参数
            params = {**interface_info['params'], **extra_params}

            logger.info(f"正在下载: {interface_info['name']} ({interface_name})")
            df = func(**params)

            if df is not None and not df.empty:
                logger.info(f"✅ 下载成功: {interface_info['name']} - {len(df)} 行数据")
                return df
            else:
                logger.warning(f"数据为空: {interface_info['name']}")
                return None

        except Exception as e:
            logger.error(f"下载失败: {interface_info['name']} - {e}")
            return None

    def save_data(self, df: pd.DataFrame, interface_name: str):
        """保存数据"""
        if df is None or df.empty:
            return None

        try:
            # 创建保存目录
            save_dir = Path("./simple_download_test")
            save_dir.mkdir(exist_ok=True)

            # 生成文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{interface_name}_{timestamp}.csv"
            filepath = save_dir / filename

            # 保存为CSV（符合用户要求）
            df.to_csv(filepath, index=False, encoding='utf-8-sig')

            logger.info(f"数据已保存: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"保存失败: {e}")
            return None

    def test_download(self):
        """测试下载功能"""
        print(f"🔧 简化版AKShare下载器测试")
        print(f"📂 数据目录: {self.config_manager.get_data_dir()}")
        print(f"📄 保存格式: {self.config_manager.get_save_format()}")
        print(f"⚡ 最大并发: {self.config_manager.get_int('AKSHARE_MAX_WORKERS', 6)}")
        print("="*50)

        success_count = 0
        total_count = len(self.test_interfaces)

        for interface_name, interface_info in self.test_interfaces.items():
            print(f"\n📡 测试接口: {interface_info['name']}")

            # 下载数据
            df = self.download_data(interface_name)

            if df is not None:
                # 保存数据
                file_path = self.save_data(df, interface_name)

                if file_path:
                    success_count += 1
                    print(f"✅ {interface_info['name']} 测试成功")

                    # 显示数据预览
                    print(f"📊 数据预览 ({len(df)} 行 x {len(df.columns)} 列):")
                    print(f"   列名: {df.columns.tolist()}")
                    print(f"   前3行:")
                    print(df.head(3).to_string(index=False, max_cols=5))
                else:
                    print(f"❌ {interface_info['name']} 保存失败")
            else:
                print(f"❌ {interface_info['name']} 下载失败")

        print(f"\n" + "="*50)
        print(f"📊 测试结果: {success_count}/{total_count} 成功")

        if success_count == total_count:
            print("🎉 所有接口测试成功！")
            return True
        else:
            print("⚠️ 部分接口测试失败")
            return False

def main():
    """主函数"""
    print("🚀 简化版AKShare下载器 - 接口修复测试")
    print(f"🐍 Python版本: {sys.version.split()[0]}")
    print(f"📦 AKShare版本: {getattr(ak, '__version__', 'unknown')}")

    # 创建下载器
    downloader = SimpleAKShareDownloader()

    # 测试下载
    success = downloader.test_download()

    return success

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