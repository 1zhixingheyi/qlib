#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AKShare简化下载器测试
==================

这是一个简化的AKShare下载器，用于验证核心下载逻辑。
不依赖复杂的外部模块，专注于验证AKShare接口调用和数据下载功能。

测试目标：
- 验证AKShare接口调用
- 测试多频率数据下载
- 验证数据质量检查
- 测试文件保存和索引

作者: Claude Code AI Assistant
版本: v1.0
"""

import os
import time
import json
import pandas as pd
import akshare as ak
from datetime import datetime, timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

class SimpleAKShareDownloader:
    """简化的AKShare下载器"""

    def __init__(self, data_dir="./simple_akshare_data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 创建分类目录
        for category in ["指数数据", "宏观数据", "股票数据"]:
            (self.data_dir / category).mkdir(exist_ok=True)

        # 统计信息
        self.stats = {
            "total_requests": 0,
            "successful_downloads": 0,
            "failed_downloads": 0,
            "total_rows": 0,
            "total_size_mb": 0
        }

        print(f"📁 数据目录: {self.data_dir}")

    def download_index_data(self, symbols=None):
        """下载指数数据"""
        print("\n📈 开始下载指数数据...")

        if symbols is None:
            symbols = ["sh000001", "sz399001", "sh000300"]  # 上证指数、深证成指、沪深300

        results = {}

        for symbol in symbols:
            try:
                print(f"  下载指数: {symbol}")
                self.stats["total_requests"] += 1

                # 使用AKShare获取指数数据
                df = ak.stock_zh_index_daily(symbol=symbol)

                if df is not None and not df.empty:
                    # 保存数据
                    filename = f"index_{symbol}_{datetime.now().strftime('%Y%m%d')}.csv"
                    filepath = self.data_dir / "指数数据" / filename
                    df.to_csv(filepath, index=False, encoding='utf-8-sig')

                    # 更新统计
                    file_size_mb = filepath.stat().st_size / (1024 * 1024)
                    self.stats["successful_downloads"] += 1
                    self.stats["total_rows"] += len(df)
                    self.stats["total_size_mb"] += file_size_mb

                    results[symbol] = {
                        "status": "success",
                        "rows": len(df),
                        "file_path": str(filepath),
                        "size_mb": file_size_mb
                    }

                    print(f"    ✅ 成功: {len(df)} 行, {file_size_mb:.2f} MB")
                else:
                    results[symbol] = {"status": "empty"}
                    print(f"    ⚠️ 无数据")

            except Exception as e:
                self.stats["failed_downloads"] += 1
                results[symbol] = {
                    "status": "error",
                    "error": str(e)
                }
                print(f"    ❌ 失败: {e}")

            # 延迟避免过于频繁的请求
            time.sleep(0.5)

        return results

    def download_macro_data(self):
        """下载宏观经济数据"""
        print("\n📊 开始下载宏观经济数据...")

        # 可用的宏观数据接口
        macro_interfaces = [
            {"name": "CPI数据", "func": ak.macro_china_cpi, "params": {}},
            {"name": "GDP数据", "func": ak.macro_china_gdp, "params": {}},
        ]

        results = {}

        for interface in macro_interfaces:
            try:
                print(f"  下载: {interface['name']}")
                self.stats["total_requests"] += 1

                df = interface["func"](**interface["params"])

                if df is not None and not df.empty:
                    # 保存数据
                    filename = f"macro_{interface['name']}_{datetime.now().strftime('%Y%m%d')}.csv"
                    safe_name = interface['name'].replace('数据', '').replace('(', '').replace(')', '')
                    filename = f"macro_{safe_name}_{datetime.now().strftime('%Y%m%d')}.csv"
                    filepath = self.data_dir / "宏观数据" / filename
                    df.to_csv(filepath, index=False, encoding='utf-8-sig')

                    # 更新统计
                    file_size_mb = filepath.stat().st_size / (1024 * 1024)
                    self.stats["successful_downloads"] += 1
                    self.stats["total_rows"] += len(df)
                    self.stats["total_size_mb"] += file_size_mb

                    results[interface['name']] = {
                        "status": "success",
                        "rows": len(df),
                        "file_path": str(filepath),
                        "size_mb": file_size_mb
                    }

                    print(f"    ✅ 成功: {len(df)} 行, {file_size_mb:.2f} MB")
                else:
                    results[interface['name']] = {"status": "empty"}
                    print(f"    ⚠️ 无数据")

            except Exception as e:
                self.stats["failed_downloads"] += 1
                results[interface['name']] = {
                    "status": "error",
                    "error": str(e)
                }
                print(f"    ❌ 失败: {e}")

            time.sleep(0.5)

        return results

    def download_stock_data(self, symbols=None, days=30):
        """下载股票数据"""
        print(f"\n📈 开始下载股票数据（最近{days}天）...")

        if symbols is None:
            symbols = ["000001", "000002", "600000"]  # 少量股票用于测试

        results = {}
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')

        print(f"  时间范围: {start_date} - {end_date}")

        for symbol in symbols:
            try:
                print(f"  下载股票: {symbol}")
                self.stats["total_requests"] += 1

                # 注意：这里可能因为网络问题失败，使用try-catch处理
                df = ak.stock_zh_a_hist(
                    symbol=symbol,
                    period="daily",
                    start_date=start_date,
                    end_date=end_date
                )

                if df is not None and not df.empty:
                    # 保存数据
                    filename = f"stock_{symbol}_{start_date}_{end_date}.csv"
                    filepath = self.data_dir / "股票数据" / filename
                    df.to_csv(filepath, index=False, encoding='utf-8-sig')

                    # 更新统计
                    file_size_mb = filepath.stat().st_size / (1024 * 1024)
                    self.stats["successful_downloads"] += 1
                    self.stats["total_rows"] += len(df)
                    self.stats["total_size_mb"] += file_size_mb

                    results[symbol] = {
                        "status": "success",
                        "rows": len(df),
                        "file_path": str(filepath),
                        "size_mb": file_size_mb
                    }

                    print(f"    ✅ 成功: {len(df)} 行, {file_size_mb:.2f} MB")
                else:
                    results[symbol] = {"status": "empty"}
                    print(f"    ⚠️ 无数据")

            except Exception as e:
                self.stats["failed_downloads"] += 1
                results[symbol] = {
                    "status": "error",
                    "error": str(e)
                }
                print(f"    ❌ 失败: {e}")

            time.sleep(0.5)

        return results

    def create_data_index(self):
        """创建数据索引"""
        print("\n🗂️ 创建数据索引...")

        index_data = {
            "created_time": datetime.now().isoformat(),
            "data_dir": str(self.data_dir),
            "statistics": self.stats,
            "files": []
        }

        # 遍历所有数据文件
        for category_dir in self.data_dir.iterdir():
            if category_dir.is_dir() and category_dir.name in ["指数数据", "宏观数据", "股票数据"]:
                for file_path in category_dir.glob("*.csv"):
                    try:
                        # 读取文件信息
                        file_info = {
                            "category": category_dir.name,
                            "filename": file_path.name,
                            "file_path": str(file_path),
                            "size_bytes": file_path.stat().st_size,
                            "size_mb": file_path.stat().st_size / (1024 * 1024),
                            "modified_time": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                        }

                        # 读取数据行数
                        df = pd.read_csv(file_path, nrows=1)  # 只读一行获取列数
                        file_info["columns"] = len(df.columns)

                        # 读取完整数据获取行数
                        full_df = pd.read_csv(file_path)
                        file_info["rows"] = len(full_df)

                        index_data["files"].append(file_info)

                    except Exception as e:
                        print(f"    ⚠️ 索引文件失败 {file_path.name}: {e}")

        # 保存索引文件
        index_file = self.data_dir / "data_index.json"
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)

        print(f"✅ 数据索引已创建: {index_file}")
        print(f"   索引文件数: {len(index_data['files'])}")

        return index_file

    def print_summary(self):
        """打印下载摘要"""
        print("\n" + "="*60)
        print("📊 下载摘要")
        print("="*60)
        print(f"总请求数: {self.stats['total_requests']}")
        print(f"成功下载: {self.stats['successful_downloads']}")
        print(f"失败下载: {self.stats['failed_downloads']}")

        if self.stats["total_requests"] > 0:
            success_rate = self.stats["successful_downloads"] / self.stats["total_requests"] * 100
            print(f"成功率: {success_rate:.1f}%")

        print(f"总数据行: {self.stats['total_rows']:,}")
        print(f"总大小: {self.stats['total_size_mb']:.2f} MB")
        print(f"数据目录: {self.data_dir}")
        print("="*60)

    def run_full_test(self):
        """运行完整测试"""
        print("🚀 开始AKShare下载器完整测试")
        print("="*60)
        print(f"📅 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        try:
            # 1. 下载指数数据
            index_results = self.download_index_data()

            # 2. 下载宏观数据
            macro_results = self.download_macro_data()

            # 3. 下载股票数据（少量测试）
            stock_results = self.download_stock_data(days=10)  # 只下载10天数据

            # 4. 创建数据索引
            self.create_data_index()

            # 5. 打印摘要
            self.print_summary()

            # 6. 返回结果
            return {
                "index_data": index_results,
                "macro_data": macro_results,
                "stock_data": stock_results,
                "statistics": self.stats
            }

        except Exception as e:
            print(f"\n❌ 测试过程出错: {e}")
            import traceback
            traceback.print_exc()
            return None

        finally:
            print(f"\n📅 结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


def main():
    """主函数"""
    print("AKShare简化下载器测试")
    print("测试目标：验证AKShare接口调用和数据处理逻辑")

    # 创建下载器
    downloader = SimpleAKShareDownloader("./test_akshare_download")

    # 运行完整测试
    results = downloader.run_full_test()

    if results:
        print("\n🎉 测试完成！")
        print(f"✅ 指数数据: {len(results['index_data'])} 个")
        print(f"✅ 宏观数据: {len(results['macro_data'])} 个")
        print(f"✅ 股票数据: {len(results['stock_data'])} 个")
    else:
        print("\n❌ 测试失败")


if __name__ == "__main__":
    main()