#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试修复后的AKShare下载器
验证接口映射和配置管理器集成

Author: Claude Code Assistant
Date: 2025-12-12
"""

import sys
from pathlib import Path

# 添加路径
sys.path.append(str(Path(__file__).parent.parent))

try:
    import akshare as ak
    from akshare_downloader import AKShareOptimizedDownloader, AKShareConfig
    from config_manager import ConfigManager, get_config_manager
    print("✅ 导入成功")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

def test_interface_mapping():
    """测试接口映射功能"""
    print("\n🧪 测试AKShare接口映射...")

    config_manager = get_config_manager()
    mapping = config_manager.get_akshare_interface_mapping()

    print(f"📋 接口映射表: {len(mapping)} 个映射")
    for original, mapped in mapping.items():
        if mapped is None:
            print(f"  ⚠️ {original} -> 已废弃")
        elif hasattr(ak, mapped):
            print(f"  ✅ {original} -> {mapped}")
        else:
            print(f"  ❌ {original} -> {mapped} (不可用)")

def test_config_manager():
    """测试配置管理器"""
    print("\n⚙️ 测试配置管理器...")

    config_manager = get_config_manager()
    print(f"📂 数据目录: {config_manager.get_data_dir()}")
    print(f"📄 保存格式: {config_manager.get_save_format()}")
    print(f"⚡ AKShare启用: {config_manager.is_enabled('akshare')}")
    print(f"👥 最大并发: {config_manager.get_int('AKSHARE_MAX_WORKERS', 8)}")

def test_downloader_init():
    """测试下载器初始化"""
    print("\n🚀 测试下载器初始化...")

    try:
        # 使用配置管理器创建下载器
        downloader = AKShareOptimizedDownloader()

        print(f"✅ 下载器初始化成功")
        print(f"📂 数据目录: {downloader.config.data_dir}")
        print(f"📄 保存格式: {downloader.config.save_format}")
        print(f"⚡ 最大并发: {downloader.config.max_workers}")
        print(f"🎯 质量检查: {downloader.config.enable_quality_check}")

        # 测试数据源
        interfaces = downloader.data_source.interfaces
        print(f"📡 可用接口数: {len(interfaces)}")

        # 显示前几个接口
        for i, (name, interface) in enumerate(interfaces.items()):
            if i >= 5:  # 只显示前5个
                break
            print(f"  - {name}: {interface.category} ({interface.frequency})")

        return downloader

    except Exception as e:
        print(f"❌ 下载器初始化失败: {e}")
        return None

def test_simple_download():
    """测试简单下载功能"""
    print("\n📥 测试数据下载...")

    downloader = test_downloader_init()
    if not downloader:
        return False

    try:
        # 选择一个简单的接口测试
        interface_name = "stock_zh_index_daily"
        if interface_name in downloader.data_source.interfaces:
            print(f"📡 测试接口: {interface_name}")

            # 尝试下载指数数据
            df = downloader.download_interface_data(interface_name, symbol="sh000001")

            if df is not None and not df.empty:
                print(f"✅ 下载成功: {len(df)} 行数据")
                print(f"📊 数据列: {df.columns.tolist()}")

                # 显示前几行
                print("📋 数据预览:")
                print(df.head(3).to_string())

                # 保存测试数据
                test_dir = Path("./test_fixed_download")
                test_dir.mkdir(exist_ok=True)

                test_file = test_dir / f"test_{interface_name}.csv"
                df.to_csv(test_file, index=False, encoding='utf-8-sig')
                print(f"💾 测试数据已保存: {test_file}")

                return True
            else:
                print("❌ 下载失败或数据为空")
                return False
        else:
            print(f"❌ 接口不可用: {interface_name}")
            return False

    except Exception as e:
        print(f"❌ 下载测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🔧 AKShare下载器修复测试")
    print("="*50)
    print(f"🐍 Python版本: {sys.version.split()[0]}")
    print(f"📦 AKShare版本: {getattr(ak, '__version__', 'unknown')}")
    print("="*50)

    try:
        # 1. 测试接口映射
        test_interface_mapping()

        # 2. 测试配置管理器
        test_config_manager()

        # 3. 测试下载器初始化
        downloader = test_downloader_init()

        # 4. 测试简单下载
        if downloader:
            success = test_simple_download()

            print("\n" + "="*50)
            if success:
                print("🎉 所有测试通过！修复成功")
            else:
                print("⚠️ 部分测试失败，需要进一步调试")
            print("="*50)

    except Exception as e:
        print(f"\n❌ 测试过程出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()